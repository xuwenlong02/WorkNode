"""流水线（flowchart_ai 围栏插件）验证脚本 —— **新语法**。

纯 Python + 离屏 QtWidgets，**不实例化 WebEngine**（沙箱里 setHtml 必崩）；
涉及页面模板/JS/CSS 的部分只做源码断言（与 scripts_verify_md_plugins 同规矩）。

新语法（旧写法 `A[✓]` 已废弃、不兼容）::

    [状态] id{扩展}: 内容首行
        后续内容，直到下一个节点定义 / 边行

覆盖：
1. 基本语法：`[状态] id{扩展}: 内容`、状态括号可省、空首行、缩进定义行、方向/标题。
2. id 限制：**带中括号**放宽到非 ASCII（中文 id 可用），**裸定义**仍只认 ASCII 字母
   （中文散文里的 `注意:` 不能被当成新节点、把内容切碎）；中括号必须在 id **之前**；
   中括号里非状态字符不算定义行（引用式链接 `[链接]: url` 两层保护）。
2b. 中文 id 端到端：解析 / 链式中文边 / 拓扑序 / 写回 / AI 投递过滤 / 渲染 / 布局。
3. 边是**唯一**推进机制（声明只定义内容）、链式边、线型、去重、自环、自动补节点。
4. 队列节点 `{max=N}`：内容是 `- []` 任务队列，每项独立状态与正文，行号可定位。
5. 代码围栏内的 `A: x` / `A --> B` 不当语法；嵌套 exec 围栏 → 本地执行节点。
6. 围栏定位（外层更多反引号可嵌套）、`%%` 注释、边后散文字进 loose、strip。
7. 写回：替换括号 / 自动补括号 / 精确命中不误伤同名子串 / 队列任务写回 / 行尾保留。
8. AI 投递：ai_done/done（节点与队列任务）**不提交**，按依赖拓扑排序，
   本地执行节点只列命令首行。
9. 插件渲染：**左→右节点图**（圆 + 加粗标题 + 灰状态行 + 贝塞尔连线）、内容进 hidden 载荷、
   悬浮浮层 / 点击固定的详情区骨架、队列任务内嵌可交互列表、徽章、散文字、下拉禁用。
9b. 布局纯函数（core.md_plugins.flowchart_layout）：分层 / 行序 / 汇合居中 / 坐标确定性 / 覆盖画布 / 有环兜底。
10. 源码断言：markdown_preview 桥接/哨兵/就地更新/CSS、schedule_editor 写回接线、
    start_work 注入 + 剥离。
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from core.md_plugins.flowchart_ai import (  # noqa: E402
    FLOW_STATE_FENCE_NAME,
    FLOW_STATUS_ALL,
    NOT_SUBMITTED_STATUSES,
    apply_flow_state,
    build_flow_state_fence,
    chart_label,
    count_flowchart_name,
    default_flow_state_entries,
    extract_flow_states,
    extract_flowchart_contents,
    extract_flowchart_fences,
    find_flow_state,
    find_flow_state_status,
    find_flowchart_by_name,
    flow_fence_fingerprint,
    flowref_private_prompt,
    insert_flow_state_fence,
    node_skip_reason,
    parse_flow_state_content,
    parse_flowchart_content,
    parse_flowchart_fences,
    render_pipeline_for_node,
    resolve_pipeline_goal,
    runnable_nodes,
    split_flow_state_args,
    strip_flow_state_fences,
    strip_flowchart_fences,
    update_flow_state_in_text,
)
from core.md_plugins.flowchart_layout import NODE_R, NODE_W, ROW_H, layout_flowchart  # noqa: E402
from core.md_plugins import PluginContext, render_markdown  # noqa: E402

PASS = 0
FAIL: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    global PASS
    if ok:
        PASS += 1
    else:
        FAIL.append(f"{name}{(' — ' + detail) if detail else ''}")


def eq(name: str, got, want) -> None:
    check(name, got == want, f"got={got!r} want={want!r}")


B3 = "`" * 3
B4 = "`" * 4


def fence(body: str, mark: str = B3) -> str:
    """包一层 ```flowchart_ai 围栏（mark 可更长以支持内层嵌套围栏）。"""
    return mark + "flowchart_ai\n" + body + "\n" + mark + "\n"


def named_fence(body: str, name: str = "流程名", alias: str = "flowchart_ai",
                mark: str = B3) -> str:
    """带名称的围栏：info string 参数区 = ``flowchart_ai { name: "名称" }``。"""
    info = f'{alias} {{ name: "{name}" }}' if name else alias
    return mark + info + "\n" + body + "\n" + mark + "\n"


def state_fence(name: str, body: str, task: str = "", mark: str = B3) -> str:
    """```flow_status { name: 名称, task: 任务标题 }``` 调用处状态清单围栏。"""
    info = f'{FLOW_STATE_FENCE_NAME} {{ name: "{name}"'
    if task:
        info += f', task: "{task}"'
    info += " }"
    return mark + info + "\n" + body + "\n" + mark + "\n"


def render_doc(md: str, **kw) -> str:
    """端到端渲染**整篇文档**（带 ``document``，供调用处插件回查定义）。"""
    return render_markdown(md, PluginContext(document=md, **kw))


def call_site(name: str, def_body: str, task: str = "任务甲",
              entries: str = "", mark: str = B4) -> str:
    """一份「定义围栏 + @FLOW 调用处 + 状态清单」的完整文档（渲染验收的标准形态）。"""
    return (named_fence(def_body, name, mark=mark)
            + f"\n@FLOW {name}\n\n" + state_fence(name, entries, task))


# ══════════════════════════════════════════════════════════════════
# 1. 基本语法：[状态] id{扩展}: 内容
# ══════════════════════════════════════════════════════════════════
print("=" * 70)
print("1. 基本语法：[状态] id{扩展}: 内容")
print("=" * 70)

base = "\n".join([
    "graph LR",
    "发布流水线",
    "",
    "[✓] A: 修复登录鉴权",
    "    已完成，仅作背景",
    "",
    "[▶] B: 补单测",
    "    先写用例再补实现",
    "    - 边界值",
    "",
    "[] C: 汇总验证",
    "",
    "A --> B",
    "B --> C",
])
chart = parse_flowchart_content(base)

eq("方向声明解析", chart.direction, "LR")
eq("标题 = 首个非节点行", chart.heading, "发布流水线")
eq("节点数", len(chart.nodes), 3)
eq("节点 id 顺序", [n.id for n in chart.nodes], ["A", "B", "C"])

a, b, c = chart.nodes
eq("状态（✓=done）", a.status, "done")
eq("状态（▶=in_progress）", b.status, "in_progress")
eq("状态（空括号=pending）", c.status, "pending")
eq("标题=内容首行", b.headline, "补单测")
eq("正文=去掉首行后的内容", b.detail, "先写用例再补实现\n- 边界值")
eq("内容去公共缩进", b.body, "补单测\n先写用例再补实现\n- 边界值")
check("全是普通节点（队列节点已删除）", all(n.is_local is False for n in chart.nodes))
eq("依赖（入边）", [n.deps for n in chart.nodes], [[], ["A"], ["B"]])
eq("边（src,dst）", [(s, d) for s, d, _ in chart.edges], [("A", "B"), ("B", "C")])
check("全部有定义行", all(n.defined for n in chart.nodes))

# 定义不带状态括号 = 未开始；写回时要能补上括号
chart2 = parse_flowchart_content("A: 无状态括号\nA --> A\n")
eq("无括号定义 = pending", chart2.node("A").status, "pending")
eq("无括号 bracketed=False", chart2.node("A").bracketed, False)

# 定义不带内容（`A:` 后直接换行）
chart3 = parse_flowchart_content("[▶] A:\n    只有后续行\n")
eq("空首行定义的状态", chart3.node("A").status, "in_progress")
eq("空首行定义的内容", chart3.node("A").body, "只有后续行")

# 缩进的定义行（写在列表里也能认）
chart4 = parse_flowchart_content("    [✓] A: 缩进定义\n")
eq("缩进定义行可识别", chart4.node("A").status, "done")
eq("缩进定义行 id", chart4.node("A").id, "A")


# ══════════════════════════════════════════════════════════════════
# 2. id 只认 ASCII 字母；状态括号必须在最前
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("2. id 限制 + 状态括号位置")
print("=" * 70)

cn = parse_flowchart_content("A: 英文才算\n登录: 中文 id 不算节点\n")
eq("中文 id 不被识别成节点", [n.id for n in cn.nodes], ["A"])
check("中文行落进正文", "登录: 中文 id 不算节点" in cn.node("A").body,
      repr(cn.node("A").body))

# 中括号在 id 之后（旧写法）不再是状态 → 整行不是定义行
eq("旧写法 A[✓]: 不识别为节点",
   len(parse_flowchart_content("A[✓]: 旧写法\n").nodes), 0)

# 中括号里不是状态字符 → 不是定义行（markdown 引用式链接不会被误判）
eq("非状态中括号不算定义",
   [n.id for n in parse_flowchart_content("[链接]: https://x\nA: 真节点\n").nodes], ["A"])

# 边行前面带状态括号 → 不合法边行（会当上一节点的正文）
weird = parse_flowchart_content("A: x\n[✓] A --> B\n")
eq("边行不认状态括号", len(weird.edges), 0)
check("非法边行不当边、留作正文", "[✓] A --> B" in weird.node("A").body,
      repr(weird.node("A").body))


# ══════════════════════════════════════════════════════════════════
# 2b. 中文 id：**带中括号**的定义行放宽到非 ASCII；裸定义仍只认 ASCII
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("2b. 中文 id（带中括号才放宽）")
print("=" * 70)

CN_PIPE = (
    "graph TD\n"
    "\n"
    "[]适配补全: 按照flutter_supplement检测并补全文档用例\n"
    "[]修复文档: 依次按flutter-fix, flutter-md 跑一遍修复文档\n"
    "[]CodeCheck: 使用flutter-code-check技能检测一遍code check问题，检查所有的arkts代码,并修改。\n"
    "[]提交修复: 使用git-precommit-cleanup技能再跑一遍，有些明显没有修改，不应该出现在git status里，但是不要提交，留给用户自己提交\n"
    "[]名称修正: 使用flutter-name修正名称\n"
    "\n"
    "适配补全 --> 修复文档 --> CodeCheck --> 名称修正 --> 提交修复\n"
)
cn_chart = parse_flowchart_content(CN_PIPE)

eq("中文 id：五个节点全部识别",
   [n.id for n in cn_chart.nodes],
   ["适配补全", "修复文档", "CodeCheck", "提交修复", "名称修正"])
check("中文 id：全部有定义行", all(n.defined for n in cn_chart.nodes))
eq("中文 id：全部未开始", [n.status for n in cn_chart.nodes], ["pending"] * 5)
eq("中文 id：空中括号 bracketed=True", [n.bracketed for n in cn_chart.nodes], [True] * 5)
eq("中文 id：内容首行不被吞", cn_chart.node("适配补全").body,
   "按照flutter_supplement检测并补全文档用例")
eq("中文 id：链式中文边拆成四段",
   [(s, d) for s, d, _ in cn_chart.edges],
   [("适配补全", "修复文档"), ("修复文档", "CodeCheck"),
    ("CodeCheck", "名称修正"), ("名称修正", "提交修复")])
eq("中文 id：声明顺序 ≠ 推进顺序（依赖来自边）",
   cn_chart.node("提交修复").deps, ["名称修正"])
eq("中文 id：拓扑序", [n.id for n in cn_chart.ordered()],
   ["适配补全", "修复文档", "CodeCheck", "名称修正", "提交修复"])
eq("中文 id：无散文字", cn_chart.loose, [])
eq("中文 id：方向声明仍生效", cn_chart.direction, "TD")

# 「扩展槽」已整体删除（用户明确「整体删掉队列节点」）：`{` 不在宽 id 字符集内，
# 含 `{k=v}` 的整行**不再是定义行** → 退化成标题/正文。这是有意的、可见的行为。
cn_st = parse_flowchart_content("[▶] 打包{max=3}: 并行\n- [] 打前端包\n")
eq("删除扩展槽：含 {k=v} 的行不再是节点", cn_st.nodes, [])
eq("删除扩展槽：该行退化为标题", cn_st.heading, "[▶] 打包{max=3}: 并行")
eq("删除扩展槽：后随勾选行落进 loose（不静默丢弃）", cn_st.loose, ["- [] 打前端包"])

# 普通节点后面跟勾选列表 = 普通正文（不再是任务队列，不破坏解析）
_degraded = parse_flowchart_content("[] 打包: 并行打三个包\n- [] 打前端包\n- [✓] 打后端包\n")
eq("删除扩展槽：勾选行成为普通节点正文",
   _degraded.node("打包").body, "并行打三个包\n- [] 打前端包\n- [✓] 打后端包")
eq("删除扩展槽：正文里的勾选行不产生额外节点",
   [n.id for n in _degraded.nodes], ["打包"])
eq("删除扩展槽：description 返回全文（无队列分支）",
   _degraded.node("打包").description, "并行打三个包\n- [] 打前端包\n- [✓] 打后端包")

# 无中括号的裸节点 + {k=v} 同理退化（宽字符集只对**带中括号**的定义行开放）
_ext = parse_flowchart_content("[] C{foo=1}: x\n")
eq("删除扩展槽：{k=v} 裸节点整行不作定义", _ext.nodes, [])
eq("删除扩展槽：退化为标题", _ext.heading, "[] C{foo=1}: x")

# 裸定义（无中括号）仍只认 ASCII —— 中文散文不能被当成新节点
eq("裸中文定义仍不算节点",
   [n.id for n in parse_flowchart_content("A: 英文才算\n登录: 中文 id 不算节点\n").nodes], ["A"])
bare_cn = parse_flowchart_content("[]A: 甲\n注意: 别搞错\n")
eq("裸中文散文不切碎节点", [n.id for n in bare_cn.nodes], ["A"])
check("裸中文散文落进正文", "注意: 别搞错" in bare_cn.node("A").body,
      repr(bare_cn.node("A").body))

# 引用式链接：中括号里不是单个状态字符 → 不是定义行（两层保护都还在）
eq("中文引用式链接不算定义",
   [n.id for n in parse_flowchart_content("[链接]: https://x\n[✓] A: 真节点\n").nodes], ["A"])
eq("中文引用式链接不算定义（带空格）",
   [n.id for n in parse_flowchart_content("[说明] 打包: y\n[✓] A: 真节点\n").nodes], ["A"])

# 中文 id 的写回：**调用处**清单行里那个状态字符被替换（定义括号不再被改写）
cn_state_doc = "@FLOW 流程甲\n\n" + state_fence(
    "流程甲", "\n".join(f"- [ ] {n}" for n in
                       ("适配补全", "修复文档", "CodeCheck", "名称修正", "提交修复")),
    "任务甲")
cn_written = update_flow_state_in_text(cn_state_doc, "流程甲", "任务甲", "CodeCheck", "done")
check("中文 id 写回：清单行状态字符被替换",
      "- [✓] CodeCheck" in cn_written,
      repr([ln for ln in cn_written.splitlines() if "CodeCheck" in ln]))
check("中文 id 写回：其余行逐字不变",
      cn_written == cn_state_doc.replace("- [ ] CodeCheck", "- [✓] CodeCheck"))
cn_written2 = update_flow_state_in_text(
    cn_state_doc, "流程甲", "任务甲", "适配补全", "in_progress")
check("中文 id 写回：首个节点", "- [▶] 适配补全" in cn_written2)
# R2：定义里新加的节点在清单里没有行 → **追加到 closer 之前**，绝不失败
cn_written3 = update_flow_state_in_text(
    cn_state_doc, "流程甲", "任务甲", "新节点", "blocked")
check("中文 id 写回：缺行自动追加（R2）", "- [!] 新节点" in cn_written3)
check("中文 id 写回：追加在闭围栏之前（不进围栏外）",
      cn_written3.index("- [!] 新节点") < cn_written3.rindex("```"))
# R3：块整体不存在 → 原样返回（调用方据此判 False → 执行器中断）
eq("中文 id 写回：块不存在 → 原样返回（R3）",
   update_flow_state_in_text("普通正文\n", "流程甲", "任务甲", "CodeCheck", "done"),
   "普通正文\n")
# 两个维度都要命中：任务标题不同 → 不是同一个块
eq("调用处选择器：任务标题不匹配 → 不改",
   update_flow_state_in_text(cn_state_doc, "流程甲", "别的任务", "CodeCheck", "done"),
   cn_state_doc)

# 中文 id 的节点提示词：流程定义不进提示词（用户明确要求），只投当前节点
cn_ai_src = fence(CN_PIPE.replace("[]名称修正", "[✓]名称修正"))
cn_ai_chart = parse_flowchart_fences(cn_ai_src)[0]
cn_prompt = render_pipeline_for_node(cn_ai_chart, cn_ai_chart.node("适配补全"),
                                     step=1, total=4)
check("中文 id 节点提示词：当前节点在列",
      "- [未开始] 适配补全 按照flutter_supplement" in cn_prompt, cn_prompt)
check("中文 id 节点提示词：其它节点不进提示词", "名称修正" not in cn_prompt
      and "修复文档" not in cn_prompt, cn_prompt)
check("中文 id 节点提示词：依赖边不进提示词", "-->" not in cn_prompt)

# 中文 id 的渲染：data-node-id / 下拉框 / 载荷都在（渲染**调用处**，图与清单都在那儿）
cn_html = render_doc(call_site("适配流程", CN_PIPE))
for nid in ("适配补全", "修复文档", "CodeCheck", "名称修正", "提交修复"):
    check(f"中文 id 渲染：data-node-id={nid}", f'data-node-id="{nid}"' in cn_html)
check("中文 id 渲染：状态下拉框带中文 id",
      'class="flow-toggle" data-node-id="适配补全"' in cn_html)
check("中文 id 渲染：载荷 div 常驻", cn_html.count('class="flow-node-content"') == 5,
      str(cn_html.count('class="flow-node-content"')))
# 节点上只显示名称（冒号前），任务描述全文进载荷（悬浮/点击才看）
check("中文 id 渲染：节点标题=名称", '<span class="flow-node-title">修复文档</span>' in cn_html)
check("中文 id 渲染：节点标题=名称（英文 id 的节点）",
      '<span class="flow-node-title">CodeCheck</span>' in cn_html)
check("中文 id 渲染：节点上不出现任务描述",
      '<span class="flow-node-title">依次按flutter-fix' not in cn_html)
check("中文 id 渲染：描述全文进载荷",
      "依次按flutter-fix, flutter-md 跑一遍修复文档" in cn_html)
check("中文 id 渲染：CodeCheck 描述进载荷",
      "使用flutter-code-check技能检测一遍code check问题" in cn_html)
# `description` 属性语义：普通节点 = 冒号后 **全文**（不像 headline/detail 那样切首行）
eq("description = 冒号后全文", cn_chart.node("修复文档").description,
   "依次按flutter-fix, flutter-md 跑一遍修复文档")
eq("description 与 body 一致（普通节点）",
   cn_chart.node("CodeCheck").description, cn_chart.node("CodeCheck").body)
# 队列节点已删除：后面的勾选行只是**普通正文**，description 返回全文
eq("勾选行不再是任务，description 返回全文",
   parse_flowchart_content("[] 打包: 并行打三个包\n- [] 打前端包\n")
   .node("打包").description, "并行打三个包\n- [] 打前端包")

# 布局：中文 id 不影响分层/坐标确定性
cn_lay = layout_flowchart(cn_chart)
eq("中文 id 布局：分层 0..4", {n.id: n.layer for n in cn_lay.nodes},
   {"适配补全": 0, "修复文档": 1, "CodeCheck": 2, "名称修正": 3, "提交修复": 4})
eq("中文 id 布局：每层单行", {n.id: n.row for n in cn_lay.nodes},
   {n.id: 0 for n in cn_lay.nodes})
eq("中文 id 布局：边数", len(cn_lay.edges), 4)
eq("中文 id 布局：确定性", layout_flowchart(cn_chart), cn_lay)


# ══════════════════════════════════════════════════════════════════
# 3. 边：唯一推进机制 + 自动补节点 + 去重 + 自环
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("3. 边 = 唯一推进机制")
print("=" * 70)

edge_only = parse_flowchart_content("A: 甲\nB: 乙\nA --> B\n")
eq("依赖来自边", edge_only.node("B").deps, ["A"])

# 只声明、无边 → 无依赖（声明只是定义内容）
no_edge = parse_flowchart_content("A: 甲\nB: 乙\n")
eq("无边的声明不产生依赖", [n.deps for n in no_edge.nodes], [[], []])

# 边里出现从未定义的 id → 自动补节点（line=-1，不可写状态）
auto = parse_flowchart_content("A: 甲\nA --> Z\n")
znode = auto.node("Z")
check("边端点自动补节点", znode is not None)
eq("自动补节点未开始", znode.status, "pending")
eq("自动补节点 defined=False", znode.defined, False)
eq("自动补节点 line=-1", znode.line, -1)

# 重复边只留一条
eq("重复边去重", len(parse_flowchart_content("A: 甲\nB: 乙\nA --> B\nA --> B\n").edges), 1)

# 自环丢弃
selfloop = parse_flowchart_content("A: 甲\nA --> A\n")
eq("自环丢弃", len(selfloop.edges), 0)
eq("自环不进依赖", selfloop.node("A").deps, [])

# 链式边 & 线型
chain = parse_flowchart_content("A: 甲\nB: 乙\nC: 丙\nA --> B -.-> C\n")
eq("链式边拆成两段", [(s, d) for s, d, _ in chain.edges], [("A", "B"), ("B", "C")])
eq("虚线线型保留", chain.edges[1][2], "-.->")
eq("粗线线型保留",
   parse_flowchart_content("A: 甲\nB: 乙\nA ==> B\n").edges[0][2], "==>")


# ══════════════════════════════════════════════════════════════════
# 4. 流水线命名（围栏 info string）——队列节点已整体删除
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("4. 流水线命名 + 按名定位 + 指纹")
print("=" * 70)

_named = named_fence("graph TD\n[ ] A: 甲\n[ ] B: 乙\nA --> B\n", "适配补全流程")
eq("围栏名：捕获到 chart.name",
   parse_flowchart_fences(_named)[0].name, "适配补全流程")
eq("围栏名：chart_label 用名称",
   chart_label(parse_flowchart_fences(_named)[0]), "适配补全流程")
eq("无名围栏：name 为空串（旧写法仍可解析）",
   parse_flowchart_fences(fence("graph TD\n[ ] A: 甲\n"))[0].name, "")
eq("无名围栏：chart_label 回退 heading",
   chart_label(parse_flowchart_fences(fence("我的流程图\n[ ] A: 甲\n"))[0]), "我的流程图")
eq("chart_label 三级回退：都空 → （未命名）",
   chart_label(parse_flowchart_content("")), "（未命名）")

# flowchart 别名（预览能渲染、AI 侧也必须看得见）
eq("flowchart 别名同样解析",
   parse_flowchart_fences(named_fence("graph TD\n[ ] A: 甲\n", "", alias="flowchart"))[0].nodes[0].id, "A")

# extract_flowchart_fences：(名称, 正文)
_fences = extract_flowchart_fences(
    "前言\n" + named_fence("graph TD\n[ ] A: 甲\n", "流程一")
    + "\n中间\n" + named_fence("graph TD\n[ ] B: 乙\n", "流程二"))
eq("extract_flowchart_fences 名称", [n for n, _ in _fences], ["流程一", "流程二"])
eq("extract_flowchart_fences 正文含节点", _fences[1][1].strip().splitlines()[0], "graph TD")
eq("extract_flowchart_contents 保留旧签名",
   len(extract_flowchart_contents(fence("graph TD\n[ ] A: 甲\n"))), 1)

# 按名定位 + 重名计数
_two = (named_fence("graph TD\n[ ] A: 甲\n", "流程一")
        + "\n" + named_fence("graph TD\n[ ] B: 乙\n", "流程二"))
eq("find_flowchart_by_name 命中",
   find_flowchart_by_name(_two, "流程二").nodes[0].id, "B")
eq("find_flowchart_by_name 未命中 → None",
   find_flowchart_by_name(_two, "不存在"), None)
eq("count_flowchart_name 计数", count_flowchart_name(_two, "流程一"), 1)
eq("count_flowchart_name 重名计数",
   count_flowchart_name(_two + "\n" + named_fence("graph TD\n[ ] C: 丙\n", "流程一"),
                        "流程一"), 2)

# 指纹：同一围栏稳定、内容变了就变
_fp_text = named_fence("graph TD\n[ ] A: 甲\n", "流程一")
eq("指纹稳定", flow_fence_fingerprint(_fp_text, "流程一"),
   flow_fence_fingerprint(_fp_text, "流程一"))
check("指纹随内容变化",
      flow_fence_fingerprint(_fp_text, "流程一")
      != flow_fence_fingerprint(named_fence("graph TD\n[ ] A: 乙\n", "流程一"), "流程一"))

# 两条同名流水线的**调用处**清单：按 (name, task_title) 双维度定位，互不串扰
_same = (state_fence("流程一", "- [ ] A\n- [ ] B", "任务甲")
         + "\n" + state_fence("流程一", "- [ ] A\n- [ ] C", "任务乙"))
_w = update_flow_state_in_text(_same, "流程一", "任务乙", "A", "done")
eq("按 (name, task) 写回命中第二块",
   find_flow_state_status(_w, "流程一", "A", "任务乙"), "done")
eq("按 (name, task) 写回不动第一块",
   find_flow_state_status(_w, "流程一", "A", "任务甲"), "pending")
_w2 = update_flow_state_in_text(_same, "流程一", "任务甲", "A", "done")
eq("换一个 task 维度改的是另一块",
   find_flow_state_status(_w2, "流程一", "A", "任务甲"), "done")
eq("换一个 task 维度不动第二块",
   find_flow_state_status(_w2, "流程一", "A", "任务乙"), "pending")

# 可跑节点 / 跳过原因（渲染 ▶ 与执行器计划共用同一份判据）
_skip_chart = parse_flowchart_content(
    "graph TD\n[ ] A: 甲\n[🤖] B: 乙\n[✓] C: 丙\nA --> B\nA --> C\nA --> D\n"
)
eq("runnable_nodes 只含可跑的", [n.id for n in runnable_nodes(_skip_chart)], ["A"])
check("node_skip_reason：AI完成/完成", "不提交" in node_skip_reason(_skip_chart.node("B"))
      and "不提交" in node_skip_reason(_skip_chart.node("C")))
check("node_skip_reason：无定义行", "无定义" in node_skip_reason(_skip_chart.node("D")))
eq("node_skip_reason：可跑的返回空串", node_skip_reason(_skip_chart.node("A")), "")


# ══════════════════════════════════════════════════════════════════
# 5. 代码围栏内的语法不解析；嵌套 exec → 本地执行
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("5. 围栏嵌套：内容里的代码不当语法，exec 围栏 = 本地执行")
print("=" * 70)

nested_body = "\n".join([
    "[!] E: 本地跑测试",
    "    " + B3 + "gitbash",
    "    A: 这不是节点定义",
    "    pytest -q tests/",
    "    " + B3,
    "A --> E",
])
nc = parse_flowchart_content(nested_body)
e = nc.node("E")
# 只有边端点 A 被自动补出（无定义行）；围栏里的 `A: 这不是节点定义` 没把它变成定义
eq("代码围栏内的 id: 不产生定义节点",
   [(n.id, n.defined) for n in nc.nodes], [("E", True), ("A", False)])
eq("exec 围栏进正文（保留原文）", (B3 + "gitbash") in e.body, True)
eq("is_local（嵌套 exec）", e.is_local, True)
eq("纯文本节点非 local", parse_flowchart_content("A: x\n").node("A").is_local, False)


# ══════════════════════════════════════════════════════════════════
# 6. 围栏定位（可变长反引号）/ 注释 / 散文字
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("6. 围栏定位 / 注释 / 散文字")
print("=" * 70)

doc = ("上文\n\n" + fence("[✓] A: 甲\nA --> B") + "\n中间\n\n"
       + fence("[] C: 丙") + "\n下文\n")
charts = parse_flowchart_fences(doc)
eq("多个围栏", len(charts), 2)
eq("第一张节点", [n.id for n in charts[0].nodes], ["A", "B"])
eq("第二张节点", [n.id for n in charts[1].nodes], ["C"])

# 外层更多反引号 → 内层围栏不截断
outer = "\n".join([
    B4 + "flowchart_ai",
    "[] C: 并行",
    "    说明文字",
    "    " + B3 + "gitbash",
    "    echo hi",
    "    " + B3,
    "C --> D",
    "D: 收尾",
    B4,
])
ocs = parse_flowchart_fences(outer)
eq("外层 4 反引号：不提前截断", len(ocs), 1)
eq("外层 4 反引号：节点齐全", [n.id for n in ocs[0].nodes], ["C", "D"])
check("外层 4 反引号：C 是本地执行节点（内嵌 exec 围栏）", ocs[0].node("C").is_local)

# %% 注释整行丢弃
cmt = parse_flowchart_content("%% 这是注释\nA: 甲\n")
eq("注释行被丢弃", [n.id for n in cmt.nodes], ["A"])
check("注释不进正文", "注释" not in cmt.node("A").body)

# 边之后的散文字进 loose（不静默丢失）
eq("散文字进 loose",
   parse_flowchart_content("A: 甲\nB: 乙\nA --> B\n散落的说明文字\n").loose,
   ["散落的说明文字"])

# strip 掉围栏（AI 提示词避免重复）
stripped = strip_flowchart_fences(doc)
check("strip 后无 flowchart_ai", "flowchart_ai" not in stripped)
check("strip 保留围栏外文字", "上文" in stripped and "下文" in stripped)


# ══════════════════════════════════════════════════════════════════
# 7. 状态写回：替换 / 插入括号 / 行尾与无关行不动
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("7. 状态写回：替换 / 插入括号 / 行尾与无关行不动")
print("=" * 70)

wtext = "@FLOW 流程甲\n\n" + state_fence(
    "流程甲", "\n".join([
        "- [✓] A",
        "- [ ] AA",
        "- [ ] C",
    ]), "任务甲") + "\n尾部正文\n"

# R1：行存在 → 只改那一行的状态字符
out = update_flow_state_in_text(wtext, "流程甲", "任务甲", "A", "in_progress")
check("写回替换已有状态字符", "- [▶] A" in out.splitlines())
eq("其余行不变", sum(1 for x, y in zip(wtext.splitlines(), out.splitlines()) if x != y), 1)
check("文件末尾换行保留", out.endswith("尾部正文\n"))

# R2：行缺失（定义里新加了节点）→ 追加到 closer 之前，绝不失败
out2 = update_flow_state_in_text(wtext, "流程甲", "任务甲", "新节点", "blocked")
check("缺行自动追加", "- [!] 新节点" in out2.splitlines())
eq("追加后状态一致",
   find_flow_state_status(out2, "流程甲", "新节点", "任务甲"), "blocked")
check("追加行在闭围栏之前", out2.index("- [!] 新节点") < out2.rindex("```"))

# 写回不误伤同名子串节点（AA vs A）
out3 = update_flow_state_in_text(wtext, "流程甲", "任务甲", "A", "done")
check("不误伤 AA", "- [ ] AA" in out3)
check("精确命中 A", "- [✓] A" in out3)

# 别名 `[x]` 写回规范字符（中括号内字符一律换成规范写法）
alias_doc = "@FLOW 流程甲\n\n" + state_fence("流程甲", "- [x] A\n- [~] C", "任务甲")
alias_out = update_flow_state_in_text(alias_doc, "流程甲", "任务甲", "C", "done")
check("别名写回规范字符", "- [✓] C" in alias_out and "[~]" not in alias_out)

# R3：块整体不存在 → 原样返回文本（调用方据此判 False → 执行器中断）
eq("无块 → 原样返回（R3）",
   update_flow_state_in_text("普通正文\n", "流程甲", "任务甲", "A", "done"), "普通正文\n")
raw_doc = "@FLOW 流程甲\n\n" + state_fence("流程甲", "- [ ] Z", "任务甲")
eq("同名不同任务的块不算命中",
   update_flow_state_in_text(raw_doc, "流程甲", "别的任务", "Z", "done"), raw_doc)

# find_* 只读查询
eq("find_flow_state_status", find_flow_state_status(wtext, "流程甲", "A", "任务甲"), "done")
eq("find_flow_state_status 未知节点", find_flow_state_status(wtext, "流程甲", "ZZ", "任务甲"), None)
eq("find_flow_state_status 未知任务", find_flow_state_status(wtext, "流程甲", "A", "别的任务"), None)
eq("find_flow_state 命中块",
   find_flow_state(wtext, "流程甲", "任务甲").task_title, "任务甲")
eq("find_flow_state 未知块", find_flow_state(wtext, "流程乙", "任务甲"), None)

# 五态写回字符全部正确
for status, mark in (("pending", " "), ("in_progress", "▶"), ("blocked", "!"),
                     ("ai_done", "🤖"), ("done", "✓")):
    check(f"写回字符 {status}",
          f"- [{mark}] A" in update_flow_state_in_text(
              wtext, "流程甲", "任务甲", "A", status))


# ══════════════════════════════════════════════════════════════════
# 7b. 调用处状态：解析 / 分类参数 / 建块 / 插入 / 覆盖 chart
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("7b. 调用处状态：解析 / 建块 / 插入 / 覆盖")
print("=" * 70)

eq("围栏名常量", FLOW_STATE_FENCE_NAME, "flow_status")
eq("args 按首个 | 切分", split_flow_state_args("流程甲 | 任务甲"), ("流程甲", "任务甲"))
eq("args 无任务标题", split_flow_state_args("流程甲"), ("流程甲", ""))
eq("args 任务标题含 | 时只切一刀",
   split_flow_state_args("流程甲 | 甲|乙"), ("流程甲", "甲|乙"))
eq("args 空", split_flow_state_args(""), ("", ""))

_st = parse_flow_state_content("流程甲", "任务甲", "- [🤖] A\n- [▶] B\n")
eq("解析：节点名", [e.title for e in _st.entries], ["A", "B"])
eq("解析：状态", [e.status for e in _st.entries], ["ai_done", "in_progress"])
eq("解析：status_of 命中", _st.status_of("A"), "ai_done")
eq("解析：status_of 未知", _st.status_of("ZZ"), None)

# 两个调用处各自独立（用户诉求的核心验收点）
_two = ("#### 任务列表\n"
        "- [ ] 任务甲\n\n  @FLOW 流程甲\n\n" + state_fence("流程甲", "- [ ] A\n- [ ] B", "任务甲")
        + "\n- [ ] 任务乙\n\n  @FLOW 流程甲\n\n"
        + state_fence("流程甲", "- [ ] A\n- [ ] B", "任务乙"))
_two_states = extract_flow_states(_two)
eq("两个调用处都解析出来", len(_two_states), 2)
eq("两个调用处的任务标题", [s.task_title for s in _two_states], ["任务甲", "任务乙"])
_two_1 = update_flow_state_in_text(_two, "流程甲", "任务甲", "A", "done")
check("调用处①改 A 不影响②",
      find_flow_state_status(_two_1, "流程甲", "A", "任务甲") == "done"
      and find_flow_state_status(_two_1, "流程甲", "A", "任务乙") == "pending")
_two_2 = update_flow_state_in_text(_two_1, "流程甲", "任务乙", "B", "blocked")
eq("两处状态同时各自保留",
   (find_flow_state_status(_two_2, "流程甲", "A", "任务甲"),
    find_flow_state_status(_two_2, "流程甲", "B", "任务乙")), ("done", "blocked"))

# 建块：默认条目按拓扑序、状态取自定义括号；无名无括号的节点也带上
_bld_chart = parse_flowchart_content(
    "[] C: 丙\n[] B: 乙\n[] A: 甲\nA --> B\nB --> C\n")
eq("默认条目按拓扑序", list(default_flow_state_entries(_bld_chart)), ["A", "B", "C"])
_bld_chart2 = parse_flowchart_content("[🤖] A: 甲\n[!] B: 乙\n")
eq("默认条目继承定义括号状态",
   default_flow_state_entries(_bld_chart2), {"A": "ai_done", "B": "blocked"})
_block = build_flow_state_fence("流程甲", _bld_chart, "任务甲")
check("建块：info string 参数区带名与任务",
      _block.startswith(B3 + "flow_status { name: 流程甲, task: 任务甲 }\n"))
_block_nt = build_flow_state_fence("流程甲", _bld_chart)
check("建块：无任务标题时省 task 键",
      _block_nt.startswith(B3 + "flow_status { name: 流程甲 }\n"))
check("建块：恒用 3 反引号（内层还要装围栏）", not _block.startswith(B4))
check("建块：每节点一行且按拓扑序",
      [_l for _l in _block.splitlines() if _l.startswith("- [")] ==
      ["- [ ] A", "- [ ] B", "- [ ] C"])
check("建块：闭围栏等长", _block.rstrip().endswith(B3))

# 插入：幂等；插在 @FLOW 行之后
_ins_doc = "#### 任务列表\n- [ ] 任务甲\n\n  @FLOW 流程甲\n\n  补充说明\n"
_ins1 = insert_flow_state_fence(_ins_doc, "流程甲", "任务甲", _block)
check("插入：块进了文档", "flow_status { name: 流程甲, task: 任务甲 }" in _ins1)
check("插入：紧跟 @FLOW 行之后",
      _ins1.index("@FLOW 流程甲") < _ins1.index("flow_status")
      < _ins1.index("补充说明"))
check("插入：缩进跟随原行", "  " + B3 + "flow_status" in _ins1)
eq("插入：幂等（第二次原样）",
   insert_flow_state_fence(_ins1, "流程甲", "任务甲", _block), _ins1)
check("插入：无 @FLOW 行时不插入",
      insert_flow_state_fence("普通正文\n", "流程甲", "任务甲", _block) == "普通正文\n")

# 插入时**自动加宽载体**（f4 tasklist 装 f3 flow_status —— 3/3 会截断载体）
_carrier_doc = (B4 + "tasklist\n清单\n- [ ] 任务甲\n  @FLOW 流程甲\n\n  " + B4 + "\n")
_carrier_out = insert_flow_state_fence(_carrier_doc, "流程甲", "任务甲", _block)
from core.md_plugins.task_list import extract_tasklist_fences as _etf  # noqa: E402
eq("插入：载体内仍只 1 个 tasklist（未截断）", len(_etf(_carrier_out)), 1)
check("插入：载体已升到 4 反引号",
      _carrier_out.splitlines()[0].startswith(B4) and B3 + "flow_status" in _carrier_out)

# ———— 7c. flowref 任意位置引用（§4.8）：站点 / 散文物化 / exact / strip ————
from core.md_plugins.task_list import document_flow_sites  # noqa: E402
from core.md_plugins.flowchart_ai import (  # noqa: E402
    find_flow_ref_site,
    strip_flowref_fences,
)

# 站点扫描：散文 flowref（""-键）、任务正文 flowref（隐式任务标题）、显式 task、@FLOW
_sites_doc = (
    "# 标题\n\n```flowref { name: 流程甲 }\n```\n\n"
    "#### 任务列表\n- [ ] 任务甲\n\n  ```flowref { name: 流程甲 }\n  ```\n\n"
    "- [ ] 任务乙\n\n  ```flowref { name: 流程甲, task: 任务甲 }\n  ```\n\n"
    "- [ ] 任务丙\n\n  @FLOW 流程甲\n"
)
_sites = document_flow_sites(_sites_doc)
eq("站点：散文 flowref 为空键 prose",
   next(s for s in _sites if s[2] == "prose"), ("流程甲", "", "prose", 2, 3))
eq("站点：任务正文 flowref 隐式带题",
   ("流程甲", "任务甲", "task", 8, 9) in _sites, True)
eq("站点：显式 task 参与键（所在任务乙不覆盖）",
   ("流程甲", "任务甲", "task", 13, 14) in _sites, True)
eq("站点：@FLOW 行仍是任务键", ("流程甲", "任务丙", "task", 18, 18) in _sites, True)
eq("站点：find_flow_ref_site 分类",
   (find_flow_ref_site(_sites_doc, "流程甲", ""),
    find_flow_ref_site(_sites_doc, "流程甲", "任务丙"),
    find_flow_ref_site(_sites_doc, "流程甲", "不存在")),
   ("prose", "task", ""))

# 散文物化：插在 flowref **闭合行**之后；不回退、不挂任务键
_prose_doc = "# 标题\n\n```flowref { name: 流程甲 }\n```\n\n尾部\n"
_prose_out = insert_flow_state_fence(_prose_doc, "流程甲", "", _block_nt)
_prose_lines = _prose_out.splitlines()
_pi = _prose_lines.index("```flowref { name: 流程甲 }")
check("散文插入：紧跟 flowref 闭合行之后",
      _prose_lines[_pi + 1] == "```"
      and _prose_lines[_pi + 2].startswith("```flow_status { name: 流程甲 }"))
check("散文插入：尾部文字保留", "尾部" in _prose_out)
eq("散文插入：幂等", insert_flow_state_fence(_prose_out, "流程甲", "", _block_nt), _prose_out)

# 显式 task 的散文站点：两个键各自独立物化、互不串扰
_dual_doc = ("# 散文\n\n```flowref { name: 流程甲, task: 甲 }\n```\n\n"
             "```flowref { name: 流程甲, task: 乙 }\n```\n")
_blk_jia = build_flow_state_fence("流程甲", _bld_chart, "甲")
_blk_yi = build_flow_state_fence("流程甲", _bld_chart, "乙")
_dual1 = insert_flow_state_fence(_dual_doc, "流程甲", "甲", _blk_jia)
_dual2 = insert_flow_state_fence(_dual1, "流程甲", "乙", _blk_yi)
eq("双显式 task：两块都在", _dual2.count("```flow_status { name: 流程甲,"), 2)
check("双显式 task：插在各自 flowref 后",
      _dual2.index("task: 甲 }") < _dual2.index("flow_status { name: 流程甲, task: 甲 }")
      < _dual2.index("task: 乙 }"))
_au = update_flow_state_in_text(_dual2, "流程甲", "甲", "A", "done", exact=True)
check("双显式 task：写甲不动乙",
      find_flow_state_status(_au, "流程甲", "A", "甲", exact=True) == "done"
      and find_flow_state_status(_au, "流程甲", "A", "乙", exact=True) == "pending")

# exact 空标题：""-键读写不挂任务的带题块（写回串台的根治）
_x_doc = (named_fence("[ ] A: 甲\n", "流程甲") + "\n"
          + state_fence("流程甲", "- [ ] A", "任务甲") + "\n")
check("exact：空标题不命中带题块",
      find_flow_state(_x_doc, "流程甲", "", exact=True) is None)
check("exact=False 保留历史宽匹配",
      find_flow_state(_x_doc, "流程甲", "") is not None)
_x_untitled = _x_doc + state_fence("流程甲", "- [ ] A") + "\n"
check("exact：空标题命中无题块",
      find_flow_state(_x_untitled, "流程甲", "", exact=True) is not None)
_xw = update_flow_state_in_text(_x_untitled, "流程甲", "", "A", "done", exact=True)
check("exact 写回：只改无题块",
      find_flow_state_status(_xw, "流程甲", "A", "", exact=True) == "done")

# tasklist 载体内的 flowref：物化同样自动升 4bt 载体
_fref_carrier = (
    "#### 任务列表\n- [ ] 任务丁\n\n"
    + B4 + "tasklist\n清单\n- [ ] 子任务\n\n  ```flowref { name: 流程甲 }\n  ```\n\n"
    + B4 + "\n"
)
_fc_out = insert_flow_state_fence(_fref_carrier, "流程甲", "子任务", _block_nt)
eq("载体 flowref：未截断", len(_etf(_fc_out)), 1)
check("载体 flowref：升 4 反引号", _fc_out.splitlines()[3].startswith(B4))
check("载体 flowref：插在 flowref 闭合行后",
      "  ```flowref { name: 流程甲 }\n  ```\n  ```flow_status { name: 流程甲 }" in _fc_out)

# strip_flowref_fences：散文 + tasklist 载体内 + @FLOW 行保留（正交）
_strip_ref = strip_flowref_fences(_sites_doc)
check("strip flowref：围栏全剥", "flowref" not in _strip_ref)
check("strip flowref：@FLOW 行保留（与 strip_flow_ref 正交）", "@FLOW 流程甲" in _strip_ref)
check("strip flowref：普通文字保留", "任务乙" in _strip_ref)

# 围栏态感知：清单/代码围栏内部的行不污染「当前任务」追踪与引用识别
_noise_doc = (
    "#### 任务列表\n- [ ] 任务甲\n\n  @FLOW 流程甲\n\n"
    + state_fence("别的流程", "- [ ] 污染行", "任务X") + "\n"
    + "```python\n@FLOW 流程甲\n```\n"
)
eq("围栏态感知：清单行不当任务、代码块里 @FLOW 不算引用",
   document_flow_sites(_noise_doc), [("流程甲", "任务甲", "task", 3, 3)])

# round-trip：build 新格式 → extract_flow_states 解析回同键
_rt_doc = named_fence("[ ] A: 甲\n", "流程甲") + "\n" + _block + "\n"
_rt_states = extract_flow_states(_rt_doc)
eq("round-trip：新格式建块可解析回 (名, 题)",
   [(s.name, s.task_title) for s in _rt_states], [("流程甲", "任务甲")])

# 覆盖 chart：清单状态盖掉定义括号，未列入的节点保持定义值
_ov_chart = parse_flowchart_content("[] A: 甲\n[] B: 乙\n[✓] C: 丙\nA --> B\nB --> C\n")
_ov_state = parse_flow_state_content("流程甲", "任务甲", "- [🤖] A\n- [▶] B\n")
_ov = apply_flow_state(_ov_chart, _ov_state)
eq("覆盖：A 取自清单", _ov.node("A").status, "ai_done")
eq("覆盖：B 取自清单", _ov.node("B").status, "in_progress")
eq("覆盖：C 未列 → 保持定义", _ov.node("C").status, "done")
eq("覆盖：原 chart 不被改动", _ov_chart.node("A").status, "pending")
eq("覆盖：state=None 时原样", apply_flow_state(_ov_chart, None).node("A").status, "pending")

# strip：清单不混进提示词正文
_strip_doc = "上文\n\n" + state_fence("流程甲", "- [ ] A") + "\n下文\n"
_stripped = strip_flow_state_fences(_strip_doc)
check("strip 后无 flow_status", "flow_status" not in _stripped)
check("strip 保留围栏外文字", "上文" in _stripped and "下文" in _stripped)

# 写回调用处**不改变定义围栏指纹**（防「写回自己把计划判过期」复发）
_fp_doc = (named_fence("[ ] A: 甲\n[ ] B: 乙\nA --> B\n", "流程甲")
           + "\n@FLOW 流程甲\n\n" + state_fence("流程甲", "- [ ] A\n- [ ] B", "任务甲"))
_fp_before = flow_fence_fingerprint(_fp_doc, "流程甲")
_fp_after = flow_fence_fingerprint(
    update_flow_state_in_text(_fp_doc, "流程甲", "任务甲", "A", "done"), "流程甲")
eq("写调用处清单不改定义指纹", _fp_after, _fp_before)


# ══════════════════════════════════════════════════════════════════
# 8. AI 投递：AI完成/完成不提交；拓扑排序；本地执行只列命令
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("8. AI 投递过滤")
print("=" * 70)

eq("不提交状态集合", set(NOT_SUBMITTED_STATUSES), {"ai_done", "done"})
eq("五态清单", list(FLOW_STATUS_ALL),
   ["pending", "in_progress", "blocked", "ai_done", "done"])

ai_md = named_fence("\n".join([
    "[✓] A: 已完成的事",
    "[▶] B: 进行中的事",
    "[] C: 未开始的事",
    "[🤖] D: AI 完成待验证",
    "[!] E: 阻塞的事",
    "A --> B",
    "B --> C",
    "C --> D",
    "D --> E",
]), "投递流程")
_ai_chart = parse_flowchart_fences(ai_md)[0]
_pB = render_pipeline_for_node(_ai_chart, _ai_chart.node("B"), step=1, total=3)
_pC = render_pipeline_for_node(_ai_chart, _ai_chart.node("C"), step=2, total=3)
_pE = render_pipeline_for_node(_ai_chart, _ai_chart.node("E"), step=3, total=3)
check("节点提示词：进行中节点投递", "[正在进行] B 进行中的事" in _pB)
check("节点提示词：未开始节点投递", "[未开始] C 未开始的事" in _pC)
check("节点提示词：阻塞节点投递", "[阻塞] E 阻塞的事" in _pE)
check("节点提示词：流程名进头", "投递流程" in _pB)
check("流程定义不进提示词：已完成节点不出现", "A 已完成的事" not in _pC)
check("流程定义不进提示词：AI完成节点不出现", "D AI 完成待验证" not in _pC)
check("流程定义不进提示词：无完整流程段", "完整流程" not in _pC)
check("流程定义不进提示词：不列其它节点名", "已完成的事" not in _pC
      and "待验证" not in _pC)

# 拓扑排序：声明顺序打乱，ordered() 按依赖顺序（投递/执行共用它）
eq("按依赖拓扑排序",
   [n.id for n in parse_flowchart_fences(fence("\n".join([
       "[] C: 丙",
       "[] B: 乙",
       "[] A: 甲",
       "A --> B",
       "B --> C",
   ])))[0].ordered()],
   ["A", "B", "C"])

# 环不死循环
cyc = parse_flowchart_fences(fence("[] A: 甲\n[] B: 乙\nA --> B\nB --> A\n"))[0]
check("有环不卡死", [n.id for n in cyc.ordered()] == ["A", "B"])

# 本地执行节点：命令全文及首行都不投递，仅标注由宿主执行
local_md = fence("\n".join([
    "[▶] L: 本地跑",
    "    " + B3 + "gitbash",
    "    pytest -q tests/test_x.py",
    "    echo 第二行不投递",
    "    " + B3,
]))
local_chart = parse_flowchart_fences(local_md)[0]
local_sec = render_pipeline_for_node(local_chart, local_chart.node("L"), step=1, total=1)
check("本地执行标注", "本地执行（宿主直接跑，不要你执行）" in local_sec)
check("本地执行不投递首行命令", "pytest -q tests/test_x.py" not in local_sec)
check("本地执行不投递命令全文", "echo 第二行不投递" not in local_sec)
# 标题（内容首行）已在上行 `- [▶] L 本地跑` 里出现过，正文不得再重复一遍
check("本地执行正文不重复标题", "· 正文" not in local_sec)
# 围栏行不是标题：`X:` 后直接跟围栏时，标题回退 id、正文为空（勿把 ``` 当标题）
fence_first = parse_flowchart_fences(fence("\n".join([
    "[] X:",
    "",
    "    " + B3 + "gitbash",
    "    ls",
    "    " + B3,
])))[0].nodes[0]
eq("围栏行不当标题", fence_first.headline, "X")
eq("围栏行不当标题：正文为空", fence_first.detail, "")
eq("围栏行不当标题：仍识别本地执行", fence_first.is_local, True)

# 全是不提交状态 → 无可跑节点（执行器/渲染共用 runnable_nodes 判据）
all_done = parse_flowchart_fences(fence("[✓] A: 甲\n"))[0]
eq("全完成：无可跑节点", runnable_nodes(all_done), [])


# ══════════════════════════════════════════════════════════════════
# 9. 插件渲染（HTML 片段，纯字符串断言）
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("9. 插件渲染")
print("=" * 70)

# ———— 9-A. 定义围栏：**不再画图，只有折叠的只读定义**（勿回退）————
_pub_body = "\n".join([
    "发布流水线",
    "[▶] B: 补单测",
    "    正文说明",
    "[] C: 打三个包",
    "[!] L: 本地跑",
    "    " + B3 + "gitbash",
    "    pytest -q",
    "    " + B3,
    "B --> C",
    "C --> L",
    "尾巴散文字",
])
_def_only = render_doc(named_fence(_pub_body, "发布流程", mark=B4))
check("定义：flow-block", 'class="flow-block' in _def_only)
check("定义：带 data-flow-name（供 JS 定位）", 'data-flow-name="发布流程"' in _def_only)
check("定义：标记为 flow-definition", "flow-definition" in _def_only)
eq("定义：无节点下拉", _def_only.count('class="flow-toggle"'), 0)
eq("定义：无节点圆", _def_only.count('class="flow-node-circle"'), 0)
eq("定义：无执行按钮", _def_only.count("flow-run-btn"), 0)
eq("定义：无节点图", _def_only.count('class="flow-graph"'), 0)
check("定义：折叠只读列表", '<details class="flow-definition-body"' in _def_only)
check("定义：列表含节点名", 'class="flow-definition-name">B<' in _def_only)
check("定义：标注「默认值」语义", "默认值" in _def_only)
check("定义：定义项状态取括号里的值", "flow-status-in_progress" in _def_only)
check("定义：无调用处时给提示", "flow-definition-hint" in _def_only)
check("定义：散文字不丢", "flow-loose" in _def_only and "尾巴散文字" in _def_only)

# ———— 9-B. 调用处（@FLOW + ```flow_status```）：图 + 清单都渲染在这里 ————
render_md = (
    named_fence(_pub_body, "发布流程", mark=B4)
    + "\n@FLOW 发布流程\n\n"
    + state_fence("发布流程", "- [▶] B\n- [ ] C\n- [ ] L", "任务甲")
)
html = render_doc(render_md)

check("调用处：flow-call-site 块", 'class="flow-block flow-call-site"' in html)
check("调用处：根部带流水线名", 'data-flow-name="发布流程"' in html)
check("调用处：根部带归属任务（同名流水线多处引用靠它区分）",
      'data-flow-task="任务甲"' in html)
check("调用处：块标题用流水线名（info string 优先于围栏内标题）",
      "发布流程" in html and '<div class="flow-header">' in html)
check("调用处：头部标出归属任务", 'class="flow-owner">任务：任务甲<' in html)
# 下拉框两处各一份：图上载荷 3 + 清单 3 —— 都改状态、都由宿主同步
eq("调用处：下拉框 = 图 3 + 清单 3", html.count('class="flow-toggle"'), 6)
eq("调用处：清单行数 = 节点数", html.count('class="flow-status-item '), 3)
# 有图的调用处：清单默认折叠（图已展示状态，展开占地方）——<details> 不带 open
check("调用处：清单包默认折叠的 details",
      '<details class="flow-status-fold">' in html
      and '<details class="flow-status-fold" open>' not in html)
check("调用处：折叠 summary 带清单项数", "状态清单（3 项）" in html)
check("调用处：清单行带节点 id",
      'class="flow-status-item flow-status-in_progress" data-node-id="B"' in html)
check("调用处：清单行带状态标签", 'class="flow-status-label">正在进行<' in html)
check("调用处：节点 id 属性", 'data-node-id="B"' in html and 'data-node-id="C"' in html)
check("调用处：状态类 node-status-in_progress", "node-status-in_progress" in html)
# 节点上只显示**名称**（冒号前的 id），任务描述一律进载荷（勿回退成显示内容首行）
check("调用处：节点标题=节点名称", '<span class="flow-node-title">B</span>' in html)
check("调用处：节点标题不再显示描述", '<span class="flow-node-title">补单测</span>' not in html)
check("调用处：描述全文进载荷（含首行）",
      bool(re.search(r'<div class="flow-node-body"><p>补单测(?:\n|<br\s*/?>\s*)正文说明</p></div>', html)),
      repr(html[html.find('data-node-id="B"', html.find("flow-node-content")):][:400]))
check("调用处：依赖标注", "依赖 ← B" in html)  # C 依赖 B
check("调用处：下一步标注", "下一步 → C" in html)
check("调用处：本地执行徽章", "💻 本地执行" in html)
check("调用处：提交 AI 徽章", "🤖 提交 AI" in html)
check("调用处：无「不提交」的已完成节点", "✅ 不提交 AI" not in html)

# 清单状态**覆盖定义括号里的默认值**（定义里 B 是 ▶、C 是空；清单给 C 改成 done）
_over_html = render_doc(call_site(
    "覆盖流程", "[▶] B: 补单测\n[] C: 打三个包\nB --> C\n",
    entries="- [▶] B\n- [✓] C"))
check("调用处：清单状态覆盖定义的 C → 图上也完成",
      'class="flow-status-item flow-status-done" data-node-id="C"' in _over_html
      and "node-status-done" in _over_html)
check("调用处：目标已完成的连线转绿", "edge-to-done" in _over_html)

# 「▶ 执行流程」（调用处块头部）——只在该调用处有可跑节点时渲染
check("调用处：块头部有执行按钮", 'class="flow-run-btn"' in html)
check("调用处：按钮带流水线名与任务标题",
      "onFlowRunClick(this)" in html and 'data-flow-task="任务甲"' in html)
check("调用处：执行、重新执行、查看AI分析及展开流程均在块头",
      html.count('class="flow-run-btn"') == 3 and 'onFlowInspect' in html
      and html.count('class="flow-restart-btn"') == 1
      and html.count("onFlowRunClick") == 2 and html.count("onViewAnalysis") == 1)
eq("定义块本身不渲染执行按钮", _def_only.count("flow-run-btn"), 0)
_all_done = render_doc(named_fence("[✓] A: 甲\n", "名", mark=B4) + "\n@FLOW 名\n\n"
                       + state_fence("名", "- [✓] A", "任务甲"))
eq("全部完成无续跑按钮", _all_done.count('onFlowRunClick(this)"'), 0)
eq("全部完成保留重新执行按钮", _all_done.count('class="flow-restart-btn"'), 1)
_local_only = ("@FLOW 名\n\n" + state_fence("名", "- [ ] A", "任务甲")
               + "\n" + named_fence("[] A: 甲\n    " + B3 + "gitbash\n    ls\n    " + B3 + "\n",
                                    "名", mark=B4))
check("只剩本地执行节点时无 AI 执行按钮，仍可展开流程",
      'onFlowRunClick(this)' not in render_doc(_local_only) and 'onFlowInspect' in render_doc(_local_only))
# ctx.args 是 transient 的：渲染完必须复位，否则兄弟围栏拿到脏值
# （args 是 dict、raw_args 是 str，两者成对保存/恢复）
_ctx = PluginContext(document=render_md)
render_markdown(render_md, _ctx)
eq("渲染后 ctx.args 已复位（空 dict）", _ctx.args, {})
eq("渲染后 ctx.raw_args 已复位（空串）", _ctx.raw_args, "")
eq("ctx.args 不影响无参插件",
   render_markdown(B3 + "flowchart_ai\n[ ] A: 甲\n" + B3, _ctx).count("flow-run-btn"), 0)

# 嵌套 exec 仍是可执行代码块（递归渲染，非退化代码块）
check("调用处：嵌套 gitbash 递归渲染", "pytest -q" in html)
check("调用处：散文字不丢", 'class="flow-loose"' in html and "尾巴散文字" in html)

# 未定义的裸节点 → 下调禁用（图里与清单里都禁用）
raw_html = render_doc(named_fence("A: 甲\nA --> Z\n", "裸流程", mark=B4)
                      + "\n@FLOW 裸流程\n\n" + state_fence("裸流程", "- [ ] A", "任务甲"))
check("调用处：裸引用节点下拉禁用", "disabled title=" in raw_html)

check("调用处：状态标签中文", "正在进行" in html and "未开始" in html)

# ———— 图形渲染：左→右节点图（圆 + 标题 + 灰状态行），内容进 hidden 载荷 ————
check("图区容器", 'class="flow-graph"' in html and 'class="flow-canvas"' in html)
check("连线画布", 'class="flow-edges"' in html and "<svg" in html)
eq("每个节点一个圆", html.count('class="flow-node-circle"'), 3)
check("节点可点/可悬浮",
      'onclick="onFlowNodeClick(this)"' in html
      and 'onmouseenter="onFlowNodeEnter(this)"' in html
      and 'onmouseleave="onFlowNodeLeave(this)"' in html)
eq("内容载荷（每节点一份，默认 hidden）", html.count('class="flow-node-content" hidden'), 3)
check("详情区骨架", 'class="flow-detail"' in html and 'class="flow-detail-body"' in html
      and "onFlowDetailClose(this)" in html)
check("节点正文不再就地折叠（改走浮层/详情区）", '<details class="flow-node-body"' not in html)
eq("状态行（灰字，不做耗时）", html.count('<span class="flow-node-status">'), 3)
check("状态行文字 = 状态标签", '<span class="flow-node-status">未开始</span>' in html)
eq("连线数 = 边数", html.count('class="flow-edge '), 2)
check("连线交给浏览器按实际尺寸生成曲线",
      'data-flow-routing="pending"' in html and 'data-flow-source=' in html and 'd="" marker-end=' in html)
check("箭头 marker 每块唯一 + 被引用",
      'id="flowArrowHead1"' in html and "url(#flowArrowHead1)" in html)
# 连线按**目标**状态着色：目标已完成/AI完成 → 绿（与绿 ✓ 呼应），否则灰
done_html = render_doc(call_site("绿边", "[ ] A: 甲\n[✓] B: 乙\nA --> B\n",
                                 entries="- [ ] A\n- [✓] B"))
check("目标不提交 AI 的连线转绿", "edge-to-done" in done_html)
check("目标仍要提交 AI 的连线不转绿（对照）", "edge-to-done" not in html)

# 同页两张流水线 → marker id 不撞（各自 1/2）
two_html = render_doc(
    named_fence("A: 甲\n", "甲", mark=B4) + "\n@FLOW 甲\n\n"
    + state_fence("甲", "- [ ] A", "任务甲")
    + "\n" + named_fence("B: 乙\n", "乙", mark=B4) + "\n@FLOW 乙\n\n"
    + state_fence("乙", "- [ ] B", "任务乙")
)
check("多张流水线 marker id 不重复",
      'id="flowArrowHead1"' in two_html and 'id="flowArrowHead2"' in two_html)
eq("同页两条流水线 → 两个调用处块", two_html.count('class="flow-block flow-call-site"'), 2)
eq("同页两条流水线 → 两份清单", two_html.count('class="flow-status-list"'), 2)

# 拿不到定义时优雅降级（先写块后写定义是真实顺序）
_deg = render_doc("@FLOW 还没有的流程\n\n" + state_fence("还没有的流程", "- [ ] A", "任务甲"))
check("降级：仍带 flow-call-site 类", 'class="flow-block flow-call-site"' in _deg)
check("降级：仍带 data-flow-name/task",
      'data-flow-name="还没有的流程"' in _deg and 'data-flow-task="任务甲"' in _deg)
check("降级：给出未找到定义的提示", "flow-call-hint" in _deg)
check("降级：清单照常渲染", 'class="flow-status-item ' in _deg)
check("降级：清单不折叠（无图时清单是唯一内容）", "flow-status-fold" not in _deg)


# ══════════════════════════════════════════════════════════════════
# 9b. 布局（纯函数，无 Qt / 无渲染）
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("9b. 布局（纯函数）")
print("=" * 70)

fan = parse_flowchart_content(
    "graph TD\n分叉图\n"
    "[✓] A: 起点\n[ ] B: 左支\n[ ] C: 右支\n[ ] D: 汇合\n"
    "A --> B\nA --> C\nB --> D\nC --> D\n"
)
lay = layout_flowchart(fan)
by = {n.id: n for n in lay.nodes}
eq("布局：节点数", len(lay.nodes), 4)
eq("布局：分层（起点 → 两支 → 汇合）",
   (by["A"].layer, by["B"].layer, by["C"].layer, by["D"].layer), (0, 1, 1, 2))
check("布局：分叉的两支同行层、不同行", by["B"].row != by["C"].row)
eq("布局：同层行距 = ROW_H", abs(by["C"].y - by["B"].y), ROW_H)
check("布局：汇合点落在两支之间（垂直居中）",
      min(by["B"].y, by["C"].y) < by["D"].y < max(by["B"].y, by["C"].y))
check("布局：x 逐层右移", by["A"].x < by["B"].x < by["D"].x)
eq("布局：边数 = 边数", len(lay.edges), 4)
check("布局：边路径交由浏览器共享 libavoid 渲染", all(e.path == "" for e in lay.edges))
check("布局：画布覆盖所有节点（含卡片宽与标题高）",
      all(n.x - NODE_W // 2 >= 0 and n.x + NODE_W // 2 <= lay.width
          and n.y - NODE_R >= 0 and n.y + NODE_R <= lay.height for n in lay.nodes))
eq("布局：确定性（同输入必同输出）", layout_flowchart(fan), lay)

lin = layout_flowchart(parse_flowchart_content("A: 甲\nB: 乙\nC: 丙\nA --> B\nB --> C\n"))
eq("布局：链式逐层右移", [n.layer for n in lin.nodes], [0, 1, 2])
eq("布局：链式同排一行（y 相同）", len({n.y for n in lin.nodes}), 1)

cyc = layout_flowchart(parse_flowchart_content("A: 甲\nB: 乙\nA --> B\nB --> A\n"))
eq("布局：有环也出结果（不死循环）", len(cyc.nodes), 2)

empty = layout_flowchart(parse_flowchart_content(""))
eq("布局：空图不崩（无节点）", empty.nodes, ())
check("布局：空图仍有画布尺寸", empty.width > 0 and empty.height > 0)


# ══════════════════════════════════════════════════════════════════
# 10. 宿主接线（源码断言，避免 WebEngine）
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("10. 宿主接线（源码断言）")
print("=" * 70)

root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(rel: str) -> str:
    with open(os.path.join(root, rel), encoding="utf-8") as f:
        return f.read()


mp = read("ui/widgets/markdown_preview.py") + '\n' + read('ui/markdown_assets/flow_nodes.css')
check("JS: onFlowRunClick 支持续跑和重新执行", "function onFlowRunClick(btn, restart)" in mp)
check("JS: 调 bridge.onFlowRun", "bridge.onFlowRun(owner.name, owner.task," in mp)
check("JS: flowOwner 按元素自身属性定位（先自身、再 closest）",
      "function flowOwner(el)" in mp and "el.closest('.flow-block')" in mp)
check("桥: onFlowRun 槽", "def onFlowRun(" in mp)
check("桥: flow_run_requested 信号（流水线名 + 任务标题）",
      "flow_run_requested = pyqtSignal(str, str)" in mp)
check("桥: flow_toggle_requested 信号（名 + 任务 + 节点 + 状态）",
      "flow_toggle_requested = pyqtSignal(str, str, str, str)" in mp)
check("桥: 信号已接线", "self._bridge.flow_run_requested.connect" in mp)
check("DOM: update_flow_pipeline_state 就地更新", "def update_flow_pipeline_state(" in mp)
check("DOM: 按 data-flow-name 全局定位（两处按钮一起切）",
      "b.getAttribute('data-flow-name') !== name" in mp)
check("DOM: 按钮态跨整页重渲存活", "_last_pipeline_states" in mp and "_repush_pipeline_states" in mp)
check("CSS: flow-run-btn 样式", ".flow-run-btn" in mp)
check("队列链路已删净：无 flow_task_toggle_requested",
      "flow_task_toggle_requested" not in mp and "onFlowTaskStatusChange" not in mp)
check("队列链路已删净：无 update_flow_task_status / .flow-task",
      "update_flow_task_status" not in mp and ".flow-task-list" not in mp)
check("CSS: flow-loose 样式", ".flow-loose" in mp)
for sentinel in ("@@FLOW_STATUS_ORDER@@", "@@FLOW_STATUS_LABELS@@", "@@FLOW_NOT_SUBMITTED@@"):
    # 模板里有哨兵占位，Python 侧有对应的 .replace 注入（JS 不硬编码状态语义）
    check(f"哨兵 {sentinel} 已注入",
          f'"{sentinel}"' in mp and ".replace(" in mp)

# ———— 节点图交互（悬浮浮层 / 点击固定详情区）与就地更新 ————
check("JS: 悬浮出浮层", "function onFlowNodeEnter(node)" in mp
      and "function onFlowNodeLeave(node)" in mp)
check("JS: 点击固定到详情区", "function onFlowNodeClick(node)" in mp
      and "function onFlowDetailClose(el)" in mp)
check("JS: 再点同一节点收起", "flowCloseDetail(block);  // 再点同一节点 = 收起" in mp)
check("JS: 内容载荷按 data-node-id 定位", "'.flow-node-content'" in mp)
check("JS: 浮层只读（pointer-events: none）",
      ".flow-popover {" in mp and "pointer-events: none;" in mp)
check("CSS: 圆形节点 + 完成态绿底白勾",
      ".flow-node-circle {" in mp and "border-radius: 50%;" in mp
      and '.flow-node.node-status-done .flow-node-circle' in mp and 'content: "✓"' in mp)
check("CSS: 灰状态行", ".flow-node-status { font-size: var(--flow-status-size); color: var(--flow-node-muted, #57606a); }" in mp)
check("CSS: 详情区样式", ".flow-detail {" in mp and ".flow-detail[hidden]" in mp)
check("DOM: 就地更新状态行文字", "nd.querySelector('.flow-node-status')" in mp)
check("DOM: 载荷按块级同步（被移到详情区也能找到）",
      "block.querySelectorAll('.flow-node-content')" in mp)

ly = read("core/md_plugins/flowchart_layout.py")
check("layout: 纯逻辑（零 Qt）", "PyQt" not in ly and "QtCore" not in ly)
check("layout: 节点分层不再生成自写连线路径",
      "def _assign_layers(" in ly and "def _bezier(" not in ly and "def layout_flowchart(" in ly)
bi_src = read("core/md_plugins/builtins.py")
check("builtins: 渲染用布局纯函数",
      "from core.md_plugins.flowchart_layout import" in bi_src and "oriented_layout(chart)" in bi_src)
check("builtins: 内容进 hidden 载荷", 'class="flow-node-content" hidden' in bi_src)
check("builtins: 节点正文不再就地折叠", '<details class="flow-node-body"' not in bi_src)

se = read("ui/components/schedule_editor.py")
check("编辑器: 队列写回链路已删净",
      "update_queue_task_status_in_text" not in se
      and "flow_task_toggle_requested" not in se
      # `_find_task_status` 是**任务列表**（tasklist）的辅助函数，与流水线队列无关，保留
      and "self._find_task_status" in se and "def _find_task_status(" in se)
check("编辑器: 转发流水线执行请求（带任务标题）",
      "flow_run_requested = pyqtSignal(str, str)" in se
      and "flow_run_requested.connect(self.flow_run_requested)" in se)
check("编辑器: 唯一写回入口 set_flow_node_status", "def set_flow_node_status(" in se)
check("编辑器: 写回传 (chart_name, task_title, step_title) 维度（同名节点不串）",
      "chart_name: str = \"\"" in se and "task_title: str = \"\"" in se
      and "step_title: str = \"\"" in se
      # 文档级写回：变换函数交给 _write_document_transform（step_title 定向步骤）
      and "lambda text: update_flow_state_in_text(\n"
          "                text, chart_name, task_title, node_id, status, exact=True\n"
          "            )" in se)
check("编辑器: 首次触发物化调用处清单",
      "def materialize_flow_state(" in se and "insert_flow_state_fence(" in se)
check("编辑器: 插入围栏前加宽载体（3/3 会截断载体）",
      "def _widen_carrier_at_caret(" in se and "widen_tasklist_carrier_at(" in se)
check("编辑器: 阻断 textChanged 避免整页重渲", "blockSignals(True)" in se)
# —— 预览的跨步骤定义回查（ctx.document 供给者）——
# 步骤式编辑只把当前步骤喂给 set_markdown，而「定义在 # 项目任务计划、清单在
# # 7 步骤」时 ctx.document 若取步骤文本，render_flow_status 的按名回查必落空，
# 预览出降级块（真机 second 项目报过「⚠️ 没找到名为 X 的流水线定义」）。
check("预览: 整篇文档供给者 set_document_provider",
      "def set_document_provider(" in mp and "_document_provider = None" in mp)
check("预览: ctx.document 走供给者（空/异常回落传入文本）",
      "document=self._lookup_document(text)" in mp and "def _lookup_document(" in mp)
check("编辑器: 预览供给者 = document_text（渲染范围仍是当前步骤）",
      "set_document_provider(self.definition_document)" in se)

sw = read("ui/start_work.py")
# 流水线**不进提示词**（用户明确要求：流水线是本地执行的流程，定义/状态清单都
# 不投递）——start_work 里不得再出现整段投递，只剩步骤内容剥离用的 strip 函数
check("start_work: 流水线不进提示词",
      "render_flowcharts_for_ai" not in sw and "_FLOW_SECTION_TOKEN_BUDGET" not in sw)
check("start_work: strip 围栏避免重复", "strip_flowchart_fences" in sw)
check("start_work: 未调用 build_code_context（研究中，暂不注入）",
      "build_code_context(" not in sw)
# —— 流水线宿主接线 ——
check("start_work: ▶ 按钮接线", "self.editor.flow_run_requested.connect(self._on_flow_run_requested)" in sw)
check("start_work: 执行器入口", "def _on_flow_run_requested(" in sw)
check("start_work: 重名拒绝", "count_flowchart_name(" in sw)
check("start_work: 按名取围栏", "find_flowchart_by_name(" in sw)
check("start_work: 陈旧计划守卫用指纹", "flow_fence_fingerprint(" in sw)
check("start_work: 节点提示词复用渲染", "render_pipeline_for_node(" in sw)
check("start_work: 目标解析唯一入口", "resolve_pipeline_goal(" in sw)
check("start_work: 停止入口", "def stop_pipeline(" in sw)
check("start_work: 用户停止即中止", "def _on_ai_stopped(" in sw
      and "self.ai_assistant.run_stopped.connect(self._on_ai_stopped)" in sw)
check("start_work: 结构性抽取 _dispatch_ai_run", "def _dispatch_ai_run(" in sw)
check("start_work: 公共收尾 _finish_ai_run", "def _finish_ai_run(" in sw)
# 每条流水线只算一次 system_prompt（N 个节点复用）——同项目可并发多条流水线后
# 该字符串改由 PipelineRun 实例持有，起跑时算一次、_pipeline_launch 读 pr.system_prompt。
check("start_work: 流水线不逐节点重算 system_prompt",
      "self._build_system_prompt(" in sw
      and "system_prompt=system_prompt," in sw
      and "pr.system_prompt,\n" in sw)
# 流水线独立会话（.worknode/flow_runs/ 哈希文件夹，core/flow_run_store）：
# 不再借用项目主线，也不碰主线的一次性标志——_force_new_session / 继承文件
# 留给下一次主线 run（消费掉会让主线的摘要续接静默失效）。
_flowfn = sw[sw.index("def _start_flow_run("):]
_flowfn = _flowfn[:_flowfn.index("\n    def ")]
check("start_work: 流水线起跑不消费主线一次性标志（_force_new_session/继承文件归主线）",
      "self._force_new_session" not in _flowfn
      and "self._fork_source_session_id" not in _flowfn
      and "consume_inherited_context" not in _flowfn)
check("start_work: 继承结论只消费一次（在循环外）",
      "consume_inherited_context(self._project.local_path)" in sw
      and "_pipeline_loop" not in sw)

mw = read("ui/main_window.py")
check("main_window: run_ai 支持 on_finished（两参协议：退出码 + 错误文本）",
      "on_finished: Callable[[int, str], None] | None = None" in mw)
# run 级状态迁到 RunState 后，回调从 ctx 单值字段变成 rs.on_result / rs.on_finished，
# 但「先给文本、再给退出码」的次序不变（下一个节点的「前序结论」要用文本）。
check("main_window: finished 回调在文本之后",
      mw.find('rs.on_result("".join(rs.result_parts))') < mw.find("rs.on_finished(code, rs.error_text)"))
check("main_window: 关工作区显式中止流水线", "panel.stop_pipeline(" in mw)

pw = read("ui/project_workspace.py")
# 回调改由 RunState 持有：同 ctx 两条 run 并存时，后开的 run **绝不能**顶掉
# 先开 run 的 on_finished（那正是「流水线再也等不到完成回调」的死锁病灶）。
check("project_workspace: RunState 持有 on_finished（两参协议）",
      "on_finished: Optional[Callable[[int, str], None]] = None" in pw
      and "class RunState" in pw)

aa = read("ui/components/ai_assistant.py")
check("ai_assistant: run_stopped 信号", "run_stopped = pyqtSignal()" in aa)
check("ai_assistant: 公开 is_running", "def is_running(self)" in aa)

pc = read("ui/pipeline_runner.py")
check("pipeline_runner: 执行器类", "class PipelineRunner(" in pc)
check("pipeline_runner: 计划构建纯函数", "def build_node_plan(" in pc)
check("pipeline_runner: 退出码不可信（先查停止标志）",
      "if self._stop_requested:" in pc and pc.find("if self._stop_requested:") < pc.find("if code != 0 or error_text:"))
check("pipeline_runner: 每节点回调按代号认领（挡迟到回调）", "generation != self._generation" in pc)
check("pipeline_runner: 绝不内联启动（QTimer.singleShot）",
      "QTimer.singleShot(0, self._launch_current)" in pc)
check("pipeline_runner: 零 Qt 控件依赖（可离屏整机验证）",
      "QtWidgets" not in pc and "QtWebEngine" not in pc)

bi = read("core/md_plugins/builtins.py")
check("builtins: 队列渲染函数已删净",
      "build_flow_tasks_html" not in bi
      and 'class="flow-task' not in bi and ".flow-task-list" not in bi)
check("builtins: 已去除旧 display_label/queue_members",
      "display_label" not in bi and "queue_members" not in bi)
check("builtins: 执行按钮构造函数", "def build_flow_run_button(" in bi)
check("builtins: 流水线名只读结构化参数区（裸参数经 flow_state_selector 拒绝）",
      'name = str(ctx.args.get("name") or "").strip()' in bi
      and "flow_state_selector(ctx.args, ctx.raw_args)" in bi)
check("builtins: 注册 flowchart 插件（主名 + flowchart_ai 别名）",
      'MarkdownPlugin(name="flowchart"' in bi and 'aliases=("flowchart_ai",)' in bi)
check("builtins: 任务卡片也带执行按钮（flowref/@FLOW 双源 + 显式 task 优先）",
      "build_flow_run_button(flow_ref[0], flow_ref[1] or t.title)" in bi)
check("builtins: 定义围栏渲染为只读定义（不再画图）",
      "def build_flow_definition_html(" in bi and "def build_flow_call_site_html(" in bi
      and "return build_flow_definition_html(" in bi)
check("builtins: 调用处渲染器已注册",
      'MarkdownPlugin(name="flow_status"' in bi)
check("builtins: 定义块无下拉框与按钮",
      "flow-status-item" in bi and "flow-definition-body" in bi)

fc = read("core/md_plugins/flowchart_ai.py")
check("flowchart_ai: id 只认 ASCII 字母", r"[A-Za-z_][\w\-]*" in fc)
check("flowchart_ai: 无旧语法 KIND_EXTENDED", "KIND_EXTENDED" not in fc)
check("flowchart_ai: 无旧 seq 扫描器", "_scan_line" not in fc)
check("flowchart_ai: splitlines(keepends) 保行尾", "splitlines(keepends=True)" in fc)
check("flowchart_ai: 队列节点已整体删除",
      "KIND_QUEUE" not in fc and "FlowTask" not in fc and "max_parallel" not in fc
      and "DEFAULT_QUEUE_MAX" not in fc and "update_queue_task_status_in_text" not in fc)
check("flowchart_ai: 围栏名来自 info string", "def extract_flowchart_fences(" in fc)
check("flowchart_ai: 单一跳过判据", "def node_skip_reason(" in fc)
check("flowchart_ai: 执行器与渲染共用可跑判据", "def runnable_nodes(" in fc)
check("flowchart_ai: 调用处状态入口齐备",
      "def extract_flow_states(" in fc and "def update_flow_state_in_text(" in fc
      and "def insert_flow_state_fence(" in fc and "def apply_flow_state(" in fc)
# 整段 AI 投递渲染器已删除（流程定义不进提示词，节点提示词只含当前节点）
import core.md_plugins.flowchart_ai as _fca  # noqa: E402
check("flowchart_ai: render_flowcharts_for_ai 已删除",
      not hasattr(_fca, "render_flowcharts_for_ai")
      and not hasattr(_fca, "_render_chart_nodes"))
# 状态迁到调用处后，旧的「写定义括号」三件套**整体删除**（失去唯一调用方即删）
check("flowchart_ai: update_node_status_in_text 已删除",
      not hasattr(_fca, "update_node_status_in_text"))
check("flowchart_ai: find_node_status 已删除", not hasattr(_fca, "find_node_status"))
check("flowchart_ai: _write_node_line 已删除", not hasattr(_fca, "_write_node_line"))

tl = read("core/md_plugins/task_list.py")
check("task_list: parse_task_line 公开", "def parse_task_line(" in tl)
check("task_list: replace_task_mark 公开", "def replace_task_mark(" in tl)
check("task_list: @FLOW 引用入口", "def parse_flow_ref(" in tl)
check("task_list: annotate_flow_ref 已删除（@FLOW 行整行剥离，不再改写注解）",
      "annotate_flow_ref" not in tl)
check("task_list: 不反向依赖 flowchart_ai（无环）",
      "import flowchart_ai" not in tl and "from core.md_plugins.flowchart_ai" not in tl)
check("task_prompt: tasks_for_ai 是 AI 投递唯一入口",
      "def tasks_for_ai(" in read("core/ai_module/task_prompt.py")
      and "def tasks_for_ai(" not in fc)


# ══════════════════════════════════════════════════════════════════
# 12. 节点执行提示词 + 目标解析 + @FLOW 引用
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("12. 流水线节点提示词 / 目标解析 / @FLOW")
print("=" * 70)

from core.md_plugins.task_list import parse_flow_ref, parse_task_sections, strip_flow_ref
from core.ai_module.task_prompt import render_tasks_for_ai
from core.ai_module.task_prompt import tasks_for_ai

_pipe = parse_flowchart_fences(named_fence("\n".join([
    "[ ] 适配补全: 检测并补全文档用例",
    "[ ] 修复文档: 用 flutter-fix 跑一遍",
    "[ ] 提交修复: 清理 git status",
    "适配补全 --> 修复文档 --> 提交修复",
]), "适配补全流程"))[0]
_n1, _n2, _n3 = _pipe.ordered()
_prompt = render_pipeline_for_node(_pipe, _n1, step=1, total=3,
                                   goal="完成 flutter_2d_amap", previous="")
check("节点提示词含流水线名", "适配补全流程" in _prompt)
check("节点提示词含序号", "第 1/3 个节点" in _prompt)
check("节点提示词含本节点描述", "检测并补全文档用例" in _prompt)
check("节点提示词强调只做当前节点", "只做" in _prompt and "不要抢做后续节点" in _prompt)
check("节点提示词含目标段", "完成 flutter_2d_amap" in _prompt)
check("节点提示词首节点标注", "本节点是第一个" in _prompt)
# 流程定义不进提示词（用户明确要求）：不列完整流程、不列其它节点与其描述
check("节点提示词不列完整流程", "完整流程" not in _prompt)
check("节点提示词不列其它节点名", "提交修复" not in _prompt)
check("后续节点描述不进提示词", "用 flutter-fix 跑一遍" not in _prompt)

_prev_prompt = render_pipeline_for_node(_pipe, _n2, step=2, total=3, previous="前一个节点的结论在这里")
check("前序结论段注入", "前一个节点的结论在这里" in _prev_prompt)
check("第二节点序号正确", "第 2/3 个节点" in _prev_prompt)
_long = render_pipeline_for_node(_pipe, _n2, step=2, total=3, previous="字" * 7000)
check("超长前序结论被截断", "已截断" in _long)
check("截断后长度受限（远小于原文 + 常量开销）", len(_long) < 7000,
      str(len(_long)))
eq("截断稳定（同输入同输出）",
   render_pipeline_for_node(_pipe, _n2, step=2, total=3, previous="字" * 7000), _long)
check("无目标时省略目标段",
      "本次目标（用户诉求）" not in render_pipeline_for_node(_pipe, _n1, step=1, total=1))

# 目标解析：输入框 > **标题命中**（▶ 带来的任务）> @FLOW 绑定的任务 > 围栏标题 > 空
_goal_doc = ("#### 任务列表:\n- [ ] 跑适配补全\n\n  @FLOW 适配补全流程\n\n  详细补充\n\n"
             "```flowchart_ai { name: \"适配补全流程\" }\n[ ] 适配补全: 内容\n```\n")
eq("目标①：输入框补充当前任务正文", resolve_pipeline_goal(_goal_doc, _pipe, "我自己的诉求"), "跑适配补全\n\n详细补充\n\n我自己的诉求")
eq("目标②：@FLOW 绑定的任务",
   resolve_pipeline_goal(_goal_doc, _pipe, ""), "跑适配补全\n\n详细补充")
_heading_chart = parse_flowchart_fences(named_fence("[ ] A: 甲\n", ""))[0]
eq("目标③：围栏标题", resolve_pipeline_goal("", _heading_chart, ""), "")
eq("目标④：都没有 → 空串", resolve_pipeline_goal("", parse_flowchart_content(""), ""), "")

# 目标②按**标题**命中（用户报的 bug：点第二个任务的 ▶ 却拿到第一个任务的提示词）
_two_doc = ("#### 任务列表:\n"
            "- [ ] 任务甲\n\n  @FLOW 适配补全流程\n\n  甲的路径: proj_a\n\n"
            "- [ ] 任务乙\n\n  @FLOW 适配补全流程\n\n  乙的路径: proj_b\n\n"
            "```flowchart_ai { name: \"适配补全流程\" }\n[ ] 适配补全: 内容\n```\n")
eq("不带标题 → 首个绑定任务（旧行为）",
   resolve_pipeline_goal(_two_doc, _pipe, ""), "任务甲\n\n甲的路径: proj_a")
eq("带标题 → 标题精确命中（同名流水线第二任务）",
   resolve_pipeline_goal(_two_doc, _pipe, "", task_title="任务乙"),
   "任务乙\n\n乙的路径: proj_b")
check("带标题命中时不含别的任务正文",
      "甲的路径" not in resolve_pipeline_goal(_two_doc, _pipe, "", task_title="任务乙"))
# 标题没命中 → **不回退首个绑定任务**（回退会把「点第二个任务 ▶ 却跑第一个任务
# 内容」的 bug 请回来），落 ③ 围栏标题（本例无标题行 → 空串）
eq("标题未命中 → 落围栏标题（不回退首个）",
   resolve_pipeline_goal(_two_doc, _pipe, "", task_title="不存在的标题"), "")
check("标题未命中不含任何任务正文",
      "甲的路径" not in resolve_pipeline_goal(_two_doc, _pipe, "", task_title="不存在的标题")
      and "乙的路径" not in resolve_pipeline_goal(_two_doc, _pipe, "", task_title="不存在的标题"))
# 围栏有标题行时，标题未命中 → 落 ③ 标题（而不是猜一个绑定任务）
_titled_pipe = parse_flowchart_fences(
    named_fence("围栏标题行\n[ ] A: 甲\n", "某流程"))[0]
eq("标题未命中 → 围栏标题兜底",
   resolve_pipeline_goal(_two_doc, _titled_pipe, "", task_title="不存在的标题"),
   "围栏标题行")
# 目标正文里的流水线围栏（定义 + 调用处清单）都要剥掉——流程不进提示词
_goal_flow_doc = ("#### 任务列表:\n- [ ] 跑适配补全\n\n  @FLOW 适配补全流程\n\n"
                  "  正文一行\n\n  ```flow_status { name: \"适配补全流程\", task: \"跑适配补全\" }\n"
                  "  - [ ] 适配补全\n  ```\n"
                  "```flowchart_ai { name: \"适配补全流程\" }\n[ ] 适配补全: 内容\n```\n")
_goal_out = resolve_pipeline_goal(_goal_flow_doc, _pipe, "")
check("目标正文剥掉 flow_status 清单",
      "flow_status" not in _goal_out and "- [ ]" not in _goal_out, _goal_out)
check("目标正文剥掉定义围栏", "flowchart_ai" not in _goal_out, _goal_out)
check("目标正文保留普通行", "正文一行" in _goal_out, _goal_out)

# ── ④ 散文站点回退（prose run，「步骤即范围」）：散文 flowref 起跑、①②③ 全 ──
#    落空时，起跑步骤的正文（step_scope）剥 flow 围栏后成为本次目标——没有它
#    AI 只见节点描述，会把项目里所有库都当执行对象（真机 second 项目 #7/#8 报过）
_prose_doc = (
    "## 7. bluetooth_low_energy\n\n"
    "代码路径: bluetooth_low_energy\n\n"
    "```flowref { name: \"适配补全流程\" }\n```\n"
    "```flow_status { name: \"适配补全流程\" }\n- [ ] 适配补全\n```\n"
)
_prose_scope = (
    "7. bluetooth_low_energy\n\n代码路径: bluetooth_low_energy\n\n"
    "```flowref { name: \"适配补全流程\" }\n```\n"
    "```flow_status { name: \"适配补全流程\" }\n- [ ] 适配补全\n```\n"
)
eq("散文回退：起跑步骤正文成为目标（剥 flow 围栏、保留范围信息）",
   resolve_pipeline_goal(_prose_doc, _pipe, "", step_scope=_prose_scope),
   "7. bluetooth_low_energy\n\n代码路径: bluetooth_low_energy")
eq("散文回退缺 step_scope 不生效（落空照旧）",
   resolve_pipeline_goal(_prose_doc, _pipe, ""), "")
eq("无散文站点（纯正文文档）→ step_scope 不生效",
   resolve_pipeline_goal("没有任何引用的普通正文", _pipe, "", step_scope=_prose_scope),
   "")
eq("带任务标题的运行不吃 step_scope（③ 语义不动）",
   resolve_pipeline_goal(_two_doc, _pipe, "", task_title="任务乙", step_scope=_prose_scope),
   "任务乙\n\n乙的路径: proj_b")
_priv_prose_doc = "```flowref { name: \"适配补全流程\" }\n只处理 xxx 库，别的都不动\n```\n"
eq("私有提示词合并散文任务正文",
   resolve_pipeline_goal(_priv_prose_doc, _pipe, "", step_scope=_prose_scope).strip(),
   "7. bluetooth_low_energy\n\n代码路径: bluetooth_low_energy\n\n只处理 xxx 库，别的都不动")
_scoped_prompt = render_pipeline_for_node(_pipe, _n1, step=1, total=1,
                                          goal="完成 flutter_2d_amap")
check("约束段划定工作范围（有目标时）",
      "工作范围以「本次目标」划定的对象为准" in _scoped_prompt
      and "不要处理本次目标之外的模块" in _scoped_prompt)
check("无目标时约束段不提范围（不悬空）",
      "工作范围以" not in render_pipeline_for_node(_pipe, _n1, step=1, total=1))

# ── flowref 私有提示词：围栏正文 = 该调用处的「本次目标」，站点级私有 ──
# （用户原话「```flowref 内容``` 中间如果有内容，内容也是作为提示词的一部分。
#   而且是私有提示词，不跟其他任务共享」——目标链插入 ②，仅次于输入框现打文字）
from core.md_plugins.task_list import flowref_site_prompts  # noqa: E402
_priv_doc = (
    "#### 任务列表:\n"
    "- [ ] 任务甲\n"
    "  ```flowref { name: \"适配补全流程\" }\n"
    "  甲的私有重点：只跑 List 组件\n"
    "  补充：别动主题样式\n"
    "  ```\n"
    "  甲的普通正文\n"
    "- [ ] 任务乙\n"
    "  ```flowref { name: \"适配补全流程\", task: \"任务乙\" }\n"
    "  乙的私有重点：只跑 Dialog 组件\n"
    "  ```\n"
    "  乙的普通正文\n"
    "```flowchart_ai { name: \"适配补全流程\" }\n[ ] 适配补全: 内容\n```\n"
)
eq("flowref_site_prompts：站点/键/正文（键=显式task>所在任务）",
   flowref_site_prompts(_priv_doc),
   [("适配补全流程", "任务甲", "甲的私有重点：只跑 List 组件\n补充：别动主题样式"),
    ("适配补全流程", "任务乙", "乙的私有重点：只跑 Dialog 组件")])
eq("私有②：所在任务站点命中",
   flowref_private_prompt(_priv_doc, "适配补全流程", "任务甲"),
   "甲的私有重点：只跑 List 组件\n补充：别动主题样式")
eq("私有②：显式 task 站点命中",
   flowref_private_prompt(_priv_doc, "适配补全流程", "任务乙"),
   "乙的私有重点：只跑 Dialog 组件")
eq("私有②：标题未命中 → 空（不回退首个站点）",
   flowref_private_prompt(_priv_doc, "适配补全流程", "不存在的标题"), "")
eq("私有②：空标题只配散文 \"\"-键站点（不回退任务站点）",
   flowref_private_prompt(_priv_doc, "适配补全流程", ""), "")
eq("私有提示词合并任务正文（甲）",
   resolve_pipeline_goal(_priv_doc, _pipe, "", task_title="任务甲"),
   "任务甲\n\n甲的普通正文\n\n甲的私有重点：只跑 List 组件\n补充：别动主题样式")
eq("私有提示词合并任务正文（乙，显式 task）",
   resolve_pipeline_goal(_priv_doc, _pipe, "", task_title="任务乙"),
   "任务乙\n\n乙的普通正文\n\n乙的私有重点：只跑 Dialog 组件")
check("私有不串台：甲的目标不含乙的私有提示",
      "Dialog" not in resolve_pipeline_goal(_priv_doc, _pipe, "", task_title="任务甲"))
check("私有不串台：乙的目标不含甲的私有提示",
      "List" not in resolve_pipeline_goal(_priv_doc, _pipe, "", task_title="任务乙"))
eq("输入框现打文字补充正文及当前引用提示词",
   resolve_pipeline_goal(_priv_doc, _pipe, "我自己的诉求", task_title="任务甲"),
   "任务甲\n\n甲的普通正文\n\n甲的私有重点：只跑 List 组件\n补充：别动主题样式\n\n我自己的诉求")
_priv_prose_doc = (
    "一段散文引它：\n```flowref { name: \"适配补全流程\" }\n散文里的私有提示\n```\n"
    "```flowchart_ai { name: \"适配补全流程\" }\n[ ] 适配补全: 内容\n```\n"
)
eq("散文 \"\"-键站点的私有提示", flowref_private_prompt(_priv_prose_doc, "适配补全流程", ""),
   "散文里的私有提示")
eq("散文运行目标 = 私有提示（压过围栏标题）",
   resolve_pipeline_goal(_priv_prose_doc, _pipe, ""), "散文里的私有提示")
_priv_empty_doc = (
    "#### 任务列表:\n- [ ] 任务甲\n  ```flowref { name: \"适配补全流程\" }\n  ```\n"
    "  甲的普通正文\n"
    "```flowchart_ai { name: \"适配补全流程\" }\n[ ] 适配补全: 内容\n```\n"
)
eq("空正文 → 无私有提示，回落任务命中③",
   resolve_pipeline_goal(_priv_empty_doc, _pipe, "", task_title="任务甲"), "任务甲\n\n甲的普通正文")
_priv_tasks_out = render_tasks_for_ai(tasks_for_ai(_priv_doc))
check("任务投递剥掉 flowref 整块（私有提示词不泄漏）",
      "私有重点" not in _priv_tasks_out and "flowref" not in _priv_tasks_out,
      _priv_tasks_out)

# @FLOW 解析
eq("parse_flow_ref 取名称", parse_flow_ref("@FLOW 适配补全流程\n正文"), "适配补全流程")
eq("parse_flow_ref 首个优先", parse_flow_ref("@FLOW 甲\n@FLOW 乙"), "甲")
eq("parse_flow_ref 忽略 @FLOWX", parse_flow_ref("@FLOWX 甲"), None)
eq("parse_flow_ref 忽略行中提及", parse_flow_ref("说明 @FLOW 甲 在这里"), None)
eq("parse_flow_ref 无标记 → None", parse_flow_ref("普通正文"), None)
check("strip_flow_ref 去掉该行", "@FLOW" not in strip_flow_ref("@FLOW 甲\n正文"))
check("strip_flow_ref 保住尾部换行", strip_flow_ref("正文\n@FLOW 甲\n").endswith("\n"))
# 投递：@FLOW 行整行剥离（不再改写注解）、本地任务整条剔除、普通正文逐字节不变
_flow_md = "#### 任务列表:\n- [ ] 跑流程\n\n  @FLOW 适配补全流程\n\n  补充\n"
_rendered = render_tasks_for_ai(tasks_for_ai(_flow_md))
check("投递不再含原样 @FLOW 行", "@FLOW 适配补全流程" not in _rendered)
check("投递不再含改写注解（整行剥离）", "本任务绑定流水线" not in _rendered)
check("投递保留任务标题与正文", "跑流程" in _rendered and "补充" in _rendered)
_plain_md = "#### 任务列表:\n- [ ] 无绑定\n\n  普通正文\n"
check("无 @FLOW 的投递内容不变",
      "本任务绑定" not in render_tasks_for_ai(tasks_for_ai(_plain_md)))
check("无 @FLOW 的正文逐字节保留",
      render_tasks_for_ai(tasks_for_ai(_plain_md)) ==
      render_tasks_for_ai(parse_task_sections(_plain_md)))
# 本地执行（`- ()`）任务整条剔除——连标题都不给 AI
_local_md = ("#### 任务列表:\n- [ ] 普通任务\n\n  正文一\n\n"
             "- ( ) 本地任务\n\n  ```gitbash\n  npm i\n  ```\n")
_local_out = render_tasks_for_ai(tasks_for_ai(_local_md))
check("本地任务整条剔除（标题不给）", "本地任务" not in _local_out and "npm i" not in _local_out)
check("普通任务不受本地剔除影响", "普通任务" in _local_out and "正文一" in _local_out)
eq("tasks_for_ai 剔除后数量", len(tasks_for_ai(_local_md)), 1)

# ———— 状态按**调用处**各自独立（整段投递已删，这里断 apply_flow_state 语义）————
_ai_def = named_fence("\n".join([
    "[ ] 适配补全: 检测并补全文档用例",
    "[ ] 修复文档: 用 flutter-fix 跑一遍",
    "适配补全 --> 修复文档",
]), "适配补全流程", mark=B4)
_ai_doc = (_ai_def
           + "\n@FLOW 适配补全流程\n\n" + state_fence("适配补全流程", "- [✓] 适配补全\n- [▶] 修复文档", "任务甲")
           + "\n@FLOW 适配补全流程\n\n" + state_fence("适配补全流程", "- [▶] 适配补全\n- [ ] 修复文档", "任务乙"))
_ai_charts = parse_flowchart_fences(_ai_doc)
_ai_states = extract_flow_states(_ai_doc)
eq("调用处：解析出两个", len(_ai_states), 2)
_chart_a = apply_flow_state(_ai_charts[0], _ai_states[0])   # 任务甲
_chart_b = apply_flow_state(_ai_charts[0], _ai_states[1])   # 任务乙
check("调用处①：适配补全已被清单覆盖为完成（不提交）",
      _chart_a.node("适配补全").status == "done"
      and _chart_a.node("适配补全").submitted is False)
check("调用处②：适配补全仍在进行（要提交）",
      _chart_b.node("适配补全").status == "in_progress"
      and _chart_b.node("适配补全").submitted is True)
check("调用处①②：修复文档状态互不串扰",
      _chart_a.node("修复文档").status == "in_progress"
      and _chart_b.node("修复文档").status == "pending")
# 执行器建计划用的就是覆盖后的 chart：① 只剩修复文档可跑，② 两个都可跑
eq("调用处①：可跑节点只剩修复文档",
   [n.id for n in runnable_nodes(_chart_a)], ["修复文档"])
eq("调用处②：两个节点都可跑",
   [n.id for n in runnable_nodes(_chart_b)], ["适配补全", "修复文档"])
# 调用处找不到定义时**优雅跳过**（状态孤块不影响别人，find 不崩）
eq("调用处：名字对不上定义 → 找不到该状态块",
   find_flow_state(_ai_doc, "不存在的流程", "任务甲") is not None, False)


# ══════════════════════════════════════════════════════════════════
# 11. 离屏 Qt：信号存在性（不实例化 WebEngine）
# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
print("11. 离屏 Qt：信号存在性")
print("=" * 70)

try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    # 必须先于 QApplication 设置该属性，ui.widgets.markdown_preview 导入 QtWebEngineWidgets 才不报错
    from PyQt6.QtCore import QCoreApplication, Qt

    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])

    # 只查 _JsBridge（QObject，不建 WebEngine）：沙箱里 setHtml 会崩
    from ui.widgets.markdown_preview import _JsBridge

    bridge = _JsBridge()
    got: list[tuple] = []
    bridge.flow_run_requested.connect(lambda *a: got.append(a))
    bridge.onFlowRun("适配补全流程", "任务甲")
    eq("桥信号转发（流水线名 + 任务标题 + 视口）", got, [("适配补全流程", "任务甲", "")])
    check("桥已无队列任务信号", not hasattr(bridge, "flow_task_toggle_requested"))

    node_got: list[tuple] = []
    bridge.flow_toggle_requested.connect(lambda *a: node_got.append(a))
    bridge.onFlowToggle("适配补全流程", "任务甲", "C", "ai_done")
    eq("节点桥信号转发（名 + 任务 + 节点 + 状态）",
       node_got, [("适配补全流程", "任务甲", "C", "ai_done")])

    # 任务标题省略时给空串（块头部那颗 ▶ 没有归属任务）
    got.clear()
    bridge.onFlowRun("适配补全流程", "")
    eq("无任务标题时为空串", got, [("适配补全流程", "", "")])

    # —— 跨步骤定义回查：ctx.document 供给者（__new__ 桩直调渲染，不建 WebEngine）——
    # 复刻真机场景：flowchart 定义在「# 项目任务计划」步骤、flow_status 清单在
    # 「# 7」步骤；步骤文本喂给 set_markdown 时 ctx.document 必须另有整篇来源。
    import ui.widgets.markdown_preview as mdp_mod

    class _StubPage:
        def runJavaScript(self, js, *a):
            pass

    class _StubWeb:
        def page(self):
            return _StubPage()

    def _make_md(provider=None):
        m = mdp_mod.MarkdownPreview.__new__(mdp_mod.MarkdownPreview)
        m._code_blocks = []
        m._lesson_cache = {}
        m._lesson_counter = 0
        m._action_placeholders = {}
        m._project_path = ""
        m._edit_sources = []
        m._inline_edit = False
        m._restore_scroll_y = None
        m.web = _StubWeb()
        m._document_provider = provider
        return m

    _def_step = (
        "# 项目任务计划\n\n"
        '```flowchart { name: "适配测试流程" }\n'
        "[] 适配补全: 完成适配\n适配补全 --> 修复文档\n[] 修复文档: 更新记录\n```\n"
    )
    _step7 = (
        "# 7. bluetooth_low_energy [未开始]\n\n"
        '```flow_status { name: "适配测试流程" }\n'
        "- [▶] 适配补全\n- [ ] 修复文档\n```\n"
    )
    _full_doc = _def_step + "\n" + _step7
    _old_html = _make_md()._markdown_to_html(_step7)
    check("预览行为: 无供给者复现降级块（跨步骤定义回查落空）",
          "flow-call-hint" in _old_html and "没找到名为" in _old_html)
    _new_html = _make_md(provider=lambda: _full_doc)._markdown_to_html(_step7)
    check("预览行为: 供给者注入后降级消失、节点图渲染",
          "flow-call-hint" not in _new_html and 'class="flow-node' in _new_html
          and "flow-call-site" in _new_html)
    check("预览行为: 渲染范围不变（另一步骤的定义块不混入）",
          "flow-definition" not in _new_html)
    check("预览行为: 供给者空串/抛异常回落步骤文本（不炸渲染）",
          "flow-call-hint" in _make_md(provider=lambda: "")._markdown_to_html(_step7)
          and "flow-call-hint" in _make_md(provider=lambda: 1 / 0)._markdown_to_html(_step7))
    _whole_html = _make_md()._markdown_to_html(_full_doc)
    check("预览行为: 整篇渲染（无供给者）行为不变",
          "flow-call-hint" not in _whole_html and "flow-definition" in _whole_html)
