# 设备与开发助手接入验证

用户实际入口见[设备与开发助手](../../设备与开发助手.md)和[鸿蒙资料 MCP](../../harmony-docs-mcp.md)。本次未增加 AI 工作流。

后续设备页增强：左侧白底投屏、右侧功能/命令/文件、最新系统环境变量发现、PNG/MP4、命令与文件管理已经接入。新增验证见[enhancements.json](enhancements.json)；该轮录屏真机集成遇到已有 uitest 会话而停止，保留原有会话。生成画面的实际 MP4 编码/解码已通过，不把它当作手机实录。

## 设备文件树与 DevEco 右键菜单（2026-10-17）

### 调试应用沙箱与只读媒体服务

文件浏览调用链进一步补查 [ohos-hdclib](../../research/ide-worknode-tools/device-files/rea-hdclib-open.json)，确认 Client → RemoteCommand → 本机 HDC socket，无开发者账号或 token 获取。WorkNode 已接新版 `shell/file -b 包名` 沙箱、设备可调试应用选择、应用目录右键跳转，以及 `mediatool` 的 Photo 只读浏览 / 保存；普通父目录导航、应用私有目录和媒体库分别路由。

[真实通道验证](device-file-channels.json)记录 249 个应用入口、18 个可调试应用、Docs 12 项、Photo 16 个目录和目标 Flutter 应用 6 个私有子目录；应用专用 UUID 目录内的新建、中文 / 空格 / 引号文件名、上传下载字节一致、整目录保存均通过，测试目录已清理。没有读取或保留应用既有文件内容、个人媒体资产或账号 token。媒体真机验证范围为列表，资产复制和失败清理由替身验证。

**193 项相关回归通过**，新增覆盖 HDC 参数位置、远端退出码、应用挂载内的路径 / 引号、拒绝 rename 的直传兼容、非 debug 应用拒绝、已排队后端隔离、应用独立收藏、媒体格式校验、列表上限及只读菜单。核心依赖检查通过，未实例化 WebEngine。[原生界面结果](device-file-channels-ui.json)使用生成文件：[沙箱浅色](device-file-sandbox-light.png)、[深色](device-file-sandbox-dark.png)、[媒体浅色](device-file-media-light.png)、[深色](device-file-media-dark.png)。

```powershell
.venv/Scripts/python.exe -X utf8 -m unittest tests.test_device_file_channels tests.test_device_file_access tests.test_device_file_tree tests.test_device_management tests.test_device_management_ui
.venv/Scripts/python.exe -X utf8 scripts/verify_device_file_channels.py --serial <已授权设备标识> --bundle <可调试应用包名> --roundtrip
.venv/Scripts/python.exe -X utf8 scripts/verify_device_file_channels_ui.py
```

### `/data` 权限差异修复

真机直接 `ls -l -A /data` 与 `/data/local` 均被拒绝。DevEco 的 `VirtualFileNodeBuilder` 补出已知路径，`OhosDeviceEntry.getFileList` 对非叶虚拟目录跳过真实枚举，这与应用沙箱的 `-b 包名` 通道是两回事。WorkNode 已补普通父目录导航，标明“导航入口”，禁止把导航节点当成实际目录修改或整目录保存；超时、断连、取消和本机工具故障继续报错。

[只读对照结果](device-file-access.json)验证 `/data → local → tmp` 与 `/` 根导航；[浅色图](device-file-data-navigation-light.png)、[深色图](device-file-data-navigation-dark.png)使用真实设备的导航响应，未展开 tmp、未保存私人文件名。大目录改为批量属性读取和整体编码后，500 项本次约 0.5–0.7 秒；旧实现超过 25 秒超时。读写回归另在专用 UUID 目录重跑通过并清理，见 [file-tree 结果](device-file-tree-verification.json)。

本轮 **171 项相关回归通过**，包括 `test_device_file_access.py` 的权限分流与批量数据校验、原生导航菜单及既有设备 / 终端 / 投屏 / Profiler / 宿主生命周期测试；核心依赖检查通过。没有实例化 WebEngine，也没有修改设备权限或接管已有会话。

```powershell
.venv/Scripts/python.exe -X utf8 -m unittest tests.test_device_file_access tests.test_device_file_tree tests.test_hdc_shell tests.test_device_terminal tests.test_device_terminal_ui tests.test_device_controls tests.test_mirror_keyboard_ui tests.test_device_mirroring tests.test_android_mirroring tests.test_device_comparison tests.test_device_management tests.test_device_management_ui tests.test_device_files_commands tests.test_development_pages tests.test_terminal_sessions tests.test_device_operations_ui tests.test_profiler_ui tests.test_menu_icons
.venv/Scripts/python.exe -X utf8 scripts/verify_device_file_access.py --serial <已授权设备标识>
```

