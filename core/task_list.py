"""任务列表（schedule.md 内的 `####` 章节）解析与渲染。

纯逻辑模块，无 Qt 依赖。

格式约定（写在 schedule.md 的任意步骤内容中）：
    #### 📋 任务列表

    - [ ] 1. 修复登录 Bug

      | 接口 | 状态 |
      |---|---|
      | /login | 待验证 |

    - [▶] 2. 优化首页加载

      > 懒加载方案进行中

    - [✓] 3. 清理废弃代码

    <!-- /tasks -->

    这里是任务列表之后的普通正文，不再被吞进任务章节。

章节起点为任意 `####`（4 级）标题——`#### 📋 任务列表`、`#### 任务:`、
`#### PF review问题:` 均可，只要其内容里带任务勾选列表项就生效。
章节结束于下一个 `#{1,4}` 标题、显式结束标记 `<!-- /tasks -->`
（或 `<!-- /任务列表 -->`）或文件末尾；结束标记行本身留在普通内容里
（HTML 注释，预览时不可见）。

每个任务为一个勾选列表项，中括号内的字符表示状态：

    状态     写法（规范字符）   兼容别名
    未解决   - [ ] 标题        - [] 标题
    进行中   - [▶] 标题        - [~] / [⏳]
    AI完成   - [🤖] 标题        - [A] / [a]
    已完成   - [✓] 标题        - [x] / [X] / [✔] / [√]
    阻塞     - [!] 标题        - [⛔]

写回文件时一律用规范字符。任务正文为该列表项之后、下一个列表项之前的
任意 markdown（表格、代码块、文本、链接、图片等）。
`####`/`- [ ]` 不会被 schedule_parser 解析成树节点（树只认 `#{1,3}`），
因此任务列表与左侧任务树天然区分。
"""

from __future__ import annotations

import re
from dataclasses import dataclass

# 状态常量
STATUS_PENDING = "pending"
STATUS_IN_PROGRESS = "in_progress"
STATUS_AI_DONE = "ai_done"
STATUS_DONE = "done"
STATUS_BLOCKED = "blocked"

# 全部状态（展示/切换顺序：点击徽章按此循环）
STATUS_ALL = (
    STATUS_PENDING,
    STATUS_IN_PROGRESS,
    STATUS_AI_DONE,
    STATUS_DONE,
    STATUS_BLOCKED,
)

# 状态 → 中文标签
_STATUS_LABEL = {
    STATUS_PENDING: "未解决",
    STATUS_IN_PROGRESS: "进行中",
    STATUS_AI_DONE: "AI完成",
    STATUS_DONE: "已完成",
    STATUS_BLOCKED: "阻塞",
}

# 状态 → 写回文件用的规范中括号字符
_STATUS_MARK = {
    STATUS_PENDING: " ",
    STATUS_IN_PROGRESS: "▶",
    STATUS_AI_DONE: "🤖",
    STATUS_DONE: "✓",
    STATUS_BLOCKED: "!",
}

# 别名字符 → 状态（按此优先级识别；规范字符也在其中）
_MARK_ALIASES: tuple[tuple[str, str], ...] = (
    ("xX✓✔√", STATUS_DONE),
    ("!⛔", STATUS_BLOCKED),
    ("🤖Aa", STATUS_AI_DONE),
    ("▶~⏳", STATUS_IN_PROGRESS),
)

