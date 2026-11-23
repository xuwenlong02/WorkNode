# DevEco / Android Studio Profiler：反编译结果与 WorkNode 适配方案

调查日期：2026-10-17。目标为本机 DevEco Studio 26.0.0.851、Android Studio AI-261.25134.95.2612.15822958。本报告完成的是发行包静态调查及方案设计，没有连接设备录制、修改设备属性、启动目标应用或调用云端 AI。反编译 Java 是 CFR 的还原文本，不是厂商原始源码；行号均指本目录保存的还原文件。

后续已按用户要求完成独立开发助手和Profiler首期接入，并做真实工具与有界真机验证；实际能力和验收见[实装报告](implementation.md)。下面保留首轮静态调查的证据范围。

## 结论

两个 Profiler 都有设备选择、采集会话、后台服务、分析和可视化，但采集协议与原始数据不同。WorkNode 应复用公开采集/分析工具，自己管理会话、设备和项目归属，而不是把 IntelliJ 插件 JAR 放入 PyQt。第一期应做到“选择设备和应用 → 点击开始 → 自动采集/停止/拉取/解析 → 在项目中查看结果”，同时支持导入既有记录。第二期再扩展堆快照、语言调用栈和 AI 查询。

对于用户当前的 Flutter 工程，还需要单独的 Dart VM Service / DevTools 后端；HarmonyOS 的 ArkTS 分析和 Android 的 Java/Kotlin 分析都不能代表 Dart 堆。Flutter 官方说明 CPU 采样来自 Dart VM，分析性能应使用 profile 模式。[Flutter CPU profiler](https://docs.flutter.dev/tools/devtools/cpu-profiler)、[Performance view](https://docs.flutter.dev/tools/devtools/performance)

## 证据身份与范围

| 发行包 | REA 归档证据 ID | 本次重点 |
| --- | --- | --- |
| `ohos-profiler-26.0.0.851.jar` | `ev_830484b76a439181ea1777ee56456208bcd0a273556e3802381f2cea3dea161d` | 入口、HDC 转发、gRPC 会话、插件参数、导入、前后端边界 |
| `instrumented-profiler-foundation-common-26.0.0.851.jar` | `ev_a239e8b243e26b239bd10941be2a587d1a212826120f707bd406604fb7a1c357` | 设备命令、Ark 采集、trace_streamer 调用、时间同步 |
| `android-profilers.jar` | `ev_1cd7b819bd8653aba92171402c07bed1b35fb78177232d2d2a348943c8e17424` | 任务、会话、能力限制、数据存储 |
| `android.jar` | `ev_d3281edde7f82b9d25f9b09b8ccd435b5e1db04bab517d9185d080690b9e2128` | Transport 部署、Agent、Perfetto 解析进程 |
| `transport_java_proto.jar` | `ev_60e8a5f75654d96012f3f17a4fe717986998837481e17c94eb3cf4c7c622a4ec` | 已发现 protobuf 发行包；没有宣称重建全部 schema |

REA 归档证据证明目标身份和成员存在；下面的方法级结论来自对相同字节的 CFR 反编译。`hashmanifest.json` 保存发行包 SHA-256；`selected-class-manifest.json` 将还原文件对应到原始 class 及其哈希；`evidence/HiProfilerManager.javap.txt` 和 `evidence/SessionsManager.javap.txt` 用 JVM 字节码再次核对关键连接和附加逻辑。

## DevEco Profiler 的真实结构

| 链路 | 静态观察 | 代码证据 |
| --- | --- | --- |
| IDE 入口 | `plugin.xml` 注册 bottom Profiler toolWindow、Import 动作，并依赖 `com.huawei.ohos`、`com.huawei.harmony`。`InsightWindowFactory.initJCEFBrowserProfiler` 建立 JBCefBrowser，加载带语言、区域、enableAI 的首页；`addCefBrowserHandlers` 安装请求处理器，`addMessageRouter` 安装消息桥。不是一个能独立运行的 Java 主程序。 | [plugin.xml](resources/ohos-profiler/META-INF/plugin.xml)、[InsightWindowFactory](decompiled/deveco/com/huawei/deveco/insight/ohos/InsightWindowFactory.java:452) |
| 前后端调用 | `RequestDispatcher.dispatch(requestKey, requestMethod, JSONObject)` 查注册表，反射调用 processor。`HiprofilerProcessor` 映射 `dfx.startMonitor`、`dfx.startFtraceRecord`、`dfx.stopFtraceRecord`。这属于 IDE 内部桥接，不能直接当成外部 HTTP API。 | [RequestDispatcher](decompiled/deveco/com/huawei/deveco/insight/ohos/resourcehandler/controller/RequestDispatcher.java:68)、[HiprofilerProcessor](decompiled/deveco/com/huawei/deveco/insight/ohos/processor/HiprofilerProcessor.java:52) |
| 设备/应用/进程 | `AppProcessService` 分别监控设备应用列表、主进程、扩展进程和渲染进程，缓存键含设备与 bundle。被采集进程死亡会通知前端终止，避免继续展示旧 PID 数据。 | [AppProcessService](decompiled/deveco-foundation/com/huawei/deveco/insight/ohos/service/common/AppProcessService.java:110) |
| 设备服务启动 | `OpenHarmonyDevice.startHiProfiler` 执行 `hiprofiler_cmd -s`，等待 `hiprofilerd`、`hiprofiler_plugins`；`initHiProfilerPlugin` 用 `hiprofiler_cmd -l` 发现插件。 | [OpenHarmonyDevice](decompiled/deveco-foundation/com/huawei/deveco/insight/ohos/ability/device/OpenHarmonyDevice.java:336) |
| 连接 | `HiProfilerManager.initHiprofiler` 启动服务后建立 HDC `fport tcp:<local> tcp:50051`；本地端口递增选择，种子10001，11001时回到10001。退出移除相同 fport。`GrpcChannelFactory` 用明文 gRPC，经本地设备转发连接，unary deadline 30秒。 | [HiProfilerManager](decompiled/deveco/com/huawei/deveco/insight/ohos/ability/grpc/HiProfilerManager.java:48)、[GrpcChannelFactory](decompiled/deveco/com/huawei/deveco/insight/ohos/ability/grpc/factory/GrpcChannelFactory.java:38) |
| 会话 | `HiprofilerService` 以 protobuf `IProfilerService` 创建、启动、保活、读取、停止、销毁会话；在线监视与离线 ftrace 分开管理。`SessionConfigurator` 配置60秒保活、16384 buffer pages；在线循环缓存并 discardCacheData，离线配置 resultFile。 | [HiprofilerService](decompiled/deveco/com/huawei/deveco/insight/ohos/service/grpc/HiprofilerService.java:103)、[SessionConfigurator](decompiled/deveco/com/huawei/deveco/insight/ohos/ability/grpc/session/SessionConfigurator.java:20) |
| 指标采集 | `PluginConfiguratorManager` 按 dataMask 选择 CPU、Memory、FPS、GPU、Energy、Ftrace、NativeHook、NetworkProfiler/Network 插件，序列化各自 protobuf 参数。它们不是靠周期截屏推算出的统计。 | [PluginConfiguratorManager](decompiled/deveco/com/huawei/deveco/insight/ohos/ability/grpc/plugin/PluginConfiguratorManager.java:37) |
| 网络详情 | `NetworkProfilerService.startInternal` 解 `NetworkProfilerResult` protobuf，再对每条事件的TLV payload读取DNS/TCP/TLS/首发/首收/结束时间、URL、方法、请求/响应头、状态和响应体，分表写DB。此能力依赖设备network-profiler插件，不能用一般网络流量计数冒充HTTP详情。 | [NetworkProfilerService](decompiled/deveco/com/huawei/deveco/insight/ohos/service/grpc/network/NetworkProfilerService.java:69) |
| Native CPU | `OpenHarmonyDevice` 实际拼接 `hiperf record --control prepare --clockid monotonic -p <pid> ... -o /data/local/tmp/perf.data --call-stack dwarf <sampling>`，再 `--control start/stop`；启动阶段支持 `--restart --app <bundle>`。先读取 `hiperf record --help` 检查是否支持 exclude-thread。 | [OpenHarmonyDevice](decompiled/deveco-foundation/com/huawei/deveco/insight/ohos/ability/device/OpenHarmonyDevice.java:388) |
| ArkTS CPU/堆 | 独立于 hiprofiler，`ArkConnectService` 建 ConnectServer / TcpConnector 通道，`DevToolsServiceWrapper` 包装 PandaDevToolsService。`ArkRecordService` 调用 Profiler.setSamplingInterval/start/stop、HeapProfiler.takeHeapSnapshot/startTrackingHeapObjects/stopTrackingHeapObjects；CPU 保存为 `.cpuprofile`。 | [ArkConnectService](decompiled/deveco/com/huawei/deveco/insight/ohos/service/ark/ArkConnectService.java:89)、[ArkRecordService](decompiled/deveco-foundation/com/huawei/deveco/insight/ohos/service/ark/ArkRecordService.java:68)、[ArkCpuService](decompiled/deveco-foundation/com/huawei/deveco/insight/ohos/service/ark/ArkCpuService.java:75) |
| 原始记录 | `TraceFileParser` 读取1024字节 little-endian 插件头，含 magic、长度、版本、SHA、插件名和多个时钟；后续用4字节长度读取 `ProfilerPluginData` protobuf 段。不能简单改后缀当作 Perfetto 数据。该解析类没有证明支持所有 `.htrace` 变体。 | [TraceFileParser](decompiled/deveco/com/huawei/deveco/insight/ohos/ability/trace/TraceFileParser.java:54) |
| 系统 Trace 分析 | `TraceParser.parseTraceFile` 执行 `trace_streamer -l I <trace> -e <db>`，检查退出、DB存在，再 attach SQLite；之后按文件或 DB 时钟快照同步时间。`ExecutableUtils` 定位本地 `tools/profiler/dic_server/trace_streamer.exe`。 | [TraceParser](decompiled/deveco-foundation/com/huawei/deveco/insight/ohos/ability/trace/TraceParser.java:214)、[ExecutableUtils](decompiled/deveco-foundation/com/huawei/deveco/insight/ohos/utils/ExecutableUtils.java:30) |
| 导入/资源释放 | 导入资源明确区分 htrace/ftrace/sys、perfdata/data、heapsnapshot/rawheap、insight、sourceMap/nameCache；`ImportService` 按 UnitKey 调用 CPU/堆/Native/网络解析。窗口清理释放 Ark 缓存、HiPerf、DB、全部内部转发；停止会话会取消保活、fetch和事件任务。 | [导入配置](resources/ohos-profiler/config/import/file_importer_config.xml)、[ImportService](decompiled/deveco/com/huawei/deveco/insight/ohos/service/file/ImportService.java:79)、[InsightWindowFactory.cleanCache](decompiled/deveco/com/huawei/deveco/insight/ohos/InsightWindowFactory.java:515) |

SmartProfiler 是“已有性能数据上的结构化工具 + 云端对话”。`FrameController` 暴露卡顿帧、主线程状态、ArkUI组件等查询；`FrameServiceImpl` 用 ProfilerUtil.dispatch 调已有分析层，筛选 jank、按耗时排序，而不是把整份原始 Trace 塞入提示词。堆服务有 snapshot/class/object/path-to-GC-root 类工具。`SmartProfilerChatRequestHandler` 通过授权 token 建 WebSocket 并用队列流式返回。发行包配置的地址是 `wss://cn.devecostudio.huawei.com/ws/codeGenie/profilerChat`，默认模型字段为 `Qwen2.5-72B-Instruct`；这些只证明客户端默认配置，不证明线上实际模型或私有服务可外部复用。[FrameController](decompiled/smartprofiler/com/huawei/smartprofiler/controller/FrameController.java:25)、[FrameServiceImpl](decompiled/smartprofiler/com/huawei/smartprofiler/service/impl/FrameServiceImpl.java:74)、[ChatRequestHandler](decompiled/smartprofiler/com/huawei/smartprofiler/cef/SmartProfilerChatRequestHandler.java:87)、[配置](resources/smartprofiler/config.properties)

## Android Studio 同类链路

| 链路 | 静态观察 | 代码证据 |
| --- | --- | --- |
| 任务与 UI | AndroidProfilerToolWindowFactory 创建 IDE 内容；StudioProfilers 和 task handler 管任务。ProfilerTaskType 包含 System Trace、Live View、Java/Kotlin Method Recording、Callstack Sample、Heap Dump、LeakCanary、Java/Kotlin Allocations、Native Allocations。该枚举不是对任意设备开放的承诺。 | [ToolWindowFactory](decompiled/android-ide/com/android/tools/idea/profilers/AndroidProfilerToolWindowFactory.java)、[ProfilerTaskType](decompiled/android/com/android/tools/profilers/tasks/ProfilerTaskType.java:75) |
| 部署与采集服务 | `TransportFileManager.copyFilesToDevice` 按系统/ABI准备 perfa、simpleperf、JVMTI agent、perfetto/traced 等和 protobuf daemon.config/agent.config；有文件哈希复用。`TransportDeviceManager.startTransportDaemon` 从 `/data/local/tmp/perfd/` 运行 transport，传 `-config_file=...`。不是纯 Java UI 直接读取所有 `/proc`。 | [TransportFileManager](decompiled/android-ide/com/android/tools/idea/transport/TransportFileManager.java:89)、[TransportDeviceManager](decompiled/android-ide/com/android/tools/idea/transport/TransportDeviceManager.java:325) |
| 连接/协议 | API>=26 通过 ADB 抽象 Unix socket `AndroidStudioTransport`，旧设备走设备TCP12389，再连 localhost 的明文 gRPC。TransportProxy 和 datastore 把设备事件转换成统一 stream。 | [createTransportProxy](decompiled/android-ide/com/android/tools/idea/transport/TransportDeviceManager.java:407)、[datastore TransportService](decompiled/android/com/android/tools/datastore/service/TransportService.java:124) |
| Session/Agent | SessionsManager 发 BEGIN_SESSION / END_SESSION 命令，携 streamId、pid、ABI、任务类型、exposureLevel；仅 API>=26 且 DEBUGGABLE 时附加 JVMTI agent。进程和设备在线状态是前置条件。 | [SessionsManager](decompiled/android/com/android/tools/profilers/sessions/SessionsManager.java:364) |
| 能力门槛 | TaskSupportUtils 的“从进程启动采集”下限：LeakCanary24、System Trace/Callstack/Java-Kotlin Method26、Native Allocations29；这是该启动路径的条件，不能误写为所有采集模式通用下限。NativeAllocationsTaskHandler 单独限制29；SystemTraceTaskHandler 对API24/25的ARM emulator + Atrace有例外限制。 | [TaskSupportUtils](decompiled/android/com/android/tools/profilers/tasks/TaskSupportUtils.java:35)、[NativeAllocationsTaskHandler](decompiled/android/com/android/tools/profilers/tasks/taskhandlers/singleartifact/memory/NativeAllocationsTaskHandler.java:79)、[SystemTraceTaskHandler](decompiled/android/com/android/tools/profilers/tasks/taskhandlers/singleartifact/cpu/SystemTraceTaskHandler.java:79) |
| Perfetto文件 | PerfettoTraceFormat 按专有扩展名或 `.trace` 内容识别出的 PERFETTO/ATRACE 判断导入，不仅按后缀。TraceProcessorDaemonManager 启动独立 `trace_processor_daemon`，读 localhost端口就绪信号，失败/退出清理进程。 | [PerfettoTraceFormat](decompiled/android-ide/com/android/tools/idea/profilers/capture/unified/PerfettoTraceFormat.java:35)、[DaemonManager](decompiled/android-ide/com/android/tools/idea/profilers/perfetto/traceprocessor/TraceProcessorDaemonManager.java:105) |
| 分析/UI边界 | TraceProcessorDaemonClient 的 loadTrace/queryBatch 是 Google封装 gRPC；TraceProcessorServiceImpl 提交trace路径和symbol路径，查询进程、sched、thread/frame timeline、native heap数据，转换成UI模型。这个 daemon 协议不能假定与公开 Perfetto HTTP RPC 相同。 | [DaemonClient](decompiled/android-ide/com/android/tools/idea/profilers/perfetto/traceprocessor/TraceProcessorDaemonClient.java:115)、[ServiceImpl](decompiled/android-ide/com/android/tools/idea/profilers/perfetto/traceprocessor/TraceProcessorServiceImpl.java:155) |

Android 新版的 GeminiPerfettoAiService 也有“性能数据分析接 AI”的发行实现；相关还原文件已保留，跨 CodeGenie/Gemini 的比较由总报告合并。本报告未把 Network Inspector 当作 Profiler 枚举的一部分，也未推断其不存在。

## WorkNode 可落实的方案

现有可接入点已读源确认：`ui/components/developer_console.py:23` 的 DeveloperConsole 为每 workspace 管理 Tasks/Log/Problems；`core/execution/tasks.py:104` 的 TaskRun 支持 argv 子进程和取消；`core/execution/events.py:23` 的 publish 按最长 workspace 匹配隔离输出；`core/ai_module/mcp/hypium_tool/devices.py:6` 只有 HDC list targets，还没有统一设备和采集生命周期。

建议新增以下接口，名称是方案，不是已实现：

| 落点 | 职责与可交付行为 |
| --- | --- |
| `core/devices/registry.py`、`hdc.py`、`adb.py` | 统一 DeviceKey(platform,serial)、设备断连、SDK/ABI/应用属性探测。显式 `-t/-s` 绑定设备，不选择“第一台”。共享投屏和Profiler的设备状态，分别拥有自己的连接。 |
| `core/profiling/session.py` | `discover → probe → prepare → recording → stopping → pulling → analyzing → ready/failed/canceled`。每次生成 sessionId，包含 workspace/bundle/pid/启动时间、后端版本、原始格式和时钟映射；设备串行互斥，两个项目不能抢同一采集器。 |
| `core/profiling/backends/harmony.py` | 初期走公开 hiprofiler_cmd 的离线有界配置、hitrace/hiperf，自动上传配置、录制、停止、拉取；使用已探测的插件和版本生成参数。实时gRPC和Ark堆采集放第二期，维护独立proto/协议版本适配。 |
| `core/profiling/backends/android.py` | 初期自动生成 Perfetto protobuf 配置，经选定ADB设备调用系统perfetto、等待/中断、拉取记录；原生堆用heapprofd。需要Java分配/JVMTI时另做Agent方案，不以调用Android Studio私有transport为首期依赖。 |
| `core/profiling/backends/flutter.py` | 复用项目启动过程拿到VM Service URI，附加Dart DevTools；Dart CPU/heap/帧与OS trace分别标识。OHOS Flutter分支需真机核验VM Service可用性，不直接承诺官方Android路径完全兼容。 |
| `core/profiling/analysis/` | `perfetto.py` 调公开 trace_processor；`harmony.py` 调固定版本 Trace Streamer生成DB。保留 raw trace，并将查询结果转换为统一summary/track模型，原始schema维持后端私有。避免将庞大trace全部放入Qt主线程或HTML字符串。 |
| `ui/components/profiler_panel.py` | 独立性能面板：设备/应用、采集模板、开始停止、历史会话、CPU/内存/帧摘要、调用栈/时间范围和源代码跳转。Console只记状态与异常；详细采集日志进session文件，不滚屏输出所有采样。 |
| `.worknode/profiler/<sessionId>/` | `session.json`、原始记录、派生DB、`summary.json`、执行日志。重启恢复历史和所选记录；不自动恢复向设备写属性或正在录制的状态。异常会话先核查后端状态再清理。 |

公开工具方案的来源：OpenHarmony 仓库说明 hiprofiler_cmd 能按配置与时长离线采集；SmartPerf_Host 将 Trace Streamer、SQLite、HDC、导入与可视化分层。可选自编译公开版本，安装的 DevEco trace_streamer 可作为本机适配器候选，不能从反编译结果推导它可随 WorkNode重新分发。[OpenHarmony profiler](https://gitcode.com/openharmony/developtools_profiler/tree/master)、[SmartPerf_Host README](https://gitcode.com/openharmony/developtools_smartperf_host/blob/master/smartperf_host/README.md)、[官方发行页](https://gitee.com/openharmony/developtools_smartperf_host/releases)

Android方案直接使用公开 Perfetto录制和SQL分析边界，不需要复刻Android Studio整套Transport；公开CLI支持protobuf配置，生产生成二进制配置优于把pbtxt当成稳定API。[Perfetto CLI](https://perfetto.dev/docs/reference/perfetto-cli)、[Trace Processor](https://perfetto.dev/docs/analysis/trace-processor)

时间线可先接自托管固定版本 Perfetto UI；其公开嵌入协议支持 iframe、PING/PONG、ArrayBuffer/stream输入和时间范围跳转，宿主页需HTTP(S)来源。PyQt QWebEngine应通过本地HTTP服务承载，不能直接照搬现有Markdown的fileURL方式；使用隔离profile和明确白名单桥接。Harmony保持单独Trace Streamer/SmartPerf视图或转为明确损失字段的统一轨道模型，不承诺所有原始字段转成Perfetto无损。[Perfetto UI embedding](https://perfetto.dev/docs/visualization/embedding-the-ui)

采集worker与UI之间建议使用小型有界NDJSON控制消息：`{sessionId, sequence, phase, progress, artifactId, error}`；原始protobuf/trace和大批查询结果通过会话目录文件或只绑定loopback的二进制流传输。`TaskRun` 的stdout会做文本解码并保存尾部，适合展示步骤状态，不适合承载原始trace或视频；AI客户端的事件流也不应承担采样数据流。每个sidecar显式登记PID和退出回调，设置stdout行长/队列上限、文件大小、录制时长、解析超时及内存预算。

Flutter后端的建议内部契约为 `attach(workspace, deviceKey, applicationId, vmServiceUri) -> {sessionId, dartSdkVersion, isolates, capabilities}`，URI来源于本次由WorkNode管理的Flutter启动事件，不扫描其他项目日志。对外只保存不含认证片段的URI标识；真实VM Service端点留在内存。能力按实际连接返回CPU采样、timeline、heap、DevTools跳转；HarmonyOS Flutter分支在未真机核验前标记 `unsupported/pending_probe`，不以Android、ArkTS或Native能力自动填充。

自动化过程由应用完成，不让用户手工敲 HDC/ADB。点击开始后自动做能力探测、应用绑定、采集、拉取、解析和呈现；失败显示具体缺项，例如“设备无native_hook插件”或“应用不可调试且请求了堆对象”。停止和取消要幂等，记录本次创建的 PID/forward/设备属性旧值并在 finally恢复；不要照抄IDE的全局 `hiprofiler_cmd -k`、固定 `/data/local/tmp/perf.data` 和“移除全部forward”，避免抢占DevEco或别的WorkNode项目。

AI扩展复用WorkNode现有模型配置，开放 `list_sessions`、`query_hotspots`、`query_jank`、`query_thread_state`、`query_heap_diff`、`open_source` 等有界查询。每条AI结论附 sessionId、时间区间、进程/线程和结果行ID；先返回可核对的数值，再解释。缺少堆快照或符号时明确缺项，不能编造调用栈。采集工具与查询工具分离，查询历史记录不启动新采集。该设计借鉴已证实的SmartProfiler工具分层，不依赖其私有云端token。

## 实施顺序和验收

1. **离线导入与会话底座**：导入两端各一份真实trace，识别格式/哈希/后端版本；Android和Harmony分别解析，查看CPU线程、内存、帧摘要。跨项目/重启仍归属正确。损坏、超大、解析超时文件给出具体错误，主UI不阻塞。
2. **一键录制闭环**：两端各一台真机，选择bundle及10秒模板，一次操作得到artifact与时间线。测试断连、用户停止、进程退出、两个项目竞争和窗口关闭，确认无遗留forward/后台进程或永久设备属性修改。记录真实命令、退出码与格式，禁止只有模拟成功。
3. **语言与高级分析**：ArkTS CPU/heap、Android Java/Kotlin/JVMTI、Flutter Dart分别验收；符号和sourceMap按构建ID绑定。能从热点跳源码，快照比较可重复；release/profileable/debuggable差异有能力矩阵。
4. **AI性能助手**：针对同一已解析会话自动查询卡顿/热点，回答可点击回到时间范围和源码。对缺字段、无符号、未采样区间不输出确定性归因。

## 尚未验证的边界

- 没有真机运行采集，所以本机设备各插件权限、HarmonyOS版本和商用限制仍待探测；类存在不等于设备支持。
- 没有重建所有 protobuf schema、NativeHook数据模型或原生collector实现；没有反编译全部trace_streamer机器码，已追到Java调用命令及DB边界。
- 没有证明DevEco的全部htrace扩展可由任意开源Trace Streamer版本解析；实施时必须固定工具版本并建真实fixture集。
- 安装包里的macOS支持分支不是本次macOS执行验证；本机是Windows。
- 没有复用厂商云账号、token或私有Agent分发；发布时依赖应选公开发行并核对具体版本许可证，或让适配器使用用户本机已有工具。

核对清单：入口/进程/服务/会话/协议/格式/分析/UI边界/退出路径已得到静态方法证据；设备权限矩阵、完整协议一致性、性能开销和端到端兼容性仍是实施验收项。机器可读结论见 `feature-evidence.json`。
