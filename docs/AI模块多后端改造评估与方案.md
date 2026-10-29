# AI 模块多后端改造评估与方案

评估日期：2026-09-28。状态：设计评估，尚未开发。

2026-10-20 补充：本文保留原评估时点。当前源码已具备 provider 中立入口、Claude 与 ChatGPT/Codex 适配器，不能将下文“改造成多后端”的建议视为尚未开始。新增 OpenCode 的当前架构核实与实施边界见 [OpenCode 接入方案](OpenCode接入方案.md)。

## 1. 结论与工作量

可以将 `core/ai_module` 改造成通用编码 agent 接入层，保留现有调用接口、回调和输出格式，在内部切换 Claude、Codex 或自定义 agent。建议保留 Claude 为默认后端，逐步提取共享运行逻辑，再接入 Codex。

这属于中等偏大的架构改造，不是替换一个 SDK import。难点主要在工具桥接、权限语义、历史恢复、变更追踪和取消清理；文本输出本身相对容易。

| 交付范围 | 估算 | 能得到什么 |
| --- | --- | --- |
| 技术验证 | 2–3 人日 | 确认 Codex SDK 的事件、审批、取消、Windows 启动和工具接入边界；形成可继续/需调整的结论 |
| 最小可用版本，累计 | 10–15 人日 | Claude 默认兼容；配置切换 Codex；基本流式输出、总结、取消、同后端恢复、直接文件修改展示；为缺失能力明确报错或禁用 |
| 当前主要功能兼容，累计 | 基础 20–31 人日；含约 25% 风险余量按 25–40 人日安排 | 补齐工具与人工交互、会话管理、命令修改追踪、用量、配置选择、并发和回归验证 |
| 后续接一个自定义 agent | 遵循约定协议约 3–7 人日；非结构化 CLI 约 8–15 人日以上 | 取决于其能否提供结构化事件、审批、取消和恢复；不含开发 agent 自身 |

人日口径：一名熟悉项目、Python/asyncio/Qt 的工程师，一人日约 8 小时。完整版本按单人约 5–8 个工作周考虑；包含测试、联调和文档，不包含模型服务费用、账号接入等待、agent 自身研发。最小版本是完整版本的子集，不能把两个估算相加。当前尚未进行付费模型调用或 SDK 联调，估算可信度中等，技术验证完成后收敛。

“保持不变”指接口和展示协议兼容，不代表各 agent 的能力完全相同。Claude 原生历史不能直接交给 Codex resume；模型思考等级、预算、权限规则也不能仅按名称一一替换。

## 2. 当前代码的耦合情况

本次按工作区实际代码检查，而非仅根据 SDK 文档推断。`core/ai_module` 是独立 Git 子模块，需要分别管理模块版本和 WorkNode 宿主适配版本。

扫描时模块包含 63 个 Python 文件，其中 21 个文件有直接 Claude SDK import；此外 `core/bridge/permission.py` 也直接依赖 SDK。这个数字不包含只通过配置、工具名称和消息结构形成的间接依赖。`client.py` 约 957 行，承担启动、线程、重试、工具挂载、消息处理、停止等多项职责。数量是本次评估快照，不作为工程验收指标。

| 位置 | 当前职责与依赖 | 建议处理 |
| --- | --- | --- |
| `core/ai_module/__init__.py`、`client.py` | `run_claude` 等入口、客户端注册表、线程和 ClaudeSDKClient | 保留入口；内部委派统一运行器与后端 |
| `config.py`、`ai_config.py`、`options_builder.py` | 配置保存及 ClaudeAgentOptions 构建 | 配置兼容保留；SDK options 构造下沉到 Claude 后端 |
| `message_handler.py`、`run_metrics.py` | Claude 消息类、工具块、结果及 token 解释 | 后端解析原始消息，公共层输出旧协议 |
| `core/bridge/permission.py`、`permission_tool.py` | Future/UI 桥与 PermissionResult 混在一起 | UI 桥返回中立决定；Claude 后端构造 PermissionResult |
| `actions.py`、`lazy_mcp.py`、`ask_user_tool.py`、`history_tool.py`、`mcp/*` | 业务工具、SDK 装饰器和进程内 MCP server 混合 | 拆开业务 handler、工具定义和发布方式 |
| `session_store.py`、`session_fork.py`、`session_context.py`、`session_handoff.py`、`context_budget.py` | Claude 转录格式、恢复/分叉 API、上下文估算 | 统一会话索引；原生转录和恢复由后端管理 |
| `code_changes.py`、`shell_changes.py` | Write/Edit/MultiEdit 识别、Claude hooks、执行前后快照 | 提取公共快照与审阅逻辑，保留后端专属捕获方式 |
| `project_runtime.py`、`project_memory.py`、`image_read_guard.py` | Claude 配置、内存目录、SDK 私有恢复适配及 Read deny 规则 | 原样收敛到 Claude 后端；目录约定由公共层提供 |
| `ui/main_window.py`、`ui/start_work.py`、`core/output_phases.py` | 依赖 subtype、回调、会话数据和三阶段展示 | 展示协议不变；少量内部会话查询和能力读取需改为公共服务 |

