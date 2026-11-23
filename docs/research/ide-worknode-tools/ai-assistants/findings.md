# CodeGenie / Gemini 反编译与 WorkNode 适配

分析日期：2026-10-17。对象是本机发行包：DevEco Studio **26.0.0.851** 的 CodeGenie，以及 Android Studio **AI-261.25134.95.2612.15822958** 的 Gemini。采用 REA 档案清单、CFR 0.152 聚焦 JVM 反编译、5 份 `javap -p -c -s` 字节码交叉核对，以及 CodeGenie 4 个前端资产的 REA 静态分析。没有启动 IDE、登录账号、读取用户 token、执行模型请求或连接设备。

结论：两者的主要可借鉴部分都是“IDE 上下文 + 模型会话 + 工具执行 + 变更审阅 + 设备验证”。WorkNode 已有其中的大部分代理基础设施，适配重点应放在设备、性能采集产物和编辑器缓冲区的接入，继续使用现有 AI 引擎。

## 证据与覆盖范围

完整的可定位结论在 [feature-evidence.json](feature-evidence.json)，共 26 条，分别标注 `static-observed`、`inferred-design`、`unknown`。发行包、217 份选取的伪源码、对应 500 个含内部类的字节码成员、5 份 javap 文件的哈希在 [analysis-manifest.json](analysis-manifest.json)。这些是可读伪源码，不是厂商原始源码；Kotlin coroutine 有标明结构化失败的片段，不能当作可重新编译工程。

REA 档案父证据：

| 发行包 | REA Evidence ID |
| --- | --- |
| CodeChat.jar | `ev_df9cf00da006f288c90a47ba110c9ca55b008942f5cb5a24973f6d11ce4b1fc2` |
| codegenie-infrastructure-26.0.0.851.jar | `ev_74a26507e0846cdcd22abb761a50141a1ba7fa346366942acf1ce0653e63adbb` |
| Gemini aiplugin.jar | `ev_fe8c8d6ed7e367f7e9f8c0f5db0b5373a21013078e1d90d72f2ecd6784cafd77` |
| CodeGenie 前端选取资产 | `ev_b9cb6f392b8335647d977ad0b629dbf742d9e2d3cf0ffde2c8db7c3650781b56` |

前三项是档案结构证据，**方法行为由 CFR/javap 补充证据支持**，不能把 REA member inventory 本身说成方法级反编译。前端的 3 个 JS 解析无失败，但语义图触及 18,000/30,000 节点限制，存在 45,194 个语义 unknown；未重复整包分析，也未把图的未知处当成不存在。导出的 [REA 完整前端账本](evidence/rea-codegenie-frontend-bundle.json.gz) 保留 2 条记录，压缩前 83,304,095 字节，SHA 校验见其 [manifest](evidence/rea-codegenie-frontend-bundle.json.gz.manifest.json)。JavaScript 未执行。

## CodeGenie：实际链路

```mermaid
flowchart LR
    UI[React/JCEF 页面] --> Dispatcher[MessageDispatcher]
    Dispatcher --> Handler[AgentHandler]
    Handler --> Chat[AgentChatService]
    Chat --> Executor[AgentExecutor]
    Executor --> LLM[LLMService / 协议客户端]
    LLM --> Stream[文本/思考流回调]
    Stream --> UI
    Executor --> Gate[ToolCallbackProcessor]
    Gate --> Builtin[文件/终端/编译/检索工具]
    Gate --> MCP[MCP 工具]
    Builtin --> Result[结果与 Diff]
    MCP --> Result
    Result --> Executor
```

### 入口、上下文和会话

