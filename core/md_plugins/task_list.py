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

**本地执行**任务用小括号家族（状态字符放括号内，五态/别名与中括号完全
一致，空括号=未解决）：

    - ( ) 标题     未解决（未执行）
    - (▶) 标题     进行中（本地执行链已起跑）
    - (✓) 标题     已完成（全部本地命令跑完）

小括号 = 宿主本地执行（绑定的流水线 / 正文里的 exec 围栏），**整条不提交
给 AI**（`flowchart_ai.tasks_for_ai` 剔除）。

写回文件时一律用规范字符（两种括号形态各自保留，写状态不换括号）。任务正文为该列表项之后、下一个列表项之前的
任意 markdown（表格、代码块、文本、链接、图片等）。
`####`/`- [ ]` 不会被 schedule_parser 解析成树节点（树只认 `#{1,3}`），
因此任务列表与左侧任务树天然区分。
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from core.markdown.fences import FenceState as _FenceState

# 状态常量
STATUS_PENDING = "pending"
STATUS_IN_PROGRESS = "in_progress"
STATUS_AI_DONE = "ai_done"
STATUS_DONE = "done"
STATUS_BLOCKED = "blocked"

# 全部状态（展示/切换顺序：点击徽章按此循环；中括号/小括号两家族共用）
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

# 状态 → 写回文件用的规范括号内字符（中括号/小括号同用）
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
    r"^\s*[-*]\s*\[([ xX✓✔√▶~⏳🤖Aa!⛔]*)\]\s*(?P<title>.*)$"
)
# 本地执行任务：小括号家族，状态字符放括号内（五态/别名与中括号一致，
# 空括号=未解决；`(` 不在中括号字符类里，两种形态无交叠）。
# 「小括号就不要交给 AI」——由宿主本地执行，flowchart_ai.tasks_for_ai 整条剔除。
_LOCAL_TASK_ITEM_RE = re.compile(
    r"^\s*[-*]\s*\(([ xX✓✔√▶~⏳🤖Aa!⛔]*)\)\s*(?P<title>.*)$"
)


def match_task_item(line: str) -> re.Match | None:
    """一行 → 任务列表项的 Match（中括号在前、小括号在后；都不是返回 None）。

    调用方以 ``m.re is _LOCAL_TASK_ITEM_RE`` 判定小括号（本地执行）形态；
    两种形态 group(1)（括号内字符）与 group("title")（标题）语义一致，
    切片写回天然通用（`[`/`]`、`(`/`)` 在切片两侧自动保留）。
    章节识别/条目切分/正文边界/状态写回共用——只认中括号会把 `- ()` 行
    漏成普通正文（纯本地任务的章节甚至不会被识别成任务列表）。
    """
    m = _TASK_ITEM_RE.match(line)
    if m is not None:
        return m
    return _LOCAL_TASK_ITEM_RE.match(line)


def _is_task_item(line: str) -> bool:
    """该行是否为任务列表项（中括号 `- [x]` 或小括号 `- ( )` 本地执行）。"""
    return match_task_item(line) is not None
# 结束章节的标题（下一级或更浅：1-4 级）
_SECTION_END_RE = re.compile(r"^#{1,4}\s")
# 显式章节结束标记：`<!-- /tasks -->` / `<!-- /任务列表 -->`（整行，写在围栏外）
_SECTION_END_MARKER_RE = re.compile(r"^<!--\s*/(?:tasks?|任务列表)\s*-->$")
# 代码围栏开始行（捕获反引号/波浪号那一串，供 _FenceState 做等长匹配）
_FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})")
# ```tasklist``` 围栏开始行（info string 为 tasklist 时才识别为任务列表）。
# 可带参数区/裸名 info string：```tasklist { name: "标题" }（与 flowchart 同款，
# 标题写在 info string、不占正文首行）；`(?!\w)` 挡住 ```tasklistfoo 这类伪名。
_TASKLIST_FENCE_OPEN_RE = re.compile(
    r"^[ \t]*(?P<mark>`{3,})[ \t]*tasklist(?P<args>(?!\w)[^\r\n]*)$"
)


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
    """括号内字符 → 状态（空/空白=未解决；多字符命中时按别名表优先级）。"""
    for chars, status in _MARK_ALIASES:
        if any(c in chars for c in mark):
            return status
    return STATUS_PENDING