「文件」页已替换为逐层加载的文件树，支持同步保留展开 / 选择、新建文件或目录、上传、打开本地副本、保存文件或目录、多选保存 / 删除、复制地址、收藏 / 历史。打开使用只读预览，回传修改需上传；符号链接不自动递归，本地已有目录不合并。静态依据见[REA / CFR 专题](../../research/ide-worknode-tools/device-files/README.md)。

**153 项相关回归通过**，其中 `test_device_file_tree.py` 新增 22 项，覆盖加载与失败重试、未展开不读取、过期结果、菜单、目录目标、覆盖、部分失败、收藏定位、预览释放、原子目录保存及本机名称冲突。完整回归包括终端、HDC shell、控件、键盘、Harmony / Android 投屏、对比页、设备管理、宿主导航、Profiler 与菜单文字。没有实例化 WebEngine。核心依赖检查通过。

[真机与原生界面结果](device-file-tree-verification.json)：Harmony 设备在本轮专用 UUID 目录验证层级、权限、中文和引号文件名、新建、拒绝覆盖、上传、文件和目录拉取内容相等、空目录、删除，测试目录已清理；没有启动或接管已有投屏 / uitest 会话。Android 无连接硬件，尚未真机联调。界面截图使用生成样例：[浅色树](device-file-tree-light.png)、[深色树](device-file-tree-dark.png)、[浅色菜单](device-file-menu-light.png)、[深色菜单](device-file-menu-dark.png)。

```powershell
.venv/Scripts/python.exe -X utf8 -m unittest tests.test_device_file_tree tests.test_hdc_shell tests.test_device_terminal tests.test_device_terminal_ui tests.test_device_controls tests.test_mirror_keyboard_ui tests.test_device_mirroring tests.test_android_mirroring tests.test_device_comparison tests.test_device_management tests.test_device_management_ui tests.test_device_files_commands tests.test_development_pages tests.test_terminal_sessions tests.test_device_operations_ui tests.test_profiler_ui tests.test_menu_icons
.venv/Scripts/python.exe -X utf8 scripts/verify_device_file_tree.py --serial <已授权设备标识>
.venv/Scripts/python.exe -X utf8 scripts/scripts_verify_core_structure.py
```

## 持续终端、控件悬停与电脑输入（2026-10-17）

「命令」页已替换为「终端」，复用应用现有 xterm；按项目和设备保留持续 shell、目录和环境变量，支持 Ctrl+C、历史和补全。Harmony 使用 HDC client channel 直连远端 PTY，避开 Windows HDC 控制台连续输入不稳定的问题；Android 使用 `adb shell -tt`。终端输出不进入后台异常日志。

投屏新增可操作控件悬停高亮，输入框使用文字光标；中文输入法预编辑留在本机，确认文字后提交，支持粘贴和常用编辑按键。换设备会取消未确认的候选词、丢弃迟到控件结果；多设备对比的文字始终只发到对应画面。Harmony 复用现有 layout 通道，并用 ASCII base64 保护 HDC 文本参数；Android 使用 UTF-8 剪贴板粘贴。

- **127 项相关回归通过**，包括真实本地 socket 的 HDC 握手/分包/UTF-8/断开测试，以及原生 Qt 输入法、Tab、缓存、设备归属、项目关闭和退出收尾。明细见 [terminal-input-tests.json](terminal-input-tests.json)。测试没有实例化 WebEngine。
- [Harmony 真机终端](terminal-harmony.json)：真实 HDC PTY 连续命令、`cd`、`export`、中文、Ctrl+C 及租约回收通过。只操作本次创建的 shell，没有给手机应用输入或发送触摸。
- [本机 ConPTY 验证](terminal-local.json) 为真实 Windows PTY + 本机 Bash，仅验证通用封装，不当作 Android 真机证据。该脚本的 VT 验证器使用 QA 依赖 `pyte`。
- Java bridge 编译、H.264 / JNI / HosRemoteDevice 依赖探针通过；控件与文字通道有协议回归，**尚未完成手机输入框及 Android 硬件联调**，保留设备已有的 uitest 会话。
- 原生界面明暗主题检查通过：[输入框高亮明色](mirror-input-light.png)、[深色](mirror-input-dark.png)、[渲染记录](mirror-input-ui.json)。画面为明确标记的生成样例；没有设备像素或实际输入框操作。

