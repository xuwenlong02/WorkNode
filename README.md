# WorkNode

**一个会执行的笔记。** 写下要做的事，把常用软件、网页和文件里的操作做成按钮，按自己的习惯自由组合。下次打开这页，点一下就能执行，过程和结果都留在笔记里。

[宣传视频](#宣传视频) · [使用帮助](docs/使用帮助.md) · [安装与启动](#安装与启动) · [文档导航](docs/README.md) · [AI 运行选项](docs/AI运行选项说明.md) · [技能管理](docs/技能管理.md) · [外部 MCP](docs/外部MCP接入.md)

## 宣传视频

点击封面或片名观看完整视频。若 GitCode 提示跳转，选择「继续前往」，等播放器显示片长后按播放键。右侧的《从笔记生成周报》有 20 秒无声预览。

视频存放在 GitCode，由外部开源播放器 player.html 在线播放。若加载缓慢，可直接下载 MP4。克隆仓库后，用浏览器打开 `docs/video/index.html` 即可离线观看全部短片。

截图生成插件、跨平台提交周报和[任务自动排产](docs/任务计划与多任务自动排产需求-未实现.md)为未来功能演示。

| 把工具放进笔记 | 用笔记完成工作 |
| --- | --- |
| [![常用工具汇入同一份笔记](docs/video/covers/overview.jpg)][play-overview]<br>**[一个会执行的笔记][play-overview]** · 1:14 · [下载 MP4][save-overview]<br>把安卓和鸿蒙投屏放在同一页，边对照边记录。 | [![从本周笔记提取进展，整理下周计划（20 秒无声预览）](https://raw.gitcode.com/thirdparty-transplant/WorkNode/attachment/uploads/2a87e846-fa0d-4416-b10d-26d835762b2c/promo-example.gif)][play-promo-example]<br>**[从笔记生成周报][play-promo-example]** · 0:20 · [下载 MP4][save-promo-example]<br>在「工作产出 → 宣传视频」输入提示词，就能制作这样的短片。 |
| [![在笔记里点击 DevEco 的编译按钮](docs/video/covers/lessons.jpg)][play-lessons]<br>**[把常用操作变成 Lesson][play-lessons]** · 1:01 · [下载 MP4][save-lessons]<br>把常用操作存成经验，在笔记中直接编译、安装并查看结果。 | [![将周报同步到公司平台](docs/video/covers/weekly-report.jpg)][play-weekly-report]<br>**[周报，从整理到提交][play-weekly-report]** · 1:06<br>[播放竖版][play-weekly-report-portrait] · [下载横版][save-weekly-report] · [下载竖版][save-weekly-report-portrait]<br>汇总一周进展，确认后提交到公司平台或发送邮件，回执留在笔记里。 |
| [![手机投屏和远程终端两个插件](docs/video/covers/plugin-design.jpg)][play-plugin-design]<br>**[截一张图，做两个插件][play-plugin-design]** · 0:45<br>[播放竖版][play-plugin-design-portrait] · [下载横版][save-plugin-design] · [下载竖版][save-plugin-design-portrait]<br>框选投屏和远程终端，用生成的插件上架新品，在手机上查看效果。 | [![三个任务并发执行的时间线](docs/video/covers/task-planning.jpg)][play-task-planning]<br>**[让任务有序并发][play-task-planning]** · 1:10<br>[播放竖版][play-task-planning-portrait] · [下载横版][save-task-planning] · [下载竖版][save-task-planning-portrait]<br>用 `tasklist` 拆分任务，用 `loop` 并发准备五份资料，插入急件后自动重排。 |

**[周报不必每周重做][play-weekly-report-v1]** · 0:59 · [播放横版][play-weekly-report-v1] · [播放竖版][play-weekly-report-v1-portrait] · [下载横版][save-weekly-report-v1] · [下载竖版][save-weekly-report-v1-portrait]　这部早期短片演示了如何保存整理步骤，下周换一批资料就能复用。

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

## 已有功能

![WorkNode 功能界面](feat.PNG)

WorkNode 基于 PyQt6，支持 Claude Agent SDK、ChatGPT/Codex 和 OpenCode 执行后端。左侧固定入口为工作台、文件浏览、插件设计和设置。项目栏、左侧菜单、AI 扩展工具和笔记中的 Lesson 均可通过 `externals` 插件扩展。在插件设计页可以用提示词开发插件、编辑源码、预览调试和安装。新笔记不预设软件开发阶段，已有工作流程可继续使用。见[笔记工作台与插件开发](docs/笔记工作台与插件开发.md)。

| 功能 | 当前能力 |
| --- | --- |
| 多项目工作区 | 项目标签页内切换任务与代码；编辑器、AI 输出、终端及日志按项目管理 |
| 宣传视频制作 | 在「工作产出」输入提示词或逐行编写分镜，可加入截图、旁白与配乐，预览后导出横版或竖版 MP4 |
| [Android 手机协作](mobile/README.md) | 左侧菜单单选任务、底部配置 AI，在任务正文添加围栏插件并实时同步 schedule.md；复用 Windows 渲染与执行，查看 AI 日志和结论 |
| 任务与工作流 | 通过 `schedule.md` 管理任务；围栏插件支持任务列表、流程图、流程引用、循环和嵌套执行，网络请求围栏可在预览里直接发送 HTTP/HTTPS 请求 |
| AI 协助 | 技能与工具多选；选择模型、思考深度、运行预设及扩展思考；按次勾选代码图谱；围栏 AI 执行前配置；会话续接、分叉和压缩交接 |
| AI 输出审阅 | 分析过程可折叠，开发过程突出文件与差异，修改原因置于差异卡片外，结论正常展示；并发运行分别成组 |
| 上下文与代码分析 | 上下文镜查看提示词、运行配置及会话信息；默认内置 [codegraph-mcp 知识图谱](docs/codegraph-mcp.md)，支持符号/关系探索、解析覆盖与缺口、接口计时及源码验证，另有本地 CST/AST 和影响面分析 |
| 技能工作台 | 创建草稿、源码与渲染预览、静态/外部工具/AI 检测、逐项差异审阅与应用、用例测试和历史报告 |
| MCP 扩展 | 导入 `mcpServers` / `servers` JSON，支持 stdio、Streamable HTTP、SSE，测试连接并读取工具列表 |
| 人工协作与测试 | 提问、权限及人工处理卡片；hypium 批量设备操作、截图证据、人工验收与真机复现 |
| 设备管理与投屏 | HDC/ADB 设备、网络连接、详情、APK/HAP 安装与截图；Harmony 内嵌投屏、Android scrcpy 窗口，共享设备租约 |
| 开发助手 | 可注册扩展工具；Profiler 提供设备采集、记录导入、实际热点概览、只读查询与按项目归档 |
| 鸿蒙资料 MCP | 查询本地 ETS SDK 接口及公开官方资料，返回版本、来源和分页正文；支持独立 stdio |
| Office 文档工具 | 可选扩展包：AI 直接读取、修改、生成 Word / Excel / PowerPoint，读取和整理 PDF，老格式与 PDF 互转；改写保留原格式并自动备份，见[使用帮助](docs/使用帮助.md#71-office-文档工具) |
| 编辑与预览 | 文件树、代码编辑、Markdown 预览、文档相对图片和交互式围栏插件 |
| 仓库与知识管理 | GitCode 仓库和 PR 管理；技能、知识与经验库；基于 ChromaDB 的本地向量检索 |
| 终端与界面 | PowerShell / WSL 终端，明暗主题，可折叠导航与可调整面板 |

在 AI 协助窗口选择执行后端；各服务独立保存模型、权限和环境配置。OpenCode 支持版本为 CLI 1.18.18，配置与兼容范围见 [OpenCode 接入说明](docs/OpenCode接入方案.md)。外部 MCP 已可连接，但不包含通用的一键部署服务功能。

## 安装与启动

Windows 安装包默认使用 `mobile/pubspec.yaml` 中的 Android 版本名。双击 `Build-WorkNode.cmd` 可生成联网安装的 EXE，双击 `Build-WorkNode-MSIX.cmd` 可生成自带运行环境的本地安装包。提交 Microsoft Store 时请使用 `.\Build-WorkNode-MSIX.cmd --store`。详见 [Windows 安装包](docs/Windows安装包.md)。

当前主要开发与验证环境为 Windows、Python 3.14。需要 Git；WSL、Node.js/npm、Docker 按使用的终端或外部服务安装。使用 `npx` 启动 MCP 服务时需要 Node.js/npm。

内置代码图谱处于开发阶段，默认关闭，可在 AI 协助弹窗按次勾选，或在项目“AI 配置 → MCP”设置默认值；需要 Node.js 20 或以上及 npm。桥接代码集中在 `core/ai_module/mcp/code_analysis/`，上游 `codegraph-mcp` 位于其中的 `codegraph-mcp/` 子目录，通过嵌套 Git 子模块管理；已有检出运行 `git submodule update --init --recursive`，首次启动图谱服务会自动安装 npm 依赖。

在 PowerShell 中执行，将仓库地址替换为实际地址：

```powershell
git clone --recurse-submodules <repository-url> WorkNode
cd WorkNode
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

已有检出但缺少 AI 模块时，执行 `git submodule update --init --recursive`。`core/ai_module` 是独立 Git 子模块，下载源码压缩包时也需要补齐它。

`requirements.txt` 配置了阿里云 PyPI 镜像。上述命令直接使用虚拟环境 Python，无需先激活环境。AI 功能需要可用的 Claude 登录或接入服务的认证、模型配置；GitCode Token 只用于 GitCode 相关功能。

## 第一次使用

首次启动显示首页。正常退出时会记住所有打开的项目及当前选中项，下次恢复这些项目；退出前切到「🏠 首页」，下次保留项目标签并显示首页。无法访问的项目会跳过，工作空间改变时不恢复成另一个同名项目。

1. 在「设置」填写工作空间路径；按需配置技能库、知识库、经验库及 GitCode 信息，保存设置。
2. 在「开始工作」打开或新建项目，在项目标签内切换「任务 / 代码」。任务进度以 `schedule.md` 为入口。
3. 打开项目「AI 配置」，检查模型、认证环境变量、权限及 MCP。
4. 点击「AI 协助」输入目标，选择需要的技能和工具。`Enter` 发送，`Shift+Enter` 换行。
5. 查看 AI 分析、文件差异和结论；需要用户答复时处理对应卡片。

输入框默认使用「标准编码」预设和 `Medium` 思考深度。糖珠控件悬停显示当前档位和说明；各选项作用与优先级见 [AI 运行选项](docs/AI运行选项说明.md)。

## 常用入口

| 想做什么 | 从哪里开始 |
| --- | --- |
| 检查 AI 为什么改、改了什么 | AI 输出中的开发记录与独立差异卡片 |
| 查看上下文和实际选项 | 上下文镜，或输入 `/context-mirror` |
| 长会话交接到新会话 | 压缩交接，核对摘要后确认；下次发送开启新会话 |
| 连接设备、安装与投屏 | 「设备管理」，详见[设备与开发助手](docs/设备与开发助手.md) |
| 采集或分析性能记录 | 「开发助手 → Profiler / 性能分析」 |
| 查询鸿蒙 API / 官方资料 | 「AI 配置 → MCP → 鸿蒙接口与资料」，详见[鸿蒙资料 MCP](docs/harmony-docs-mcp.md) |

首页的「📂 打开目录」可直接将已有目录创建为项目，无需先配置工作区。所选目录作为项目工作目录，缺失的 `.worknode` 计划与配置会自动补齐，已有计划和会话继续复用。项目会保留在首页，重启后可再次打开；同名目录按完整路径区分，将鼠标放在卡片上可查看路径。

AI 每轮执行的任务、状态和结论保存在所属项目的 `.worknode/results/<会话ID>.md`，同一会话的后续执行追加到同一文件。流水线各节点续接同一流程会话，因此会按执行顺序记录在一起；尚未获得会话 ID 就结束的执行使用独立的 `run-<运行ID>.md`。旧结果文件保留，新执行不再生成按时间随机命名的结果文件。

主会话下次执行时会分批加载尚未同步的子会话回报，包含任务、结论摘要和完整记录路径；成功执行后才确认该批已同步。新主会话会重新接收回报。回报有长度限制，完整任务与结论保留在文件中供查阅；失败或中断会明确标记，收到回报不会自动启动任务或把它认定为已完成。
| 添加流程、任务列表或循环 | 任务树右键「添加插件」；「帮助 → 围栏插件使用帮助」查看写法 |
| 编写、检测和测试技能 | 「SKILL管理」，详见[技能管理](docs/技能管理.md) |
| 连接外部工具服务 | 「AI 配置 → MCP → 导入 JSON → 测试连接 → 应用」 |
| 验收设备测试结果 | 待确认卡片，详见[批量测试与人工验收](docs/human-testing.md) |

完整操作、配置位置及常见问题见[使用帮助](docs/使用帮助.md)。

## 经典使用案例

### 1. tasklist：自测时记录 Bug，一次分析并自动回填结果

**场景：开发完成后进行自测，陆续发现多个问题。** 不必每发现一个 Bug 就中断测试去和 AI 对话。先按清单逐条记录现象、复现步骤和预期行为，完成一轮自测后，再让 AI 一次性分析这份问题清单。

在任务树右键「添加插件 → tasklist」逐项录入，也可以将以下内容放进任务文档：

````markdown
```tasklist { name: "列表页自测 Bug 清单" }
- [ ] 清空搜索词后，列表没有恢复全部数据
复现：输入关键词，等待筛选完成，再删除全部文字。
实际：仍显示上一次筛选结果。预期：恢复全部数据，并保持当前排序。
- [ ] 搜索后切换排序，搜索条件失效
复现：输入关键词筛选，再点击按更新时间排序。
实际：出现不匹配关键词的数据。预期：只对筛选结果排序。
- [ ] 无匹配结果时，页面没有空状态提示
复现：搜索一个不存在的名称。
实际：内容区域空白。预期：显示“没有匹配结果”，并允许清空搜索。
```
````

选中包含清单的工作步骤，通过「AI 协助」一次发起分析，可以这样提出要求：

> 请逐条分析这份自测 Bug 清单，检查相关代码，给出每项问题的原因、文件位置、证据和建议修复方式。留意这些问题是否来自同一处状态处理逻辑。本轮只分析，不修改源码；无法确定的地方说明还缺什么信息，不要把推测写成已确认结论。

AI 分析完成后，结果会自动回填到对应任务，方便在清单里逐项查看，不用从聊天记录中手工复制整理。后续确认方案再要求修复，并按照原来的复现步骤回归。**分析完成不等于 Bug 已修复，AI 完成也不等于人工验收通过**；回归通过后再将对应项标记为已完成。发现新线索时，可在渲染视图双击任务标题或正文继续补充日志、截图路径和复现条件。

**效率收益：**自测时专注发现和记录问题，分析时由 AI 集中检查相关代码、识别共同原因，减少反复切换测试与对话的成本。问题描述、分析结论和处理状态保留在同一份清单中，修复与回归时能逐项追踪，也方便后续接手的人了解处理依据。

### 2. loop：把同一套检查应用到多个仓库

**场景：三个组件仓库都要检查资源释放问题。** 将检查标准写一次，把仓库目录列为容器元素，由 loop 调度，减少逐个打开项目、粘贴提示词和收集结论的重复操作。

下面的路径需替换为已存在的本地仓库目录；可通过「添加插件 → loop」生成：

`````markdown
````loop { name: "资源释放巡检", container: "queue", concurrency: 2 }
## 容器
- E:/repos/component-a
- E:/repos/component-b
- E:/repos/component-c
## 提示词
当前仓库绝对路径为 {{item}}，这是第 {{index}} / {{total}} 项。
仅检查这个仓库，所有文件定位均以该绝对路径为准。
本轮只分析，不修改源码，不提交代码。
## 执行
检查初始化失败、重复关闭、异常返回时是否遗漏资源释放。
每个问题给出文件位置、触发条件和证据；无法确认的标为待验证。
最终按“已确认问题 / 待验证问题 / 建议验证方式”输出结论。
````
`````

点击「重新执行全部」启动；每项卡片上的 🔍 可单独查看执行结论，不把长结论展开在页面里，并可进一步打开完整 AI 分析。中断后可「继续上次运行」；只需要复查一个仓库时使用「重新执行此项」。不同的 loopref 调用可并行执行，围栏上的 ⏹ 只停止当前调用，每项使用独立会话，避免不同仓库和调用的历史混在一起。

**效率收益：**检查口径一致，独立仓库可并行推进，复查时不用全量重跑。先在少量仓库验证提示词，再扩展范围；并发数按服务限额和机器资源设置。若要批量修复，明确允许修改的范围，并组合“分析 → 修复 → 验证”流程，避免多个元素指向同一目录造成写入冲突。loop 不会自动克隆仓库。详见[循环插件](docs/循环语句插件.md)。

### 3. 待确认卡片：AI 先收集证据，人集中做判断

**场景：视频组件完成自动操作后，需要人工确认播放是否流畅、画面是否正确。** 让 AI 完成能自动验证的部分，再把设备观察和业务判断整理成卡片。

启用所需的 user / hypium MCP，指定实际设备 SN，可以这样提出要求：

> 在设备 SN 为【实际设备编号】的设备上验证视频播放、暂停和恢复。先完成可自动检查的步骤并保存截图证据；需要人工观察的流畅度和画面表现，通过待确认卡片交给我。每项写清已检查结果、观察方法和通过标准。需要收到回复后继续处理的事项设置 AI 续办：失败时依据我的现象描述分析原因，补充报告并列出需重测的项目。

打开待确认卡片，查看步骤、截图与错误信息，给出通过、不通过或无法确认及原因。复合事项可进入人工处理面板逐项填写；保存草稿或打开材料不会触发执行。只有明确需要 AI 续办的事项才进入后续处理，其余提交后直接完成。

**效率收益：**人工判断集中在带证据、带标准的卡片里，减少从长聊天记录中找问题、再复制回复的往返。非阻塞确认允许其他独立任务继续推进；依赖该结论的后续步骤仍需等待答复，不能把未确认视为通过。详见[人工处理卡片](docs/人工处理卡片.md)和[批量测试与人工验收](docs/human-testing.md)。

### 4. AI 悬浮窗：带着具体上下文解决眼前问题

**场景：阅读分析报告时发现一张图片没有显示，想立即定位原因。** 打开当前项目的 AI 协助悬浮窗，直接提供文档路径、现象和验收标准，按需多选相关技能与工具。

> `reports/分析报告.md` 中的相对图片在 WorkNode 预览里不显示，但图片文件存在。请先检查文档引用、图片实际路径和预览的路径解析逻辑。定位原因后做最小修复，保留现有 Markdown 行为；验证中文路径和带空格路径，最后说明修改文件、原因和验证结果。

先核对悬浮窗对应的项目，再发送请求；相对路径默认以项目根目录为基准。日常问题可先用默认 Medium，复杂跨模块问题再按需要调整深度。选择与问题相关的技能和工具即可，不必把所有内容都加入上下文。

在输出中折叠已读分析，重点查看修改理由、文件差异和验证结论。如果需要补充信息，提供确切的错误日志或复现步骤；不要只重复“还是不行”。长会话可通过压缩交接保留结论后继续。

**效率收益：**从具体问题直接进入定位、修改与验证，减少重新描述项目的时间；明确路径和验收条件，让 AI 更快找到目标，也让用户更容易判断是否解决。

### 将这些能力组合成日常工作流程

用 **tasklist** 收集自测 Bug 并集中分析，用 **loop** 将成熟步骤应用到多个独立对象，通过 **待确认卡片** 完成人工验收，再用 **悬浮窗** 处理临时问题或追问。可复用的检查标准整理为技能，下次直接选择使用。

给 AI 的任务尽量包含四项：**目标、范围、约束、验收标准**。例如“检查哪个仓库、允许改哪些文件、需要保持什么行为、用什么结果证明完成”。把已验证结果与推测分开记录，比单纯增加提示词长度或提高思考档位更便于持续推进任务。

## 并行开发：让等待的时间也能推进工作

### 多个项目，各有自己的工作空间

**客户端在编译，服务端的问题还要继续查，另一个组件的发布检查也不能停。** 在 WorkNode 中，可以把它们分别打开为项目标签，各自保留 AI 会话、输出、终端和编辑器状态。

例如，一次版本联调可以这样安排：

| 项目标签 | AI 正在做什么 | 你可以同时做什么 |
| --- | --- | --- |
| 客户端 | 分析播放中断的日志，定位生命周期问题 | 在该项目终端运行构建，打开播放器源码核对改动 |
| 服务端 | 根据接口错误记录排查超时原因 | 在自己的终端启动本地服务，观察请求日志 |
| 公共组件 | 检查本次变更的兼容性，整理回归建议 | 查看组件测试结果，准备下一轮验证 |

从客户端切到服务端，不需要结束客户端的 AI 任务；切回来时，继续看它的输出和终端结果。**项目切换只是换一个工作现场，不是把正在进行的工作推倒重来。** 各项目的 AI 与终端可以同时运行，输出和会话按项目归属，减少“这段日志属于谁”“刚才在哪个目录执行”的混乱。

这尤其适合同时维护应用、依赖库和测试工程：让 AI 分别处理各自范围，你把注意力放在结果核对和跨项目决策上。项目工作区隔离的是界面、会话和运行归属；机器资源、服务限额以及实际访问的文件仍可能共享，本地服务应使用不同端口，避免多个项目同时改写同一份共享文件。

### 同一个项目，多条工作线一起推进

**一次自测发现了几个 Bug，同时还要检查多个适配仓库，并补齐发布前验证。** 不必把这些独立事项排成长队，可以在同一项目中分成三条工作线：

| 工作线 | 使用方式 | 结果在哪里看 |
| --- | --- | --- |
| 自测问题分析 | 用 tasklist 记录 Bug，一次发起 AI 分析，要求逐项给出原因和证据 | 原清单中的回填结论与任务状态 |
| 发布验证 | 启动工作流，按依赖推进“环境检查 → 构建 → 验证 → 汇总” | 流程节点状态及各节点结论 |
| 多仓库巡检 | 启动 loop，对多个独立仓库按设定并发数检查兼容性 | 循环卡片中的各项进度、历史结果与结论 |

实际操作时，先启动发布验证流程；等待构建期间，在另一个任务里提交 Bug 清单分析，再启动只读的仓库巡检循环。过程中发现一条新日志，还可以通过 AI 悬浮窗发起独立分析，不必打断已经运行的流程。不同任务卡片上的工作流也可以同时启动，各自推进节点和记录结果。

AI 输出按每次运行分组：展开 Bug 分析看原因，切到工作流分组看验证情况，再展开 loop 的对应仓库查看巡检结论。已读内容可以折叠，避免多条运行的消息交错后难以追踪。需要人工观察的结果交给待确认卡片，其他不依赖这份答复的工作继续进行。

**并行的是独立工作，依赖关系仍然保留。** 工作流中需要构建产物的测试，要等构建完成；tasklist 负责组织问题和回填结果，不表示每个条目都会自动同时执行；loop 的元素按配置的并发数调度。并发分支也不会自动继承主会话的全部历史，发起时应写清目标、文件位置和必要背景。

### 一个好用的安排：并行查问题，明确范围后再改代码

上午自测时，把发现的问题逐条放进 tasklist；开始分析后，让 loop 同时巡检其他仓库，工作流运行已有测试。你可以继续操作应用、补充复现条件，或处理已经生成的验收卡片。等各路结果回来，再决定哪些问题共用一次修复、哪些需要单独处理。

分析任务尽量先只读；确需并行修改时，为每条工作线划定不同文件或使用独立检出目录。构建和测试应针对明确的代码版本，避免 AI 正在修改文件时把一次偶然通过当作最终验证。这样既利用等待时间，又保留了清晰的修改依据和验收结果。

停止时注意范围：项目级停止会停止该项目当前的多条 AI 运行；只想停止某一条流水线，应在对应流程块操作。具体行为见[同项目并发与输出分组](docs/同项目并发与输出分组.md)。

## 配置与本地数据

- 应用目录 `settings.json`：全局路径、GitCode 信息、主题及环境变量等设置。
- 项目 `.worknode/settings.yaml`：项目 AI 配置，包括自定义 MCP 服务。
- 项目 `.worknode/`：会话、记忆、快照等运行产物，详见 [Claude 运行目录](docs/Claude运行目录.md)。
- `schedule.md` 与用户编写的项目文档：任务及工作流内容。

AI 相对路径默认以当前项目根目录为基准，见 [AI 路径基准](docs/AI路径基准.md)。配置可能包含认证信息，分享诊断资料时移除密钥和令牌；不建议将整个 `.worknode` 作为普通源码提交。

## 开发与验证

```text
WorkNode/
├── main.py                 # 桌面应用入口
├── ui/                     # 主窗口、项目工作区、编辑器及交互组件
├── core/
│   ├── ai_module/          # AI SDK、会话、配置与 MCP（Git 子模块）
│   ├── bridge/             # UI、终端、提问及权限桥接
│   ├── md_plugins/         # 围栏插件和工作流
│   ├── context_mirror/     # 上下文展示与诊断
│   ├── project/            # 项目与任务管理
│   ├── integrations/       # 外部服务接口
│   └── knowledge_base/     # 本地知识检索
├── config/                 # 配置与默认 MCP 提示词
├── models/                 # 数据模型
├── utils/                  # 通用工具与启动诊断
├── scripts/                # 专项验证与诊断脚本
├── tests/                  # 测试及测试任务资料
└── docs/                   # 使用帮助、接口参考及设计文档
```

模块职责见 [core/README.md](core/README.md)。按修改范围选择验证；以下入口不代表覆盖所有功能：

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests
.\.venv\Scripts\python.exe scripts/scripts_verify_ai_composer.py
.\.venv\Scripts\python.exe scripts/scripts_verify_external_mcp.py
.\.venv\Scripts\python.exe scripts/scripts_verify_human_testing.py
```

部分专项验证依赖 Qt 桌面环境、外部运行时或服务，运行前查看脚本说明。启动与退出诊断位于应用目录 `.worknode/logs/startup.log`，原生异常堆栈位于 `.worknode/logs/native-fault.log`。Windows 的 `faulthandler` 也会将原生代码随后捕获的异常标成“fatal”，仅有该文字不代表程序已退出，应结合窗口状态、进程退出码和启动日志判断。

## 许可证

[MIT License](LICENSE)
