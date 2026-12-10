# DevEco Code 与 WorkNode 解耦接入研究

研究日期：2026-10-21。状态：**可选工具扩展和独立后端已实现；真实 0.2.4 服务协议验证通过，云模型及 SDK/真机联调待实际配置**。

实施入口见 [可选插件包使用说明](../externals/mcp/deveco/README.md)。插件现在位于 externals/mcp/deveco，按目录清单动态发现并生成设置界面，无需 pip 安装；工具通过系统环境自动定位，也可选择目录覆盖。实际配置采用 extensions.deveco 的总开关与 tools/agent 分开启用，后端参数保存在 service_profiles.deveco.provider_options；下文保留最初研究依据与架构设计。

实现差异：语言 MCP 采用按调用独立生命周期，在同一连接内等待初始化后重试，不引入跨轮常驻池。原生可写 Agent 为保证与投屏/Hypium 协调，整轮持有 Harmony 设备域租约。真实发布版的健康、鉴权、中文目录、SSE、空会话读写/分叉/删除、宿主 MCP 和进程回收结果见 [验证记录](validation/deveco-0.2.4-contract.json)。

## 1. 建议先做什么

建议把接入拆成两个可分别启停的部分，随独立适配包安装或移除：

1. **鸿蒙工具扩展**：封装独立的 DevEco CLI，提供构建、检查、文档检索、部署和日志能力，供 WorkNode 现有 Claude、Codex、OpenCode 共用。优先实施这一部分。
2. **DevEco Agent 后端**：需要其原生模型、Agent 工作流时，再增加独立的 AI 服务选项。复用经过整理的 OpenCode HTTP/SSE 适配层，保持独立配置、版本和会话归属。

两个部分均默认关闭；可以只使用工具，不切换 Agent，也可以只使用 DevEco 后端而不向其他后端开放工具。已有投屏、输入回填和 Hypium 保持由 WorkNode 的设备模块管理。

DevEco Code 是一个基于 OpenCode 的完整应用，不是直接导入 Python 的鸿蒙 Agent SDK。把它的源码合入 WorkNode，或者仅将现有 OpenCode CLI 路径改成 deveco，都不适合作为长期集成方式。[上游说明][S1]

## 2. 本次核实范围与版本

| 对象 | 核实结果 |
| --- | --- |
| 研究分支与提交 | develop，abc2d62370d46e7102828eb9e1f1783f0dd7474f，提交时间 2026-10-20 |
| 源码工作区包版本 | packages/opencode/package.json 为 1.17.9；这是源码包字段 |
| npm 发布版 | 2026-10-21 查询 @deveco/deveco-code 的 latest 为 0.2.4，命令为 deveco |
| 配套 CLI | 源码及 npm 发布包依赖 @deveco/deveco-cli 1.3.4，命令为 devecocli |
| 主技术栈 | TypeScript，Bun workspace；提供 HTTP 服务、JS SDK、TUI、ACP 和 IntelliJ 集成 |
| WorkNode 现有协议基线 | OpenCode 1.18.18 |
| 许可标记 | 仓库 LICENSE 为 MIT，所查 CLI npm 包也声明 MIT；若重新分发需保留相应许可及第三方声明 |

**源码提交、工作区包版本、产品发布版本必须分别记录。** 本次未确认 npm 0.2.4 与上述 develop 提交完全对应，不能把源码兼容性直接等同于发布二进制兼容性。[源码包][S2]、[发布元数据][S3]

检查方式：浅克隆源码；读取配置、工具注册、认证、服务端和协议实现；比较提交内 OpenAPI 与 WorkNode 已保存的 OpenCode 协议；下载 CLI 1.3.4 的 npm 归档，校验 registry integrity，并读取其中的元数据与 README。

最初研究阶段未安装依赖或运行上游程序，也未登录账号、调用模型、操作设备。研究记录见 [静态研究记录](validation/deveco-code-research-20261021.json)；后续安装、实现与验证结果另见 [接入记录](validation/deveco-integration-20261021.json)。

## 3. 真正值得接入的能力

