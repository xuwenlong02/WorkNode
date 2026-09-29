"""``flowchart_ai`` 流水线（借用 mermaid 流程图语法）的**纯逻辑**解析 / 写回 / AI 投递过滤。

纯逻辑模块，零 Qt / WebEngine / AI 调用，可被外部工具 import 复用。
渲染在 ``core/md_plugins/builtins.py``（HTML 片段），交互在宿主（UI 桥接层）。

语法（写在任意 markdown 的围栏里，**名称写在围栏 info string**）::

    ```flowchart_ai 适配补全流程          # 围栏名 = 流水线名（可省，但省了就无法被引用）
    graph TD                            # 可选：图方向声明（TD/TB/LR/RL/BT），仅展示
    发布流水线                           # 可选：首个非节点/边行 = 标题

    [✓] A: 修复登录鉴权                  # 节点定义：[状态] 节点名称: 任务描述
        已完成，仅作背景参考              # 多行内容，直到下一个节点定义 / 边行

    [▶] B: 补单测
        ```gitbash
        pytest tests/test_login.py      # 嵌套 exec 围栏 → 宿主本地执行，不交给 AI
        ```

    [] C: 汇总验证

    A --> B                             # 边：B 依赖 A（推进**只认边**）
    B --> C
    ```

要点：

- **节点定义** = ``[状态] 节点名称: 任务描述``。中括号在最前面**只放状态**（可省，省=未开始）；
  名称的字符集分两档（见 ``_WIDE_ID`` 与两条定义正则的注释）。
- **内容** = 冒号后首行 + 后续行，直到下一个节点定义行 / 边行 / 围栏结束。
- **推进次序只由 `-->` 边决定**（`-->`/`->`/`-.->`/`==>` 同级），声明本身只负责定义内容。
- **命名契约**：节点图上只显示**节点名称**（``FlowNode.id``）；完整任务描述在
  ``FlowNode.description``，渲染进悬浮浮层/详情区，不进节点。
- **宿主本地串行执行**：流水线由 ``ui/pipeline_runner.py`` 按拓扑序**逐节点**
  起一次 AI 调用（节点间共享同一会话）。任务正文里的 ``@FLOW <名称>`` 即引用本流水线
  （该指令行的解析在 ``core.md_plugins.task_list``）。

状态沿用任务列表的五态（``core.md_plugins.task_list``），只换中文标签——未开始 / 正在进行 /
阻塞 / AI完成 / 完成。**AI完成、完成两态的节点不提交给 AI**。
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field, replace

from core.md_plugins.exec_fences import EXEC_TERMINAL_ALIASES
from core.md_plugins.task_list import (
    STATUS_AI_DONE,
    STATUS_BLOCKED,
    STATUS_DONE,
    STATUS_IN_PROGRESS,
    STATUS_PENDING,
    TaskEntry,
    _mark_to_status,  # noqa: PLC2701  中括号字符→状态 的唯一真源（别名表在 task_list）
    document_flow_sites,
    extract_tasklist_fences,
    fence_mark_len,
    find_task_for_flow,
    flowref_fence_spans,
    flowref_site_prompts,
    parse_task_line,
    parse_task_sections,
    parse_tasklist_fences,
    replace_task_mark,
    tasklist_head_title,
    status_mark,
    strip_task_flow_refs,
    task_item_titles,
    widen_tasklist_carrier_at,
)

# ———— 状态（与任务列表同一批 key，标签按流水线语境命名）————
# 展示/下拉框顺序：未开始 → 正在进行 → 阻塞 → AI完成 → 完成
FLOW_STATUS_ALL = (
    STATUS_PENDING,
    STATUS_IN_PROGRESS,
    STATUS_BLOCKED,
    STATUS_AI_DONE,
    STATUS_DONE,
)

FLOW_STATUS_LABEL = {
    STATUS_PENDING: "未开始",
    STATUS_IN_PROGRESS: "正在进行",
    STATUS_BLOCKED: "阻塞",
    STATUS_AI_DONE: "AI完成",
    STATUS_DONE: "完成",
}

# 不提交给 AI 的状态（AI完成待人工验证 / 已完成）——其余三态都要 AI 执行
NOT_SUBMITTED_STATUSES = (STATUS_AI_DONE, STATUS_DONE)

# 未命名流水线的展示名（三处展示共用 chart_label，勿各自拼）
UNNAMED_LABEL = "（未命名）"

# 调用处状态清单的围栏名（``core/md_plugins`` 里同名的渲染插件）
FLOW_STATE_FENCE_NAME = "flow_status"

# 宿主执行器投递给下一节点的「前序结论」字符上限（粗略兜底，真正的 token 裁剪在调用方）
_PREV_RESULT_CHAR_CAP = 6000

# ———— 解析用正则 ————
# id 的字符集分两档（**中括号 = 「这一行是节点定义」的显式声明**）：
#   带中括号（`[] 适配补全: 内容`）→ id 允许中文等非 ASCII；
#   裸定义（`A: 内容`）→ id **只认 ASCII**：冒号在中文里太常见，裸定义放宽后正文里
#   `注意: 别搞错` 这类散文会被当成新节点、把节点内容切碎，故不做放宽。
_WIDE_ID = r"[^\s\[\]{}:：]+"
# 节点定义行（带中括号，id 可为中文）：`[状态] 节点名称: 任务描述`
_NODE_DEF_BRACKET_RE = re.compile(
    r"^(?P<indent>[ \t]*)"
    r"\[(?P<mark>[^\]]*)\][ \t]*"
    r"(?P<id>" + _WIDE_ID + r")"
    r"[ \t]*[:：][ \t]?(?P<head>.*)$"
)
# 节点定义行（裸定义 / 中括号 + ASCII id）：`[状态] 节点名称: 任务描述`（括号可省）
_NODE_DEF_RE = re.compile(
    r"^(?P<indent>[ \t]*)"
    r"(?:\[(?P<mark>[^\]]*)\][ \t]*)?"
    r"(?P<id>[A-Za-z_][\w\-]*)"
    r"[ \t]*:[ \t]?(?P<head>.*)$"
)
# 边行：整行只有 id 与边操作符（`A --> B`、适配补全 --> 修复文档 --> CodeCheck）
# 两端 id 走宽字符集——中文 id 的流水线全靠这条边串起来。整行匹配 + id 不含冒号，
# 保证含冒号/空格的散文行不会被误判成边。
_EDGE_LINE_RE = re.compile(
    r"^[ \t]*" + _WIDE_ID +
    r"(?:[ \t]*(?:-\.-+>|-{1,2}>|={1,2}>)[ \t]*" + _WIDE_ID + r")+"
    r"[ \t]*$"
)
_EDGE_SPLIT_RE = re.compile(r"[ \t]*(-\.-+>|-{1,2}>|={1,2}>)[ \t]*")

# 节点内容里的代码围栏（进入后 `A --> B` / `X: y` 之类的行只是代码）
_FENCE_LINE_RE = re.compile(r"^\s*(?P<mark>`{3,}|~{3,})")
# 本地可执行围栏（嵌套的 exec 插件别名）——节点内容里出现即视为「本地执行节点」。
# 别名清单**唯一事实源**在 core.md_plugins.exec_fences.EXEC_TERMINAL_ALIASES（渲染插件注册、
# 任务卡片的本地执行按钮共用同一份，第三处抄写必漂移）。别名后容忍可选的
# ``{...}`` 参数区（`` ```wsl { output: "p" } ``，新语法 exec 仍是本地节点）。
_EXEC_FENCE_RE = re.compile(
    r"^[ \t]*`{3,}[ \t]*(?:" + "|".join(EXEC_TERMINAL_ALIASES) + r")"
    r"(?:[ \t]*\{[^\r\n`}]*\})?[ \t]*$",
    re.IGNORECASE | re.MULTILINE,
)
# `graph TD` / `flowchart LR` 方向声明（仅展示用）
_DIRECTIVE_RE = re.compile(r"^(?:graph|flowchart)\s+(?P<dir>TD|TB|LR|RL|BT)$", re.IGNORECASE)
_COMMENT_RE = re.compile(r"^%%")

# 状态标记字符表（单字符才算状态标记，避免把 `[x]` 之外的短标签误判）
_STATUS_CHARS = frozenset(" xX✓✔√▶~⏳🤖Aa!⛔")

# 围栏开行：```flowchart_ai [名称]（反引号可变长，支持外层更多反引号嵌套内层围栏）。
# 名称 = info string 去掉插件名后的剩余部分；`|flowchart` 是渲染侧注册的别名，
# 这里也认它——否则别名围栏在预览能渲染、AI 投递与写回却看不见。
_FLOW_FENCE_OPEN_RE = re.compile(
    r"^[ \t]*(?P<mark>`{3,})[ \t]*(?:flowchart_ai|flowchart)"
    r"(?:[ \t]+(?P<name>[^\r\n]*?))?[ \t]*$",
    re.IGNORECASE,
)

# 调用处状态清单开行：```flow_status <流水线名> | <任务标题>
# （args 排除换行，故永远吞不掉嵌套围栏的边界；`|` 切分见 split_flow_state_args）
_FLOW_STATE_FENCE_OPEN_RE = re.compile(
    r"^[ \t]*(?P<mark>`{3,})[ \t]*" + FLOW_STATE_FENCE_NAME
    + r"(?:[ \t]+(?P<args>[^\r\n]*?))?[ \t]*$",
    re.IGNORECASE,
)


# ———— 数据模型 ————
@dataclass
class FlowNode:
    """一个流水线节点（``[状态] 节点名称: 任务描述``）。"""

    id: str
    status: str = STATUS_PENDING
    body: str = ""  # 任务描述（冒号后首行 + 后续行，markdown，可嵌套其他插件围栏）
    deps: list[str] = field(default_factory=list)  # 上游节点 id（`A --> 本节点`）
    line: int = 0  # 定义行在**围栏正文内**的 0-based 行号（写回定位用）
    defined: bool = False  # 是否有定义行（只在边里被引用的节点无法写状态）
    bracketed: bool = False  # 定义行是否写了状态括号（写回时无括号需插入）

    @property
    def _title_index(self) -> int | None:
        """内容里第一行「真标题」（非空、且不在代码围栏内）的行号；没有则 None。

        围栏及其内部的行（```` ```gitbash ```` / `npm run build` …）只是节点内容里的代码，
        不能当成卡片标题——否则 `x:` 后面直接跟一个围栏时，标题会渲染成围栏里的第一行。
        围栏开合判定与 `parse_flowchart_content` 同一套（闭合行 = 完整反引号串）。
        """
        mark = ""
        for idx, line in enumerate(self.body.splitlines()):
            stripped = line.strip()
            if mark:
                if stripped == mark:
                    mark = ""
                continue
            m_fence = _FENCE_LINE_RE.match(line)
            if m_fence:
                mark = m_fence.group("mark")
                continue
            if stripped:
                return idx
        return None

    @property
    def headline(self) -> str:
        """内容首行（无内容回退 id）——只供 AI 投递摘要，不用于节点渲染。"""
        idx = self._title_index
        if idx is None:
            return self.id
        return self.body.splitlines()[idx].strip()

    @property
    def detail(self) -> str:
        """内容去掉首行后的部分——只供 AI 投递摘要，不用于节点渲染。"""
        idx = self._title_index
        if idx is None:
            return ""
        return "\n".join(self.body.splitlines()[idx + 1:]).strip("\n")

    @property
    def description(self) -> str:
        """节点「任务描述」= 冒号之后的**全部**内容（进悬浮浮层/详情区，不进节点）。

        节点命名约定：`[状态] 节点名称: 任务描述` —— 中括号是状态迁移、冒号前是节点名称、
        冒号后是任务描述。节点图上只显示名称，故描述取 ``body`` 全文（**不**像
        ``headline``/``detail`` 那样把首行切出去当标题）。
        """
        return self.body

    @property
    def is_local(self) -> bool:
        """是否「本地执行节点」：内容里嵌套了 exec 围栏（gitbash/wsl/powershell 等）。

        这类节点由宿主直接在本地终端执行，**不交给 AI**。
        """
        return bool(_EXEC_FENCE_RE.search(self.body))

    @property
    def submitted(self) -> bool:
        """是否要提交给 AI（AI完成/完成两态不提交）。"""
        return self.status not in NOT_SUBMITTED_STATUSES


@dataclass
class FlowChart:
    """一张流水线（一个 ```flowchart_ai 围栏）。"""

    name: str = ""  # 围栏 info string 里的流水线名（可空；执行器按名定位/被任务 @FLOW 引用）
    heading: str = ""  # 正文里首个非节点/边行 = 展示标题（与 name 分开）
    direction: str = "TD"
    nodes: list[FlowNode] = field(default_factory=list)
    edges: list[tuple[str, str, str]] = field(default_factory=list)  # (src, dst, style)
    loose: list[str] = field(default_factory=list)  # 边行之后不属于任何节点的文字

    def node(self, node_id: str) -> FlowNode | None:
        """按 id 取节点（重名取首个）。"""
        for n in self.nodes:
            if n.id == node_id:
                return n
        return None

    def ordered(self) -> list[FlowNode]:
        """按依赖拓扑排序（同层按声明顺序）；有环时环内按声明顺序收尾。"""
        index = {n.id: i for i, n in enumerate(self.nodes)}
        pending = {n.id: [d for d in n.deps if d in index] for n in self.nodes}
        out: list[FlowNode] = []
        rest = sorted(self.nodes, key=lambda n: index[n.id])
        while rest:
            ready = [n for n in rest if not pending[n.id]]
            if not ready:  # 环：按声明顺序收尾，避免死循环
                out.extend(rest)
                break
            for n in ready:
                out.append(n)
                rest.remove(n)
                for other in rest:
                    if n.id in pending[other.id]:
                        pending[other.id].remove(n.id)
        return out


def flow_status_label(status: str) -> str:
    """状态 → 流水线中文标签（未知值按未开始）。"""
    return FLOW_STATUS_LABEL.get(status, FLOW_STATUS_LABEL[STATUS_PENDING])


def chart_label(chart: FlowChart) -> str:
    """流水线的展示名：**名称 → 正文标题 → 「（未命名）」**。

    块标题 / AI 投递 / 执行器日志三处**共用这一个函数**，勿各自拼字符串。
    """
    return (chart.name or chart.heading or "").strip() or UNNAMED_LABEL


def node_skip_reason(node: FlowNode) -> str:
    """该节点为何不能由宿主执行器自动执行；可以执行则返回空串。

    **唯一判定处**：渲染侧（决定是否显示「▶ 执行流程」按钮）与执行器
    （``ui/pipeline_runner.build_node_plan``）共用它，勿各自判一套。
    """
    if not node.defined:
        return "无定义行（只在边里出现），状态写不回文件"
    if not node.submitted:
        return f"状态为「{flow_status_label(node.status)}」，不提交 AI"
    if node.is_local:
        return "本地执行节点（内容里嵌套 exec 围栏），由宿主直接跑"
    return ""


def runnable_nodes(chart: FlowChart) -> list[FlowNode]:
    """按拓扑序返回可自动执行的节点（空 = 没有可跑的，不渲染执行按钮）。"""
    return [n for n in chart.ordered() if not node_skip_reason(n)]


def is_status_token(token: str) -> bool:
    """单个字符且落在状态标记表里 → 视为状态标记（``[✓]`` / ``[x]`` / ``[▶]`` …）。"""
    return len(token) == 1 and token in _STATUS_CHARS


# ———— 解析 ————
def _match_node_def(line: str) -> tuple[re.Match, dict] | None:
    """匹配节点定义行 → ``(match, 解析结果)``；不是定义行返回 None。

    先试「带中括号（id 可中文）」，再试「裸定义 / 中括号 + ASCII id」。
    中括号里必须是**单个状态字符**（或空）——`[链接]: url` 这类 markdown 引用式链接
    定义不算节点（`链接` 不是状态字符）。

    ``_parse_node_def`` 与 ``structure_body`` **都必须走这里**——直接
    ``_NODE_DEF_RE.match`` 会让中文 id 的解析静默失效（`[]适配补全: …` 这类带
    中括号的定义行只有这一条路能认出来）。
    """
    for rx in (_NODE_DEF_BRACKET_RE, _NODE_DEF_RE):
        m = rx.match(line)
        if m is None:
            continue
        raw_mark = m.group("mark")
        mark = (raw_mark or "").strip()
        if raw_mark is not None and mark and not is_status_token(mark):
            continue  # 中括号里不是状态字符 → 本行不是定义行
        return m, {
            "id": m.group("id"),
            "status": _mark_to_status(mark) if mark else STATUS_PENDING,
            "bracketed": raw_mark is not None,
            "head": m.group("head").rstrip(),
        }
    return None


def _parse_node_def(line: str) -> dict | None:
    """把一行解析成节点定义；不是定义行返回 None。"""
    hit = _match_node_def(line)
    return hit[1] if hit is not None else None


def _split_edges(line: str) -> list[tuple[str, str, str]]:
    """边行 → ``[(src, dst, 操作符)]``（`A -> B -> C` 拆成两段）。"""
    parts = _EDGE_SPLIT_RE.split(line.strip())
    if len(parts) < 3 or len(parts) % 2 == 0:
        return []
    pairs: list[tuple[str, str, str]] = []
    for i in range(1, len(parts), 2):
        pairs.append((parts[i - 1].strip(), parts[i + 1].strip(), parts[i]))
    return pairs


def _dedent(lines: list[str]) -> list[str]:
    """去掉各行公共缩进（空行不参与计算、输出保持空行）。"""
    indents = [len(ln) - len(ln.lstrip(" \t")) for ln in lines if ln.strip()]
    if not indents:
        return list(lines)
    cut = min(indents)
    return [ln[cut:] if ln.strip() else "" for ln in lines]


def _finalize(lines: list[str], head_inline: bool) -> str:
    """节点内容 = 冒号后首行（不参与缩进计算）+ 后续行（去公共缩进），去掉首尾空行。"""
    if head_inline and lines:
        return "\n".join([lines[0]] + _dedent(lines[1:])).strip("\n")
    return "\n".join(_dedent(lines)).strip("\n")


def parse_flowchart_content(content: str, name: str = "", direction: str = "") -> FlowChart:
    """解析 ```flowchart_ai 围栏的正文（不含围栏行）。

    ``name`` = 围栏 info string 里的流水线名（由 ``extract_flowchart_fences`` 带过来）。
    ``direction`` = 参数区声明的图方向（``flowchart { direction: "LR" }``）；正文里的
    ``graph LR`` 行会**覆盖**它（方便直接粘贴 mermaid），未给默认 TD。

    非节点/边行的位置决定归属：节点行之前的是标题/方向声明，节点行之后的是
    该节点的内容；边行之后、不再属于任何节点的文字进 ``chart.loose``（不丢失）。
    """
    lines = content.splitlines()
    chart = FlowChart(name=(name or "").strip(), direction=(direction or "").strip().upper() or "TD")
    current: FlowNode | None = None
    body_lines: list[str] = []
    head_inline = False  # body_lines[0] 是否为「冒号后首行」（不参与缩进计算）
    heading_done = False
    fence_mark = ""  # 非空 = 正在节点内容的代码围栏内（此时行不再当定义/边解析）

    def _flush() -> None:
        if current is None:
            return
        current.body = _finalize(body_lines, head_inline)

    def _begin(node: FlowNode) -> None:
        """开始一个新节点的内容收集。"""
        nonlocal current, body_lines, head_inline
        _flush()
        current = node
        body_lines = []
        head_inline = False

    for idx, raw in enumerate(lines):
        line = raw.rstrip()
        stripped = line.strip()

        # 代码围栏内的内容一律归当前节点：代码里的 `A --> B` / `X: y` 不是语法
        if fence_mark:
            body_lines.append(line)
            if stripped == fence_mark:
                fence_mark = ""
            continue

        if _COMMENT_RE.match(line):
            continue  # mermaid 注释 `%% ...`，整行丢弃

        if not stripped:
            body_lines.append(line)
            continue

        m_fence = _FENCE_LINE_RE.match(line)
        if m_fence and current is not None:
            fence_mark = m_fence.group("mark")
            body_lines.append(line)
            continue

        parsed = _parse_node_def(line)
        if parsed is not None:
            existing = chart.node(parsed["id"])
            if existing is None:
                node = FlowNode(id=parsed["id"])
                chart.nodes.append(node)
            else:
                node = existing  # 同名重复定义：以最后一次为准
            node.status = parsed["status"]
            node.bracketed = parsed["bracketed"]
            node.line = idx
            node.defined = True
            _begin(node)
            if parsed["head"]:
                body_lines.append(parsed["head"])
                head_inline = True
            continue

        if _EDGE_LINE_RE.match(line):
            _flush()
            current = None
            body_lines = []
            head_inline = False
            for src, dst, style in _split_edges(line):
                if src == dst:
                    continue  # 自环无意义
                # 同一对起止只留一条（重复声明不重复计数，保留首次的线型）
                if not any(s == src and d == dst for s, d, _ in chart.edges):
                    chart.edges.append((src, dst, style))
            continue

        if current is not None:
            body_lines.append(line)
            continue

        m_dir = _DIRECTIVE_RE.match(stripped)
        if m_dir and not chart.nodes:
            chart.direction = m_dir.group("dir").upper()
            continue

        if not chart.nodes and not heading_done:
            # 首个节点之前、且非节点/边/声明的文字 → 标题（只取一次）
            chart.heading = stripped
            heading_done = True
            continue

        chart.loose.append(line)

    _flush()

    # 不变式：每条边的两端都必须在 nodes 里（渲染/投递都依赖它）。只在边里出现、
    # 从未定义的节点按未开始补一个（无定义行 → 不能写状态）。
    for src, dst, _style in chart.edges:
        for ref in (src, dst):
            if chart.node(ref) is None:
                chart.nodes.append(FlowNode(id=ref, line=-1))

    # 依赖（入边来源，按声明顺序去重）
    for src, dst, _style in chart.edges:
        node = chart.node(dst)
        if node is not None and src not in node.deps:
            node.deps.append(src)
    for node in chart.nodes:
        node.deps = [d for d in node.deps if d != node.id]  # 自环无意义
    return chart


def _scan_fences(text: str, open_re: re.Pattern[str]) -> list[tuple[int, int, re.Match]]:
    """通用围栏定位 → ``[(开行号, 闭行号, 开行匹配对象)]``（正文区间为 (开, 闭)）。

    ``open_re`` 必须捕获 ``mark``（开启的那一串反引号）。闭合 = 与开启那一串
    **逐字相同**的裸行——外层用更多反引号嵌套内层围栏（见 md_plugins.process），
    与 ``md_plugins.process._PLUGIN_FENCE_RE``、``task_list._FenceState`` 是同一条规则。
    未闭合的围栏闭行号取行数（= 到文件末尾）。
    """
    lines = text.splitlines()
    spans: list[tuple[int, int, re.Match]] = []
    i = 0
    n = len(lines)
    while i < n:
        m = open_re.match(lines[i])
        if m is None:
            i += 1
            continue
        mark = m.group("mark")
        j = i + 1
        while j < n and lines[j].strip() != mark:
            j += 1
        spans.append((i, j if j < n else n, m))
        i = j + 1
    return spans


def _fence_head_params(raw: str) -> tuple[str, str]:
    """围栏参数区解析为 (name, direction)，非法语法抛出 ValueError。"""
    from core.md_plugins.params import parse_info_rest

    params, raw_args = parse_info_rest(raw or "")
    if params:
        return (
            str(params.get("name") or "").strip(),
            str(params.get("direction") or "").strip(),
        )
    return "", ""


def _find_fences(text: str) -> list[tuple[int, int, str, str]]:
    """定位有效 flowchart 定义；非法参数交由预览报错，不参与执行。"""
    result = []
    for open_line, close_line, m in _scan_fences(text, _FLOW_FENCE_OPEN_RE):
        try:
            name, direction = _fence_head_params(m.group("name") or "")
        except ValueError:
            continue  # 错误由预览标红；无效定义不能进入执行和写回。
        result.append((open_line, close_line, name, direction))
    return result



def extract_flowchart_fences(text: str) -> list[tuple[str, str]]:
    """取出文本里所有 ```flowchart_ai 围栏 → ``[(名称, 正文)]``（按出现顺序）。"""
    lines = text.splitlines()
    return [
        (name, "\n".join(lines[open_line + 1:close_line]))
        for open_line, close_line, name, _direction in _find_fences(text)
    ]


def extract_flowchart_contents(text: str) -> list[str]:
    """取出所有围栏的正文（按出现顺序，**不含名称**，保留旧签名供既有调用方）。"""
    return [body for _name, body in extract_flowchart_fences(text)]


def parse_flowchart_fences(text: str) -> list[FlowChart]:
    """从使用结构化参数的围栏解析流程定义。"""
    lines = text.splitlines()
    return [
        parse_flowchart_content(
            "\n".join(lines[open_line + 1:close_line]), name=name, direction=direction
        )
        for open_line, close_line, name, direction in _find_fences(text)
    ]


def find_flowchart_by_name(text: str, name: str) -> FlowChart | None:
    """按名称定位流水线（取首个；同名多张交由 ``count_flowchart_name`` 判重后拒绝执行）。"""
    target = (name or "").strip()
    if not target:
        return None
    for chart in parse_flowchart_fences(text):
        if (chart.name or "").strip() == target:
            return chart
    return None


def count_flowchart_name(text: str, name: str) -> int:
    """统计同名流水线的张数（>1 时应拒绝执行而非猜）。"""
    target = (name or "").strip()
    if not target:
        return 0
    return sum(
        1 for chart in parse_flowchart_fences(text)
        if (chart.name or "").strip() == target
    )


def structure_body(body: str) -> str:
    """把围栏正文里每个节点定义行的**状态标记抹平成 `[] `**，只留结构。

    供 ``flow_fence_fingerprint`` 使用：状态字符位于围栏正文内部，而状态写回
    （预览下拉框、宿主执行器每节点至少写两次）会改正文——指纹若把它算进去，
    执行器**自己的**写回就会让「陈旧计划」守卫在下一个节点触发，表现为
    「流水线跑完第 1 个节点即中止」。结构指纹只认节点 id / 内容 / 边 / 声明顺序，
    状态的增减不算计划过期（用户改内容或改图才该中止）。

    代码围栏内的行不参与（那里 `A: x` 只是代码）；无论原本有无括号，一律归一成
    `[] `，故手动写状态时插入/删除括号也不会误判成结构变更。
    """
    out: list[str] = []
    fence_mark = ""
    for raw in body.splitlines(keepends=True):
        line, ending = _split_ending(raw)
        stripped = line.strip()
        if fence_mark:
            out.append(raw)
            if stripped == fence_mark:
                fence_mark = ""
            continue
        m_fence = _FENCE_LINE_RE.match(line)
        if m_fence:
            fence_mark = m_fence.group("mark")
            out.append(raw)
            continue
        hit = _match_node_def(line)
        if hit is None:
            out.append(raw)
            continue
        m, parsed = hit
        out.append(f"{line[:m.end('indent')]}[] {parsed['id']}: {parsed['head']}{ending}")
    return "".join(out)


def flow_fence_fingerprint(text: str, name: str) -> str:
    """该流水线围栏的**结构** sha1（宿主执行器的「陈旧计划」守卫）。找不到返回 ""。

    对 ``structure_body`` 归一化后的正文取哈希——状态写回不算结构变更（见其文档，
    这是「流水线只跑一个节点就中止」的根因）。
    """
    target = (name or "").strip()
    if not target:
        return ""
    for fname, body in extract_flowchart_fences(text):
        if fname.strip() == target:
            return hashlib.sha1(structure_body(body).encode("utf-8")).hexdigest()
    return ""


# ———— 写回 ————
def _split_ending(raw: str) -> tuple[str, str]:
    """拆出行尾换行（写回只改行内内容，行尾原样保留）。"""
    body = raw.rstrip("\r\n")
    return body, raw[len(body):]


def strip_flowchart_fences(text: str) -> str:
    """剥离所有 ```flowchart_ai 围栏（AI 提示词单独注入时避免重复）。"""
    spans = _find_fences(text)
    if not spans:
        return text
    lines = text.splitlines()
    drop: set[int] = set()
    for open_line, close_line, _name, _direction in spans:
        drop.update(range(open_line, min(close_line + 1, len(lines))))
    return "\n".join(line for idx, line in enumerate(lines) if idx not in drop)


# ———— 调用处状态（`flow_status` 围栏）————
# 状态**不属于定义**，属于**每次调用**：`@FLOW` 在哪个任务里，状态就在那个任务里，
# 两个任务引用同一条流水线时各自一份、互不串扰。清单块是一个普通围栏：
#
#     ```flow_status 适配测试流程 | 按流程完成 flutter_2d_amap
#     - [🤖] 适配补全
#     - [▶] 修复文档
#     - [ ] CodeCheck
#     ```
#
# 首个 `|` 之前 = 流水线名、之后 = 归属任务标题（可省）。勾选语法**完全复用**
# ``core.md_plugins.task_list`` 的 ``- [状态字符] 名称`` 一族原语（五态字符与别名一致），
# 故手改、下拉框、写回三处天然同源。
@dataclass
class FlowState:
    """一次 ``@FLOW`` 调用处的节点状态清单（一个 ```flow_status 围栏）。"""

    name: str = ""  # 流水线名（args 里首个 `|` 之前）
    task_title: str = ""  # 归属任务标题（`|` 之后；空 = 不区分调用处）
    entries: list[TaskEntry] = field(default_factory=list)  # 仅**文件里已写**的行
    opener: int = -1  # 围栏开行号（0-based）
    closer: int = -1  # 围栏闭行号；未闭合 = 行数（到文件末尾）

    def status_of(self, node_id: str) -> str | None:
        """清单里该节点的状态；清单里没有这个节点（定义后新增）返回 None。"""
        for e in self.entries:
            if e.title == node_id:
                return e.status
        return None