except Exception as exc:  # pragma: no cover - 环境缺 Qt 时不误报
    print(f"  [skip] 离屏 Qt 部分跳过：{exc}")


# ══════════════════════════════════════════════════════════════════
# 会话标题解析（任务标题作为会话标题）+ 围栏感知任务条目行索引
# ══════════════════════════════════════════════════════════════════
from core.md_plugins.task_list import task_item_titles  # noqa: E402
from core.md_plugins.flowchart_ai import resolve_pipeline_session_title  # noqa: E402

print("\n——— 会话标题（resolve_pipeline_session_title / task_item_titles）———")

# task_item_titles：围栏感知的条目行索引（0-based）
_tit_doc = (
    "# 计划\n\n"
    "- [ ] 顶层条目\n\n"
    "```tasklist\n"
    "围栏标题\n\n"
    "- [ ] 围栏内条目\n\n"
    "  ```flow_status { name: \"X\" }\n"
    "  - [▶] 节点行\n"
    "  ```\n"
    "```\n\n"
    "```gitbash\n"
    "- [ ] 代码块里的伪条目\n"
    "```\n"
)
_tit = task_item_titles(_tit_doc)
_tit_lines = [ln for ln in _tit_doc.splitlines()]
check("task_item_titles 收围栏外与 tasklist 载体内的条目",
      _tit.get(_tit_lines.index("- [ ] 顶层条目")) == "顶层条目"
      and _tit.get(_tit_lines.index("- [ ] 围栏内条目")) == "围栏内条目", str(_tit))