def parse_task_line(line: str) -> tuple[str, str] | None:
    """一行任务列表项 → ``(状态标记原文, 标题)``；不是任务项返回 None。

    供 ```` ```tasklist ```` 之外的**其他载体**复用同一套勾选语法
    （flowchart_ai 的 flow_status 清单围栏就是这里）——**只认中括号**：
    小括号本地执行家族是任务列表独有的语法，不进其他载体。
    """
    m = _TASK_ITEM_RE.match(line)
    if m is not None:
        return m.group(1), m.group("title").strip()
    return None


def replace_task_mark(line: str, new_status: str) -> str:
    """把一行任务列表项的状态标记换成该状态的规范写法（非任务行原样返回）。

    中括号/小括号两种形态通用：group(1) 都是括号内字符，`[`/`]`、`(`/`)`
    在切片两侧自动保留——`- ( )` 换进行中得 `- (▶)`、`- [x]` 换已完成得
    `- [✓]`。**写状态不换括号形态**（本地与否由写法本身表达）。
    """
    m = match_task_item(line)
    if m is None:
        return line
    return line[: m.start(1)] + status_mark(new_status) + line[m.end(1):]


@dataclass
class TaskEntry:
    """单个任务条目"""
    title: str = ""
    body: str = ""
    status: str = STATUS_PENDING
    order: int = 0
    local: bool = False  # 小括号家族（本地执行，整条不投递给 AI）


# ———— `@FLOW <流水线名>`：任务正文里引用一条 flowchart_ai 流水线 ————
# 整行匹配（`@FLOWX` / 行中提及都不算），名称取冒号后全部内容（可含空格/中文）。
# 放在 task_list 而非 flowchart_ai：本模块**不依赖** flowchart_ai，避免循环导入；
# 流水线侧要按名找任务时反向 import 这里（见 flowchart_ai.resolve_pipeline_goal）。
_FLOW_REF_RE = re.compile(r"^[ \t]*@FLOW[ \t]+(?P<name>.+?)[ \t]*$", re.IGNORECASE)


def parse_flow_ref(body: str) -> str | None:
    """取任务正文里首个 `@FLOW <名称>` 的流水线名（没有则 None）。"""
    if not body:
        return None
    for line in body.splitlines():
        m = _FLOW_REF_RE.match(line)
        if m:
            name = m.group("name").strip()
            if name:
                return name
    return None


def strip_flow_ref(body: str) -> str:
    """去掉正文里的 `@FLOW <名称>` 行（其余正文与行尾换行逐字保留）。"""
    if not body:
        return body
    return "".join(
        ln for ln in body.splitlines(keepends=True)
        if not _FLOW_REF_RE.match(ln.rstrip("\r\n"))
    )


# ———— ```flowref 围栏：引用流水线的新形态（@FLOW 的围栏版，任意位置可用）————
# info = `flowref`，参数区 `{ name: "X", task: "T" }`（task 可选，显式指定
# 状态归属的任务标题）；也宽容裸名 ```flowref X。与 @FLOW 同理放在本模块：
# 不依赖 flowchart_ai（避免循环导入）。参数解析惰性 import
# `core.md_plugins.params`（围栏插件代码一律住 md_plugins 包内）——
# 本模块被包内 builtins 顶层引用，顶层 import 会与包 `__init__` 成环，
# 函数体内导入时包必已就绪，任意 import 顺序安全。
_FLOWREF_FENCE_OPEN_RE = re.compile(
    r"^[ \t]*(?P<mark>`{3,})[ \t]*flowref(?P<args>[^\r\n]*)$", re.IGNORECASE
)
# 容器围栏（tasklist）开行：其正文会被递归渲染，正文里的 flowref 是真引用，
# 文档级扫描要**递归进去**（@FLOW 行没有围栏边界、从不漏，flowref 不能比它差）。
_FLOWREF_CONTAINER_OPEN_RE = re.compile(
    r"^[ \t]*(?P<mark>`{3,})[ \t]*tasklist[^\r\n]*$", re.IGNORECASE
)
# task_item_titles 用的宽容围栏开行（允许缩进）：任务正文里的嵌套围栏
# （exec/flow_status 等）通常随任务条目缩进，行首锚定的 _FENCE_OPEN_RE 认不出
# 它们——围栏里的 ``- [ ]`` 行（清单节点/命令输出）会污染「最近任务标题」索引。
# 容器（tasklist）检查在先，tasklist 开行不会落进这条分支。
_TOLERANT_FENCE_OPEN_RE = re.compile(r"^[ \t]*(?P<mark>`{3,}|~{3,})")


