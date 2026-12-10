"""围栏插件使用场景 — 「插件使用帮助」对话框的场景示例数据。

纯数据模块（零 Qt / WebEngine），与 ``templates.py`` 平级分工：``usage`` 讲
「参数与规则」（tooltip / 用法说明的内容源），本模块讲「**在什么场景下、怎么
一步步用**」——每个场景一份**自包含**的完整示例文档（``md``）：帮助对话框的
源码视图逐字展示、渲染视图整篇经 ``render_markdown`` 渲染（定义 + 引用都在
同一份文档里，渲染出来的就是真实效果）。

写场景文档的两条铁律：

- **自包含**：引用流水线的场景同文档里先给定义围栏；lesson/output 引用的
  外部文件在帮助渲染视图里不存在 → 渲染成占位提示（预期降级，不崩）。
- **嵌套围栏外层加反引号**：tasklist 任务正文里嵌围栏（flowref / flow_status /
  exec）时，外层载体用 **4 个反引号**、内层恒用 3 个（Markdown 语法限制，
  见 docs/Markdown围栏插件系统.md §3.1；点 ▶ 后宿主也会自动升级载体）。
"""

from __future__ import annotations

from dataclasses import dataclass

from .templates import template_for


@dataclass(frozen=True)
class PluginScenario:
    """一个使用场景的示例文档。

    Attributes:
        title: 场景标题（帮助下拉框条目，如「① 定义流水线」）。
        md: 自包含示例文档——源码视图逐字显示、渲染视图整篇渲染。
    """

    title: str
    md: str


# flowchart 系列场景共用的示例流水线定义（自包含：引用处场景都带上它）
_FLOW_DEF = (
    '```flowchart { name: "适配补全流程", direction: "LR" }\n'
    "[✓] 环境检查: 确认设备与依赖就绪\n"
    "[ ] 适配补全: 按清单修改代码\n"
    "[ ] 修复验证: 回归验证通过后结束\n"
    "环境检查 --> 适配补全 --> 修复验证\n"
    "```"
)


def _exec_scenarios(term: str, blurb: str) -> tuple[PluginScenario, ...]:
    """exec 家族（gitbash/wsl/powershell）三个场景——三终端写法同构，共用文案。"""
    return (
        PluginScenario(
            title="① 立即执行命令",
            md=(
                f"命令写进 {term} 围栏，{blurb}：\n"
                "\n"
                f"```{term}\n"
                "npm run build\n"
                "```\n"
                "\n"
                "渲染成可折叠命令块 + ▶ 执行按钮——点击**在预览内部一次性执行**"
                "（不占 Dock 终端、不残留 shell 状态）：结果块就地显示，输出"
                "归档 `.worknode/output/exec_*.log`。"
            ),
        ),
        PluginScenario(
            title="② 归档输出文件（output 参数）",
            md=(
                "参数区 `output` 指定输出文件（渲染块上带文件名，执行结果归档）：\n"
                "\n"
                f"```{term} {{ output: \"logs/build.log\" }}\n"
                "npm run build\n"
                "```\n"
                "\n"
                "- `output` 可给列表：`{ output: [\"logs/build.log\", \"logs/err.log\"] }`\n"
                "- 兼容旧形式：裸围栏 + 正文「OUT: 路径」行标注（两源可并存）：\n"
                "\n"
                f"```{term}\n"
                "npm run build\n"
                "OUT: logs/build.log\n"
                "```\n"
                "\n"
                "（OUT: 行只是标注，执行前会被剥掉、不发给 shell）"
            ),
        ),
        PluginScenario(
            title="③ 在本地执行任务里串命令",
            md=(
                "tasklist 的小括号任务（`- ( )`）正文里嵌命令围栏，卡片带"
                "「▶ 本地执行」按钮——按顺序**串行**跑完正文里的全部命令，"
                "整条任务不交给 AI：\n"
                "\n"
                "````tasklist\n"
                "📋 本地构建\n"
                "- ( ) 打包并验证\n"
                f"  ```{term}\n"
                "  npm run build\n"
                "  ```\n"
                f"  ```{term}\n"
                "  npm test\n"
                "  ```\n"
                "````\n"
                "\n"
                "要点：本地任务同款五态（`( )` → `(▶)` → `(✓)`）；任务正文嵌了"
                "围栏，外层 tasklist 要用 **4 个反引号**（点 ▶ 后宿主也会自动升级）。"
            ),
        ),
    )