| 能力 | 实际入口与限制 | WorkNode 接法 |
| --- | --- | --- |
| 鸿蒙工程构建、创建、运行 | devecocli create / build / run；依赖对应 SDK、签名和设备环境 | 工具扩展构造 argv，复用任务执行与日志能力 |
| ArkTS、C/C++ 诊断及符号查询 | devecocli serve mcp；工具随 Studio/LSP 版本变化 | 接已有 MCP transport 与工具宿主，按实际 tools/list 展示 |
| 鸿蒙文档检索 | devecocli docs search / read | 作为独立可选文档来源，与现有 harmony_docs 去重 |
| 设备日志、截图和操作 | devecocli log / device / ui 等 | 经宿主的设备选择、租约与任务生命周期调用 |
| 原生 Agent、流式输出和会话 | deveco serve 的 HTTP/SSE；也有 deveco acp | 增加独立 provider，复用 HTTP/SSE 通用部分 |
| 华为内置模型 | 有账号、实名、地域及产品协议检查 | 留在 DevEco 后端的显式配置和原生登录流程中 |
| UI 验证、设计稿相关工具 | 原生工具还涉及多模态模型及附加进程 | 后续单独评估，不作为首版必需能力 |

这里有三处容易误判：

- README 仍列出 build_project、start_app、hdc_log；但该提交的实际 Tool Registry 已不注册这些旧工具，主要通过 shell 中的 devecocli 代理完成相关操作。适配应依据当前源码和真实工具清单。[工具注册][S4]、[代理架构][S5]
- **serve mcp 不是整个 Agent 的 MCP 服务，也没有把所有构建、运行命令自动变成 MCP 工具。** CLI 包文档列出 check、hover、definition、declaration、references、implementation、workspaceSymbol、documentSymbol、callHierarchy、restart。部分工具只在合适的 LSP 入口存在时注册；构建、部署仍需 CLI 封装。[CLI 1.3.4 发布包][S6]
- 语言服务初始化可能执行 ohpm install、hvigor sync。即使最终调用的是 hover/check，首次准备阶段也可能写工程或访问网络，应显式区分“准备工程”与“查询诊断”，不能直接认定为纯只读工具。

DevEco Code 内部封装工具链的一个价值是处理构建错误摘要、完整日志、工程创建冲突和输出截断。但这些增强部分位于它的 Router 中；**独立调用 devecocli 不会自动获得全部 Router 行为**。WorkNode 应复用自身的完整日志、取消、产物索引，仅补确有必要的鸿蒙差异，不复制另一整套执行系统。[代理实现][S5]

## 4. 接入前架构检查：能复用什么，先整理什么

| 当前模块 | 已有能力 | 本次设计的边界 |
| --- | --- | --- |
| [providers.py](../core/ai_module/providers.py) | 后端注册、惰性创建客户端 | 当前仍是静态注册，模块名与 provider ID 绑定；需要可选注册入口 |
| [service_profiles.py](../core/ai_module/service_profiles.py) | 配置投影及未知 profile 保留 | 验证规则仍有后端专用分支，需由注册描述提供 |
| [opencode/](../core/ai_module/opencode) | 每 run 服务、HTTP/SSE、事件、权限、提问、用量 | 进程品牌、配置环境变量、版本和存储硬编码，不能直接给 DevEco 使用 |
| [host_tools.py](../core/ai_module/host_tools.py)、[MCP 网关](../core/ai_module/mcp/host_gateway.py) | 多后端共享工具组装、校验及运行期 MCP 发布 | 工具扩展只注册自己的能力，避免另建 AI 工具体系 |
| [MCP transport](../core/ai_module/mcp/transport.py) | stdio、HTTP、SSE 等连接 | 接 CLI MCP 时翻译配置；不把原生 local 配置原样写入宿主 stdio 格式 |
| [session_services.py](../core/ai_module/session_services.py) | 本地历史分派 | 当前按 chatgpt/opencode 判断，否则回落 Claude；卸载扩展后的历史必须有中立读取路径 |
| [AIModelCatalog](../ui/components/ai_model_catalog.py) | 模型目录与服务选择 | 模型配置、认证缓存与选项仍含后端分支，新增服务前收敛到能力描述 |
| [core/execution](../core/execution/tasks.py) | argv、取消、任务日志、状态和诊断 | 用作 CLI 执行基础，领域参数解析留给扩展 |
| [DeviceService](../core/devices/service.py) | 设备发现、租约和自有操作管理 | 所有受管设备操作统一在宿主获取租约 |

依照项目的架构规则，增加完整 Agent 后端前先做局部整理；仅接工具时先整理工具注册和任务边界，不必提前重构全部 provider：

1. 将 provider 的配置验证、模型目录、会话读取和能力声明收敛到注册描述；保留现有公共入口和回调。
2. 从 OpenCode 适配器中提取确实共用的运行机制，差异通过运行时描述和小型适配器注入。
3. 给中立会话归档补齐可脱离后端包读取的元数据与转录。未安装的后端应显示“不可续接”，不能回落到另一个后端。

