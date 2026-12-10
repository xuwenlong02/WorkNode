# Markdown 围栏插件系统使用指南（重构版）

> **设计目标**：把 WorkNode 的 markdown 增强能力统一收敛成**标准围栏代码块**，零 Qt / WebEngine 依赖。
> 一份文档既能在本应用里渲染成交互组件，也能被外部工具（Typora、GitHub、自建渲染器）当作**普通代码块优雅降级**。

---

## 0. 设计原则（本次重构的核心）

在动手前，先定 4 条铁律，后面所有语法都服从它：

1. **info string = 插件名 + 结构化参数**。插件名只允许 `A-Z a-z 0-9 _`；参数**只允许**放在花括号 `{...}` 里，用类 JSON 格式。插件名与参数之间用 `{` 显式分隔，**禁止靠空格隐式切分**。
2. **正文区只放内容**，不放元数据。所有「文件名 / 路径 / 终端类型 / 开关」一律进参数区，不污染正文。
3. **一个围栏只做一件事**。不再用「整行裸指令」（如 `@FLOW`）作为核心引用机制，全部围栏化。
4. **围栏插件只接受新参数语法**。旧裸参数、tasklist 正文标题、lesson/output 正文元数据和命令正文 `OUT:` 标注均标红报错，不执行。无参数的插件可省略 `{}`。以下历史示例仅用于说明来源，不代表兼容承诺。

---

## 1. 为什么要有这个系统

历史上为了做出「可执行代码块 / 交互式任务列表 / 经验折叠块」等效果，定义了一堆**非标准语法**：

```text
@LESSON name(param=v)
@OUTPUT path
<!-- @OUTPUT_SHOW path -->
<!-- @INOUT --> ... <!-- @ENDINOUT -->
[ACTION_USE:x] / [ACTION_RESULT:x]
#### 任务列表  +  - [ ] 列表项
```

问题：这些在 Typora / VS Code 预览 / GitHub 里会被当成**普通文本或 HTML 注释**原样显示，无法带走复用。

本系统把每种增强能力收敛成**一段标准围栏代码块**：

````text
```插件名 {参数}
内容
```
````

- **没有插件**的标准工具：把它当成普通代码块渲染 —— 优雅降级，内容不丢、不脏。
- **加载了对应插件**的工具/应用：把它渲染成折叠块、执行按钮、交互式任务列表等。

---

## 2. 安装与快速上手

### 2.1 WorkNode 内置

WorkNode 启动即自动注册全部内置插件，`ui/markdown_preview.py` 渲染时已在管线首步提取插件围栏 —— **无需任何配置**。直接在你的 `schedule.md` 或 AI 输出里写标准围栏即可。

### 2.2 外部项目复用（Python）

`core/md_plugins/` 是**零 Qt 依赖**的纯 Python 包，可整体拷贝进任意工程。

**拷贝清单：**

```text
core/md_plugins/       # plugin.py / params.py / builtins.py / process.py / __init__.py
core/md_plugins/task_list.py      # tasklist 插件依赖它解析 `- [ ]`（纯 stdlib）
core/md_plugins/flowchart_ai.py   # flowchart / flowref / flow_status 插件（纯 stdlib）
```

**依赖：**

- Python 3.10+
- 仅需 `markdown` 库：`pip install markdown`
- `core/md_plugins/task_list.py` / `core/md_plugins/flowchart_ai.py` 只依赖标准库（`re` / `dataclasses` / `textwrap`）

**一次性渲染：**

```python
from core.md_plugins import PluginContext, render_markdown

md = (
    "```wsl\n"
    "git status\n"
    "```\n\n"
    "```tasklist\n"
    "任务清单\n"
    "- [ ] 装 WSL\n"
    "- [✓] 配置代理\n"
    "```\n"
)

ctx = PluginContext(project_path="./")   # 可空：默认值让插件可独立运行
html = render_markdown(md, ctx)          # -> 完整 HTML 字符串
```

> `import core.md_plugins` 会**自动注册全部内置插件**（`register_builtins()` 在 import 时执行）。

### 2.3 Typora / 其它工具怎么「加载插件」

这些工具通常不支持运行时 import Python 插件，但本系统的设计让双方都受益：

- **目标工具（Typora 等）**：把 `core/md_plugins/builtins.py` 里各 `render_*` 函数**生成的静态 HTML**
  移植为工具的「自定义语法/主题片段」。生成的 HTML 片段本身是标准 HTML，可直接粘贴进
  Typora 的「自定义 CSS / 外观」或其它主题系统。
- **只在 WorkNode 里希望正确渲染**：什么都不用做，已内置。

---

## 3. 围栏语法总览

### 3.1 语法硬性规则

**通用形式：**

````text
```插件名 {参数}
内容
```
````

**规则：**

1. **info string 首词 = 插件名**。只允许 `A-Z a-z 0-9 _`，不能含空格 / `-`。
2. **参数区** = 插件名之后、同一行内的 `{...}`，内容为 `key: value` 用 `,` 分隔，value 含空格时用引号：
   ````text
   ```flowchart { name: "适配补全流程", direction: "TD" }
   ````
   - 参数 schema 由插件自己定义，解析由框架统一完成（不再是「原样交给插件自己解释」）。
   - **参数区结束于 `}`**，其后紧跟换行才进入内容区。
3. **无参数时可省略 `{}`**：
   ````text
   ```lesson
   my-experience
   ```
   ````
4. **插件正文支持嵌套围栏，内层反引号数量必须小于或等于外层**。例如外层 3 个反引号的 tasklist 里，可以直接贴 3 个反引号的 python 代码块；也支持外层 4 个、内层 3 个，以及多层插件嵌套。
   等长嵌套的开行必须带语言或插件名（如 ` ```python `、` ```action `），裸的等长围栏行表示关闭当前最内层；无语言名的代码块请用比外层更少的反引号。
   等长嵌套是 WorkNode 插件语法扩展；需要在标准 Markdown 工具中展示源码时，仍建议外层使用更多反引号。
5. **围栏按层配对，开行与闭行都锚定行首**。闭合行必须是裸的、与当前最内层开行等长同种的独立一行。正文行中间出现的反引号不是围栏，较长的反引号串也不会被拆开误判成闭合。普通代码块的正文保持字面内容，里面的插件示例不会变成可执行组件。
6. **未注册的 info string**（如 ` ```python ` 或 ` ```json `）**原样保留**，交给标准 markdown 渲染。
7. **正文与元数据分离**：路径、文件名、输出目标等一律写在参数区（`{...}`），正文区只放真正的用户内容。

