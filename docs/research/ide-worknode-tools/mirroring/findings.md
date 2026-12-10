# DevEco Studio / Android Studio 设备投屏反编译与 WorkNode 适配

本报告基于本机安装包静态分析：DevEco Studio **26.0.0.851**，Android Studio `product-info.json` 的 version 为 **AI-261.25134.95.2612.15822958**，buildNumber 为 **261.25134.95.2612.15822958**。没有启动投屏、推送设备代理、注入输入、采集设备画面或读取私人会话。以下“已观察”指代码/资源中直接可见，不表示已在设备上运行成功。

结论：两家的投屏都可以拆成“设备会话 + 设备侧代理 + 视频解码 + 输入控制 + 原生 UI”。WorkNode 适合复现这层结构，用 PyQt 画面组件和独立后端承载。DevEco 的 `HosRemoteDevice` 已是非 IntelliJ 的 Java API，适合先做轻量 bridge；Android 的 `DeviceClient` 深度依赖 IntelliJ、Kotlin 协程和 adblib，适合独立实现后端或采用配套开源代理，不宜把 Swing 工具窗口塞进 WorkNode。视频协议不兼容，不能仅把 ADB 替换为 HDC。

## 证据入口与覆盖

REA 归档清单由父调查保存于 `../inventory/`，对应：

| 安装制品 | REA parent Evidence ID | 本报告用途 |
| --- | --- | --- |
| DevEco `screen-mirroring-26.0.0.851.jar` | `ev_b2ebea374d1cd1f6374e657294211948ebf4b4dae644a946e29c6ee0b899650e` | 插件身份、UI 入口、类与资源存在性 |
| DevEco `hosScrcpy-1.0.20-beta.jar` | `ev_0c2c2872701296198c07f1a1ecf9823121c61867f6d116370bd7e72ed7885f33` | API、版本化设备资源、协议类存在性 |
| Android `plugins/android/lib/android.jar` | `ev_d3281edde7f82b9d25f9b09b8ccd435b5e1db04bab517d9185d080690b9e2128` | 实际安装的投屏主机类存在性 |

**REA ZIP inventory 不足以证明方法行为。** 方法结论另由 CFR 0.152 反编译及 JVM 字节码补证建立，制品/原始类/提取资源 SHA-256 在 [artifact-class-manifest.json](artifact-class-manifest.json)，精确源文件与方法行号在 [feature-evidence.json](feature-evidence.json)。反编译文件保持工具原样，包含缺失外部依赖与 Kotlin 结构化失败标记，不能作为可直接编译的工程。

- DevEco UI：`decompiled/deveco-ui/`，32 个 Java 文件。
- DevEco 独立库和 protobuf：`decompiled/hosScrcpy/`，14 个 Java 文件，未导出第三方依赖源码。
- Android 主机：`decompiled/android-studio/`，37 个聚焦 Java 文件。
- Android Base128 编码：`decompiled/android-base-common/`，2 个 Java 文件。
- Android `DeviceClient.startAgentAndConnect` 的 CFR 结构失败，补充 [完整 javap](evidence/Android-DeviceClient.javap.txt) 与 [聚焦方法](evidence/Android-startAgentAndConnect.javap.txt)。后者直接显示绑定 loopback:0、创建 LocalAbstract→Tcp reverse forwarding、启动并等待通道的字节码。
- Android 设备代理 JAR 仅含 `classes.dex`。REA APK 工具明确拒绝 ZIP/JAR 输入；未重包、未伪称为已反编译 DEX。两个平台设备侧 `.so` 内部编码/系统 API 实现尚未反编译，哈希与 ELF 标识已记录。

## DevEco：从工具窗口到 HDC 和 H.264

`resources/screen-mirroring-26.0.0.851/META-INF/plugin.xml` 注册插件 ID `com.huawei.deveco.screenmirroring`，工具窗口 ID `ScreenMirroring`，factory 为 `ScreenMirroringWindowFactory`，底部停靠，依赖平台、OpenHarmony 和 Harmony 插件。

`DeviceMonitor.startDeviceListener/updateDevice` 每 1 秒调用 `HarmonyDebugConnector.getDevices()`，更新设备下拉框。`updateDeviceComboBox` 排除在线的非 Harmony 设备、softwareVersion 以 `emulator` 开头的设备、deviceType 含 `wearable` 的设备。因此此版 UI 没有向用户暴露库中所有云设备/模拟器分支，不能把底层存在分支等同于 UI 已支持。