check("task_item_titles 跳过普通代码围栏（伪条目不算）",
      _tit_lines.index("- [ ] 代码块里的伪条目") not in _tit, str(_tit))
check("task_item_titles 不把 flow_status 清单行当任务",
      _tit_lines.index("  - [▶] 节点行") not in _tit, str(_tit))
check("task_item_titles 不把围栏标题行当任务", _tit_lines.index("围栏标题") not in _tit, str(_tit))
check("task_item_titles 小括号本地任务同认",
      task_item_titles("- ( ) 本地任务\n").get(0) == "本地任务")

# resolve_pipeline_session_title：① 任务绑定直接用任务标题
eq("会话标题①：任务绑定 → 任务标题",
   resolve_pipeline_session_title("任意文档", "X", "修复登录"), "修复登录")

# ② tasklist 围栏内的散文站点（标题行后、首个条目前）→ 围栏标题行
_fence_doc = (
    "## 步骤A\n\n"
    "```tasklist\n"
    "部署清单\n\n"
    '```flowref { name: "发布" }\n'
    "```\n"
    "```\n\n"
    "- [ ] 1. 打包\n"
)
eq("会话标题②：围栏内散文站点 → 围栏标题行",
   resolve_pipeline_session_title(_fence_doc, "发布", ""), "部署清单")

