# Markdown 围栏插件系统使用指南

> 把 WorkBuddy 的 markdown 增强语法统一成**标准围栏代码块**，零 Qt/WebEngine 依赖，
> 既能在本应用里用，也能被外部工具（Typora、脚本、自建渲染器等）import 复用。

---

## 1. 为什么要有这个系统

历史上 WorkBuddy 为了做出「可执行代码块 / 交互式任务列表 / 经验折叠块」等效果，定义了一堆**非标准语法**：

```text
@LESSON name(param=v)
@OUTPUT path
<!-- @OUTPUT_SHOW path -->
<!-- @INOUT --> ... <!-- @ENDINOUT -->
[ACTION_USE:x] / [ACTION_RESULT:x]
#### 任务列表  +  - [ ] 列表项
```

问题：这些在 Typora / VS Code 预览 / 其它标准 markdown 工具里会被当成**普通文本或 HTML 注释**原样显示，无法带走复用。

本系统把每种增强能力收敛成**一段标准围栏代码块**：

````text
```插件名
内容
```
````

- **没有插件**的标准工具：把它当成普通代码块渲染 —— 优雅降级，内容不丢、不脏。
- **加载了对应插件**的工具/应用：把它渲染成折叠块、执行按钮、交互式任务列表等。

`@` 开头的旧语法**继续保留**（backward-compat 别名），能力与对应围栏插件是**同一份实现**，不重复。

---

## 2. 安装与快速上手

### 2.1 WorkBuddy 内置

WorkBuddy 启动即自动注册全部内置插件，`ui/markdown_preview.py` 渲染时已在管线首步提取插件围栏 —— **无需任何配置**。直接在你的 `schedule.md` 或 AI 输出里写标准围栏即可。

### 2.2 外部项目复用（Python）

`core/md_plugins/` 是**零 Qt 依赖**的纯 Python 包，可整体拷贝进任意工程。

**拷贝清单：**

```text
core/md_plugins/       # plugin.py / builtins.py / process.py / __init__.py
core/task_list.py      # 内置任务列表插件依赖它解析 `- [ ]`（纯 stdlib）
```

**依赖：**

- Python 3.10+
- 仅需 `markdown` 库：`pip install markdown`
- `core/task_list.py` 只依赖标准库（`re` / `dataclasses`）

**一次性渲染：**

```python
from core.md_plugins import PluginContext, render_markdown

md = "```wsl\ngit status\nOUT: .workbuddy/results/git_status.md\n```\n\n" \
     "```tasklist\n任务清单\n- [ ] 装 WSL\n- [✓] 配置代理\n```\n"

ctx = PluginContext(project_path="./")          # 可空：默认值让插件可独立运行
html = render_markdown(md, ctx)                 # -> 完整 HTML 字符串
```

> `import core.md_plugins` 会**自动注册全部内置插件**（`register_builtins()` 在 import 时执行）。

### 2.3 Typora / 其它工具怎么「加载插件」

这些工具通常不支持运行时 import Python 插件，但本系统的设计让双方都受益：

- **目标工具（Typora 等）**：把 `core/md_plugins/builtins.py` 里各 `render_*` 函数**生成的静态 HTML**
  移植为工具的「自定义语法/主题片段」。生成的 HTML 片段本身是标准 HTML，可直接粘贴进
  Typora 的「自定义 CSS / 外观」或其它主题系统。
- **只在 WorkBuddy 里希望正确渲染**：什么都不用做，已内置。

---

## 3. 围栏语法总览

### 3.1 语法硬性规则

```text
```插件名
内容
```
```

- **info string = 插件名**（部分插件有别名）。只允许 `A-Z a-z 0-9 _`，不能含空格 / `-`。
- info string 后**必须紧跟一个换行**再写内容，否则不会被识别为插件围栏（会按普通代码块处理）。
- 正文内**不要再嵌套** ` ``` ` 围栏（与非贪婪正则的约定一致），要展示嵌套代码请改用缩进或转义。
- 未注册的 info string（如 ` ```python ` 或 ` ```json `）**原样保留**，交给标准 markdown 渲染。

> 说明：本文档为了保证示例能在 WorkBuddy 预览里**不被误渲染成插件**，下面的示例展示区
> 一律套一层 ` ```text ` 的“展示外壳”，实际使用时请只保留**内层三反引号**的那段。

### 3.2 插件速查表

| 插件名（别名） | 围栏形式 | 兼容的旧形式 | 渲染 |
|---|---|---|---|
| `exec`（`wsl` / `powershell` / `ps` / `pwsh` / `gitbash` / `git_bash` / `bash`） | ` ```wsl\n cmd \n``` ` | 同现状（本就围栏） | 可折叠 + 执行按钮 + `OUT:` 输出行 |
| `tasklist` | ` ```tasklist\n 标题\n - [ ] 任务\n``` ` | `#### 标题` + `- [ ]` | 交互式任务列表 |
| `lesson` | ` ```lesson\n name(param=v)\n``` ` | `@LESSON name(params)` | 加载外部 `.md`，可折叠 |
| `output` | ` ```output\n path\n``` ` | `@OUTPUT path` | 文件内容可折叠 |
| `output_show` | ` ```output_show\n path\n``` ` | `<!-- @OUTPUT_SHOW path -->` | 文件内容可折叠，带「输出」标题 |
| `inout` | ` ```inout\n IN:\n...\nOUT:\n...\n``` ` | `<!-- @INOUT -->…<!-- @ENDINOUT -->` | IN/OUT 可折叠 |
| `action` | ` ```action\n 摘要\n 内容\n``` ` | `[ACTION_USE:x]` / `[ACTION_RESULT:x]` | 操作结果可折叠 |