> 说明：本文档为了保证示例能在 WorkNode 预览里**不被误渲染成插件**，示例展示区
> 一律套一层 ` ```text ` 的「展示外壳」，实际使用时请只保留**内层三反引号**的那段。

### 3.2 插件速查表

**复制内容：** 每个插件右侧都有复制图标，也可在插件右键菜单选择“复制内容”。复制范围为围栏正文，不包含外层反引号、插件名及参数行；正文中的 Markdown 和内层代码围栏会保留。嵌套插件复制各自的正文，只读预览和循环生成的插件实例也支持。复制成功后图标会短暂显示勾选；需要完整围栏时仍可使用“复制插件源码”。

**右键编辑：**所有可编辑围栏插件均提供“插件设置”和“修改插件内容”；flowchart、loop 另外保留可视化编排入口。
loop、loopref、flowref 还提供“设置提示词”，直接聚焦目标输入框。只读文档保持复制菜单。

**预览中插入：** 可编辑预览的空白行、插件之间和正文光标处，右键均可“添加插件”或“粘贴插件”，内容插入到点击位置；页面侧边留白使用同一高度附近的源码空隙。已进入正文编辑时仍提供插件操作，并保留未保存的文字；选中文字时保留浏览器的复制菜单。

| 插件名 | 参数（均在 `{...}` 内） | 围栏形式 | 兼容旧形式 | 渲染 |
|---|---|---|---|---|
| `wsl` / `powershell` / `gitbash` | `output: "path"`（可选，可给 str 或 list） | ` ```wsl\n cmd \n``` ` | 同现状（本就围栏） | 可折叠 + 执行按钮 + 输出文件 |
| `tasklist` | `name`（推荐，标题写参数区不占正文首行） | ` ```tasklist { name: "清单" }\n - [ ] 任务\n``` ` | 裸 ` ```tasklist\n 标题\n 任务 `（正文首行 = 标题）+ `#### 标题` + `- [ ]` | 交互式任务列表 |
| `lesson` | `name`（可引号）、`param`（可选）、其他模板变量的同名参数 | ` ```lesson { name: "my-exp", param: "ohos" } ` | `@LESSON name(params)` | 加载外部 `.md`，可折叠 |
| `output` | `path`、`show_title: bool`（默认 true） | ` ```output { path: ".worknode/out/x.md" } ` | `@OUTPUT path` / `<!-- @OUTPUT_SHOW -->` | 文件内容可折叠 |
| `inout` | 无 | ` ```inout\n IN:\n...\nOUT:\n...\n``` ` | `<!-- @INOUT -->…<!-- @ENDINOUT -->` | IN/OUT 可折叠 |
| `action` | 无 | ` ```action\n 摘要\n 内容\n``` ` | `[ACTION_USE:x]` / `[ACTION_RESULT:x]` | 操作结果可折叠 |
| `flowchart` | `name`、`direction`（可选） | ` ```flowchart { name: "发布流程", direction: "LR" } ` | 无（新增） | AI 流水线**定义**：折叠只读节点列表（不画图、无下拉、无 ▶）+ 嵌套本地命令 |
| `flowref` | `name`、`task`（可选，调用处用）；围栏正文 = 私有提示词（执行时作为该调用处的「本次目标」） | ` ```flowref { name: "发布流程" } ` | `@FLOW name` | **替代 `@FLOW`**：把任务与流水线绑定 |
| `flow_status` | `name`、`task` | ` ```flow_status { name: "发布流程", task: "按流程完成 X" } ` | 无（新增） | 调用处的**节点图 + 状态清单** + ▶ 执行流程 |
| `web` | `protocol`、`address`（必填）、`method`、`headers`、`timeout`、`verify`、`redirects`、`proxy`、`format`、`select`、`fields`、`name` | ` ```web { address: "192.168.1.100:8080/api/status" }\n 请求体 \n``` ` | 无（新增） | 网络请求块 + ▶ 发送（当前实现 http / https） |

---

## 4. 各插件详解

### 4.1 wsl / powershell / gitbash —— 可执行代码块

把一段命令渲染成**可折叠 + 执行按钮**的代码块。每个终端名直接做 info string（与 Typora 的 `bash`/`shell` 同类型）：

> 各插件的动作按钮统一为**纯 icon**（▶ 执行 / ▶ 执行流程 / ↻ 重新执行 / 🖼 弹出 / 🔍 查看AI分析 / ⏹ 停止 / 🗑 删除…），功能名与执行态放鼠标悬浮提示（title）。lesson 标题栏的常用命令标签保留名称，方便区分多个命令。

````text
```wsl
git status
```
````

````text
```powershell
Get-Process | Select-Object Name, CPU
```
````

````text
```gitbash
bash --version
```
````

**输出文件（参数区声明）：**

````text
```wsl { output: ".worknode/output/build_log.txt" }
npm run build
```
````

- 多个输出文件：
  ````text
  ```wsl { output: [".worknode/out/a.log", ".worknode/out/b.log"] }
  make all
  ```
  ````

- 支持别名：`wsl` / `powershell` / `ps` / `pwsh` / `gitbash` / `git_bash` / `bash`。
  `bash` 归到 **gitbash**，`ps`/`pwsh` 归到 **powershell**。
- `output` 声明写在参数区，正文保持纯净命令；渲染时把对应文件内容以可折叠块显示
  在代码块下方。参数解析由框架统一处理，无需插件自行从正文里抠 `OUT:` 行。

### 4.2 tasklist —— 交互式任务列表

**推荐写法：标题写在 info string 参数区（与 flowchart 同款）**，正文纯任务内容——
标题不占正文首行，首个任务不会被吞成标题：

````text
```tasklist { name: "📋 任务清单" }
- [ ] 1. 修复登录 Bug
- [▶] 2. 优化首页加载
- [✓] 3. 清理废弃代码
```
````

也认裸名 info string（` ```tasklist 📋 任务清单 `）与 **legacy 形式**：裸围栏 +
正文首行非空文字 = 标题，其余行按任务列表解析：

````text
```tasklist
📋 任务清单
- [ ] 1. 修复登录 Bug
- [▶] 2. 优化首页加载
- [✓] 3. 清理废弃代码
```
````

标题解析优先级：参数区 `{ name: }` → 裸名 info string → 正文首非空行（legacy）。

**任务状态表：**

| 状态 | 规范写法 | 兼容别名 | 中文标签 |
|---|---|---|---|
| pending（未开始） | `- [ ] 标题`（中括号可为空） | — | 未解决 |
| in_progress（进行中） | `- [▶] 标题` | `[~]` / `[⏳]` | 进行中 |
| ai_done（AI完成） | `- [🤖] 标题` | `[A]` / `[a]` | AI完成 |
| done（已完成） | `- [✓] 标题` | `[x]` / `[X]` / `[√]` | 已完成 |
| blocked（阻塞） | `- [!] 标题` | `[⛔]` | 阻塞 |

- 任务正文 = 该项之后、下一个列表项之前的任意 markdown（表格、代码块等）。
- 已完成 / AI完成 的任务默认折叠正文；统计行只展示非零分组。

**小括号 `()` = 本地执行标记（不是第五种状态）：**

```
- ( ) 1. 本地跑单元测试        ← 小括号：本地执行，不交给 AI
- (▶) 2. 打包 release          ← 小括号内同样用五态字符
- (✓) 3. 清理临时文件
- [ ] 4. AI 补充单元测试       ← 中括号：正常任务，可提交 AI
```

规则：
- **小括号与中括号是同一套五态**（状态字符完全一致），区别**只在于执行归属**：
  - `[ ]` / `[]` / `[▶]` / `[!]`（含别名）→ **待处理 AI 任务，可提交给 AI**
  - `[🤖]` / `[✓]`（含别名）→ **不发送给 AI，也不作为背景发送**
  - `( )` / `(▶)` / `(✓)` … → **宿主本地执行，不进 AI 提示词**
- 小括号任务正文里若嵌了 `wsl`/`gitbash`/`powershell` 围栏，卡片上多一颗 **▶ 本地执行** 按钮：
  点击后宿主**按出现顺序串行**执行这些围栏，全部跑完改 `(✓)`；失败/中断保持 `(▶)`，手动改。
  无 exec 围栏则不渲染按钮（纯标记用途）。
- 完成检测基于终端提示符启发式，长跑/交互式命令可能不回调（状态停在进行中，手动改即可）。

> 提示：`##` / `###` 章节目录内的 `#### 任务列表` 形式也保留，二者渲染结果一致。

**任务发送边界：** 步骤正文、任务正文和补充输入中的所有非 `tasklist` 围栏插件（含别名、参数、嵌套内容、旧 `@LESSON` 引用）都不发送给 AI。`tasklist` 只抽取上述待处理 AI 任务，任务正文中的其他插件也会剥离；普通 `python`、`java` 等代码示例保留。关闭“包含任务列表”时，任务内容不会从步骤正文绕过过滤。“查看任务”和上下文预览与实际投递共用过滤规则。经验库路径不再自动加入系统提示词、AI 默认附加目录及新生成的项目 `CLAUDE.md`。

### 4.3 lesson —— 加载经验外部 `.md`

从 `lesson_path`（经验库）加载一个经验并渲染成可折叠块，支持模板变量。经验库按「一个经验一个文件夹」组织：`<经验库>/<经验名>/<经验名>.md`，配套脚本放在同一文件夹；多个经验共用的脚本和材料放在经验库根目录。平铺在库根目录的 `<经验名>.md` 是旧写法，仍然可用。

**使用当前项目目录：**
````text
```lesson { name: "my-experience" }
```
````

**带参数（用参数区，不再把 `()` 拼在正文里）：**
````text
```lesson { name: "my-experience", param: "ohos" }
```
````