SCENARIOS: dict[str, tuple[PluginScenario, ...]] = {
    "flowchart": (
        PluginScenario(
            title="① 定义流水线",
            md=(
                "流水线先用 flowchart 围栏**定义**：参数区 `name` = 引用名"
                "（flowref / flow_status 按名找到它）、`direction` = TD（上下，"
                "默认）/ LR（左右）。定义本身渲染成只读折叠块——▶ 与节点状态都在"
                "**引用处**，不在定义里。\n"
                "\n"
                + _FLOW_DEF
                + "\n"
                "\n"
                "写法要点：\n"
                "\n"
                "- 节点行「[状态] 节点名: 任务描述」——状态可省（`[ ]` = 未开始，"
                "✓/▶/!/🤖 同任务五态）；**中文节点名必须带中括号**（裸定义只认 "
                "ASCII id）\n"
                "- 推进次序只由 `-->` 边决定（可串链 `A --> B --> C`），与声明顺序"
                "无关；`-.->` / `==>` 同义\n"
                "- 兼容旧写法：info string 裸名 `flowchart_ai 适配补全流程` 继续"
                "有效\n"
            ),
        ),
        PluginScenario(
            title="② 在任务列表（tasklist）里调用",
            md=(
                "在 tasklist 任务的正文里写 flowref 围栏引用这条流水线——任务卡片"
                "头部出现「▶ 执行流程」按钮（正文里的引用围栏收进按钮，不重复显示）：\n"
                "\n"
                "````tasklist\n"
                "📋 适配任务\n"
                "- [▶] 跑通适配补全\n"
                "  ```flowref { name: \"适配补全流程\" }\n"
                "  ```\n"
                "- [ ] 输出验证报告\n"
                "````\n"
                "\n"
                "引用的流水线（定义在同一份文档里即可被找到）：\n"
                "\n"
                + _FLOW_DEF
                + "\n"
                "\n"
                "要点：\n"
                "\n"
                "- **嵌套围栏**：任务正文里嵌了围栏，外层 tasklist 要用 **4 个"
                "反引号**（点 ▶ 后宿主也会自动升级载体）\n"
                "- `task` 参数可省——省略 = 归属所在任务；同一条流水线被两个任务"
                "引用时状态**各自独立**（按 (流水线名, 任务标题) 二维键）\n"
                "- 旧写法兼容：任务正文里一行 `@FLOW 适配补全流程` 效果相同\n"
            ),
        ),
        PluginScenario(
            title="③ 在正文里直接引用（散文位置）",
            md=(
                "流水线不进任务列表也能用——普通段落里直接放 flowref 围栏，渲染成"
                "轻量引用块（chip）+ ▶ 执行流程（省 `task` = 散文默认调用处）：\n"
                "\n"
                "本阶段直接复用总流程：\n"
                "\n"
                "```flowref { name: \"适配补全流程\" }\n"
                "```\n"
                "\n"
                + _FLOW_DEF
                + "\n"
                "\n"
                "要点：\n"
                "\n"
                "- flowref 可放**任意位置**：tasklist 任务正文、普通段落、#### 章节\n"
                "- 引用围栏会从 AI 提示词里**整块剥离**——AI 看不到引用，不会一口气"
                "跑完整条流水线（流水线由宿主按拓扑序逐节点驱动）\n"
            ),
        ),
        PluginScenario(
            title="④ 执行与查看状态",
            md=(
                "点引用处的「▶ 执行流程」：宿主按 `-->` 拓扑序逐节点起 AI run，并在"
                "**调用处**自动生成（物化）flow_status 状态清单——节点图 + 勾选清单"
                "都在这里，状态跟随每一次调用：\n"
                "\n"
                "````tasklist\n"
                "📋 适配任务\n"
                "- [▶] 跑通适配补全\n"
                "  ```flowref { name: \"适配补全流程\" }\n"
                "  ```\n"
                "  ```flow_status { name: \"适配补全流程\", task: \"跑通适配补全\" }\n"
                "  - [✓] 环境检查\n"
                "  - [▶] 适配补全\n"
                "  - [ ] 修复验证\n"
                "  ```\n"
                "````\n"
                "\n"
                + _FLOW_DEF
                + "\n"
                "\n"
                "要点：\n"
                "\n"
                "- 清单一般**不用手写**：▶ 首次执行时自动插到引用处之后（幂等，"
                "重复点 ▶ 不重复插）\n"
                "- 节点状态下拉框直选即可改状态（写回这份清单）；执行器每完成一个"
                "节点也写回这里\n"
                "- 同一流水线被不同任务调用：两份清单互不串扰\n"
                "- 中断后再点 ▶：已完成的节点自动跳过、按既有状态续跑\n"
            ),
        ),
    ),
    "flowref": (
        PluginScenario(
            title="① 基本引用（任意位置）",
            md=(
                "flowref = 引用一条已定义的流水线，**可放任意位置**（tasklist 任务"
                "正文 / 普通段落 / #### 章节）。`name` 必填：\n"
                "\n"
                "```flowref { name: \"适配补全流程\" }\n"
                "```\n"
                "\n"
                + _FLOW_DEF
                + "\n"
                "\n"
                "渲染成轻量 chip + ▶ 执行流程；散文位置（无所在任务）省 `task` = "
                "默认调用处，执行时 flow_status 状态清单自动物化在引用处。\n"
            ),
        ),
        PluginScenario(
            title="② task 归属与兼容形式",
            md=(
                "`task` 参数决定状态归属：显式 `task` > 所在任务（tasklist 正文里"
                "可省）> 散文默认。跨任务引用时写显式 `task`：\n"
                "\n"
                "```flowref { name: \"适配补全流程\", task: \"回归验证\" }\n"
                "```\n"
                "\n"
                "旧写法兼容——任务正文里一行 `@FLOW 流程名`（两者等价）：\n"
                "\n"
                "````tasklist\n"
                "📋 适配任务\n"
                "- [ ] 跑通适配补全\n"
                "  @FLOW 适配补全流程\n"
                "````\n"
                "\n"
                + _FLOW_DEF
                + "\n"
                "\n"
                "要点：同一条流水线被不同任务引用时，`(name, task)` 二维键保证状态"
                "各自独立互不串扰。\n"
            ),
        ),
    ),
    "flow_status": (
        PluginScenario(
            title="① 调用处的状态清单（▶ 自动物化）",
            md=(
                "flow_status 是**调用处**的状态载体：节点图 + 勾选清单都在这个块里，"
                "状态就存在这里、跟随每次调用。点引用处的 ▶ 首次执行时自动生成"
                "（插到引用处之后，幂等）：\n"
                "\n"
                "````tasklist\n"
                "📋 适配任务\n"
                "- [▶] 跑通适配补全\n"
                "  ```flowref { name: \"适配补全流程\" }\n"
                "  ```\n"
                "  ```flow_status { name: \"适配补全流程\", task: \"跑通适配补全\" }\n"
                "  - [✓] 环境检查\n"
                "  - [▶] 适配补全\n"
                "  - [ ] 修复验证\n"
                "  ```\n"
                "````\n"
                "\n"
                + _FLOW_DEF
                + "\n"
                "\n"
                "清单行复用任务五态字符（`- [✓] 节点名`）；下拉框直选改状态会写回"
                "这份清单；清单默认折叠（节点图已展示状态）。\n"
            ),
        ),
        PluginScenario(
            title="② 手写与旧格式",
            md=(
                "一般不用手写（▶ 自动物化），但手写/旧文档都继续有效。新格式 = "
                "参数区 `{ name, task }`（task 空则省键）：\n"
                "\n"
                "```flow_status { name: \"适配补全流程\" }\n"
                "- [ ] 环境检查\n"
                "- [ ] 适配补全\n"
                "```\n"
                "\n"
                "旧格式 = info string 裸串 `流程名 | 任务标题`：\n"
                "\n"
                "```flow_status 适配补全流程 | 跑通适配补全\n"
                "- [ ] 环境检查\n"
                "```\n"
                "\n"
                + _FLOW_DEF
                + "\n"
                "\n"
                "解析端两种格式都认；**生成端（▶ 物化）一律写新参数区格式**。\n"
            ),
        ),
    ),
    "tasklist": (
        PluginScenario(
            title="① 围栏式任务列表（参数区 name = 标题）",
            md=(
                "tasklist 围栏 = 交互式任务列表：标题写在 info string 参数区"
                "（{ name: \"标题\" }，不占正文首行），正文即纯任务项。状态下拉框"
                "直选并写回文件：\n"
                "\n"
                "```tasklist { name: \"📋 功能任务\" }\n"
                "- [ ] 修复登录 Bug\n"
                "  | 接口 | 状态 |\n"
                "  |---|---|\n"
                "  | /login | 待验证 |\n"
                "- [▶] 优化首页加载\n"
                "  > 懒加载方案进行中\n"
                "- [🤖] AI 已完成（待人工验证）\n"
                "- [✓] 清理废弃代码\n"
                "- [!] 阻塞：等后端接口\n"
                "```\n"
                "\n"
                "要点：五态 = `[ ]` 未解决 / `[▶]` 进行中 / `[🤖]` AI完成 / `[✓]` "
                "已完成 / `[!]` 阻塞（写回用规范字符，`[x]`/`[√]` 等别名只用于"
                "识别）；任务正文 = 列表项之后、下一项之前的任意 markdown（表格、"
                "命令围栏都行）。\n"
            ),
        ),
        PluginScenario(
            title="② 旧形式：裸围栏首行标题 / #### 章节",
            md=(
                "存量写法继续有效——裸 ```` ```tasklist ```` 围栏的**正文首非空行 = 标题**：\n"
                "\n"
                "```tasklist\n"
                "📋 存量任务\n"
                "- [ ] 第一个任务\n"
                "- [▶] 第二个任务\n"
                "```\n"
                "\n"
                "以及任意 `####`（4 级）标题 + 内容带勾选列表项即生效（标题文字"
                "不限）：\n"
                "\n"
                "#### 📋 任务列表\n"
                "\n"
                "- [ ] 第一个任务\n"
                "- [▶] 第二个任务\n"
                "\n"
                "  任务正文随意写（表格 / 围栏都行）\n"
                "\n"
                "<!-- /tasks -->\n"
                "\n"
                "这里是任务列表之后的普通正文，不再被吞进任务章节。\n"
                "\n"
                "要点：新写法推荐把标题放进参数区（正文首行放任务容易被吞成标题、"
                "跟任务内容冲突）；`####` 章节结束于下一个 `#{1,4}` 标题、显式结束"
                "标记 `<!-- /tasks -->`（或 `<!-- /任务列表 -->`）或文件末尾。\n"
            ),
        ),
        PluginScenario(
            title="③ 本地执行任务（小括号）",
            md=(
                "小括号任务 = **本地执行**：宿主直接跑正文里的命令围栏，整条不交给"
                "AI。卡片带 💻 徽章与「▶ 本地执行」按钮（正文有命令围栏才出现）：\n"
                "\n"
                "````tasklist { name: \"📋 本地构建\" }\n"
                "- ( ) 打包前端\n"
                "  ```gitbash\n"
                "  npm run build\n"
                "  ```\n"
                "- ( ) 跑单元测试\n"
                "  ```gitbash\n"
                "  npm test\n"
                "  ```\n"
                "````\n"
                "\n"
                "要点：\n"
                "\n"
                "- 小括号同款五态：`( )` → `(▶)` → `(✓)`（🤖/! 同理），写状态永不"
                "换括号形态\n"
                "- 多条命令**严格串行**（同项目同时只允许一条链）；全部完成写回"
                "`- (✓)`\n"
                "- 任务正文嵌了围栏，外层 tasklist 用 **4 个反引号**；任务里还能"
                "引用流水线（见 flowchart 场景②）\n"
            ),
        ),
    ),
    "gitbash": _exec_scenarios("gitbash", "在 GitBash 终端里执行"),
    "wsl": _exec_scenarios("wsl", "在 WSL 终端里执行"),
    "powershell": _exec_scenarios("powershell", "在 PowerShell 终端里执行"),
    "lesson": (
        PluginScenario(
            title="① 引用经验文件（name / param）",
            md=(
                "加载经验库里的经验。一个经验一个文件夹：`<经验库>/<经验名>/<经验名>.md`，"
                "`name` 就是经验名（配套脚本放在同一文件夹）：\n"
                "\n"
                "```lesson { name: \"鸿蒙适配要点\", param: \"本项目\" }\n"
                "```\n"
                "\n"
                "- `param` 替换文件内的 {{project}}，省略时使用当前项目目录\n"
                "- {{lesson_dir}} 自动填入本经验所在的文件夹，方便调用配套脚本；"
                "{{library_dir}} 填入经验库根目录，用于多个经验共用的脚本\n"
                "- 经验文件开头的 YAML front matter（`parameters:`）可以声明参数："
                "`choices` 下拉框、`multiline` 多行输入、`default` 默认值、`required` 必填；"
                "未声明的变量是普通文本框\n"
                "- 内部 powershell/gitbash/wsl 围栏显示执行按钮，点击时执行已替换参数的命令\n"
                "- 给内部命令设置 tag（如 `powershell { tag: \"编译\" }`），折叠时也能从 lesson 标题栏执行\n"
                "- 命令输出显示在 lesson 下方，不藏进折叠文档\n"
                "- 渲染成折叠块显示文件内容；帮助示例没配真实经验目录 → 渲染成"
                "⚠️ 占位提示（真机上加载文件内容）\n"
            ),
        ),
        PluginScenario(
            title="② 兼容旧形式（@LESSON 行）",
            md=(
                "正文里直接写一行 @LESSON 即可（存量文档继续有效）：\n"
                "\n"
                "@LESSON 鸿蒙适配要点(项目=本项目)\n"
                "\n"
                "旧式参数逐个替换文件内 {{k}} 占位（`项目=本项目` → `{{项目}}`）；"
                "新写法建议用围栏参数区（见场景①）。\n"
            ),
        ),
    ),
    "output": (
        PluginScenario(
            title="① 折叠展示输出文件（path / show_title）",
            md=(
                "把输出文件内容渲染成可折叠块（路径相对**项目根**）：\n"
                "\n"
                "```output { path: \"output/report.md\" }\n"
                "```\n"
                "\n"
                "`show_title: false` = 无题样式（默认 true 带「输出: 文件名」"
                "标题行）：\n"
                "\n"
                "```output { path: \"output/plain.md\", show_title: false }\n"
                "```\n"
                "\n"
                "帮助示例里文件不存在 → 渲染成占位提示（真机上展示文件内容）。\n"
            ),
        ),
        PluginScenario(
            title="② 兼容旧形式",
            md=(
                "三种旧写法继续有效：\n"
                "\n"
                "@OUTPUT output/report.md\n"
                "\n"
                "<!-- @OUTPUT_SHOW output/report.md -->\n"
                "\n"
                "裸围栏（正文写路径 → 无题样式）：\n"
                "\n"
                "```output\n"
                "output/report.md\n"
                "```\n"
            ),
        ),
    ),
    "output_show": (
        PluginScenario(
            title="① 带标题样式（等价 output 默认）",
            md=(
                "```output_show { path: \"output/report.md\" }\n"
                "```\n"
                "\n"
                "已并入 output 插件的 `show_title` 参数（output 不写 show_title "
                "默认 true 就是本样式）；注册名保留——旧文档继续有效，新写法建议"
                "直接用 output。\n"
            ),
        ),
    ),
    "archify": (
        PluginScenario(
            title="① 引用 archify 交互图",
            md=(
                "archify 生成的交互图（自包含 HTML）用围栏**引用**，图直接内嵌在"
                "文档正文里（iframe 隔离，交互可用，可拖动下缘调高度），"
                "「🖼 弹出」按钮另开独立窗口（大图 / 分屏对照）：\n"
                "\n"
                "```archify { path: \".worknode/diagrams/architecture.html\", title: \"架构图\" }\n"
                "```\n"
                "\n"
                "`path` 相对项目根（必填，正文须空）；`title` 可选（卡片标题，"
                "默认「🖼 交互图」）。\n"
                "\n"
                "帮助示例里 HTML 不存在 → 渲染成「尚未生成」占位 + 禁用按钮"
                "（真机上文件存在时内嵌 iframe 显示交互图）。生成链：IR 写入 "
                "`.worknode/diagrams/<名>.ir.json` → archify CLI deliver 产出"
                "同名 `.html` → 本围栏引用。\n"
            ),
        ),
    ),
    "inout": (
        PluginScenario(
            title="① IN/OUT 输入输出对照",
            md=(
                "首行标题，之后 IN: / OUT: 两段（各段可多行）：\n"
                "\n"
                "```inout\n"
                "用户输入与处理结果\n"
                "IN:\n"
                "原始日志文件 logs/raw.log\n"
                "OUT:\n"
                "清洗结果 output/clean.md\n"
                "```\n"
                "\n"
                "渲染成 IN / OUT 可折叠对照块；旧形式 `<!-- @INOUT -->…"
                "<!-- @ENDINOUT -->` 包裹块继续有效。\n"
            ),
        ),
    ),
    "web": (
        PluginScenario(
            title="① 查询设备状态",
            md=(
                "协议、地址、方法、解析配置写在参数区，正文是请求体。GET 没有请求体时正文留空；"
                "`select` 用 JSONPath 只取关心的部分：\n"
                "\n"
                "```web { protocol: http, method: GET, address: \"192.168.1.100:8080/api/status\", "
                "format: json, select: \"$.data\" }\n"
                "```\n"
                "\n"
                "点 **▶** 在预览内部发送（不占终端）：结果块显示状态行、响应头和取出的 `data`，"
                "完整输出归档 `.worknode/output/exec_*_web.log`。地址带 `http://` / `https://` 时 "
                "`protocol` 可省。"
            ),
        ),
        PluginScenario(
            title="② 提交数据（POST + 请求头 + 请求体）",
            md=(
                "请求头写在 `headers` 列表里（每项「名称: 值」），请求体就是围栏正文——"
                "发送前可以直接在预览里改：\n"
                "\n"
                "```web { protocol: https, method: POST, address: \"https://device.example.com/api/report\", "
                "headers: [\"Content-Type: application/json\", \"Authorization: Bearer 你的令牌\"], timeout: 10 }\n"
                "{\"device\": \"camera\", \"result\": \"pass\"}\n"
                "```\n"
                "\n"
                "把「你的令牌」换成真实令牌，**不要带尖括号或引号**（带着会被判参数有误、不发请求）。"
                "设备用自签名证书时加 `verify: false`；不想跟着 302 跳转加 `redirects: false`。"
                "响应头里的令牌、Cookie 在结果和日志里都会打码。"
            ),
        ),
        PluginScenario(
            title="③ 把响应整理成表格",
            md=(
                "接口返回一列对象时，用 `fields` 挑出要看的字段（每项「列名: JSONPath」），"
                "结果直接显示成表格；`format: csv` 让 CSV 响应也按表格显示：\n"
                "\n"
                "```web { address: \"192.168.1.100:8080/api/devices\", "
                "fields: [\"名称: $.list[*].name\", \"状态: $.list[*].status\", \"总数: $.total\"] }\n"
                "```\n"
                "\n"
                "mqtt / tcp / udp 等协议预留了 `protocol` 参数位，写了会提示暂未实现。"
            ),
        ),
        PluginScenario(
            title="④ 输出版式：逐条 / 自定义模板",
            md=(
                "同一组输出字段可以换一种排法。`layout: list` 是**逐条**：一条记录一个条目，"
                "每个字段一行「标签: 值」，长内容不截断——评论、描述这类长文字用它比表格清楚：\n"
                "\n"
                "```web { address: \"https://example.com/api/comments\", "
                "fields: [\"评论人: $[*].user.name\", \"评论内容: $[*].body\"], layout: list }\n"
                "```\n"
                "\n"
                "要自己排就写条目模板（`layout: custom`，或者直接写 `template`）：每条记录照模板输出一遍，"
                "用 `{{标签}}` 引用输出字段，多行写成列表：\n"
                "\n"
                "```web { address: \"https://example.com/api/comments\", "
                "fields: [\"评论人: $[*].user.name\", \"时间: $[*].created_at\", \"评论内容: $[*].body\"], "
                "template: [\"### {{评论人}}（{{时间}}）\", \"{{评论内容}}\"] }\n"
                "```\n"
                "\n"
                "排法本身就是 Markdown：逐条是列表、上面这个模板是标题加正文，复制进文档可以直接用。"
            ),
        ),
    ),
    "action": (
        PluginScenario(
            title="① 操作结果记录",
            md=(
                "首行 = 操作摘要（可带 ✅/❌ 前缀，做折叠标题），之后为详情：\n"
                "\n"
                "```action\n"
                "✅ 发布 1.2.0 完成\n"
                "打包、自测、上传三步全部通过；产物在 dist/ 下。\n"
                "```\n"
                "\n"
                "旧形式 `[ACTION_USE:x]` / `[ACTION_RESULT:x]` 继续有效。\n"
            ),
        ),
    ),
}