def _scan_flowref_fences(lines: list[str]) -> list[tuple[int, int, str, str, str]]:
    """扫出 body 里所有 flowref 围栏 → ``[(起始行, 结束行含closer, name, task, 私有提示词)]``。

    嵌套感知（`_FenceState` 同款规则）：非容器围栏内部不识别——任务卡片里
    嵌套的 exec 围栏正文不会被误判；**tasklist 容器例外**：正文递归扫描
    （载体正文里的 flowref 是真引用）。flowref 恒用 3 反引号，
    载体（tasklist）装载它时升到 ≥4，故等长裸行即闭合；未闭合退到正文
    末尾（与 `extract_tasklist_fences` 一致）。**私有提示词** = opener 与
    closer 之间的围栏正文（strip 后为空记 ""）——执行时作为该调用处的
    「本次目标」，只归这个站点（见 `flowref_site_prompts`）。
    """
    from core.md_plugins.params import parse_info_rest  # 惰性：防与包 __init__ 成环

    hits: list[tuple[int, int, str, str, str]] = []
    state = _FenceState()
    i, n = 0, len(lines)
    while i < n:
        line = lines[i].rstrip("\r\n")
        if state.in_fence:
            state.update(line)
            i += 1
            continue
        m = _FLOWREF_FENCE_OPEN_RE.match(line)
        if m is None:
            cm = _FLOWREF_CONTAINER_OPEN_RE.match(line)
            if cm is not None:
                # tasklist 容器：找闭合行，正文递归；行号按容器内偏移回填
                mark = cm.group("mark")
                j = i + 1
                while j < n and lines[j].strip() != mark:
                    j += 1
                inner = _scan_flowref_fences(lines[i + 1: j])
                hits.extend(
                    (s + i + 1, e + i + 1, nm, tk, ct) for s, e, nm, tk, ct in inner
                )
                i = j + 1
                continue
            state.update(line)
            i += 1
            continue
        mark = m.group("mark")
        j = i + 1
        while j < n and lines[j].strip() != mark:
            j += 1
        end = min(j, n - 1)
        try:
            params, raw = parse_info_rest(m.group("args"))
        except ValueError:
            i = end + 1
            continue
        name = str(params.get("name") or "").strip()
        task = str(params.get("task") or "").strip()
        prompt = "\n".join(ln.strip() for ln in lines[i + 1: j]).strip()
        hits.append((i, end, name, task, prompt))
        i = end + 1
        state = _FenceState()
    return hits


def find_task_flow_ref(body: str) -> tuple[str, str] | None:
    """任务正文里首个流水线引用 → ``(流水线名, 显式任务标题)``。

    先查 ```flowref 围栏（`task` 参数即显式标题，没有则 ""），再回落
    `@FLOW <名称>` 行（无显式标题恒 ""）。没有引用返回 None。显式标题
    优先于卡片标题作为状态键的 task 维度（见围栏插件文档 §4.8）。
    """
    if not body:
        return None
    lines = [ln.rstrip("\r\n") for ln in body.splitlines()]
    for _start, _end, name, task, _prompt in _scan_flowref_fences(lines):
        if name:
            return name, task
    legacy = parse_flow_ref(body)
    if legacy:
        return legacy, ""
    return None


