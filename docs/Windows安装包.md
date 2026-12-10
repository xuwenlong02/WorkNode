# Windows 安装包

WorkNode 提供 Windows 10/11 x64 在线安装包。程序源码和离线界面资源随包提供，Python、Qt 和 Python 依赖在安装时下载。目标电脑不需要预装 Python，也不需要 Node.js 来构建界面。

## 生成安装包

在当前开发环境双击仓库根目录的 `Build-WorkNode.cmd`，或运行：

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/build_installer.py
```

输出位于 `dist/WorkNode-Setup-0.1.0-windows-x64.exe`，旁边的 JSON 记录安装包 SHA256、大小、发布标识和构建目录。版本号可指定：

```powershell
.\Build-WorkNode.cmd --version 0.1.1
```

首次构建会下载校验后的 NSIS 编译器和 uv，存入 `.worknode/packaging/downloads`，不全局安装。项目子模块必须已初始化；编辑器前端资源修改后，先在 `ui/flowchart_editor_web` 执行 `npm ci`、`npm run build`。

依赖以 `requirements.txt` 为来源，优先采用当前开发环境已安装的版本，生成包含 SHA256 的 Windows/Python 专用锁定文件。安装时只使用预编译 wheel，避免在目标电脑上要求 C/C++ 编译工具。后续构建复用相同环境的锁定结果；需要重新解析时添加 `--refresh-locks`。

## 独立设备投屏安装包

在“开始工作”顶部点击「设备投屏」，会打开独立进程的悬浮窗口；切换页面或关闭主程序均不关闭它。默认采用紧凑布局，支持取消置顶；点击「更多操作」展开截屏、录屏、设备详情和设备终端。再次点击入口会唤起已有窗口。已有投屏或终端运行时保留原项目归属，不随其他项目切换而转移会话。

源码可直接运行 `python mirror_main.py`，也可使用 `--project "项目目录"` 指定产出目录。投屏组件、配对、输入控制、录屏和设备后端与主程序共用。

双击 `Build-WorkNodeMirror.cmd`，或运行：

```powershell
.\.venv\Scripts\python.exe -X utf8 scripts/build_installer.py --app mirror
```

生成 `dist/WorkNodeMirror-Setup-0.1.0-windows-x64.exe`。它可单独安装到 `%LOCALAPPDATA%\Programs\WorkNodeMirror`，不依赖主程序，也不安装 AI、文档编辑器或知识库依赖；运行依赖来自 `requirements-mirror.txt`，安装时下载。设备工具路径与主程序共用。Android 需要 ADB/scrcpy；HarmonyOS 仍需要本机 DevEco/JDK 和 HDC，可在「更多操作 → 自动发现工具」配置。

设备占用通过操作系统文件锁在各进程间协调。同一设备已有其他 WorkNode 进程、Hypium 或 DevEco 会话时不接管、不终止它；关闭独立窗口只清理该窗口拥有的操作、投屏和录屏，等待录屏保存后退出。

### 独立投屏包的发布自检

独立投屏包只带一部分源码（清单在 `tools/packaging/payload.py`），所以比主程序更容易出现「装得上、起不来」：源码里某个被投屏用到的模块顶层 import 了一个没打包的东西，在开发目录里看不出问题。2026-12-05 出过一次：`config/settings.py` 顶层 import 了 AI 模块，而 AI 模块不在投屏包里，装完一启动就 `ModuleNotFoundError`。

现在有两道检查：

- **构建时**：从入口 `mirror_main.py` 出发把所有 import 走一遍（函数里的 import 也算，用户点到那个功能时就会执行）。项目模块不在发布清单里，或第三方库不在 `requirements-mirror.txt` 的锁定结果里，构建直接失败并列出「缺什么 ← 谁引用的」。写在 `try/except ModuleNotFoundError` 里的可选 import 不算。
- **安装时**：装完依赖后，把入口启动要导入的模块逐个 import 一遍，失败则安装报错，不会留下一个起不来的安装。

给投屏用到的模块加 import 时如果构建报缺项：补清单或 `requirements-mirror.txt`，或者去掉这条依赖。

启动仍然失败时，程序会弹出对话框并写明日志位置：`%LOCALAPPDATA%\WorkNode\.worknode\logs\mirror-launcher.log`（主程序是同目录的 `launcher.log`）。

## 在其他电脑安装

1. 复制并运行生成的 EXE；不需要复制源码、虚拟环境或本机设置。
2. 保留必选的主程序与运行环境。需要向量检索时，再勾选体积较大的“本地知识库 / 向量检索”。
3. 安装程序下载专用 Python 和依赖，完成后检查模块导入和界面资源，创建桌面及开始菜单快捷方式。
4. 启动后配置工作区和自己的 AI 账号。Git、GitCode/AI 服务认证、Node.js/npm、WSL、HDC/ADB、DevEco/Flutter 等外部开发工具仍按所用功能配置。

默认安装目录为 `%LOCALAPPDATA%\Programs\WorkNode`，按当前用户安装，不要求管理员权限。专用 Python 不修改系统 Python 或 PATH。启动器仅为本次进程添加虚拟环境路径。

主程序依赖安装失败时不会创建可用快捷方式；网络恢复后重新运行安装包即可修复。安装日志位于安装目录的 `install-logs`。可直接重试安装运行环境：

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "$env:LOCALAPPDATA\Programs\WorkNode\installer\install-runtime.ps1" -InstallDirectory "$env:LOCALAPPDATA\Programs\WorkNode"
```

依赖默认使用阿里云 HTTPS PyPI 镜像。构建时可通过 `--index-url https://pypi.org/simple/` 更换镜像；安装脚本也支持 `-IndexUrl` 和 `-PythonMirror`。uv 与 Python 默认仍从各自上游发布地址下载，安装电脑需要能访问这些地址。下载失败会停止安装，不跳过校验或伪报成功。

## 配置、升级与卸载

安装版的应用配置、全局 MCP、预定义工作流、技能草稿、缓存和日志保存在 `%LOCALAPPDATA%\WorkNode`，与安装文件分离；项目文件及项目自己的 `.worknode` 保持在项目目录中。开发版未设置 `WORKNODE_DATA_DIR` 时，继续使用仓库原有路径。

升级前先关闭 WorkNode，再运行新安装包，选择原安装目录。升级与修复不会复制打包电脑的 `settings.json`、项目列表、会话、账号、个人技能库或证书私钥。`externals` 仅打包随应用提供的 `plugins/file-editors` 与 `mcp`，其余个人目录不进入发布包。自建技能和 lesson 可在新电脑设置中选择相应目录；插件包与 MCP 包也可在全局设置中选择其他目录。

卸载会校验安装目录标记，仅删除程序及专用运行环境；用户配置和项目保留。未提供代码签名证书时，生成的安装包为未签名版本。

## 构建实现

- 安装器：[NSIS](https://nsis.sourceforge.io/)，使用上游编译器和标准安装向导。
- Python 与依赖：[uv](https://docs.astral.sh/uv/guides/install-python/)，在应用目录创建专用环境。
- 构建入口：`scripts/build_installer.py`；发布清单和版本：`tools/packaging/release.json`。
- 发布目录采用白名单收集；构建工具、安装依赖均进行 SHA256 校验；用户数据路径由 `config/runtime_paths.py` 管理。
- 独立投屏包的发布自检：`tools/packaging/payload.py` 的 `unshipped_dependencies`（纯静态，构建时调用），安装时的导入检查在 `tools/packaging/check_runtime.py`。