---

## 4. 各插件详解

### 4.1 exec —— 可执行代码块（wsl / powershell / gitbash）

把一段命令渲染成**可折叠 + 执行按钮**的代码块。每个终端别名注册为独立插件，是同一个实现的闭包：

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

**OUT 行（可选）**：内容里形如 `OUT: <路径>` 的行不会被当作命令执行，而是在该代码块下方自动显示对应文件内容（可折叠）：

````text
```wsl
npm run build
OUT: .workbuddy/output/build_log.txt
```
````

- 支持别名：`wsl` / `powershell` / `ps` / `pwsh` / `gitbash` / `git_bash` / `bash`。
- `bash` 归到 **gitbash** 终端（与旧行为一致），`ps`/`pwsh` 归到 **powershell**。
- 首个 `OUT:` 行会被从命令中剔除（不执行）；多个 `OUT:` 行可列出多个文件。

### 4.2 tasklist —— 交互式任务列表

首行非空文字 = 标题，其余行按任务列表解析：

````text
```tasklist
📋 任务清单
- [ ] 1. 修复登录 Bug
- [▶] 2. 优化首页加载
- [✓] 3. 清理废弃代码
```
````

**任务状态表：**

| 状态 | 规范写法 | 兼容别名 | 中文标签 |
|---|---|---|---|
| pending（未解决） | `- [ ] 标题`（中括号可为空） | — | 未解决 |
| in_progress（进行中） | `- [▶] 标题` | `[~]` / `[⏳]` | 进行中 |
| ai_done（AI完成） | `- [🤖] 标题` | `[A]` / `[a]` | AI完成 |
| done（已完成） | `- [✓] 标题` | `[x]` / `[X]` / `[√]` | 已完成 |
| blocked（阻塞） | `- [!] 标题` | `[⛔]` | 阻塞 |

- 任务正文 = 该项之后、下一个列表项之前的任意 markdown（表格、代码块等）。
- 已完成 / AI完成 的任务默认折叠正文；统计行只展示非零分组。

> 提示：`##` / `###` 章节目录内的 `#### 任务列表` 形式也保留，二者渲染结果一致。

### 4.3 lesson —— 加载经验外部 `.md`

从 `lesson_path` 目录加载一个 `.md` 文件并渲染成可折叠块，支持模板变量 `{name}`：

````text
```lesson
my-experience
```
````

带参数（文件内 `{{project}}` 会被替换为值）：

````text
```lesson
my-experience(project=ohos)
```
````

- `lesson_path` 由宿主在 `PluginContext` 里传入（WorkBuddy 读 `settings.json` 的 lesson 路径）。
- 未配置 `lesson_path` 或文件不存在时，渲染出一条 `> [⚠️ ...]` 的提示块，不报错。

### 4.4 output / output_show —— 输出文件内容

把某个文件内容渲染成可折叠块：

````text
```output
.workbuddy/output/report.md
```
````

`output_show` 标题固定为「📄 输出: <文件名>」，其余同 `output`：

````text
```output_show
.workbuddy/output/debug.log
```
````

- 相对路径以 `project_path` 为基准；文件不存在时显示 `[文件尚未生成或路径不存在]`。

### 4.5 inout —— IN/OUT 折叠块

````text
```inout
生成补丁
IN:
- ohos 目录下新增 exports
OUT:
- .workbuddy/output/patch.diff
```
````

- 首行是标题；`IN:` 到 `OUT:` 之间的内容为输入区，`OUT:` 之后为输出区。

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

## 5. Python API 参考

### 5.1 `PluginContext`

```python
@dataclass
class PluginContext:
    project_path: str = ""      # 项目根目录：解析 output/lesson 相对路径
    lesson_path: str = ""       # 经验目录：lesson 插件加载外部 .md
    code_blocks: list | None = None  # exec 插件按序登记的命令表（默认空 list）
    state: dict = field(default_factory=dict)  # 文档级共享状态（如 lesson 唯一 id 计数器）
```

- 全部字段有默认值，因此**可零参数构建、独立运行**。
- `code_blocks` 是 exec 索引的载体：第 N 个 exec 围栏按 `len(code_blocks)` 取索引、append 一条记录。
  宿主（WorkBuddy）传入 `MarkdownPreview._code_blocks` 的**活引用**，保证 `onExecClicked(index, ...)`
  的执行按钮索引与实际命令表严格对齐。

### 5.2 关键函数