def split_flow_state_args(args: str) -> tuple[str, str]:
    """清单块 args → ``(流水线名, 任务标题)``（首个 `|` 切分；无 `|` 则标题为空）。

    旧裸串格式的专用解析器，新代码一律走 `flow_state_selector` 双格式入口。
    """
    raw = (args or "").strip()
    if "|" in raw:
        name, title = raw.split("|", 1)
        return name.strip(), title.strip()
    return raw, ""


def flow_state_selector(args: dict, raw: str) -> tuple[str, str]:
    """从结构化参数读取 name/task；拒绝旧裸参数。"""
    if args:
        return (
            str(args.get("name") or "").strip(),
            str(args.get("task") or "").strip(),
        )
    if raw.strip():
        raise ValueError('flow_status 请使用 { name: "流程名", task: "任务标题" }')
    return "", ""


def parse_flow_state_content(name: str, task_title: str, content: str) -> FlowState:
    """解析清单块的**正文**（不含围栏行）→ ``FlowState``（``opener``/``closer`` 留空）。

    渲染侧直接用围栏正文（手上就有），不必回头再扫全文。
    """
    state = FlowState(name=(name or "").strip(), task_title=(task_title or "").strip())
    for line in content.splitlines():
        hit = parse_task_line(line)
        if hit is None:
            continue
        mark, title = hit
        state.entries.append(
            TaskEntry(title=title, status=_mark_to_status(mark), order=len(state.entries))
        )
    return state


