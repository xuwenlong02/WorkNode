"""任务列表（schedule.md 内的 #### 📋 任务列表 章节）解析与渲染。

纯逻辑模块，无 Qt 依赖。

格式约定（写在 schedule.md 的任意步骤内容中）：
    #### 📋 任务列表

    - [ ] 1. 修复登录 Bug

      | 接口 | 状态 |
      |---|---|
      | /login | 待验证 |

    - [✓] 2. 优化首页加载

      > 已用懒加载解决

章节起点为任意 `####`（4 级）标题——`#### 📋 任务列表`、`#### 任务:`、
`#### PF review问题:` 均可，只要其内容里带勾选列表项就生效。
每个任务为一个勾选列表项 `- [ ] 标题`（未解决，中括号可为空 `- []`）
或 `- [✓] 标题`（已解决，打勾写 ✓，兼容旧写法 x/X/✔/√）。任务正文为该列表项之后到
下一个列表项之前的任意 markdown（表格、代码块、文本、链接、图片等）。
章节结束于下一个 `#{1,4}` 标题或文件末尾。`####`/`- [ ]` 不会被
schedule_parser 解析成树节点（树只认 `#{1,3}`），因此任务列表与左侧任务树天然区分。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# 状态常量
STATUS_PENDING = "pending"
STATUS_DONE = "done"

# 状态 → 中文标签
_STATUS_LABEL = {
    STATUS_PENDING: "未解决",
    STATUS_DONE: "已解决",
}

# 章节起始标题：任意 `####`（4 级）标题（`#### 📋 任务列表`、`#### 任务:`、`#### PF review问题:` 均可）
# 是否真的是任务列表，由后续是否出现 `- [ ]` / `- [✓]` 列表项决定（见 split_task_sections）
_SECTION_HEADING_RE = re.compile(r"^####\s+")
# 任务列表项：- [ ] / - [] 标题（未完成，中括号可为空） / - [✓] 标题（已完成，兼容 x/X/✔/√）
_TASK_ITEM_RE = re.compile(r"^\s*[-*]\s*\[([ xX✓✔√]*)\]\s*(.*)$")
# 结束章节的标题（下一级或更浅：1-4 级）
_SECTION_END_RE = re.compile(r"^#{1,4}\s")
# 代码围栏开始/结束行（用于跳过代码块内的伪标题/伪列表项）
_FENCE_RE = re.compile(r"^\s*(```+|~~~+)")


class _FenceState:
    """追踪是否处于代码围栏内，避免把代码块里的 `####`/`- [ ]` 误当章节/任务。"""

    def __init__(self) -> None:
        self.in_fence = False

    def update(self, line: str) -> bool:
        """根据当前行更新围栏状态，返回进入/退出围栏那一行是否为围栏线。"""
        if _FENCE_RE.match(line):
            self.in_fence = not self.in_fence
            return True
        return False


def status_label(status: str) -> str:
    """状态 → 中文标签（未知值按未解决）。"""
    return _STATUS_LABEL.get(status, "未解决")


@dataclass
class TaskEntry:
    """单个任务条目"""
    title: str = ""
    body: str = ""
    status: str = STATUS_PENDING
    order: int = 0


def split_task_sections(text: str) -> list[tuple[int, int]]:
    """定位所有任务列表章节的 [start, end) 行区间（闭区间语义）。

    规则：任何 `####`（4 级）标题，若其内容（到下一个 `#{1,4}` 标题或 EOF 为止）
    中至少包含一个任务勾选项 `- [ ]` / `- [✓]`，即视为任务列表章节。
    因此标题文字不限：`#### 📋 任务列表`、`#### 任务:`、`#### PF review问题:` 等都可。
    代码围栏内的 `####` / `- [ ]` 不计入（避免把示例代码误判为章节/任务）。
    """
    lines = text.splitlines()
    sections: list[tuple[int, int]] = []
    top = _FenceState()  # 全文级围栏追踪，避免代码块里的 `####` 被当成章节标题
    i = 0
    n = len(lines)
    while i < n:
        cur = lines[i]
        top.update(cur)
        if top.in_fence or not _SECTION_HEADING_RE.match(cur.strip()):
            i += 1
            continue
        start = i
        i += 1
        fence = _FenceState()
        has_item = False
        # 章节内容：直到下一个 `#{1,4}` 标题或 EOF（围栏内的 `#`/`- [ ]` 不算）
        while i < n:
            s = lines[i]
            fence.update(s)
            if not fence.in_fence:
                if _SECTION_END_RE.match(s.strip()):
                    break
                if _TASK_ITEM_RE.match(s):
                    has_item = True
            i += 1
        if has_item:
            sections.append((start, i))
    return sections


def parse_task_sections(text: str) -> list[TaskEntry]:
    """解析文本中所有任务章节，返回全部任务（按出现顺序）。

    每个任务为 `- [ ]` / `- []`（中括号可为空） / `- [✓]`（兼容 `[x]`/`[X]`）列表项；任务的正文为该列表项之后、
    下一个列表项之前的所有行（保留空行，供 markdown 结构使用）。
    """
    tasks: list[TaskEntry] = []
    order = 0
    for sec_start, sec_end in split_task_sections(text):
        section_lines = text.splitlines()[sec_start:sec_end]
        fence = _FenceState()
        i = 0
        n = len(section_lines)
        while i < n:
            cur = section_lines[i]
            if fence.update(cur):
                i += 1
                continue  # 围栏线本身不算任务
            m = _TASK_ITEM_RE.match(cur)
            if m and not fence.in_fence:
                title = m.group(2).strip()
                mark = m.group(1)
                i += 1
                body_lines: list[str] = []
                while i < n:
                    nxt = section_lines[i]
                    if not fence.in_fence and _TASK_ITEM_RE.match(nxt):
                        break
                    body_lines.append(nxt)
                    fence.update(nxt)
                    i += 1
                if not title:
                    continue  # 无标题的裸勾选不算任务
                status = STATUS_DONE if any(c in "xX✓✔√" for c in mark) else STATUS_PENDING
                order += 1
                tasks.append(TaskEntry(
                    title=title,
                    body="\n".join(body_lines).strip(),
                    status=status,
                    order=order,
                ))
            else:
                i += 1
    return tasks


def toggle_task_status_in_text(text: str, title: str, new_status: str) -> str:
    """把指定任务的勾选状态切换为 new_status（pending/done），返回新文本。

    找到该标题的任务列表项后，把 `- [ ]` 与 `- [✓]` 互换（打勾用 ✓，不沿用 ×）；
    找不到则原样返回。已有 `[x]`/`[X]` 的旧文本仍能识别为已完成。
    """
    if new_status not in _STATUS_LABEL:
        new_status = STATUS_PENDING
    norm_title = title.strip()
    lines = text.splitlines()
    for sec_start, sec_end in split_task_sections(text):
        for i in range(sec_start, sec_end):
            m = _TASK_ITEM_RE.match(lines[i])
            if m and m.group(2).strip() == norm_title:
                mark = "✓" if new_status == STATUS_DONE else " "
                lines[i] = lines[i][:m.start(1)] + mark + lines[i][m.end(1):]
                return "\n".join(lines)
    return text


def render_tasks_for_ai(tasks: list[TaskEntry]) -> str:
    """渲染为给 AI 的结构化任务列表。

    待解决任务作为本次分析/解决目标；已解决任务标注仅参考，不重复解决。
    """
    pending = [t for t in tasks if t.status != STATUS_DONE]
    done = [t for t in tasks if t.status == STATUS_DONE]

    parts: list[str] = ["## 📋 任务列表"]
    if not tasks:
        parts.append("（当前没有任务）")
        return "\n".join(parts)

    if pending:
        parts.append("\n以下任务**尚未解决**，是本次需要重点分析/解决的目标：")
        for t in pending:
            parts.append(f"\n### {t.title}")
            parts.append(f"@STATUS {status_label(t.status)}")
            if t.body:
                parts.append("")
                parts.append(t.body)
    if done:
        parts.append("\n以下任务**已解决**，仅作为背景参考，不要重复解决：")
        for t in done:
            parts.append(f"\n### {t.title}")
            parts.append(f"@STATUS {status_label(t.status)}")
            if t.body:
                parts.append("")
                parts.append(t.body)
    return "\n".join(parts)


def strip_task_sections(text: str) -> str:
    """从文本中剥离所有 `#### 📋 任务列表` 章节（AI 提示词中单独注入时避免重复）。"""
    sections = split_task_sections(text)
    if not sections:
        return text
    lines = text.splitlines()
    drop = set()
    for start, end in sections:
        drop.update(range(start, end))
    return "\n".join(line for idx, line in enumerate(lines) if idx not in drop)