`VideoStreamConnectService.start` 新建 `DeviceController`，后台线程建立连接；`DeviceController` 把 IDE 的 HDC 可执行路径与服务端口传给 `HosRemoteConfig`，随后创建 `HosRemoteDevice`。视频回调 `onData(ByteBuffer)` 直接进入 `DecodeUtil.decLoop(byte[])`。连接完成还会执行 `uinput` 初始化并请求 IDR 帧。另一个已打开项目若正在投同一设备，`isRunning` 会要求先停止旧流。这是多项目同设备竞争的真实处理，不是每个项目都能独立控制同一 daemon。

`HosRemoteDevice.startCaptureScreen` 的实际顺序是：

1. `isOnline` 通过 HDC target 列表确认序列号，挑选本机随机端口；读取 `/system/bin/uitest --version`，检查支持下限。
2. 初始化配套 UI test agent，获取软键盘等信息；查询 `/data/local/tmp/libscreen_casting.z.so` 的 MD5。
3. 根据 uitest 版本、已安装资源 MD5、云设备能力与 `forceUseMobileSo` 选择库内设备扩展；必要时 `hdc ... file send` 到 `/data/local/tmp/libscreen_casting.z.so`。
4. 检查/终止旧的匹配 singleness 进程，启动 `/system/bin/uitest start-daemon singleness --extension-name libscreen_casting.z.so <params> &`。
5. 建立 HDC fport。旧路径 `tcp:<host> → tcp:5000`，新路径 `tcp:<host> → localabstract:scrcpy_grpc_socket`；由版本/资源分支选择。
6. `ManagedChannelBuilder.forTarget(host:port).usePlaintext().maxInboundMessageSize(0x6400000)`，调用 `ScrcpyService/onStart` server streaming。
7. 每条 `ReplyMessage.payload["data"].val_bytes` 送 H.264 parser / decoder；ready 后唤醒屏幕。

`HosRemoteConfig` 的出厂值：HDC host `127.0.0.1`、HDC server port `8710`、视频 port `5000`、frameRate `120`、bitRate `30 << 20`、scale `1`、iFrameInterval `2000`、repeatInterval `33`。它们是当前版本默认配置，不能推断真实帧率或设备一定接受。WorkNode 可先设保守尺寸/帧率，并记录协商结果。

库中真实打包了旧系列 `libscrcpy_server{0,1,2,3}.z.so`、5.10 资源、新系列 unix 6.3.1/6.4/6.5/6.8/6.9 资源和多版 `uitest_agent`。**`a/g.java` 还引用两份 6.6 资源名，当前 JAR 清单中不存在**，因此不能简单照列表选取资源；需要先校验实际 ZIP member，再处理回退。

`DecodeUtil` 使用 FFmpeg codec ID 27（H.264）、`av_parser_parse2`、`avcodec_send_packet/receive_frame`，经 `sws_scale` 转图像。由视频解码出的分辨率驱动重建图像 buffer。UI 的 `VideoTransform` 实现 FIT/FILL/ORIGINAL、缩放、平移、panel→video 坐标转换并拒绝图像外点；WorkNode 输入也必须走相同几何模型，否则缩放后会点击错误位置。

## DevEco 控制协议与退出

视频 gRPC 的 protobuf descriptor 完整包含在 `Scrcpy.<clinit>`。已按字段号恢复为 [recovered/scrcpy.proto](recovered/scrcpy.proto)：无 package，`ReplyMessage` 的 `data=1`、`reply_type=2`、`payload=3`；payload value 是 oneof `ParamValue`，`val_bytes=5`。三个 RPC 为 `onStart`、`onEnd`、`onRequestIDRFrame`。这是由 descriptor 恢复的协议定义，尚未通过设备验收。

**视频 gRPC 与输入控制不是一条通道。** `HosRemoteDevice` 的触摸/鼠标方法委托 `api/b.java`，它另外推送 `/data/local/tmp/agent.so`，启动 UI test daemon，建立指向旧 `tcp:8012` 或新 `localabstract:uitest_socket` 的控制/布局/截图连接。

