# DevEco / Android Studio 功能反编译与 WorkNode 适配方案

后续接入说明：设备管理、投屏、Profiler 与独立鸿蒙资料 MCP 已按用户调整后的范围接入应用，AI 工作流未实施。实际使用与能力范围见[设备与开发助手](../../设备与开发助手.md)和[鸿蒙资料 MCP](../../harmony-docs-mcp.md)。下文保留原始调查时的证据、工作树基线和方案，不作为当前实现清单。

建议在 WorkNode 保留 PyQt + Monaco 工作台，新增共享设备服务、投屏后端和性能采集/分析服务，让现有 AI 代理调用这些服务。投屏、Profiler、CodeGenie/Gemini 的客户端链路已经分别反编译；实现应围绕设备协议、采集产物和已有 AI 能力展开。

本次交付是**反编译、证据和实施方案**，没有给 WorkNode 上线这些新功能，没有启动两套 IDE 投屏、推送设备代理或采集用户设备/应用。下面的模块、接口和验收指标均为设计目标，不代表已实现或已测得。

打开 [可筛选的方案总览](index.html)，或直接查看三个专题：

- [设备投屏：启动、视频/输入协议、清理与兼容](mirroring/findings.md)
- [Profiler：采集会话、文件格式、分析器与 Flutter 边界](profiler/findings.md)
- [CodeGenie / Gemini：上下文、模型、工具、编辑与权限](ai-assistants/findings.md)

## 分析对象与证据范围

| 项目 | 本机实际身份 | 分析方式 |
| --- | --- | --- |
| DevEco Studio | 26.0.0.851；build `261.23567.138.36.2600851` | REA 归档取证、CFR 聚焦反编译、资源/协议提取 |
| Android Studio | product-info version `AI-261.25134.95.2612.15822958`；build `261.25134.95.2612.15822958` | 同上；关键 Kotlin 协程另用 javap 字节码核对 |
| WorkNode | Git 基线 `d70c5cdf9915e48d7afe59fe5a71186c392ac929`，工作区已有未提交改动 | 核对实际工作树，26 个相关源文件另存 SHA-256 与符号行号 |

10 个主 JAR 的身份和成员清单见 [artifact-manifest.json](artifact-manifest.json)，完整 REA 账本按 JAR 保存在 [evidence/](evidence/)，会话关闭前分别导出并无损压缩。它们证明工件身份和归档成员，**方法行为由各专题的反编译/字节码证据支持**。CodeGenie 前端另有 REA JavaScript 分析，语义图存在截断，不能据此宣称完整恢复前端。

各专题的 `feature-evidence.json` 将结论标为 observed / inferred / unknown。这里 observed 指安装包静态可见；没有真机运行证据。Android 设备 DEX/JNI、Harmony 设备扩展内部及厂商云端模型/诊断实现仍有明确未恢复部分。

共保留 391 份聚焦还原的 Java 文件，以及相关 javap、协议和资源；56 条专题记录包含静态结论、推断、设计与未知项。完整性校验通过：11 份压缩账本、866 个原 class 哈希、112 处方法/资源行号和 118 个文档链接；26 个应用源文件与调查基线一致。详见[校验结果](qa/verification.json)。

## 六项能力的实际链路与适配判断