- `param` 的值会替换文件内的 `{{project}}` 占位符；省略时使用当前项目目录。兼容旧文件的 `{project}` 写法。
- 其他命名变量通过同名参数传入，例如 `lesson { name: "rn", package_name: "my_package", device_id: "123" }` 会分别替换模板中的 `{package_name}` / `{{package_name}}`、`{device_id}` / `{{device_id}}`。参数名以字母或下划线开头，可含数字和连字符；`name`、`param`、`lesson_dir`、`library_dir` 为保留名称。
- WorkNode 右键「插件设置」读取该经验文件，按变量首次出现的顺序生成“参数 1、参数 2……”和对应变量名，重复变量合并。切换经验名称会更新输入项；保存后重新打开可回显各项值。`project` 显示为项目目录并保存到兼容的 `param` 字段；自动提供的 `lesson_dir` / `library_dir` 不需要输入。没有模板变量的经验不显示额外项目目录输入框；模板无法读取时保留已保存参数并提示原因。
- `{{lesson_dir}}` 自动替换为本经验所在文件夹的绝对路径（入口文件所在目录），用于定位自己的配套脚本；`{{library_dir}}` 替换为经验库根目录，用于多个经验共用的脚本和材料（如 `{{library_dir}}/_tools/xxx.ps1`）。平铺布局下两者相同；都兼容单花括号写法，无需 AI 手动补路径。
- **经验文件声明自己的参数（YAML front matter）**：文件开头的 `---` 块里写 `description`（选择器里的简介）和 `parameters`——每个键对应正文里的一个模板变量，同一份声明既决定「插件设置」怎么画，也决定渲染时怎么取值：

  ```yaml
  ---
  description: 检测 ELF 二进制的安全编译选项
  parameters:
    binaries: { label: 二进制文件, multiline: true, required: true }
    config_mode: { label: 配置模式, choices: [cmake, configure], default: cmake, labels: { configure: configure（autotools） } }
  ---
  ```

  - `label` / `placeholder`：「插件设置」里的显示文字。
  - `multiline: true`：多行输入框，每行一项；渲染时逐行拼接进命令正文（未填写为空）。
  - `choices` + `labels`：下拉框；`default` 是未填写时的取值，下拉首项显示「默认（…）」= 不写该参数。下拉外的值渲染成红色错误块。
  - `required: true`：设置对话框保存前必须填写。
  - 声明的参数在表单里排在最前、按声明顺序；`project` / `lesson_dir` / `library_dir` 是保留名称。可选的单行文本参数写上 `default: ""`，否则未填写时会原样留下 `{{占位符}}`。声明写错（未知字段、`choices` 不是列表等）时设置对话框退回普通文本框并提示，预览显示红色错误块。
  - front matter 只在解析成映射且含 `description` 或 `parameters` 时才算元数据，不渲染进正文；以「--- 分隔线」开头的正文不受影响。没有 front matter 的经验沿用内置的 `build_mode`（下拉）/ `device` 声明。
- ⚠️ `wsl` 围栏的命令经 `wsl.exe --cd … bash -c <命令>` 执行，WSL 会先把它交给外层 shell 解析一次：命令里自定义再引用的 shell 变量（`x=…` 后用 `"$x"`、`"$@"`、依赖变量的 `$(…)`）会被外层 shell 抢先展开成空。wsl 命令只写模板替换后的字面量，例如 `python3 "$(wslpath -a '{{lesson_dir}}')/x.py" <<'EOF'` 后接每行一个的 `{{binaries}}`；多行参数用这种标准输入（heredoc）方式传入；带空格的单行路径参数用单引号包住，例如 `--base-dir '{{base_dir}}'`。
- 参数值涉及路径时不能原样替换，替换结果跟着占位符所在的围栏走：落进 `wsl` 围栏命令正文的值，盘符开头的绝对 Windows 路径自动转成 WSL 路径（`E:\a\b` → `/mnt/e/a/b`，反斜杠不再当分隔符），用户参数与 `project` / `lesson_dir` / `library_dir` 一视同仁，tasklist 等容器里嵌套的 `wsl` 围栏同样生效；正文、`powershell` / `gitbash` 围栏和围栏行上的 `tag` 只把反斜杠归一成斜杠。所以 `mkdir -p {PRODUCT_DIR}/报告` 这类写法在 wsl 围栏里直接可用，不需要在经验里写 `wslpath`。唯一例外是显式交给 `wslpath` 的占位符（`$(wslpath -a '{{lesson_dir}}')`）保持原值——wslpath 把 `/mnt/…` 开头的输入当相对路径再拼一层，已经转换过的值不能再交给它。
- 变量替换后递归渲染内部插件；`powershell`、`gitbash`、`wsl` 围栏会登记实际命令并显示执行按钮。每个命令块应能独立运行，不依赖另一个代码块里的临时变量。
- 常用命令在围栏参数中添加 `tag`，例如 `powershell { tag: "编译主包" }`。lesson 标题栏按文档顺序显示标签按钮，点击直接执行该命令并保持 lesson 折叠；鼠标悬停可查看实际命令。未标记的命令仍可展开后执行。
- 标签按钮与内部执行按钮共用同一条已替换参数的命令及执行队列；运行中重复点击不会再启动相同命令。同一父页面里，带 tag 的 lesson 命令共用一个输出区，新执行清空并覆盖旧内容，显示当前命令的 tag、状态、停止按钮、退出码和日志入口；折叠文档后仍可查看。嵌套 lesson 的标签各自归属，不混进外层标题栏。
- 旧 `@LESSON name(project=目录)` 也通过插件渲染内部命令，支持以上内置变量；同一 lesson 多次引用时，各命令按钮独立登记。
- `lesson_path` 由宿主在 `PluginContext` 里传入（WorkNode 读 `settings.json` 的 lesson 路径）。
- 未配置 `lesson_path` 或文件不存在时，渲染出一条 `> [⚠️ ...]` 的提示块，不报错。

### 4.4 output —— 输出文件内容

把某个文件内容渲染成可折叠块。**路径写在参数区：**

**默认带标题（兼容原 `output_show`）：**
````text
```output { path: ".worknode/output/report.md" }
```
````

**不带标题（兼容原 `output`）：**
````text
```output { path: ".worknode/output/debug.log", show_title: false }
```
````

