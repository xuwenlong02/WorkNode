# 外部 MCP 接入

在当前项目「AI 配置 → MCP」点击「添加 MCP」，粘贴连接信息后选择「识别并填入」，检查名称和参数，再「添加到配置」。支持：

- 远程服务器地址，例如 `https://example.com/mcp`；默认 HTTP，可在表单中改为 SSE。
- 启动命令，例如 `npx -y 包名`、`uvx 包名`，也可直接粘贴 `claude mcp add ... -- ...`。
- npm 全局安装命令，例如 `npm install -g 包名`：读取公开 npm 包声明的可执行程序，分别展示安装命令和启动配置，支持作用域包、具体版本及标签。
- `servers` / `mcpServers` JSON、单个服务配置，支持一次识别多个服务并选择需要添加的项。
- GitHub 项目首页地址：点击「读取项目安装信息」，从项目 README 和 `.mcp.json` 中读取已有连接方案。只读取公开文件，不克隆、构建或执行项目。

也可从剪贴板、JSON 文件导入或手动填写。启动参数每行一项，环境变量和请求头使用名称/值表单，无需手写 JSON 数组。
同名服务会提示冲突，不覆盖现有配置；取消添加不改变服务列表。服务列表支持搜索、编辑、复制配置和删除。

添加只修改配置草稿；「应用更改」后将连接信息保存到 WorkNode 全局 `.worknode/mcp_servers.yaml`，所有项目都能看到。列表中的勾选仅表示在当前项目启用，其他项目默认不勾选；取消勾选不会删除全局连接。编辑连接会影响使用该服务的项目，删除全局服务前会提示确认。
项目 `.worknode/settings.yaml` 用 `selected_mcp_servers` 记录选中的名称，不再重复保存全局连接参数。旧版项目内的连接仍可使用，在 AI 配置中应用更改后纳入全局目录；取消或放弃草稿不会更改全局目录。自动建立子项目也不会顺带启用父项目的外部 MCP。
识别和添加过程不会安装软件或连接 MCP，首次连接时 `npx` / `uvx` 可能下载依赖。
GitHub 页面不是 MCP 服务器地址，不能直接用作远程连接；未找到明确安装方案时会提示粘贴文档中的配置，不根据仓库名称猜测包名。

memory 示例：

```json
{"servers":{"memory":{"command":"npx","args":["-y","@modelcontextprotocol/server-memory"]}}}
```

配置文件格式继续支持 stdio（command、args、env）、http / sse（url、headers）。编辑表单会保留参数中的空字符串、空格、换行和环境变量值里的分号。
command 仅填写可执行文件，参数填写到「启动参数」；远程服务的认证信息填写到「请求头」，例如 `Authorization` → `Bearer ...`。

使用 `npm install -g` 的服务分两步配置。例如：

1. 在添加向导粘贴 `npm install -g context-mode` 并识别；点击「复制命令」，在自己的终端执行。已安装可跳过。
2. 连接方式选择「本地启动（stdio）」，启动程序为 `context-mode`，启动参数为空；添加并应用更改后可进行 MCP 测试。

安装命令只用于安装，不会保存为 MCP 启动命令，也不会由向导执行。包名不一定等于启动程序名，向导以包的 `bin` 声明为准；若有多个可执行程序，请按文档选择 MCP 入口并补充参数。读取 GitHub 项目时，如果文档同时提供全局安装步骤和 MCP 配置，也会为对应方案显示安装命令。
Windows 上如提示找不到启动程序，可填写其 `.cmd` 文件完整路径；npm 默认位置通常为 `C:\Users\用户名\AppData\Roaming\npm\程序名.cmd`，实际以 `npm config get prefix` 输出为准。修改 PATH 后需重启 WorkNode，或直接使用完整路径。私有源、版本范围或其他安装选项请先按项目文档安装，再手动填写启动程序。参考 [npm 可执行程序与 PATH](https://docs.npmjs.com/cli/v11/configuring-npm/folders/#executables)、[bin 声明](https://docs.npmjs.com/cli/v11/configuring-npm/package-json/#bin)。

要测试实际接口，在列表选中 MCP 后点击「MCP测试」。每个窗口固定测试该服务，按服务实时返回的定义生成参数表单，支持工具调用、资源读取、提示词获取、批量验证和结果断言，以 Markdown 渲染报告，并可保存用例重复运行。新增 MCP 或新接口无需开发测试页面。详见[MCP 通用接口测试](MCP通用接口测试.md)。

例如 [context-mode](https://github.com/mksglu/context-mode#install) 的文档提供了 MCP-only 启动方式；读取该项目可填入 `npx -y context-mode`，同时展示项目声明的 Node.js 版本要求。
外部 MCP 不需要逐个补写使用说明。在项目启用服务后，宿主通过 MCP 协议自动发现服务说明（`initialize.instructions`）、工具说明和参数、资源以及提示词定义。Claude 由原生 MCP 客户端接入；ChatGPT/OpenCode 由共用宿主传递服务说明，并公开可搜索、分页的能力目录，读取具体接口时返回完整说明、参数和注解。目录搜索使用完整定义，不会因为摘要截短或接口排在后面而遗漏。更换名称或新增服务无需添加专门规则；项目补充说明仅是可选覆写。
服务没有返回说明时，使用它实际提供的工具定义，不编造额外操作规则。自动发现不会执行业务工具，模型根据任务选择合适的接口，调用仍遵守当前权限。ChatGPT/OpenCode 的宿主接入会输出服务已连接及本轮实际调用次数；“已连接”不表示已调用，0 次会明确标记“本轮未调用”。只统计实际执行的原始接口，不把 describe 查询算作压缩处理。
项目文档里的 hooks 和宿主插件功能仍需另外配置；这里不会自动安装 Claude/Codex 等外部客户端的 hooks，也不把其他 MCP 的输出自动转存给 context-mode。只有实际通过它处理的内容才受益于索引和摘要，不能保证每次对话都会选择该工具。

测试窗口中的「连接并发现接口」会在后台实际启动/连接服务，进行 MCP 握手和接口发现，不自动调用业务工具；完成后可以「断开连接」。未勾选的服务也可手动测试，测试不会替当前项目启用它。首次 npx 可能下载包，需要本机 Node.js/npm 可用。下一次 AI 调用只加载当前项目勾选的服务。sdk 是内建进程内类型，不能用来填写远程 URL。

验证记录：memory 实际 stdio 握手取得 9 个工具，未调用写入工具。脚本 `scripts/scripts_verify_external_mcp.py` 验证 JSON 导入、UI、持久化和 SDK 字典转换，以及 headers/env/args 往返与非法配置拒绝。远程 http/sse 尚未连接真实外部服务验证。