def extract_flow_states(text: str) -> list[FlowState]:
    """提取有效 flow_status 块，非法参数不参与状态写回。"""
    from core.md_plugins.params import parse_info_rest  # 惰性：防与包 __init__ 成环

    lines = text.splitlines()
    states: list[FlowState] = []
    for opener, closer, m in _scan_fences(text, _FLOW_STATE_FENCE_OPEN_RE):
        try:
            params, raw = parse_info_rest(m.group("args") or "")
        except ValueError:
            continue
        name, task_title = flow_state_selector(params, raw)
        state = parse_flow_state_content(
            name, task_title, "\n".join(lines[opener + 1: closer])
        )
        state.opener = opener
        state.closer = closer
        states.append(state)
    return states


def find_flow_state(
    text: str, name: str, task_title: str = "", *, exact: bool = False
) -> FlowState | None:
    """按 ``(流水线名, 任务标题)`` 定位调用处清单块；没有则 None。

    ``task_title`` 给定时**必须同时匹配**——同一条流水线被两个任务引用时只按名找
    会拿到另一个调用的状态（这正是状态下沉到调用处要解决的问题）。

    ``task_title`` 为空时默认**宽匹配**（首个同名块，历史行为——旧 ``名 | 题``
    格式里无 ``|`` 的块既可能是无题也可能是写坏）；``exact=True`` 收紧为**只命中
    无题块**——散文 ``""``-键调用处（flowref 默认站点/块头 ▶）的读、写、物化
    一律 exact，否则会错挂到某个任务的带题块上、写回串台。
    """
    target = (name or "").strip()
    if not target:
        return None
    want = (task_title or "").strip()
    for state in extract_flow_states(text):
        if state.name != target:
            continue
        if want and state.task_title != want:
            continue
        if exact and not want and state.task_title:
            continue
        return state
    return None


