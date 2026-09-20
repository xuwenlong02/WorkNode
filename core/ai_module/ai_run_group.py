"""AI 输出「按 run 分组」的标记与切片（纯逻辑，零 Qt/WebEngine 依赖）。

同项目内允许并发 AI run（多个普通 run、多条流水线）后，它们共享同一个 AI 输出页、
输出在线性文本里交错。本模块负责把这些交错流还原成**可分辨的分组**：

每个 run 往输出文本里写一行**归属标记**，结束时补一行**结束标记**：

    <!-- AI_RUN:<group_id>|<label>|<color_idx> -->
    ...该 run 的输出...
    <!-- /AI_RUN done -->

⚠️ 开标记是**「此后归属该 run」的切换声明**，不是「本次 run 开场」——实时路径
每次内容归属变化都会补写一行（同一条 run 连续输出只写一次），故同 id 标记会在
文本里反复出现。这是**正确性要求**：并发 run 的真实输出是交错的（A1 B1 A2），
只写一行开场标记的话，文本自身就无从判断 A2 属于 A，重渲/重开项目会把 A2 挂进
B 组（实测的渲染错乱）。`_scan` 因此「按最近一个开标记归属 + 同名分组合并到首次
出现处」，两条渲染路径才给出同一个结果。写入方见
``ui/markdown_preview.py`` 的 ``_switch_run_marker``。

标记与结束标记之间没有任何内容时也允许（该 run 起跑后还没输出）——`_scan` 会
把它与后续同 id 的内容合并成同一个分组。

标记形态沿用仓库既有的「HTML 注释 + 预览不可见 + 留在原文里」惯例
（对齐 ``core/md_plugins/task_list.py`` 的 ``<!-- /tasks -->``、``core/md_plugins`` 的
``<!-- MDPLUGIN_N -->``）：这样标记同时存在于 ``_buffer`` 与 ``ai_out.md``，
**重开项目 Tab 后分组能零额外状态地复原**。

标记必须独立成行并前后留空行——``markdown`` 库会把它渲染成顶层注释节点；
即使被包进 ``<p>``，本模块的正则也容忍（同 ``restore_plugin_tokens`` 的写法）。

性能约束（勿回退）：所有扫描一律**单次正则**，不做逐项 ``.replace()``——
大文档（``ai_out.md`` 实测 1.7MB）逐项替换是 O(K·N) 平方级，会冻结 UI。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

# 分组表头的字母前缀（🅰🅱…），随标记一起落盘，重载后表头文字不变
RUN_PREFIXES = ("🅰", "🅱", "🅲", "🅳", "🅴", "🅵", "🅶", "🅷")

# 配色（与 RUN_PREFIXES 逐位对应）：Python 只把**下标**写进标记，页面按
# [data-color="N"] 取色。放在这里而不是各写一份，是为了「下标越界回退」
# 与「CSS 生成的条数」永远同源（见 ui/markdown_preview.py 的 @@AI_RUN_COLOR_CSS@@）。
RUN_COLORS = (
    "#1f6feb", "#8250df", "#1a7f37", "#bc4c00",
    "#cf222e", "#0969da", "#9a6700", "#6e7781",
)

# 每个 run 一个颜色下标，配色由页面 CSS 的 [data-color="N"] 决定（Python 只给下标）
RUN_COLOR_COUNT = len(RUN_COLORS)

# group_id 由调用方生成；限制字符集是为了让「正文里恰好长得像标记的字符串」不被误认
_GROUP_ID_RE = re.compile(r"^[0-9a-z]{6,32}$")

# 标记正文里禁止出现 "--"（会提前闭合 HTML 注释）与 "|"（字段分隔符）
_LABEL_MAX = 40
_LABEL_FORBIDDEN_RE = re.compile(r"[-]{2,}")

# 单次扫描同时吃开始/结束标记；开标记体里不允许出现 "--"（防提前闭合注释）。
# 非贪婪 + 后随 `\s*` 让标记尾部的空格归 `\s*`，标签本身不带尾随空白。
_OPEN_BODY = r"(?:(?!-->)[^\r\n])*?"
_CLOSE_STATE = r"[a-z]*"

RUN_MARKER_RE = re.compile(
    r"(?:<p>\s*)?<!--\s*(?:"
    r"AI_RUN:(?P<open_body>" + _OPEN_BODY + r")"
    r"|/AI_RUN[ \t]*(?P<close_state>" + _CLOSE_STATE + r")"
    r")\s*-->(?:\s*</p>)?[ \t]*\r?\n?",
)

# 结束标记的合法状态（"running" 只出现在未闭合的活文档里，不写进文件）
RUN_END_STATES = ("done", "halted")


@dataclass(frozen=True)
class RunGroup:
    """扫描到的一个分组。``state`` 为空 = 没见到结束标记（该 run 还没跑完/被强杀）。"""

    group_id: str
    label: str
    color_idx: int
    state: str = ""

    @property
    def closed(self) -> bool:
        return bool(self.state)


def sanitize_label(text: str) -> str:
    """净化分组标题：去掉会破坏标记的字符，折叠空白，截断长度。

    ``|`` 是字段分隔符；``--`` 会提前闭合 HTML 注释；``<``/``>`` 会破坏属性与
    innerHTML 解析。任一处漏掉都会让整篇文档的分组解析错位。
    """
    if not text:
        return ""
    cleaned = text.replace("|", "/").replace("<", "(").replace(">", ")")
    cleaned = _LABEL_FORBIDDEN_RE.sub("-", cleaned)
    cleaned = " ".join(cleaned.split())
    if len(cleaned) > _LABEL_MAX:
        cleaned = cleaned[: _LABEL_MAX - 1].rstrip() + "…"
    return cleaned


def run_prefix(color_idx: int) -> str:
    """该颜色下标对应的字母前缀（🅰🅱…）；越界回退最后一个。"""
    return RUN_PREFIXES[color_idx % len(RUN_PREFIXES)]


def build_run_marker(group_id: str, label: str, color_idx: int) -> str:
    """构造开始标记行（含前后空行，保证渲染成顶层注释节点）。"""
    return f"\n<!-- AI_RUN:{group_id}|{sanitize_label(label)}|{int(color_idx)} -->\n\n"


def build_run_end_marker(state: str = "done") -> str:
    """构造结束标记行；``state`` 非 done/halted 时按 done 处理。"""
    if state not in RUN_END_STATES:
        state = "done"
    return f"\n<!-- /AI_RUN {state} -->\n\n"


def _parse_open_body(body: str) -> tuple[str, str, int] | None:
    """解析开标记正文 ``<group_id>|<label>|<color_idx>``；不合法返回 None。"""
    parts = body.split("|")
    if len(parts) != 3:
        return None
    group_id, label, color = parts[0].strip(), parts[1], parts[2].strip()
    if not _GROUP_ID_RE.match(group_id):
        return None
    try:
        color_idx = int(color)
    except ValueError:
        return None
    return group_id, label, color_idx


class _Scan:
    """一次扫描的产物：按文档顺序的条目 + 每个分组的元信息与正文。

    ``items`` 的元素是 ``("prose", 片段)`` 或 ``("group", group_id)``；每个
    group_id 最多出现一次（**首次出现的位置**），它的全部正文按序累积在
    ``bodies[group_id]`` 里。
    """

    __slots__ = ("items", "bodies", "metas")

    def __init__(self) -> None:
        self.items: list[tuple[str, str]] = []
        self.bodies: dict[str, list[str]] = {}
        self.metas: dict[str, RunGroup] = {}


def _scan(text: str) -> _Scan:
    """单次正则扫描，把文本切成「顶层片段」与「各分组正文」。

    **同名分组会被合并**（正文按文档顺序拼接、位置取首次出现处）。这不是优化
    而是正确性要求：同项目并发 run 的真实输出是交错的（A1 B1 A2 …），若把每次
    重新出现都当新组，重渲一次就会碎成上百个同名分组，而实时 DOM 里它们本来就
    在同一个 ``.ai-run-body`` 里——两条路径必须给出同一个结果。
    """
    scan = _Scan()
    current = ""

    def emit(chunk: str) -> None:
        if not chunk:
            return
        if current:
            scan.bodies[current].append(chunk)
        else:
            scan.items.append(("prose", chunk))

    pos = 0
    for match in RUN_MARKER_RE.finditer(text):
        open_body = match.group("open_body")
        if open_body is None:
            emit(text[pos : match.start()])
            if current:
                scan.metas[current] = replace(
                    scan.metas[current], state=match.group("close_state") or "done"
                )
                current = ""
            pos = match.end()
            continue
        parsed = _parse_open_body(open_body)
        if parsed is None:
            # 长得像标记但不是 → 连同这一行一起当普通内容
            emit(text[pos : match.end()])
            pos = match.end()
            continue
        group_id, label, color_idx = parsed
        emit(text[pos : match.start()])
        if group_id not in scan.metas:
            scan.metas[group_id] = RunGroup(group_id, label, color_idx)
            scan.bodies[group_id] = []
            scan.items.append(("group", group_id))
        current = group_id
        pos = match.end()
    emit(text[pos:])
    return scan


def parse_run_markers(text: str) -> list[RunGroup]:
    """按文档顺序扫描全部分组（单次正则）。未闭合的组 ``state`` 为空串。"""
    if not isinstance(text, str):
        return []
    scan = _scan(text)
    return [scan.metas[gid] for kind, gid in scan.items if kind == "group"]


def build_run_group_open(group_id: str, label: str, color_idx: int, state: str = "") -> str:
    """分组开标签 + summary + **未闭合**的 body div（调用方自己补收尾）。

    实时路径（``begin_run_group`` 先注入容器再往里追加）与重渲路径
    （``wrap_run_groups`` 把已有的段落包进来）都从这里取标记，
    **DOM 结构必须只有这一份**，否则「切走再切回来」分组会变形。
    """
    state_attr = f' data-state="{state}"' if state else ""
    return (
        f'<details class="ai-run-group" data-run-id="{group_id}" '
        f'data-color="{int(color_idx)}"{state_attr} open>\n'
        f'<summary class="ai-run-head">'
        f'<span class="ai-run-prefix">{run_prefix(color_idx)}</span>'
        f'<span class="ai-run-label">{sanitize_label(label)}</span>'
        f'<span class="ai-run-status"></span>'
        f"</summary>\n"
        f'<div class="ai-run-body">'
    )


def build_run_group_html(
    group_id: str,
    label: str,
    color_idx: int,
    body: str = "",
    state: str = "",
) -> str:
    """构造一个**完整**分组的 HTML（开标签 + body + 收尾）。"""
    return (
        build_run_group_open(group_id, label, color_idx, state)
        + body
        + "</div>\n</details>\n"
    )


def wrap_run_groups(html: str) -> str:
    """把标记之间的顶层 HTML 片段包进 ``<details class="ai-run-group">``。

    **单次正则扫描 + 切片拼接**（勿回退为逐项 replace，见模块 docstring 的性能约束）。
    在 HTML 注释边界切开是安全的：``markdown`` 库产出的顶层块本身是完整元素。

    每个 run 恰好一个分组（同名标记合并，见 ``_scan``）；分组按**首次出现**的
    位置排布，组与组之间的顶层内容（``set_active_run("")`` 时写的、不属于任何
    run 的输出）留在原位。

    无标记时**原样返回**（不产生任何字节差异）——这是不回归既有渲染的硬前提。
    """
    if not isinstance(html, str) or "<!--" not in html:
        return html

    scan = _scan(html)
    out: list[str] = []
    for kind, value in scan.items:
        if kind == "prose":
            out.append(value)
            continue
        meta = scan.metas[value]
        out.append(
            build_run_group_html(
                meta.group_id,
                meta.label,
                meta.color_idx,
                "".join(scan.bodies[value]),
                meta.state,
            )
        )
    return "".join(out)