| 功能 | 反编译确认的关键链路 | WorkNode 接入方式 |
| --- | --- | --- |
| DevEco 设备投屏 | ScreenMirroring 工具窗口 → `DeviceController` → 独立 `HosRemoteDevice`；HDC 推送 uitest 扩展，fport 到 TCP 5000 或 abstract socket；gRPC 返回 H.264。输入另走 uitest/uinput | 先做小型 JVM bridge 包装已安装 HosRemoteDevice，Python 管会话，PyQt 显示；后续可按恢复的 protobuf 独立实现。兼容性先探测，协调 Hypium/外部 IDE 占用 |
| Android Studio 投屏 | Running Devices → `DeviceClient`；推送 DEX JAR + ABI `.so`，ADB reverse 接回 V/A/C 三通道；视频 20 字节 codec + 44 字节小端包头；控制为 Base128 自定义协议 | 首版优先采用版本固定、客户端/服务端配对的开源 scrcpy 后端；需要 Studio 特有能力时另做 AOSP-agent 后端。二者的包协议分别实现 |
| DevEco Profiler | `HiProfilerManager` → `hiprofiler_cmd` + HDC 转发 → 设备 50051 上 `IProfilerService`；Create/Start/Keep/Fetch/Stop/Destroy。另有 hiperf、图形/ArkTS 等采集分支 | 独立 Harmony 采集适配器，保留原始 htrace/perf.data，交给配套 trace_streamer 等分析器；PyQt 展示统一摘要和本平台专有轨道 |
| Android Studio Profiler | 任务/会话、transport gRPC/protobuf、设备 daemon/agent 与离线导入；CPU/system trace、Java/native heap 等路径有不同条件 | 首版接公开 Perfetto 采集与 Trace Processor/SQL，后续分别补 simpleperf、heap/JVMTI、网络检查；逐项能力探测，不承诺首版与完整 IDE Profiler 等价 |
| CodeGenie | JCEF 消息 → handler → AgentChatService/AgentExecutor → LLMService → 内置/MCP 工具 → 工具结果再请求；另有补全、页面生成、本地索引/RAG、SmartProfiler | 复用 WorkNode 已有代理、MCP、会话、变更审阅；补设备/性能产物上下文、性能分析工具和结果卡；后期再补 Monaco 行内补全 |
| Android Gemini | 工具窗口/动作、上下文排除、RAG、两代 agent 工具链、设备/Journeys/Compose、变更审阅、权限与 MCP；多项受 StudioFlags 控制 | 借鉴上下文来源、工具结果、变更与完成状态的结构化方式；让 WorkNode 当前配置的模型运行，不把 IDE 私有服务或账号票据作为前提 |

投屏细节中最容易混淆的地方已单独恢复：Harmony 视频 gRPC 与输入 socket 分离；Android Studio 的 44 字节包头和 Base128 字符串不是开源 scrcpy 的媒体协议。Android Studio 文本输入按 UTF-16 code-unit 的 varint 编码，剪贴板 bytes 又使用 UTF-8。直接将 ADB 命令改成 HDC，或让一个 parser 同时解释这些格式，会出错。字段、方法及行号见[投屏专题](mirroring/findings.md)。

Profiler 也要区分格式：本版 Harmony htrace 有自定义文件头和长度分隔的 protobuf；Perfetto trace 交给 Perfetto 的分析器。对外统一的是时间线查询、指标单位和证据引用，原始文件仍保留各自类型。详细入口和采集限制见[Profiler 专题](profiler/findings.md)。

## WorkNode 已有基础与真正缺口

| 已有代码 | 可直接复用 | 需要补充 |
| --- | --- | --- |
| `ui/project_workspace.py:ProjectWorkspace`、`RunState` | 项目和并发 run 隔离、输出归属、惰性创建 | 设备选择、投屏/采集会话引用、关闭项目时的资源释放 |
| `core/execution/tasks.py:TaskRun`、`core/execution/events.py` | argv/cwd/env、任务取消、进程树清理、日志与 Problems | 长连接 sidecar 的生命周期监督；原始视频走独立二进制通道，不能送入文本日志解码器 |
| `ui/components/developer_console.py:DeveloperConsole` | Tasks / Problems / Log、事件队列、shutdown 回调 | 展示采集任务进度和异常；AI 流式正文仍留在 AI 输出区，视频帧不进入控制台 |
| `mcp/hypium_tool/devices.py:list_devices`、`DriverManager` | HDC 发现、截图/触摸/滑动、设备驱动 | 目前是进程级单 driver 与串行锁；改成共享设备注册/租约和明确设备身份，防止跨项目误控制 |
| `core/ai_module/client.py`、`lazy_mcp.py`、`permission_tool.py` | Claude SDK 代理循环、工具按需加载、权限桥、取消与会话 | 为投屏截图、采集产物、性能查询注册工具；不重新写一套 agent 循环 |
| `code_changes.py`、`shell_changes.py`、`ui/editor/editor_widget.py` | 修改归属、差异/回退、Monaco 展示 | 新的补丁应用入口核对 WorkingCopy 版本、未保存内容和磁盘 revision，避免覆盖后续编辑 |
| `core/documents/working_copy.py` | 文档版本、冲突检测、原子保存 | 多文件 AI 修改的逐文件版本核对及失败处理；不能把一次磁盘快照当作整个批次原子事务 |
| `mcp/code_analysis/`、`core/context_mirror/` | 项目级 external codegraph-mcp、预算/来源结构 | 性能栈 → 源码符号、选中 trace/screenshot → 证据上下文；沿用代码图谱显式启用语义 |
| `core/remote/client.py:AgentClient` | WSL/SSH 文件与任务基础设施 | 当前请求串行、NDJSON/base64，首版不承载实时视频；远端设备采集需另设计可取消的二进制流传输 |