# ②b 新语法载体：标题在 info string 参数区（{ name: } 优先于正文首非空行）——
# 正文纯任务内容、不占首行，首个任务不会被吞成标题
_fence_doc_new = (
    "## 步骤A\n\n"
    '```tasklist { name: "部署清单" }\n'
    '```flowref { name: "发布" }\n'
    "```\n\n"
    "- [ ] 1. 打包\n"
    "```\n"
)
eq("会话标题②b：新语法载体 → info string name 优先",
   resolve_pipeline_session_title(_fence_doc_new, "发布", ""), "部署清单")

# ③ 散文（围栏外）→ 按行距最近的任务条目标题；同距取在前者
_prose_doc2 = (
    "# 7 联调\n\n"
    "- [ ] 前置检查\n\n"
    '```flowref { name: "发布" }\n'
    "```\n\n"
    "- [ ] 后置验证\n"
)
eq("会话标题③：散文 → 最近任务条目（在前者胜）",
   resolve_pipeline_session_title(_prose_doc2, "发布", ""), "前置检查")
_tie_doc = "- [ ] 上面条目\n\n```flowref { name: \"发布\" }\n```\n\n- [ ] 下面条目\n"
eq("会话标题③：同距取在前者",
   resolve_pipeline_session_title(_tie_doc, "发布", ""), "上面条目")
