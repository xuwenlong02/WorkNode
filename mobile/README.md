# WorkNode 手机协作

Android 客户端：通过左侧菜单单选任务，在任务正文中添加围栏插件，实时同步 Windows 上的 `.worknode/schedule.md`。正文使用 Windows 同一套渲染器；AI 和围栏执行均在 Windows 完成。手机可配置 AI、查看输出日志和最终结论。手机和电脑之间经过中转服务，不在同一个网络也能用。

中转服务（`relay-service/`，独立仓库）只部署在服务器上，说明见 [中转服务 README](../relay-service/README.md)。电脑上不需要单独运行任何中转程序。手机只填写电脑端显示的完整中继服务 URL，不填写服务 key。

## 使用

1. **服务器**：部署中转服务，在管理页「创建服务」，得到服务器地址、端口和 key。
2. **电脑**：首次打开 WorkNode 的「视图 → 手机协作」，填服务器地址、端口、key，勾选要共享的项目，点「连接」。状态栏显示「已连接中转」后手机才能访问。以后启动 WorkNode 会自动恢复连接，无需打开手机协作窗口；断网时沿用现有重试机制。正常退出软件保留连接意图，手动点「断开」后下次启动保持断开，再次点「连接」才恢复自动连接。关闭手机协作窗口保持连接。
3. **手机**：填电脑端显示的完整「手机连接地址」（例如 `https://relay.example.com:8443`），点「下一步」。手机不填写服务 key。
4. **申请账号**：点「申请账号」，填账号、密码和备注后提交。电脑端「手机协作」的「账号申请」页里点「同意」。
5. **登录**：用刚才的账号和密码登录。进入项目后，从左侧菜单选择一个任务，查看渲染正文或切到「源码」编辑。点「AI 协助」填写要求并提交，在电脑端「手机协作」里确认后运行。每条批准的 AI 协助任务使用独立会话。

任务正文前台每秒检查一次 Windows 文件变更，编辑停顿 650 毫秒后自动保存，也可手动保存。项目概览和 AI 输出每 3 秒刷新。手机断开不停止电脑上的运行。更新手机后也需要重启运行新版代码的 Windows WorkNode，才能使用正文同步接口。

## AI 协助、任务树和输出

- 点左上角菜单或从左侧滑入，打开三级任务树；与电脑端一样，一次只选择一个任务。选择项目根节点时显示整份文档，选择任务时显示该任务及其子任务正文。切换前先保存当前编辑。
- 在任务页点「添加围栏插件」，插入桌面端同源模板到正文光标位置或正文末尾，随后直接写回 Windows 的 `schedule.md`。模板不放在 AI 协助输入框里。手机提供源码和渲染两种视图，任务列表、流水线、代码等复用 Windows 渲染。
- 手机修改与 Windows 修改发生冲突时，保留手机草稿并提示比较、复制或重新加载，拒绝用旧版本覆盖电脑端内容。保存采用文件版本校验，并保留其他任务正文、原有换行和 UTF-8 BOM。
- 左侧菜单底部固定「AI 配置」，可选择 AI 服务与模型，调整推理强度、扩展思考和代码分析。选项按服务能力显示；模型列表复用电脑端的服务目录，也可手动填写模型编号。加载失败时仍可使用项目默认模型。
- 点「用于本次任务」后，选择会随任务一同提交，电脑端可审阅并按所选配置运行。点「保存为项目默认（电脑确认）」可单独提交配置请求，无需填写 AI 任务；电脑端确认后写入对应服务的项目配置，保留其他服务、规格和认证设置。认证和网关信息继续由电脑端已有配置提供。
- AI 协助仅接收当前选中的一个任务及输入要求。电脑端确认前可审阅要求和任务上下文。上下文在首次提交时固定；任务内容已变更时要求刷新重选，网络重试沿用同一任务编号，不重复创建 AI 任务。
- 正文中的任务状态和追问直接通过 Windows 原有接口写回文档；点击围栏执行按钮产生待电脑确认的执行请求，批准后调用 Windows 原有执行入口。手机不执行命令。
- 在右上角「执行记录」点一条请求，分别查看「运行日志」和「最终结论」。二者复用 Windows AI 输出面板的 Markdown、代码高亮、表格、运行分组、思考与分析折叠区以及工具输出卡片。运行时每 3 秒同步，可点右上角刷新或复制文本；更新正文保留折叠和滚动位置，在底部时跟随新输出，翻阅历史时暂停跟随。暂时离线时保留上次输出，登录失效或项目停止共享后不再展示。
- 右上角「AI 日志与结论」可查看电脑端发起的最近会话，直接读取项目已有的 AI 日志与对应会话的结论记录，也会每 3 秒刷新。
- 每个账号只看自己的手机任务输出。文档上限 4 MB；AI 协助输入要求最多 4000 字，所选上下文最多 64000 字；日志保留最近 64000 字、结论保留前 32000 字，截断会在页面注明。提交记录与输出保存在当前电脑连接的内存收件箱，重新开启连接后清空。