def strip_task_flow_refs(body: str) -> str:
    """剥掉正文里两类流水线引用：```flowref 围栏整块 + `@FLOW <名称>` 行。

    其余正文与行尾换行逐字保留（对齐 `strip_flow_ref` 的 keepends 语义）。
    """
    if not body:
        return body
    lines = body.splitlines(keepends=True)
    hits = _scan_flowref_fences([ln.rstrip("\r\n") for ln in lines])
    drop: set[int] = set()
    for start, end, _name, _task, _prompt in hits:
        drop.update(range(start, end + 1))
    kept = [
        ln for idx, ln in enumerate(lines)
        if idx not in drop and not _FLOW_REF_RE.match(ln.rstrip("\r\n"))
    ]
    return "".join(kept)


def document_flow_refs(text: str) -> list[tuple[str, str]]:
    """整篇文档里所有流水线引用 → ``[(流水线名, 显式任务标题), ...]``（文档序）。

    flowref 围栏与 `@FLOW <名称>` 行两类站点都收（@FLOW 恒无显式标题）；
    供定义块「有没有被引用」提示使用。要行号/站点类别的 heavier 扫描走
    ``document_flow_sites``。
    """
    if not text:
        return []
    lines = [ln.rstrip("\r\n") for ln in text.splitlines()]
    refs: list[tuple[str, str]] = []
    hit_lines: set[int] = set()
    for start, end, name, task, _prompt in _scan_flowref_fences(lines):
        hit_lines.update(range(start, end + 1))
        if name:
            refs.append((name, task))
    for idx, line in enumerate(lines):
        if idx in hit_lines:
            continue
        m = _FLOW_REF_RE.match(line)
        if m and m.group("name").strip():
            refs.append((m.group("name").strip(), ""))
    return refs


def flowref_fence_spans(text: str) -> list[tuple[int, int, str, str, str]]:
    """整篇文档的 ```flowref 围栏 → ``[(开行, 闭行含closer, 名称, 显式task, 私有提示词)]``（文档序）。

    tasklist 载体正文里的也收（递归，行号为绝对值）；非容器围栏内部不识别。
    ``document_flow_sites`` 与 ``flowchart_ai.strip_flowref_fences`` 共用，
    勿再抄第三份扫描。
    """
    if not text:
        return []
    return _scan_flowref_fences([ln.rstrip("\r\n") for ln in text.splitlines()])


