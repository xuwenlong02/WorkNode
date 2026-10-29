# OpenCode 接入 WorkNode 方案

核实与实施日期：2026-10-20。状态：已实现 OpenCode provider、界面和共享层接线，使用真实 CLI 与本机模拟模型接口完成验证；外部网关认证及真机流程待使用实际配置联调。下文保留接口基线、实施选择和扩展边界。

## 1. 接入结论与范围

在现有 `core/ai_module` 中新增独立的 `opencode` 后端，保留 `claude`、`chatgpt`。调用入口、提示词、输出分组、权限卡和项目路由继续复用；补齐注册、配置、模型目录、会话和费用等扩展点。无需重新建设一套 provider 中立层，也无需引入 JS SDK 桥接进程。

首版采用**每 run 一个受 WorkNode 管理的 OpenCode 服务进程**，使用 Python HTTP 客户端和 SSE 驱动。运行之间隔离环境变量、MCP 和权限配置；同一项目使用稳定的 OpenCode 数据目录，以便重启后续接。按 workspace 复用服务作为后续优化，需要先证明不同 run 的配置和宿主工具不会互相覆盖。

首版目标包含实际工作所需的输出、停止、权限、提问、todo、MCP、同后端续接和用量。原生 revert/unrevert 暂不增加界面入口；有 diff 不代表已经具备安全回退条件。工作产出“AI 生成”弹窗的修复另行处理，不作为本次接入设计的前置修改。

## 2. 当前架构核实

| 现有位置 | 已有职责 | 本次处理 |
| --- | --- | --- |
| [`providers.py`](../core/ai_module/providers.py) | 统一注册 Claude、ChatGPT、OpenCode；惰性创建客户端 | 扩充注册描述，避免继续增加二选一类名分支 |
| [`client.py`](../core/ai_module/client.py) | 公共入口、会话归属校验、按 client key 停止 | 保留门面和旧别名；明确完整生命周期契约 |
| [`runtime.py`](../core/ai_module/runtime.py) | 后台线程、每 run 问答与权限桥、完成回调 | 继续复用；停止和完成清理形成可测试契约 |
| [`chatgpt/`](../core/ai_module/chatgpt) | Codex app-server 子进程、双向 JSON-RPC、事件与工具适配 | 作为外部服务后端先例；不复制其线协议 |
| [`service_profiles.py`](../core/ai_module/service_profiles.py)、[`runtime_choices.py`](../core/ai_module/runtime_choices.py) | 项目服务配置投影、临时运行选项 | 消除仅支持 Claude/ChatGPT 的分支，保证旧配置兼容 |
| [`toolkit.py`](../core/ai_module/toolkit.py)、[`mcp/transport.py`](../core/ai_module/mcp/transport.py) | 中立工具定义、外部 MCP 连接 | 复用；已有 MCP 连接器不是可直接对外监听的 MCP 服务 |
| [`chatgpt/tools.py`](../core/ai_module/chatgpt/tools.py) | 内建工具组装、外部 MCP 发现、动态工具协议编码 | 将工具组装与执行抽到共享层，Codex 编码留在原适配器 |
| [`ui/floating_ai_window.py`](../ui/floating_ai_window.py)、[`AIModelCatalog`](../ui/components/ai_model_catalog.py) | 服务选择、参数、异步模型目录 | 当前仍有两后端列表和专用选项分支，需要改为按能力展示 |
| [`ai_usage.py`](../core/ai_module/ai_usage.py)、[`ui/main_window.py`](../ui/main_window.py) | 用量存储、聚合、费用展示 | 补 provider、费用来源和推理 token，消除 Claude 专属计价判断 |

客户端实际契约还包括立即取消 `_request_user_stop()`、`force_kill()`、取消状态和挂起桥的清理，不能只实现 `run/stop/is_running`。`MainWindow.run_ai()` 已通过 `run_client_key(ctx.key, run_id)` 为同项目并发 run 分配不同客户端。

会话历史也不是完全中立：部分根层文件是 Claude 实现的兼容转发，部分读取逻辑已混合 ChatGPT 分支。应增加小型会话服务分派接口，保留现有入口签名，不再向 Claude 模块中加入 OpenCode 判断。

## 3. 本机验证与 API 基线