- `show_title` 默认 `true`，设 `false` 即等价于原 ` ```output `；由此合并掉原来的 `output_show`。
- 相对路径以 `project_path` 为基准；文件不存在时显示 `[文件尚未生成或路径不存在]`。

### 4.5 inout —— IN/OUT 折叠块

````text
```inout
生成补丁
IN:
- ohos 目录下新增 exports
OUT:
- .worknode/output/patch.diff
```
````

- 首行是标题；`IN:` 到 `OUT:` 之间的内容为输入区，`OUT:` 之后为输出区。
- 语法与渲染行为与原版完全一致，仅归属插件体系。

### 4.6 action —— 操作结果折叠块

````text
```action
✅ 修复完成
- 处理了 3 个文件
- 重新编译通过
```
````

- 首行 = 摘要，可带 `✅` / `❌` 前缀（决定状态图标）；余下为内容。
- 若首行带 `✅`/`❌` 前缀，显示的摘要会去掉前缀。

---

### 4.7 flowchart —— AI 流水线定义

**可视化创建和编辑：**任务树右键「添加插件 → flowchart」进入流程画布；已有定义右键「可视化编辑流程」。
节点可拖动，端口可拖出连线，已有连线可拖动端点重接，也可在右侧选择前置、后续节点后「应用连线调整」。
支持撤销、重做、自动布局与围栏源码切换。移动节点只改变布局，执行顺序仍由依赖连线决定，当前按拓扑顺序串行执行。
画布与工作页面共用紧凑的「圆点 + 名称 + 状态」节点样式，方向箭头在首次加载时即可显示。
节点直径为 48px，横向中心间距为 128px；编辑器、自动布局和工作页面共用同一份几何配置。
同一节点可以连接多个前置和后置节点，分支、汇合分别保留所有依赖连线。自动布局使用完整依赖图，
支持左右和上下方向；上下布局的出线口位于名称、状态下方，避免连线穿过文字。
右侧任务内容区随窗口高度伸展，支持「展开编辑」在大窗口内输入长任务；依赖连线设置默认收起。
保存后流程语义继续写在原 flowchart 围栏中，节点坐标保存在本机界面缓存；取消编辑不写回。
从任务树新建流程时默认同时插入 flowref 引用。「AI 配置 → 预定义工作流」左侧搜索、选择工作流，右侧预览画布，
「新建工作流」可选择单次工作流或循环工作流，二者统一搜索、预览和管理。循环条目显示处理项数、并发数及每项流程，
点击「编辑」或双击列表进入对应配置与共用画布。「··· → 基于此流程创建循环…」复制普通流程的节点和依赖，
再配置循环处理对象；原流程及其引用保持有效。「···」菜单支持一键复制与删除，删除后可撤销。
普通流程的「复制调用」生成 flowref 围栏，循环生成 loopref 围栏。任务树右键「预定义工作流」也会插入对应引用，
每次循环调用自动生成独立 id，运行进度、历史与私有参数互不混用。模板只作为定义，不会作为额外任务执行。
loopref 按 name 读取预定义循环，预览与新启动的运行使用当前模板；运行中的循环继续使用启动时的快照，
同一引用的旧版本仍在运行时不能启动新版本，继续旧进度须通过定义兼容性校验。原来直接插入的 loop 实例仍保持自己的内容。
右侧只保留一个画布，始终显示左侧选中的工作流；
切换「源码」后仍保留左侧列表，右侧只编辑当前工作流。切换选择会保留各工作流未完成的源码草稿，
「应用源码」或返回画布时统一校验；格式有误时保留草稿并提示。所有修改随 AI 配置应用或放弃。
运行卡片的「展开流程」打开只读画布，显示当前引用的节点状态和结论；继续执行、重新执行和停止沿用现有执行器。
重复节点、自环、循环依赖、未定义节点和空任务会在执行前报错；运行中的流程在可视化编辑器内保持只读。

**loop 循环编排：**右键「添加插件 → loop」或在已有 loop 上选择「可视化编排循环」。左侧配置名称、
队列/栈/列表、并发数、容器元素和提示词，右侧使用相同画布编排每个元素的执行步骤，可拖动节点和调整接线。
并发数作用于容器元素，同一元素内按依赖顺序串行执行，支持 `{{item}}`、`{{index}}` 和 `{{total}}`。
新建循环提供“分析问题 → 执行任务 → 验证结果”；已有执行区若为单个内嵌 flowchart，直接编辑其中节点。
已有散文、tasklist、命令和 flowref 组合完整保留在一个执行节点内，可继续添加节点；未修改编排时保持原文，
修改后将内嵌 flowchart 写回 loop 的 `## 执行`，保留容器、提示词和技能配置，并自动扩宽嵌套围栏。
配置与画布一起校验、保存；可切换完整 loop 围栏源码，取消不写回。运行中的循环保持只读。

仅调整循环参数时，右键“插件设置”：循环队列每行填写一项路径、名称或 URL，选择 queue（先进先出）、stack（后进先出）或 list（按序遍历），
设置并发数和每项提示词后保存即可。队列和提示词仍写回原有 `## 容器`、`## 提示词`，执行节点保持原样。
设置页与“围栏正文”可来回切换，输入会同步；无效队列或正文会保留草稿并提示修正。

**loopref 引用循环：**先在「AI 配置 → 预定义工作流」保存循环，再在工作区插入：

````markdown
```loopref { name: "批量验证", id: "本次回归" }
```
````

省略本次参数时沿用模板；覆盖列表与并发数、补充目标可写为：

````markdown
```loopref { name: "批量验证", id: "兼容性检查", items: ["E:/repos/app-a", "E:/repos/app-b"], concurrency: 2 }
只检查兼容性，修改后运行测试并记录结论。
```
````

`items` 为非空字符串列表，`container` 可设 queue/stack/list。正文追加到模板提示词；执行节点始终由模板定义。
右键「插件设置」可在同一窗口编辑本次循环队列、并发数、容器、调用 id 和补充提示词；队列、并发数留空则沿用模板。
「设置提示词」可直接编辑本次补充目标；它只作用于当前引用，追加到模板提示词。
手写单个引用可省 id；同一循环多处引用必须使用不同 id，完整复制同一引用后也应修改 id。
引用可以放在普通正文或 tasklist 任务内。循环内再次嵌套 loop/loopref 仍不支持，预览会明确提示。

把一条**工作流**写成流程图形状：每个节点是一件事，节点带状态，
状态决定它**要不要提交给 AI**，也决定它在页面上长什么样。

**定义写在参数区，正文只放节点与边：**

````text
```flowchart { name: "发布流程", direction: "TD" }
[✓] fix: 修复登录 Bug
    已完成，仅作背景参考

[▶] test: 补充单元测试

[] release: 打 release 分支
    这条命令由宿主本地执行，不交给 AI：

    ```gitbash
    npm run build
    ```

fix --> test
test --> release
```
````

> 注意上面是**四反引号**外层围栏（因为正文里嵌套了 ` ```gitbash `）——见 3.1 的嵌套规则。
> `name` 可省（`` ```flowchart `` 仍是合法流水线，只是**不能被引用**）。

**这张围栏本身只是「定义」**：它渲染成一个**折叠的只读节点列表**，
**不画节点图、没有状态下拉框、没有 ▶**。名字/结构/默认状态写在这里，
**每次调用的真实状态存在调用处**（`flow_status` 清单，见 4.9）——同一流水线被多个任务引用时，
各自的进度**互不干扰**。

点**调用处**块头部的 **▶ 执行流程**（或任务卡片上那颗）后，**宿主**按 `-->` 的顺序
**逐节点**起 AI run —— 每个节点一次独立调用、只做当前节点，节点之间共享同一会话；
每跑完一个节点，状态写回**该调用处**的清单。

#### 4.7.1 语法

**参数区（推荐，见 3.1 规则 2）：**

| 参数 | 含义 |
|---|---|
| `name` | 流水线**引用名**，`flowref` 与调用处的 ▶ 都按它定位。可含中文与空格（引号包裹） |
| `direction` | 图方向：`TD` / `LR` / `RL` / `BT`，仅作展示 |

不写参数 = 无名流水线（照常解析渲染，但**不能被引用**）。

**图声明 / 标题（正文里，可选）：**

| 写法 | 含义 |
|---|---|
| `graph TD` / `flowchart LR` | 图方向（覆盖参数区，方便直接粘贴 mermaid） |
| 首个非节点行 | 流水线标题（展示用，与 `name` 是两回事） |
| `%% 任意文字` | 注释，整行忽略 |

**节点定义行：**

```
[状态] 节点名称: 任务描述
 ↑可选    ↑        ↑ 冒号后到围栏结束 = 任务描述（多行）
```

**命名规则：**

| 部分 | 说明 |
|---|---|
| `[状态]` 在最前面（可省） | 单字符状态标记，省略 = 未开始。空 `[]` 也合法 |
| `节点名称` | **冒号之前**的部分。字符集分两档：<br>• **写了中括号**（`[✓]打包: ...`）→ 放宽到 `[^\s\[\]{}:]+`，**中文可用**<br>• **裸定义**（`适配补全: ...`）→ 仍只允许 ASCII `[A-Za-z_][A-Za-z0-9_-]*`，中文不算节点 |
| `:` 后 = 任务描述 | 到下一个节点定义行 / 边行 / 围栏结束，多行。渲染进载荷（悬浮/点击才看），节点上不显示 |

> **记忆口诀**：`[]` 是状态、**冒号前是名称**、冒号后是描述。节点图上只显示名称。

- **为什么裸定义不放宽中文**：冒号在中文里太常见，没有中括号显式声明时，`注意: 别搞错`
  这类散文会被当成新节点、把内容切碎。要中文名称就写中括号：`[✓]适配补全: 内容`。
- **边行两端 id 一律可中文**（与是否带中括号无关）：`适配补全 --> 修复文档 --> CodeCheck`。
- 中括号**必须在名称之前**；`A[✓]` 这种旧写法不再识别，整行当正文。
- 中括号里若不是单个状态字符（如引用式链接 `[链接]: http://x`），该行不算节点。
- 内容支持多行，直到下一个节点定义行/边行；正文里的代码围栏受保护，不会变成节点或边。

**引用一条流水线（`flowref`，替代 `@FLOW`）：**

写在同一文档的任务正文里（`####` 任务列表章节或 ` ```tasklist ` 围栏内都可以）：

````text
```tasklist
- [ ] 按上面的流程完成 flutter_2d_amap
  ```flowref { name: "适配补全流程" }
  ```
