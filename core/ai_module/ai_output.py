"""AI 输出持久化模块 — 每个项目按会话分文件的 AI 分析过程记录。

纯逻辑模块，无 Qt 依赖。

每个项目把「开始工作」界面的 AI 分析过程记录到
`<项目>/.worknode/ai_out/` 目录：**每个 Claude 会话一个 `<session_id>.md`**
（会话 id 来自 SDK init SystemMessage 的回传），另有两种 `_` 前缀伪文件：
- `_legacy.md` — 旧单文件时代 `ai_out.md` 的迁移产物（原样搬入，不再追加）；
- `_main.md` — 无会话归属的兜底（尚未建立会话时的横幅、init 前失败的 run）。
`_` 前缀与 SDK 的 uuid-hex 会话 id（`[0-9a-f-]`）不可能相撞。
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass

_AI_OUT_DIRNAME = "ai_out"
_LEGACY_FILENAME = "ai_out.md"
# 伪文件键（不含 .md）：`_` 开头，与 uuid-hex 会话 id 命名空间不相交
_MAIN_KEY = "_main"
LEGACY_KEY = "_legacy"

# 会话 id 文件名清洗：只保留文件系统安全字符，限长 64
_SID_SAFE_RE = re.compile(r"[^0-9A-Za-z_-]")


@dataclass(frozen=True)
class SessionOutput:
    """ai_out/ 目录下的一个会话文件条目（list_session_outputs 的返回项）。"""

    key: str        # 文件名去 .md（会话 id 或 `_legacy`/`_main`）
    path: str       # 完整路径
    mtime: float    # 修改时间（排序/激活「最新」用）
    kind: str       # "sid" | "legacy" | "main"


def ai_out_dir(project_dir: str) -> str:
    """返回项目的 AI 输出目录（`<project_dir>/.worknode/ai_out`）。"""
    return os.path.join(project_dir, ".worknode", _AI_OUT_DIRNAME)


def _sanitize_sid(session_id: str) -> str:
    """清洗会话 id 成安全文件名；空/清洗后为空 → `_main`（兜底伪文件）。"""
    key = _SID_SAFE_RE.sub("_", (session_id or "").strip())[:64]
    return key or _MAIN_KEY


def session_output_path(project_dir: str, session_id: str) -> str:
    """返回某会话的输出文件路径（session_id 空 → `_main.md` 兜底）。"""
    return os.path.join(ai_out_dir(project_dir), _sanitize_sid(session_id) + ".md")


def read_session_output(project_dir: str, session_id: str) -> str:
    """读取某会话的输出记录；文件不存在或读取失败返回空字符串。"""
    path = session_output_path(project_dir, session_id)
    if not os.path.exists(path):
        return ""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


def append_session_output(project_dir: str, session_id: str, text: str) -> None:
    """把一段文本追加到该会话的输出文件（自动建目录，失败静默）。

    session_id 为空时落 `_main.md`（无会话归属的兜底）。
    """
    if not project_dir or not text:
        return
    path = session_output_path(project_dir, session_id)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(text)
    except OSError:
        pass


def list_session_outputs(project_dir: str) -> list[SessionOutput]:
    """列出 ai_out/ 目录下全部会话文件，按 mtime 降序（最新在前）。

    目录不存在/不可读 → 空列表。只认 `*.md`；`_legacy.md`/`_main.md`
    分别标 kind="legacy"/"main"，其余按会话 id 标 kind="sid"。
    """
    root = ai_out_dir(project_dir)
    if not os.path.isdir(root):
        return []
    entries: list[SessionOutput] = []
    try:
        names = os.listdir(root)
    except OSError:
        return []
    for name in names:
        if not name.endswith(".md"):
            continue
        path = os.path.join(root, name)
        try:
            mtime = os.path.getmtime(path)
        except OSError:
            continue
        key = name[: -len(".md")]
        if key == LEGACY_KEY:
            kind = "legacy"
        elif key == _MAIN_KEY:
            kind = "main"
        else:
            kind = "sid"
        entries.append(SessionOutput(key=key, path=path, mtime=mtime, kind=kind))
    entries.sort(key=lambda e: e.mtime, reverse=True)
    return entries


def migrate_legacy_ai_out(project_dir: str) -> str | None:
    """把旧单文件 `ai_out.md` 迁移成 `ai_out/_legacy.md`（幂等）。

    - 旧文件不存在 → None（无事发生）；
    - 旧文件为空 → 直接删除（没有内容可保留，不留空「历史输出」标签）；
    - 目标已存在（异常态，如上次迁移中断后又手工生成）→ 追加旧内容后
      删掉旧文件，绝不覆盖 `_legacy.md` 里已有的内容；
    - 返回 `_legacy.md` 路径；任何 IO 失败返回 None（旧文件留在原地，
      下次打开项目再试）。
    """
    if not project_dir:
        return None
    legacy_src = os.path.join(project_dir, ".worknode", _LEGACY_FILENAME)
    if not os.path.exists(legacy_src):
        return None
    try:
        with open(legacy_src, "r", encoding="utf-8") as f:
            content = f.read()
    except OSError:
        return None
    root = ai_out_dir(project_dir)
    dest = os.path.join(root, LEGACY_KEY + ".md")
    try:
        os.makedirs(root, exist_ok=True)
        if not content.strip():
            os.remove(legacy_src)          # 空文件没有内容可保留
            return None
        if os.path.exists(dest):
            with open(dest, "a", encoding="utf-8") as f:
                f.write(content)
            os.remove(legacy_src)
        else:
            os.replace(legacy_src, dest)   # 同卷原子搬移
    except OSError:
        return None
    return dest
