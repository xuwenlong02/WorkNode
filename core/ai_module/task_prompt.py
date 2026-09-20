"""Task selection and prompt formatting for AI; Markdown parsing stays in md_plugins."""
from dataclasses import replace
from core.md_plugins.task_list import (
    TaskEntry, STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_AI_DONE, STATUS_BLOCKED,
    STATUS_DONE, status_label, parse_task_sections, parse_tasklist_fences,
    strip_task_flow_refs,
)
from core.md_plugins.flowchart_ai import strip_flow_state_fences, strip_flowchart_fences


def tasks_for_ai(editor_text: str) -> list[TaskEntry]:
    """解析任务清单并做**投递前过滤**——AI 提示词里任务段的唯一入口。

    ``render_tasks_for_ai`` 是纯渲染器，剔除/剥净都发生在本函数（调用方一律
    ``render_tasks_for_ai(tasks_for_ai(text))``）：
    ① **本地执行（小括号）任务整条剔除**（用户原话「小括号就不要交给 AI 了」，
       连标题都不投递——它们由宿主本地执行：绑定的流水线 / 正文里的 exec 围栏）；
    ② 任务正文剥净：`@FLOW <名>` 行 / flowref 引用围栏 / flowchart_ai 定义围栏 /
       flow_status 清单围栏**一概整段剥离**（用户原话「流程定义也不能给 AI 模型
       作为提示词」）。
    普通任务（无引用、无流程围栏）的正文与解析结果逐字节一致。
    """
    tasks = list(parse_task_sections(editor_text)) + list(parse_tasklist_fences(editor_text))
    out: list[TaskEntry] = []
    for t in tasks:
        if t.local:
            continue
        body = strip_flow_state_fences(
            strip_flowchart_fences(strip_task_flow_refs(t.body))
        ).strip()
        out.append(replace(t, body=body))
    return out


def render_tasks_for_ai(tasks: list[TaskEntry]) -> str:
    """渲染为给 AI 的结构化任务列表（纯渲染器，不负责剔除/剥净）。

    未解决/进行中/阻塞任务是本次需要分析/解决的目标；AI完成任务标注
    待人工验证；已解决任务标注仅参考，不重复解决。投递侧的预处理全在
    ``flowchart_ai.tasks_for_ai``：**本地执行（小括号）任务整条剔除**、任务
    正文剥 `@FLOW` 行 / flowchart_ai 定义 / flow_status 清单围栏——调用方
    一律传 ``render_tasks_for_ai(tasks_for_ai(text))``，勿传生清单。
    """
    if not tasks:
        return "\n".join(["## 📋 任务列表", "（当前没有任务）"])

    def _group(statuses: tuple[str, ...]) -> list[TaskEntry]:
        return [t for t in tasks if t.status in statuses]

    pending = _group((STATUS_PENDING,))
    in_progress = _group((STATUS_IN_PROGRESS,))
    ai_done = _group((STATUS_AI_DONE,))
    blocked = _group((STATUS_BLOCKED,))
    done = _group((STATUS_DONE,))

    def _render(items: list[TaskEntry]) -> list[str]:
        parts = []
        for t in items:
            parts.append(f"\n### {t.title}")
            parts.append(f"@STATUS {status_label(t.status)}")
            if t.body:
                parts.append("")
                parts.append(t.body)  # 剥净在上游 tasks_for_ai 完成，见 docstring
        return parts

    parts: list[str] = ["## 📋 任务列表"]
    if pending:
        parts.append("\n以下任务**尚未解决**，是本次需要重点分析/解决的目标：")
        parts.extend(_render(pending))
    if in_progress:
        parts.append("\n以下任务**正在进行中**，继续推进直至完成：")
        parts.extend(_render(in_progress))
    if blocked:
        parts.append("\n以下任务**阻塞中**，优先分析阻塞原因并尝试解除：")
        parts.extend(_render(blocked))
    if ai_done:
        parts.append("\n以下任务**AI 已完成、待人工验证**，如用户未确认则保持现状：")
        parts.extend(_render(ai_done))
    if done:
        parts.append("\n以下任务**已解决**，仅作为背景参考，不要重复解决：")
        parts.extend(_render(done))
    return "\n".join(parts)

