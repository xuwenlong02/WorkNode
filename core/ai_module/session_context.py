"""会话上下文续接 — 纯逻辑，无 Qt 依赖

支持「摘要续接」：从历史会话提炼结论，写入 `<项目>/.worknode/inherited_context.md`，
在下次 AI 调用时注入 system_prompt，让新会话在不清空上下文的前提下继承老会话的要点。
本地启发式提炼，不调 LLM。
"""

from __future__ import annotations

import os
from datetime import datetime
from typing import Optional

# 可选导入：SDK 不可用时降级
try:
    from claude_agent_sdk import get_session_messages, list_sessions
    _HAS_SDK = True
except ImportError:
    _HAS_SDK = False
    get_session_messages = None
    list_sessions = None

_INHERITED_FILE_NAME = "inherited_context.md"


def inherited_context_path(project_path: str) -> str:
    """返回 <项目>/.worknode/inherited_context.md 路径"""
    return os.path.join(project_path, ".worknode", _INHERITED_FILE_NAME)


def _extract_text_blocks(message) -> str:
    """从 SDK SessionMessage.message 提取纯文本（跳过 tool_use/tool_result 块）"""
    msg_data = getattr(message, "message", None)
    if not msg_data:
        return ""
    if isinstance(msg_data, str):
        return msg_data
    if isinstance(msg_data, dict):
        content = msg_data.get("content")
        if isinstance(content, str):
            return content
        if isinstance(content, list):
            parts = []
            for block in content:
                if isinstance(block, str):
                    parts.append(block)
                elif isinstance(block, dict):
                    # 只取纯文本：tool_use/tool_result 是动作记录，不构成结论
                    if block.get("type") == "text" and block.get("text"):
                        parts.append(block["text"])
            return "\n".join(parts)
        return ""
    return ""


