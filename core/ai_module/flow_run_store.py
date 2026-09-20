"""@FLOW 流水线会话与节点结论的落盘 store — 哈希文件夹方案。

纯逻辑模块，无 Qt 依赖。

每条 ``(流水线名, 任务标题, 站点)`` 组合对应 ``<项目>/.worknode/flow_runs/<hash>/``：

- ``session.txt``     当前会话 id（节点间 resume 链式续接；中断/重启后再点 ▶ 用它续跑）
- ``fingerprint.txt`` 流程定义的结构指纹（与执行器陈旧计划守卫同源，见
  ``core.md_plugins.flowchart_ai.flow_fence_fingerprint``）；失配 → **只重置会话**，节点结论
  保留（结论按 node id 键控，id 未变的节点结论仍是有效前序上下文）
- ``meta.json``       流水线名/任务标题/站点/会话标题（哈希目录不可读，便于人认领与手删；
  ``session_title`` 供重开项目时给会话标签命名，见 ``session_titles``）
- ``nodes/<quote(node_id)>.md`` 每节点结论（``urllib.parse.quote`` 后文件名安全，
  node id 可含中文与 ``/ \\ :`` 等 Windows 保留字符）

**站点维度（勿回退成共享 "" 键）**：散文 flowref 省略 ``task`` 时全文档都落
``(名, "")`` 一个键——#7/#8 两个步骤各自引用同一条流水线会共享同一个文件夹，
后跑的 resume 先跑的会话（真机报过「8 用的也是 7 的会话 ID，导致 7 无法执行」）。
``""``-键运行的站点 = **引用所在步骤标题**（不同步骤各开各的文件夹，同一步骤内
再点 ▶ 照常续接）；带任务标题的运行键本就唯一，站点保持 ``""``（存量文件夹不动，
两参哈希与旧版逐位一致）。

流水线名/任务标题/步骤标题**改名 = 新哈希 = 新文件夹 = 重新执行**（键控设计
使然，用户已知并接受）。所有 IO 失败一律返回安全值（``""`` / ``False``），
**绝不影响 AI run**（对齐 ``core/ai_module/ai_usage.py`` / ``core/ai_module/pending_questions.py``）。
"""

from __future__ import annotations

import hashlib
import json
import os
import urllib.parse
from datetime import datetime

_ROOT_DIRNAME = "flow_runs"
_SESSION_FILENAME = "session.txt"
_FINGERPRINT_FILENAME = "fingerprint.txt"
_META_FILENAME = "meta.json"
_NODES_DIRNAME = "nodes"


def flow_run_hash(chart_name: str, task_title: str, site: str = "") -> str:
    """流水线文件夹哈希键：sha1(名 + 换行 + 任务标题 [+ 换行 + 站点]) 前 12 位。

    输入各自先 strip（与 ``PipelineRun.site`` 的调用处身份同一归一）。
    ``site`` 为空时键与两参版**逐位一致**（带任务标题的存量文件夹不孤儿）。
    """
    key = f"{(chart_name or '').strip()}\n{(task_title or '').strip()}"
    if (site or "").strip():
        key += f"\n{(site or '').strip()}"
    return hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]


def runs_root(project_dir: str) -> str:
    """返回 ``<project_dir>/.worknode/flow_runs``（纯拼路径，不建目录）。"""
    return os.path.join(project_dir, ".worknode", _ROOT_DIRNAME)


def run_folder(project_dir: str, chart_name: str, task_title: str, site: str = "") -> str:
    """返回该 (流水线名, 任务标题, 站点) 的文件夹路径（纯拼路径，不建目录）。"""
    return os.path.join(runs_root(project_dir), flow_run_hash(chart_name, task_title, site))


def ensure_run_state(
    project_dir: str,
    chart_name: str,
    task_title: str,
    fingerprint: str,
    site: str = "",
    session_title: str = "",
) -> str:
    """流水线起跑入口：建文件夹、比对指纹、写 meta；返回现存会话 id。

    - 文件夹不存在 → 创建（含 ``nodes/``），写入指纹与 meta，返回 ``""``（新建会话）；
    - 指纹一致 → 会话保留，返回 ``session.txt`` 内容（可能为 ``""``）；
    - 指纹失配 → 删 ``session.txt``（会话历史描述的是旧流程）、覆写新指纹，
      **节点结论不动**（id 未变的节点结论仍可作前序上下文）。

    ``session_title`` 是会话标签的显示名（任务标题/最近标题，见
    ``flowchart_ai.resolve_pipeline_session_title``）——随 meta 落盘，重开
    项目时 ``session_titles`` 据此给会话标签命名。IO 失败返回 ``""``
    （降级为新建会话，链上 init 会重新落盘）。
    """
    if not project_dir:
        return ""
    folder = run_folder(project_dir, chart_name, task_title, site)
    try:
        os.makedirs(os.path.join(folder, _NODES_DIRNAME), exist_ok=True)
        stored_fp = _read_text(folder, _FINGERPRINT_FILENAME)
        if stored_fp and fingerprint and stored_fp != fingerprint:
            reset_session(project_dir, chart_name, task_title, site)
        if stored_fp != fingerprint:
            _write_text(folder, _FINGERPRINT_FILENAME, fingerprint or "")
        _write_text(folder, _META_FILENAME, json.dumps(
            {
                "chart_name": (chart_name or "").strip(),
                "task_title": (task_title or "").strip(),
                "site": (site or "").strip(),
                "session_title": (session_title or "").strip(),
                "fingerprint": fingerprint or "",
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            },
            ensure_ascii=False,
            indent=2,
        ))
        return _read_text(folder, _SESSION_FILENAME)
    except (OSError, ValueError):
        return ""