def document_flow_sites(text: str) -> list[tuple[str, str, str, int, int]]:
    """整篇文档的流水线引用站点（文档序）→ ``(名称, 状态键task, kind, 站点行, 插入行)``。

    - ``状态键task``：flowref 显式 ``task`` 参数 > 所在任务标题（无显式 task 且
      站点在任务正文里）> ``""``（散文默认调用处）；``@FLOW`` 行恒为所在任务标题。
    - ``kind``：``"task"`` = 状态键非空（任务绑定调用处——显式 task 或在任务
      正文里），``"prose"`` = ``""``-键默认调用处（含不在任何任务正文里的
      散文 ``@FLOW``，与旧版物化「插在引用行后」的归属一致）。
    - ``站点行`` = ``@FLOW`` 行 / flowref 开行（0-based）；``插入行`` = 状态清单块
      要插到哪一行之后（``@FLOW`` 行本身 / flowref 闭合行）。

    围栏态感知：非 tasklist 容器的围栏内部不识别（exec 里的字面 ``@FLOW`` 不算
    引用、``flow_status`` 清单围栏里的 ``- [ ]`` 行不污染「当前任务」追踪——
    这是 insert 物化定位的已知噪声源）；tasklist 载体正文照扫（任务正文里的
    引用是真引用）。当前任务追踪用 ``match_task_item``（中括号 + 小括号都认）。
    """
    lines = [ln.rstrip("\r\n") for ln in (text or "").splitlines()]
    n = len(lines)
    if not n:
        return []

    # 1) flowref 围栏（文档序，tasklist 载体递归，行号绝对）
    ref_hits = _scan_flowref_fences(lines)
    ref_open: dict[int, tuple[int, str, str]] = {}
    ref_inside: set[int] = set()
    for start, end, name, task, _prompt in ref_hits:
        ref_open[start] = (end, name, task)
        ref_inside.update(range(start, end + 1))

    # 2) 任务正文区间（tasklist 载体正文 ∪ #### 章节）→ 每行「当前任务」与在区标记。
    #    区间按 (start, end) 升序处理、后写覆盖：嵌套（章节里含 tasklist 载体）时
    #    内层赢。区间内的**普通围栏整段跳过**——flow_status 清单里的 `- [ ]` 节点行
    #    不污染「当前任务」追踪（旧版单遍扫描的已知噪声）；tasklist 载体正文由
    #    自己的区间随后覆盖，不受影响。
    zone_mask = [False] * n
    current_at = [""] * n
    zones = [(opener + 1, closer) for opener, closer in extract_tasklist_fences(text)]
    zones += split_task_sections(text)
    for zstart, zend in sorted(zones):
        current = ""
        idx = zstart
        stop = min(zend, n)
        while idx < stop:
            fm = _FENCE_OPEN_RE.match(lines[idx])
            if fm is not None:
                # 跳到等长裸闭合行之后（未闭合退到区间外，与既有围栏约定一致）
                mark = fm.group(1)
                j = idx + 1
                while j < n and lines[j].strip() != mark:
                    j += 1
                if idx in ref_open:
                    # flowref 开行本身是引用**站点**：整段跳过（防清单行污染
                    # 追踪）的同时要把「当前任务」留给它——否则 tasklist 载体
                    # 里的**顶格** flowref 永远拿不到隐式任务归属、键退化成
                    # 散文 ""（缩进过的 flowref 不被 _FENCE_OPEN_RE 命中、天然
                    # 走逐行路径；两种写法必须同键，否则物化找不到站点、任务
                    # 卡片 ▶ 一点就被「找不到引用」拒掉）
                    zone_mask[idx] = True
                    current_at[idx] = current
                idx = j + 1
                continue
            zone_mask[idx] = True
            hit = match_task_item(lines[idx])
            if hit is not None:
                current = hit.group("title").strip()
            current_at[idx] = current
            idx += 1

    # 3) @FLOW 行（围栏态感知：普通围栏内部整段跳过；tasklist 载体递归其正文；
    #    flowref 围栏行已被 1) 认领、其内部的字面 @FLOW 不算）
    at_sites: list[tuple[int, str, str, str, int, int]] = []

    def _scan_atflow(seg: list[str], off: int) -> None:
        i, m = 0, len(seg)
        while i < m:
            line = seg[i]
            abs_i = i + off
            if abs_i in ref_inside:
                i += 1
                continue
            mref = _FLOW_REF_RE.match(line)
            if mref is not None and mref.group("name").strip():
                key = current_at[abs_i]
                at_sites.append(
                    (abs_i, mref.group("name").strip(), key,
                     "task" if key else "prose", abs_i, abs_i)
                )
                i += 1
                continue
            cm = _FLOWREF_CONTAINER_OPEN_RE.match(line)
            if cm is not None:
                mark = cm.group("mark")
                j = i + 1
                while j < m and seg[j].strip() != mark:
                    j += 1
                _scan_atflow(seg[i + 1: j], off + i + 1)
                i = j + 1
                continue
            fm = _FENCE_OPEN_RE.match(line)
            if fm is not None:
                mark = fm.group(1)
                j = i + 1
                while j < m and seg[j].strip() != mark:
                    j += 1
                i = j + 1
                continue
            i += 1

    _scan_atflow(lines, 0)

    # 4) flowref 站点归属（显式 task > 所在任务标题 > ""）+ 合并 @FLOW，按站点行排序
    sites: list[tuple[int, str, str, str, int, int]] = []
    for start, (end, name, task) in ref_open.items():
        if not name:
            continue
        if task:
            key = task
        elif zone_mask[start] and current_at[start]:
            key = current_at[start]
        else:
            key = ""
        sites.append((start, name, key, "task" if key else "prose", start, end))
    sites.extend(at_sites)
    sites.sort(key=lambda s: s[0])
    return [(nm, key, kind, line, ins) for _s, nm, key, kind, line, ins in sites]