_after_doc = "```flowref { name: \"发布\" }\n```\n\n- [ ] 只有下面的条目\n"
eq("会话标题③：只有下方条目 → 向下命中",
   resolve_pipeline_session_title(_after_doc, "发布", ""), "只有下面的条目")

# 名字不匹配的站点不参与（找的是**这条**流水线的站点）
_other_doc = '```flowref { name: \"别的流程\" }\n```\n\n```flowref { name: "发布" }\n```\n'
eq("会话标题③：别的流水线站点不算",
   resolve_pipeline_session_title(_other_doc, "发布", "", step_title="步骤回退"), "步骤回退")

# ④ 无站点 → 步骤标题 → 显示名回退（不做全文档猜测）
eq("会话标题④a：无站点 → 步骤标题",
   resolve_pipeline_session_title("无关文档", "发布", "", step_title="步骤甲",
                                  fallback="发布流程"), "步骤甲")
eq("会话标题④b：无站点无步骤 → 显示名回退",
   resolve_pipeline_session_title("无关文档", "发布", "", fallback="发布流程"), "发布流程")
eq("会话标题④c：步骤空串继续落 fallback",
   resolve_pipeline_session_title(_prose_doc2 + "```gitbash\n- [ ] 噪声\n```\n",
                                  "不存在", "", step_title="", fallback="兜底"), "兜底")

# flow_status 清单围栏内部行不污染最近匹配（站点紧邻清单块）
_status_doc = (
    '```flow_status { name: "发布" }\n'
    "- [▶] 打包\n"
    "```\n\n"
    '```flowref { name: "发布" }\n'
    "```\n"
)
eq("会话标题：清单围栏内部行不是任务条目",
   resolve_pipeline_session_title(_status_doc, "发布", "", step_title="兜底步骤"), "兜底步骤")


# ══════════════════════════════════════════════════════════════════
print("\n" + "=" * 70)
if FAIL:
    print(f"FAILED ({len(FAIL)} failed / {PASS} passed)")
    for f in FAIL:
        print("  ✗", f)
    sys.exit(1)
print(f"ALL VERIFICATIONS PASSED ({PASS} passed)")