def extract_session_conclusions(
    session_id: str,
    project_path: str,
    max_chars: int = 4000,
) -> str:
    """提炼会话结论。

    本地启发式：取最后最多 3 条 assistant 纯文本 + 最后一条 user 意图。
    返回 markdown 字符串（含会话 id、时间），无可提炼内容时返回空字符串。
    """
    if not _HAS_SDK or not session_id or not project_path:
        return ""

    try:
        messages = get_session_messages(session_id, directory=project_path, limit=100)
    except Exception:
        messages = []

    if not messages:
        try:
            import asyncio
            from claude_agent_sdk import get_session_messages_from_store
            from .session_store import build_session_store
            def load():
                return asyncio.run(get_session_messages_from_store(
                    build_session_store(project_path), session_id,
                    directory=project_path, limit=100,
                ))
            try:
                asyncio.get_running_loop()
            except RuntimeError:
                messages = load()
            else:
                from concurrent.futures import ThreadPoolExecutor
                with ThreadPoolExecutor(max_workers=1) as pool:
                    messages = pool.submit(load).result()
        except Exception:
            messages = []

    if not messages:
        return ""

    # 收集 assistant 纯文本（跳过工具调用），记录最后一条 user 意图
    assistant_texts: list[str] = []
    last_user_intent = ""
    for msg in messages:
        role = getattr(msg, "type", "")
        text = _extract_text_blocks(msg).strip()
        if role == "assistant" and text:
            assistant_texts.append(text)
        elif role == "user" and text and not last_user_intent:
            last_user_intent = text[:200]

    # 取最后 1-3 条 assistant 结论
    tail = assistant_texts[-3:]
    if not tail:
        return ""

    lines = [
        "# 旧会话结论（供背景参考）",
        f"- 来源会话: `{session_id}`",
        f"- 提炼时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
        "以下内容是历史会话的核心结论，仅供背景参考：",
        "",
    ]
    for i, text in enumerate(tail, 1):
        # 单条结论截断，避免某一条过长挤占空间
        if len(text) > max_chars // 3:
            text = text[: max_chars // 3] + "..."
        lines.append(f"## 结论 {i}")
        lines.append(text)
        lines.append("")

    if last_user_intent:
        lines.append(f"## 上次用户的意图\n{last_user_intent}")
        lines.append("")

    result = "\n".join(lines)
    if len(result) > max_chars:
        result = result[:max_chars] + "\n...（已截断）"
    return result


def find_most_recent_session(
    project_path: str, exclude_session_id: Optional[str] = None
) -> Optional[str]:
    """返回项目下最近修改的 session_id（默认排除当前活动会话）。

    先查本地磁盘；本地为空时回退 SessionStore 镜像（本地转录被清理后仍可继承）。
    """
    if not _HAS_SDK or not project_path:
        return None

    def _first(sessions) -> Optional[str]:
        for s in sessions or []:
            sid = getattr(s, "session_id", "") or ""
            if sid and sid != exclude_session_id:
                return sid
        return None

    # 1. 本地磁盘
    try:
        local = list_sessions(directory=project_path, limit=20)
    except Exception:
        local = []
    found = _first(local)
    if found:
        return found

    # 2. SessionStore 镜像
    try:
        from core.ai_module.session_store import build_session_store
        from claude_agent_sdk import list_sessions_from_store
        import asyncio
        store = build_session_store(project_path)
        store_sessions = asyncio.run(
            list_sessions_from_store(store, directory=project_path, limit=20)
        )
    except Exception:
        return None
    return _first(store_sessions)


def read_inherited_context(project_path: str) -> str:
    """读取继承上下文文件内容（不存在返回空串）"""
    path = inherited_context_path(project_path)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except (OSError, IOError):
        return ""


def write_inherited_context(project_path: str, content: str) -> bool:
    """写入继承上下文文件（供下次 AI 调用注入）"""
    if not project_path or not content:
        return False
    path = inherited_context_path(project_path)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return True
    except (OSError, IOError):
        return False


def consume_inherited_context(project_path: str) -> str:
    """读取并删除继承上下文文件，返回其内容（一次性消费，新会话只带一次）"""
    content = read_inherited_context(project_path)
    if content:
        path = inherited_context_path(project_path)
        try:
            os.remove(path)
        except (OSError, IOError):
            pass
    return content


# 并发分支 run 的并发说明（固定文本，无 I/O；与结论合并后注入 system_prompt）
BRANCH_CONTEXT_NOTE = """\
--- 并发分支运行说明（务必先读） ---
本次是同一项目内**并发**运行的一条分支 AI 任务：另有一条 run 正在使用主线会话。
- 你**没有**主线会话的对话历史。上面的「旧会话结论」是最近会话的要点摘要，仅供背景参考，
  不要当作你已经做过这些事，也不要凭它断言代码现状——需要确认就去读文件。
- 工作目录与另一个 AI **共享**：避免大范围重构、批量格式化、改动与当前任务无关的文件，
  以免和主线 AI 的改动互相覆盖。
- 只完成本次任务；另一条 run 的活由它自己负责，不要代做。
"""


def build_branch_context(session_id: str, project_path: str, max_chars: int = 4000) -> str:
    """并发分支 run 的替代上下文：**实时提炼**的最近会话结论 + 并发说明。

    分支 run 不能 resume 主线会话（CLI 的会话锁按 session_id 独占，resume 会撞
    「Session ID ... is already in use」），也不能消费一次性的 ``inherited_context.md``
    ——那是留给下一次主线 run 的。故这里**只读不写**地从主线会话转录现提炼结论，
    让并发的分支 AI 仍有粗略背景、主线的一次性继承不被抢。

    提炼失败（SDK 不可用 / 会话读不到）时只返回并发说明，绝不抛。
    """
    conclusions = ""
    if session_id and project_path:
        try:
            conclusions = extract_session_conclusions(session_id, project_path, max_chars)
        except Exception:  # noqa: BLE001
            conclusions = ""
    if conclusions:
        return conclusions + "\n" + BRANCH_CONTEXT_NOTE
    return BRANCH_CONTEXT_NOTE


# 「▶ 立即处理」链式处理时的上下文压缩说明（固定文本，无 I/O；与结论合并后注入
# system_prompt——历史过长的会话不再 resume，以摘要续接新会话继续执行）
COMPACT_CONTEXT_NOTE = """\
--- 上下文已压缩（compact）说明 ---
原会话历史过长，本次以**摘要续接**的新会话继续执行（原会话转录保留不动）。
- 上面的「旧会话结论」只是原会话的要点摘要：不要断言已经做过其中的事，
  需要确认就读文件/重新验证。
- 待确认卡片的答复在本次提示词里，按答复继续执行原任务。
"""


def build_compact_context(session_id: str, project_path: str, max_chars: int = 4000) -> str:
    """卡片处理链的**上下文压缩（compact）**：本地提炼原会话结论 + 压缩说明。

    与 ``build_branch_context`` 同构（只读不写、绝不抛），语义不同：分支说明讲
    「另有 run 在用主线」，压缩说明讲「历史过长已折叠成摘要、按卡片答复继续」。
    会话历史过长时「▶ 立即处理」不再 resume 原会话（重放超长历史会 400
    max-length），改以本函数的摘要开**新会话**；提炼失败（SDK 不可用/转录读
    不到）时只返回压缩说明。
    """
    conclusions = ""
    if session_id and project_path:
        try:
            conclusions = extract_session_conclusions(session_id, project_path, max_chars)
        except Exception:  # noqa: BLE001
            conclusions = ""
    if conclusions:
        return conclusions + "\n" + COMPACT_CONTEXT_NOTE
    return COMPACT_CONTEXT_NOTE