本机验证版本为 **OpenCode CLI 1.18.18**，服务提供 OpenAPI **3.1.0**。以下检查使用临时项目、独立 XDG 目录、随机本地端口和随机服务密码；未发送模型提示词，未调用认证写入接口。

| 检查 | 结果与边界 |
| --- | --- |
| Windows 原生启动、健康检查、获取 `/doc` | 通过；不是长时稳定性测试 |
| `/event` SSE | 实际收到 `server.connected` 和对应的 `session.created` |
| 会话创建、读取、改名、删除 | 通过，均为空会话 |
| todo、消息、diff 查询 | 返回空列表；尚未验证真实工具产生的内容 |
| 两个服务同时访问隔离的数据目录 | 通过；不证明模型执行和写盘并发已经安全 |
| 空会话 fork、空闲会话 abort | 通过；运行中中断和带历史的 fork 待验 |
| 服务重启后读取既有会话 | 通过；三个自启进程均已回收 |

复现命令：

```powershell
.venv\Scripts\python.exe -X utf8 scripts/verify_opencode_contract.py
```

脚本支持 `--executable` 指定原生可执行文件；默认只接受 `1.18.18`，升级需显式指定 `--expected-version` 并复核 schema。完整 OpenAPI 与报告生成到 `.worknode/tmp/opencode-contract/`。本次结果另存为[验证记录](validation/opencode-1.18.18-contract.json)。

### 3.1 需要按实际 schema 修正的接口

| 能力 | 1.18.18 接口与字段 | 适配规则 |
| --- | --- | --- |
| 权限答复 | `POST /permission/{requestID}/reply`，`{reply: once/always/reject}` | 使用此入口；旧 `/session/{sessionID}/permissions/{permissionID}` 已标记 deprecated |
| 用户提问 | `question.asked`；`POST /question/{requestID}/reply`，`{answers: string[][]}`；另有 reject | 阻塞提问直接桥接现有问答卡，不必为此另造 MCP 工具 |
| 任务清单 | `todo.updated`；`GET /session/{sessionID}/todo` | 返回 content/status/priority，没有稳定的 todo ID |
| 流式内容 | `message.part.delta`、`message.part.updated`、`message.updated` | 按 message/part ID 聚合和去重 |
| 异步提示词 | `POST /session/{sessionID}/prompt_async` | 204 仅代表接收，不代表执行完成 |
| 模型选择 | 消息体为 `{providerID, modelID}`；创建会话的 model 对象却为 `{providerID, id, variant?}` | 在协议模块分别建请求，不能复用同一个裸字典 |
| diff | `/session/{sessionID}/diff` 返回 `SnapshotFileDiff[]` | file/patch/status 在 schema 中均非必填，不能假设完整快照存在 |
| MCP | `POST /mcp`，`{name, config}`；remote config 支持 URL、headers、`oauth:false` | 用于连接宿主进程中的工具网关；协议和字段以锁定版本为准 |

