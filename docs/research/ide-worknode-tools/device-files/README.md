# DevEco 设备文件树与 WorkNode 适配

本轮针对安装包中的 `device-file-explorer-26.0.0.851.jar` 补查文件浏览功能。REA 负责打开和清点 JAR；Java 方法体由本机 CFR 0.152 反编译。未启动 DevEco UI，以下 DevEco 行为是静态代码结论，WorkNode 的界面和设备验证另行记录。

## 证据

- 原文件：`D:/ProgramData/DevEco Studio/plugins/openharmony/lib/device-file-explorer-26.0.0.851.jar`。
- SHA-256：`aff76604e356d7ac51f4718445e6e825b7d24971c2a2363435f3a06be8c55d6e`。
- [REA 打开结果](rea-open.json)、[REA 清点摘要](rea-inventory-summary.json)：127 个库存节点（含根归档；ZIP 实际有 126 个成员），清点只说明包内容，不能独立证明 UI 行为。
- [工具与文件指纹](manifest.json)、[重新采集指纹的脚本](collect_evidence.py)、[完整 Java 输出](decompiled/)。
- [插件描述](resources/META-INF/device-file-explorer.xml)注册右侧 `Device File Browser`；[中文资源](resources/messages/ExplorerMessageBundle_zh.properties)提供菜单和列名。

## 静态调用链

| 行为 | Java 证据与结论 | WorkNode 适配 |
| --- | --- | --- |
| 逐层展开 | `ui/ListenerBuilder.java` 的 `LazyLoadTreeWillExpandListener.treeWillExpand`：跳过文件和 `isSearchedChildren()` 节点，后台调用 `getFileList`；`ui/FileNodeBuilder.java` 为未加载目录插占位子节点 | `DeviceFileTree` 保留各目录 unloaded/loading/loaded/error 状态；只展开所选层；失败可重试 |
| 同步 | `ui/FileRefreshOption.java` 刷新已加载节点、保留仍存在子节点并处理移除和新增 | 按路径协调节点，保留展开和多选；不预读未展开目录 |
| 右键选择 | `ui/MouseOption.java` 右键落在未选中行时更换选择；已选择行保留多选 | 单选右键定位该行；Ctrl / Shift 多选可保存或删除 |
| 目录菜单 | `ui/MouseOption.java`：新建 → 文件 / 目录，上传、保存为、删除、同步、复制地址、收藏 | 对应菜单直接调用后台 HDC / ADB 文件服务 |
| 文件菜单 | `ui/MouseOption.java`：打开、保存为、删除、同步、复制地址、收藏 | 默认系统应用打开，另提供“用…打开”和“内部预览”；符号链接的打开 / 预览 / 保存禁用 |
| 多选菜单 | `ui/MouseOption.java`：仅保存为、删除 | 同样仅两项，失败分别显示 |
| 打开 / 保存 | `ui/FileDownloadOption.java` 的 `openFile` 先 `recvFile` 到 IDE 缓存，再 `OpenFileAction.openFile`；关闭编辑器删除缓存。保存支持目录和多项 | 默认将本地副本交给系统默认应用；内部预览另列菜单。保存支持普通文件和目录 |
| 新建 / 删除 | `ui/SimpleFileOption.java`：校验名称、拒绝重复、确认删除并刷新父节点 | 新建使用 shell noclobber；删除确认完整路径；成功项同步父节点 |
| 上传 | `ui/FileUploadOption.java` 调用 `sendFile` 后更新目录；`Util.getSelectPath` 在普通设备模式使用单文件选择器 | 选中文件或目录定位上传目标；普通目录临时上传后替换，应用沙箱用 HDC 直传并检查目标大小 |
| 收藏 / 历史 | `ui/history/HistoryFavoriteManager.java` 分别上限 10，持久化、去重 | 设备独立的 QSettings，最近使用优先；菜单可取消收藏 |

`show_in_folder` 虽出现在资源包中，但不在 `MouseOption.showMenu` 的文件树菜单中，因此没有把它当作文件树必需项。未在 `openFile` 链上发现自动上传编辑内容的证据，不把“打开”解释为远端自动保存。