这些引用取自本次实际工作树，[worknode-baseline.json](worknode-baseline.json) 保存文件哈希和符号位置。新能力不应全部堆进 `ui/main_window.py`；主窗口只注册动作、切换工作区和回收服务。

## 推荐模块与调用关系

以下文件是**待实现清单**：

```text
core/devices/
  models.py                 # DeviceRef、Capability、DeviceLease
  registry.py               # 物理设备与会话所有权，跨工作区协调
  adb_backend.py / hdc_backend.py
  mirroring/session.py      # 状态机、取消、端口/进程资源登记
  mirroring/android_scrcpy.py
  mirroring/harmony_bridge.py
  mirroring/decoder.py      # 独立解码 worker，帧队列有界
core/profiling/
  session.py                # 采集生命周期、目标进程和时钟域
  android_perfetto.py / harmony_hiprofiler.py
  flutter_vm.py             # Dart VM Service / DevTools，能力验证后启用
  artifacts.py / queries.py # 产物清单、分析器、指标/调用栈查询
core/ai_module/mcp/device_tools/    # 使用共享 DeviceRegistry
core/ai_module/mcp/profile_tools/   # 有界查询与结果证据
core/assistant_context/            # 产物引用/排除/预算/源码绑定
ui/components/device_dock.py
ui/components/profiler_dock.py
ui/editor/inline_completion.py     # 后期 Monaco 补全桥
tools/device_bridge/               # 小型 JVM/native/解码 sidecar
```

```mermaid
flowchart TD
    UI[PyQt 设备面板 / Profiler / 现有 AI 输出] --> DS[DeviceRegistry 与会话租约]
    UI --> AS[ArtifactStore 与查询服务]
    AI[现有 Agent + PermissionBridge + MCP] --> DS
    AI --> AS
    AI --> WC[WorkingCopy + 变更审阅 + 任务执行]
    DS --> ADB[ADB 后端 / Android scrcpy]
    DS --> HDC[HDC 后端 / Harmony bridge / Hypium]
    DS --> CAP[Profiler 采集会话]
    CAP --> AND[Perfetto / simpleperf]
    CAP --> HOS[hiprofiler / hiperf / trace_streamer]
    CAP --> DART[Dart VM Service / DevTools]
    AND --> AS
    HOS --> AS
    DART --> AS
    ADB --> DEC[独立解码 worker → 有界帧队列 → PyQt]
    HDC --> DEC
```

UI 布局建议：设备 Dock 展示设备、包/进程、连接状态和投屏；Profiler Dock 展示会话列表、时间线、CPU/内存/帧/调用栈；AI 区提供“引用当前画面/选中时间段/选中栈”的上下文卡。日志使用现有 DeveloperConsole 的异常和任务输出，避免把 AI 内容和大量帧元数据刷进后台控制台。

## 设备与投屏的会话约束