def flowref_site_prompts(text: str) -> list[tuple[str, str, str]]:
    """带**私有提示词**（```flowref 围栏正文非空）的引用站点 → ``(名称, 状态键task, 提示词)``（文档序）。

    状态键与 ``document_flow_sites`` **同源同语义**（显式 ``task`` 参数 > 所在
    任务标题 > ``""``）——键的计算直接复用它（按 flowref 开行对齐），勿在此
    内联第二份任务追踪扫描；围栏正文取自 ``flowref_fence_spans``。``@FLOW``
    行站点没有围栏正文、天然不在此列。供执行链解析「本次目标」的私有提示词
    （``flowchart_ai.resolve_pipeline_goal`` ② / ``flowref_private_prompt``）。
    """
    contents: dict[int, tuple[str, str]] = {}
    for start, _end, name, _task, prompt in flowref_fence_spans(text):
        contents[start] = (name, prompt)
    out: list[tuple[str, str, str]] = []
    for nm, key, _kind, line, _ins in document_flow_sites(text):
        hit = contents.get(line)  # flowref 站点的「站点行」= 开行；@FLOW 行取不到
        if hit is not None and hit[0] == nm and hit[1]:
            out.append((nm, key, hit[1]))
    return out


def task_item_titles(text: str) -> dict[int, str]:
    """围栏感知的全文档任务条目行 → ``{行号(0-based): 标题}``。

    ``match_task_item`` 本身无围栏感知，直接全扫会把 ```flow_status 清单 /
    exec 输出里的 ``- [ ]`` 方括号行也当任务。本函数只认**围栏外**与
    **tasklist 载体正文里**的条目行（#### 章节的任务条目天然在围栏外、
    直接识别；tasklist 载体正文递归进去，嵌套的其它围栏仍整段跳过）。
    供「最近任务标题」类就近解析使用（``flowchart_ai.resolve_pipeline_session_title``）。
    """
    lines = [ln.rstrip("\r\n") for ln in (text or "").splitlines()]
    n = len(lines)
    out: dict[int, str] = {}

    def _walk(start: int, stop: int) -> None:
        idx = start
        while idx < stop:
            line = lines[idx]
            cm = _FLOWREF_CONTAINER_OPEN_RE.match(line)
            if cm is not None:
                # tasklist 载体：正文里的任务条目是真任务，递归（嵌套的
                # 非容器围栏由下面的跳过分支处理）
                mark = cm.group("mark")
                j = idx + 1
                while j < n and lines[j].strip() != mark:
                    j += 1
                _walk(idx + 1, min(j, stop))
                idx = j + 1
                continue
            fm = _TOLERANT_FENCE_OPEN_RE.match(line)
            if fm is not None:
                mark = fm.group("mark")
                j = idx + 1
                while j < n and lines[j].strip() != mark:
                    j += 1
                idx = j + 1
                continue
            hit = match_task_item(line)
            if hit is not None:
                out[idx] = hit.group("title").strip()
            idx += 1

    _walk(0, n)
    return out


def find_task_for_flow(
    tasks: list[TaskEntry], name: str, task_title: str = ""
) -> TaskEntry | None:
    """在任务列表里找绑定指定流水线的任务（名称按去空白精确比较）。

    引用形态双识别：```flowref 围栏与 `@FLOW` 行（见 `find_task_flow_ref`）。
    ``task_title`` 为空 → 取首个绑定该流水线的任务（块头 ▶ 无标题时的回退
    语义，``_pipeline_bound_task_title`` 依赖它，勿改成精确匹配）；非空 →
    要求**流水线名 + 任务标题双命中**（flowref 显式 task 参数优先于卡片
    标题参与匹配），未命中返回 None、**不回退首个**——回退会把「点第二个
    任务 ▶ 却跑第一个任务内容」的 bug 请回来（goal 组装侧据此落到围栏
    标题分支，见 resolve_pipeline_goal）。
    """
    target = (name or "").strip()
    if not target:
        return None
    want = (task_title or "").strip()
    for t in tasks:
        ref = find_task_flow_ref(t.body)
        if ref is None or ref[0] != target:
            continue
        if want and (ref[1] or t.title) != want:
            continue
        return t
    return None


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
                if _is_task_item(s):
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
            m = match_task_item(cur) if not fence.in_fence else None
            if m is not None:
                is_local = m.re is _LOCAL_TASK_ITEM_RE
                mark, title = m.group(1), m.group("title").strip()
                i += 1
                body_lines: list[str] = []
                while i < n:
                    nxt = section_lines[i]
                    if not fence.in_fence and match_task_item(nxt) is not None:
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
                    local=is_local,
                ))
            else:
                i += 1
    return tasks


