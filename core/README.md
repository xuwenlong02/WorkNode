# Core 模块边界

`core` 根目录不放具体业务实现。上层通过下列模块的明确入口调用；底层不得反向导入 `ui`。

| 目录 | 职责 |
|---|---|
| `bridge` | 上层交互桥：终端通信、提问/权限请求投递、跨线程答复、运行实例路由与取消 |
| `markdown` | 通用 Markdown 语法原语，如嵌套围栏扫描；不依赖插件、AI 或界面 |
| `md_plugins` | 插件注册、解析、渲染、任务编辑、流程语法与布局；不负责 AI 调用 |
| `ai_module` | AI 配置、调用、会话/输出/用量存储、技能、任务提示词与完成回执、MCP 适配 |
| `project` | 项目生命周期、工作计划解析、项目统计聚合 |
| `integrations` | 外部服务 API 适配，目前为 GitCode |
| `testing` | 自动化测试证据及场景复现的数据约定 |
| `context_mirror` | 上下文清单、代码结构与影响分析 |
| `knowledge_base` | 知识库扫描、检索及上下文提供 |

## 依赖约定

- `bridge` 通过回调传递数据，不创建业务界面。MCP schema 和 SDK 工具注册留在 `ai_module`，桥只负责请求生命周期。权限桥适配 SDK 的权限结果类型。
- 任务/流程语法属于 `md_plugins`；任务筛选和 AI 提示词格式属于 `ai_module/task_prompt.py`。插件不得反向依赖 AI 模块。
- 任务状态回填的快照校验属于 `md_plugins/tasklist_edit.py`；AI 完成回执属于 `ai_module/task_completion.py`。持久化和界面刷新由宿主协调。
- `project/schedule_parser.py` 只依赖通用围栏扫描，不借用任务插件的私有扫描器。
- `ai_module` 的公开调用入口惰性加载。读取配置、输出或用量不应顺带初始化 SDK 客户端。
- 新增代码按所属领域放置，不新增根目录兼容转发文件。当前仓库内的导入、动态 mock 路径和源码定位测试均使用新路径。

常用入口示例：`core.bridge.ask_user.AskUserBridge`、`core.ai_module.ai_config.load_config`、`core.md_plugins.task_list.parse_tasklist_fences`、`core.project.schedule_parser.parse_schedule`。

运行 `scripts/scripts_verify_core_structure.py` 检查以上依赖边界和关键导入行为。