SCENARIOS['loop'] = (PluginScenario(title='按容器并发处理多个仓库', md=(
    '队列和列表按顺序，栈从末项开始。每项使用独立会话，节点在该项内顺序执行。\n\n'
    + template_for('loop').fence + '\n\n'
    '在执行区使用 flowref {name: 流程名} 围栏引用已有流程；可连续引用多个流程，用 ### 标题分隔自然语言任务，技能要求写入任务正文。'
    '流程可来自文档或 AI 配置的预定义工作流，执行章节也可内嵌 flowchart（外层增加反引号）。'
)),)

SCENARIOS['loopref'] = (PluginScenario(title='引用循环并单独设置本次处理列表', md=(
    '实际项目中，在 AI 配置的预定义工作流中保存下面的循环定义；这里只将定义与引用放在同一文档，便于预览。\n\n'
    + template_for('loop').fence + '\n\n'
    '下面的 loopref 沿用该循环的节点，处理列表和补充目标只作用于此次调用。不同调用使用不同 id。\n\n'
    '```loopref { name: "仓库巡检", id: "兼容性检查", items: ["repo-a", "repo-b"], concurrency: 2 }\n'
    '优先检查接口兼容性，完成后记录验证依据。\n```'
)),)


def scenarios_for(name: str) -> tuple[PluginScenario, ...]:
    """按插件名（规范名或别名）取场景；没有返回空元组。"""
    tpl = template_for(name)
    return SCENARIOS.get(tpl.name if tpl else name, ())
