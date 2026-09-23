# 外部 MCP 接入

在当前项目「AI 配置 → MCP → 用户自定义 MCP 服务器」点击「导入 JSON」，粘贴广场提供的 `servers` 或 `mcpServers` 对象。导入不会启动服务，同名服务会提示冲突，不覆盖已有配置。

memory 示例：

```json
{"servers":{"memory":{"command":"npx","args":["-y","@modelcontextprotocol/server-memory"]}}}
```

支持 stdio（command、args、env）、http / sse（url、headers）。args 使用 JSON 字符串数组，headers 使用 JSON 对象。env 支持 JSON 对象或原有 K=V;K2=V2 格式，含分号的值请用 JSON。command 仅填写可执行文件，参数分别填写到 args。

选择服务后点击「测试连接」会在后台实际启动/连接服务，进行 initialize 和 tools/list，然后关闭测试连接，不调用业务工具。首次 npx 可能下载包，需要本机 Node.js/npm 可用。测试成功后点击「应用」保存到当前项目 `.worknode/settings.yaml`，下一次 AI 调用加载服务。sdk 是内建进程内类型，不能用来填写远程 URL。

验证记录：memory 实际 stdio 握手取得 9 个工具，未调用写入工具。脚本 `scripts/scripts_verify_external_mcp.py` 验证 JSON 导入、UI、持久化和 SDK 字典转换，以及 headers/env/args 往返与非法配置拒绝。远程 http/sse 尚未连接真实外部服务验证。
