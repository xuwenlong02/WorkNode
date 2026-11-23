# MCP 通用接口测试验证

入口及用例格式见[MCP 通用接口测试](../../MCP通用接口测试.md)。新增实现未调用模型，也没有执行用户配置的外部业务服务。

## 实际协议与界面

真实本地 stdio 测试服务公开 8 个接口，涵盖 tool、resource、template、prompt。发现后实际执行 5 个调用，包含结构化结果断言和预期错误断言，全部通过；[运行记录](runtime.json)、[Markdown 报告](report.md)。HTTP 和 SSE 由单元集成测试启动独立的本地服务并实际发现、调用，结束后回收本次进程。

内建鸿蒙资料 MCP 使用真实进程内协议会话，自动展开 describe/call 之后的 3 个工具并实际调用 list_sources；内建交互工具通过真实 AskUserBridge 接收测试答复，没有登记真实待确认卡片。工具调用的参数缺失、isError、输出 Schema 错误、断言错误、超时、取消、拒绝规则均有验证；取消后保留连接并再次调用通过。

界面：[明色](light.png)、[深色](dark.png)。使用真实 QWidget 参数表单、接口目录与按钮，报告数据来自上述真实协议调用。预览使用 QTextBrowser 替身进行布局检查；生产界面复用 MarkdownPreview。本轮未实例化 WebEngine，也没有把原生预览替身当成 WebEngine 端到端验证。

使用说明：[接口说明明色](usage-light.png)、[接口说明深色](usage-dark.png)、[鸿蒙资料 MCP 指引明色](usage-harmony-docs-light.png)、[鸿蒙资料 MCP 指引深色](usage-harmony-docs-dark.png)。说明使用原生 QTextBrowser，读取与 AI 共用的生效指引及实时接口定义；未连接时也可查看内建使用指引。此次说明改动的 23 项 MCP 协议与界面测试通过，覆盖默认提示词、未保存覆写、接口切换、参数保留及运行后报告切换。

## 回归结果

**42 项相关测试通过**，另有现有 AI 配置验证脚本和核心模块依赖检查通过。

| 入口 | 项数 | 覆盖 |
| --- | ---: | --- |
| tests/test_mcp_testing.py | 12 | stdio/HTTP/SSE 真实连接、四类接口、内建网关、交互答复、分页、Schema、断言、凭证隐藏、原子保存、取消、拒绝规则和关闭 |
| tests/test_mcp_testing_ui.py | 6 | 动态表单和 JSON、批量请求、Markdown 渲染接线、用例保存、坏文件保护、迟到事件、窗口清理、服务归属、AI 配置草稿入口 |
| tests/test_harmony_docs_ui.py | 1 | 既有 MCP 开关、提示词和父项目字段往返 |
| tests/test_harmony_docs.py | 17 | 既有鸿蒙资料服务、MCP 网关及权限回归 |
| scripts/scripts_verify_external_mcp.py | 3 | 既有外部 MCP 导入、配置保存及 SDK 传输转换 |
| scripts/scripts_verify_lazy_context.py | 3 | 既有按需工具公开与上下文规则 |

```powershell
.venv/Scripts/python.exe -X utf8 -m unittest tests.test_mcp_testing tests.test_mcp_testing_ui tests.test_harmony_docs_ui tests.test_harmony_docs
.venv/Scripts/python.exe -X utf8 scripts/scripts_verify_external_mcp.py
.venv/Scripts/python.exe -X utf8 scripts/scripts_verify_lazy_context.py
.venv/Scripts/python.exe -X utf8 scripts/scripts_verify_ai_config_dialog.py
.venv/Scripts/python.exe -X utf8 scripts/scripts_verify_core_structure.py
.venv/Scripts/python.exe -X utf8 scripts/verify_mcp_testing_ui.py
```

认证使用服务已有的 headers/env 配置；未连接需要 OAuth 的外部服务验证。需要模型 sampling、服务端任务扩展或额外业务前置条件的接口，应按实际响应和业务断言判断，不把接口发现或协议成功当成这些能力已通过。