接入阶段已完成相关注册、共享协议与历史读取的局部整理，没有引入全项目插件框架或新的事件总线。core/ai_module 本身是独立子模块，公共接口和扩展包分别版本化。

## 5. 推荐的依赖结构

```mermaid
flowchart TB
    UI[WorkNode 现有界面与工作流] --> AI[AI 公共入口与后端注册]
    AI --> Existing[Claude / Codex / OpenCode]
    AI --> DP[可选 DevEco 后端适配器]
    DP --> Common[OpenCode 系列共享 HTTP/SSE 运行机制]
    Common --> DS[独立 deveco serve 进程]
    Existing --> Host[WorkNode 共享工具宿主]
    DS --> Gateway[运行期 MCP 网关]
    Gateway --> Host
    Host --> HT[可选鸿蒙工具扩展]
    HT --> MCP[devecocli serve mcp]
    HT --> Exec[宿主任务执行接口]
    Exec --> CLI[独立 devecocli 命令]
    HT --> Dev[宿主设备接口与租约]
```

已使用独立、可移除的 worknode-deveco 适配包，包内分为 provider 和 tools 两个入口。核心目录如下：

```text
ai_module/
  providers.py             # 可选注册与发现，不导入 DevEco 运行时
  opencode_protocol/       # 经双方契约验证的公共协议与运行机制

externals/mcp/deveco/       # 可独立复制、打包、移除的插件目录
  manifest.json            # ID、版本、功能介绍、配置控件与入口描述
  worknode_deveco/
    provider/              # DevEco 特有启动、环境、配置、认证提示
    tools.py               # CLI 参数及结果映射、MCP 接入
    environment.py         # 自动定位、手动目录覆盖和环境状态
    contracts/             # 已验证的产品版本与协议指纹
```

共享部分应包括 SSE 解析、消息去重、交互桥、运行取消、网关和已验证的事件翻译；DevEco 专属部分负责 CLI 查找、DEVECO 环境、配置目录、版本规则、原生 Agent 列表及错误解释。不要用继承后覆盖大量私有函数的方式复用 OpenCode 客户端。

宿主通过小型接口向扩展提供任务执行、设备租约、工具注册和数据目录。扩展不导入 ui，不直接更新 Qt 控件。CLI、Bun 与整个上游仓库均不加入 WorkNode 的强制 Python 依赖。

## 6. HTTP/SSE 能复用到什么程度

提交内 OpenAPI 为 3.1.0。与 WorkNode 现有 OpenCode 1.18.18 保存的 schema 比较，下列 requestBody 完全相同：

| 方法与路径 | 用途 |
| --- | --- |
| POST /session | 创建会话 |
| POST /session/{sessionID}/prompt_async | 异步提交提示词 |
| POST /permission/{requestID}/reply | 权限答复 |
| POST /question/{requestID}/reply | 用户答复 |
| POST /mcp | 注册 MCP 服务 |

McpRemoteConfig、PermissionRuleset、用户答复及若干消息/权限/提问事件 schema 也相同；但事件联合类型存在差异，配置字段也不完全相同。**这证明适合复用，不证明已经兼容。** 提交内生成文件还可能落后于源码及发布包，实施时需要对指定二进制读取 /doc 并复核实际事件。[OpenAPI][S7]

当前直接替换 CLI 至少会遇到这些问题：

| 差异 | 需要的适配 |
| --- | --- |
| 启动日志为 deveco server listening on ... | 使用各发行版自己的启动识别规则 |
| 服务密码、配置等变为 DEVECO_ 前缀 | 显式设置该后端环境，不能复用 OPENCODE_CONFIG_CONTENT |
| 服务认证用户名默认值在不同源码辅助路径中不一致 | 明确给服务和 HTTP 客户端设置同一个用户名、密码，不依赖默认值 |
| 当前 WorkNode 仅接受 OpenCode 1.18.18 | DevEco 使用独立版本白名单及契约指纹 |
| .deveco / deveco.jsonc / 独立数据目录 | 配置、插件、技能和数据库分别隔离 |
| 原生 Agent 包含 build / plan / goal | 首版接 build/plan；goal 与宿主规格确认的协作另测 |
| 目录上下文有 directory 查询参数及品牌化请求头 | 首版沿用 schema 中的 directory 参数；核对中文路径和 URL 编码 |

服务仍由 WorkNode 按 run 管理：本地回环、显式鉴权、读取本进程实际端口、排空日志、取消时先 abort，再有界回收自有进程。端口 0 在该实现会先尝试 4096，再回退随机端口，因此不能假定启动后一定是随机端口。[服务命令][S8]、[服务实现][S9]