- 触摸输入 JSON：`module="com.ohos.devicetest.hypiumApiHelper"`，`method="Gestures"`，`params={"api":"touchDown|touchUp|touchMove|ButtonLeftDown|...", "args":{"x":X,"y":Y}}`。
- 旋转：`method="callHypiumApi"`，`params={"api":"Driver.setDisplayRotation","args":[0或1],"this":"Driver#0"}`，0 竖屏、1 横屏。
- 常规控制 socket 当前代码直接写 UTF-8 JSON；布局/截图分支另有 framing：ASCII `_uitestkit_rpc_message_head_` + **4 字节 big-endian magic 1145141919** + **4 字节 big-endian payload 字节数** + payload + ASCII `_uitestkit_rpc_message_tail_`。这“8 字节”属于 UI test framing，不是 H.264 包头。读 socket 必须处理拆包/粘包，不能照抄 CFR 中单次 read 即一个 JSON 的脆弱假设。
- IDE 键盘控制还直接走 `uinput -K -d <key> -u <key>`，组合键通过修饰键包裹。PC 与手机的 Home/最近任务分支不同。
- `FileTransferController` / `FileUploadTask` 支持文件拖放和 HAP 安装；不属于视频包。此次已保留相关反编译供复用。
- 对已反编译的 DevEco UI 与 HosRemoteDevice API 做了 clipboard/paste/textInput 检索，没有发现与 Android 等同的系统剪贴板同步路径。不能据此断言其他插件或未来版本不支持。

`stopCaptureScreen` 设置停止标记、移除本次视频 fport、终止匹配 daemon、关闭 UI test socket/forward 和相关线程。其 `kill -9` 查找方式会与其他 IDE/Hypium 会话冲突，WorkNode 应采用自己启动的 PID/forward 所有权记录和设备租约，不能原样照搬。

## Android Studio：设备侧 DEX + JNI 代理，V/A/C 三通道

`resources/android/META-INF/streaming.xml` 注册工具窗口 `Running Devices`、`StreamingToolWindowFactory` 和 `StreamingToolbarPhysicalDevice` action group。主机入口为 `StreamingToolWindowFactory.init` → `StreamingToolWindowManager`。后者管理设备 tab、激活/停止状态；`StreamingToolWindowManagerKt` 从 DeviceProvisioner 的 online ConnectedDevice flow 筛选 mirrorable 设备。本机版本检查至少 API 26、Wear 至少 API 30、存在 primary ABI，并有 remote emulator gate。

`DeviceClient.pushAgent` 选择已安装目录 `plugins/android/resources/screen-sharing-agent/`，按设备 ABI 选 `.so`，推送：

```text
/data/local/tmp/.studio/screen-sharing-agent.jar
/data/local/tmp/.studio/libscreen-sharing-agent.so
```

该目录有 arm64-v8a、armeabi-v7a、x86、x86_64 四种 `.so`。JAR 是 DEX 容器而非 JVM class JAR，不能用桌面 Java 的 `-jar` 直接运行。

`startAgentAndConnect` 的字节码显示主机绑定 loopback 随机空闲端口，然后使用 ADB **reverse**：设备 LocalAbstract socket → 主机 TCP port。设备 agent 连回主机。`startAgent` 构造：

```text
CLASSPATH=/data/local/tmp/.studio/screen-sharing-agent.jar app_process /data/local/tmp/.studio com.android.tools.screensharing.Main --socket=<socketName> [--max_size=W,H] [--orientation=N] [--flags=N] [--max_bit_rate=N] [--log=LEVEL] [--codec=NAME]
```

这是已观察到的模板，**不是独立可运行教程**：必须先准备 reverse listener、接收通道、匹配 ABI/代理版本与权限。未实际向设备执行。

flags 的主机位：1 初始视频、2 关闭本机屏幕、4 音频、8 uinput、16 XR、32 Unicode typing、64 剪贴板诊断。API 34 且关屏投屏另有 LD_PRELOAD 分支，提示此实现对系统版本有特殊兼容代码；WorkNode 首版应先保持设备屏幕亮、关闭音频和 XR，减少初始兼容面。

`connectChannels` 读取每条 socket 的首字节标记：`86='V'` 视频、`65='A'` 音频、`67='C'` 控制；video/control 必须存在，启用音频时还要求 audio。控制 socket 开 TCP_NODELAY。不是 TCP port 之间约定固定顺序，也不是 DevEco gRPC。

### Android 视频帧与输入的必要字段

`VideoDecoder.readChannelHeaderAndInitializeCodec` 先读 **20 字节 codec name**，UTF-8 trim，当前识别 `h264/avc`、`hevc`、`av01`→av1、vp8、vp9、vvc。随后每包固定 **44 字节 little-endian header**：

| 偏移 | 字段 | 类型 |
| --- | --- | --- |
| 0 | displayId | int32 |
| 4 / 8 | display width / height | int32 / int32 |
| 12 / 13 | displayOrientation / correction | byte / byte |
| 14 | flags（bit 0 round，bit 1 bit-rate-reduced） | int16 |
| 16 | bitRate | int32 |
| 20 | frameNumber | uint32 |
| 24 | originationTimestampUs | int64 |
| 32 | presentationTimestampUs | int64 |
| 40 | packetSize | int32 |