## 适配范围

WorkNode 覆盖普通设备文件树、受限父目录导航、新版调试应用沙箱、只读媒体服务、相册导入和上述右键菜单，统一使用现有 HDC / ADB 服务及环境变量工具发现。旧版 FTP 沙箱、mock location 和其他私有设备权限服务尚未接入。符号链接不自动递归。默认系统应用打开、可选只读内部预览、已有本地目录不合并、有界目录下载是 WorkNode 明确的适配差异，不宣称与 DevEco 全部细节相同。

系统打开是用户后续要求的产品行为，不是从 DevEco 静态代码推断的行为。Windows 默认关联使用 `os.startfile(..., 'open')`，无关联时使用 [SHOpenWithDialog](https://learn.microsoft.com/en-us/windows/win32/api/shlobj_core/nf-shlobj_core-shopenwithdialog) 和 `OAIF_EXEC` 选择应用打开当前文件，不改默认关联配置。启动成功的本地副本留在系统临时目录，避免项目切换或 WorkNode 退出后外部应用失去文件；内部预览关闭时仍清理自己的副本。

### `/data` 权限差异修复

后续补查确认：当前连接设备的普通 shell 为 `uid=2000(shell)`，直接执行 `ls -l -A /data` 返回 `Permission denied`。DevEco 的 `ui/VirtualFileNodeBuilder.java` 定义四组应用 base / database、tmp、hilog、fonts、Docs 和 Photo 已知路径，并逐层构造虚拟父目录。`hdcimpl/OhosDeviceEntry.getFileList` 对非叶虚拟节点跳过真实目录枚举，改为 `getVirtualChildren`；应用 base / database 的应用名来自 `bm dump -a`。因此 DevEco 能展开 `/data`，并不能证明其普通 shell 获得了枚举该层所有文件的权限。

WorkNode 已补入这一普通视图的导航机制：只有已知父目录被远端明确拒绝时生成导航入口，仍尝试真实目录读取；超时、断连、取消、本机工具启动失败不会被伪装成导航成功。入口标明“导航入口”，屏蔽新建、删除及整目录下载；上传允许发起并验证实际写入权限，不将“无法枚举”误判成“不能上传”。真实叶子通过普通文件、选定的调试沙箱或媒体服务访问。

这是不同机制：普通视图用虚拟父目录导航；新版应用沙箱在 `NewOhosDeviceEntry` 使用 `shell -b 包名` 与带 `-b` 的文件传输；旧版 `SandboxUtil` 为可调试且有网络权限的应用启动 `bftpd`，经 `ftpget` 访问；`MediaToolFilesUtil` 的相册通过 `mediatool` 查询或复制。WorkNode 使用前三者中的普通导航、新版 `-b` 沙箱和媒体服务，不启动旧版 FTP，不修改设备权限。

真机额外发现 `/data/local/tmp` 近千项时旧实现每文件 `stat` + `od` 超过 25 秒而超时。新实现将选定文件名以 NUL 分隔，批量读取属性后整体编码成十六进制，HDC 文本流仍不会遇到 NUL 截断；属性返回失败或数量不符时明确失败，避免把属性配到错误文件。当前设备读取上限 500 项约 0.55 秒，为这次场景的观察值，不作为通用性能保证。

[只读对照脚本](../../../../scripts/verify_device_file_access.py)、[实际结果](../../../validation/device-assistants/device-file-access.json)保存 HDC 身份、shell 身份、直接枚举结果和导航结果；截图不展开临时目录，不保存其中的私人文件名。`tests/test_device_file_access.py` 覆盖权限分流、导航边界、应用列表校验、批量编码、异常和属性对应关系。

### 账号、应用私有数据与相册

补查 `ohos-hdclib-26.0.0.851.jar`，SHA-256 为 `e1ff67b43ebcccde90167388029c3432b94a0d672578179e85c61e547c9b26bd`；[REA 身份](rea-hdclib-open.json)、[CFR 输出](hdclib-decompiled/)、[指纹清单](manifest.json)均保留。`client/Client.sendSyncShellCommand` 仅构造 `shell ...`，交给 `RemoteCommand`，后者直接连接本机 HDC SocketChannel 并发送设备序列号及命令。文件树工厂、视图切换、普通 / 沙箱 / 媒体调用链上未发现获取账号、token 或登录校验；这不代表 DevEco 其他云功能没有账号流程。

独立 WorkNode HDC 客户端在不读取账号或 token 的条件下，实测可查询 249 个普通应用入口、18 个可调试应用，目标 Flutter 调试应用的 el2/base 返回 6 个私有子目录，Photo 通过 mediatool 返回 16 个目录，Docs 普通通道返回 12 项。普通 `/data/app/el2`、`/storage/media/100` 父目录仍不能直接枚举。需要选择对应通道，不能从“能显示入口”推出“全盘文件可读”。详见[真机结果](../../../validation/device-assistants/device-file-channels.json)。

实现处理了两个实测协议差异：HDC `-b` 必须位于宿主 `shell` / `file send` / `file recv` 后，不能塞进原有普通 shell 字符串；沙箱解析会消耗一层引号，所以实际 argv 先编码为 ASCII base64，在选定应用工作目录内解析，所有设备路径均映射为 `./...`，避免误用设备全局绝对路径。已排队 worker 捕获原后端实例，切换应用后不会把旧命令发给新应用。

调试挂载允许 HDC 文件发送，但拒绝普通 `mv` 重命名。沙箱上传因此用与 DevEco 一致的 `file send -b` 直传，默认先独占创建新名称，覆盖要明确确认，发送后验证大小。它不具有普通目录临时文件重命名的原子替换语义，中断可能留下部分目标。沙箱上级节点按 `SandboxDirectoryEntry` 提供 el1/base、bundle、database 和 el2/base、cloud、database 导航。

### 未运行调试应用的沙箱初始化

后续用户报出 `[Fail][E003001] Invalid bundle name: com.hxa.flutter.flutter_live_motion`。真机确认该应用仍列于 `bm dump -g`，`bm dump -n` 中 debug 为 true、入口为 `entry / EntryAbility`，进程未运行；执行 `aa start -a EntryAbility -b 包名 -m entry` 后，同一包名的 el2/base 立即返回 6 个目录。[逐步诊断记录](../../../validation/device-assistants/sandbox-start-diagnostic.json)保存前后事实，不将手动分步诊断写成生产自动冷启动验证。

原反编译结果中已有对应机制：`OhosDeviceEntry.getSandboxDirectory` 展开应用入口时调用 `checkAppStatus`；`NewOhosDeviceEntry.checkAppStatus` 遇到旧版 E003001 文案后读取包信息，通过 `SandboxUtil.getMainAbilityName` 选择 entry 模块并启动主 Ability。该静态调用链沿用上述 JAR 指纹和 CFR 输出。WorkNode 原先只选取 debug 应用，遗漏了初始化步骤；现同时识别旧文案与本机新版 `Invalid bundle name`。

恢复入口在 `SandboxFileService`：只有与当前包名对应的 HDC 执行前拒绝才进入恢复锁；锁内先探测，应用仍不可用时核对包信息并启动，有限等待挂载后重试原请求一次。shell 和传输均保留类型化的拒绝状态；缺失标记但无明确协议拒绝、超时、断连、取消及命令自身失败不触发恢复。`tests/test_sandbox_lifecycle.py` 覆盖完整协议替身调用链及这些边界。[生产通道复查](../../../validation/device-assistants/sandbox-lifecycle-verification.json)只读取目录数量；该次应用已运行，不宣称再次观察到真实冷启动。

相册读取视图严格限定于 `Photo` 媒体路径，列表和所选资产复制使用 `mediatool ls -l` / `recv`；该视图只读，保存前复制到本次 UUID 临时目录，之后清理，产品读取通道不调用 `mediatool delete`。本机媒体服务列表的换行文件名不可无损表示，格式不完整时报错。个人媒体资产下载未做真机采集；生成测试图片的导入和媒体服务下载已补充真机验证，测试清理仅删除本次 UUID 名称对应的资产。应用沙箱的真实读写回环只操作本次 UUID 测试目录并已清理。

### 相册导入挂载的上传修复

用户实际错误路径为 `/mnt/data/100/media_fuse/Photo/.worknode-upload-*`。沿用上述同一 JAR 和 CFR 输出补查：`FileUploadOption.uploadOption` 将本地文件和目标目录直接交给 `device.sendFile`，当目标为 `/mnt/data/100/media_fuse/Photo` 时执行整层刷新；`OhosDeviceEntry.sendFile` 和 `NewOhosDeviceEntry.sendFile` 在普通设备模式均直接发送原文件名，未创建临时文件或调用 `mv`。这是静态调用链证据，未执行 DevEco UI。

独立 HDC 真机观察确认，该挂载会将原文件名导入媒体库；`mediatool query <原文件名> -p` 返回 `/storage/cloud/100/files/Photo/.../IMG_*.png`，不能直接把该路径前缀改成 FUSE 前缀。可读取的 FUSE 别名是入口加原文件名；相册读取通道则使用 `/storage/media/100/local/files/Photo/.../IMG_*.png`。同名文件再次直传会更新现有资产，因此 WorkNode 发送前查询同名项，默认拒绝，确认后直传覆盖；同名资产多于一个时停止，要求改名。导入不提供原子替换或跨客户端竞争时的独占创建保证。

另一个观察是 HDC 对无效目标返回宿主状态 0，但输出 `[Fail]Error opening file: ...`。传输服务现显式检查失败行和 `FileTransfer finish` 摘要，避免把失败发送继续交给 `mv`。`mediatool recv` 的无扩展名目标会被创建成目录，而带 `.png` 的目标写为文件；媒体下载因此保留目标扩展名。

生产代码通道完成生成 PNG 的导入、HDC 读回、媒体服务读回、拒绝未确认覆盖及明确覆盖后字节比对；测试后删除该 UUID 资产。复现：[验证脚本](../../../../scripts/verify_media_import.py)，[最终结果](../../../validation/device-assistants/media-import-verification.json)。中间诊断记录 `media-import-*-probe.json` 保留路径差异和最初失败，各测试资产均已清理；不将这些诊断步骤表述为产品通道成功。

界面使用生成夹具验证：[沙箱浅色](../../../validation/device-assistants/device-file-sandbox-light.png)、[沙箱深色](../../../validation/device-assistants/device-file-sandbox-dark.png)、[媒体浅色](../../../validation/device-assistants/device-file-media-light.png)、[媒体深色](../../../validation/device-assistants/device-file-media-dark.png)。复现入口：[通道验证](../../../../scripts/verify_device_file_channels.py)、[原生 UI 验证](../../../../scripts/verify_device_file_channels_ui.py)。

代码入口：`ui/components/device_files_panel.py`；树节点协调、操作菜单、本机收藏、预览分别独立成模块；传输在 `core/devices/files.py`，后台任务与取消沿用投屏页生命周期。

## 验证

`tests/test_device_file_tree.py` 使用排队 worker 与原生 Qt，验证按层读取、收起复用、同步保留选择、加载失败重试、已移除节点和跨设备 / 项目回调丢弃、菜单结构、目标目录、覆盖确认、多选部分失败、收藏文件定位、临时预览清理和目录下载边界。未实例化 WebEngine。

运行 `scripts/verify_device_file_tree.py --serial 10.20.199.131:33449`，在连接的 Harmony 真机唯一 UUID 临时目录验证多层目录、权限、中文 / 空格 / 引号文件名、创建空文件、拒绝覆盖、上传、拉取内容相等、整目录与空目录保存、删除测试文件，最后删除本次目录。没有启动或接管投屏 / uitest 会话。Android 无连接硬件，尚未进行真机文件联调。

界面图是生成设备及目录样例，展示应用原生组件，不是真机截图：[浅色树](../../../validation/device-assistants/device-file-tree-light.png)、[深色树](../../../validation/device-assistants/device-file-tree-dark.png)、[浅色菜单](../../../validation/device-assistants/device-file-menu-light.png)、[深色菜单](../../../validation/device-assistants/device-file-menu-dark.png)。验证详情见[结构化结果](../../../validation/device-assistants/device-file-tree-verification.json)。