deveco acp 已存在，适合另有 ACP 宿主时使用；本项目已有 HTTP/SSE、权限、提问与 MCP 网关，首版沿用这一链路能减少新协议面。ACP 可作为后续替代传输，不需要同时开发两套。

## 7. 配置与登录边界

以下为最小配置结构；通常通过项目 AI 配置界面设置即可：

```yaml
extensions:
  deveco:
    enabled: false
    tools:
      enabled: false
      cli_path: ""          # 独立 devecocli
      studio_path: ""
    agent:
      enabled: false

service_profiles:
  deveco:
    model: ""
    permission_mode: default
    provider_options:
      cli_path: ""          # deveco，与 tools.cli_path 不是同一个命令
      agent: build
```

内部 ID 应为 deveco，与 opencode 分开；模型供应商 ID 又是另外一个维度。例如选择 DevEco 后端不代表必须使用它的华为模型。

建议原生数据及会话镜像放项目的 .worknode/deveco/ 下；具体 XDG 路径由适配器构造。原生会话不能与 .worknode/opencode/ 混用。每次运行的临时配置、日志和网关独立，持久化数据库路径稳定，才能续接。

该 fork 有 DEVECO_RUNTIME_MODE=deveco-studio 和 DEVECO_STORAGE_ROOT，但 Studio 模式同时改变 Agent profile、关闭项目/用户/显式配置来源，并限定来源标识。**不能只为改存储目录而冒用 Studio 模式**；首版研究采用默认模式配合独立 XDG 目录，逐项验证配置合并效果。[Runtime][S10]、[Global 路径][S11]

此外：

- 第三方模型不必等同于华为账号登录；但当前源码在模型调用入口统一检查产品协议，分发版不能仅因使用第三方模型就假定完全无需初始化。[产品访问检查][S12]
- 内置华为模型还需要独立的登录、实名、地域和访问校验。WorkNode 应提供运行原生登录/协议流程的入口，使用与受管运行相同的环境目录；不自行编造认证或协议记录。[内置模型访问][S13]
- token.enc 位于 Global config，auth.json 位于 Global data，产品协议记录位于 Global state，隔离时三者需一起考虑。只设置 DEVECO_CONFIG_DIR 不足以隔离全部状态。
- 不覆盖用户原有 ~/.config/deveco。若支持复用外部安装和已有账号，必须明确其配置目录及生命周期归属。
- 保留上游体验改进选项的实际用户选择。DEVECO_DISABLE_DEFAULT_PLUGINS 会一起禁用内置认证与 CLI 环境插件，不能拿它当单独的遥测开关。[插件注册][S14]

技能也有差异：该 fork 使用 .deveco/skills，文档明确 .opencode/skills 不参与发现；.claude/skills 默认关闭。先复用 WorkNode 的已选技能注入，避免两边重复注入同一技能。[技能存储约定][S15]

## 8. 设备管理与现有投屏怎样共存

工具扩展的受管操作应由宿主选择确切的设备序列号，获取 DeviceService 租约，再执行对应 CLI，结束或取消后释放。初期沿用现有独占规则，不自动放宽投屏与安装、UI 自动化之间的互斥；只读查询需要共享时再增加明确能力规则。

不要因为 DevEco 内置了 UI 操作就另建一份投屏、焦点和输入回填实现。此前输入框身份、只读识别及焦点问题并不会因引入 Agent 自动消失，仍需用真机单独验收。

特别是**完整 Agent 自己启动的 HDC/UI 子进程不会自动受 WorkNode 的进程内租约约束**。关闭几个原生工具或添加提示词也不能约束任意 shell 命令：

- 首版推荐设备操作走宿主工具，原生设备操作保持关闭。
- 如需支持 Agent 任意使用原生设备命令，可先设计显式“原生设备会话”，在整个 Agent run 期间独占 Harmony 设备域，拒绝与现有投屏/Hypium 并行；后续再研究跨进程设备代理和更细粒度租约。
- 以上租约只协调 WorkNode 管理的资源，不能承诺约束用户从外部终端启动的 HDC。

CLI MCP 的工程准备同样需要项目级初始化互斥，避免多个模型同时执行依赖安装或同步。常驻语言服务由“项目 + 工具配置”管理，停止 AI 一轮不应误杀其他使用者；关闭扩展或项目时回收其自有服务。

## 9. 怎样做到可停用、可卸载、可升级