读完 header 再读 packetSize 字节压缩数据；本机实现拒绝负 PTS、负 packetSize、packetSize > 16 MiB。0 字节包用于画面状态更新，不能直接视为 EOF。FFmpeg 解码后按 displayId 路由并处理方向与圆屏。

`ControlMessage.serialize/Companion.deserialize` 与 `Base128OutputStream` 证明 control 是专用 **Base128 变长整数协议**：先 type varint，再消息字段，不是 protobuf 消息或固定 JSON 长度。int 使用无符号右移编码原始 32 位，非 ZigZag；float 是 4 字节 little-endian。

| type | 消息 | 顺序字段 |
| --- | --- | --- |
| 1 | MotionEvent | pointer 数；每 pointer=x,y,id,axis 数和(axis ID,float)；action、buttonState、actionButton、displayId、isMouse |
| 2 | KeyEvent | action、keyCode、metaState |
| 3 | TextInput | String（下面的特殊编码） |
| 4 | SetDeviceOrientation | orientation |
| 5 / 6 / 7 | 最大分辨率 / 开视频 / 停视频 | 见对应类，支持 displayId |
| 8 / 9 | 开音频 / 停音频 | 见对应类 |
| 10 | StartClipboardSync | maxSyncedLength、UTF-8 文本 bytes（长度 + 原始 bytes） |
| 11 | StopClipboardSync | 无附加字段 |
| 23 | ClipboardChangedNotification | 由接收器交给 DeviceClipboardSynchronizer |

这里有容易踩的坑：`writeString` 先写 **Java UTF-16 code-unit 数 + 1**，随后逐 char 写 varint；0 代表 null。它不是 UTF-8 bytes。剪贴板的 `writeBytes` 又确实使用 UTF-8 bytes。Python 重实现必须分别处理代理对和字节长度。

`DeviceController.send` serialize 后 flush，接收协程分发设备状态、显示器增删、clipboard、请求响应等。`DeviceClipboardSynchronizer` 启动同步、过滤重复/超长文本、dispose 时发 StopClipboardSync。`ClosableReverseForwarding.close` 删除 reverse mapping，通道通过 DisposableCloser 关闭；agent shell job 有取消和退出码处理。不能只杀主机播放器而遗留 device reverse、shell job。

## WorkNode 的具体落地方案

下述模块名是设计建议，**本次没有修改应用源码**。

现有接缝已经具备：

- `ui/main_window.py:_create_dock` 提供 PyQt Dock 建立方式；`ui/project_workspace.py:ProjectWorkspace` 已是按项目隔离的状态容器，并采用惰性创建。
- `ui/components/project_work_tab.py` 只负责项目任务/代码视图，不适合塞入设备业务。新增设备 Dock 更贴合当前结构，切项目时绑定各 workspace 的选中设备和状态。
- `core/execution/tasks.py:TaskRun`、`core/execution/events.py` 和 `ui/components/developer_console.py:DeveloperConsole` 已有可取消进程/任务、日志入口；应复用退出和异常呈现，不将原始视频字节发送到终端。
- `core/ai_module/mcp/hypium_tool/devices.py:list_devices` 已做 HDC 只读枚举；`server.py` 已有 Hypium 的输入、滑动、截图、应用控制。先抽出共享设备层，避免 UI 和 AI 各启动/杀掉同一个 uitest。

建议组件边界：

```text
ui/device_panel.py (DeviceDock, device tabs, start/stop, input toolbar)
  -> core/devices/session_manager.py (global serial lease + per-project selection)
      -> android_backend.py / harmony_backend.py
          -> ProcessSupervisor, bridge, transport, video decoder
  -> ui/device_view.py (QImage paint, fit/zoom/rotation/input coordinates)
```

统一 `DeviceId(platform, serial, transport)`；统一事件 `state_changed/frame_ready/size_changed/diagnostic/disconnected`；统一操作 `start/stop/touch/key/text/rotate/screenshot`，可选 clipboard/audio/fileDrop capability。不要让不存在的能力显示可点击按钮。

SessionManager 全局按 `(platform, serial)` 建会话，一个真正的设备代理可由同一项目 UI 与 Hypium 协调复用；另一个项目只能接管或共享只读画面，不能都启动互相 kill 的 daemon。记录 owner/session generation，丢弃重连前旧帧。切项目保存选择但不自动开投屏；程序退出只停止自己启动的进程、端口和代理。设备截图、录制和性能采集由明确操作触发，默认只保留异常/状态日志，符合现有控制台以异常为主的习惯。