def extract_tasklist_fences(text: str) -> list[tuple[int, int]]:
    """定位所有 ```tasklist``` 围栏的 [opener, closer] 行区间（含两侧围栏线）。

    opener = ` ```tasklist ` 起始行（可带参数区/裸名 info string：
    `` ```tasklist { name: "标题" } ``），closer = 其后的**等长**关闭行（未闭合则到
    文件末尾）。正文区间为 [opener + 1, closer)，供 parse 与 strip 共用。普通
    ```python``` 等围栏不受影响（info string 不是 tasklist）。

    **关闭判据是「裸的、等长的同种反引号行」**（与 ``_FenceState`` / ``_PLUGIN_FENCE_RE`` /
    ``flowchart_ai._find_fences`` 同一条规则），故 4 反引号载体里嵌套的 3 反引号块
    （`flow_status` 状态清单）不会被误当关闭行、把载体提前截断。
    """
    lines = text.splitlines()
    spans: list[tuple[int, int]] = []
    i = 0
    n = len(lines)
    while i < n:
        m = _TASKLIST_FENCE_OPEN_RE.match(lines[i])
        if m is not None:
            mark = m.group("mark")
            opener = i
            i += 1
            while i < n and lines[i].strip() != mark:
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


def fence_mark_len(text: str) -> int:
    """一段围栏文本**首行**的反引号个数（不是围栏 → 0）。"""
    for line in text.splitlines():
        if not line.strip():
            continue
        m = _FENCE_OPEN_RE.match(line.strip())
        return len(m.group(1)) if m else 0
    return 0


def widen_tasklist_carrier_at(text: str, line_index: int, inner_mark_len: int) -> str:
    """把**包住第 line_index 行**的 ```tasklist 载体围栏加宽到严格大于 ``inner_mark_len``。

    必须在往任务正文里插一个 ``inner_mark_len`` 个反引号的围栏**之前**调用：等长
    嵌套在 Markdown 语法层无法区分，内层的闭合行会被当成载体自己的结束行，把任务
    正文提前截断（反引号方向见 CLAUDE.md #12）。载体本来就够宽 / 该行不在任何载体
    里 / 没有载体 → 原样返回（幂等，可重复调用）。

    只改开行与真正的闭行两处，正文逐字保留，**行数不变**（故调用方拿到的行号仍有效）。
    """
    if inner_mark_len <= 0:
        return text
    plain = text.splitlines()
    if not (0 <= line_index < len(plain)):
        return text
    for opener, closer in extract_tasklist_fences(text):
        if not (opener < line_index < closer):
            continue
        m = _TASKLIST_FENCE_OPEN_RE.match(plain[opener])
        if m is None:
            return text
        mark = m.group("mark")
        if len(mark) > inner_mark_len:
            return text  # 已经够宽（外层反引号严格多于内层即可）
        wider = "`" * (inner_mark_len + 1)
        kept = text.splitlines(keepends=True)

        def _bump(idx: int) -> None:
            if not (0 <= idx < len(plain)):
                return
            line = plain[idx]
            ending = kept[idx][len(line):]
            kept[idx] = line.replace(mark, wider, 1) + ending

        _bump(opener)  # 开行形如 ```tasklist（带 info string），无脑换那一串
        if 0 <= closer < len(plain) and plain[closer].strip() == mark:
            _bump(closer)  # 只有「裸的等长闭行」才是真闭行；未闭合载体不动末行
        return "".join(kept)
    return text