def find_flow_state_status(
    text: str, name: str, node_id: str, task_title: str = "", *, exact: bool = False
) -> str | None:
    """调用处清单里该节点的状态（找不到块/找不到行返回 None；``exact`` 透传）。"""
    state = find_flow_state(text, name, task_title, exact=exact)
    if state is None:
        return None
    return state.status_of(node_id)


def default_flow_state_entries(chart: FlowChart) -> dict[str, str]:
    """新建清单块时的初始状态：按**拓扑序**取节点，状态照抄定义括号里的值。

    定义里的状态只是**默认值**（清单才是权威）——照抄不清洗，用户写在定义里的
    初始进度在第一次调用时就带过来。
    """
    return {n.id: n.status for n in chart.ordered()}


def build_flow_state_fence(
    name: str,
    chart: FlowChart,
    task_title: str = "",
    entries: dict[str, str] | None = None,
) -> str:
    """生成一个 ```flow_status 清单块（**3 反引号**；载体围栏由宿主升到 ≥4）。

    参数区一律**新语法** ``{ name: "X", task: "T" }``（``task`` 空则省键）；
    旧 ``名 | 题`` 裸串已废（渲染为红错误块，``split_flow_state_args``
    仅作为切分助手保留、无生产调用方）。3 反引号是
    硬约束：块自己的正文里还要能写嵌套的 exec 围栏，而外层载体
    （``tasklist``）必须比它多——反引号方向只有一个（见 CLAUDE.md #12）。
    """
    from core.md_plugins.params import format_fence_info  # 惰性：防与包 __init__ 成环

    marks = entries if entries is not None else default_flow_state_entries(chart)
    title = (task_title or "").strip()
    info = format_fence_info(
        FLOW_STATE_FENCE_NAME,
        {"name": (name or "").strip() or None, "task": title or None},
    )
    lines = [f"```{info}".rstrip()]
    for node in chart.ordered():
        lines.append(f"- [{status_mark(marks.get(node.id, node.status))}] {node.id}")
    lines.append("```")
    return "\n".join(lines)


