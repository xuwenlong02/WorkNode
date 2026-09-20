# ai-module

基于 [Claude Agent SDK](https://docs.claude.com/en/api/agent-sdk/overview) 的 AI 调用库。
独立、无宿主依赖，可在任意 Python 项目中复用。

## 结构

| 模块 | 职责 |
|------|------|
| `client.py` | `run_claude` / `stop_claude` / `is_claude_running` 入口，线程 + asyncio 驱动 SDK |
| `config.py` | `ClaudeConfig` 数据类（一次调用全部可选项） |
| `options_builder.py` | `ClaudeAgentOptions` 构建（会话 resume、auth env 注入等） |
| `message_handler.py` | SDK 流消息 → `on_output(text, subtype)` 回调 |
| `skills.py` | **技能扩展**：提示词模板注册表（`{{变量}}` 渲染，按名注入） |
| `actions.py` | **动作扩展**：宿主 Python 函数 → 进程内 MCP 工具（`mcp__ai_actions__*`） |
| `ask_user_tool.py` | AskUserQuestion MCP 工具（AI 反向提问 UI） |
| `permission_tool.py` | can_use_tool 权限桥（白名单外工具 → UI 批准） |
| `task_queue.py` | Task* 工具事件 → 任务列表快照回调 |
| `mcp/` | **进程内 MCP 工具包**：`hypium_tool`（鸿蒙设备 UI 自动化）→ `mcp__hypium__*` |

## 安装

```bash
pip install -e path/to/ai-module
```

依赖：`claude-agent-sdk`，本机需有 `claude` CLI。

## 快速开始

```python
import ai_module

ai_module.run_claude(
    "总结这个项目的结构",
    ai_module.ClaudeConfig(cwd="/path/to/project"),
    on_output=lambda text, subtype: print(f"[{subtype}] {text}"),
)
```

## 技能扩展（skills）

```python
from ai_module import get_skill_registry

reg = get_skill_registry()
reg.register_file("prompts/review.md")          # 文件名即技能名

ai_module.run_claude(
    "帮我评审这段代码",
    ai_module.ClaudeConfig(
        cwd=".",
        skills=["review"],                       # 注入到 prompt 前部
        skill_variables={"lang": "python"},      # 渲染 {{lang}}
    ),
    on_output=lambda t, s: print(t, end=""),
)
```

## 动作扩展（actions）

```python
from ai_module import get_action_registry

reg = get_action_registry()

@reg.register("query_kline", description="查询股票日K线")
def query_kline(code: str, days: int = 60) -> dict:
    return {"code": code, "days": days}

# ClaudeConfig.enable_actions 默认开：注册表非空即自动挂载为 MCP 工具，
# agent 以 mcp__ai_actions__query_kline 调用
```

同步动作自动放线程池执行（不阻塞 SDK 事件循环），单个动作超时 300s，
失败以 JSON 文本回传（agent 可自行调整重试），不中断整轮。

## 进程内 MCP 包（mcp/）

自定义工具集约放 `mcp/` 下，每个子包是一个进程内 MCP 服务器（经
`claude_agent_sdk.create_sdk_mcp_server` 发布，agent 以 `mcp__<server>__<tool>`
调用），与外部 FastMCP/stdio 服务器解耦。

### hypium_tool（鸿蒙设备 UI 自动化 → `mcp__hypium__*`）

把 SKILL 的设备操作封装成原语工具（连接/启应用/等控件/点按输入/滑动/截图/
断言/诊断），**不直接写测试用例**——SKILL 的「防瞎跑 / safe_wait / 失败即停 /
finally 释放」写死在 `safe_ops.py` 与 `driver_manager.py` 内部，agent 只管
调用工具、拼测试流程。14 个工具：

`hypium_connect` / `hypium_prepare` / `hypium_start_app` / `hypium_wait` /
`hypium_touch` / `hypium_input` / `hypium_swipe` / `hypium_select` /
`hypium_screenshot` / `hypium_system_dialog_screenshot` / `hypium_assert_exist` /
`hypium_diagnose` / `hypium_lock_state` / `hypium_disconnect`

- `ClaudeConfig.enable_hypium` 默认开；`build_hypium_mcp_server()` 在宿主机
  没装 hypium / 缺 hdc 时返回 `None`（不注册），全套模块**惰性 import hypium**，
  无 hypium 也安全 import。
- 工具运行在 `asyncio.to_thread` worker 线程（设备操作阻塞，不卡 SDK 事件循环），
  单工具超时 180s；`DriverManager` 用 `threading.RLock` 串行化跨 run 设备操作。
- `by_builder.py`：命名参数 → hypium 位置传参 `By`（`BY.text(txt, mp)`），
  落实 SKILL 陷阱 —— 禁 `key=value`、REGEXP 不收（只 EQUALS/CONTAINS/STARTS_WITH/
  ENDS_WITH）。