`MessageDispatcher.dispatch` 解析前端 JSON，经扫描出的 `@RequestMapping` 调用三参数 handler；`AgentHandler` 注册 `agentChat.init/chat/invokeTool/cancelStreaming`、白名单与自动工具模式、单个/全部接受和拒绝 Diff。这是一个有明确宿主边界的 JCEF 桥。[Dispatcher:47](decompiled/codechat/com/huawei/codegenie/chat/cefrouter/MessageDispatcher.java#L47)、[AgentHandler:207](decompiled/codechat/com/huawei/codegenie/chat/cefrouter/handler/AgentHandler.java#L207)。

`AgentChatRequest` 的真实字段包括 `agent/model/type/chatId/userInput/imageInput/selectedFileList/knowledgeBaseList/cursorContext/reAnswer/enableThinking/isCompileFix/isApiChangeFix/apiChangeFixContext/menuTask/promptReferenceContext/metaData`；`project` 由宿主赋入。它区分用户输入、显式附件、知识库、光标上下文及功能场景。[DTO:20](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/agent/model/dto/AgentChatRequest.java#L20)。

`AgentChatService` 用 agent + model + project location hash 索引代理，`SessionManager` 按 `chatId` 保存上下文，每轮生成新的 `sessionId`。增强问答返回前会检查上下文身份、sessionId 和 `USER_CANCELED`，防止已取消或已替换任务的 completion 混入当前页面。[initAgent:78](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/agent/AgentChatService.java#L78)、[过期响应过滤:208](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/agent/AgentChatService.java#L208)。

### 流式响应和工具循环

`AgentExecutor.coreTask` 每轮调用模型，处理排队/重试、响应校验、工具调用及下一轮消息。默认 100 步，某些超时/限流最多重试 3 次；超过步数经确认才继续。`handleToolExecution` 校验工具参数 JSON，把工具结果加入 ChatMemory，再发下一轮请求。[循环:330](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/agentic/executor/AgentExecutor.java#L330)、[工具结果:748](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/agentic/executor/AgentExecutor.java#L748)、[字节码交叉核对](evidence/codegenie-executor.javap.txt)。

`DefaultStreamingChatResponseHandler` 分别处理文本、thinking、完成和错误，`MessageEmitter` 把片段发回前端。取消设置 cancelFlag，并沿 Executor 撤销工具任务、子代理与模型流；不只是把 UI loading 改成 false。[流回调:68](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/agent/chat/response/DefaultStreamingChatResponseHandler.java#L68)、[取消:821](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/agentic/executor/AgentExecutor.java#L821)。

工具生命周期是 `SUBMITTED -> FINISHED -> SUCCESS/ERROR`，拒绝为 `CANCELLED`。这里的 `FINISHED` 表示“用户已允许、开始实际执行”，不能按普通英文直译为工具已经执行完成。`confirmExecute=false` 明确生成用户拒绝说明。自动模式/命令白名单按会话和工具保存，`isNeedAuthorize` 决定是否需要交互。不要把这套源码中的测试模式或 auto 开关等同于通用安全策略。[事件处理:126](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/llm/processor/ToolCallbackProcessor.java#L126)。

前端真实工具回传 JSON 使用 `chat_id/name/tool_call_id/parameters/confirm_execute/agent/model/result_type`，调用键 `agentChat.invokeTool`。压缩 JS 的 character offsets 和摘录在 [frontend-bridge-excerpts.json](evidence/frontend-bridge-excerpts.json)。这些是已匹配的静态消息形状，未执行通信。

### 模型、MCP 与云边界

`LLMService.createLLMClient` 真正包含 OpenAI、华为内置、Google AI Gemini、Anthropic、Ollama 和 RAG 协议分支。OpenAI/Anthropic/Ollama 客户端实际构造模型，不是仅凭第三方 JAR 的存在推断支持。OpenAI 使用配置的 `baseUrl/apiKey/model`；华为内置使用 `TokenManager` 和发行包 URL 配置，携带 `Chat-Id/Session-Id/lang`。[工厂:143](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/llm/LLMService.java#L143)、[OpenAI:75](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/llm/clients/base/OpenAIClient.java#L75)、[内置客户端:73](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/llm/clients/base/InnerClient.java#L73)。没有读取任何真实账号值，也没有请求这些端点。

`McpServerConnector` 分别构造 stdio、SSE、Streamable HTTP，传入 command/args/env 或 URL/headers。`ToolExecuteProcessor` 在内置工具与 MCP 间路由，等待上限 300 秒并支持 Future 取消。[传输构造:94](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/mcp/McpServerConnector.java#L94)、[路由:68](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/llm/processor/ToolExecuteProcessor.java#L68)。WorkNode 不需要引入厂商 JAR 来获得这类通用能力。

### 编辑、终端、检索和生成

`EditFileTool` 使用 `file_path/old_string/new_string/replace_all`；读取 IntelliJ Document，匹配旧文本，写回并保存，联动 Diff 缓存。`BuiltinDiffManager` 支持逐文件和全部接受/回退。[EditFile:81](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/tools/builtin/toolset/EditFileTool.java#L81)、[Diff:153](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/tools/builtin/diff/BuiltinDiffManager.java#L153)。不能据此宣称存在跨文件原子事务或完整并发写入隔离。

`TerminalTool` 的实际实现复用 IDE `TerminalWidget`，监听窗口文本并取最多 200 行；虽然工具描述写“stdout/stderr/exit code”，这段实现不能证明它真的提供三者独立可靠的进程结果。适配 WorkNode 时应使用已有进程/PTY 后端，避免照搬对 IDE 控件内部字段的反射提取。[执行:140](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/tools/builtin/toolset/TerminalTool.java#L140)、[取输出:222](decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/tools/builtin/toolset/TerminalTool.java#L222)。

CodeGenie 有两类检索组件：文档知识库 `rag-core` 和工程语义索引。后者 `SemanticIndexService` 在登录/启用条件下调用 `SemanticSearchManager`；Java 包装指定 `embedding_model/VESO-model/VESO-25M/model_fp16.onnx`、768 维、SQLite `semantic_search/db/index.db` 和 LanceDB，再进入 JNI `nativeIndex`。因此可以确认本地 embedding/存储接口，但 **JNI 中的文件遍历、ignore、增量及完整隐私过滤仍未知**。[Java 服务:91](decompiled/codechat/com/huawei/codegenie/chat/semantic/SemanticIndexService.java#L91)、[JNI 边界:35](decompiled/qaagent/com/huawei/bitfun/qaagent/search/SemanticSearchManager.java#L35)。没有把“本地索引”写成“上下文从不上传”：检索结果仍可能进入所选云模型的消息。

行内补全走独立的 `CodeContinuerManager` / `InnerQwen7bProvider`，以光标前后文构造 FIM 提示，支持采纳全部/行/词和取消；这个发行包里的该请求默认 `stream=false`，不能仅因 WebSocket 就称其为逐 token 推流。[FIM:256](decompiled/codegenie-completion/com/huawei/codegenie/continuation/InnerQwen7bProvider.java#L256)、[采纳:159](decompiled/codegenie-completion/com/huawei/codegenie/continuation/CodeContinuerManager.java#L159)。

页面生成 `HarmonyPageManagerImpl` 管理文本/图片输入、图片压缩、第三方模型、临时预览工程、编译/热重载、生成文件保存等步骤。生成单测、编译修复和 SmartProfiler 也有独立入口/工具组合；这说明它们建立在同一模型/工具基础上，而不是一个不可拆分的“万能代码生成器”。[页面管理:219](decompiled/codegenie-page/com/huawei/codegenie/harmony/page/core/HarmonyPageManagerImpl.java#L219)、[单测入口](decompiled/codechat/com/huawei/codegenie/chat/action/ut/GenerateUTAction.java)。SmartProfiler 的本地 trace 查询与云对话细节见 [Profiler 分析](../profiler/findings.md)。

## Android Studio：对应功能与实现差异

| 功能 | 已恢复的关键结构 | 对 WorkNode 有价值的部分 |
| --- | --- | --- |
| 聊天/Agent | 旧 `LlmAgent` 与 v2 `Conversation/Trajectory/ToolCallProcessorImpl` 两套实现同时打包 | 工具调用、请求、产物和消息分别标识，不靠 UI 文本猜状态 |
| 工程上下文 | ContextProvider、AGENTS/skills、BM25/Lucene、`.aiexclude` 和 `.gitignore` | 统一上下文选取、来源说明、排除规则和预算 |
| 设备协作 | List/Connect/Logcat/Screenshot/ADB shell input/pull/wait，按 flag 注册 | 同一设备会话的屏幕、日志和 AI 操作共享后端 |
| 修改与审阅 | replacement chunks、Document checksum、变更抽屉、历史/回滚 | 写前检查当前编辑缓冲区，阻止旧建议覆盖用户新输入 |
| 页面和测试生成 | Compose ScreenshotToCode/MatchUI/Preview/ScreenshotTest 专用 Agent | 截图、源代码修改、构建、预览和验证形成闭环 |
| 模型 | Aida/Gemini、第三方 OpenAI/Anthropic、本地 provider，部分需旗标/配置 | 使用 WorkNode 已配置模型和公开协议，不依赖厂商私有账号 |

### 两代 Agent 和工具协议

插件 XML 同时声明 v1 agent extension points 和 v2 Agent SDK。旧 `LlmAgent.run` 组装模型 prompt、工具/MCP 和执行 harness；v2 `BaseConversationImpl.initializeToolProcessor` 建立 ToolCallProcessor 与工具列表。`ToolCallProcessorImpl` 按 name 找工具、解析参数、创建 handler，设置 `RUNNING/DONE/INVALID`，异常转换成结构化 response。[旧 Agent:138](decompiled/gemini/com/google/aiplugin/agents/LlmAgent.java#L138)、[v2 工具处理:150](decompiled/gemini/com/google/studiobot/agentsdk/harness/ToolCallProcessorImpl.java#L150)。本轮没有确认本机实际启用哪条 UI/运行链，避免把两个世代拼成虚构的一条默认流程。

设备工具是明确注册的能力，`DeviceToolsProvider` 注册 `LIST_DEVICES/CONNECT_DEVICE/LOGCAT/SCREENSHOT/ADB_SHELL_INPUT/ADB_PULL/WAIT`；截图、输入等分别检查 `StudioFlags`。包内有实现不意味着这个版本的用户默认能看到所有按钮。[注册:40](decompiled/gemini/com/android/studio/ml/device/DeviceToolsProvider.java#L40)、[插件扩展](resources/gemini/META-INF/aiplugin-android.xml)。

`RunShellCommandArgs` 包含 `command/description/directory/shell/interactive/timeoutMillis`。工具描述明确 PTY 合并输出，所以 stderr 显示为 captured in stdout。它与 CodeGenie 的 TerminalWidget 抓取路径不同。[DTO:39](decompiled/gemini/com/google/aiplugin/agents/tools/execute/RunShellCommandArgs.java#L39)、[结果协议:190](decompiled/gemini/com/google/aiplugin/agents/tools/execute/RunShellCommandTool.java#L190)。这支持 WorkNode 用结构化执行结果加可选交互终端，而不是让 AI 解析开发者控制台。

### 修改不能覆盖未保存输入

`ReplaceFileContentTool` 把请求转为 `ReplacementChunkArgs`，`ReplacementChunkHandler` 从 FileDocumentManager 读取当前 Document，再比较 `AgentDocumentTracker` checksum；检测其他修改时返回 `fileModifiedBySomeoneElse`。随后计算 replacement diff、申请权限、用 WriteCommandAction 写 Document 并保存、更新 checksum。[路由:88](decompiled/gemini/com/google/aiplugin/agents/tools/write/ReplaceFileContentTool.java#L88)、[checksum:218](decompiled/gemini/com/google/aiplugin/agents/tools/write/ReplacementChunkHandler.java#L218)、[字节码核对](evidence/gemini-edit-handler.javap.txt)。

`ReplacementChunkProcessor` 处理行范围、目标文本、唯一全局匹配、歧义、重叠和部分失败；并非拿模型答案当整文件覆盖。CFR 的 Kotlin 片段有结构化告警，本轮只把明确的调用、参数和拒绝分支视为已恢复，不声称已完整复现其模糊匹配算法。[处理器](decompiled/gemini/com/google/aiplugin/agents/tools/write/ReplacementChunkProcessor.java)。

### 排除、权限和模型边界

`ExcludeFileName` 明确包含 `.aiexclude/.gitignore`；`AiExcludeServiceImpl` 返回 ALLOWED、EXCLUDED_BY_AIEXCLUDE、EXCLUDED_BY_GITIGNORE、NOT_IN_PROJECT_OR_VCS，解析父目录规则和否定模式，监听 VFS/Document 变化使缓存失效。`SmlInlineCompletionProvider.shouldRequestCompletion` 确实调用它，不是只有设置文案。[枚举:23](decompiled/gemini/com/google/studiobot/agentsdk/permissions/ExcludeFileName.java#L23)、[范围判断:312](decompiled/gemini/com/android/studio/ml/api/AiExcludeServiceImpl.java#L312)、[补全过滤:436](decompiled/gemini/com/android/studio/ml/completion/SmlInlineCompletionProvider.java#L436)。RAG 输入过滤还排除二进制、超大文件。[RagInputFilter:117](decompiled/gemini/com/google/aiplugin/rag/internal/RagInputFilter.java#L117)。这些不能证明任意插件、任意外部 MCP 都自动遵守同一规则。

`PermissionPersistenceImpl` 以 `files:/tools:/urls:/commands:` 分类存储规则；`UserRequestHandlerImpl` 用 trajectoryId + stepId 建立等待门，显式响应后继续相应步骤。[持久化:72](decompiled/gemini/com/google/studiobot/agentsdk/permissions/PermissionPersistenceImpl.java#L72)、[交互:88](decompiled/gemini/com/google/studiobot/agentsdk/conversations/UserRequestHandlerImpl.java#L88)。权限是宿主的执行前判定，不能只写在模型 prompt 里。

第三方后端既有 XML 注册，也有 `OpenAiChatModelProvider` 等具体工厂。`local-backends.xml` 注册本地 provider 和 Gemma，包里还存在 Ollama/LM Studio/OpenAI-compatible 实现；本轮未下载模型、验证本地推理或确认功能开关。[第三方注册](resources/gemini/META-INF/third-party-backends.xml)、[本地注册](resources/gemini/META-INF/local-backends.xml)、[OpenAI provider](decompiled/gemini/com/android/studio/ml/backends/openai/OpenAiChatModelProvider.java)。服务端 Gemini 权重、策略和配额不在本地 JAR 内。

## WorkNode 适配：复用已有基础，只补缺口

以下是设计建议，不是已经实现的功能。路径以当前仓库源码核对。

| 已有能力 | 现有落点 | 适配方式 |
| --- | --- | --- |
| SDK 代理工具循环、会话续接、取消 | `core/ai_module/client.py`、`session_store.py`、`options_builder.py` | 继续沿用；不再建立第二个 Agent executor |
| 每项目、每 run 状态 | `ui/project_workspace.py:RunState/ProjectWorkspace`、`AIOutputTabs` | 所有设备操作和产物带 workspace key/run_id/session_id |
| 真实代码图谱 | `core/ai_module/mcp/code_analysis/runtime.py/server.py`、external `codegraph-mcp` | 图谱保持用户显式启用和现有默认值；符号查询/调用链继续走现有 MCP |
| 修改跟踪和拒绝回退 | `code_changes.py:ChangeTracker/apply_reject`、`shell_changes.py` | 复用 before/after 与冲突检测；只补编辑缓冲区协调和结构化审阅 |
| 编辑器内存版本与磁盘修订 | `core/documents/working_copy.py`、`ui/editor/editor_panel.py` | 接入 WorkingCopy.version/disk_revision，生成和应用补丁均验证版本 |
| 权限交互、取消挂起请求 | `core/bridge/permission.py`、`permission_tool.py` | 新工具走现有桥；按设备、应用、动作范围判定 |
| 鸿蒙设备操作、截图、诊断 | `core/ai_module/mcp/hypium_tool` | 作为统一设备服务的 Harmony 后端入口，复用诊断和截图预算 |
| 流式展示、工具与变更卡 | `ui/components/ai_output_tabs.py`、`ui/markdown_preview.py`、`message_handler.py` | 增加设备帧、日志、trace selection 的产物卡及来源跳转 |

### 第一阶段：设备与性能产物成为可引用上下文

新增一个位于 `core/ai_module` 或独立 `core/artifacts` 的产物引用层，与投屏/Profiler 共享文件和元数据。不要把连续屏幕视频或完整 trace 注入模型上下文。

建议记录形状：

```json
{
  "artifact_id": "opaque-id",
  "workspace_key": "canonical-project-key",
  "run_id": "run-id",
  "kind": "device_screenshot|device_log|performance_capture|trace_selection",
  "device_session_id": "connection-generation-id",
  "package_name": "selected-application",
  "created_at": "timestamp",
  "uri": "workspace-artifact-uri",
  "sha256": "content-digest",
  "selection": {"start_ns": 0, "end_ns": 1000000},
  "source_revision": "optional-document-or-build-revision"
}
```

这是 WorkNode 的建议协议，不是厂商 DTO。设备断连/重连或切换应用后，旧产物仍可查看，但不能当作当前屏幕；操作前验证 device session generation。界面提供“添加到 AI”入口，传引用和简要来源，AI 只在需要时读图、读限定日志或查询选定 trace。缓存、排除、令牌预算由现有上下文层控制。

工具建议按能力提供 `device_list/screenshot/log_query`、`performance_capture_start/stop`、`trace_query(selection, template, limit)`；输入明确 device/application/capture/时间窗。截图/日志/trace 只读查询与点击/输入/安装/启动/停止等有副作用动作使用不同执行策略。后者沿用 WorkNode 当前权限和用户授权，不给所有设备动作隐含“永久允许”。

### 第二阶段：形成“发现问题 → 修改 → 设备验证”的任务闭环

把截图中的控件问题、Profiler 的卡顿区间、编译错误转换成带原始证据引用的 AI 任务。优先用 codegraph 定位符号与调用关系，必要时受控读取源码；让 AI 形成补丁建议，经现有 ChangeTracker/WorkingCopy 接口落盘。复用现有构建/安装 lesson 或能力，运行后采集第二份证据，对比相同设备/应用/工作负载条件下的结果。

对修改特别增加两道主机校验：生成建议时记录文档版本，应用时再次检查当前 WorkingCopy.version/disk_revision；用户已输入或磁盘已改变就返回冲突卡，不覆盖。回滚继续用当前 `apply_reject` 的 after 相等校验，跨文件批处理应先预检所有文件。不要照搬 DevEco 对 TerminalWidget 的反射方式，也不要以 shell 写文件规避编辑器缓冲区。

Hypium 批处理当前明确使用 `verdict="pending_human"`。AI 可以产生截图/断言/日志证据，不能把“工具没有抛错”或“模型觉得像成功”自动写为人工 PASS；现有人工判定规则继续保留。[batch.py](../../../../core/ai_module/mcp/hypium_tool/batch.py)。

### 第三阶段：页面生成、单测、补全

页面生成和单测先作为现有 AI 的技能/任务模板，使用当前项目类型的真实构建、静态分析和设备工具。截图到 Flutter/ArkUI/Compose 代码需要对应工具链验证，不应把 Compose 特定 prompt 直接替换几个关键词就宣布支持全部框架。性能建议必须引用原 capture 和选区，说明复测条件。

行内补全单独排期，使用短超时、防抖、文档版本、光标位置和可取消请求；在源码编辑器显示 ghost text，Tab/部分采纳作为明确编辑操作。WorkNode 的渲染态散文编辑另有现有交互，不应把代码补全快捷键直接作用于散文内容。优先完成设备/Profiler 的 AI 上下文集成，再引入高频自动模型请求。

## 验收与剩余未知

建议验收用例：两个项目并发时不会跨 run 插入截图或权限；设备断连后旧操作被拒绝；AI 建议生成后用户继续输入会触发补丁冲突；取消后不再追加旧 completion、不遗留采集进程；巨大 trace 只返回有限选区查询；忽略文件、敏感字段和绝对路径不随日志自动上传；无账号/离线模型不可用时设备和本地分析仍可使用。

| 原始调查问题 | 状态 | 本轮边界 |
| --- | --- | --- |
| 聊天入口、上下文 DTO、流回调、工具循环 | 已回答静态结构 | CodeGenie 链路和 Gemini 旧 Agent / v2 工具链分开记录，未跑云端 |
| 修改应用、拒绝、取消、会话隔离 | 已回答关键分支 | 重点写前校验/取消分支已有 javap 交叉核对，不宣称跨文件事务 |
| RAG/索引/排除/权限 | 部分回答 | CodeGenie JNI 和 Gemini 部分 coroutine 路径仍未知 |
| 页面、单测、补全、设备工具 | 部分回答 | 已恢复入口、关键宿主操作、协议形状；生成质量、真实构建和设备行为未测 |
| 私有云实现、账户配额、默认启用状态 | 未回答 | 发行包之外；未读取账号数据，也未调用云服务 |
| WorkNode 适配落点与分阶段方案 | 已给出设计 | 已核对当前源码，未实现产品功能 |

仍未解决的边界：云模型实现/训练和服务端检索、真实账号可用性与配额、CodeGenie 语义索引 JNI 的完整实现、Gemini 所有 v2 coroutine 的逐分支语义，以及本机默认功能开关。要验证这些，需要分别具备公开服务契约或受控运行证据。本次报告不以类名和菜单描述替代这些证明，也未实现任何 WorkNode 功能。