def _line_indent(line: str) -> str:
    """一行的前导空白（插入要跟着 `@FLOW` 行的缩进走，否则脱离任务卡片层级）。"""
    return line[: len(line) - len(line.lstrip(" \t"))]


def insert_flow_state_fence(
    text: str, name: str, task_title: str, block: str
) -> str:
    """把清单块插到该流水线首个匹配引用站点的引用行**之后**，返回新文本（幂等）。

    站点 = ``document_flow_sites`` 收的两类引用（文档任意位置）：```flowref 围栏
    （插在**闭合行**后）与 `@FLOW` 行（插在该行后）。状态键 ``(name, task_title)``
    双匹配——空标题只配 ``""``-键站点，与读侧 ``find_flow_state(exact=True)``
    同口径（否则散文调用处会错挂到某个任务的带题块旁、写出第二份清单）。
    已有同键清单块 → 原样返回；找不到站点（引用被删/改名/键不匹配）→ 原样返回，
    调用方据此判定「没物化成功」。插入的行与引用行同缩进（任务正文层级）。

    **插入前先把外层 ``tasklist`` 载体加宽**（``widen_tasklist_carrier_at``）：清单块
    自己就是 3 反引号围栏，等长嵌套会被当成载体的结束行、把任务正文截断。载体在
    插入前还是完好的，所以这一步必须在插入**之前**做（加宽行数不变，站点行号
    不受影响）。散文位置天然无载体、不动。
    """
    target = (name or "").strip()
    if not target or not block:
        return text
    want = (task_title or "").strip()
    if find_flow_state(text, target, want, exact=True) is not None:
        return text
    insert_at = next(
        (
            ins
            for nm, key, _kind, _line, ins in document_flow_sites(text)
            if nm == target and key == want
        ),
        -1,
    )
    if insert_at < 0:
        return text
    widened = widen_tasklist_carrier_at(text, insert_at, fence_mark_len(block))
    kept = widened.splitlines(keepends=True)
    line, ending = _split_ending(kept[insert_at])
    indent = _line_indent(line)
    payload = "".join(f"{indent}{ln}\n" for ln in block.splitlines())
    head = "".join(kept[: insert_at + 1])
    tail = "".join(kept[insert_at + 1:])
    return head + (payload if ending else "\n" + payload) + tail