```
````

- `flowref` 是**整块语法**（替代原「整行 `@FLOW`」），参数区 `name` 即流水线名，可含中文与空格。
- 该任务卡片上会多一颗 **▶ 执行流程** 按钮，效果与流水线块头部那颗完全相同。
- `flowref` 块**整块剥离、不进 AI 提示词**（避免 AI 一口气把整条流水线做完、与宿主执行器打架）。
  没写 `flowref` 的任务正文与以前**逐字节一致**，行为不变。

**状态（五态，与任务列表同一套 key）：**

| 状态 | 规范写法 | 兼容别名 | 标签 | 是否提交 AI |
|---|---|---|---|---|
| 未开始 | `[] A: ...`（括号可为空） | — | 未开始 | ✅ 提交 |
| 正在进行 | `[▶] A: ...` | `[~]` / `[⏳]` | 正在进行 | ✅ 提交 |
| 阻塞 | `[!] A: ...` | `[⛔]` | 阻塞 | ✅ 提交 |
| AI完成 | `[🤖] A: ...` | `[A]` / `[a]` | AI完成 | ❌ **不提交** |
| 完成 | `[✓] A: ...` | `[x]` / `[X]` / `[✔]` / `[√]` | 完成 | ❌ **不提交** |

- 状态标记必须是**单字符**；写回文件时一律用规范字符。
- 从下拉框直接选目标状态（不用循环点），改完**立即写回**（定义处改定义行、调用处改清单行，见 4.9）并保存。

**边（推进的唯一依据）：**

| 写法 | 含义 |
|---|---|
| `A --> B` / `A -> B` | B **依赖** A（按依赖顺序推进） |
| `A -.-> B` | 虚线边（语义相同，仅视觉） |
| `A ==> B` | 粗边（语义相同，仅视觉） |

边行是**整行只有 id 与箭头**的行，可串成链（`A --> B --> C` 拆成两段）。

> **声明只负责「定义内容」，推进次序一律由 `-->` 决定。** 投递给 AI 时按依赖做**拓扑排序**
> （同层按声明顺序，有环时环内按声明顺序收尾，不会死循环）。

- 自环（`A --> A`）直接丢弃；重复同向边只留一条。
- 只在边里出现、从未定义的 id 会自动补成**未开始的普通节点**（mermaid 同款行为）；这类节点
  文件里无处写状态，**状态下拉框禁用**（灰掉 + 悬停提示）。
- 边行之后、不再属于任何节点的文字进 `chart.loose`，**不静默丢弃**，渲染在流水线块尾部。

**节点正文（= 任务描述）：**

定义行之后、下一个节点定义行/边行之前的内容都算该节点的正文（markdown，可含表格、引用、代码围栏）。

| 属性 | 含义 |
|---|---|
| `node.id` | 节点名称（渲染在节点上的那行字） |
| `node.description` | 任务描述全文 = 冒号之后的全部内容（载荷用这个） |
| `node.headline` | 描述首行（AI 投递摘要用） |
| `node.detail` | 描述去掉首行后的部分 |

#### 4.7.2 执行方式

| 场景 | 谁来执行 | 怎么触发 |
|---|---|---|
| **▶ 执行流程**（推荐） | **宿主串行 + AI** | 宿主按 `-->` 顺序**逐节点**起 AI run，每节点一次独立调用 |
| 正文里嵌套了 exec 围栏（如 ` ```gitbash `） | **本地（不经 AI）** | 点节点正文里的 ▶ 执行按钮，命令进本地终端 |

**流程定义、`flow_status` 清单、`flowref` 块 —— 三者整段剥离、一概不进提示词**：
▶ 执行流程时每个节点收到的提示词**只含当前节点**，完整流程/其他节点不出现在里面。
本地执行节点只把**命令首行**列出来并标注「宿主直接跑，不要你执行」，命令原文不进提示词。

**▶ 执行流程 —— 宿主逐节点串行：**

点一下按钮（**调用处**块头部 / 引用它的任务卡片，两处等价），宿主就：

1. **先物化本调用处的状态清单**（`flow_status` 块不存在则按定义括号里的默认值建一块，
   并把装它的载体围栏自动升到 4 反引号，见 4.9）；再按 `-->` 的拓扑序算出**待跑节点**；
   `AI完成`/`完成`、本地执行、没有定义行的节点**跳过**并各记一行日志。
2. 对每个节点依次起一次 AI run —— 提示词带**当前节点**的任务描述、**本次目标**与**上一个节点的结论**
   （首节点写「本节点是第一个」），并约束「本次只做当前节点」；**不列完整流程**。
3. 节点跑完 → **该调用处清单**里这一行写成 `[🤖]`，预览**就地**变紫（滚动位置不丢）→ 再起下一个。
4. 中途按「停止」→ 立即中断，**该节点不会被标成 AI 完成**（保持「正在进行」）。

- **本次目标**默认合并：所属任务的普通正文 + 当前 `flowref` 的私有提示词 + AI 输入框补充要求。
  任务按流水线名和任务标题精确命中，未命中不回退其他任务；普通段落中的引用继承所在步骤正文。
  共享正文过滤其他插件围栏，保留文本、表格、链接和普通代码示例。都为空时才使用流程标题。
- **节点之间共享同一会话**（resume 续接）；整条流水线的**系统提示词只算一次**。
- 起跑前**预检提示词长度**：超预算直接停下并说明。
- 节点边界上若有任何变化（切了步骤、改了围栏）→ 下一个节点**不启动**，日志说明原因。
- **重名流水线拒绝执行**（提示改名），不是猜一条。

#### 4.7.3 渲染效果

渲染成**左→右分层的流程图**：节点是圆形，圆下是**节点名称**（加粗），名称下是灰色状态行
（**只显示名称，不显示任务描述**）；默认沿用 MarkdownPreview 原有的对称贝塞尔画法：对齐的节点直线相连，
分叉和汇合使用两端对称、平滑过渡的曲线，不额外添加拱弧。编辑器和工作页共用布局及连线几何，只有会穿过节点或文字时才启用绕行。
`core/md_plugins/flowchart_layout.py` 只提供无浏览器时的确定性种子坐标，曲线边界统一用于画布范围与点击命中。

| 状态 | 圆形外观 |
|---|---|
| 未开始 | 浅灰空心圆 |
| 正在进行 | 蓝底 ▶ + **脉冲光圈动效** |
| 阻塞 | 红底 `!` |
| AI完成 | 紫底 🤖 |
| 完成 | 绿底白 ✓ |

> 这套渲染**只出现在调用处**（`flow_status` 块）。定义围栏只给折叠的只读节点列表。

**节点内容默认不显示**，靠交互调出：

- **悬浮**节点 → 跟随浮层（`.flow-popover`，`pointer-events:none`）；
- **点击**节点 → 内容**移进**本块下方详情区（`.flow-detail`），再点同一节点或 ✕ 收起。

**▶ 执行流程**按钮在**块头部**（`.flow-header`），不在载荷里 —— 载荷会被克隆/搬移，按钮放进去会重复。
按钮态（`执行中 2/5` / `✅ 已完成` / `⛔ 已中断`）由宿主**就地**切换，不整页重渲。

#### 4.7.4 在 WorkNode 里怎么用

1. 把 ` ```flowchart { name: "..." } ` 围栏写进**步骤内容** —— 这是**定义**，渲染成折叠只读节点列表。
2. **绑定到任务**：在任务正文里写 ` ```flowref { name: "..." } ``` `。
3. **跑整条流水线**：点调用处块头部的 **▶ 执行流程** → 打开 AI 协助弹窗，选择模型、权限、技能、工具及是否使用代码图谱（默认关闭）→ 点“开始执行”后，宿主逐节点起 AI run。补充要求可留空，关闭弹窗取消执行；后续节点沿用本次确认的配置。循环围栏的 AI 执行也走同一弹窗。
4. 预览区里**悬浮/点击**节点看内容；状态下拉框直选目标，改完立即写回**该调用处清单**并保存。
5. 正文里的 ` ```gitbash ` 等嵌套围栏渲染成可折叠 + ▶ 执行代码块，点 ▶ 在本地终端执行。

#### 4.7.5 Python API

