# DevEco 鸿蒙开发助手插件包

提供两个独立开关：现有 AI 服务共用的鸿蒙工具，以及独立 DevEco Code 后端。
默认关闭，不向 WorkNode 的必装依赖加入 Node、DevEco CLI 或上游源码。

## 安装与启用

将本目录复制或从分发包解压到 WorkNode 的 `external/mcp/deveco`，无需 pip 安装。
宿主根据 `manifest.json` 自动发现插件、生成设置界面并注册可选后端；没有这个包就没有对应入口。
包内的名称、简介、功能说明、开关和目录设置均由清单声明，后续插件可使用同样的结构。

## 能做什么

| 功能 | 用途 |
| --- | --- |
| 方案分析 `analyze` | 当前 AI 委托 DevEco Code 的 plan 助手读取项目并分析问题或实现方案，返回真实结论、会话 ID 和用量；不修改代码、构建或操作设备 |
| 文档搜索 `docs_search`、阅读 `docs_read` | 按关键词查鸿蒙 API，再读取搜索结果的文档正文，例如确认 TextInput 某个属性的用法 |
| 工程构建 `build` | 按产品、模块编译 debug/release，返回退出码和完整构建日志 |
| 代码检查 `check` | 运行 ArkTS 检查或 lint 规范检查，读取检查结果和日志 |
| 设备运行 `run`、日志 `log` | 构建应用，安装并启动到指定设备；按设备序列号读取最近若干条运行日志 |
| 代码导航与语言检查 `language` | 查询类型与说明、定义、声明、引用、实现、工程符号、文件符号、函数调用关系和诊断；需另开语言服务，实际可用项由 SDK 提供 |
| 独立 DevEco Code 助手 | 搜索代码、读取和修改工程文件、执行终端命令，例如定位 ArkTS 编译报错、修改代码后重新构建；plan 分析方案，build 按权限修改工程 |

鸿蒙工具可以直接供现有 Claude、Codex、OpenCode 使用；独立后端需要另外配置模型和账号。
方案分析使用“配置服务 → DevEco Code”保存的模型和账号，需要完成下述登录或产品协议初始化。只需开启鸿蒙工具即可调用 `analyze`，独立后端开关可以保持关闭。不会沿用当前 Claude/Codex 的模型或密钥；分析用量单独计入项目记录。
`analyze` 必填 `question`，可选 `project` 指定当前项目内的分析目录（默认 `.`），`timeout` 设置 30–900 秒（默认 300 秒）。分析子目录仍复用项目根目录的 DevEco 登录与存储；每次分析新建独立会话，禁用宿主工具和递归委托，超时或停止会回收本次服务。未返回有效分析结果时报告失败。
“开启代码导航与语言检查”扩充鸿蒙工具的查询能力。工具 CLI（devecocli）执行文档、构建、检查、运行和日志命令；Studio 用于定位 SDK、构建工具和语言服务，独立 CLT 也可为构建、检查提供工具链。

Codex 续接旧会话时会核对实际工具目录。新增、移除或更新工具说明/参数后，宿主创建携带近期历史摘录的新会话并提示变更，原会话和完整历史保留；目录未变时继续原会话。历史路径无法读取时报告错误，不静默丢弃上下文。

## 自动定位工具

通常无需设置路径。每次调用会刷新系统环境变量，项目“环境”页的设置可覆盖系统值：

- CLI：查找 `PATH`、`DEVECO_CLI_PATH`（Agent）、`DEVECOCLI_CLI_PATH`（工具）、`DEVECO_CODE_HOME`、`DEVECO_CLI_HOME`、npm 安装目录及 WorkNode 受管目录。
- Studio：查找 `DEVECO_CLI_STUDIO_PATH`、`DEVECO_HOME`、`DEVECO_STUDIO_HOME`、PATH 和系统安装记录。
- CLT：查找 `DEVECO_CLI_CLT_PATH`、`HOS_CLT_PATH`、`DEVECO_CLT_HOME`。

界面显示实际定位到的入口和来源；点“重新检测工具环境”可刷新。找不到时点击“选择目录…”选择安装目录，支持 npm 前缀目录或实际 CLI 包目录，无需填写文件名。“恢复自动”清除手动覆盖；旧配置里的文件路径仍兼容。

