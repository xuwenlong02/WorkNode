# 可选 MCP 插件包

每个插件是一个可独立复制、压缩和移除的目录，直接放在这里。无需 pip 安装，也无需修改宿主 UI。
应用启动、重新打开 AI 配置或更新 AI 协助上下文时重新发现包；移除包后不再显示该插件，原配置和历史保留。
关闭扩展阻止新任务使用它，正在运行的任务需结束或停止后再移除文件。

```text
external/mcp/
  deveco/
    manifest.json
    README.md
    worknode_deveco/
      __init__.py
      tools.py
      provider/
```

清单提供 `id`、`version`、`host_api: 1`、`python_package`、`label`、`description`、`features`。
`capabilities` 声明独立开关，`settings` 声明布尔配置或目录选择控件；这些内容决定插件在界面上的显示。
`tools` 指向工厂函数 `包名.模块:函数`，接收 `(config, settings, emit)`，返回宿主支持的 MCP server 配置。
可选 `provider` 声明独立 AI 后端，`environment_resolver` 返回工具的路径、来源或缺失原因。
宿主发现清单时不执行插件代码；未启用的工具和后端不会启动进程。
清单不兼容或损坏的包会跳过，避免影响其他插件和应用启动。

以 [DevEco 清单](deveco/manifest.json) 为完整示例。环境变量 `WORKNODE_MCP_EXTENSIONS_DIR` 可为测试或独立宿主指定其他插件目录。

生成分发包：

```powershell
.venv\Scripts\python.exe scripts/package_mcp_extension.py deveco
```

将生成的 zip 解压到目标 WorkNode 的 `external/mcp`，确保结构是 `external/mcp/deveco/manifest.json`，再重新打开配置。
第三方 CLI、SDK 和 Node.js 由系统环境定位，不随适配包重复打包。