使用方式与限制见[控件与键盘输入](../../设备与开发助手.md#在投屏上输入和查看控件)、[设备终端](../../设备与开发助手.md#设备终端)。HDC 当前协议不提供远端窗口尺寸消息；实测设备 shell 的行编辑器拒绝直接键入 emoji，中文通过。投屏文本使用独立 base64 通道，没有经过该行编辑器。

```powershell
.venv/Scripts/python.exe -X utf8 -m unittest tests.test_hdc_shell tests.test_device_terminal tests.test_device_terminal_ui tests.test_device_controls tests.test_mirror_keyboard_ui tests.test_device_mirroring tests.test_android_mirroring tests.test_device_comparison tests.test_device_management tests.test_device_management_ui tests.test_device_files_commands tests.test_development_pages tests.test_terminal_sessions tests.test_device_operations_ui tests.test_profiler_ui
.venv/Scripts/python.exe -X utf8 scripts/verify_device_terminal.py --serial <已授权设备标识>
.venv/Scripts/python.exe -X utf8 scripts/verify_mirror_input_ui.py
```

## 功能卡片与独立标签页（最新界面）

设备管理与开发助手现均采用「卡片首页 → 懒加载功能标签页」，提供「返回首页」。设备管理有「设备投屏」「多设备对比」，开发助手保留 Profiler 卡片与功能注册接口。首页不创建设备/性能工具；再次点击卡片复用原标签页。

投屏、录屏和命令的开始/停止合并为状态按钮，收尾期间禁用重复点击。投屏页可以同时保留多个会话，仅显示选中设备；切换预览不停止其他设备，也不把其他设备的画面写入正在进行的录屏。离开多设备对比页或切换主导航会暂停同步，返回首页保留会话。

本轮 **40 项相关回归通过**，明细见 [feature-pages-tests.json](feature-pages-tests.json)，包括真实宿主导航、独立标签复用、返回、按设备停止、录屏画面归属、取消与退出收尾。核心依赖检查通过。设备与进程为替身，未重新占用或操作真实手机。

最新界面截图：[设备首页](devices-light.png)、[投屏页](device-mirroring-light.png)、[开发助手首页](assistants-home-dark.png)、[独立对比标签页](comparison-light.png)、[Profiler](assistants-light.png)。比较画面标明 QA 生成样例；性能图表仍使用实际分析器解析的测试夹具。未构造 WebEngine 实例。

## 多设备对比增量（2026-10-17）

新增「设备管理 → 多设备对比」，支持 4 台混合平台并排显示、显式主控与目标选择、默认关闭的比例手势/命名按键同步、整组 PNG 和设备映射导出。窗口关闭只停止本窗口创建的会话；已有同项目会话可复用。详见[使用说明](../../设备与开发助手.md#多设备对比与同步操作)。

- `test_device_comparison.py`：独立输入、分辨率映射、边界坐标、手势释放、旋转、旧画面拒绝、队列失败、命名按键、会话归属、四台上限、后台刷新与关闭后的迟到回调、PNG/JSON 导出。
- `test_android_mirroring.py`：对照官方 scrcpy **v5.0.1** 的 SESSION/CONFIG/MEDIA 帧和控制报文；真实本地 TCP 握手，真实 PyAV/libx264 编码后解码、旋转、取消、精确转发回收，以及 PID/内核启动时间校验。ADB 与 Android 设备端进程在这些测试中为替身。
- 原有投屏与设备页、宿主页面的生命周期回归继续通过；核心依赖边界检查通过。
- 本轮相关测试共 **65 项通过**，明细见 [comparison-tests.json](comparison-tests.json)。
- [明色对比界面](comparison-light.png)、[深色对比界面](comparison-dark.png) 使用明确标记的生成画面，无真实手机像素或操作；[渲染记录](comparison-ui.json)。

本轮只读设备发现结果：一台 HarmonyOS，**没有 Android 真机**。未占用现有手机的 uitest 会话，未发送手机触摸。尚未完成双平台真机同时投屏与触摸联调；不把本地 TCP 或生成画面当作这项验证。按控件选择器跨平台执行同一业务步骤仍为后续扩展，未声称已实现。

```powershell
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p test_device_comparison.py -v
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p test_android_mirroring.py -v
.venv/Scripts/python.exe -X utf8 scripts/verify_device_comparison_ui.py
```

协议来源：[scrcpy v5.0.1 开发说明](https://github.com/Genymobile/scrcpy/blob/v5.0.1/doc/develop.md)、[视频包格式](https://github.com/Genymobile/scrcpy/blob/v5.0.1/server/src/main/java/com/genymobile/scrcpy/device/Streamer.java)、[控制报文](https://github.com/Genymobile/scrcpy/blob/v5.0.1/app/src/control_msg.c)。不同 scrcpy 版本不保证协议兼容，内嵌后端会检查版本；原有独立窗口后端保留。

## 真机与真实工具

- HarmonyOS：最终代码收到实际 334×720 RGB 首帧，单次首帧等待 9.06 秒，正常停止 1.44 秒。之后确认租约、uitest 和 Profiler daemon 均无遗留。没有保存屏幕像素或向设备发送触摸。
- HarmonyOS Profiler：两秒系统采集、拉取、Trace Streamer 解析返回 `ready`；原始 htrace 331,821 字节，包含调度、调用栈、进程、线程等表。确认本次远端目录、collector daemon 和租约均已回收。真实 trace 留在本机验证目录，没有放进仓库。
- Android：官方配对 scrcpy 5.0.1 的归档 SHA-256、可执行版本和帮助已检查；设备启动/异常/取消/清理由假传输回归覆盖。本机没有 Android 真机，未声明完成 Android 首帧或设备采集验证。
- Perfetto：使用真实 v58.2 CLI 解析生成的 Chrome Trace 夹具，并断言精确切片时长；CPU Profile / HiPerf 报告也通过真实格式夹具解析与只读查询。
- 鸿蒙资料 MCP：真实 stdio 握手、本机 SDK 版本/接口/行号查询、官方目录与 Markdown 正文读取通过；华为 SPA 空壳返回真实失败。SDK API 26 不等于此次设备的 API 24。

数字与边界保存在 [runtime.json](runtime.json)。这些是有限场景的功能验证，不是跨设备兼容性或长期性能基准。真机触摸、Android 硬件、Flutter Dart / Java 分配 / ArkTS 堆不在已验证范围。

## 界面与生命周期

[native-pages.json](native-pages.json) 记录原生 QWidget 明暗主题检查。图表数据来自明确标记的、经真实 Perfetto 解析的 QA 夹具，不是设备测量值。截图：[设备页](devices-light.png)、[Profiler](assistants-light.png)、[深色 Profiler](assistants-dark.png)、[工具路径](tools-dark.png)。Windows 无头插件的字体由验证进程显式加载系统微软雅黑，不改应用和系统字体设置。

宿主完整构造测试只替换原有 WebEngine 页面，新设备页、开发助手页、导航和注册表使用真实 QWidget。测试了实际动作切页、项目激活、后台项目关闭、编辑器阻止退出时不清理工具、接受退出后请求清理。

主要回归入口：

```powershell
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p 'test_device_management*.py' -v
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p test_device_mirroring.py -v
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p test_development_pages.py -v
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p test_profiling.py -v
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p test_profiler_ui.py -v
.venv/Scripts/python.exe -X utf8 -m unittest discover -s tests -p 'test_harmony_docs*.py' -v
.venv/Scripts/python.exe -X utf8 scripts/verify_device_assistants_ui.py
.venv/Scripts/python.exe -X utf8 scripts/scripts_verify_core_structure.py
```

相关导航折叠、代码页、Hypium、项目重启恢复与终端配置回归也已执行。原有 `scripts_verify_workspace_routing.py` 仍引用此前已移除的 `TERMINAL_REGISTRY`，运行在旧测试桩初始化处失败；本次未为该过时测试恢复旧终端 API，宿主项目接线由 `test_development_pages.py`、现有 `test_terminal_profiles_ui.py` 和 `test_startup_project.py` 覆盖。

## 真实联调发现并修复的问题

1. Java 等待 HDC 退出后才读 `ps -ef`，真实输出填满 Windows 管道后死锁；改为并发、有上限地排空。
2. vendor JAR 的旧 gRPC provider 描述与实际 shaded 依赖冲突；只在本机运行缓存中筛掉错误描述，保留安装包、class 和 native 资源。
3. 停止投屏时仍可能有大帧在途，JVM writer 会堵塞；停止阶段继续排空而不呈现帧。
4. hiprofiler daemon 使用不同 UID，不能写入 shell 的普通临时目录；改为本次专用目录、匹配权限并保留所有权。
5. HDC 的主机退出码 0 不能证明远端成功；共享 shell 现在验证随机退出标记，Profiler 另外保留采集器自己的完成状态与原始日志。
6. 自有 profiler daemon 可能忽略普通 TERM；只在全部 PID、启动时间与无其他使用者都可确认时执行委托清理，并复查退出。设备已有外部服务时不接管。

## 上传菜单修复（2026-10-17）

移除导航节点导致上传菜单及工具栏被误禁用的条件；上传直接检查设备端目标并发送，不要求预先枚举父目录。只读媒体、离线和操作繁忙时仍禁用，并显示原因。远端同名冲突使用 `FileExistsError` 返回界面，确认后才重试覆盖；普通临时上传和沙箱独占创建保留竞争时的覆盖保护。

201 项设备、文件树、投屏、终端、开发助手与菜单回归通过，核心依赖边界检查通过。新增用例覆盖实际右键触发、导航目录上传、未展开目录、取消覆盖、权限错误后恢复按钮、覆盖确认中切换项目以及沙箱名称竞争。原生菜单截图显示上传启用，数据为生成夹具。

两个真机脚本在各自 UUID 临时目录完成普通和调试沙箱上传、同名拒绝后原字节保留、明确覆盖后新字节一致，并清理本次远端目录：[普通目录结果](device-file-tree-verification.json)、[应用沙箱结果](device-file-channels.json)。未向系统受限目录或个人媒体写入，未接管外部投屏会话。Android 本轮没有连接硬件，仍由协议和 UI 替身验证。

### 补充实际错误路径：相册导入入口

用户随后提供的错误来自 `/mnt/data/100/media_fuse/Photo`。该入口现采用原文件名直传，查询媒体库确认入库，并验证原文件名 FUSE 别名大小，避免临时文件和 `mv`。相册读取视图右键可跳转此导入入口；图库内部子目录不能作为上传目标。发送前处理同名确认和歧义名称，真实传输失败直接显示 HDC 输出。

213 项回归及新增导入用例通过。生成的有效 1×1 PNG 已完成生产通道真机导入、普通 HDC 及 `mediatool recv` 下载字节一致、拒绝未确认覆盖、明确覆盖后内容一致；该测试资产已删除：[最终结果](media-import-verification.json)、[复现脚本](../../../scripts/verify_media_import.py)。同时修复媒体下载临时目标无扩展名被解释成目录的问题。中间探针中的失败代表诊断过程，最终结果另存；探针只读取本次 UUID 图片，均记录删除成功。

### 按文件类型使用 Windows 应用打开

双击及“打开”现下载本地副本后调用 Windows 默认文件关联；无关联时弹出系统选择应用窗口。“内部预览”保留原只读查看器。外部打开不受内部预览大小限制，成功打开的副本在切换项目、设备或退出 WorkNode 后仍保留；启动失败、取消及过期的排队结果清理本次目录。Windows 安全改名时保留文件扩展名。

226 项回归与核心边界检查通过。`tests/test_system_file_open.py` 验证原生 Unicode 路径传递、无关联选择、取消 HRESULT、权限错误及不存在文件；`tests/test_device_file_tree.py` 验证真实原生菜单和双击入口、下载后系统分发、保留与清理副本、跨项目的过期结果、大文件及扩展名。Windows 启动函数和原生选择应用 API 使用替身，不实际启动外部程序或更改用户的文件关联。测试未实例化 WebEngine。

### HDC 拒绝尚未初始化的调试应用沙箱

234 项回归和核心边界检查通过。新增 `tests/test_sandbox_lifecycle.py` 验证新版 / 旧版 E003001 识别、真实服务包装下的冷启动替身调用链、debug 与入口校验、已恢复时跳过启动、有限等待、传输拒绝重试，以及超时 / 取消 / 已执行命令失败不重放。

真机[逐步诊断](sandbox-start-diagnostic.json)确认包名有效且为 debug，但未运行；启动 `EntryAbility` 后，同一包名恢复 6 个私有目录入口。随后[生产通道复查](sandbox-lifecycle-verification.json)通过，复现脚本为 `scripts/verify_sandbox_lifecycle.py`。复查时应用已运行，因此自动恢复调用链由替身测试覆盖；没有为制造冷启动而停止用户应用。验证未写设备文件、未读取私有文件内容。

### 手动选择本次打开应用

文件右键新增“用…打开”，直接调用现有 Windows 选择应用接口，即使存在默认关联也显示选择窗口。53 项系统打开、原生文件树与菜单回归通过，覆盖跳过默认应用、选择后保留副本及取消后清理。原生应用启动使用替身，不实际启动外部应用。