```python
from core.flowchart import (
    parse_flowchart_fences,              # (markdown) -> list[FlowChart]
    parse_flowchart_content,             # (围栏正文, name=...) -> FlowChart
    extract_flowchart_fences,            # (text) -> [(名称, 正文)]
    find_flowchart_by_name,              # (text, 名称) -> FlowChart | None
    render_pipeline_for_node,            # (chart, node, ...) -> 单节点提示词
    resolve_pipeline_goal,               # (text, chart, typed_input="", task_title="") -> 本次目标
    tasks_for_ai,                        # (editor_text) -> list[TaskEntry]（剥离 flowref + flow 围栏）
    strip_flowchart_fences,              # (text) -> 剥离全部定义围栏
    # —— 调用处状态（flow_status，见 4.9）——
    extract_flow_states,                 # (text) -> list[FlowState]
    find_flow_state,                     # (text, name, task_title="") -> FlowState | None
    update_flow_state_in_text,           # (text, name, task_title, node_id, status) -> 新文本
    build_flow_state_fence,              # (name, chart, task_title="", entries=None) -> 清单围栏文本
    insert_flow_state_fence,             # (text, name, task_title, block) -> 新文本（幂等）
    FLOW_STATUS_ALL, FLOW_STATUS_LABEL, NOT_SUBMITTED_STATUSES,
)
```

---

### 4.8 flowref —— 流水线引用（替代 `@FLOW`）

**为什么要有这个插件**：原系统用裸指令 `@FLOW 名称`（整行语法，游离于围栏体系外）做引用。
重构后所有增强能力都是围栏，`flowref` 把「任务 ↔ 流水线」的绑定也收进围栏。

**形式：**

````text
```flowref { name: "适配补全流程" }
```
````

- 参数区 `name` = 要引用的流水线名（与 `flowchart { name: "..." }` 对应）。
- 可嵌在 `tasklist` 正文、普通 markdown 段落、`####` 章节中。
- 渲染为一个轻量占位块（或直接为透明元素），主要作用是**给宿主提供绑定关系**。
- **整块剥离，不进 AI 提示词**。

**围栏正文 = 私有提示词（可选）：**

````text
```flowref { name: "适配补全流程" }
本次只适配 List 组件，Dialog 留给下一轮
```
````

- opener 与 closer 之间写了内容，就是该调用处的**私有提示词**：执行时与所属任务的
  普通正文、点击时 AI 输入框里的补充要求一起作为「本次目标」传给流水线。
- **私有性**：写在哪条 `flowref` 里就只归那个调用处——同名流水线的其它任务/
  引用不共享（`flowref_private_prompt` 按 `(name, task)` 双维精确匹配）。
- 正文要放代码围栏时，本围栏外层用 4 个反引号（嵌套规则与 4.7 相同）。

**迁移对照：**

| 旧 | 新 |
|---|---|
| `@FLOW 适配补全流程`（整行裸指令） | ` ```flowref { name: "适配补全流程" } ``` ` |

---

### 4.9 flow_status —— 调用处的状态清单（状态跟随调用）

**一句话**：定义（4.7）只说「这条流水线长什么样」，状态是**每次调用各自一份**，
存在调用处的 `flow_status` 清单里 —— 同一流水线被 N 个任务引用，就有 N 份独立进度。

**参数区声明归属：**

````text
```flow_status { name: "适配测试流程", task: "按流程完成 flutter_2d_amap" }
- [🤖] 适配补全
- [▶] 修复文档
- [ ] CodeCheck
```
````

- `name` = 流水线名；`task` = 引用它的任务标题。**二维选择器** `(name, task)` 唯一定位一份清单。
- 不写 `task` = 这是该流水线的「默认/唯一」调用处。

**同一流水线被两个任务引用：**

````text
```tasklist
- [ ] 按流程完成 A
  ```flowref { name: "适配测试流程", task: "按流程完成 A" }
  ```
- [ ] 按流程完成 B
  ```flowref { name: "适配测试流程", task: "按流程完成 B" }
  ```
```

两份清单各自独立：A 的节点已是「AI完成」，B 仍是「未开始」，改一边不影响另一边。

#### 4.9.1 清单行语法

- 每行 `- [状态字符] 节点名`，与**任务列表完全同一套**五态与别名。
- 节点名 = 定义行冒号**之前**的名称（中文节点要用中括号写定义，见 4.7.1）。
- **AI完成 / 完成** 的节点不提交给 AI（`NOT_SUBMITTED_STATUSES`）。
- 清单缺失时的初值 = **定义括号里的状态**；首次点 ▶ 时按定义播种，不假设任何进度。

#### 4.9.2 渲染

调用处渲染成 `.flow-block.flow-call-site[data-flow-name][data-flow-task]`，内含：

- **节点图**（与 4.7 同一套渲染：圆 + 名称 + 贝塞尔边 + 浮层 + 详情区）
- **状态清单**（`.flow-status-item[data-node-id]` + `select.flow-toggle`）
- **▶ 执行流程** 按钮

**图与清单是同一份状态的两个视图**：在任一处改状态，另一处**就地**同步（不整页重渲）。
下拉框的选项顺序/标签经 `@@FLOW_STATUS_ORDER@@` / `@@FLOW_STATUS_LABELS@@` 哨兵由 Python 注入，
不在 JS 里硬编码。

**拿不到同名定义时优雅降级**：仍渲染 `flow-call-site` 块（清单可编辑），只是没有图，并给一行提示。

#### 4.9.3 写回规则（R1–R3）

预览改下拉框 → `onFlowStatusChange` → 宿主写回编辑区文本：

- **R1** 只改目标行，`splitlines(keepends=True)` 保住行尾换行；
- **R2** 该行缺失（定义里新加了节点）→ **追加到闭合围栏之前**，绝不失败；
- **R3** **整个清单块不存在** → 文本原样返回 → 调用方返回 `False` → 执行器**中断**（不假装成功）。

#### 4.9.4 反引号方向（易踩）

