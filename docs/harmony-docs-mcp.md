# 鸿蒙接口与资料 MCP

WorkNode 的 **AI 配置 → MCP → 鸿蒙接口与资料（harmony_docs）** 已接入独立的只读资料服务。默认启用，下次 AI 调用生效；关闭后不挂载。它不调用模型，不建立新的 AI 工作流，不执行编译、安装或设备操作。

能查询两类来源：

| 来源 | 查询方式与返回内容 | 边界 |
| --- | --- | --- |
| 本地 HarmonyOS/OpenHarmony ETS SDK | 搜索实际 `.d.ts/.d.ets` 声明，返回 SDK/API/平台版本、文件、行号、SHA256 和可分页读取 URI | 字面匹配；声明不等于设备运行支持，也不包含 SDK 内部实现 |
| OpenHarmony 官方 docs 仓库 | 按需读取官方中文应用开发/API 目录与一层子目录，按标题/路径匹配；分页读取实际 Markdown 正文 | 非全文或语义检索；master 内容不保证与本地 SDK 同版，不代替 HarmonyOS 专有 Kit |
| 华为开发者文档网页 | 可读取已知的 `developer.huawei.com/consumer/cn|en/doc/...` 正文 | 只返回 SPA 外壳时明确报“未取得正文”，不编造文章内容 |

本地接口查询无需账号、网络或启动 DevEco Studio。官方目录检索和正文读取只在调用时联网，查询文字在主机内匹配目录，不发送给第三方搜索服务。

## 在 AI 中使用

宿主沿用现有按需网关，仅公开 `mcp__harmony_docs__describe` 与 `mcp__harmony_docs__call`。先查询具体工具定义，再执行；首次未经 describe 的 call 只返回定义，不执行。显式禁止 `mcp__harmony_docs__read` 等原工具名称仍会在网关内生效，不会因使用 call 绕过。

1. `list_sources`：列出实际发现的 SDK 来源、版本和资料能力边界。
2. `search`：`query` 为接口/模块/关键词；`source` 为 `sdk`（默认）、`official` 或 `all`，可用 `sdk_id` 选择已发现的版本。每次最多 12 条结果。
3. `read`：读取结果的 `uri`，传 `start_line` 与 `line_count`；每次最多 160 行、24,000 字符，返回行号和下一页位置。

例如，先查询本地 `createHttp` 声明，再读返回行附近的注释和签名；要查开发说明可用 `source=official, query=http`，随后读取返回的官方 Markdown URI。自然语言长问题可能没有字面匹配结果，应改用模块名、接口名或资料标题关键词；工具不会把无结果改写成模型生成答案。

返回版本应作为证据一起引用。特别核对 `@since`、`@syscap`、权限、设备类型与 system API 标记；遇到本地 SDK 和网上文档差异，优先说明差异，不以 OpenHarmony master 推断 HarmonyOS 专有 API 一定存在。

## SDK 发现与路径

服务复用 WorkNode 通用 DevEco 安装发现与设备管理中的 DevEco 目录配置，也读取：

- 项目 AI 环境变量及进程环境中的 `DEVECO_SDK_HOME`、`HARMONY_SDK_HOME`、`OHOS_SDK_HOME`。
- `DEVECO_HOME`、`DEVECO_STUDIO_HOME`、`HOS_CLT_PATH` 下的 `sdk`。
- 当前项目、`ohos/`、`harmony/` 的 `local.properties` 中 `hwsdk.dir` 或 `sdk.dir`。

可指向 SDK 根、版本目录、`openharmony/ets` 或 `hms/ets`；需要真实 SDK 包元数据。仅索引 `api/`、`kits/`、`component/` 的声明文件。服务不全盘搜索，不读取项目源码，也不读取账号、证书或签名缓存。

同机安装多个 SDK 时用 `list_sources` 返回的来源 ID 消歧。本地索引在服务内按需建立，最多 5,000 文件/64 MiB；上限或读取失败会说明覆盖不完整。SDK 文件变化后重查会更新内容，已发现 SDK 内的声明文件集合每 60 秒刷新一次；新增 SDK 安装由下一次 AI 调用重新发现。开关、提示词覆写和 SDK 环境设置均按项目持久化。

## 独立 stdio MCP

该模块也能由其他支持 MCP 的客户端单独启动。在仓库根目录执行：

```powershell
.\.venv\Scripts\python.exe -X utf8 -m core.ai_module.mcp.harmony_docs
```

这是 stdio 服务，等待 MCP 客户端握手，不是交互式命令行。外部客户端配置示例：

```json
{
  "mcpServers": {
    "harmony_docs": {
      "command": "E:\\WorkBuddy\\.venv\\Scripts\\python.exe",
      "args": ["-X", "utf8", "-m", "core.ai_module.mcp.harmony_docs"],
      "cwd": "E:\\WorkBuddy",
      "env": {
        "DEVECO_SDK_HOME": "D:\\ProgramData\\DevEco Studio\\sdk",
        "WORKNODE_PROJECT_DIR": "E:\\second\\your-project"
      }
    }
  }
}
```

示例路径按实际安装修改。独立服务公开 `list_sources/search/read` 原工具定义；外部客户端自行执行其工具权限规则。WorkNode 内建配置使用现有 lazy 网关，无需在自定义服务器表重复添加。

## 与 CodeGenie 反编译结果的关系

CodeGenie 的查询入口确实存在 `PreXiaoYiBigSearchTool` / `XiaoYiBigSearchTool` / `RagTool`。其中 `XiaoYiRagToolService.buildRequest` 向发行包配置的检索地址 POST `{"question": ...}`，并添加 `TokenManager` 提供的 `Authorization` 和 `Chat-Id`。这是有账号状态的私有服务调用，不是可直接匿名复用的官方搜索 API。

本实现提取了“按需检索 → 返回可引用资料 → 分页读取”的独立能力，使用真实本地 SDK 与公开官方文档，不复制 DevEco 登录票据，不假装已经接通 CodeGenie 云语义检索。该补充调查和在线验证记录在 [harmony-docs-source](research/ide-worknode-tools/ai-assistants/harmony-docs-source/)。此前的历史研究报告仍保持当时的静态调查事实。

## 验证与限制

离线用例覆盖 SDK 版本探测、搜索后读取、声明变化、无 SDK、路径越界/符号链接、分页/大小上限、URL/重定向限制、离线错误、lazy 发现与执行、deny 规则、配置保存复开。

```powershell
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -p 'test_harmony_docs*.py' -v
.\.venv\Scripts\python.exe -X utf8 scripts/scripts_verify_harmony_docs.py --online
```

smoke 脚本实际启动独立 MCP 并握手，搜索安装 SDK，再读取官方目录和 HTTP API 正文。它不调用模型。网络请求只允许 HTTPS 官方文档来源，保留 TLS 校验，不带认证票据；单文档最多 2 MiB，目录累计最多 4 MiB，并设连接与读取时限。失败返回真实错误，不把超时、网页外壳或未命中的标题当成“资料已经查到”。