共享项目的通用 AI 输出对已批准的账号可见，项目结论记录显示最近 32000 字。它们复用电脑端磁盘日志，重连仍可查看。

任务解析复用 `core/project/schedule_parser.py`，围栏模板复用 `core/md_plugins/templates.py`，渲染复用 `ui/widgets/markdown_preview.py` 的 HTML、样式和插件。Windows GUI 线程适配在 `ui/companion_documents.py`，文件版本与保存逻辑在 `core/companion/documents.py`。

抽屉复用 [Flutter Material Drawer](https://github.com/flutter/flutter/tree/master/packages/flutter/lib/src/material)，手机预览采用官方 [webview_flutter 4.8.0](https://github.com/flutter/packages/tree/webview_flutter-v4.8.0/packages/webview_flutter/webview_flutter)（均为 BSD-3-Clause；支持本项目 Flutter 3.22 / Dart 3.4）。保持 Windows 渲染逻辑，手机只替换宿主通信桥；本地预览资源限制在共享项目和配置的经验目录内。

## 账号与安全

- 账号只存在电脑端（`<数据目录>/.worknode/companion/accounts.json`，密码和登录令牌都只存散列），申请必须由电脑端同意；电脑端可以移除账号，对方的手机随即退出登录。
- 登录状态保留 30 天，存在手机的系统加密存储里；中继服务 URL 和登录账号也会记住。
- 连接全程 HTTPS（手机填写电脑端显示的中继服务 URL），中转不保存手机账号和项目数据。
- 做到基本安全为止：电脑端对登录和申请限速，连续输错密码会暂时锁定；任务、工具权限或规格确认仍在电脑端处理。
- 进度显示的是已完成的顶层计划步骤，不估算单次 AI 运行完成百分比。

## 构建

Android 启动图标与电脑端共用 `assets/logo.png` 的图案。更新图案后，在仓库根目录运行 `.venv/Scripts/python.exe scripts/make_logo.py`，会同时生成桌面图标和 Android 五种密度的 `ic_launcher.png`。

使用 Flutter（Dart 3.4.4 或兼容版本）、Android SDK 和 JDK 17。进入本目录：

```sh
flutter pub get
flutter analyze
flutter test
flutter build apk --debug
```

对外提供安装包时，在仓库根目录运行 `powershell -File scripts/build_mobile.ps1`。脚本构建 APK 后核对包名、实际版本号和构建号，再输出唯一版本文件名及 SHA256，例如 `WorkNode-Companion-0.4.1-build9-debug.apk`。分发带版本号的文件，避免把旧的安装包或同名下载文件当成新版。

手机首页底部显示从 Android 已安装包读取的真实版本，例如 `WorkNode v0.4.1+9`。判断是否更新成功时核对这里或系统应用详情；AI 协助、任务树和日志结论入口在登录后的项目详情里。

电脑端回归（在主仓根目录）：

```sh
.venv/Scripts/python.exe -m unittest tests.test_companion_documents tests.test_mobile_companion tests.test_mobile_companion_ui tests.test_companion_relay tests.test_run_tracker
```

`tests.test_companion_relay` 让 WorkNode 自己的连接器对接真实的中转网关，需要 `relay-service/` 在主仓目录里，不在时自动跳过。

## 设计参考

[Kelivo](https://github.com/Chevey339/kelivo) 提供了轻量列表、状态快照和按阶段展示进度的参考。本应用没有复制其 AGPL 源码；Android 端、电脑端接口和中转协议均独立实现。手机不接触模型密钥；已批准账号可以同步共享项目文档并提交执行请求，不能从手机批准或直接执行命令。