def tasklist_head_title(opener_line: str) -> str:
    """从 tasklist 参数区读取标题；非法参数或未指定标题返回空串。"""
    m = _TASKLIST_FENCE_OPEN_RE.match(opener_line)
    if m is None:
        return ""
    from core.md_plugins.params import parse_info_rest  # 惰性：防与包 __init__ 成环

    try:
        params, raw = parse_info_rest(m.group("args") or "")
    except ValueError:
        return ""
    if params:
        return str(params.get("name") or "").strip()
    return ""


def parse_tasklist_content(content: str, name: str = "") -> tuple[str, list[TaskEntry]]:
    """标题只能来自 name 参数；未指定时使用默认标题，正文必须从任务开始。"""
    heading = (name or "").strip()
    if heading:
        section = f"#### {heading}\n\n" + content
        return heading, parse_task_sections(section)
    lines = content.splitlines()
    rest: list[str] = []
    for line in lines:
        if line.strip() and not heading:
            if match_task_item(line):
                heading = "任务列表"
                rest.append(line)
                continue
            raise ValueError('不支持 tasklist 正文首行标题，请使用 tasklist { name: "标题" }')
        rest.append(line)
    section = f"#### {heading}\n\n" + "\n".join(rest)
    return heading, parse_task_sections(section)


def parse_tasklist_fences(text: str) -> list[TaskEntry]:
    """提取有效 tasklist 任务；旧裸参数和正文标题不参与任务执行。"""
    lines = text.splitlines()
    tasks: list[TaskEntry] = []
    for opener, closer in extract_tasklist_fences(text):
        from core.md_plugins.params import parse_info_rest
        try:
            parse_info_rest(_TASKLIST_FENCE_OPEN_RE.match(lines[opener]).group('args'))
        except ValueError:
            continue
        title = tasklist_head_title(lines[opener])
        try:
            _, found = parse_tasklist_content(
                "\n".join(lines[opener + 1:closer]), title
            )
        except ValueError:
            continue
        tasks.extend(found)
    return tasks


def toggle_task_status_in_text(text: str, title: str, new_status: str) -> str:
    """把指定任务的勾选状态切换为 new_status，返回新文本。

    找到该标题的任务列表项后，经 ``replace_task_mark`` 换成该状态的规范写法
    （未解决=空格、进行中=▶、AI完成=🤖、已完成=✓、阻塞=!；小括号本地执行
    家族写回时**保留括号形态**、只换括号内字符）；找不到则原样返回。已有
    别名（如 `[x]`/`[~]`/`- ( )`）的旧文本仍能识别。

    **行尾换行逐字保留**（``splitlines(keepends=True)`` 取值、只替换行内内容）——
    用 ``"\\n".join(splitlines())`` 会吃掉文件末尾的换行，每次切任务状态都造成一次
    无谓的文件改动（与 ``flowchart_ai.update_flow_state_in_text`` 同款坑，勿回退）。
    """
    if new_status not in _STATUS_LABEL:
        new_status = STATUS_PENDING
    norm_title = title.strip()
    plain = text.splitlines()          # 供匹配（不含行尾，_TASK_ITEM_RE 的 $ 才对得上）
    kept = text.splitlines(keepends=True)   # 供写回（保住行尾 \r\n / \n）
    # 候选行：#### 章节（含标题行）+ ```tasklist``` 围栏正文（不含围栏线）
    cand_ranges = list(split_task_sections(text))
    for opener, closer in extract_tasklist_fences(text):
        cand_ranges.append((opener + 1, closer))
    for start, end in cand_ranges:
        # 围栏内的 `- [x] …` 不是任务（如任务正文里嵌套的 `flow_status` 节点状态清单、
        # ```gitbash``` 代码块）——与 parse_task_sections 的判据保持一致，勿省。
        fence = _FenceState()
        for i in range(start, end):
            if not fence.in_fence:
                m = match_task_item(plain[i])
                if m is not None and m.group("title").strip() == norm_title:
                    line = plain[i]
                    ending = kept[i][len(line):]   # 行尾换行（可能为空）
                    # 写回统一走 replace_task_mark：不认识的括号形态直拼
                    # status_mark 会把 `- ( )` 写成错误的 `- [ ]`
                    kept[i] = replace_task_mark(line, new_status) + ending
                    return "".join(kept)
            fence.update(plain[i])
    return text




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
