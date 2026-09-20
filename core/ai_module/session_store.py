"""自定义 SessionStore — 会话镜像持久化到项目目录（纯逻辑，无 Qt）

把 SDK 生成的会话转录（transcript）镜像到 `<项目>/.worknode/sessions/`，
避免依赖 `~/.claude/projects/`（可能被清理策略删除而丢失历史）。
同时支撑「会话管理」UI 从 store 列出/读取会话，以及从 store 恢复被本地清理的会话。

布局（project_key 与 SDK 一致，用 project_key_for_directory(cwd)）：
    <root>/<project_key>/<session_id>.jsonl             主会话转录
    <root>/<project_key>/<session_id>/<subpath>.jsonl   子代理/元数据转录
    <root>/<project_key>/.summaries.json                摘要 sidecar（fold_session_summary）

SDK 仅要求实现 append/load；list_sessions/list_session_summaries/delete/list_subkeys
为可选（支撑会话管理 UI 与删号）。方法需为 async def（SDK 以 await 方式调用）。
"""

from __future__ import annotations

import json
import os
import shutil
from typing import Optional

from claude_agent_sdk.types import (
    SessionKey,
    SessionListSubkeysKey,
    SessionStore,
    SessionStoreEntry,
    SessionStoreListEntry,
    SessionSummaryEntry,
)

# SDK 私有 API（版本演进可能变动）——做降级保护
try:
    from claude_agent_sdk._internal.session_summary import fold_session_summary
    from claude_agent_sdk._internal.sessions import project_key_for_directory
except Exception:  # pragma: no cover
    fold_session_summary = None
    project_key_for_directory = None

_SUMMARIES_FILE = ".summaries.json"
_SUMMARIES_FILE_LEN = len(_SUMMARIES_FILE)


def session_store_root_for(project_dir: str) -> str:
    """返回项目对应的 SessionStore 根目录：<项目>/.worknode/sessions"""
    return os.path.join(project_dir, ".worknode", "sessions")


def build_session_store(project_dir: str) -> "WorkNodeSessionStore":
    """为项目构造 SessionStore（根目录自动创建，失败不阻塞）"""
    store = WorkNodeSessionStore(session_store_root_for(project_dir))
    try:
        os.makedirs(store._root, exist_ok=True)
    except OSError:
        pass
    return store


def session_history_bytes(project_dir: str, session_id: str) -> int:
    """该会话在 store 转录镜像中的字节量（找不到返回 0，绝不抛）。

    恢复会话时 CLI 会重放全部历史，转录字节量是输入 token 的廉价上界估计
    （含 tool 结果/截图注记）。「▶ 立即处理」据此判定是否压缩续接（compact，
    见 ui/start_work._pending_card_needs_compact）：历史过长就不再 resume。
    `<sid>/` 子目录（子代理转录）一并计入——它们同属这条会话的上下文。
    """
    if not project_dir or not session_id:
        return 0
    root = session_store_root_for(project_dir)
    want = f"{session_id}.jsonl"
    total = 0
    for base, _dirs, files in os.walk(root):
        for fn in files:
            if fn != want:
                continue
            try:
                total += os.path.getsize(os.path.join(base, fn))
            except OSError:
                pass
    return total


def _remove_file(path: str) -> None:
    try:
        os.remove(path)
    except OSError:
        pass