def read_session_id(
    project_dir: str, chart_name: str, task_title: str, site: str = ""
) -> str:
    """读该流水线的当前会话 id；无文件夹/无文件/IO 失败 → ``""``。"""
    if not project_dir:
        return ""
    return _read_text(run_folder(project_dir, chart_name, task_title, site), _SESSION_FILENAME)


def save_session_id(
    project_dir: str, chart_name: str, task_title: str, session_id: str, site: str = ""
) -> bool:
    """把 init 回传的会话 id 写进文件夹（下次 ▶ 续接）。失败返回 False。"""
    if not project_dir or not session_id:
        return False
    folder = run_folder(project_dir, chart_name, task_title, site)
    try:
        os.makedirs(folder, exist_ok=True)
        _write_text(folder, _SESSION_FILENAME, session_id)
        return True
    except OSError:
        return False


def reset_session(
    project_dir: str, chart_name: str, task_title: str, site: str = ""
) -> bool:
    """删 ``session.txt``（会话重置；节点结论与指纹不受影响）。幂等。"""
    if not project_dir:
        return False
    path = os.path.join(
        run_folder(project_dir, chart_name, task_title, site), _SESSION_FILENAME)
    try:
        if os.path.isfile(path):
            os.remove(path)
        return True
    except OSError:
        return False


def session_titles(project_dir: str) -> dict[str, str]:
    """扫 ``flow_runs/`` 全部文件夹 → ``{会话 id: 会话标题}``。

    打开项目装载 ai_out 会话标签时供 ``AIOutputTabs`` 命名（流水线会话用
    任务标题做标签，来源 = 各文件夹 meta.json 的 ``session_title``）。无
    会话/无标题/坏 meta 的文件夹跳过；IO 失败返回 ``{}``（只影响标签名，
    绝不影响装载）。
    """
    out: dict[str, str] = {}
    root = runs_root(project_dir)
    try:
        for name in os.listdir(root):
            folder = os.path.join(root, name)
            if not os.path.isdir(folder):
                continue
            sid = _read_text(folder, _SESSION_FILENAME)
            if not sid:
                continue
            title = ""
            try:
                with open(os.path.join(folder, _META_FILENAME), "r", encoding="utf-8") as f:
                    meta = json.load(f)
                title = str((meta or {}).get("session_title") or "").strip()
            except (OSError, ValueError):
                continue
            if title:
                out[sid] = title
    except OSError:
        return {}
    return out


def save_node_conclusion(
    project_dir: str,
    chart_name: str,
    task_title: str,
    node_id: str,
    text: str,
    site: str = "",
) -> bool:
    """把一个节点的结论写到 ``nodes/<quote(node_id)>.md``（覆盖式）。失败返回 False。"""
    if not project_dir or not node_id or not text:
        return False
    nodes_dir = os.path.join(
        run_folder(project_dir, chart_name, task_title, site), _NODES_DIRNAME)
    try:
        os.makedirs(nodes_dir, exist_ok=True)
        with open(os.path.join(nodes_dir, _node_filename(node_id)), "w", encoding="utf-8") as f:
            f.write(text)
        return True
    except (OSError, ValueError):
        return False


def read_node_conclusion(
    project_dir: str, chart_name: str, task_title: str, node_id: str, site: str = ""
) -> str:
    """读某节点的结论；无文件/IO 失败 → ``""``（等价于没有前序上下文）。"""
    if not project_dir or not node_id:
        return ""
    path = os.path.join(
        run_folder(project_dir, chart_name, task_title, site),
        _NODES_DIRNAME, _node_filename(node_id),
    )
    try:
        if not os.path.isfile(path):
            return ""
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _node_filename(node_id: str) -> str:
    """节点结论文件名：percent-encode 后对 Windows/Linux 都安全且可逆。"""
    return urllib.parse.quote(node_id, safe="") + ".md"


def _read_text(folder: str, filename: str) -> str:
    """读 folder/filename 并 strip；缺失/IO 失败 → ``""``。"""
    try:
        path = os.path.join(folder, filename)
        if not os.path.isfile(path):
            return ""
        with open(path, "r", encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return ""


def _write_text(folder: str, filename: str, text: str) -> None:
    """覆写 folder/filename（OSError 抛给调用方统一兜底）。"""
    with open(os.path.join(folder, filename), "w", encoding="utf-8") as f:
        f.write(text)