def update_flow_state_in_text(
    text: str,
    name: str,
    task_title: str,
    node_id: str,
    new_status: str,
    *,
    exact: bool = False,
) -> str:
    """把**该调用处清单里**该节点的状态写回，返回新文本。

    三条规则（执行器依赖它们）：

    - **R1 只改目标行**，其余逐字保留（``splitlines(keepends=True)``——用
      ``"\\n".join`` 会吃掉文件末尾换行，每次写状态都造成无谓的文件改动）；
    - **R2 行缺失**（定义里新加了节点）→ 追加到闭合行之前，**绝不失败**；
    - **R3 块整体不存在** → 原样返回文本，调用方据此 `False` → 执行器中断
      （守卫语义：该调用处已被删掉/改名）。

    ``exact`` 透传 `find_flow_state`：散文 ``""``-键写回必须 exact，否则会改到
    某个任务带题块里的同名节点（写回串台）。
    """
    if not node_id:
        return text
    state = find_flow_state(text, name, task_title, exact=exact)
    if state is None:
        return text  # R3
    kept = text.splitlines(keepends=True)
    stop = min(state.closer, len(kept))
    for abs_line in range(state.opener + 1, stop):
        body, ending = _split_ending(kept[abs_line])
        hit = parse_task_line(body)
        if hit is None or hit[1] != node_id:
            continue
        kept[abs_line] = replace_task_mark(body, new_status) + ending  # R1
        return "".join(kept)
    # R2：定义里新加的节点，清单里还没有这一行 → 补在闭合行之前
    indent = next(
        (_line_indent(ln) for ln in kept[state.opener + 1: stop] if ln.strip()), ""
    )
    kept.insert(stop, f"{indent}- [{status_mark(new_status)}] {node_id}\n")
    return "".join(kept)


def apply_flow_state(chart: FlowChart, state: FlowState | None) -> FlowChart:
    """用调用处清单的状态覆盖定义里的状态，返回**副本**（定义对象不动）。

    清单里没有的节点（定义之后新增的）保持定义里的状态——不因清单滞后而丢节点。
    """
    if state is None or not state.entries:
        return chart
    marks = {e.title: e.status for e in state.entries}
    return replace(
        chart,
        nodes=[replace(n, status=marks[n.id]) if n.id in marks else n for n in chart.nodes],
    )


def strip_flow_state_fences(text: str) -> str:
    """剥离所有 ```flow_status 清单围栏（提示词单独注入时避免重复）。"""
    spans = _scan_fences(text, _FLOW_STATE_FENCE_OPEN_RE)
    if not spans:
        return text
    lines = text.splitlines()
    drop: set[int] = set()
    for open_line, close_line, _m in spans:
        drop.update(range(open_line, min(close_line + 1, len(lines))))
    return "\n".join(line for idx, line in enumerate(lines) if idx not in drop)