# 章节起始标题：任意 `####`（4 级）标题（`#### 📋 任务列表`、`#### 任务:`、`#### PF review问题:` 均可）
# 是否真的是任务列表，由后续是否出现任务勾选列表项决定（见 split_task_sections）
_SECTION_HEADING_RE = re.compile(r"^####\s+")
# 任务列表项：中括号内是状态字符（规范 + 别名），空中括号也算未解决
_TASK_ITEM_RE = re.compile(
    r"^\s*[-*]\s*\[([ xX✓✔√▶~⏳🤖Aa!⛔]*)\]\s*(.*)$"
)
# 结束章节的标题（下一级或更浅：1-4 级）
_SECTION_END_RE = re.compile(r"^#{1,4}\s")
# 显式章节结束标记：`<!-- /tasks -->` / `<!-- /任务列表 -->`（整行，写在围栏外）
_SECTION_END_MARKER_RE = re.compile(r"^<!--\s*/(?:tasks?|任务列表)\s*-->$")
# 代码围栏开始/结束行（用于跳过代码块内的伪标题/伪列表项）
_FENCE_RE = re.compile(r"^\s*(```+|~~~+)")
# ```tasklist``` 围栏开始行（info string 为 tasklist 时才识别为任务列表）
_TASKLIST_FENCE_RE = re.compile(r"^\s*`{3,}\s*tasklist\s*$")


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


def status_mark(status: str) -> str:
    """状态 → 规范中括号字符（未知值按未解决）。"""
    return _STATUS_MARK.get(status, " ")


def next_status(status: str) -> str:
    """点击状态徽章的循环顺序：未解决→进行中→AI完成→已完成→阻塞→未解决。"""
    if status not in STATUS_ALL:
        status = STATUS_PENDING
    idx = STATUS_ALL.index(status)
    return STATUS_ALL[(idx + 1) % len(STATUS_ALL)]


def _mark_to_status(mark: str) -> str:
    """中括号字符 → 状态（空/空白=未解决；多字符命中时按别名表优先级）。"""
    for chars, status in _MARK_ALIASES:
        if any(c in chars for c in mark):
            return status
    return STATUS_PENDING


@dataclass
class TaskEntry:
    """单个任务条目"""
    title: str = ""
    body: str = ""
    status: str = STATUS_PENDING
    order: int = 0


def split_task_sections(text: str) -> list[tuple[int, int]]:
    """定位所有任务列表章节的 [start, end) 行区间（闭区间语义）。

    规则：任何 `####`（4 级）标题，若其内容（到下一个 `#{1,4}` 标题、
    显式结束标记 `<!-- /tasks -->` 或 EOF 为止）中至少包含一个任务勾选
    列表项，即视为任务列表章节。因此标题文字不限：`#### 📋 任务列表`、
    `#### 任务:`、`#### PF review问题:` 等都可。结束标记行本身不属于章节
    （留在普通内容里，预览时是不可见的 HTML 注释）。
    代码围栏内的 `####` / `- [ ]` / `<!-- /tasks -->` 不计入。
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
        # 章节内容：直到下一个 `#{1,4}` 标题 / 结束标记 / EOF（围栏内不算）
        while i < n:
            s = lines[i]
            fence.update(s)
            if not fence.in_fence:
                if _SECTION_END_RE.match(s.strip()):
                    break
                if _SECTION_END_MARKER_RE.match(s.strip()):
                    break
                if _TASK_ITEM_RE.match(s):
                    has_item = True
            i += 1
        if has_item:
            sections.append((start, i))
    return sections


def parse_task_sections(text: str) -> list[TaskEntry]:
    """解析文本中所有任务章节，返回全部任务（按出现顺序）。

    每个任务为一个勾选列表项（状态字符见模块顶部表格）；任务的正文为该
    列表项之后、下一个列表项之前的所有行（保留空行，供 markdown 结构使用）。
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
                order += 1
                tasks.append(TaskEntry(
                    title=title,
                    body="\n".join(body_lines).strip(),
                    status=_mark_to_status(mark),
                    order=order,
                ))
            else:
                i += 1
    return tasks


