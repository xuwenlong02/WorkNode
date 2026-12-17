"""围栏插件模板 — 「添加插件」右键菜单的插入素材。

纯数据模块（零 Qt / WebEngine），只描述「一个插件长什么样」，不负责插入。
插入由 `ui/components/schedule_editor.py:insert_plugin_template` 完成。

每个模板的 ``fence`` 都是**可直接落进 markdown 的完整围栏文本**（含开合反引号、
末尾不带换行）。插进任务正文后即可被 ``core.md_plugins`` 正常渲染。

约定：
- ``name`` 必须与 ``core.md_plugins`` 注册表里的规范名一致；``aliases`` 覆盖其余
  已注册的 info string（终端别名等），供「按已注册名反查模板」用——二者构成
  **双向漂移守卫**：注册表新增插件而没配模板，或模板写了不存在的插件名，
  ``scripts_verify_md_plugins.py`` 都会报出来。
- ``anchor`` 是插进去后**默认选中**的占位文本（用户可直接覆写）；空串表示不选中。
- 嵌套围栏（flowchart_ai 里的本地命令、tasklist 任务正文等）外层一律用**更多**
  反引号（4 个），否则内层围栏会被当成外层围栏的结束——见 docs/Markdown围栏插件系统.md §3.1。
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PluginTemplate:
    """一个可直接插入任务正文的插件模板。

    Attributes:
        name: 规范 info string（如 ``wsl`` / ``tasklist``），须已在注册表里。
        aliases: 该插件注册表里的其余 info string。
        summary: 一句话说明（插入对话框左列展示）。
        menu_description: 右键菜单中名称下方的简短功能说明。
        fence: 完整围栏文本（含开合反引号）。
        anchor: 插入后默认选中的占位文本；空串表示不选中。
        usage: 多行用法说明（参数 / 兼容旧形式 / 渲染效果）——
            「插件使用帮助」对话框与右键子菜单 tooltip 的内容源，
            写法示例本身不重复（就在 ``fence`` 里）。
    """

    name: str
    summary: str
    fence: str
    aliases: tuple[str, ...] = ()
    anchor: str = ""
    usage: str = ""
    menu_description: str = ""


TEMPLATES: list[PluginTemplate] = [
    PluginTemplate(
        name="loop",
        menu_description="按队列或列表批量执行任务",
        summary="循环容器：队列 / 栈 / 列表，按并发数逐项执行流程、技能或任务",
        fence=(
            '````loop { name: "仓库巡检", container: "queue", concurrency: 1 }\n'
            '## 容器\n- E:/repos/repo-a\n- E:/repos/repo-b\n'
            '## 提示词\n对 {{item}} 进行分析，只修改必要文件，保留兼容性。\n'
            '## 执行\n检查代码中的崩溃风险，说明依据并运行相关测试，最后给出结论。\n````'
        ),
        usage=(
            "添加 loop 或右键「可视化编排循环」进入画布：左侧配置容器、提示词和并发数，右侧拖动节点与调整连线，编排每个元素的执行步骤。"
            "保存仍写回 loop 围栏；执行图存入 ## 执行，已有任务列表、命令和流程引用保留在节点正文中，可切换源码。"
            "右键「插件设置」可直接填写循环队列、容器、并发数与提示词；「设置提示词」直接聚焦目标输入框，无需打开画布或手写章节。"
            "正文分为 ## 容器、## 提示词、## 执行；容器每行 - 元素。"
            "container=queue/stack/list，concurrency 默认1，上限为元素数。"
            "渲染区可直接修改并发数并写回配置；运行中调高会补充任务，调低等待已有任务完成后按新上限调度，不取消正在执行的任务。"
            "执行区支持 ### 子任务、flowref {name: 流程名} 引用及内嵌流程，按出现顺序执行；技能要求写入任务正文。"
            "支持 {{item}}、{{index}}、{{total}}。每项独立会话，结果在进度窗口及 .worknode/loop_runs 保存。"
            "渲染时每项独立折叠：标题显示状态、进度和状态选择器，展开即为原插件任务内容与本项结论。"
            "标题还显示上次完成时间，重跑期间保留，整项完成后更新；旧记录无时间时显示暂无记录。"
            "可同时展开多项；标题的「重新执行此项」从最近兼容记录重跑这一项，保留其他项结果。"
            "尚无记录时先执行循环；运行中也可将多项重新加入队列，始终遵守 loop 的并发数。"
            "队列/列表重跑项排到末尾，栈重跑项优先；同一项重复点击合并。正在执行的项等当前步骤结束后从头排队。"
        ),
    ),
    PluginTemplate(
        name="loopref",
        menu_description="按列表循环执行预定义工作流",
        summary="按列表逐项执行单次或循环工作流，可单独设置并发数和补充目标",
        fence='```loopref { name: "仓库巡检", id: "巡检一" }\n```',
        anchor="仓库巡检",
        usage=(
            'name 指向 AI 配置中的预定义工作流。id 区分不同调用，运行进度各自独立。自动插入时生成唯一 id。\n'
            '引用单次工作流时必须填写处理列表，例如 items: ["E:/repos/a", "E:/repos/b"]。引用循环工作流时留空沿用模板列表。\n'
            '可选参数 container: queue/stack/list、concurrency: 2 设置本次处理顺序与并发数。\n'
            '正文是本次补充目标，追加到模板提示词。模板节点在预览和执行时按最新配置解析；已有进度须通过定义兼容性校验才可继续。\n'
            '循环工作流的“复制调用”会生成 loopref。要批量运行单次工作流，可插入 loopref，从列表选择工作流并填写处理列表。'
        ),
    ),
    PluginTemplate(
        name="gitbash",
        menu_description="在 Git Bash 中执行命令",
        aliases=("git_bash", "bash"),
        summary="在 GitBash 终端执行的命令（带 ▶ 执行按钮）",
        fence="```gitbash\nnpm run build\n```",
        anchor="npm run build",
        usage=(
            "参数（写在插件名后的 {...} 内）：output: \"输出文件路径\"——可选，"
            "也可给列表 [\"a.log\", \"b.log\"]。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "渲染：可折叠命令块 + ▶ 执行按钮（预览内部一次性执行，输出落 .worknode/output/）。"
        ),
    ),
    PluginTemplate(
        name="wsl",
        menu_description="在 WSL 中执行 Linux 命令",
        summary="在 WSL 终端执行的命令（带 ▶ 执行按钮）",
        fence="```wsl\nls -la\n```",
        anchor="ls -la",
        usage=(
            "参数（写在插件名后的 {...} 内）：output: \"输出文件路径\"——可选，"
            "也可给列表 [\"a.log\", \"b.log\"]。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "渲染：可折叠命令块 + ▶ 执行按钮（在 WSL 里执行，输出落 .worknode/output/）。"
        ),
    ),
    PluginTemplate(
        name="powershell",
        menu_description="在 PowerShell 中执行命令",
        aliases=("ps", "pwsh"),
        summary="在 PowerShell 终端执行的命令（带 ▶ 执行按钮）",
        fence="```powershell\nGet-ChildItem\n```",
        anchor="Get-ChildItem",
        usage=(
            "参数（写在插件名后的 {...} 内）：output: \"输出文件路径\"——可选，"
            "也可给列表 [\"a.log\", \"b.log\"]。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "渲染：可折叠命令块 + ▶ 执行按钮（在 PowerShell 里执行，输出落 .worknode/output/）。"
        ),
    ),
    PluginTemplate(
        name="web",
        menu_description="发送 HTTP/HTTPS 请求并解析响应",
        summary="网络请求（协议 / 地址 / 方法 / 解析配置写在参数区，正文是请求体；▶ 在预览里发送）",
        fence=(
            "```web { protocol: http, method: GET, address: \"192.168.1.100:8080/api/status\", format: json }\n"
            "```"
        ),
        anchor="192.168.1.100:8080/api/status",
        usage=(
            "参数都写在插件名后的 {...} 内；围栏正文是请求体，原样发送（点 ▶ 前可以在预览里直接改）。\n"
            "protocol：http / https，可省——地址带 http(s):// 时取地址里的，都不写按 http；"
            "mqtt / tcp / udp 等暂未实现。\n"
            "address（必填）：完整的 URL，或 IP:端口/路径。\n"
            "method：GET（默认）/ POST / PUT / PATCH / DELETE / HEAD / OPTIONS。\n"
            "headers：请求头列表，每项 \"名称: 值\"，如 [\"Content-Type: application/json\"]。\n"
            "解析配置：format = auto（默认，按 Content-Type 判断）/ json / csv / text；"
            "select = JSONPath，只显示命中的部分（如 $.data）；"
            "fields = 输出字段，每项 \"标签: JSONPath\"。\n"
            "输出版式：layout = table（默认，表格）/ list（逐条：一条记录一个条目，每个字段一行「标签: 值」，"
            "长内容不截断）/ custom（按 template 排）；template = 条目模板，每条记录照它输出一遍，"
            "用 {{标签}} 引用输出字段（多行写成列表）。\n"
            "内容多的时候：cell_width = 表格单元最宽多少列（默认 40，汉字算 2；0 = 不截断）；"
            "output = 项目内相对路径，把完整响应体另存成文件（结果里最多显示 6 万字符）。\n"
            "其他：timeout 超时秒数（默认 30）、verify（https 是否校验证书，默认 true）、"
            "redirects（是否跟随跳转，默认 true）、proxy（是否走系统代理，默认 false，局域网设备直连）、"
            "name（块标题里显示的名称）。\n"
            "渲染：可折叠请求块 + ▶ 发送按钮（在预览内部发送，只响应用户点击）。结果显示在块下方——"
            "状态行、响应头、按解析配置排版的响应体（接口报错时响应体原样显示，不按解析配置取值）；"
            "结果块上的 📋 复制输出全文；同时落 .worknode/output/exec_*_web.log"
            "（响应头里的令牌、口令会打码）。\n"
            "调试：右键已有的 web 块 →「插件设置」（或「添加插件」对话框）里有「🧪 测试请求」——按当前"
            "参数真发一次，状态行和完整输出显示在结果页（可勾「原始响应」看未解析的全文），不会保存、不会插入围栏；"
            "接口报错时响应体原样显示，认证被拒还会写明这次请求的认证头写法；地址写 https:// 时「协议」自动跟着走。"
        ),
    ),
    PluginTemplate(
        name="tasklist",
        menu_description="管理任务清单、状态和执行结果",
        summary="交互式任务列表（参数区 name = 标题；状态下拉框直选，可写回文件；小括号 = 本地执行不交给 AI）",
        fence=(
            "```tasklist { name: \"任务列表\" }\n"
            "- [ ] 第一个任务\n"
            "- [ ] 第二个任务\n"
            "- ( ) 本地执行任务（小括号=宿主直接跑，整条不交给 AI）\n"
            "```"
        ),
        anchor="第一个任务",
        usage=(
            "添加对话框：右键选择 tasklist 后直接进入任务录入，不再显示插件选择栏；"
            "在固定输入框填写一项任务（支持多行），点击「增加任务」或按 Ctrl+Enter 加入下方预览，输入框随即清空并保持焦点。"
            "最后一项可不点增加，直接点击「插入任务列表」一并保存。源码与完整渲染预览默认收起，可勾选底部开关查看。\n"
            "点击预览中的任务可重新编辑，修改自动同步；「完成修改」返回新任务输入。"
            "「删除任务」删除当前选中项；「新任务」切回新建，未添加的输入会保留。\n"
            "预览中的任务支持右键上移、下移和删除，可在插入前调整执行顺序。\n"
            "渲染模式双击任务标题或正文，仅编辑当前任务：标题、正文与 AI 结论分开展示，"
            "不会显示回填注释标记或引用前缀；可切换预览。保存保留状态、类型与其他任务。"
            "编辑期间任务发生变化时拒绝覆盖，输入保留在窗口中；只读预览不提供编辑。\n"
            "参数：name = 列表标题（推荐写在 info string，不占正文首行——正文首行"
            "放任务也支持，未写标题时使用默认标题）。\n"
            "任务行五态：- [ ] 未解决 / - [▶] 进行中 / - [🤖] AI完成 / - [✓] 已完成 / - [!] 阻塞；"
            "小括号同款五态（- ( ) / - (▶) / …）= 本地执行任务：宿主直接跑正文命令围栏，整条不交给 AI。\n"
            "任务正文 = 列表项之后、下一项之前的任意 markdown（表格、命令围栏都行）；"
            "正文嵌命令围栏时本载体外层用 4 个反引号。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "（内容带勾选列表项即生效）。\n"
            "渲染：交互式任务列表——状态下拉框直选写回文件；本地任务带 💻 徽章与 ▶ 本地执行按钮。"
        ),
    ),
    PluginTemplate(
        name="flowchart",
        menu_description="定义任务节点与执行顺序",
        aliases=("flowchart_ai",),
        summary="AI 流水线定义（参数区 name = 引用名；节点五态，按 --> 推进；正文嵌命令围栏时外层用 4 反引号）",
        fence=(
            "```flowchart { name: \"流程名\" }\n"
            "graph TD\n"
            "[ ] build: 构建项目\n"
            "[ ] test: 跑测试\n"
            "build --> test\n"
            "```"
        ),
        anchor="流程名",
        usage=(
            "参数：name = 引用名（flowref / flow_status 按它找到这条流水线，可省）；"
            "direction = TD / LR（默认 TD）。\n"
            "语法：节点行「[状态] 节点名: 任务描述」（状态可省；中文节点名要带中括号）；"
            "推进次序只由 --> 边决定（A --> B --> C 可串链，-.-> / ==> 同义）；"
            "节点正文嵌命令围栏时本定义外层用 4 个反引号。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "渲染：定义折叠块（只读；▶ 与节点状态都在引用处，定义里没有）。"
        ),
    ),
    PluginTemplate(
        name="flowref",
        menu_description="引用并执行已定义的工作流",
        summary="引用一条流水线（替代 @FLOW；可写任意位置，卡片/此处挂 ▶ 执行流程按钮）",
        fence="```flowref { name: \"流程名\" }\n```",
        anchor="流程名",
        usage=(
            "位置：任意——tasklist 任务正文、普通段落、#### 章节都可以。\n"
            "参数：name = 引用的流水线名（必填）；task 可省——省略时归属所在任务（散文中 = 默认站点）。\n"
            "围栏正文（可选）= 私有提示词：执行时作为该调用处的「本次目标」，只归这个引用、"
            "同名流水线的其它引用不共享；正文里要放代码围栏时本围栏外层用 4 个反引号。\n"
            "执行时默认合并所属任务的普通正文、当前引用的私有提示词及输入框补充要求；其他插件围栏不作为共享正文。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "渲染：轻量引用块（私有提示词显示在块内）+ ▶ 执行流程；执行时 flow_status 状态清单自动物化在引用处。"
        ),
    ),
    PluginTemplate(
        name="flow_status",
        menu_description="查看工作流节点状态与进度",
        summary="调用处的节点状态清单（图 + 勾选清单都在这里，状态按 (name, task) 各自独立）",
        fence=(
            "```flow_status { name: \"流程名\", task: \"任务标题\" }\n"
            "- [ ] build\n"
            "- [ ] test\n"
            "```"
        ),
        anchor="流程名",
        usage=(
            "参数：name / task 组成二维键——同一条流水线被不同任务引用时，状态各自独立互不串扰。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "说明：点引用处的 ▶ 会自动生成本块（幂等），一般不用手写。\n"
            "渲染：节点图 + 状态清单（默认折叠）+ ▶ 执行流程；节点状态就存在这个块里、跟随每次调用。"
        ),
    ),
    PluginTemplate(
        name="lesson",
        menu_description="加载经验模板，支持传参和执行命令",
        summary="加载可传参的经验模板，内部命令可直接执行",
        fence="```lesson { name: \"经验名\" }\n```",
        anchor="经验名",
        usage=(
            "参数：name = 经验名，即经验库里「同名文件夹 / 同名 .md」的入口"
            "（如 sec-binary-check/sec-binary-check.md，平铺的同名 .md 仍可用）；param 替换 {{project}}，省略时使用当前项目目录。\n"
            "其他模板变量可使用同名参数，例如 package_name 替换 {{package_name}} 或 {package_name}。\n"
            "右键「插件设置」按模板变量出现顺序自动生成参数 1、参数 2……，重复变量只显示一次。\n"
            "内置变量：{{lesson_dir}} = 本经验所在的文件夹（放自己的配套脚本）；"
            "{{library_dir}} = 经验库根目录（放多个经验共用的脚本和材料）。\n"
            "经验文件可在开头的 YAML front matter 的 parameters 里声明参数："
            "choices 下拉框、multiline 多行输入、default 默认值、required 必填；未声明的变量是普通文本框。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "内部命令加 tag 参数（如 powershell { tag: \"编译\" }）可在标题栏快捷执行，无需展开。\n"
            "渲染：折叠块显示模板内容；执行结果显示在所在页面的 lesson 下方，保留停止和日志入口。"
        ),
    ),
    PluginTemplate(
        name="output",
        menu_description="展示指定文件的输出内容",
        summary="折叠展示输出文件内容（路径相对项目根；show_title: false 可去标题）",
        fence="```output { path: \".worknode/output/report.md\" }\n```",
        anchor=".worknode/output/report.md",
        usage=(
            "参数：path = 文件路径（相对项目根）；show_title 默认 true（带「输出: 文件名」标题行），"
            "false = 无题样式。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "渲染：文件内容可折叠块。"
        ),
    ),
    PluginTemplate(
        name="output_show",
        menu_description="展示带标题的文件输出",
        summary="手动显示某个输出文件（带标题；已合并进 output 的 show_title，注册名保留）",
        fence="```output_show { path: \".worknode/output/report.md\" }\n```",
        anchor=".worknode/output/report.md",
        usage=(
            "已并入 output 插件的 show_title 参数（show_title 默认 true 就是本插件的带标题样式）。\n"
            "注册名保留：继续有效，等价于 output 不写 show_title。\n"
            "渲染：带「输出: 文件名」标题的文件内容折叠块。"
        ),
    ),
    PluginTemplate(
        name="archify",
        menu_description="引用 archify 交互图",
        summary="引用 archify 生成的交互图 HTML（图内嵌文档正文，可弹出独立窗口）",
        fence="```archify { path: \".worknode/diagrams/architecture.html\", title: \"架构图\" }\n```",
        anchor=".worknode/diagrams/architecture.html",
        usage=(
            "参数：path = archify deliver 产出的 HTML 路径（相对项目根）；title 可选，"
            "卡片标题（默认「🖼 交互图」）。\n"
            "正文必须留空（路径只写在参数区，缺失或正文非空显示红色错误提示）。\n"
            "渲染：文件存在时图直接内嵌在文档正文（iframe 隔离自包含 HTML，"
            "交互可用，可拖动下缘调高度），「🖼 弹出」按钮另开独立窗口"
            "（大图 / 分屏对照）；尚未生成时显示占位提示与禁用按钮。\n"
            "图的生成链：IR 写 .worknode/diagrams/<名>.ir.json → "
            "node <skill>/bin/archify.mjs deliver → 同名 .html → 本围栏引用。"
        ),
    ),
    PluginTemplate(
        name="inout",
        menu_description="对照显示输入与输出",
        summary="IN/OUT 输入输出对照（首行标题 + IN:/OUT: 两段）",
        fence="```inout\n输入输出\nIN:\n输入内容\nOUT:\n输出内容\n```",
        anchor="输入内容",
        usage=(
            "写法：首行标题，之后 IN: / OUT: 两段（各段可多行）。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "渲染：IN / OUT 可折叠对照块。"
        ),
    ),
    PluginTemplate(
        name="action",
        menu_description="折叠展示操作结果与详情",
        summary="操作结果折叠块（首行摘要可带 ✅/❌ 前缀）",
        fence="```action\n✅ 操作摘要\n操作详情\n```",
        anchor="操作摘要",
        usage=(
            "写法：首行 = 操作摘要（可带 ✅/❌ 前缀），之后为操作详情（可多行）。\n"
            "仅支持新围栏参数语法；旧写法会显示红色错误提示。\n"
            "渲染：操作结果折叠块（首行摘要做标题）。"
        ),
    ),
]


def template_for(info: str) -> PluginTemplate | None:
    """按 info string（规范名或别名）取模板；没有返回 None。"""
    for tpl in TEMPLATES:
        if tpl.name == info or info in tpl.aliases:
            return tpl
    return None


def template_names() -> list[str]:
    """返回模板规范名列表（顺序与 TEMPLATES 一致）。"""
    return [tpl.name for tpl in TEMPLATES]


def template_fences() -> list[str]:
    """返回全部模板的围栏文本（供预览/冒烟解析用）。"""
    return [tpl.fence for tpl in TEMPLATES]