物理设备键应包含 `platform + transport + serial`；在资源上再标记 `workspace_id + session_id + generation`。HDC 的连接标识、设备 UDID、Flutter device ID 分别存放，不能互相代用。设备输入需要独占的控制租约；只读截图、投屏、采集是否并发由后端能力与当前占用决定。

```text
idle → probing → acquiring → starting → streaming / collecting
                         ↘ unavailable / failed
streaming / collecting → stopping → stopped
断连/取消/工作区关闭 → stopping → 仅回收本会话资源
```

关键落地要求：

1. 先探测设备 API/ABI、uitest/agent 版本、端口与外部占用，再启动。DevEco 原库存在停止旧 uitest singleness 的代码；不能让新面板打断当前 Hypium 或外部 DevEco 会话。仅 WorkNode 内部互斥锁不足以解决外部占用。
2. 主机 argv、设备 shell 参数和协议 payload 分层编码；不把设备名、包名拼入未校验的 shell 片段。转发端口、设备端 PID/资源、sidecar 和 socket 都记录所有权，关闭时只清理自己创建的资源。
3. 视频读取/解码与 GUI 线程分离。压缩包、帧尺寸、队列长度设上限；解码 worker 背压时丢弃过时显示帧并保持解码依赖，不无限排队。协议解析做 partial read、长度校验、EOF 和超时处理。
4. 缩放、黑边、旋转、圆屏、多 display 共享一份坐标变换。输入事件须携带当前 display/generation；切项目或旋转后的旧事件不得落到新画面/另一设备。
5. 每个会话生成有来源的 capability 结果：可用、设备不支持、缺工具、授权未完成或外部占用。不能将 unavailable 伪装成空画面/零指标。

首版可先用 scrcpy 独立窗口验证 Android 后端和会话清理，再接 PyQt 解码画面；跨平台窗口句柄嵌入仅作可选验证，不作为稳定架构。Harmony 先验证 bridge 的独立 classpath/本机依赖，若版本/ABI 不支持则明确降级为“截图预览”，不把低帧率截图轮询标成实时投屏。

## Profiler 接入顺序与 Flutter 特例

**先导入再实时采集。** 导入已取得的 trace 可先验证格式识别、分析器、源码导航与 AI 查询；随后让设备采集适配器自动完成启动、保活、停止、拉取、分析和归档。UI 一次启动对应一份真实会话，不要求用户手工执行散落的命令。

- Android 系统轨迹优先走 Perfetto。CPU sampled profile、Java heap、native heap、网络 inspector 各自独立声明 API、profileable/debuggable、agent 与符号条件；首版不把它们统一冒称为“Profiler 全支持”。
- Harmony hiprofiler、hitrace、hiperf/图形轨迹按类型交给匹配的工具版本。htrace 保留原件，转换后的 SQLite/摘要是派生产物，并记录工具和 schema。
- 当前 Flutter OH 场景必须单列 Dart 路径：Android/ArkTS 原生采样不能替代 Dart heap、isolate、Flutter 帧和构建/布局分析。待所选 Flutter OH SDK 实测 VM Service URI、端口映射与 profile 模式能力后，接 VM Service/DevTools；缺失时只显示当前可证明的原生性能数据。
- 设备采集时钟、host monotonic、wall clock 分开记录；有校准信息才做跨域对齐。指标带单位、来源与采样窗口；不能直接比较两种采集器不同含义的 CPU 百分比。
- SmartProfiler 的客户端会上传/查询帧、堆或调用栈并连接账号服务，云端诊断模型没有恢复。WorkNode 的“AI 分析”先读取本地指标/调用栈摘要，由用户配置的现有模型生成带证据引用的结论。