def extract_tasklist_fences(text: str) -> list[tuple[int, int]]:
    """定位所有 ```tasklist``` 围栏的 [opener, closer] 行区间（含两侧围栏线）。

    opener = ` ```tasklist ` 起始行，closer = 其后的 ``` 关闭行（未闭合则到文件末尾）。
    正文区间为 [opener + 1, closer)，供 parse 与 strip 共用。普通 ```python``` 等
    围栏不受影响（info string 不是 tasklist）。
    """
    lines = text.splitlines()
    spans: list[tuple[int, int]] = []
    i = 0
    n = len(lines)
    while i < n:
        if _TASKLIST_FENCE_RE.match(lines[i]):
            opener = i
            i += 1
            while i < n and not _FENCE_RE.match(lines[i]):
                i += 1
            if i < n:
                spans.append((opener, i))  # i = 关闭围栏行
                i += 1
            else:
                spans.append((opener, n - 1))  # 未闭合：到文件末尾
                break
        else:
            i += 1
    return spans


def parse_tasklist_content(content: str) -> tuple[str, list[TaskEntry]]:
    """解析 ```tasklist``` 围栏的正文（不带围栏线），返回 (标题, 任务列表)。

    首非空行 = 标题，余下为任务勾选列表项；与 `####` 章节共用同一套
    parse_task_sections 解析。md_plugins.render_tasklist 也复用它。
    """
    lines = content.splitlines()
    heading = ""
    rest: list[str] = []
    for line in lines:
        if line.strip() and not heading:
            heading = line.strip()
            continue
        rest.append(line)
    section = f"#### {heading}\n\n" + "\n".join(rest)
    return heading, parse_task_sections(section)


def parse_tasklist_fences(text: str) -> list[TaskEntry]:
    """扫描全文的所有 ```tasklist``` 围栏，汇总其中任务（与 `####` 章节提取共享）。"""
    tasks: list[TaskEntry] = []
    for opener, closer in extract_tasklist_fences(text):
        _, found = parse_tasklist_content("\n".join(text.splitlines()[opener + 1:closer]))
        tasks.extend(found)
    return tasks


def toggle_task_status_in_text(text: str, title: str, new_status: str) -> str:
    """把指定任务的勾选状态切换为 new_status，返回新文本。

    找到该标题的任务列表项后，把中括号内容替换为该状态的规范字符
    （未解决=空格、进行中=▶、AI完成=🤖、已完成=✓、阻塞=!）；
    找不到则原样返回。已有别名（如 `[x]`/`[~]`）的旧文本仍能识别。
    """
    if new_status not in _STATUS_LABEL:
        new_status = STATUS_PENDING
    norm_title = title.strip()
    lines = text.splitlines()
    # 候选行：#### 章节（含标题行）+ ```tasklist``` 围栏正文（不含围栏线）
    cand_ranges = list(split_task_sections(text))
    for opener, closer in extract_tasklist_fences(text):
        cand_ranges.append((opener + 1, closer))
    for start, end in cand_ranges:
        for i in range(start, end):
            m = _TASK_ITEM_RE.match(lines[i])
            if m and m.group(2).strip() == norm_title:
                mark = status_mark(new_status)
                lines[i] = lines[i][:m.start(1)] + mark + lines[i][m.end(1):]
                return "\n".join(lines)
    return text


def render_tasks_for_ai(tasks: list[TaskEntry]) -> str:
    """渲染为给 AI 的结构化任务列表。

    未解决/进行中/阻塞任务是本次需要分析/解决的目标；AI完成任务标注
    待人工验证；已解决任务标注仅参考，不重复解决。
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
                parts.append(t.body)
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


def strip_task_sections(text: str) -> str:
    """从文本中剥离所有任务列表（`####` 章节 + ```tasklist``` 围栏），
    AI 提示词中单独注入时避免重复。"""
    sections = split_task_sections(text)
    fence_spans = extract_tasklist_fences(text)
    if not sections and not fence_spans:
        return text
    lines = text.splitlines()
    drop = set()
    for start, end in sections:
        drop.update(range(start, end))
    for opener, closer in fence_spans:
        drop.update(range(opener, closer + 1))
    return "\n".join(line for idx, line in enumerate(lines) if idx not in drop)