def strip_flowref_fences(text: str) -> str:
    """剥离所有 ```flowref 引用围栏（含 tasklist 载体正文里的）；`@FLOW` 行不在其列。

    与 `strip_flow_ref`（@FLOW 行）正交；扫描委托 `flowref_fence_spans`
    （围栏态感知，勿再抄一份）。提示词剥链 = 定义围栏 → 清单围栏 → 本函数 →
    @FLOW 行（CLAUDE.md #16）；任务正文的两环合一走 `strip_task_flow_refs`。
    """
    spans = flowref_fence_spans(text)
    if not spans:
        return text
    lines = text.splitlines(keepends=True)
    drop: set[int] = set()
    for start, end, _name, _task, _prompt in spans:
        drop.update(range(start, end + 1))
    return "".join(ln for idx, ln in enumerate(lines) if idx not in drop)


def find_flow_ref_site(text: str, name: str, task_title: str = "") -> str:
    """``(name, task_title)`` 引用站点的类别 → ``"task"`` / ``"prose"`` / ``""``（无）。

    执行链分流依据（`_on_flow_run_requested`）：``(name, "")`` 命中 prose 站点 =
    文档存在 ``""``-键默认调用处（任务正文外的 flowref / 散文 @FLOW）→ 散文
    运行，不回退任务绑定、不写任务状态。``task_title`` 为空时只匹配 ``""``-键
    站点（带题站点是另一个键，与 `find_flow_state(exact=True)` 同口径）。
    """
    target = (name or "").strip()
    if not target:
        return ""
    want = (task_title or "").strip()
    for nm, key, kind, _line, _ins in document_flow_sites(text):
        if nm == target and key == want:
            return kind
    return ""


def resolve_pipeline_session_title(
    text: str,
    name: str,
    task_title: str = "",
    step_title: str = "",
    fallback: str = "",
) -> str:
    """流水线运行的**会话标题**（AI 输出会话标签的命名，纯展示、不进任何键）。

    用户拍板「任务标题取离他最近的那个标题」：任务绑定运行直接用任务标题；
    散文运行（``""``-键）取引用站点最近的标题——站点在 ```tasklist 围栏里
    （清单标题后、首个任务条目前）用**围栏标题**（info string 的 ``{ name: }``
    参数区优先，回落正文首个非空行）；否则取**按行距最近的
    任务条目标题**（双向外扩、同距取在前者）。都没有 → 起跑步骤标题 →
    ``fallback``（调用方传 ``chart_label``）。找不到站点（引用已被删等）→
    同样落步骤标题/fallback，**不做**「全文档最近任务」的猜测。
    """
    want = (task_title or "").strip()
    if want:
        return want
    target = (name or "").strip()
    if target and text:
        site_line = -1
        for nm, key, kind, line, _ins in document_flow_sites(text):
            if nm == target and key == "" and kind == "prose":
                site_line = line
                break
        if site_line >= 0:
            # ① tasklist 载体包含 → 围栏标题：info string 的 { name: }（新语法）
            #    优先，回落正文首个非空行（老规则；与 parse_tasklist_content 同源）
            for opener, closer in extract_tasklist_fences(text):
                if opener < site_line < closer:
                    head_title = tasklist_head_title(text.splitlines()[opener])
                    if head_title:
                        return head_title
                    for ln in text.splitlines()[opener + 1: closer]:
                        if ln.strip():
                            return ln.strip()
                    break
            # ② 按行距最近的任务条目标题（同距取在前者）
            titles = task_item_titles(text)
            n = len(text.splitlines())
            for dist in range(1, n):
                for idx in (site_line - dist, site_line + dist):
                    if 0 <= idx < n and idx in titles:
                        return titles[idx]
    return (step_title or "").strip() or (fallback or "").strip()


def flowref_private_prompt(text: str, name: str, task_title: str = "") -> str:
    """``(name, task_title)`` 引用站点的 **flowref 私有提示词**（围栏正文，非空才有）。

    双维精确匹配（与 ``find_flow_state(exact=True)`` / ``find_flow_ref_site``
    同口径）：名称 + 状态键都相等才命中，``task_title=""`` 只命中散文 ""-键
    站点、**不回退首个任务站点**——私有提示词是站点级的：写在哪条 flowref
    围栏里就只归那个调用处，同名流水线的其它引用不共享（用户原话「私有
    提示词，不跟其他任务共享」）。未命中/无正文返回 ""（调用方落 ③ 任务
    命中）。站点与正文来自 `task_list.flowref_site_prompts`（键计算复用
    `document_flow_sites`，勿再抄一份）。
    """
    target = (name or "").strip()
    if not target:
        return ""
    want = (task_title or "").strip()
    for nm, key, prompt in flowref_site_prompts(text):
        if nm == target and key == want:
            return prompt
    return ""


# ———— AI 投递 ————
def _local_exec_commands(body: str) -> list[str]:
    """节点内容里嵌套的 exec 围栏 → 各围栏的首行命令（本地执行提示用）。"""
    if not body:
        return []
    lines = body.splitlines()
    cmds: list[str] = []
    i = 0
    n = len(lines)
    while i < n:
        if _EXEC_FENCE_RE.match(lines[i]):
            mark = lines[i].strip().split()[0]
            j = i + 1
            while j < n and lines[j].strip() != mark:
                j += 1
            first = next((ln.strip() for ln in lines[i + 1:j] if ln.strip()), "")
            if first:
                cmds.append(first)
            i = j + 1
        else:
            i += 1
    return cmds


def _strip_local_commands(body: str) -> str:
    """去掉内容里的 exec 围栏代码（本地执行节点不把命令原文投给 AI）。"""
    if not body:
        return body
    lines = body.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)
    while i < n:
        if _EXEC_FENCE_RE.match(lines[i]):
            mark = lines[i].strip().split()[0]
            j = i + 1
            while j < n and lines[j].strip() != mark:
                j += 1
            i = j + 1
            continue
        out.append(lines[i])
        i += 1
    return "\n".join(out).strip()


def _render_node(node: FlowNode, chart: FlowChart) -> list[str]:
    """投递单个节点。

    缩进只用 2 空格一级：`- ` 的项目内容列是 2，缩进 ≥6 会被 markdown 当成缩进代码块。
    """
    block: list[str] = [f"- [{flow_status_label(node.status)}] {node.id} {node.headline}"]
    if node.status == STATUS_BLOCKED:
        block.append("  · 阻塞中，优先分析阻塞原因")
    elif node.status == STATUS_IN_PROGRESS:
        block.append("  · 继续进行中，推进到完成")
    if node.deps:
        block.append(f"  · 依赖：{', '.join(node.deps)}")

    if node.is_local:
        cmds = _local_exec_commands(node.body)
        block.append("  · 本地执行（宿主直接跑，不要你执行）：" + "、".join(f"`{c}`" for c in cmds))
        rest = _strip_local_commands(node.detail)
        if rest:
            block.append("  · 正文：")
            block.extend(f"    {ln}" for ln in rest.splitlines())
        return block

    detail = node.detail
    if detail:
        block.append("  · 正文：")
        block.extend(f"    {ln}" for ln in detail.splitlines())
    return block


