"""Markdown 围栏插件系统验证脚本（纯 Python，零 Qt/WebEngine 依赖）。

覆盖：
1. 注册表完整性：所有内置插件名 + 别名均已注册。
2. extract_plugin_fences：识别已注册围栏 → token；普通 ```python``` 原样保留。
3. restore_plugin_tokens：单次扫描还原，无 MDPLUGIN 残留，兼容 md_lib 包 <p>。
4. 各插件 render 产出含预期 class 的 HTML 片段。
5. render_markdown 端到端：混合插件围栏 + 普通 markdown，插件 HTML 嵌入、普通内容仍在。
6. 源码断言：markdown_preview._markdown_to_html 首步调 extract、末段调 restore；
   _add_execute_buttons/_CODE_BLOCK_RE/_OUT_LINE_RE 已删除。
7. 参数区（``{ key: value }``，core/md_plugins/params.py）：parse/format 往返、
   引号/bool/列表类型、坏项宽容降级、parse_info_rest 双格式切分。
8. 插件参数（只认 ``{ key: value }`` 参数区，旧裸格式一律报红错误块）：
   exec ``output``（str/list）、lesson ``name/param``（``{{project}}`` 两级占位）、
   output 三形态标题（参数区默认带题/false/裸围栏红错）、
   flowchart ``name/direction``（主名 + 别名 + 正文 graph 行覆盖）、
   flow_status 参数区归属、flowref 引用 chip（data 属性 + ▶ + 任务卡片内剥离）。
9. 使用场景示例（scenarios.py，帮助对话框「使用场景」页内容源）：每插件场景
   非空、场景 md 围栏配平（嵌套外层加反引号）、整篇端到端渲染（document =
   场景自身）、渲染出该插件的标志性 class、flowchart 覆盖用户点名四场景。
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.md_plugins import (
    BUILTIN_PLUGINS,
    PluginContext,
    extract_plugin_fences,
    get,
    render_markdown,
    restore_plugin_tokens,
    registered_names,
)

# 场景标题等数据会进打印标签（含 ▶ 等非 GBK 字符），对齐兄弟脚本的 UTF-8 输出
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

PASSED = 0
FAILED = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def main() -> None:
    # 1. 注册表完整性
    names = set(registered_names())
    expected = {"wsl", "powershell", "ps", "pwsh", "gitbash", "git_bash", "bash",
                "tasklist", "lesson", "output", "output_show", "inout", "action",
                "flowchart", "flowchart_ai", "flow_status", "flowref", "loop", "loopref",
                "archify", "web"}
    check("注册表含全部插件规范名 + 别名", expected <= names,
          f"缺少 {expected - names}, 实际 {sorted(names)}")
    check("内置插件定义非空", len(BUILTIN_PLUGINS) >= 17,
          f"{len(BUILTIN_PLUGINS)}")
    check("get('lesson') 返回插件", get("lesson") is not None)

    # 2. extract_plugin_fences
    ctx = PluginContext(project_path=os.path.abspath("."))
    md_fences = (
        "```python\nprint(1)\n```\n\n"
        "```bash\necho hi\n```\n\n"
        "```wsl\ngit status\nOUT: .worknode/results/x.md\n```\n\n"
        "```tasklist { name: \"清单\" }\n- [ ] 任务\n```\n\n"
        "普通段落\n"
    )
    prose, tokens = extract_plugin_fences(md_fences, ctx)
    # python 不被提取（原样保留围栏）
    check("普通 ```python``` 原样保留", "```python\nprint(1)\n```" in prose)
    # bash + wsl + tasklist 提取为 token
    check("bash/wsl/tasklist 被提取", "```bash" not in prose and "```wsl" not in prose)
    check("token 数量正确", len(tokens) == 3, f"got {len(tokens)}")
    check("token 含 MDPLUGIN 前缀且编号连续",
          all(f"<!-- MDPLUGIN_{i} -->" == t for i, (t, _) in enumerate(tokens)))

    # 3. restore_plugin_tokens
    html = ("<p>intro</p>\n"
            "<p><!-- MDPLUGIN_0 --></p>\n"   # md_lib 包进 <p>
            "<!-- MDPLUGIN_1 -->\n"
            "<div>tail</div>\n")
    restored = restore_plugin_tokens(html, tokens)
    check("token 全部还原为插件 HTML", "MDPLUGIN" not in restored)
    check("还原后插件 HTML 嵌入", any(t_html in restored for _, t_html in tokens))
    check("非 token 的 <p> 内容保留", "<p>intro</p>" in restored and "<div>tail</div>" in restored)

    # 4. 各插件 render 产出预期 class
    cases = {
        "wsl": "collapsible-code-block",
        "powershell": "collapsible-code-block",
        "gitbash": "collapsible-code-block",
        "tasklist": "task-list-block",
        "output": "output-block",
        "output_show": "output-block",
        "inout": "inout-block",
        "action": "action-result-block",
        # 拿不到定义（ctx.document 为空）时**也必须**降级出调用处类名
        "flow_status": "flow-call-site",
        # 路径只认 { path: } 参数区（直调 render 拿不到 info），经端到端渲染
        "archify": "archify-block",
    }
    for info, cls in cases.items():
        plugin = get(info)
        check(f"get('{info}') 存在", plugin is not None)
        if plugin is None:
            continue
        if info in ("output", "output_show", "archify"):
            # 路径只认 { path: } 参数区（直调 render 拿不到 info），经端到端渲染
            html = render_markdown(
                f'```{info} {{ path: "tests/test_markdown_full.py" }}\n```',
                PluginContext(project_path=os.path.abspath("."), code_blocks=[]))
            check(f"{info} render 产出 {cls}", cls in html, f"got prefix {html[:60]!r}")
            continue
        if info in ("wsl", "powershell", "gitbash"):
            content = "echo hello\n"
        elif info == "tasklist":
            # 标题只认 { name: } 参数区（直调 render 拿不到 info，正文须纯任务）
            content = "- [ ] 任务一\n"
        elif info == "inout":
            content = "标题\nIN:\na\nOUT:\nb\n"
        elif info == "action":
            content = "✅ 成功\n细节\n"
        elif info == "flow_status":
            content = "- [ ] build\n- [▶] test\n"
        else:
            content = ""
        html = plugin.render(content, PluginContext(project_path=os.path.abspath(".")))
        check(f"{info} render 产出 {cls}", cls in html,
              f"got prefix {html[:60]!r}")

    # 4.5 插件模板（「添加插件」右键菜单的插入素材）与注册表双向漂移守卫
    from core.md_plugins.templates import (
        TEMPLATES,
        template_for,
        template_fences,
        template_names,
    )
    tpl_names = template_names()
    check("模板数量与注册表规模匹配", len(TEMPLATES) >= 10, f"{len(TEMPLATES)}")
    check("模板规范名唯一", len(set(tpl_names)) == len(tpl_names), f"{tpl_names}")
    tpl_registered = set(registered_names())
    tpl_covered: set[str] = set()
    for tpl in TEMPLATES:
        check(f"模板 {tpl.name} 是已注册插件", tpl.name in tpl_registered)
        for alias in tpl.aliases:
            check(f"模板 {tpl.name} 别名 {alias} 已注册", alias in tpl_registered)
        tpl_covered.add(tpl.name)
        tpl_covered.update(tpl.aliases)
        check(f"模板 {tpl.name} 有说明", bool(tpl.summary))
        check(f"模板 {tpl.name} 有围栏", tpl.fence.startswith("```") and tpl.fence.rstrip().endswith("```"))
        # usage = 帮助对话框/右键 tooltip 的内容源，缺了帮助就少一项
        check(f"模板 {tpl.name} 有用法说明（usage 非空）", bool(tpl.usage.strip()))
        if tpl.anchor:
            check(f"模板 {tpl.name} anchor 在围栏内", tpl.anchor in tpl.fence)
    check("注册表每个 info string 都有模板覆盖（无漏配）",
          tpl_registered == tpl_covered,
          f"缺模板 {sorted(tpl_registered - tpl_covered)}, 多出 {sorted(tpl_covered - tpl_registered)}")
    # 每个模板都能被提取成恰好 1 个 token（围栏语法自洽，嵌套用外层多反引号）
    for tpl in TEMPLATES:
        p_prose, p_tokens = extract_plugin_fences(tpl.fence, PluginContext())
        check(f"模板 {tpl.name} 提取为 1 个 token",
              len(p_tokens) == 1, f"got {len(p_tokens)}, prose={p_prose!r}")
    # 每个模板都能端到端渲染出对应插件的 HTML class
    tpl_classes = {
        "gitbash": "collapsible-code-block",
        "wsl": "collapsible-code-block",
        "powershell": "collapsible-code-block",
        "tasklist": "task-list-block",
        "flowchart": "flow-block",
        "flowref": "flow-ref",
        "flow_status": "flow-call-site",
        "loop": "loop-items",
        "loopref": "loop-items",
        "output": "output-block",
        "output_show": "output-block",
        "inout": "inout-block",
        "action": "action-result-block",
        "archify": "archify-block",
        "web": "web-block",
    }
    for tpl in TEMPLATES:
        t_ctx = PluginContext(project_path=os.path.abspath("."), code_blocks=[])
        if tpl.name == 'loopref':
            from core.md_plugins.workflow_library import append_library
            t_ctx.document = append_library(tpl.fence, [template_for('loop').fence])
        t_html = render_markdown(tpl.fence, t_ctx)
        if tpl.name == "lesson":
            # 占位名对应的经验文件不存在 → 要么正常渲染，要么给「找不到」提示，但不得崩
            check("模板 lesson 渲染有兜底", "lesson-block" in t_html or "LESSON" in t_html)
        else:
            check(f"模板 {tpl.name} 渲染出 {tpl_classes[tpl.name]}",
                  tpl_classes[tpl.name] in t_html, f"got {t_html[:60]!r}")
        check(f"模板 {tpl.name} 渲染无 token 残留", "MDPLUGIN" not in t_html)
    # 模板按别名反查
    check("template_for 按规范名命中", template_for("gitbash") is not None
          and template_for("gitbash").name == "gitbash")
    check("template_for 按别名命中（flowchart_ai → flowchart 模板）",
          template_for("flowchart_ai") is not None
          and template_for("flowchart_ai").name == "flowchart")
    check("template_for 未知名返回 None", template_for("不存在的插件") is None)
    check("template_fences 与 TEMPLATES 等长", len(template_fences()) == len(TEMPLATES))
    # 4.6 使用场景示例（「插件使用帮助」的场景内容源，core/md_plugins/scenarios.py）
    from core.md_plugins.scenarios import SCENARIOS, scenarios_for
    check("scenarios.py 纯数据零 Qt", "PyQt6" not in open(
        os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                     "core", "md_plugins", "scenarios.py"),
        encoding="utf-8").read())
    check("场景键都是模板规范名（无未知插件）",
          set(SCENARIOS) <= set(tpl_names),
          f"多出 {sorted(set(SCENARIOS) - set(tpl_names))}")
    for tpl in TEMPLATES:
        check(f"插件 {tpl.name} 配了使用场景", len(scenarios_for(tpl.name)) >= 1)
        for sc in scenarios_for(tpl.name):
            check(f"{tpl.name} 场景「{sc.title}」标题与文档非空",
                  bool(sc.title.strip()) and bool(sc.md.strip()))
    # 场景 md 围栏配平（嵌套铁律：外层 4 反引号装内层 3 个；判定对齐
    # task_list._FenceState 语义——开启中只有「裸的、等长的」反引号行才闭合）
    _fence_line_re = re.compile(r"^\s*(`{3,})(.*)$")

    def _fences_balanced(md_text: str) -> bool:
        stack: list[str] = []
        for line in md_text.splitlines():
            m = _fence_line_re.match(line)
            if not m:
                continue
            mark, rest = m.group(1), m.group(2).strip()
            if stack:
                if not rest and mark == stack[-1]:
                    stack.pop()
            else:
                stack.append(mark)
        return not stack

    for name, scs in SCENARIOS.items():
        for sc in scs:
            check(f"{name} 场景「{sc.title}」围栏配平（嵌套外层加反引号）",
                  _fences_balanced(sc.md), repr(sc.md.splitlines()[:3]))
    # 全场景整篇端到端渲染：document=场景自身（flow_status 调用处按名回查
    # 定义），不崩、无 token 残留
    for name, scs in SCENARIOS.items():
        for sc in scs:
            html = render_markdown(sc.md, PluginContext(document=sc.md))
            check(f"{name} 场景「{sc.title}」整篇渲染无 token 残留",
                  "MDPLUGIN" not in html)
    # 每个插件至少一个场景渲染出该插件的标志性 class（lesson/output 在帮助
    # 语境下无外部文件 → 占位降级，检查降级文案/字面旧行）
    scen_markers = {
        "gitbash": ("collapsible-code-block",),
        "wsl": ("collapsible-code-block",),
        "powershell": ("collapsible-code-block",),
        "tasklist": ("task-list-block",),
        "flowchart": ("flow-block",),
        "flowref": ("flow-ref",),
        "flow_status": ("flow-call-site",),
        "loop": ("loop-items",),
        "loopref": ("loop-items",),
        "lesson": ("lesson-block", "LESSON"),
        "output": ("output-block",),
        "output_show": ("output-block",),
        "inout": ("inout-block",),
        "action": ("action-result-block",),
        # 帮助场景里 HTML 不存在 → 降级「尚未生成」占位，archify-block 两态恒在
        "archify": ("archify-block",),
        "web": ("web-block",),
    }
    for name, scs in SCENARIOS.items():
        rendered = [render_markdown(sc.md, PluginContext(document=sc.md))
                    for sc in scs]
        check(f"{name} 至少一个场景渲染出 {scen_markers[name][0]}",
              any(any(mk in h for mk in scen_markers[name]) for h in rendered))
    # flowchart 场景覆盖用户点名的四类：定义 / tasklist 调用 / 正文直接引用 / 查看状态
    fc_titles = [sc.title for sc in scenarios_for("flowchart")]
    check("flowchart 场景覆盖「定义」", any("定义" in t for t in fc_titles))
    check("flowchart 场景覆盖「tasklist 调用」",
          any("tasklist" in t or "任务列表" in t for t in fc_titles))
    check("flowchart 场景覆盖「正文直接引用」",
          any("直接引用" in t or "正文" in t for t in fc_titles))
    check("flowchart 场景覆盖「查看状态」", any("状态" in t for t in fc_titles))
    # flowchart 模板的流水线语义（参数区 name/节点/依赖边都要真的解析出来）
    from core.md_plugins.flowchart_ai import chart_label, parse_flowchart_content
    from core.md_plugins.params import parse_info_rest
    flow_tpl = template_for("flowchart")
    flow_head = flow_tpl.fence.split("\n", 1)[0]
    head_params, head_raw = parse_info_rest(flow_head[len("```flowchart"):])
    flow_name = str(head_params.get("name") or head_raw or "")
    flow_body = flow_tpl.fence.split("\n", 1)[1].rsplit("\n", 1)[0]
    flow_chart = parse_flowchart_content(flow_body, name=flow_name)
    check("flowchart 模板参数区 name 被解析", flow_chart.name == flow_name,
          f"{flow_chart.name!r} != {flow_name!r}")
    check("flowchart 模板名走 chart_label", chart_label(flow_chart) == flow_name,
          chart_label(flow_chart))
    check("flowchart 模板解析出 2 个普通节点",
          [n.id for n in flow_chart.nodes] == ["build", "test"]
          and all(n.is_local is False for n in flow_chart.nodes),
          f"{[(n.id, n.is_local) for n in flow_chart.nodes]}")
    check("flowchart 模板节点正文进 description",
          flow_chart.nodes[0].description == "构建项目",
          flow_chart.nodes[0].description)
    check("flowchart 模板依赖边 build --> test",
          [n.id for n in flow_chart.ordered()] == ["build", "test"],
          f"{[n.id for n in flow_chart.ordered()]}")
    check("flowchart 模板无可跳过节点",
          all(n.status not in ("ai_done", "done") for n in flow_chart.nodes))

    # 5. render_markdown 端到端
    md_all = (
        "# 标题\n\n"
        "```wsl\npwd\n```\n\n"
        "```tasklist { name: \"任务列表\" }\n- [ ] 任务一\n```\n\n"
        "```python\nprint('x')\n```\n\n"
        "正文段落\n"
    )
    e2e_ctx = PluginContext(project_path=os.path.abspath("."), code_blocks=[])
    e2e_html = render_markdown(md_all, e2e_ctx)
    check("端到端：exec 块嵌入", "collapsible-code-block" in e2e_html)
    check("端到端：tasklist 块嵌入", "task-list-block" in e2e_html)
    check("端到端：普通 python 代码块保留", "language-python" in e2e_html)
    check("端到端：普通正文保留", "正文段落" in e2e_html)
    check("端到端：无 MDPLUGIN 残留", "MDPLUGIN" not in e2e_html)
    check("端到端：code_blocks 登记合法",
          len(e2e_ctx.code_blocks) == 1 and e2e_ctx.code_blocks[0]["terminal"] == "wsl")
    check("端到端：标题 h1 保留", "<h1" in e2e_html)

    # 5.5 嵌套围栏（外层用更多反引号 —— 标准 Markdown 嵌套语法）
    tick = "`"
    f3, f4 = tick * 3, tick * 4
    # 外层 f4 围栏内嵌 f3 围栏：外层 body 完整包含内层，不提前截断
    nested = f4 + "lesson\nouter\n" + f3 + "action\ninner\n" + f3 + "\n" + f4 + "\n"
    n_prose, n_tokens = extract_plugin_fences(nested, PluginContext())
    check("嵌套：外层 f4 完整切分，prose 无残留围栏",
          "```" not in n_prose and len(n_tokens) == 1,
          f"prose={n_prose!r}, tokens={len(n_tokens)}")
    # 容器递归渲染：f4 tasklist 正文内嵌 f3 action → 内层被渲染成折叠块
    nested_task = (
        f4 + 'tasklist { name: "清单" }\n- [ ] 任务一\n\n'
        "  " + f3 + "action\n  ✅ 成功\n  细节\n  " + f3 + "\n" + f4 + "\n"
    )
    nested_ctx = PluginContext(project_path=os.path.abspath("."), code_blocks=[])
    nested_html = render_markdown(nested_task, nested_ctx)
    check("嵌套：tasklist 正文内嵌 action 递归渲染",
          "task-list-block" in nested_html and "action-result-block" in nested_html
          and "MDPLUGIN" not in nested_html,
          f"task={('task-list-block' in nested_html)}, action={('action-result-block' in nested_html)}")
    # lesson 加载的外部 .md 内容里嵌套 action 也递归渲染（用临时 lesson 目录）
    import tempfile
    lesson_dir = tempfile.mkdtemp(prefix="wb_lesson_nest_")
    foo_md = os.path.join(lesson_dir, "nest_foo.md")
    with open(foo_md, "w", encoding="utf-8") as f:
        f.write("# 经验\n\n" + f3 + "action\n✅ 修好\n说明\n" + f3 + "\n")
    lesson_html = render_markdown(
        f3 + 'lesson { name: "nest_foo" }\n' + f3 + "\n",
        PluginContext(project_path=os.path.abspath("."), lesson_path=lesson_dir),
    )
    check("嵌套：lesson 加载内容内嵌 action 递归渲染",
          "lesson-block" in lesson_html and "action-result-block" in lesson_html
          and "MDPLUGIN" not in lesson_html)

    # 5.6 真实载体形态：f4 ```tasklist 装 f3 ```flow_status（@FLOW 调用处状态清单）
    # 这层是「状态下沉到调用处」的落地产物——载体反引号必须严格多于清单块，
    # 否则载体被内层提前截断（见 CLAUDE.md #12 的反引号方向约束）。
    carrier = (
        f4 + 'tasklist { name: "清单" }\n- [ ] 任务甲\n  @FLOW 适配测试流程\n\n'
        "  " + f3 + 'flow_status { name: "适配测试流程", task: "任务甲" }\n'
        "  - [ ] 适配补全\n  - [ ] 修复文档\n"
        "  " + f3 + "\n" + f4 + "\n"
    )
    c_prose, c_tokens = extract_plugin_fences(carrier, PluginContext())
    check("载体嵌套：只提取外层 1 个 token（外层未被内层截断）",
          len(c_tokens) == 1, f"got {len(c_tokens)}, prose={c_prose!r}")
    # 逐字完整：core.md_plugins.task_list 视角下载体正文**原样含**内层清单块
    from core.md_plugins.task_list import extract_tasklist_fences as _etf
    c_spans = _etf(carrier)
    check("载体嵌套：tasklist 命中真闭合行", len(c_spans) == 1, f"got {len(c_spans)}")
    if c_spans:
        _o, _c = c_spans[0]
        c_body = "\n".join(carrier.splitlines()[_o + 1: _c])
        check("载体嵌套：载体正文逐字含内层 flow_status 块",
              (f3 + 'flow_status { name: "适配测试流程", task: "任务甲" }') in c_body
              and c_body.count(f3) == 2,
              f"body={c_body!r}")
    c_ctx = PluginContext(
        project_path=os.path.abspath("."), code_blocks=[], document=carrier)
    c_html = render_markdown(carrier, c_ctx)
    check("载体嵌套：内层清单递归渲染成 flow-call-site",
          "task-list-block" in c_html and "flow-call-site" in c_html
          and "MDPLUGIN" not in c_html,
          f"task={('task-list-block' in c_html)}, call={('flow-call-site' in c_html)}")

    # 5.6b 行锚定（用户报「// 也导致被截断」的根因修复）：开行与闭行都锚定行首，
    # 闭行必须是「裸的、等长的、整行只有反引号」——正文行**中间**出现的 ```
    # （常在 // 注释里）不再是闭行，行中的 ```word 也不再是开行。
    mid_ctx = PluginContext()
    case_e = f3 + "gitbash\ncd x // 见" + f3 + "备注\ncd y\n" + f3
    _, e_tokens = extract_plugin_fences(case_e, mid_ctx)
    check("行锚定：行中 ```（// 注释）不截断围栏（案例 E 完整提取）",
          len(e_tokens) == 1 and "cd y" in e_tokens[0][1],
          f"tokens={len(e_tokens)}")
    e_spans: list = []
    extract_plugin_fences(case_e, mid_ctx, token_spans=e_spans)
    check("行锚定：token_spans 覆盖案例 E 全文（就地编辑不挂错索引）",
          len(e_spans) == 1 and case_e[e_spans[0][0]:e_spans[0][1]] == case_e)
    mid_open = "前言 run" + f3 + "gitbash 不算开行\n\n" + f3 + "wsl\nls\n" + f3
    _, m_tokens = extract_plugin_fences(mid_open, mid_ctx)
    check("行锚定：行中伪开行（run```gitbash）不识别",
          len(m_tokens) == 1 and "ls" in m_tokens[0][1], f"tokens={len(m_tokens)}")
    # 更长反引号串不被拆成「N + 尾巴」误判闭合：f4 围栏内的 f5 行不是闭行
    five = tick * 5
    longrun = f4 + "tasklist { name: \"外层\" }\n- [ ] 外任务\n" + five + "\n说明\n" + f4
    _, l_tokens = extract_plugin_fences(longrun, mid_ctx)
    check("行锚定：f5 行不拆成 4+1 误判 f4 的闭合",
          len(l_tokens) == 1 and "说明" in l_tokens[0][1], f"tokens={len(l_tokens)}")
    _, empty_tokens = extract_plugin_fences(
        f3 + 'flowref { name: "空" }\n' + f3, mid_ctx)
    check("行锚定：空正文围栏仍提取", len(empty_tokens) == 1, f"{len(empty_tokens)}")
    unclosed = f3 + "wsl\nls -la"
    u_prose, u_tokens = extract_plugin_fences(unclosed, mid_ctx)
    check("行锚定：未闭合围栏原样保留（不产 token 不吞文本）",
          len(u_tokens) == 0 and u_prose == unclosed)
    _, crlf_tokens = extract_plugin_fences(f3 + "wsl\r\nls\r\n" + f3, mid_ctx)
    check("行锚定：CRLF 文档照常提取", len(crlf_tokens) == 1, f"{len(crlf_tokens)}")

    # 5.6c tasklist 标题：只认 { name: "标题" } 参数区（正文须纯任务内容）。
    # 旧「正文首非空行 = 标题」与裸名 info string 均已废弃——报红错误块，
    # 避免首个任务被吞成标题（用户报过冲突）。
    from core.md_plugins.task_list import (
        parse_tasklist_content as _ptc, tasklist_head_title as _tht,
    )
    check("tasklist 标题：参数区 name", _tht(f3 + 'tasklist { name: "修复清单" }') == "修复清单")
    check("tasklist 标题：裸名 info string 拒绝（返回空）",
          _tht(f3 + "tasklist 旧式标题") == "")
    check("tasklist 标题：裸围栏无参", _tht(f3 + "tasklist") == "")
    check("tasklist 标题：伪名拒绝（tasklistfoo）", _tht(f3 + "tasklistfoo") == "")
    _h, _ts = _ptc("- [ ] 第一个任务\n- [ ] 第二个", "新标题")
    check("tasklist 标题：参数区名下首个任务不被吞成标题",
          _h == "新标题" and len(_ts) == 2 and _ts[0].title == "第一个任务",
          f"head={_h!r}, n={len(_ts)}")
    try:
        _ptc("legacy标题\n- [ ] 任务A")
        check("tasklist 标题：legacy 正文首行标题拒绝（ValueError）", False, "未抛异常")
    except ValueError as exc:
        check("tasklist 标题：legacy 正文首行标题拒绝（ValueError）",
              "name" in str(exc), str(exc))
    tl_new_html = render_markdown(
        f4 + 'tasklist { name: "功能任务" }\n- [ ] 任务一\n- [ ] 任务二\n' + f4,
        PluginContext(project_path=os.path.abspath("."), code_blocks=[]))
    check("tasklist 标题：新格式端到端渲染（两条任务都在）",
          "task-list-block" in tl_new_html and "任务一" in tl_new_html
          and "任务二" in tl_new_html and "MDPLUGIN" not in tl_new_html)
    tl_old_html = render_markdown(
        f3 + "tasklist\nlegacy题\n- [ ] 任务甲\n" + f3,
        PluginContext(project_path=os.path.abspath("."), code_blocks=[]))
    check("tasklist 标题：legacy 裸围栏正文首行标题报红错误块",
          "plugin-syntax-error" in tl_old_html
          and "task-list-block" not in tl_old_html,
          tl_old_html[:80])

    # 5.7 参数区（core/md_plugins/params.py）：类型归一/引号感知/宽容降级/往返
    from core.md_plugins import format_fence_info, format_params, parse_params
    p_types = parse_params(
        'name: "发布流程", direction: TD, show_title: false, tags: ["a", "b"], num: "123"')
    check("参数区：str/bool/list 类型归一",
          p_types == {"name": "发布流程", "direction": "TD", "show_title": False,
                      "tags": ["a", "b"], "num": "123"}, f"{p_types}")
    check("参数区：不做数字强转（\"123\" 保持字符串）", isinstance(p_types["num"], str))
    try:
        parse_params('name: "x", 坏键!: 1, ok: true')
        check("参数区：坏键拒绝（ValueError）", False, "未抛异常")
    except ValueError as exc:
        check("参数区：坏键拒绝（ValueError）", "坏键!" in str(exc), str(exc))
    try:
        parse_params('name: "x", 无冒号项')
        check("参数区：缺冒号项拒绝（ValueError）", False, "未抛异常")
    except ValueError as exc:
        check("参数区：缺冒号项拒绝（ValueError）", "无冒号项" in str(exc), str(exc))
    p_quote = parse_params('a: "x, y", b: z')
    check("参数区：引号内逗号不分隔", p_quote == {"a": "x, y", "b": "z"}, f"{p_quote}")
    rt = {"name": "发布 流程", "task": "A,B", "flag": True, "paths": ["p1", "p2"], "empty": ""}
    check("参数区：format → parse 往返不变", parse_params(format_params(rt)) == rt,
          f"{format_params(rt)!r}")
    check("format_fence_info：空参 = 裸名", format_fence_info("flowref", {}) == "flowref")
    check("format_fence_info：带参拼参数区（最小引号，无空格值裸写）",
          format_fence_info("flow_status", {"name": "X"}) == "flow_status { name: X }")
    check("parse_info_rest：参数区 → (dict, 空 raw)",
          parse_info_rest(' { name: "X" } ') == ({"name": "X"}, ""))
    try:
        parse_info_rest(" 旧裸参数 ")
        check("parse_info_rest：旧裸参数拒绝（ValueError）", False, "未抛异常")
    except ValueError as exc:
        check("parse_info_rest：旧裸参数拒绝（ValueError）",
              "不支持旧裸参数语法" in str(exc), str(exc))

    # 5.8 exec 参数区 output：产出声明唯一入口；正文 OUT: 行属旧格式 → 红错误块
    exec_ctx = PluginContext(project_path=os.path.abspath("."), code_blocks=[])
    exec_fence = (
        '```wsl { output: [".worknode/results/a.md", ".worknode/results/b.md"] }\n'
        "echo hi\n"
        "```"
    )
    exec_html = render_markdown(exec_fence, exec_ctx)
    check("exec：参数区 output 接受 list（恰好 2 个输出块）",
          exec_html.count('class="output-block"') == 2
          and exec_ctx.code_blocks[0]["code"].strip() == "echo hi",
          f"{exec_html.count(chr(34) + 'output-block' + chr(34))}")
    out_legacy_ctx = PluginContext(project_path=os.path.abspath("."), code_blocks=[])
    out_legacy_html = render_markdown(
        '```wsl\n\necho hi\nOUT: .worknode/results/b.md\n```', out_legacy_ctx)
    check("exec：正文 OUT: 旧行报红错误块（不再解析）",
          "plugin-syntax-error" in out_legacy_html
          and out_legacy_ctx.code_blocks == [],
          out_legacy_html[:80])

    # 5.9 lesson 参数区：name + param 替换 {{project}}（双级占位先双后单）
    lp_dir = tempfile.mkdtemp(prefix="wb_lesson_params_")
    with open(os.path.join(lp_dir, "params_foo.md"), "w", encoding="utf-8") as f:
        f.write("双括号 {{project}} 单括号 {project}\n")
    lesson_html = render_markdown(
        '```lesson { name: "params_foo", param: "鸿蒙" }\n```',
        PluginContext(project_path=os.path.abspath("."), lesson_path=lp_dir),
    )
    check("lesson：参数区 name/param 生效（双级占位替换）",
          "双括号 鸿蒙" in lesson_html and "单括号 鸿蒙" in lesson_html,
          lesson_html[:120])
    check("lesson：占位符无残留",
          "{{project}}" not in lesson_html and "{project}" not in lesson_html)
    lesson_legacy = render_markdown(
        "```lesson\nlegacy_foo(k=v)\n```",
        PluginContext(project_path=os.path.abspath("."), lesson_path=lp_dir),
    )
    check("lesson：正文 name(k=v) 旧式报红错误块（只认 { name: }）",
          "plugin-syntax-error" in lesson_legacy and "lesson-block" not in lesson_legacy,
          lesson_legacy[:80])

    # 5.10 output 三形态标题（参数区默认带题 / false 无题 / 裸围栏无题）+ output_show 恒带题
    def _out_html(fence: str) -> str:
        return render_markdown(
            fence, PluginContext(project_path=os.path.abspath("."), code_blocks=[]))

    h_titled = _out_html('```output { path: "docs/x.md" }\n```')
    check("output：参数区默认带题", "📄 输出: x.md" in h_titled, h_titled[:120])
    h_notitle = _out_html('```output { path: "docs/x.md", show_title: false }\n```')
    check("output：show_title false 无题", "📄 输出:" not in h_notitle and "📄 x.md" in h_notitle,
          h_notitle[:120])
    h_bare = _out_html("```output\ndocs/x.md\n```")
    check("output：裸正文路径报红错误块（路径只认 { path: }）",
          "plugin-syntax-error" in h_bare and "output-block" not in h_bare,
          h_bare[:80])
    h_show = _out_html('```output_show { path: "docs/x.md", show_title: false }\n```')
    check("output_show：force_show_title 压过 false", "📄 输出: x.md" in h_show, h_show[:120])

    # 5.11 flowchart 参数区：direction 生效 / 旧裸名拒绝 / 正文 graph 行覆盖
    from core.md_plugins.flowchart_ai import find_flowchart_by_name
    dir_doc = (
        '```flowchart { name: "d1", direction: "LR" }\n[ ] a: 内容\n[ ] b: 内容\na --> b\n```\n'
        "```flowchart_ai 裸名\n[ ] a: 内容\n```\n"
    )
    c_d1 = find_flowchart_by_name(dir_doc, "d1")
    check("flowchart：新格式定义按名定位 + 参数区 direction",
          c_d1 is not None and c_d1.direction == "LR",
          f"{c_d1.direction if c_d1 else '未命中'}")
    check("flowchart：旧裸名围栏不再按名命中（只认 { name: }）",
          find_flowchart_by_name(dir_doc, "裸名") is None)
    c_body_wins = parse_flowchart_content("graph TD\n[ ] a: x\n", name="d2", direction="LR")
    check("flowchart：正文 graph 行覆盖参数区方向", c_body_wins.direction == "TD")
    check("flowchart：无方向声明默认 TD",
          parse_flowchart_content("[ ] a: x\n", name="d3").direction == "TD")

    # 5.12 flow_status 参数区归属（{ name: "X", task: "T" } 唯一格式）
    fs_doc = (
        '```flowchart { name: "适配流程" }\n'
        "[ ] build: 构建\n[ ] test: 测试\nbuild --> test\n```\n"
        "正文段落\n\n"
        '```flow_status { name: "适配流程", task: "任务甲" }\n- [▶] build\n```\n'
    )
    fs_html = render_markdown(
        fs_doc, PluginContext(project_path=os.path.abspath("."), code_blocks=[], document=fs_doc))
    check("flow_status：参数区归属渲染调用处块（name+task 双属性）",
          "flow-call-site" in fs_html and 'data-flow-name="适配流程"' in fs_html
          and 'data-flow-task="任务甲"' in fs_html, fs_html[:160])
    check("flow_status：清单状态行渲染（build 进行中）",
          'flow-status-item flow-status-in_progress' in fs_html
          and 'data-node-id="build"' in fs_html, fs_html[:160])
    check("flowchart 定义块：被 flowref 引用时不出现「还没有引用」提示",
          "还没有地方引用" not in fs_html)
    unref_doc = '```flowchart { name: "孤流程" }\n[ ] a: x\n```\n'
    unref_html = render_markdown(
        unref_doc,
        PluginContext(project_path=os.path.abspath("."), code_blocks=[], document=unref_doc))
    check("flowchart 定义块：无引用时给 flowref 用法提示",
          "还没有地方引用" in unref_html and "flowref" in unref_html)

    # 5.13 flowref：散文 chip + 任务卡片内剥离 + task_list 双类站点 API
    fr_doc = (
        "引言\n\n"
        '```flowref { name: "发布流程" }\n```\n\n'
        "````tasklist { name: \"清单\" }\n- [ ] 任务甲\n"
        '  ```flowref { name: "适配流程", task: "任务甲" }\n  ```\n'
        "````\n"
    )
    fr_html = render_markdown(
        fr_doc, PluginContext(project_path=os.path.abspath("."), code_blocks=[], document=fr_doc))
    check("flowref：散文位置渲染 chip（类 + data 属性）",
          "flow-block flow-ref" in fr_html and 'data-flow-name="发布流程"' in fr_html,
          fr_html[:200])
    check("flowref：chip 带 ▶ 执行按钮（task 缺省为空串）",
          "flow-run-btn" in fr_html and 'data-flow-task=""' in fr_html)
    check("flowref：任务卡片内剥离、按钮上卡片头（显式 task 透传）",
          'data-flow-name="适配流程"' in fr_html and 'data-flow-task="任务甲"' in fr_html
          and "```flowref" not in fr_html)
    empty_ref = render_markdown(
        "```flowref\n```", PluginContext(project_path=os.path.abspath("."), code_blocks=[]))
    check("flowref：缺 name 降级警告块", "flow-ref-empty" in empty_ref, empty_ref[:120])
    # 私有提示词：围栏正文非空 → 渲染成块内 📝 注记行；空正文不出现该行
    priv_ref = render_markdown(
        '```flowref { name: "发布流程" }\n只跑 List 组件\n别动主题样式\n```\n',
        PluginContext(project_path=os.path.abspath("."), code_blocks=[]))
    check("flowref：私有提示词渲染 📝 注记（正文逐行保留）",
          'class="flow-ref-note"' in priv_ref and "📝 只跑 List 组件" in priv_ref
          and "别动主题样式" in priv_ref, priv_ref[:200])
    check("flowref：无私有提示词的 chip 不出现注记行",
          "flow-ref-note" not in fr_html, fr_html[:200])

    from core.md_plugins.task_list import (
        document_flow_refs,
        find_task_flow_ref,
        strip_task_flow_refs,
    )
    refs = document_flow_refs(fr_doc)
    check("task_list：document_flow_refs 收 flowref 站点（文档序）",
          refs == [("发布流程", ""), ("适配流程", "任务甲")], f"{refs}")
    legacy_refs_doc = "正文\n@FLOW 旧名\n"
    check("task_list：document_flow_refs 也收 @FLOW 行",
          document_flow_refs(legacy_refs_doc) == [("旧名", "")],
          f"{document_flow_refs(legacy_refs_doc)}")
    check("task_list：find_task_flow_ref 显式 task 透传",
          find_task_flow_ref('```flowref { name: "X", task: "T" }\n```') == ("X", "T"))
    check("task_list：find_task_flow_ref 回落 @FLOW 行（无显式标题）",
          find_task_flow_ref("正文\n@FLOW 旧名\n") == ("旧名", ""))
    stripped_refs = strip_task_flow_refs(
        '前\n```flowref { name: "X" }\n```\n中\n@FLOW Y\n尾\n')
    check("task_list：strip_task_flow_refs 双类剥离保行尾",
          stripped_refs == "前\n中\n尾\n", repr(stripped_refs))

    # 5.14 archify 交互图引用：严格参数区（path 必填/正文须空）+ 存在/缺失两态
    from core.md_plugins.builtins import build_archify_html

    def _arch_html(fence: str) -> str:
        return render_markdown(
            fence, PluginContext(project_path=os.path.abspath("."), code_blocks=[]))

    a_no_path = _arch_html("```archify\n```")
    check("archify：缺 path 报红错误块（不渲染卡片）",
          "plugin-syntax-error" in a_no_path and "archify-block" not in a_no_path
          and "缺少 path" in a_no_path, a_no_path[:80])
    a_body = _arch_html('```archify { path: "x.html" }\n正文残留\n```')
    check("archify：正文非空报红错误块（路径只认参数区）",
          "plugin-syntax-error" in a_body and "正文应留空" in a_body, a_body[:80])
    a_exists = _arch_html('```archify { path: "tests/test_markdown_full.py", title: "架构图" }\n```')
    check("archify：文件存在 → 图内嵌 iframe + 弹出按钮带绝对路径 data-archify-path",
          "archify-block" in a_exists and "archify-btn" in a_exists
          and "disabled" not in a_exists.split("archify-btn", 1)[1][:80]
          and 'data-archify-path=' in a_exists
          and "架构图" in a_exists, a_exists[:120])
    _arch_esc = os.path.abspath(
        "tests/test_markdown_full.py").replace("\\", "/")
    check("archify：内嵌 iframe src=file:/// 绝对 URL + 可拖高 wrap",
          'class="archify-frame-wrap"' in a_exists
          and 'iframe class="archify-frame"' in a_exists
          and f'src="file:///{_arch_esc}"' in a_exists, a_exists[:200])
    a_missing = _arch_html('```archify { path: ".worknode/diagrams/不存在的图.html" }\n```')
    check("archify：文件缺失 → 「尚未生成」占位 + 禁用按钮，无 iframe（非红错误）",
          "archify-block" in a_missing and "尚未生成" in a_missing
          and "archify-note" in a_missing and "disabled" in a_missing
          and "archify-frame" not in a_missing
          and "plugin-syntax-error" not in a_missing, a_missing[:120])
    check("archify：缺省标题回落「🖼 交互图」",
          "🖼 交互图" in a_missing and "架构图" not in a_missing)
    a_direct = build_archify_html(
        os.path.join(os.path.abspath("."), "tests", "test_markdown_full.py"),
        project_path=os.path.abspath("."),
        title="直调",
    )
    check("archify：build_archify_html 直调存在态（onArchifyOpenClick 接线在按钮上）",
          'onclick="event.stopPropagation(); onArchifyOpenClick(this)"' in a_direct,
          a_direct[:120])

    # 6. 源码断言：markdown_preview 已接线
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    mp_path = os.path.join(repo_root, "ui", "widgets", "markdown_preview.py")
    src = open(mp_path, encoding="utf-8").read()
    check("_markdown_to_html 首步调用 extract_plugin_fences",
          "extract_plugin_fences(" in src)
    check("_markdown_to_html 末段调用 restore_plugin_tokens",
          "restore_plugin_tokens(html, plugin_tokens)" in src)
    check("import 引入 PluginContext", "from core.md_plugins import PluginContext" in src)
    check("_add_execute_buttons 已删除", "_add_execute_buttons" not in src)
    check("_CODE_BLOCK_RE 已删除", "_CODE_BLOCK_RE" not in src)
    check("_OUT_LINE_RE 已删除", "_OUT_LINE_RE" not in src)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