可优先复用：技能文本与变量渲染、任务业务、输出归档、文件指纹存储、diff 渲染、回退冲突检测、Qt 信号和现有输出控件。复用前仍需移除这些模块入口链上的 SDK import，不能只改顶层 `__init__.py`。

## 3. Codex 接入选择与依据

当前官方文档提供 Python 包 `openai-codex`，包含同步/异步客户端，底层控制本地 app-server；发布包绑定 CLI runtime。TypeScript SDK 也是可选方案，但本项目为 Python，不建议默认增加 Node.js 桥接进程。[官方 Codex SDK 文档](https://learn.chatgpt.com/docs/codex-sdk)

官方 app-server 提供双向事件、审批、会话及中断接口，适合 WorkNode 这种带交互的宿主。本方案以该协议能力为接入边界：优先验证 Python SDK；如它不能完整透传所需事件和服务端请求，则在同一个 CodexBackend 内改用 stdio JSONL 客户端。此选择不影响上层接口。[官方 App Server 文档](https://learn.chatgpt.com/docs/app-server)

本机只做只读检查：当前 PATH 中 Codex 来自 VS Code 扩展，版本 `0.155.0-alpha.16.3`；`.venv` 尚未安装 `openai_codex`。不能将扩展目录路径或该预发布版本写成产品依赖。实施时应固定 SDK/runtime 版本，对照该版本生成的 schema 建立契约；文档新能力不自动等于安装版本可用。

不建议主链路只运行一次 `codex exec` 再解析自然语言，也不建议把 Responses API 当成现成编码 agent 替代：后者还需要自行实现工具执行、会话、权限等运行循环，属于另一个工作量范围。自定义 agent 可以使用这些技术实现，但应通过同一后端协议接入。

## 4. 对外兼容边界

### 4.1 调用方式

保留现有导出：`ClaudeConfig`、`run_claude`、`stop_claude`、`force_kill_claude`、`is_claude_running`、`remove_client`、`run_client_key`，以及 SkillRegistry、ActionRegistry 相关入口。旧名称作为兼容门面，不强迫宿主全面更名。

`run_claude(user_prompt, config, *, on_output, on_error, on_finished, on_session_id, on_status, on_usage, client_key)` 的参数、默认值及返回行为保持兼容。配置新增字段置于现有字段之后，避免破坏位置参数调用；已有配置未写后端时仍走 Claude。可另增 `AgentConfig` / `run_agent` 等中立入口，但不要求旧调用迁移。

建议新增 `backend="claude"`、`backend_options={}`；后端选择保存在项目配置并可被本轮覆盖。保留现有 model、effort 等字段，内部转换成中立 RunRequest。后端专用参数进入对应命名空间，不直接混入另一个 SDK 的构造参数。

### 4.2 回调与输出

| 现有协议 | 保持的行为 |
| --- | --- |
| `on_output(text, subtype)` | 保持字符串参数；保留 `assistant`、`thinking`、`success`、`system:*`、`tool_use(id)`、`tool_result(id)`、`tool_diff(id)` |
| `on_error(text)`、`on_finished(code)` | 保留现有语义；当前空错误文本触发 finished(0)，正常结束和用户取消均可能为 0；不能把 0 直接解释为任务成功 |
| `on_session_id(str)` | 保持字符串接口；关联后端和原生会话 ID 的信息另存索引 |
| `on_usage(dict)` | 保留原有字段名称及含义，不把累计 token 重复计入 |
| 配置中的 `on_permission_request`、`on_ask_user`、`on_task_list` | 保留当前参数形状和现有 UI 桥接 |
| `on_code_change(dict)` | 保留 change_id、file_path、tool、reason、reason_key、before/after、存在性、项目目录及快照引用等现有字段 |
| Markdown 归档与 HTML 展示 | 保留 run 分组及 `AI_PHASE:analysis/development/summary/plain` 标记，旧记录继续可读 |

先用脱敏事件样本固定真实回调序列、工具文本包装和字典字段，再改内部实现。不能仅检查“最终显示出来了”：消息顺序、错误收尾、取消、重复事件和代码卡片去重也是协议。

## 5. 推荐架构

```mermaid
flowchart TD
    UI[现有 UI / 流程 / 技能调用] --> Facade[兼容门面 run_claude / ClaudeConfig]
    Facade --> Runner[公共运行器：隔离、生命周期、配置校验]
    Runner --> Claude[ClaudeBackend]
    Runner --> Codex[CodexBackend]
    Runner --> Custom[CustomAgentBackend]
    Claude --> Events[统一 AgentEvent]
    Codex --> Events
    Custom --> Events
    Events --> Bridge[旧回调与输出协议转换器]
    Bridge --> UI
    Runner <--> Services[会话索引 / 工具服务 / 审批桥 / 文件快照]
```

建议新增目录，以下仅是设计：

```text
core/ai_module/
  client.py                    # 旧入口转发、兼容客户端
  config.py                    # 旧配置兼容
  runtime/                     # runner、events、capabilities、legacy_output
  backends/
    base.py                    # 后端契约及注册表
    claude/                    # SDK 专属 options/messages/hooks/session/storage
    codex/                     # SDK/协议传输、事件转换、审批、会话
    custom/                    # 通用进程协议适配
  services/                    # tool_registry、sessions、changes、storage
```

公共运行器持有 run_id、client_key、取消状态、待答请求和结束状态。后端负责启动、产生事件、响应请求、中断、关闭、恢复/分叉、列出能力。每次运行固定使用一个后端，不允许中途替换其 SDK。

中立事件建议包含 `schema_version`、`run_id`、`sequence`、`event_id`、`kind`、`item_id`、`payload`；原生 ID 和原始事件放内部元数据，不直接暴露 SDK 对象。事件种类包括会话、文本、可公开推理摘要、工具开始/输出/结束、文件变化、审批、问答、任务、用量、错误和运行结束。

统一状态建议为 `starting/running/waiting/completed/failed/cancelled`。每个 run 只进入一次终态；终态后迟到事件不再改变任务结果。流断开不等于成功；有后台任务时不能仅凭一条最终文本就结束进程。同一工具的流式 delta 和 completed 全量结果需按 item ID 去重，不能重复追加。

## 6. Codex 事件映射设计

下表是拟定适配规则；事件名称依据官方协议，实际字段需在技术验证阶段用固定 runtime 的 schema 再确认。[App Server 事件与审批说明](https://learn.chatgpt.com/docs/app-server)

| Codex 事件/内容 | 统一层处理 | 对外保持 |
| --- | --- | --- |
| thread 建立/恢复 | 记录后端、原生 ID 与公共会话关联 | on_session_id + system:init |
| `item/agentMessage/delta` | 按 item 聚合；区分普通说明和最终回复 | assistant；最终回复在成功终态映射 success |
| `item/reasoning/summaryTextDelta` | 仅接收后端实际公开内容 | thinking，可折叠分析区 |
| `item/started` / `item/completed` 中命令、MCP 工具项 | 规范化工具名、参数、状态及稳定 ID | tool_use / tool_result |
| `item/commandExecution/outputDelta` | 有界缓存、按序输出，终态避免重放 | 现有工具结果格式 |
| fileChange 项、`turn/diff/updated` | 区分单次修改与累计 diff，关联快照并去重 | on_code_change；不具备完整快照时 tool_diff |
| `item/commandExecution/requestApproval`、`item/fileChange/requestApproval` | 后端请求 ID 映射到宿主审批 UUID | 现有权限卡片 |
| `item/tool/requestUserInput` | 选项和回答映射；超时、取消清理 | 现有问答卡片 |
| `thread/tokenUsage/updated` | 区分线程累计、单轮用量和增量 | on_usage |
| `turn/completed` | completed/failed/interrupted 分别进入正确终态 | success 或错误；finished 恰好一次 |

最终回复需要缓冲/路由策略：不能把已经作为 assistant 全量输出的内容再无条件完整输出一次。应利用后端阶段信息或 item 终态识别最后回复；缺少阶段标识的版本在 turn 完成后确定最终 item，并由兼容转换器处理展示与结果回调，不把普通说明误报为 success。

现有三阶段规则继续成立：读取、检索和命令执行先属于分析；确认实际代码变化后输出开发卡片；成功最终答复进入总结。分析与开发可以交替。不能从“执行了 shell”直接判断为开发，也不能承诺后端提供全部内部思考过程。

## 7. 最耗工作量的兼容点

### 7.1 文件修改、hooks 和可回退能力

现有 Claude shell hooks 可以在工具执行边界做快照；普通文件工具的消息监听仍可能晚于实际写盘，代码已包含污染检测。这是已有约束，通用层不能把它包装成“每个修改必定可回退”。

Codex 的 started 通知不能直接当成可阻塞的 PreToolUse hook；收到通知时文件可能已经变化。审批回调也不覆盖自动批准的所有操作。方案采用分级证据：

1. 后端提供可靠执行前回调时，先快照再允许执行。
2. 文件修改项提供 diff 时，保留后端 diff；同时尽可能使用运行开始前的有界基线以及连续修改快照。
3. 对命令间接产生的变化，结合命令路径候选、目录清单和执行前后观察；路径提取只是候选发现，不能保证命令只修改这些路径。
4. 同一项目并行运行或用户手动编辑时，保留 `attribution_uncertain`，不得将观察区间内全部变化归因给该 agent。
5. 快照缺失、二进制、大文件、无法确定执行前状态时，提供只读 diff/状态说明；不伪造 before，不启用无依据的自动回退。

保留 `.worknode/files` 中按路径/内容指纹存储的快照，保留当前回退前比对 after 的冲突保护。不以 `git diff HEAD` 作为某次 AI 修改的唯一依据，因为它会混入用户原有未提交修改。对同一文件的多次修改、删除、新增及命令失败后部分写入均需覆盖。

### 7.2 权限和人工交互

拆出中立 `PermissionDecision`，再由各后端转换。Claude 的工具白名单、bypassPermissions、acceptEdits 与 Codex 的审批和沙箱是不同维度；没有完全等价映射时应阻止运行或明确说明差异，不能静默扩大权限。

工作区内写入、额外目录、网络访问、按命令授权分别建模。现有 `.png` Read deny 不能直接当成 Codex 通用文件禁读能力；无法强制执行的规则不能用提示词冒充权限限制。

审批等待不阻塞事件读取；同一 run 的请求由 UUID 路由，停止时全部释放。同意/拒绝、修改后参数、记住本轮授权、过期回答、进程退出后回答都要有明确处理。后端返回不支持的授权范围时保持保守行为。

### 7.3 内建 MCP 与宿主工具

现有 tools 是 Claude SDK 进程内对象，不能直接传给 Codex 子进程。保留业务函数，抽取中立 `ToolSpec(name, description, input_schema, handler)`，按后端发布。

Claude 仍用原进程内 MCP；Codex 优先用标准 MCP 传输连接宿主工具服务。需要设计工具服务到 WorkNode 主进程的受控 IPC，携带 run_id，才能保留 Qt 问答、任务列表和宿主 action。不能简单把包含闭包的 handler 放入一个独立脚本。

动态工具可作为备选，但当前官方将 `dynamicTools` / `item/tool/call` 标为实验能力，不作为首期唯一通路。完整版本必须覆盖普通文本、图片内容、工具错误、超时和大结果截断；hypium 的回图和预算规则不能因换后端丢失。[动态工具说明](https://learn.chatgpt.com/docs/app-server#dynamic-tool-calls-experimental)

### 7.4 会话与跨后端切换

保留旧 Claude session_id、旧转录目录和旧输出记录，不批量重写。新增中立会话索引，记录公共 ID、backend、native_session_id、父会话、项目、输出路径和 schema 版本。旧记录没有 backend 时解释为 Claude；新 Codex 会话使用独立公共 ID，避免与旧字符串碰撞。

同后端恢复/分叉通过相应后端实现；不能继续让公共服务直接读取 Claude JSONL 来推断全部会话状态。`on_session_id` 仍返回字符串，UI 内部所有涉及 SDK 会话查询的位置改走 SessionService。

Claude 切 Codex 时，新建 Codex 原生会话，继承用户目标、约束、已确认结论、未完成任务和相关文件，不继承 Claude 原生转录结构或隐藏状态。界面和归档明确这是“新会话继承上下文”，不是无损恢复。新后端不可用时不自动跨后端重试已经可能产生副作用的任务。

### 7.5 模型、思考深度及用量

backend 表示运行框架，model 表示模型，两者独立；Claude SDK 使用第三方兼容模型不等于切换成 Codex agent。现有默认模型 `glm-5.2` 只延续在 Claude 配置，不能盲目传给 Codex。

模型与 effort 按后端/模型能力显示；Codex 可查询 `model/list`。保持现有选择控件位置，但不把 Claude 的全部思考等级强加给另一个后端。不支持的 max、budget、max_turns 等需启动前验证，不能静默忽略。[模型能力查询](https://learn.chatgpt.com/docs/app-server#models)

现有 input_tokens 表示不含缓存的新增输入。若后端上报输入包含缓存，应扣除可明确识别的缓存部分；缓存写入没有数据就不假造。累计用量需做基线差值或按轮去重。费用未知时不传 cost_usd，不能显示成“免费”；num_turns、模型请求次数、工具次数分别统计，缺少证据的字段不推算为精确值。

### 7.6 存储、进程与可选依赖

保留已完成的 `.worknode/claude`、`tmp`、`cache`、`memory`、`sessions`、`files` 约定。建议 Codex 原生状态位于 `.worknode/codex`，中立会话索引与事件归档放 `.worknode/agents`；共享记忆是 WorkNode 管理的内容，各 agent 原生记忆功能不假定互通。

Codex 的目录重定向、认证及配置读取在技术验证阶段确认，使用子进程专属环境，禁止修改宿主全局环境影响并行任务。不要把 Claude 的 autoMemoryDirectory 或私有 session_resume 适配用于 Codex。认证只通过后端明确支持的方式配置，文件不进 Git，日志脱敏。后端配置路径能力以固定版本官方说明为准。[配置参考](https://learn.chatgpt.com/docs/config-file/config-reference)

首期建议每个运行持有自己的后端连接/进程，便于强制停止只影响该 run；同一原生会话禁止并发写，其他并发任务应分叉或排队。后续若共享进程，需要另外设计引用计数和不能误杀其他会话的强制停止策略，不纳入首期优化。

SDK 按后端延迟导入。Codex-only 安装应能加载公共接口、配置、技能和工具注册表而不安装 Claude SDK，反向也成立。`core/bridge/permission.py` 的依赖外泄必须同时消除；子模块通过注入宿主服务工作，不继续扩大对 WorkNode `core.bridge` 的直接依赖。

## 8. 自定义 agent 的接入约定

提供两种方式：Python Backend 实现，或可执行程序通过版本化 JSONL 双向协议连接。推荐第二种支持不同语言。

协议最小要求：初始化/能力声明、开始运行、带 ID 的事件、明确终态、取消、关闭。可选能力包括 resume、fork、审批、人工问答、工具服务、结构化文件修改、公开推理摘要及用量。未声明能力时公共层不假定存在。

stdout 只用于协议，stderr 用于日志；规定 UTF-8、单帧上限、超时、心跳、退出码和错误帧。大文件内容通过 `.worknode/files` 引用传递。工具/审批请求响应必须携带 request_id，不从聊天文本识别“同意”。协议不合法或断流按失败收尾。

纯文本 agent 可以做降级适配，但只能承诺文本、取消和最终结果，无法自动获得准确的工具生命周期、权限控制、文件修改归因和原生恢复。完整版本交付协议及假后端契约测试，不包含一个真实自研编码 agent 的实现。

## 9. 实施阶段与成本拆分

| 阶段 | 工作内容 | 人日 | 退出条件 |
| --- | --- | --- | --- |
| A | 输出契约冻结；Codex 技术验证；固定 SDK/runtime | 2–3 | 原始事件样本、能力差异清单、接入方式确定 |
| B | 门面、RunRequest/AgentEvent、运行器；Claude 逻辑归位 | 4–6 | 原 Claude 调用回归通过，默认行为不变 |
| C | Codex 文本/工具事件、取消、错误及原生会话恢复 | 3–5 | 相同 UI 下可运行/停止，事件不重复、结束一次 |
| D | 宿主工具服务、权限/问答/任务桥接及变更捕获 | 4–6 | 核心交互可用，变更证据与回退边界准确 |
| E | 会话索引、跨后端继承、目录、模型/effort、用量 | 3–5 | 老数据可读，新数据隔离，配置切换明确 |
| F | Windows/并发/失败恢复、打包、契约测试、文档 | 4–6 | 验收矩阵通过，可回退发布 |
| 合计 | 不含风险余量 | 20–31 | 完整主功能范围 |

最小版本可先做到 B+C 和必要的配置/文件 diff 子集；此时 Codex 的宿主 MCP、完整分叉管理、跨后端交接和命令改文件可回退能力不宣称已交付。额外适配第三方框架或全面覆盖 Linux/macOS 分发应另行估算。

关键验证如果不通过，优先缩小能力声明或调整后端传输，不改现有外部格式来迁就某个 SDK。若需自己维护完整 JSON-RPC 客户端、修补 runtime 或重构全部宿主工具服务，预计靠近上限，必要时重新估算。

## 10. 验收与回退

至少覆盖以下场景：

- 旧配置无需 backend 字段；旧导出、直接导入 ClaudeAIClient 的内部调用及现有回调继续工作。
- Claude 与 Codex 分别完成只读分析、实际改文件、最终总结；分析/开发可交替，旧 Markdown 回放不变。
- delta 和 completed 同时到达无重复，错误/取消不触发成功任务推进，finished 恰好一次。
- 新增、修改、删除、多次修改、命令失败后部分写入、用户原有修改、并发编辑、大文件及非 UTF-8 均有正确证据边界。
- 审批/问答等待中停止、拒绝、超时、迟到响应、强制杀进程不会卡死 UI 或影响其他项目。
- 同后端恢复/分叉、重启后恢复、跨后端继承，以及旧 Claude 历史和新索引共存。
- 宿主 action、history、任务、codegraph-mcp、hypium 文本和图片工具可用；未安装可选工具时按当前规则降级。
- token 含缓存/不含缓存、累计/增量、费用缺失，不发生重复累计或把未知显示成精确费用。
- Codex-only/Claude-only 环境可以导入并运行对应后端；多个项目的目录和认证不串用。
- Windows 的启动、隐藏子进程窗口、管道退出、取消、子进程清理与 SDK 版本升级检查通过。

复用现有 output_phases、code_changes、shell_changes、project_runtime、multi_client、permission_inline、ask_user_modes、session/fork/handoff 和 options_builder 等验证脚本；先记录已有失败基线，区分原有问题与本次回归。新增后端契约样本回放和少量真实端到端验证，不依赖大规模付费测试。

默认后端始终保持 Claude，Codex 先按项目启用。保留旧会话目录，索引采用增量迁移。回退时切回 Claude，新 Codex 记录保留但不交给 Claude 恢复；子模块和宿主版本配套回退。

## 11. 建议的第一步与本次边界

后续获准开发时，先做阶段 A：冻结旧回调契约，验证 Codex Python SDK 所需事件/审批/工具路径，以及没有全量 hooks 时的快照策略。确认后再开展结构重构，避免先搬文件后发现核心能力无法对应。

本次只新增本方案文档，未安装 SDK、未启动模型任务、未修改业务实现。文中目录、协议、估算和映射属于建议设计；官方已有能力与本地尚未验证项已分别说明。
