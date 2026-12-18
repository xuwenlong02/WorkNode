<img align="right" src="assets/logo.png" width="76" alt="WorkNode 标志">

# WorkNode

**一个会执行的笔记。** 把常用命令、网页请求和 AI 任务写进 Markdown，打开笔记就能点按钮运行。常用操作可以做成 Lesson，反复使用的流程可以交给 AI、脚本和人分工完成。

[**下载 Windows 版**][windows] · [▶ 观看介绍片][play-overview] · [第一次使用](#第一次使用) · [宣传视频](#宣传视频) · [插件设计](#插件设计) · [从源码运行](#从源码运行) · [使用帮助](docs/使用帮助.md)

周五写周报时，从 Excel 筛出自己负责的几行，贴到上周的计划下面，让 AI 逐项核对进度。下周打开同一页，检查清单、整理要求和上次的结论都还在。

## 安装与启动

| 使用方式 | 从这里开始 |
| --- | --- |
| Windows 10 / 11 x64 | 下载 [WorkNode 0.4.1 在线安装包（EXE）][windows]。安装时联网下载运行环境，无需预装 Python。 |
| Android 手机协作 | 按[连接说明](mobile/README.md)准备中转服务，在 Windows 端打开「视图 → 手机协作」，共享项目并批准手机账号。 |
| 源码与打包 | 见[从源码运行](#从源码运行)和 [Windows 安装包](docs/Windows安装包.md)。本地构建的 MSIX 自带运行环境。 |

桌面端默认跟随系统语言。到「设置 → 常用设置 → 界面语言」选择简体中文、繁體中文（台灣）、English、日本語、한국어、Français 或 Deutsch，保存后切换。笔记内容保持原样。

## 第一次使用

先做一页「交付前检查」。这一步只用本地 PowerShell，无需配置 AI 或 GitCode 账号。

1. 在「工作台」首页点 **打开目录**，选一个存有几份文件的文件夹。如果想新建空间，先在「设置 → 常用设置」指定工作目录，再回到首页点 **新建笔记空间**。
2. 在任务树选中一个步骤，切到 **源码**，把下面的内容追加到正文，按 `Ctrl+S` 保存。复制时保留每个代码块首尾的反引号。
3. 切回 **渲染**，点命令旁的 **执行**。核对最近修改的五个文件，再在清单里更新状态。

````markdown
交付前检查

```powershell
Get-ChildItem -File | Sort-Object LastWriteTime -Descending | Select-Object -First 5 Name, LastWriteTime
```

```tasklist { name: "交付清单" }
- [ ] 对照交付要求，检查文件是否齐全
- [ ] 确认文件名、版本和修改时间
- [ ] 打开最终文件，检查内容和附件
```
````

这条命令只列出当前目录里的文件，不会修改它们。清单状态会写回项目的 `.worknode/schedule.md`。也可以右键任务，选「添加插件」，通过表单插入命令或清单。

**让 AI 参与检查。** 在项目的「AI 配置」中设置[服务、模型和权限](#按需接入-ai-和工具)，并完成所选服务的认证。选中任务，点「AI 协助」，勾选「当前任务」和「任务列表」，试试这段提示词。

> 对照这份交付清单，列出当前目录里可能缺少或重复的文件。给出依据，无法从文件名判断的项目留给我确认。只检查，不修改文件。

在「AI 输出」查看执行过程、文件差异和结论。需要人工判断的事项可以通过[待确认卡片](docs/人工处理卡片.md)逐项答复。普通 AI 协助不会自动启动笔记里的 `flowref`。要运行流程，请点对应流程卡片的执行按钮。

## 宣传视频

点击封面或片名播放横版，有竖版的短片可单独选择。视频由 GitCode 托管，使用外部开源播放器 player.html 播放。若提示跳转，选择「继续前往」，等片长出现后按播放键。加载慢时可直接下载 MP4。

| 把工具放进笔记 | 用笔记完成工作 |
| --- | --- |
| [![把两种手机的投屏放进同一页笔记](docs/video/covers/overview.jpg)][play-overview]<br>**[一个会执行的笔记][play-overview]** · 1:14 · [下载 MP4][save-overview]<br>把 Android 和鸿蒙投屏放在同一页，边对照边记录。 | [![从笔记生成周报的 20 秒无声预览](https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/2a87e846-fa0d-4416-b10d-26d835762b2c/promo-example.gif)][play-promo-example]<br>**[从笔记生成周报][play-promo-example]** · 0:20 · [下载 MP4][save-promo-example]<br>「工作产出 → 宣传视频」成片示例，上方是无声预览。 |
| [![在笔记里点击 DevEco 的编译按钮](docs/video/covers/lessons.jpg)][play-lessons]<br>**[把常用操作变成 Lesson][play-lessons]** · 1:01 · [下载 MP4][save-lessons]<br>把编译、签名、安装做成笔记里可以反复使用的按钮。 | [![将周报同步到公司平台](docs/video/covers/weekly-report.jpg)][play-weekly-report]<br>**[周报，从整理到提交][play-weekly-report]** · 1:06<br>[播放竖版][play-weekly-report-portrait] · [下载横版][save-weekly-report] · [下载竖版][save-weekly-report-portrait]<br>概念演示 · 将周报提交到公司平台或通过邮件发送，保存回执。 |
| [![从截图中框选手机投屏和远程终端](docs/video/covers/plugin-design.jpg)][play-plugin-design]<br>**[截一张图，做两个插件][play-plugin-design]** · 0:45<br>[播放竖版][play-plugin-design-portrait] · [下载横版][save-plugin-design] · [下载竖版][save-plugin-design-portrait]<br>概念演示 · 框选投屏和远程终端，从截图生成插件。 | [![三个任务并发执行的时间线](docs/video/covers/task-planning.jpg)][play-task-planning]<br>**[让任务有序并发][play-task-planning]** · 1:10<br>[播放竖版][play-task-planning-portrait] · [下载横版][save-task-planning] · [下载竖版][save-task-planning-portrait]<br>概念演示 · 并发准备五份资料，插入急件后[自动重排计划](docs/任务计划与多任务自动排产需求-未实现.md)。 |

**[周报不必每周重做][play-weekly-report-v1]** · 0:59 · 早期版 · [播放竖版][play-weekly-report-v1-portrait] · [下载横版][save-weekly-report-v1] · [下载竖版][save-weekly-report-v1-portrait]

标有「概念演示」的短片包含规划中的功能。克隆仓库后，用浏览器打开 `docs/video/index.html` 可离线观看全部 7 部短片，其中 4 部支持横竖版切换。

## 常用入口

| 要做的事 | 在 WorkNode 里怎么做 |
| --- | --- |
| 整理周报 | 在「文件」右侧点「工作产出 → Excel 导入」。可打开本地 Excel、导入腾讯文档或金山文档，也可粘贴单元格。在表头勾选要保留的列，筛选行，再点「复制 Markdown」。[在线表格导入的是当次快照](docs/使用帮助.md#324-筛选-excel-并导入-markdown)。 |
| 让 AI 起草周报 | 将表格贴到任务正文，选中任务后点「AI 协助」。试试「按已完成、待跟进、下周计划整理。每条注明负责人和依据，缺少日期的地方标为待确认。」 |
| 制作宣传片 | 在「工作产出 → 宣传视频」输入提示词或写分镜，添加截图，选择横屏或竖屏、旁白和配乐，预览后导出 MP4。 |
| 用手机接着做 | 在 [Android 客户端](mobile/README.md)侧滑选中一个任务，编辑正文、插入围栏或选择模型。任务同步到 Windows，执行请求经电脑端确认后运行，手机可查看日志和结论。 |
| 管理多台设备 | 在「设备管理」连接 ADB / HDC 设备，在工作台点「设备投屏」。涉及真机验收时，可以让 AI 收集截图，再逐项人工确认。[设备与开发助手](docs/设备与开发助手.md) · [人工验收](docs/human-testing.md) |
| 查看 AI 做了什么 | 在「AI 输出」按运行分组查看日志、文件差异和结论。输入 `/context-mirror` 检查上下文，长会话可用「压缩交接」核对摘要后继续。 |
| 释放磁盘空间 | 在「工作台 → 首页 → 占用与清理」查看各项目的磁盘占用，按需清理 AI 辅助文件和临时目录。 |

## 把常用操作留在笔记里

右键任务选择「添加插件」，就能在当前页插入操作。要在多份笔记里复用，可以把步骤保存成 Lesson，或把整段流程保存为预定义工作流。

| 方式 | 适用场景 | 例子 |
| --- | --- | --- |
| `tasklist` | 逐项跟踪状态与结论 | 自测时先记下复现步骤和预期结果，集中交给 AI 分析，查看回填的结论后逐项回归 |
| `powershell`、`web` | 直接执行命令或发送 HTTP 请求 | 列出最近改动的文件，检查服务响应 |
| `lesson` | 给常用命令或操作模板传参 | 在不同笔记中复用同一组编译、签名和安装按钮 |
| `flowchart`、`flowref` | 定义步骤及依赖，在需要的地方调用 | AI 整理资料，脚本生成文件，最后由用户审核 |
| `loop`、`loopref` | 对多个对象重复同一套步骤 | 两份资料同时核对，完成一份就接着处理下一份 |

在「帮助 → 围栏插件使用帮助」查看每种写法和示例。围栏是用反引号包起来的 Markdown 代码块。WorkNode 识别开头的名称，将代码块显示成按钮、清单或流程图。

### 把交付检查做成 Lesson

把前面示例里的 `powershell` 代码块连同首尾反引号保存为 `最近文件/最近文件.md`，放到「设置 → 资源与扩展 → 经验目录」指定的目录下。以后在其他笔记里只需引用它。

````markdown
```lesson { name: "最近文件" }
```
````

例如要把检查范围改成最近十个文件，只需将经验模板里的 `-First 5` 改为 `-First 10`。使用他人提供的 Lesson 前，先确认其中的命令、访问路径和所需权限。

### 让 AI、脚本和人接力整理周报

在「AI 配置 → 项目配置」编辑流程画布。新建项目默认使用 **需求分析 → 开发设计 → 测试验证 → 交付**，可按自己的工作改名、增删或重新连线。项目 AI 规格和验收标准在「需求规格」里维护，工作目录和产出目录在「核心目录」里选择。

以整理周报为例，在画布上连接三个节点。

| 节点 | 输入 | 输出给下游的参数 | 给人看的结论报告 |
| --- | --- | --- | --- |
| AI · 整理进展 | 本周记录 | `summary`，周报正文 | 哪些事项缺少依据 |
| 脚本 · 保存文件 | 引用上游的 `summary` | `file`，生成的文件路径 | 保存位置与执行情况 |
| 用户 · 审核 | 引用上游的 `file` | `approved`，审核结果 | 修改意见 |

在后续节点的「输入参数」中点「引用上游」选取值。**下游引用的是输出参数，报告留给人阅读。** 脚本节点支持 PowerShell、Git Bash 和 WSL。参数写法见[在节点之间传递参数](docs/使用帮助.md#在节点之间传递参数)。

在「AI 配置 → 预定义工作流」里，选中流程后点「复制」，到另一个项目点「粘贴」即可复用。只想在当前笔记调用已有流程时，用「复制调用」，或添加 `flowref` / `loopref` 后从列表选取工作流名称。

### 并发核对多份材料

假设项目目录里有三份材料，把下面的文件名换成实际名称，在渲染视图点「重新执行全部」。同一时间最多核对两份，每份都有独立的执行记录。

`````markdown
````loop { name: "交付资料核对", container: "queue", concurrency: 2 }
## 容器
- 产品说明.md
- 安装指南.md
- 常见问题.md
## 提示词
本次只读检查当前项目中的《{{item}}》，这是第 {{index}} / {{total}} 份。
## 执行
检查失效的本地链接和缺失的图片，列出所在章节、原始引用和建议。
找不到文件时说明原因，不改写材料。
````
`````

- **中断后继续**　点「继续上次运行」，从各项第一个未开始的节点接着跑。修改某个节点时，受影响的下游会重置，独立分支保留进度。也可以只重跑其中一项。
- **共享设备或账号**　如果多项任务都要用同一部手机，只给上机节点绑定同一个资源，总名额设为 1。准备工作仍可并发，上机时排队。还可以设置共享名额、频率、占用时长和可用时段。
- **同时处理多个项目**　切换标签页后，原项目的 AI 和终端可继续运行。并发写入时请分开目标文件或目录，避免互相覆盖。
- **只停一条流程**　在对应的流程卡片上停止。项目级停止会影响该项目正在执行的多条 AI 任务。

[循环插件](docs/循环语句插件.md) · [节点资源与时间约束](docs/节点资源与时间约束.md) · [同项目并发与输出分组](docs/同项目并发与输出分组.md) · [工作流界面示例（早期版本）](feat.PNG)

## 插件设计

在左侧「插件设计」选择插件的显示位置，再描述希望它完成的操作。要把交付检查做成一个项目按钮，可以这样写。

> 在工作台项目栏加一个「最近交付」按钮。点击后列出当前项目最近修改的 5 个文件，显示文件名和修改时间，点击文件名打开所在目录。忽略 .worknode 和 .git，目录为空时显示「暂无文件」。不要修改文件。

点 **生成草稿**，在「AI 记录」查看进度。阅读源码并核对「方案与检查」中的结果，再点 **运行预览**。预览会在本机加载草稿。确认效果后点 **安装插件**，以后可在同一页面停用或卸载。

| 扩展位置 | 类型 | 适合放什么 |
| --- | --- | --- |
| 工作台项目栏 | `project_action` | 「AI 配置」旁的设备投屏按钮，或「文件」右侧的工作产出页面 |
| 左侧导航 | `navigation` | 设备管理、仓库管理、技能工作台等独立页面 |
| AI 配置 → 扩展工具 | `ai_tool` | 为 AI 提供专用工具和配置项，也可接入 MCP 服务 |
| 笔记正文 | `lesson` | 可以传参、执行和复用的经验模板 |

[插件开发指南](docs/笔记工作台与插件开发.md) · [独立插件仓库](https://gitcode.com/thirdparty-transplant/ai-plugins) · [技能管理](docs/技能管理.md) · [外部 MCP 接入](docs/外部MCP接入.md)

## 从源码运行

桌面端基于 PyQt6，主要在 Windows x64、Python 3.14 环境验证。先安装 Git 和 Python，在 PowerShell 中运行下列命令。第一行的仓库地址也可以换成 `https://github.com/xuwenlong02/WorkNode.git`。

```powershell
git clone --recurse-submodules https://gitcode.com/thirdparty-transplant/WorkNode.git
Set-Location WorkNode
git clone --recurse-submodules https://gitcode.com/thirdparty-transplant/ai-plugins.git externals
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

- **主仓库**　`core/ai_module` 是 Git 子模块，内含嵌套的 `codegraph-mcp`。如果已克隆但未拉取子模块，在项目根目录执行 `git submodule update --init --recursive`。下载源码 ZIP 不会包含子模块内容。
- **插件仓库**　`externals` 是独立仓库。克隆到 `externals` 的命令 用来获取工作产出、设备管理、Lesson 等扩展。已有 `externals` 时请跳过这条命令，先检查目录里的远端和本地修改。也可以在「设置 → 资源与扩展」指定已有的插件、经验和 MCP 包目录。
- **运行环境**　`requirements.txt` 默认使用阿里云 PyPI 镜像。上述命令直接调用虚拟环境里的 Python，无需单独激活。使用 WSL、Git Bash 或外部工具时，需安装对应的运行环境。

### 按需接入 AI 和工具

| 能力 | 配置与说明 |
| --- | --- |
| AI 协助 | 支持 Claude Agent SDK、ChatGPT / Codex 和 [OpenCode](docs/OpenCode接入方案.md)。不同服务分别设置模型、认证和权限。发送前可选择技能、工具和[本次运行选项](docs/AI运行选项说明.md)。 |
| MCP | 「AI 配置 → MCP」可导入 `mcpServers` 或 `servers` 格式的 JSON，测试连接并查看工具。支持 stdio、Streamable HTTP 和 SSE。用 `npx` 启动服务时需要 Node.js 和 npm。[接口测试](docs/MCP通用接口测试.md) |
| 代码知识图谱 | 默认关闭。可在 AI 协助中按次启用，或在项目 MCP 配置中设为默认。需要 Node.js 20 及以上和 npm，首次启动会安装依赖。[图谱使用说明](docs/codegraph-mcp.md) |
| 文档和设备 | 按需接入 [Office 文档工具](docs/使用帮助.md#71-office-文档工具)、[DevEco 开发助手](docs/设备与开发助手.md)或[鸿蒙资料 MCP](docs/harmony-docs-mcp.md)。 |

## 配置与本地数据

| 位置 | 内容 |
| --- | --- |
| 项目目录下的 `.worknode/schedule.md` | 笔记正文、任务状态和围栏插件定义 |
| `.worknode/settings.yaml` | 项目 AI 服务、流程、规格及 MCP 配置 |
| `.worknode/results/` | 按会话追加的任务、状态和结论，便于回看 |
| `.worknode/loop_runs/`、`.worknode/flow_runs/` | 循环运行记录与流程执行历史 |
| `.worknode/output/` | 命令输出等运行产物 |
| 全局数据目录下的 `settings.json` | 工作目录、语言、主题、扩展路径和认证相关设置 |

Windows 安装版的全局数据目录默认为 `%LOCALAPPDATA%\WorkNode`，源码版默认使用仓库根目录，可通过 `WORKNODE_DATA_DIR` 指定。启动异常时查看全局数据目录里的 `.worknode/logs/startup.log`。

分享笔记前，检查正文和命令里是否含有令牌、账号或内部路径。备份时保留自己的 `schedule.md` 和交付文件，避免把整份配置、会话及日志提交到公开仓库。详见 [AI 路径基准](docs/AI路径基准.md)和[运行目录](docs/Claude运行目录.md)。

## 开发与验证

`main.py` 启动桌面应用，`ui/` 负责界面，`core/md_plugins/` 解析和渲染笔记里的围栏，`core/workbench_plugins/` 管理扩展的发现、安装和生命周期。详见[核心模块职责](core/README.md)和[文档导航](docs/README.md)。

在仓库根目录按改动范围选择测试。部分专项脚本需要 Qt 桌面环境或外部服务。

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe scripts/scripts_verify_ai_composer.py
.\.venv\Scripts\python.exe scripts/scripts_verify_external_mcp.py
.\.venv\Scripts\python.exe scripts/scripts_verify_human_testing.py
```

## 许可证

[MIT License](LICENSE) · [GitCode](https://gitcode.com/thirdparty-transplant/WorkNode) · [GitHub](https://github.com/xuwenlong02/WorkNode)

[windows]: https://gitcode.com/thirdparty-transplant/WorkNode/releases/download/0.4.1/WorkNode-Setup-0.4.1-windows-x64.exe
[play-lessons]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/b0141564-ee25-48e1-a8de-fb8de572c814/worknode-lessons.mp4
[save-lessons]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/b0141564-ee25-48e1-a8de-fb8de572c814/worknode-lessons.mp4
[play-overview]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/08e3f558-c105-42b4-8bbc-5caf632ceb49/worknode-overview.mp4
[save-overview]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/08e3f558-c105-42b4-8bbc-5caf632ceb49/worknode-overview.mp4
[play-plugin-design-portrait]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/42208631-e680-4e8e-a4c1-f61f3290feca/worknode-plugin-design-portrait.mp4
[save-plugin-design-portrait]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/42208631-e680-4e8e-a4c1-f61f3290feca/worknode-plugin-design-portrait.mp4
[play-plugin-design]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/aad29853-e625-428f-84fe-df032113ae66/worknode-plugin-design.mp4
[save-plugin-design]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/aad29853-e625-428f-84fe-df032113ae66/worknode-plugin-design.mp4
[play-promo-example]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/e6d6228b-5b5c-4ea4-8c72-0f91a785c3f1/worknode-promo-example.mp4
[save-promo-example]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/e6d6228b-5b5c-4ea4-8c72-0f91a785c3f1/worknode-promo-example.mp4
[play-task-planning-portrait]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/fd1744b2-e839-4afb-ade8-b701afe4f302/worknode-task-planning-portrait.mp4
[save-task-planning-portrait]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/fd1744b2-e839-4afb-ade8-b701afe4f302/worknode-task-planning-portrait.mp4
[play-task-planning]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/a75cd369-a5b4-4949-8c48-55a2746292cb/worknode-task-planning.mp4
[save-task-planning]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/a75cd369-a5b4-4949-8c48-55a2746292cb/worknode-task-planning.mp4
[play-weekly-report-portrait]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/781bc4b9-b395-4169-ac81-6c740ade4921/worknode-weekly-report-portrait.mp4
[save-weekly-report-portrait]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/781bc4b9-b395-4169-ac81-6c740ade4921/worknode-weekly-report-portrait.mp4
[play-weekly-report-v1-portrait]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/eaca14b3-0303-4c91-bbae-7a13b8bf8aba/worknode-weekly-report-v1-portrait.mp4
[save-weekly-report-v1-portrait]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/eaca14b3-0303-4c91-bbae-7a13b8bf8aba/worknode-weekly-report-v1-portrait.mp4
[play-weekly-report-v1]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/7bfdac05-d67e-4752-b032-a46a23d46dd0/worknode-weekly-report-v1.mp4
[save-weekly-report-v1]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/7bfdac05-d67e-4752-b032-a46a23d46dd0/worknode-weekly-report-v1.mp4
[play-weekly-report]: https://pseudosavant.github.io/player.html/player.html#url=https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/876fb5e8-11cc-4cda-bd72-4a22223422f6/worknode-weekly-report.mp4
[save-weekly-report]: https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/876fb5e8-11cc-4cda-bd72-4a22223422f6/worknode-weekly-report.mp4