官方服务概览可确认 HTTP、SSE、会话及 MCP 的整体能力，但接入字段以锁定版本的 `/doc` 为准。[官方服务文档](https://opencode.ai/docs/server/)

本版同时暴露 `/api/...` 接口族。首版统一采用上表接口族，不混合两套事件和字段；桌面界面版本也不作为 CLI 协议版本的替代。

### 3.2 对原评估的补充

OpenCode 已有原生 question 和 todo 事件，因此阻塞问答与任务看板可以翻译接入。WorkNode 的**非阻塞确认**仍需保留现有 `user.confirm` 工具和待确认卡片落盘语义，不能把未回答的问题伪造成原生 question 的有效答复。[官方 question 工具说明](https://opencode.ai/docs/tools/#question)

技能发现支持 `.opencode/skills`，也兼容项目和用户级 `.claude/skills`、`.agents/skills`。WorkNode 已选技能的提示词注入继续复用；原生技能发现与宿主注入要避免重复，不能据目录兼容便承诺 Claude 专用工具、hook 一并兼容。[官方技能文档](https://opencode.ai/docs/skills/)

## 4. 模块边界与必要的共享层整理

```mermaid
flowchart LR
    UI[现有 UI 与工作流] --> Entry[公共入口与服务注册]
    Entry --> Client[OpenCode 客户端与运行状态]
    Client --> HTTP[HTTP 与 SSE 适配]
    HTTP <--> Server[本轮 OpenCode 服务]
    HTTP --> Events[事件去重与回调翻译]
    Events --> UI
    Server --> Gateway[宿主 MCP HTTP 网关]
    Gateway --> Registry[共享工具组装与执行]
    Registry --> Tools[hypium user actions 外部 MCP]
    Registry <--> Bridges[现有权限与问答桥]
    Bridges <--> UI
```

本次先完成以下局部整理，再接入 OpenCode。表中给出实际落点和兼容边界。

| 整理项 | 推荐落点 | 完成条件 |
| --- | --- | --- |
| 服务注册与能力 | `providers.py` 的 ProviderSpec | 惰性描述客户端和可用服务；界面据注册项构建选择器；模型 variants 由目录返回 |
| 生命周期 | `runtime.py`、`opencode/client.py`、`opencode/server.py` | 沿用完整生命周期契约；实现取消、限时停止、自有进程回收和恰好一次完成回调 |
| 配置投影 | `service_profiles.py`、`runtime_choices.py` | 各后端字段独立保存；旧顶层 Claude 配置不迁移、不被其他后端覆盖 |
| 工具宿主 | 新增 `host_tools.py`；`chatgpt/tools.py` 留作协议适配 | 共享工具发现、校验、lazy describe/call、拒绝规则；Codex 工具别名与响应编码仍由 Codex 负责 |
| 会话服务 | `session_services.py`、`local_transcripts.py`、`opencode/sessions.py` | 中立历史分派及原生 HTTP 读取；OpenCode 执行层负责 fork/compact；旧入口保持兼容 |
| 用量与计价 | `ai_usage.py` 与共享计价函数 | provider 和费用来源不丢失；不再用主窗口的 Claude 分支决定能否计价 |
| UI 能力展示 | `AIModelCatalog`、悬浮窗、服务配置页、会话页 | 从注册描述读取服务及支持项；不把所有非 Claude 服务都当成 Codex |

不在本次建立新的全项目事件总线或整体改写工作区。复用现有回调，事件标准化先收敛在适配器内部。

### 4.1 OpenCode 包结构

```text
core/ai_module/opencode/
  __init__.py
  client.py          # 继承现有线程运行框架，协调会话、事件与停止
  executable.py      # 查找原生 CLI，检查版本，处理 Windows npm shim
  server.py          # 自有进程、随机端口、健康检查、日志与退出回收
  transport.py       # 异步 HTTP 与 SSE 解析、连接中断、超时和关闭
  protocol.py        # 锁定版本的请求构造与响应校验
  options.py         # 生效配置、权限规则、模型及 agent/variant 映射
  events.py          # 消息、工具、todo、权限和问题事件路由
  interactions.py    # 原生权限/提问的异步任务与应答映射
  sessions.py        # 创建、续接、分叉和原生历史读取
  usage.py           # 本轮消息台账、去重、token 与费用来源
  session_store.py   # 项目内转录镜像与本地会话元数据
  models.py          # 模型目录及 variants
  status.py          # 无模型调用的服务与配置检测
```

共享的 `mcp/host_gateway.py` 负责将 `host_tools.py` 发布为标准 Streamable HTTP MCP，避免把进程内工具发布逻辑放入 OpenCode 包。Python 使用异步 HTTP 客户端；现有环境已有 httpx 0.28.1、mcp 1.29.0、starlette 1.3.1、uvicorn 0.52.0，使用时应将直接依赖明确写入依赖声明并锁定验证组合，不依赖偶然安装的传递依赖。

## 5. 配置、进程与会话隔离

### 5.1 两种 provider 名称分开

`AIConfig.provider = "opencode"` 表示 WorkNode 后端；OpenCode 消息中的 `providerID` 表示模型供应商，两者不能混用。配置中的 model 保存 `供应商ID/模型ID`，只在第一个 `/` 处分割，保留模型 ID 内部的 `/`。

`AIConfig` 已在末尾追加 `opencode_options`，由 OpenCode 的 options 模块校验。项目配置放 `service_profiles.opencode`；CLI 路径和网关地址不混入 Codex 字段。以下为实际支持的配置格式，网关地址、模型和密钥变量需替换为自己的值：

```yaml
service_profiles:
  opencode:
    model: gateway/example-model
    permission_mode: acceptEdits
    env_vars: []
    opencode_options:
      cli_path: ""
      agent: build
      variant: ""
      start_timeout: 20
      request_timeout: 30
      providers:
        gateway:
          npm: "@ai-sdk/openai-compatible"
          options:
            baseURL: "https://gateway.example/v1"
            apiKey: "{env:WORKNODE_GATEWAY_KEY}"
          models:
            example-model:
              name: "项目编码模型"
```

密钥从生效环境变量读取；示例中需配置 `WORKNODE_GATEWAY_KEY`。运行配置使用环境引用，不把解析后的密钥写入生成文档、日志或协议样本。默认通过运行态配置覆盖供应商地址和认证，不调用 `PUT /auth/:id` 修改用户已有登录。认证存储管理可以作为后续独立功能。[官方自定义供应商与 baseURL 配置](https://opencode.ai/docs/providers/)

### 5.2 服务所有权

服务绑定 `127.0.0.1`，使用端口 0 后读取本进程报告的实际端口；每 run 独立服务密码。Windows 通过原生可执行文件启动并隐藏控制台，避免把 `.ps1` 当可执行文件。持续排空 stdout/stderr，日志有界且脱敏；健康检查核对版本。首个支持基线为 1.18.18，升级经 schema 和事件回归后纳入支持范围。

运行态配置仅作用于子进程。OpenCode 数据使用稳定的项目级目录；配置、缓存和数据位置分别明确设置，避免隔离运行时意外读取或改写用户的全局认证。受管模式如何合并项目 `opencode.json`、`.opencode` 插件和原生技能，必须有明确优先级并进入验收；不能认为 `OPENCODE_CONFIG_CONTENT` 会替换所有继承配置。[官方配置合并规则](https://opencode.ai/docs/config/)

普通停止先设置取消标志、取消 UI 挂起请求，再发本会话 abort；超时后关闭传输并终止本轮自有进程。停止路径不在 Qt 线程 join，也不按进程名杀所有 OpenCode。关闭项目按现有 workspace key 管理所有 run；关闭应用逐个回收自有资源。每 run 独立服务使强制停止不会杀掉其他 run 的服务。

### 5.3 会话归属

续接不仅检查 `.providers.json` 的后端，还检查原生 session 的目录、运行态数据位置与项目归属。同一个原生 session 同时只允许一个活跃 run，使用项目目录与 session ID 的进程内租约；不同 session 可以并发。此租约不承诺控制用户另外启动的 OpenCode 客户端。

转录镜像建议放 `<project>/.worknode/opencode/sessions/`，原生数据库保持为原生续接依据。镜像中的 assistant 消息按原生 ID 去重，不能在每次 SSE 重连时追加一份。`enable_session_store=False` 关闭 WorkNode 镜像；这不等于关闭 OpenCode 自身的会话持久化。

fork 返回新 ID 后再绑定新输出标签；compact 通过 summarize 执行并记录独立用量。自动交接不能误调用现有 Claude 摘要生成器；未完成同后端实现之前禁用对应按钮并解释能力限制。clear 创建新会话，不自动删除用户旧会话。init 不机械映射到原生 `/init`，因为它会生成 AGENTS.md，需要先核对现有业务语义。

## 6. 执行与事件处理规则

### 6.1 一次 run 的时序

1. 解析服务配置、校验能力和归属，准备本轮问答桥、权限桥及可选 MCP 网关。
2. 启动服务，检查健康与版本，创建、fork 或读取目标 session，取得会话租约。
3. 建立带 directory 上下文的 SSE，收到连接确认后才发送 prompt_async；为本轮分配符合该版本约定的 user message ID。
4. 只接受目标 session 和本轮消息链的事件；单独识别子会话，避免历史 idle、其他 run 或后台标题消息污染本轮。
5. 更新文本、工具卡、问题和统计台账；完成事件只是候选，结合本轮 assistant 终态、error、finish 与 session 状态核对结果。
6. 成功时发一次最终结果；失败或取消不发 success。用量和镜像收尾后，finished 恰好一次，最后释放租约、连接、桥和进程。

SSE 读取循环只负责解析、路由和更新台账；权限等待与问题等待创建独立异步任务。不能在读取循环里 await 用户回答，否则后续输出、停止和其他请求都会被堵住。普通请求超时、启动超时、SSE 连接超时和用户等待期限分别管理，不能给整个任务套一个 30 秒超时。

### 6.2 输出与断流

| 事件 | 映射 | 去重与完成规则 |
| --- | --- | --- |
| text delta / part 更新 | `assistant_stream(part_id)` 临时快照 | 按 part 和事件 ID 去重、按时间合并；完成后仅提交一次 |
| reasoning part | `thinking` | 只展示后端公开内容；“显示思考”不等于模型推理预算 |
| tool pending/running/completed/error | `tool_use(id)`、`tool_result(id)` | call ID 稳定；错误工具结果保留，不自动把整轮判成成功或失败 |
| todo.updated | `on_task_list` | 全量清单替换；无原生 ID 时本地维护匹配编号；重复内容按顺序区分 |
| session retry / error | `system:*` 或错误回调 | retry 是运行状态，不能当作已经失败或已经成功 |
| 当前请求确实完成 | `success` 与最终收尾 | 最终结果一次；迟到事件不改变终态 |

实际输出使用新增的 `assistant_stream(part_id)` 临时快照，由主窗口按 run/part 原地更新，不归档；完成分析输出时转为 `assistant`，最终回复只通过 `success` 提交一次，并移除临时节点。浏览器验证覆盖 HTML 转义、原地更新和两轮互不删除，Claude/ChatGPT 原有输出回归保持通过。

用户消息 ID 按锁定版本的原生排序格式生成，不能仅满足 `msg_` 前缀便使用任意 UUID，否则会影响与原生回复混排后的历史顺序。[1.18.18 的 ID 生成规则](https://github.com/anomalyco/opencode/blob/v1.18.18/packages/opencode/src/id/id.ts#L48)

断流本身不是完成。先有界重连，再查询目标 session 状态、当前 message 和未答权限/问题，按原生 ID 补齐。是否有事件重放游标必须实测，不能假定 `Last-Event-ID` 可用。无法重建工具执行状态或确认最终内容时，报告“连接中断，结果待确认”；不重发 prompt，因为上次请求可能已经执行。发请求后超时同样先核对 message，不盲目重试 POST。

todo 是 AI 本轮工作清单，不是 WorkNode 业务任务的验收结果；不能把 todo.completed 或退出码 0 直接用于任务回填。

## 7. 权限与用户交互

原生 `permission.asked` 的请求 ID 映射到本轮 PermissionBridge UUID，保留 session/message/tool 关联；卡片决定通过异步任务返回对应原生请求。已取消或过期的卡片不能答复下一轮的请求。没有宿主回调、用户拒绝、等待超时和停止均按拒绝或取消收尾。

WorkNode 的 `always=True` 当前表示**本次 run 后续全部允许**；OpenCode 的 `always` 表示**当前会话中匹配该请求建议模式的后续操作允许**。首版在 WorkNode 桥中保留本轮标志，对每个获准原生请求回复 `once`；不把它翻译成 OpenCode 的持久模式授权。[官方权限语义](https://opencode.ai/docs/permissions/)

权限模式采用明确的本地映射：default 为询问、acceptEdits 允许读写但命令按规则询问、bypassPermissions/acceptAll 在显式拒绝规则之内放行；dontAsk 对需要询问的操作直接拒绝。plan/rejectAll 保留读取工具，拒绝写入、命令执行及有副作用的 MCP。具体原生规则和 agent 的叠加优先级要用锁定版本验证，不能仅选择 plan agent 就宣称只读。

Claude 的 `Bash(...)` 和 MCP 拒绝规则只转换已明确支持的形式，不做字符串替换式猜测。无法保持含义的规则启动前报错。OpenCode 权限规则不是操作系统沙箱，不能将它展示成与 Codex sandbox 等价的能力；hard budget、max_turns、max_thinking_tokens 等也不能无声降级为提示词约束。

原生 question 的多个问题按原顺序返回答案数组，保持多选和自由文本；拒绝使用 reject 接口。停止意图先设置取消状态，再处理答复。非阻塞 user.confirm 继续由宿主登记卡片，用户稍后作答的落盘和下次注入逻辑保持现有语义。

## 8. MCP 适配方式

实现采用 WorkNode 进程内、本轮独立的标准 MCP HTTP 服务，服务中的 handler 继续调用现有 Python 工具与 UI 桥。这样 hypium、actions 和确认工具可以保留宿主内存状态；独立 Python 子进程无法直接共享 Qt 回调和挂起 Future。

`host_tools.py` 负责中立工具装配、schema 校验、项目 roots、拒绝规则、响应类型和 lazy describe/call；MCP 网关负责协议和鉴权；OpenCode 只负责连接网关。注册工具名需做稳定映射，输出和策略继续使用 WorkNode canonical 名称，不能把服务端自动拼接的名字当成现有 `mcp__...` 名称。

网关只监听 loopback，使用本轮令牌，并跟随 run 关闭；每轮拥有自己的工具注册与加载状态。外部 MCP 可经共享连接器转发，保留 stdio、SSE、Streamable HTTP 的差异及 elicitation。若选择直接注册外部服务，必须先确认 OpenCode 对该协议和 headers 的支持，不能机械转换 WorkNode 的 type 字段。

复用现有的设备租约、图片与二进制响应、动作注册表、外部 MCP roots 和上下文限制。验证至少覆盖：工具发现、describe 后 call、工具异常、多轮续接重新加载定义、阻塞/非阻塞问答、MCP elicitation、停止时 Future 与连接的清理。已有 `harmony_docs` 独立 stdio 入口可作标准 MCP 对照，不代表所有内建工具已经支持外部发布。

MCP 工具等待期限单独配置和验证，不能直接沿用普通 HTTP 请求超时。hypium 长任务和等待人工答复时，需确认 OpenCode 与 MCP SDK 两端都保留连接，并能在停止后及时取消。

## 9. 用量、费用与变更审阅

### 9.1 用量口径

锁定版本源码已将输入拆为新增输入与缓存，将输出拆为普通输出与推理。WorkNode 消费规范化后的字段，不再减一次缓存。[1.18.18 的 getUsage 实现](https://github.com/anomalyco/opencode/blob/v1.18.18/packages/opencode/src/session/session.ts#L321)

| WorkNode 字段 | 来源与含义 |
| --- | --- |
| provider | 固定 `opencode`；另存 model_provider_id 和 model_id |
| input_tokens | `tokens.input`，不再扣缓存 |
| cache_read_tokens / cache_creation_tokens | `tokens.cache.read` / `tokens.cache.write` |
| output_tokens | `tokens.output + tokens.reasoning`，与既有总输出口径对齐 |
| reasoning_tokens | 单独留存的输出子集，聚合时不能再加进 output_tokens |
| tool_calls | 本轮实际工具 call ID 去重计数，不按 delta 条数计数 |
| model_requests | 兼容字段记录可见的已完成模型回复，并标记 `model_requests_complete=False`；界面不将其标成完整底层请求次数 |

以已完成的 assistant 消息为记账单位，part 的 step-finish 与 message 的 tokens 互为核对来源，不能两边都累加。只计入本轮新消息；恢复历史、重连全量更新不得重复收费。多模型和子会话分别归集；不能把所有消耗套用最后一个模型的单价。无法覆盖的后台请求应标记统计范围，不宣称得到完整账单。

兼容字段 `num_turns` 若保留 1，只表示一次 OpenCode prompt 调用，不是一次底层模型推理；界面应按后端展示“调用轮数”，不继续统一叫“SDK 轮数”。模型请求次数、工具次数与用户交互次数分开。

费用优先采用该服务、该模型配置的价格；否则可显示 OpenCode cost，并标注“OpenCode 估算”。源码中的 cost 主要是按模型价格计算的值，不能沿用“网关注”标签，也不能把缺少价格时的 0 当作已确认免费。先扩展 make_record、聚合与展示以保留 provider、reasoning、模型分项和费用来源；旧记录继续可读。

### 9.2 diff 与回退

首版将有明确文件名和 patch 的原生 diff 映射为现有工具 diff 展示。缺少必要字段时显示能力限制，不制造空的变更卡。只有获得完整 before/after 快照、确认文件当前内容和归属后，才调用支持接受/拒绝的 `on_code_change`；并发写入或观测区间不明确的变化应标记归属不确定。

不把累计 session diff 当成每个工具的新修改，也不将整个 session revert 包装成单文件“拒绝修改”。原生 revert/unrevert 后续独立设计，需处理未提交用户修改、并发写盘、会话历史和本地审阅状态的一致性。

## 10. 实施批次与验收

| 批次 | 交付 | 验收门槛 |
| --- | --- | --- |
| A 接入前提 | 固定 CLI/schema、Windows 服务脚本、网关协议核对 | 本机无模型验证已通过；还需指定网关的 baseURL、API 协议、模型 ID 与认证方式，完成最小真实请求 |
| B 扩展点整理 | 注册、生命周期、配置、共享工具和会话服务 | Claude/ChatGPT 旧测试及公开签名通过；导入公共模块不初始化无关 SDK；旧配置和会话可用 |
| C 基础执行 | run、SSE、输出、停止、错误、权限与原生 question | 假服务 fixture 覆盖乱序、重复、断流、超时和取消；真实模型一次完整循环，最终回调和用量各一次 |
| D 工具与项目流程 | 宿主 MCP、todo、续接/fork/compact、技能、流水线和工作产出 | 两项目与同项目两 session 并发；停止其中一轮不影响另一轮；工具和回答不串；上下文及回填规则不变 |
| E 界面与统计 | 服务配置、模型/variant、会话管理、费用和 diff | 所有运行入口均可选择服务；不支持项正确禁用或报错；重启可续接；重复事件不重复展示、记账或回调 |

测试分三层：纯协议与事件 fixture 不启动真实模型；安装版集成检查验证服务和 MCP；明确配置网关后再做真实模型与设备流程。不能用空会话 abort 代替运行中停止测试，不能用 schema 中存在问答接口代替用户答复闭环测试。

上线前必须通过的异常用例包括：启动时取消、权限等待时停止、问题已关闭后迟到答复、POST 超时但后端已接收、SSE 断开但任务继续、同一 session 双启动、非零退出、工具报错后模型重试、token 重复更新、缺少价格、多模型切换，以及进程崩溃后的会话恢复。

## 11. 当前实施结果与复现

OpenCode 已出现在 AI 协助和项目配置的服务列表。共享工具宿主、历史分派、独立配置与计价已接线；原生权限、提问、todo、续接、带历史分叉、clear、压缩、MCP 调用和运行中停止已通过真实 CLI 配合本机模拟 OpenAI 兼容接口验证。模拟接口不调用云模型，不产生云模型费用。

最终组合回归通过 115 项测试，覆盖 OpenCode、共享配置/模型目录、Claude/ChatGPT 兼容入口、工作产出和任务完成判定。用量落盘检查通过 34 项，费用展示检查通过 18 项，会话回报检查通过 6 项；会话上下文检查、流式输出浏览器检查和静态检查也已通过。真实网关由用户稍后在配置页填写，本次未使用云模型凭据。

```powershell
$env:WORKNODE_OPENCODE_INTEGRATION = '1'
.venv\Scripts\python.exe -X utf8 -m unittest tests.test_opencode_provider tests.test_opencode_ui
.venv\Scripts\python.exe -X utf8 scripts/verify_opencode_stream.py
node tests/opencode_stream_browser.cjs ../.worknode/tmp/prose-browser/node_modules/playwright-core .worknode/tmp/opencode-stream-scripts.json
.venv\Scripts\python.exe -X utf8 scripts/verify_opencode_ui.py
```

浏览器检查需要现有测试目录中的 playwright-core 与本机 Chrome。明暗主题排版截图位于 [opencode-ui](validation/opencode-ui/)。验证还覆盖启动时取消、等待宿主 MCP 答复时停止、拒绝权限后结束、重复 SSE 事件、缓存与推理 token 拆分、子会话用量基线和配置不串服务。

原生会话数据库、MCP、CLI 版本和接口已实际运行验证；外部网关凭据、真实云模型、真机 hypium 和长时间稳定性仍需使用实际环境联调。累计 diff 提供展示，原生 revert/unrevert 与单文件安全回退仍不在本次交付范围。