# ———— 宿主执行器（逐节点串行）————
def render_pipeline_for_node(
    chart: FlowChart,
    node: FlowNode,
    *,
    step: int = 0,
    total: int = 0,
    goal: str = "",
    previous: str = "",
) -> str:
    """渲染**单个节点**的宿主执行提示词（执行器逐节点调用，一次一个节点）。

    **流程定义不进提示词**（用户明确要求：流水线是本地执行的流程，节点清单/
    依赖图不给 AI 模型）——提示词只含：执行方式说明、**当前节点**（``_render_node``
    渲染，带节点自己的任务描述）、本次目标、上一个节点的结论、约束。推进次序
    由宿主执行器掌握，AI 不需要知道别的节点。``previous`` 是上一个节点的结论
    摘要（首节点传空）。
    """
    label = chart_label(chart)
    parts: list[str] = [
        f"## 🔀 流水线执行：{label}（第 {step}/{total} 个节点）",
        "",
        "本流水线由宿主的执行器**逐节点顺序执行**：每个节点一次独立的 AI 调用，节点之间共享"
        "同一会话（你在此前节点里做过的改动与结论都在）。**本次只做下面的「当前节点」**，"
        "不要抢做后续节点，也不要把整条流水线一次性做完。",
        "",
        "### 当前节点",
    ]
    parts.extend(_render_node(node, chart))

    if goal.strip():
        parts.append("")
        parts.append("### 本次目标（用户诉求）")
        parts.append(goal.strip())

    parts.append("")
    parts.append("### 上一个节点的结论")
    prev = (previous or "").strip()
    if prev:
        if len(prev) > _PREV_RESULT_CHAR_CAP:
            prev = prev[:_PREV_RESULT_CHAR_CAP] + f"\n…（已截断，原文 {len(previous.strip())} 字符）"
        parts.append(prev)
    else:
        parts.append("（本节点是第一个，无前序结论）")

    # 工作范围约束只在有「本次目标」时出现：目标（任务正文 / flowref 私有提示词 /
    # 散文运行的步骤范围回退）就是用户为该次运行划定的对象清单；无目标时提它会
    # 悬空（AI 无从知道「范围」指什么）。真机 second 项目 #7/#8 报过：散文运行
    # goal 落空，AI 把项目里所有库都当成自己的执行对象。
    scope_rule = (
        "**工作范围以「本次目标」划定的对象为准**（其中的库/模块/路径），"
        "不要处理本次目标之外的模块或无关文件；"
        if goal.strip()
        else ""
    )
    parts.append("")
    parts.append(
        "**约束**：只完成「当前节点」这一件事；"
        + scope_rule
        + "完成后用一段话总结「做了什么、产出在哪、下一个节点需要注意什么」——该总结会作为"
        "下一个节点的衔接信息。若本节点无法完成，明确说明原因与缺什么，不要伪造完成。"
    )
    return "\n".join(parts)


def resolve_pipeline_goal(
    editor_text: str,
    chart: FlowChart,
    typed_input: str = "",
    task_title: str = "",
    step_scope: str = "",
) -> str:
    """解析「用户诉求」——**唯一**的优先级链，面板与执行器共用，勿各自实现。

    ① AI 输入框已输入 → 用它；
    ② **flowref 私有提示词**（``flowref_private_prompt``）——```flowref 围栏
       正文非空时它就是本次目标，**站点级私有**：写在哪条引用里就只归那个
       调用处，同名流水线的其它任务/引用不共享（与 ① 同为「用户直书提示词」
       通道，① 是点击时的瞬时输入、② 是文档里的持久内容，故 ① 更高）；
    ③ 任务命中（``find_task_for_flow`` 的 task_title 语义）——``task_title`` 给了
       （▶ 来自任务卡片 / 调用处清单头部）要求**流水线名 + 任务标题双命中**；
       未命中返回 None、**不回退首个绑定任务**——回退会把「点第二个任务 ▶ 却跑
       第一个任务内容」的 bug 请回来（陈旧标题时宁可用 ④/⑤ 兜底）。没给标题 → 首个
       `@FLOW <本流水线名>` 绑定的任务（块头 ▶ 无标题时的回退语义）；
    ④ **散文站点回退（prose run，「步骤即范围」）**——``task_title`` 为空（散文
       ""-键运行）且 ``editor_text`` 里确有 ``(name, "")`` 散文站点时，``step_scope``
       （宿主传入的**起跑步骤**文本，标题 + 正文；步骤切不出来传 ""）剥掉 flow
       围栏后就是本次目标：**调用处所在步骤 = 用户为该次运行划定的范围**，正文
       里的库名/代码路径/clone 地址正是范围声明。没有这一档，散文运行的 goal
       落空、AI 只见节点描述，会把项目里所有对象都当成自己的执行对象（真机
       second 项目 #7/#8 报过）。排在 ③ 之后（步骤里有绑定任务时任务正文更
       具体）、⑤ 之前（调用处专属范围 > 定义泛述标题）；exec/gitbash 围栏保留
       （与 ③ 同一剥链——clone 地址、库路径正是范围信息）；
    ⑤ 围栏正文的标题行；
    ⑥ 空串（调用方据此省略「本次目标」段）。
    """
    typed = (typed_input or "").strip()
    if typed:
        return typed
    want = (task_title or "").strip()
    name = (chart.name or "").strip()
    if name:
        private = flowref_private_prompt(editor_text, name, task_title)
        if private:
            return private
    task = None
    if name:
        tasks = list(parse_task_sections(editor_text)) + list(parse_tasklist_fences(editor_text))
        task = find_task_for_flow(tasks, name, task_title=want)
    if task is not None:
        # 剥掉任务正文里的全部流水线痕迹（@FLOW 行 + flowref 引用围栏 + 定义围栏 +
        # 调用处清单围栏——都是本地执行的状态机，不是给 AI 的内容，见
        # CLAUDE.md #16「流程不进提示词」）
        body = strip_flow_state_fences(
            strip_flowchart_fences(strip_task_flow_refs(task.body))
        ).strip()
        title = task.title.strip()
        if title and body:
            return f"{title}\n\n{body}"
        return title or body
    # ④ 散文站点回退（prose run）：起跑步骤的正文 = 该次运行的范围声明（见 docstring）
    if want == "" and step_scope.strip() and name:
        if find_flow_ref_site(editor_text, name, "") == "prose":
            body = strip_flow_state_fences(
                strip_flowchart_fences(strip_task_flow_refs(step_scope))
            ).strip()
            if body:
                return body
    return (chart.heading or "").strip()