```python
extract_plugin_fences(md, ctx) -> (prose, [(token, html), ...])
# 单次正则扫描；已注册围栏 -> "<!-- MDPLUGIN_N -->"，未注册围栏原样保留

restore_plugin_tokens(html, tokens) -> html
# 单次正则 sub；把 token 还原回插件 HTML；兼容 markdown 库把注释包进 <p>

render_markdown(md, ctx, extensions=None) -> html
# 端到端：extract -> md_lib.markdown(prose) -> restore
```

### 5.3 注册一个自定义插件

```python
from core.md_plugins import MarkdownPlugin, PluginContext, register

def render_my_plugin(content: str, ctx: PluginContext) -> str:
    return f'<div class="my-plugin">{content}</div>'

register(MarkdownPlugin(
    name="mine",
    render=render_my_plugin,
    aliases=("my", "custom"),   # 可选：额外 info string
))
```

注册后，` ```mine\n ...\n``` ` 即会走 `render_my_plugin`；`render_markdown` / `extract_plugin_fences` 自动识别。

---

## 6. 场景案例

### 场景一：标准工具里优雅降级

对 Typora / GitHub / VS Code 预览而言，下面这段只是**普通代码块**，内容完整可读：

````text
```wsl
git status
```
````

在 WorkBuddy 里，它变成**带「▶ 执行」按钮的可折叠代码块**。同一份文本，两边都能舒服展示。

### 场景二：外部项目 import 复用（把命令渲染成可折叠块）

未安装 Qt/WebEngine 的服务端脚本，把 WSL 命令摘要渲染成 HTML 片段：

```python
from core.md_plugins import PluginContext, render_markdown

ctx = PluginContext(project_path=".")
html = render_markdown("```wsl\nnpm run lint\n```", ctx)
# html 含 <div class="collapsible-code-block"> ... <button onclick="onExecClicked(0, 'wsl')">▶ 执行</button>
```

拿到 `html` 后，可自行拼进模板；`onExecClicked` 由你的宿主 JS 提供（见 §7）。

### 场景三：自定义插件（新增一种折叠语法）

在项目里加一个「TODO 编译清单」围栏，渲染成带标题的折叠块：

```python
from core.md_plugins import MarkdownPlugin, register

def render_todo(content: str, ctx) -> str:
    lines = [f"<li>{line}</li>" for line in content.strip().splitlines() if line.strip()]
    return f'<details><summary>📋 TODO</summary><ul>{"".join(lines)}</ul></details>'

register(MarkdownPlugin(name="todo", render=render_todo))
```

之后 ` ```todo\n 修复 X\n 复测 Y\n``` ` 即被特殊渲染。

### 场景四：旧 `@` 语法迁移到围栏（向后兼容）

旧 `@LESSON` / `@OUTPUT` / `#### 任务列表` 继续可用（不破坏已有 schedule.md）。
新内容建议直接写成围栏，便于拿到其它工具里复用：

| 旧 | 新 |
|---|---|
| `@LESSON my-exp(project=ohos)` | ` ```lesson\n my-exp(project=ohos)\n``` ` |
| `@OUTPUT .workbuddy/out/x.md` | ` ```output\n .workbuddy/out/x.md\n``` ` |
| `<!-- @OUTPUT_SHOW x.md -->` | ` ```output_show\n x.md\n``` ` |
| `#### 任务列表` + `- [ ]` | ` ```tasklist\n 任务列表\n - [ ] ...\n``` ` |

---

## 7. 交互与宿主编程提示

插件 `render` **只产出 HTML 片段**，不触碰页面/信号/JS 桥。交互钩子以 `on*` 属性留在 HTML 里，由宿主提供：

| 插件 | 留在 HTML 里的交互钩子 | 宿主需提供 |
|---|---|---|
| `exec` | `<button ... onclick="onExecClicked(index, 'wsl')">` | `onExecClicked(index, terminalType)` → 找到 `code_blocks[index]` 的命令并执行 |
| `tasklist` | `<select ... onchange="onTaskStatusChange(this)">` | `onTaskStatusChange(select)` → 读 `data-title`/`data-status` 就地更新状态 |

- 在 WorkBuddy 里，这两个钩子经 `QWebChannel` 的 `_JsBridge` 接到 `MainWindow`，已内置。
- 纯静态环境下（Typora 直接粘贴 HTML）按钮/下拉会显示但点了没反应 —— 这是预期：**交互需要宿主 JS**。

---

## 8. 注意事项与性能

1. **性能约束（勿回退）**：`extract_plugin_fences` / `restore_plugin_tokens` 都是**单次正则扫描**。
   如果改成逐项 `.replace()`，大文档（ai_out.md 实测 1.7MB）+ 大量围栏时是 O(K·N) 平方级，会冻结 UI。
2. **exec 每终端别名一个插件**：`render(content, ctx)` 拿不到 info string，无法从内容判断终端类型，
   故每个别名注册成独立插件（闭包固定 `terminal_type`/`lang`），共用同一实现。
3. **嵌套围栏限制**：围栏正文内不再嵌套 ` ``` `（非贪婪正则约定），要演示嵌套代码请用缩进或转义。
4. **依赖清单**：插件包仅需 `markdown` 库 + `core/task_list.py`（纯 stdlib）；WorkBuddy 里零配置。