class WorkNodeSessionStore(SessionStore):
    """文件后端 SessionStore：镜像到 <root>/<project_key>/..."""

    def __init__(self, root_dir: str):
        self._root = os.path.abspath(root_dir)

    # ------------------------------------------------------------------
    # 路径解析
    # ------------------------------------------------------------------
    def _path_for_key(self, key: SessionKey) -> str:
        base = os.path.join(self._root, key["project_key"])
        if key.get("subpath"):
            # 子代理转录：<root>/<project_key>/<session_id>/<subpath>.jsonl
            base = os.path.join(base, key["session_id"])
            return os.path.join(base, key["subpath"] + ".jsonl")
        # 主转录：<root>/<project_key>/<session_id>.jsonl
        return os.path.join(base, key["session_id"] + ".jsonl")

    # ------------------------------------------------------------------
    # SDK 必需：append / load
    # ------------------------------------------------------------------
    async def append(self, key: SessionKey, entries: list[SessionStoreEntry]) -> None:
        """镜像一批转录条目：JSONL 追加 + 按 uuid 去重"""
        if not entries:
            return
        path = self._path_for_key(key)
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
        except OSError:
            return  # 镜像尽力而为：本地转录已持久化，失败静默

        # 收集已有 uuid 用于去重（entries 多为 JSON 对象，uuid 是幂等键）
        existing_uuids: set[str] = set()
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    for line in f:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            obj = json.loads(line)
                        except ValueError:
                            continue
                        if isinstance(obj, dict) and obj.get("uuid"):
                            existing_uuids.add(str(obj["uuid"]))
            except OSError:
                return

        new_lines: list[str] = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            uid = entry.get("uuid")
            if uid:
                uid = str(uid)
                if uid in existing_uuids:
                    continue
                existing_uuids.add(uid)
            try:
                new_lines.append(json.dumps(entry, ensure_ascii=False))
            except TypeError:
                continue

        if not new_lines:
            return
        try:
            with open(path, "a", encoding="utf-8") as f:
                f.write("\n".join(new_lines) + "\n")
        except OSError:
            return

        # 主会话维护摘要 sidecar（增量 fold，避免 list_session_summaries 重读全部）
        if key.get("subpath") is None:
            self._fold_summary(key, entries)

    async def load(self, key: SessionKey) -> Optional[list[SessionStoreEntry]]:
        """加载完整会话转录（缺失返回 None）"""
        path = self._path_for_key(key)
        if not os.path.exists(path):
            return None
        entries: list[dict] = []
        try:
            with open(path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        entries.append(json.loads(line))
                    except ValueError:
                        continue
        except OSError:
            return None
        return entries or None

    # ------------------------------------------------------------------
    # 可选：支撑会话管理 UI / 删号
    # ------------------------------------------------------------------
    async def list_sessions(self, project_key: str) -> list[SessionStoreListEntry]:
        """列出项目下全部主转录会话（顶层 <session_id>.jsonl，不递归子目录）"""
        base = os.path.join(self._root, project_key)
        results: list[SessionStoreListEntry] = []
        if not os.path.isdir(base):
            return results
        try:
            names = os.listdir(base)
        except OSError:
            return results
        for name in names:
            if not name.endswith(".jsonl"):
                continue
            sid = name[: -len(".jsonl")]
            if not sid:
                continue
            path = os.path.join(base, name)
            results.append({"session_id": sid, "mtime": self._file_mtime(path)})
        return results

    async def list_session_summaries(self, project_key: str) -> list[SessionSummaryEntry]:
        """返回该项目的全部摘要 sidecar"""
        summaries_path = os.path.join(self._root, project_key, _SUMMARIES_FILE)
        if not os.path.exists(summaries_path):
            return []
        try:
            with open(summaries_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return []
        if not isinstance(data, dict):
            return []
        return list(data.values())

    async def delete(self, key: SessionKey) -> None:
        """删除转录。主转录删除会级联子代理目录 + 移除摘要；带 subpath 只删对应文件。"""
        if key.get("subpath"):
            _remove_file(self._path_for_key(key))
            return
        base = os.path.join(self._root, key["project_key"])
        _remove_file(os.path.join(base, key["session_id"] + ".jsonl"))
        # 级联子代理/元数据目录，避免孤立
        subdir = os.path.join(base, key["session_id"])
        if os.path.isdir(subdir):
            try:
                shutil.rmtree(subdir, ignore_errors=True)
            except OSError:
                pass
        self._remove_summary(key["project_key"], key["session_id"])

    async def list_subkeys(self, key: SessionListSubkeysKey) -> list[str]:
        """列出会话下的子代理/元数据转录（相对路径，去 .jsonl 后缀）"""
        subdir = os.path.join(self._root, key["project_key"], key["session_id"])
        if not os.path.isdir(subdir):
            return []
        subkeys: list[str] = []
        try:
            for root_dir, _dirs, files in os.walk(subdir):
                for fn in files:
                    if not fn.endswith(".jsonl"):
                        continue
                    full = os.path.join(root_dir, fn)
                    rel = os.path.relpath(full, subdir)
                    # SDK subkey 约定用正斜杠（跨平台一致）
                    rel = rel.replace(os.sep, "/")
                    subkeys.append(rel[: -len(".jsonl")])
        except OSError:
            return []
        return subkeys

    # ------------------------------------------------------------------
    # 内部辅助
    # ------------------------------------------------------------------
    @staticmethod
    def _file_mtime(path: str) -> int:
        """Unix 毫秒 mtime（与 SDK list_sessions_from_store 的 mtime 语义一致）"""
        try:
            return int(os.path.getmtime(path) * 1000)
        except OSError:
            return 0

    def _fold_summary(self, key: SessionKey, entries: list[SessionStoreEntry]) -> None:
        """增量维护主会话摘要 sidecar（.summaries.json）"""
        if fold_session_summary is None:
            return
        summaries_path = os.path.join(self._root, key["project_key"], _SUMMARIES_FILE)
        summaries: dict[str, SessionSummaryEntry] = {}
        if os.path.exists(summaries_path):
            try:
                with open(summaries_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if isinstance(data, dict):
                    summaries = data
            except (OSError, ValueError):
                summaries = {}
        try:
            folded = fold_session_summary(summaries.get(key["session_id"]), key, entries)
        except Exception:
            return
        # mtime 必须与 list_sessions 同源（主转录文件 mtime），否则快路径新鲜度判断会误判过期
        folded["mtime"] = self._file_mtime(
            os.path.join(self._root, key["project_key"], key["session_id"] + ".jsonl")
        )
        summaries[key["session_id"]] = folded
        try:
            with open(summaries_path, "w", encoding="utf-8") as f:
                json.dump(summaries, f, ensure_ascii=False)
        except OSError:
            pass

    def _remove_summary(self, project_key: str, session_id: str) -> None:
        summaries_path = os.path.join(self._root, project_key, _SUMMARIES_FILE)
        if not os.path.exists(summaries_path):
            return
        try:
            with open(summaries_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            if not isinstance(data, dict):
                return
            if session_id in data:
                del data[session_id]
                with open(summaries_path, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False)
        except (OSError, ValueError):
            pass


# 重新导出，供调用方与 SDK 内部一致使用
__all__ = [
    "WorkNodeSessionStore",
    "build_session_store",
    "session_store_root_for",
    "project_key_for_directory",
]