清单块要能装下嵌套的 ` ```gitbash ` 等围栏，所以**清单块本身恒用 3 个反引号**；
装它的载体（如 `tasklist`）必须**升到 4 个或更多**。实测：

- **外 3 / 内 4 → 外层被内层截断**（正则层也救不了）；
- **外 4 / 内 3 → 正确**。

宿主在点 ▶ 物化清单、以及右键「添加插件 ▸」插入 `flow_status` 模板时，会**自动把载体围栏
从 N 升到 N+1**（已升过则不动），无需手改。

#### 4.9.5 会话与续接（.worknode/flow_runs/ 哈希文件夹）

流水线的 AI 会话**独立于项目主线会话**，持久化在 `.worknode/flow_runs/<hash>/`：

- **哈希键** = `sha1(流水线名 + "\n" + 任务标题)` 前 12 位 —— 每条 `(名, 标题)` 组合一个文件夹。
- 文件夹布局：`session.txt` / `fingerprint.txt`（定义结构指纹） / `meta.json` / `nodes/<节点id>.md`。
- **节点间链式续接**：每节点 run resume 上一节点的会话 id。
- **中断/重启后再点 ▶**：已完成节点照旧跳过，从盘上结论获得**前序上下文 seed**。
- **定义改了**：指纹失配 → **只重置会话**，节点结论保留（按节点 id 键控）。
- **改名 = 重新执行**：流水线名或任务标题改了 → 新哈希 → 新文件夹。

### 4.10 web —— 网络请求（当前实现 http / https）

把一次网络请求写成围栏：协议、地址、方法、解析配置写在参数区，正文是请求体。渲染成「▶ + 请求行」的可折叠块，点 ▶ 在预览内部发送（不占终端），结果块显示在请求块下方：状态行、响应头、按解析配置排版的响应体；完整输出落 `.worknode/output/exec_*_web.log`。

````text
```web { protocol: http, method: GET, address: "192.168.1.100:8080/api/status", format: json, select: "$.data" }
```

```web { protocol: https, method: POST, address: "https://device.example.com/api/report", headers: ["Content-Type: application/json", "Authorization: Bearer 你的令牌"], timeout: 10 }
{"device": "camera", "result": "pass"}
```
````

示例里的「你的令牌」要换成真实令牌，**不要带尖括号或引号**：`Authorization: Bearer <令牌>` 这种占位符写法留在围栏里会被判参数有误（预览显示红色错误块、不发请求），不再让服务端回一句看不出原因的 401。

| 参数 | 说明 |
|---|---|
| `protocol` | `http` / `https`；省略时取地址里的协议，都不写按 `http`。`mqtt` / `tcp` / `udp` 等留了参数位，写了会提示暂未实现 |
| `address` | 必填：完整的 URL，或 `IP:端口/路径` |
| `method` | `GET`（默认）/ `POST` / `PUT` / `PATCH` / `DELETE` / `HEAD` / `OPTIONS` |
| `headers` | 请求头列表，每项 `"名称: 值"`；认证头的值直接写令牌，不带尖括号 / 引号 |
| `timeout` | 超时秒数，默认 30 |
| `verify` | https 是否校验证书，默认 `true`；设备用自签名证书时写 `false` |
| `redirects` | 是否跟随跳转，默认 `true` |
| `proxy` | 是否走系统 / 环境变量里的代理，默认 `false`（局域网设备直连） |
| `format` | 响应按什么解析：`auto`（默认，看 Content-Type）/ `json` / `csv` / `text` |
| `select` | JSONPath，只显示命中的部分，如 `$.data`、`$.list[?(@.status == "在线")]` |
| `fields` | 输出字段，每项 `"标签: JSONPath"`（冒号前面是标签，模板里用它引用）；取到一组记录后按 `layout` 排版 |
| `layout` | 输出版式：`table`（默认，表格）/ `list`（逐条）/ `custom`（按 `template` 排）；写了 `template` 就按自定义 |
| `template` | 条目模板：每条记录照它输出一遍，`{{标签}}` 换成这条记录里该字段的值；一行写一个字符串，多行写成列表（每项一行），行首缩进保留 |
| `cell_width` | 表格版式的单元最宽多少列（汉字算 2），默认 40，超出的截断加 `…`；`0` = 不截断 |
| `output` | 项目内的相对路径。写了就把**完整响应体**（未解析、未截断）另存到这个文件——内容多、或者要把结果留作产物时用 |
| `name` | 块标题里显示的名称 |

行为：

- **请求体原样发送**，发送前可以在预览里直接改（点 ▶ 用的是改过的内容）；没有请求体时正文留空。
- **解析**：`select` 命中单个值显示 JSON、字典列表显示成表格、标量逐行；`fields` 每列一个 JSONPath，只命中一个值的列在每行重复，没有取到值的列留白并说明；CSV 响应按表格显示；二进制内容只显示大小和类型；响应体超过 6 万字符只显示前面一部分并注明。
- **输出版式**：同一组输出字段可以换一种排法，由 `layout` 决定。`list` 是**逐条**：一条记录一个条目，每个字段一行「标签: 值」，长内容不截断，评论、描述这类长文字用它比表格清楚：

  ```web { address: "https://api.gitcode.com/api/v5/repos/团队/仓库/pulls/18/comments", fields: ["评论人: $[*].user.name", "类型: $[*].comment_type", "时间: $[*].created_at", "评论内容: $[*].body"], layout: list }
  ```

  ```text
  - 评论人  : myxuan475
    类型    : pr_comment
    时间    : 2026-11-30T13:23:46+08:00
    评论内容: start build
  ```

  要自己排就写**条目模板** `template`：每条记录照模板输出一遍，`{{标签}}` 引用输出字段（标签就是 `fields` 里冒号前面的那一段），多行写成列表：

  ```web { address: "https://api.gitcode.com/api/v5/repos/团队/仓库/pulls/18/comments", fields: ["评论人: $[*].user.name", "时间: $[*].created_at", "评论内容: $[*].body"], template: ["### {{评论人}}（{{时间}}）", "{{评论内容}}"] }
  ```

  这两种排法本身就是 Markdown（逐条是列表，上面这个模板是标题加正文），在结果块点 📋 复制进文档可以直接用。占位符写错了（不是 `fields` 里的标签）、选了自定义却没填模板，保存和测试时都会提示。
- **内容多的时候**（用户原话「内容过多时，如何输出，也要提供配置」）由 `cell_width` 和 `output` 两个参数控制：表格里长评论这类内容默认截到 40 列，想看全就写 `cell_width: 0`（或给一个更大的宽度）；整份响应太大时，块里和落盘日志里都只有前 6 万字符，要完整的写 `output: ".worknode/output/comments.json"`，收到的响应体原样另存一份，结果第一行写明存在哪里。只有预览里点 ▶ 才会另存；两个对话框里的测试请求不写文件，结果里会说明。
- **复制**：结果块标题行的 📋 复制这块结果里显示的输出全文（命令围栏的结果块同样有这颗按钮）；两个对话框的测试结果页有「📋 复制」，勾了「原始响应」复制的就是原始响应。
- **状态行**：2xx ✅、3xx ⚠️、其余 ❌，带耗时；连接失败、超时分别提示。执行器约定的退出码：2xx 为 0，其余为 1。
- **打码**：响应头里的 Authorization、Cookie、token、密钥等在结果和日志里都换成 `****`；请求头和请求体是文档里写的内容，原样保留。
- **停止**：⏹ 立刻取消在途的请求，不用等接口返回。
- **写错了显示红色错误块**：未实现的协议、未知参数、无效的 JSONPath 等都在这里提示。
- 与命令围栏共用同一个串行执行队列（一条在跑，其余排队）；只响应用户点击，不交给 AI 执行，也不进 AI 的提示词。

**调试请求**（2026-12-03，用户原话「我配好了参数之后，我需要测试一下通不通啊，需要调试啊」）有两个入口，发出去的请求、显示的结果完全一样：

- **已有 web 块**：右键块 →「插件设置」，对话框标签栏右上角有「🧪 测试请求」。「参数设置」页按字段列出全部参数（协议 / 方法 / 地址 / 请求头 / 超时 / 证书 / 跳转 / 代理 / 响应格式 / `select` / 输出字段 / 输出版式 / 条目模板 / `cell_width` / `output` / 名称），请求体在「内容」页；点「🧪 测试请求」按当前输入（含没保存的改动）真发一次，结果占「测试结果」页。地址写的是 `https://…` 时「协议」自动跟着改。参数写错时「保存修改」也不会关窗（原因显示在窗口底部），和 loop 一致。
- **新加块**：右键「添加插件 ▸ web」的引导对话框里，预览区上方右端有同一颗按钮，结果占预览区第三页。

结果页显示执行器给出的状态行（如 `✅ HTTP 200 OK · 0.12 秒`）和完整输出（请求行、响应头、按解析配置排版的响应体，或连接失败 / 超时的原因）。请求在途时按钮是「⏹ 停止」（这时再点一次是停止，不是用改过的参数重发）；勾上「原始响应」切换成未解析的响应全文，不会重发。测试不会保存修改、不会插入围栏，也不会落日志文件。注意 POST / PUT 等会真的执行，和预览里点 ▶ 一样。

**接口报错时（非 2xx）**：响应体是接口对这次请求的说明，原样显示，不按 `select` / `fields` 取值——否则只剩「（没有匹配的数据）」，看不到接口说了什么；401 / 403 / 404 另补一句排查方向，401 / 403 还会写明这次请求的认证头长什么样（如 `Authorization: token <24 字符>`、`Bearer <26 字符，两头带着引号>`，只给关键字和长度，不给值本身）。例如带错令牌请求 GitCode，会看到接口的 `{"message": "401 Unauthorized, Please check whether the current request carries an invalid token. …"}`、「提示：检查请求头里的认证信息…」和「本次请求的认证头：…」三部分。

---

## 5. Python API 参考

### 5.1 `PluginContext`

```python
@dataclass
class PluginContext:
    project_path: str = ""      # 项目根目录：解析 output/lesson 相对路径
    lesson_path: str = ""       # 经验目录：lesson 插件加载外部 .md
    code_blocks: list | None = None  # exec 插件按序登记的命令表（默认空 list）
    state: dict = field(default_factory=dict)  # 文档级共享状态
    args: dict = field(default_factory=dict)    # 【改】围栏参数区解析后的 dict（不再是无结构字符串）
```

- 全部字段有默认值，可零参数构建、独立运行。
- **`args` 现在是 `dict`**：框架解析完 `{...}` 参数区后注入，插件直接 `args.get("name")` 取值，
  不再需要自行切分字符串。