| 操作 | 必须保证的行为 |
| --- | --- |
| 未安装 | 应用正常启动；现有三个后端和设备界面不导入、不查找 DevEco |
| 安装但关闭 | 不启动进程、不扫描账号、不拉依赖；仅保留静态配置描述 |
| 仅工具开启 | 现有后端可调用所选鸿蒙工具，不强制改用 DevEco Agent |
| 仅后端开启 | 提供独立服务选项，不向其他后端自动注入工具 |
| 停用 | 拒绝新任务；已有任务按生命周期结束或取消，释放注册、网关和自有资源 |
| 卸载适配包 | 中立转录仍能查看和导出，续接显示需要安装对应后端；不影响其他会话 |
| 清理数据 | 与停用/卸载分开，不自动删除项目源码、产物、账号或历史 |
| 升级与回退 | 选择已验证的产品版本及协议；不自动升级数据库后再声称可无损降级 |

可选扩展可采用 Python entry points 发现，但枚举阶段只读静态描述，启动功能时才加载实现。禁用或缺包时不应执行入口代码。若某个扩展加载失败，只将该能力标记为不可用。

必须区分四种资源所有者：WorkNode 自有服务、用户外部安装的 CLI、用户已有认证、项目历史/产物。停用只关闭自有运行资源；不调用全局 deveco uninstall，也不按进程名清理所有服务。

原生会话的执行归属至少包含 provider、项目、数据目录和受支持版本。卸载后继续显示中立转录，重新安装后通过检查才允许原生续接，不跨 OpenCode/DevEco 接用同一个 session。

## 10. 实施顺序和完成标准

### 第一阶段：可选鸿蒙工具扩展

- 先明确共享工具的注册/卸载及宿主任务接口，再接 CLI 的绝对入口和工具链路径。
- 首批提供 build、check、docs；部署、设备日志在租约联通后加入。
- MCP 语言服务独立启用；首次工程准备单列步骤及状态。
- 复用现有日志、取消和工作产出索引，补充工具能力检测和故障定位信息。
- 完成标准：缺少扩展时正常启动；至少在现有两个 AI 后端中验证同一工具；取消构建能结束自有进程；禁用后工具消失，历史输出仍在。

### 第二阶段：独立 DevEco Agent 后端

- 先完成第 4 节列出的注册、配置和历史分派整理，再提取共同协议机制。
- 对选定发布二进制完成健康检查、/doc、SSE、空会话 CRUD/续接及有界退出验证。
- 验证登录与产品协议缺失的可操作提示，再进行真实模型的输出、提问、权限、todo、分叉、压缩、停止和用量联调。
- 完成标准：OpenCode 原有回归通过；DevEco 有独立配置和历史；卸载扩展仍可读历史；缺少 SDK 只影响对应鸿蒙工具。

### 第三阶段：原生设备与高级工作流

- 单独验证 UI 验证模型、子进程、原生设备租约、goal 与 WorkNode 规格确认的配合。
- 检查多输入框、滚动、中文长文本、切页恢复及只读控件，不能以“Agent 调用成功”代替 UI 结果验证。
- 在有需求和证据后再考虑提取更多原生工具；不把“替换整个 Agent”设为获取鸿蒙能力的前提。

本次判断：**可选 CLI/MCP 工具扩展和 DevEco 后端已接入。主要工程工作在边界整理、生命周期和契约验证，没有重写对话界面。** 发布版服务与公共协议已经验证，云模型及 SDK/真机结果仍需实际环境确认。

## 来源

源码链接均固定到本次研究提交，发布元数据会随查询时间变化。

[S1]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/README.md
[S2]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/opencode/package.json
[S3]: https://registry.npmjs.org/@deveco%2fdeveco-code/latest
[S4]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/opencode/src/tool/registry.ts
[S5]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/docs/deveco-cli-proxy-architecture.md
[S6]: https://registry.npmjs.org/@deveco/deveco-cli-common/-/deveco-cli-common-1.3.4.tgz
[S7]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/sdk/openapi.json
[S8]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/opencode/src/cli/cmd/serve.ts
[S9]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/opencode/src/server/server.ts
[S10]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/core/src/runtime.ts
[S11]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/core/src/global.ts
[S12]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/opencode/src/cli/deveco-product-agreement.ts
[S13]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/opencode/src/plugin/deveco/access.ts
[S14]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/packages/opencode/src/plugin/index.ts
[S15]: https://gitcode.com/openharmony-sig/deveco-code/blob/abc2d62370d46e7102828eb9e1f1783f0dd7474f/docs/skill-authoring.md