CLI 可以使用外部已有安装，也可固定版本安装到 WorkNode 的受管工具目录：

```powershell
npm.cmd install --prefix .worknode/tools/deveco --ignore-scripts --no-audit --no-fund @deveco/deveco-code@0.2.4
node .worknode/tools/deveco/node_modules/@deveco/deveco-code/postinstall.mjs
```

第二条命令完成原生入口和随包资源的本地初始化，建立 Agent 到配套 CLI 的路径标记；不能只安装二进制而省略。该 npm 包同时依赖 DevEco CLI 1.3.4。Windows 会自动发现受管的原生 deveco.exe 与 CLI 的 cli.js。CLI 需要 Node.js 22+，构建/检查还需要合适的 DevEco Studio 或 CLT、SDK 和工程环境。

重新打开“项目 AI 配置 → 扩展工具 → DevEco 鸿蒙开发助手”：

- 勾选总开关后，可分别启用“鸿蒙工具”和“独立后端”。
- 工具 CLI、Studio、CLT 默认自动定位，必要时在该组选择目录。
- 后端的 CLI、模型、供应商、环境变量在“配置服务 → DevEco Code”中设置。
- 开启独立后端后，它才可在 AI 协助窗口中选择；关闭后会回到现有后端。
- 语言服务需另外勾选；初始化可能安装依赖并同步工程，不在只读规划中执行。

后端登录及产品协议必须由用户在原生程序中完成。保存项目设置后，可在 DevEco 服务配置中复制初始化命令，在项目终端执行：

```powershell
.venv\Scripts\python.exe core/ai_module/extension_setup.py deveco --project "E:\path\to\project" login
```

第三方模型可使用 consent 代替 login，只进行原生产品协议初始化；内置华为模型仍有账号、实名和地域要求。上述命令和受管服务使用相同 XDG 目录，不读写用户原有 DevEco 配置。本适配包不自动接受协议。

## 生命周期与设备

原生数据库、配置、缓存和转录镜像位于目标项目的 .worknode/deveco/ 中。每轮使用独立服务、随机密码和运行期 MCP 网关，停止时只结束本轮自有进程。

DevEco 原生 shell 可访问任意鸿蒙设备，因此可写 Agent 任务会持有 Harmony 设备域的独占租约，与投屏、Hypium 等互斥。只读计划和连接检测不占设备。工具层的 run/log 使用指定序列号及宿主租约，构建与语言准备有工程级互斥。

语言 MCP 按调用建立并回收：首次启动会在同一连接内等待工程就绪后重试查询；没有跨轮常驻服务，也不暴露对短生命周期服务无意义的 restart。该方式牺牲重复调用的预热速度，简化取消、停用和多项目隔离。

## 停用、移除与升级

关闭总开关会阻止新任务挂载该扩展，已有任务按本轮生命周期结束或手动停止。配置及历史保留。
结束任务后，将 `external/mcp/deveco` 目录移出插件目录，再重新打开配置即可移除入口；AI 协助更新项目上下文后也会移除该后端。更新包时先停止任务，替换目录并重启应用以重新加载 Python 模块。

移除不会删除 CLI、账号、项目产物或历史；中立转录仍能读取，不能用其他后端续接 DevEco 会话。CLI 更新需同步验证适配包中的版本与协议契约；不自动升级原生数据库，不承诺新版数据库可直接回退。

## 验证

```powershell
.venv\Scripts\python.exe -m unittest tests.test_deveco_extension tests.test_deveco_tools
.venv\Scripts\python.exe -m unittest tests.test_deveco_ui
.venv\Scripts\python.exe -m unittest tests.test_extension_packages tests.test_deveco_environment
.venv\Scripts\python.exe scripts/verify_deveco_contract.py
```

前两类使用离线子进程、真实 stdio MCP 和 Qt 控件；最后一项使用真实 DevEco 0.2.4，但不调用模型、不操作设备、不签署协议。实际云模型、SDK 构建及真机操作需要配置后单独联调。