Perfetto 官方支持 Trace Processor/SQL 作为独立分析入口，可用来构建自己的摘要层，而不依赖 Android Studio UI。[Trace Processor 文档](https://perfetto.dev/docs/analysis/trace-processor) 支持这个接入边界。

## AI 能力适配

CodeGenie/Gemini 可借鉴的重点是**上下文来源、工具调用、代码改动与运行结果的连接方式**。WorkNode 已有代理循环、MCP、权限、会话和回退；第一阶段补这些链路之间的空缺：

1. `DeviceContextProvider`：显式选中的设备、前台应用、截图、可用操作和当前租约。AI 按需取图，不把实时视频不断塞进会话。
2. `ProfileContextProvider`：trace ID、选定时间段、热路径/调用栈、指标与对应源码。原始大文件留在本地，模型调用有行数/时间范围/输出大小限制的查询工具。
3. `PatchProposal`：每个修改携带 URI、WorkingCopy version、磁盘 revision、预期变更和来源 artifact。应用前检查当前内容，冲突时保留用户编辑并返回冲突；复用现有 diff/撤销入口。
4. 执行反馈：构建/测试/设备工具返回真实退出码、产物、错误及未验证项；AI 结束一轮回答不等于构建或用例成功。Hypium 批量验收继续遵守当前工具的判定语义。
5. 来源排除：沿用项目范围与预算，补面向 AI 的 `.aiexclude` 等排除来源；有效配置与实际发送的上下文可追溯。代码图谱继续由用户显式启用，不因新增面板悄悄全项目索引。
6. 后期补 Monaco 行内补全：独立请求 debounce/cancel、光标位置和 model version 校验，接受时走编辑器撤销栈。不要让每次打字触发长代理循环。Monaco 提供 [InlineCompletionsProvider](https://microsoft.github.io/monaco-editor/typedoc/interfaces/editor_editor_api.languages.InlineCompletionsProvider.html)；实施时先检查 qtmonaco 内实际捆绑版本。

跨模型支持可以作为现有 AI 模块后续独立工作；本轮落地无需通过复制 CodeGenie/Gemini 私有鉴权来建立模型能力。客户端支持哪些 provider 与账号能否实际调用该服务，是两项不同证据。

## 建议服务契约

这些是 WorkNode 自己的接口，不是已恢复的 IDE RPC 名称：

```text
DeviceService.list(environment) -> DeviceRef[]
DeviceService.probe(device) -> CapabilityReport
DeviceService.acquire(device, workspace, purpose) -> DeviceLease
MirrorService.start(lease, options) -> MirrorSession
MirrorSession.send(input, expected_generation)
ProfileService.start(lease, process_ref, capture_plan) -> CaptureSession
ProfileService.stop(session) -> ArtifactRef
ProfileService.import_trace(path, expected_type) -> ArtifactRef
ProfileQueryService.query(artifact_id, query_kind, range, limit) -> QueryResult
ArtifactStore.get(id, expected_sha256) -> ArtifactRef
AssistantContext.attach(workspace, run_id, artifact, selection) -> ContextRef
```

`ArtifactRef` 至少包含：版本、ID、相对路径/URI、SHA-256、原始类型、平台、工具版本、设备会话、包/PID/start-time、时钟域、采样范围、派生关系、摘要路径和局限。工作区产物放 `.worknode/profiling/<session>/`，设备配置放 `.worknode/devices/`；大文件、真实截图与敏感采样不写入 AI 对话或公共研究报告。

UI、MCP 与任务共享同一个服务实例和资源登记。耗时查询走 worker，GUI 只接收有界数据；视频和大文件传输走二进制通道，结构化状态走事件。多工作区关闭/重连使用 generation 丢弃过时结果。

## 实施批次与验收

| 批次 | 交付范围 | 必须验证 |
| --- | --- | --- |
| P0：共享基础 | DeviceRef/Capability、全局租约、会话所有权、ArtifactStore、工作区 Dock 与清理接线 | 多项目同设备冲突；重复连接/停止；断连；关闭项目无遗留进程/转发；无设备不阻塞启动 |
| P1：投屏闭环 | Android 固定版本后端、Harmony bridge PoC→后端、画面和输入、截图证据 | 真机 API/ABI/uitest 版本；中文/Emoji；旋转/缩放/黑边；与 Hypium/外部 IDE 的占用；持续运行内存有界 |
| P2：Profiler 闭环 | 离线导入→独立分析→有界查询；再接 Android/Harmony 自动采集；Flutter VM Service 独立验证 | trace 格式误判；损坏/超大 trace；CPU/内存/帧字段来源；符号/时钟缺失；停止/超时保留可用产物 |
| P3：AI 工作流 | 设备/性能上下文卡、AI 查询与源码导航、补丁/构建/复采样；后期行内补全 | 工具取消与权限归属；上下文预算/排除；多 run 串线；dirty 文档冲突；结果有实际证据，失败不能写成功 |

性能可先设待实测目标：720p/30fps 场景连续运行 30 分钟，显示帧队列不增长；UI 操作不被采集/分析阻塞；断连和停止在有界超时内完成。这里不填未经测量的延迟、帧率或开销“结果”。离线 parser 用字节夹具测试；UI 接线沿用仓库要求的 Fake WebEngine；真机和真实 IDE 对照另列独立验收。

第一批实现的优先级是 **设备共享基础 → Android/Harmony 投屏 → 性能产物/采集 → AI 闭环**。这样现有 Hypium、构建任务与 AI 能够共享设备和证据，后续扩展不会形成三套互相抢资源的系统。

## 证据、复现与未恢复边界

后续文件浏览适配补查见[设备文件树专题](device-files/README.md)：REA 记录 JAR 身份与成员，CFR 恢复逐层展开、右键菜单、打开 / 保存、收藏历史等调用链。该专题含独立证据、WorkNode 实现入口及真机文件验证；不改变下面首轮三个专题的调查范围。

- [安装包/主 JAR 身份](artifact-manifest.json)、[工作树来源](worknode-baseline.json)、[10 份 REA 完整归档账本](evidence/)。每份 gzip 旁有解压原文和压缩文件的 SHA-256。
- 三个专题均提供原 class 哈希、聚焦反编译文件、方法证据与未知项；Kotlin 无法结构化的关键路径保留 javap。解码失败/缺少外部依赖警告没有被删除。
- CodeGenie 前端 REA 只解析选定资产，语义图达到预算上限；其 unknown 不等于整个功能未实现，也不能用图的节点数量当成功能恢复程度。
- Android 设备 DEX/native、Harmony 设备扩展内部、CodeGenie JNI 索引、厂商云端模型和服务实现未完整反编译。客户端接口已恢复的部分可以用于设计适配器，内部行为仍需官方源码/独立分析或真机验证。
- 没有加载用户令牌、探查私人账号、调用云端模型、启动投屏或采集用户应用。安装包中的 feature flag、UI action 或 provider 注册，不代表当前账号/设备已经具备该能力。
- 首版交付使用自己实现的适配层和用户安装的工具；对工具/协议按实际版本固定。开源 scrcpy 官方明确要求客户端和服务端版本配对，其协议会随版本变化，见[官方开发协议](https://github.com/Genymobile/scrcpy/blob/master/doc/develop.md)。Android Studio、scrcpy、HosRemoteDevice 三种线路不得混用协议。

复现脚本 [collect_inventory.py](collect_inventory.py) 和 [collect_worknode_surface.py](collect_worknode_surface.py) 只读采集身份；各专题保存聚焦反编译工具链和资源证据。本次只增加研究资料，应用源码和现有签名脚本未因本调查修改。

运行 [build_report.py](build_report.py) 可由三个专题索引重建 `research.json` 和自包含 HTML；[verify_report.py](verify_report.py) 核对账本、原 class、保存文件、行号、链接与应用基线。[verify_browser.cjs](verify_browser.cjs) 在独立无头 Chrome 中检查筛选、批次切换和相对链接；桌面 1440×1000、窄屏 390×844 均无页面横向溢出及 JavaScript 错误，见[浏览器结果](qa/browser.json)、[桌面截图](qa/desktop.png)与[窄屏截图](qa/mobile.png)。这些检查只验证研究交付物，不代替真机功能验收。