- `args` 是**当前围栏**的参数；同一 ctx 会被嵌套渲染复用，插件 `render` 必须在函数开头立即取用，
  不要存着以后再用。
- `code_blocks` 是 exec 索引的载体：第 N 个 exec 围栏按 `len(code_blocks)` 取索引。

### 5.2 关键函数

```python
extract_plugin_fences(md, ctx, token_spans=None) -> (prose, [(token, html), ...])
# 单次正则扫描；已注册围栏 -> "<!-- MDPLUGIN_N -->"，未注册围栏原样保留。
# token_spans：可选收集器，追加 (start, end) 偏移；「双击就地编辑」靠它对回源码围栏。

restore_plugin_tokens(html, tokens) -> html
# 单次正则 sub；把 token 还原回插件 HTML；兼容 markdown 库把注释包进 <p>

render_markdown(md, ctx, extensions=None) -> html
# 端到端：extract -> md_lib.markdown(prose) -> restore
```

### 5.3 注册一个自定义插件

```python
from core.md_plugins import MarkdownPlugin, PluginContext, register

def render_todo(content: str, ctx: PluginContext) -> str:
    lines = [f"<li>{line}</li>" for line in content.strip().splitlines() if line.strip()]
    return f'<details><summary>📋 TODO</summary><ul>{"".join(lines)}</ul></details>'

register(MarkdownPlugin(
    name="todo",
    render=render_todo,
    param_schema={...},   # 可选：声明参数 schema，框架据此校验/提示
    aliases=("my", "custom"),
))
```

注册后，` ```todo\n ...\n``` ` 即会走 `render_todo`；`render_markdown` / `extract_plugin_fences` 自动识别。

---

## 6. 迁移对照表（旧 → 新）

| 旧 | 新 | 说明 |
|---|---|---|
| `@LESSON my-exp(param=ohos)` | ` ```lesson { name: "my-exp", param: "ohos" } ``` ` | 参数进参数区 |
| `@OUTPUT .worknode/out/x.md` | ` ```output { path: ".worknode/out/x.md", show_title: false } ``` ` | 合并 output/output_show |
| `<!-- @OUTPUT_SHOW x.md -->` | ` ```output { path: "x.md" } ``` `（默认带标题） | 同上 |
| ` ```wsl\n cmd\n OUT: path ``` ` | ` ```wsl { output: "path" }\n cmd\n``` ` | 元数据出正文 |
| `@FLOW 适配补全流程` | ` ```flowref { name: "适配补全流程" } ``` ` | 围栏化，入体系 |
| ` ```flowchart_ai 名称\n` | ` ```flowchart { name: "名称" }\n` | 参数结构化；插件名缩短 |
| ` ```flow_status 名称 \| 任务\n` | ` ```flow_status { name: "名称", task: "任务" }\n` | 去掉 `\|` 分隔 |
| ` ```output_show\n path\n``` ` | （合并进 `output`） | 减少插件数量 |
| ` ```flowchart\n`（别名） | 保留为 `flowchart` 的别名 | 向后兼容 |

> 旧语法**继续保留、同一份实现**，不会破坏已有 `schedule.md`；新内容建议写新形式。

---

## 7. 场景案例

### 场景一：标准工具里优雅降级

对 Typora / GitHub / VS Code 预览而言，下面这段只是**普通代码块**，内容完整可读：

````text
```wsl
git status
```
````

在 WorkNode 里，它变成**带「▶ 执行」按钮的可折叠代码块**。同一份文本，两边都能舒服展示。

### 场景二：外部项目 import 复用

```python
from core.md_plugins import PluginContext, render_markdown

ctx = PluginContext(project_path=".")
html = render_markdown('```wsl { output: "out/lint.log" }\nnpm run lint\n```', ctx)
# html 含 <div class="collapsible-code-block"> ... <button onclick="onExecClicked(0, 'wsl')">▶ 执行</button>
```

### 场景三：完整流水线示例（新语法）

````text
```flowchart { name: "发布流程", direction: "LR" }
[] 适配补全: 按 flutter_supplement 检测并补全用例
[] 修复文档: 依次跑 flutter-fix, flutter-md
[] CodeCheck: 静态检查
[] release: 打 release 分支

适配补全 --> 修复文档 --> CodeCheck --> release
```

```tasklist
- [ ] 按上面的流程完成 flutter_2d_amap
  ```flowref { name: "发布流程", task: "按上面的流程完成 flutter_2d_amap" }
  ```
```
````

### 场景四：自定义插件

```python
from core.md_plugins import MarkdownPlugin, register

def render_todo(content, ctx) -> str:
    lines = [f"<li>{line}</li>" for line in content.strip().splitlines() if line.strip()]
    return f'<details><summary>📋 TODO</summary><ul>{"".join(lines)}</ul></details>'

register(MarkdownPlugin(name="todo", render=render_todo))
```

之后 ` ```todo\n 修复 X\n 复测 Y\n``` ` 即被特殊渲染。

---

## 8. 交互与宿主编程提示

插件 `render` **只产出 HTML 片段**，不触碰页面/信号/JS 桥。交互钩子以 `on*` 属性留在 HTML 里，由宿主提供：

| 插件 | 留在 HTML 里的交互钩子 | 宿主需提供 |
|---|---|---|
| `wsl`/`powershell`/`gitbash` | `<button onclick="onExecClicked(index, 'wsl')">` | `onExecClicked(index, terminalType)` |
| `tasklist` | `<select onchange="onTaskStatusChange(this)">` | `onTaskStatusChange(select)` |
| `tasklist`（本地执行 ▶） | `<button onclick="onTaskRunClick(this)">` | `onTaskRunClick(btn)` → 串行执行小括号任务的 exec 围栏 |
| `flow_status` | `<select onchange="onFlowStatusChange(this)">` | `onFlowStatusChange(select)` → `flow_toggle_requested(name, task, node_id, status)` |
| `flow_status`（▶ 执行流程） | `<button onclick="onFlowRunClick(this)">` | `onFlowRunClick(btn)` → `flow_run_requested(name, task)` |
| `flow_status`（节点内容显隐） | `onclick="onFlowNodeClick(this)"` 等 | 纯前端：克隆/移动载荷、移动浮层 |

- 在 WorkNode 里，这些钩子经 `QWebChannel` 的 `_JsBridge` 接到宿主，已内置。
- JS 侧用 `flowOwner(el)` 取归属：先读元素自身的 `data-flow-name`/`data-flow-task`，
  再回退 `el.closest('.flow-block')`。
- 状态**下拉框的选项顺序与中文标签由 Python 侧注入**（`@@*_ORDER@@` / `@@*_LABELS@@` 哨兵），
  **不要在 JS 里硬编码**状态名或「哪些状态不提交」。
- 状态切换 / ▶ 按钮态均走**就地 DOM 修补**，不整页重渲（避免滚动位置跳顶）。

---

## 9. 注意事项与性能

1. **性能约束**：`extract_plugin_fences` / `restore_plugin_tokens` 都是**单次正则扫描**。
   若改成逐项 `.replace()`，大文档（实测 1.7MB）+ 大量围栏时是 O(K·N) 平方级，会冻结 UI。
2. **参数解析统一由框架完成**：插件通过 `ctx.args`（`dict`）取用，不再自行从正文/字符串里抠元数据。
   这避免了「`OUT:` 行混在命令里」「`|` 切分冲突」等历史坑。
3. **嵌套围栏**：外层反引号必须比内层多（4/3、5/4…），方向不能反（「外 3 内 4」外层会被截断）。
   容器类插件（`tasklist`、`lesson`、`flowchart` 节点正文）都用 `render_markdown` **递归渲染**。
4. **依赖清单**：插件包仅需 `markdown` 库 + `core/md_plugins/task_list.py`（纯 stdlib），
   `flowchart` / `flowref` / `flow_status` 另需 `core/md_plugins/flowchart_ai.py`（纯 stdlib）；WorkNode 里零配置。
5. **向后兼容**：所有旧语法（`@LESSON`、`@OUTPUT`、`@FLOW`、`#### 任务列表`、`OUT:` 行等）继续可用，
   与对应新围栏是**同一份实现**，不重复维护。