### MVP 顺序与取舍

1. **设备基础层与单设备 UI（两平台共用）**：HDC/ADB 路径探测、设备枚举、未授权/离线诊断、按序列号会话、启动/停止、FIT 坐标、最新帧覆盖队列（容量 1～2）、连接阶段超时、断线和退出清理。先不加入音频、XR、剪贴板双向同步。
2. **Harmony 首个后端**：读取用户已安装 DevEco 的 `hosScrcpy` 和依赖，另起 JVM bridge，仅包装 `HosRemoteConfig/HosRemoteDevice/ScreenCapCallback`。bridge 输出长度封装 H.264 与小型 JSON 状态，输入触摸/键盘命令，WorkNode 以 PyAV/FFmpeg 解码后 `QImage` 绘制。这样保留原库的设备版本资源选择，但 UI 不依赖 IntelliJ。此路线仍需核实依赖闭包、第三方库路径和多个设备并发；不能承诺单一 JAR 就能 `java -jar`。库初始化本身会停止已有 daemon，因此启动前必须检测 DevEco/其他进程占用，首版在占用时拒绝接管，或先实现经验证的共享模式；仅有 WorkNode 内部锁还不够。中长期再用 recovered proto + 独立 HDC transport 替换 bridge。UI test 与已有 Hypium 的 daemon 协调是首个真实设备验收点。
3. **Android 首个后端**：优先采用版本固定的开源 scrcpy client/server 或从官方 AOSP 投屏代理源码构建一套与 WorkNode transport 配对的 agent。scrcpy 官方文档说明 client/server 协议需版本一致、主机推送并启动 agent、独立视频/控制/音频 socket；它是可行替代后端，但**不是本机 Android Studio agent 的协议替身**，不能混用 44 字节头或 Base128 控制。[官方开发文档](https://github.com/Genymobile/scrcpy/blob/master/doc/develop.md)、[项目许可](https://github.com/Genymobile/scrcpy/blob/master/LICENSE)。
4. 如果要求**完全复现 Android Studio 代理**，独立实现这里已恢复的 V/C 协议并配对 agent；可对照 [AOSP agent 源码目录](https://android.googlesource.com/platform/tools/adt/idea/+/refs/heads/mirror-goog-studio-main/streaming/screen-sharing-agent/app/src/main/)，但当前分支源码不是已安装二进制同一版本的证明。需要锁定相应提交、ABI、API 26/30/34 特例，并加 DEX/native 深入验证。实现量和维护成本高于 scrcpy 路线。
5. **增强**：多设备 tabs、截图/录制、文本/IME、clipboard opt-in、文件拖入构建产物、与 Profiler 共用设备/进程选择。Android Unicode/clipboard 与 Harmony文本输入不要假设等价；先提供明确的能力差异。

两平台可以共用 FFmpeg 解码与 Qt 画面，但 Android 的 packet timestamps/display metadata、Harmony 的 gRPC payload 需各自解封装。解码在工作线程/独立进程进行，UI 线程只换图像；窗口隐藏时停止或降低帧率。录屏写独立容器，不将实时图像写进工作计划 Markdown。

## 已回答与仍待验证

| 问题 | 当前覆盖 |
| --- | --- |
| UI 入口、设备发现、连接生命周期 | 两平台已回答（静态方法证据） |
| HDC/ADB push、启动、forward/reverse、退出清理 | 两平台已回答；Android 核心协程补 javap |
| 视频 framing、codec、input/control、旋转 | 两平台主机侧已回答；给出 proto/字段表 |
| clipboard | Android 已回答；DevEco 本次范围未发现相同通路 |
| 独立运行/WorkNode模块接缝 | 已提出具体方案，尚未实现 |
| DEX 与设备 `.so` 内部屏幕采集/硬件编码 | 未反编译；不能断言内部系统 API、编码器选择与设备覆盖 |
| 实际设备帧率、输入延迟、断线重连、中文 IME、退出无遗留 | 本次未运行，需后续真实设备验收 |
| 安装包再分发条件 | 已保存安装包及第三方许可证位置；`hosScrcpy` 内的 LICENSE 实际仅 Checker Framework MIT，根 LICENSE 是 Apache 文本，都不足以单独证明 Huawei 自有代理可再分发。优先检测用户本机安装；开源后端保留对应许可与版本。 |

本次提供的是可追溯的主机侧反编译与适配设计，不将未执行的真机验证写成“投屏已可用”。
