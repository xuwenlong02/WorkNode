# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## 代码规则
每个文件功能要单一，每个函数功能要单一
高内聚、低耦合

## Project Overview

WorkBuddy is a PyQt6 desktop application that helps manage development workflows, GitCode repositories, PRs, SKILLs, and knowledge bases. It provides reminders, progress tracking, AI assistance (via Claude Agent SDK), embedded terminals, and output management for error-prone multi-step processes.

## Tech Stack

- **Python 3.14** on Windows 10
- **PyQt6** + **QWebEngineView** for the desktop UI and Markdown rendering
- **claude-agent-sdk** (`claude_agent_sdk`) for AI integration (replaced former subprocess CLI approach)
- **gitcode-api** SDK (v5, `api.gitcode.com/api/v5`) for GitCode REST API (migrated from raw v4 REST)
- **chromadb** + **sentence_transformers** for local vector knowledge base
- **markdown** library for parsing/rendering `schedule.md` files
- Virtual environment at `.venv/` (created with `python -m venv .venv`)
- PyPI mirror: `https://mirrors.aliyun.com/pypi/simple/` (configured in requirements.txt)

## Commands

```bash
# Activate virtual environment (Windows)
.venv\Scripts\activate

# Install dependencies
.venv\Scripts\pip.exe install -r requirements.txt

# Run the application
.venv\Scripts\python.exe main.py

# Run individual tests
.venv\Scripts\python.exe tests\test_schedule_parser.py
.venv\Scripts\python.exe tests\test_ai_module.py   # test_real_claude_call 真打 SDK，勿整跑
.venv\Scripts\python.exe tests\test_tool_markers.py
.venv\Scripts\python.exe tests\test_markdown_full.py

# Verify scripts（UI 相关的一律 Fake 桩，勿在沙箱实例化真 WebEngine）
.venv\Scripts\python.exe scripts\scripts_verify_multi_client.py        # AI client 多实例/双桥隔离
.venv\Scripts\python.exe scripts\scripts_verify_workspace_routing.py   # 多项目 workspace 路由/Tab 开关
.venv\Scripts\python.exe scripts\scripts_verify_ai_out.py              # ai_out.md 持久化/输出路由
.venv\Scripts\python.exe scripts\scripts_verify_system_message.py      # SystemMessage 可见性/节流
.venv\Scripts\python.exe scripts\scripts_verify_ai_diff.py             # Edit/Write 差异渲染
.venv\Scripts\python.exe scripts\scripts_verify_theme.py               # 主题引擎（token/QSS/应用/持久化）
.venv\Scripts\python.exe scripts\scripts_verify_md_plugins.py          # 围栏插件系统（注册表/extract/restore/端到端）
.venv\Scripts\python.exe scripts\scripts_verify_prompt_length.py      # 提示词长度（令牌估算/裁剪/门槛/400 max-length）
.venv\Scripts\python.exe scripts\scripts_verify_usage_summary.py     # usage 展示简化（模型/输入输出/缓存命中/费用）
```

## Architecture

The application follows a layered architecture:

- **`main.py`** — Entry point, initializes QApplication, global stylesheet, `.workbuddy/` shared directory, and MainWindow
- **`ui/`** — All PyQt6 UI components (main window, panels, dialogs, terminal widget)
- **`core/`** — Business logic (project management, schedule parsing, AI module, GitCode API, SKILL management, knowledge base)
- **`models/`** — Data classes: `WorkStep`, `Project`, `MergeRequest`, `Repository`, `SkillInfo`, `AppSettings`
- **`config/`** — Settings persistence (`settings.json` at repo root, not user config dir)
- **`utils/`** — `AsyncWorker` (QThread + asyncio bridge), `helpers`

### AI Module (`core/ai_module/`)

The AI module is a self-contained sub-package with no Qt dependency. It wraps `claude_agent_sdk` in a threaded async runtime:

- **`config.py`** — `ClaudeConfig` dataclass (session_id, model, cwd, tools, permission_mode, etc.)
- **`client.py`** — `ClaudeAIClient` class; runs SDK queries in a daemon thread with its own asyncio event loop. **多项目并行后无全局单例**：模块级 `_clients: dict[str, ClaudeAIClient]` 注册表，`run_claude(..., client_key)` 取/建对应 client（默认 `"_default"`），`stop_claude(client_key=None)`/`force_kill_claude(client_key=None)`（None=全部）、`is_claude_running(client_key=None)`（None=任一）、`remove_client(client_key)`。TaskQueue 与本轮 AskUser/Permission 桥由 client 实例自持（并发 run 互不覆盖）
- **`options_builder.py`** — Constructs `ClaudeAgentOptions` from `ClaudeConfig`: session existence check, resume vs new session, system prompt config, tool whitelist
- **`message_handler.py`** — Dispatches SDK message types (`SystemMessage`, `AssistantMessage`, `UserMessage`, `ResultMessage`) to callback functions
- **`permission_tool.py`** — can_use_tool 权限桥（白名单外工具调用 → UI 内联卡片批准，见 Key Design Decisions #3）；每 run 一个 `PermissionBridge` + 模块级活跃注册表 `resolve_any(request_id, decision)`（request_id 全局唯一，跨 workspace 路由）
- **`ask_user_tool.py`** — AskUserQuestion 自定义 MCP 工具（AI 提问 → UI 作答 → 结果回传，Future 桥接）；同款每 run bridge + `resolve_any(question_id, answer)`
- **`constants.py`** — Tool whitelists (`DEFAULT_ALLOWED_TOOLS`, `STRICT_ALLOWED_TOOLS`), `ALL_BUILTIN_TOOLS`（Claude 工具全集，供每项目 AI 配置对话框「工具」页勾选）, `MAX_INPUT_LENGTH`
- **`skills.py`** — 技能注册表 `SkillRegistry`（提示词模板扩展）：`register_dir(<skill_path>)` 从 `<skill>/SKILL.md` 批量注册，`build_prompt(names)` 把模板 + `# 简述` 拼成 `【技能定义】` 段注入 user_prompt。**注册表必须先在 main.py 启动时经 `ai_config.ensure_skills_registered(settings.skill_path)` 灌入全局单例，`ClaudeConfig.skills` 才会生效**（否则 build_prompt 取不到模板 → 输出「未注册已跳过」）。每项目 AI 配置的 `skills` 勾选 → run_ai 透传 → client.py 注入
- **`utils.py`** — ANSI escape removal, tool list resolution, error formatting
- **`logger.py`** — Dedicated `ai_module` logger with `[AI]` prefix on stderr, `_truncate` and `_to_json_serializable` helpers

**Threading model**: `ClaudeAIClient.run()` spawns a daemon thread → creates its own `asyncio.EventLoop` → runs `_run_with_sdk()` coroutine. Cancellation uses `asyncio.run_coroutine_threadsafe(client.interrupt(), loop)`. Qt UI updates go through `pyqtSignal` in `MainWindow`（多项目并行后 7 个跨线程信号首参携带 ProjectWorkspace ctx）。`cancel_all` 必须 `loop.call_soon_threadsafe` 取消 future（从 UI 线程直接 `future.cancel()` 不唤醒 SDK 事件循环，请求会挂到超时）。

**Task tracking**: `TaskQueue` (in `core/ai_module/task_queue.py`) is maintained by `client.py`（client 实例自持，多项目各自一份）, which feeds it via a `PostToolUse` hook on TaskCreate/TaskUpdate/TaskList tools. It keeps the full task list (thread-safe) and emits complete snapshots through `ClaudeConfig.on_task_list`; the UI renders them as an in-place task board (`MarkdownPreview.update_task_list`) showing pending/running/done/failed per task. Task-tool calls are excluded from the per-action stream blocks.

### Knowledge Base (`core/knowledge_base/`)

Local vector search using ChromaDB + `all-MiniLM-L6-v2` embeddings:

- **`engine.py`** — `KnowledgeEngine`: ChromaDB persistent client, upsert/search/delete by file path, model download from Gitee
- **`scanner.py`** — `FileScanner`: directory traversal with incremental update (checks `mtime`), skips `.git`/`.venv`/`__pycache__` etc.
- **`summarizer.py`** — `SimpleSummarizer` (filename + first comment + keywords) and `LLMSummarizer` (Anthropic API)
- **`integration.py`** — `KnowledgeContextProvider`: retrieves relevant file summaries and injects them into AI prompts

### Key Design Decisions

1. **schedule.md format**: `#` = level-1 step, `##` = level-2 substep, `###` = level-3 step. Special markers:
   - `@STATUS <状态>` — step status (未开始/正在进行/已完成/阻塞)
   - `@SKILLS <skill1,skill2>` — skills used in this step
   - `@LESSON <text>` — lessons learned / experience notes
   - `@OUTPUT <path>` — output file paths for this step
   - `> <text>` — comments
   Everything else is work content.
   **任务列表章节**（`core/task_list.py`）：步骤内容内可用 `####`（4级）标题声明任务列表，不会被左侧任务树解析成节点（树只认 `#{1,3}`）：
   ```markdown
   #### 📋 任务列表

   - [ ] 1. 修复登录 Bug

     | 接口 | 状态 |
     |---|---|
     | /login | 待验证 |

   - [▶] 2. 优化首页加载

     > 懒加载方案进行中

   - [✓] 3. 清理废弃代码

   <!-- /tasks -->

   这里是任务列表之后的普通正文，不再被吞进任务章节。
   ```
   - 章节起点 = **任意 `####`（4 级）标题**，只要其内容里带勾选列表项就生效：`#### 📋 任务列表`、`#### 任务:`、`#### PF review问题:` 等标题文字不限
   - 任务状态（中括号内字符，写回文件一律用规范字符，别名只用于识别）：
     | 状态 | 规范写法 | 兼容别名 | 中文标签 |
     |---|---|---|---|
     | pending | `- [ ] 标题`（中括号可为空） | — | 未解决 |
     | in_progress | `- [▶] 标题` | `[~]`/`[⏳]` | 进行中 |
     | ai_done | `- [🤖] 标题` | `[A]`/`[a]` | AI完成 |
     | done | `- [✓] 标题` | `[x]`/`[X]`/`[✔]`/`[√]` | 已完成 |
     | blocked | `- [!] 标题` | `[⛔]` | 阻塞 |
   - 任务正文 = 该列表项之后、下一个列表项之前的任意 markdown（表格、代码块等）
   - 章节结束于下一个 `#{1,4}` 标题、**显式结束标记 `<!-- /tasks -->`**（或 `<!-- /任务列表 -->`，整行、围栏外；标记行本身留在普通内容里，预览时不可见）或文件末尾；代码围栏内的 `####`/`- [ ]`/结束标记不计入
   - 预览页渲染为交互式任务列表：每个任务左侧是**状态下拉框**，直选目标状态（不用循环点多次）；选项顺序与标签由 `core.task_list.STATUS_ALL`/`status_label` 经 `@@TASK_STATUS_ORDER@@`/`@@TASK_STATUS_LABELS@@` 哨兵注入页面模板，勿在 JS 里硬编码。写回文件用规范字符；已完成/AI完成默认折叠正文，统计行只展示非零分组。AI 提示词注入时按状态分组（未解决/进行中/阻塞=本次目标，AI完成=待人工验证，已解决=仅背景参考），由「包含任务列表」选择框控制。**切换状态走 `MarkdownPreview.update_task_item_status` 就地更新 DOM（状态类/下拉框值/统计行/折叠），不整页重渲（勿回退）**——`set_markdown` 重建文档会把滚动位置打回顶部，用户每次切换都得重新往下翻；`ScheduleEditor._on_task_toggle` 用 `blockSignals` 阻断 `textChanged`（其处理链会 `_refresh_preview` 整页重渲），`.task-item` 上的 `data-title`/`data-status` 是就地更新与 JS 重算统计的定位依据。验证脚本：`scripts/scripts_verify_task_states.py`
2. **GitCode API**: Uses `gitcode-api` SDK (v5) at `api.gitcode.com/api/v5`, not raw REST. Organization names are normalized (strips URL prefix, trailing slash). Supports both sync (`GitCode`) and async (`AsyncGitCode`) clients.
3. **AI integration**: `claude-agent-sdk` replaces the former `subprocess.Popen` CLI approach. Session continuity via `session_id` + `resume` flag. Supports `fork_session` for branching conversations. Tool hooks allow intercepting `PostToolUse` events.
   - **can_use_tool 权限桥（勿回退）**：实际运行都是 `permission_mode=acceptEdits`（`run_ai` 默认，悬浮窗可选），只有 `DEFAULT_ALLOWED_TOOLS` 白名单命中才自动放行（Bash 只有 `git/npm/pip/python` 前缀）。headless SDK 里权限评估为 "ask" 的调用（`hdc`、复合命令等白名单外命令）会以 control request 询问宿主，**未注册 `can_use_tool` 时 SDK 抛 "canUseTool callback is not provided" → CLI 按拒绝处理** —— 表现为 AI 说「requires approval / 无法执行」，用户在聊天里「同意」无效（聊天内容不进入 CLI 权限系统）。修复链路：`ClaudeConfig.on_permission_request` → `client.py` 调 `permission_tool.register_permission_callback` 把 `PermissionBridge.ask` 挂到 `options.can_use_tool`（与 AskUserQuestion 同构的 asyncio Future 桥）→ `MainWindow.ai_permission_signal` → 主线程在 AI 输出的 `MarkdownPreview` 里渲染**内联权限卡片**（`append_permission`：工具名/描述/涉及路径/触发原因 + 折叠的工具输入预览 + ✅允许/❌拒绝/「本次运行内全部允许」勾选，不弹模态窗、不阻塞 UI、并发请求各占一块）→ 用户点击经 QWebChannel `onPermissionAnswered` → `MainWindow._on_permission_answered` 调 `bridge.resolve` 回传 `PermissionResultAllow/Deny` 并写留痕行（`> 🔐 权限请求 [tool] ✅已允许`，随 ai_out.md 持久化）；已决状态由 JS 就地锁定（`.answered` + `.perm-note`），运行结束时未响应的卡片经 `mark_permission_state` 标记回收。作答信号经 `_connect_target_answer_signals`（UniqueConnection）按输出目标动态连接（覆盖 SKILL 面板自定义输出区，AskUserQuestion 同样受益）；`permission_dialog.py` 已删除（原模态弹窗方案）。**重建 options 的两处（Task hook 重建、resume 降级重建）都必须带上 `can_use_tool`**；`stop()` 调 `bridge.cancel_all()` 按拒绝放行避免卡死。整工具白名单条目（`Read`/`Write` 等无括号项）会在回调之前自动放行（SDK 的 CanUseToolShadowedWarning 是预期行为，已在 permission_tool 里过滤）；`bypassPermissions` 模式下回调不触发（全部自动放行）。验证脚本：`scripts/scripts_verify_permission_tool.py`、`scripts/scripts_verify_permission_inline.py`
4. **Project storage**: Each project is a directory under the configured workspace path. WorkBuddy metadata lives in a `.workbuddy/` subdirectory:
   - `schedule.md` — the project schedule/plan file
   - `output/` — AI-generated outputs and reports
   - `results/` — command execution results (timestamped `.md` files)
   - `session_id.txt` — per-project Claude session ID for AI continuity
   - `sessions/` — 自定义 SessionStore 镜像（`<项目>/.workbuddy/sessions/<project_key>/<session_id>.jsonl`，见 Key Design Decisions #9）
   - `inherited_context.md` — 摘要续接的一次性标记（新会话携带旧结论，用完即删，见 #9）
   - `ai_out.md` — 「开始工作」AI 分析过程记录（每项目独立，切换项目时重载，见第 8 条）
5. **Shared config**: Application-wide `.workbuddy/` directory (at repo root) stores shared AI analysis results (e.g., `skills/` directory with per-SKILL `.md` description files).
6. **Settings**: Stored as `settings.json` at repo root (not user config dir). Includes workspace path, GitCode token, email, organizations, skill/knowledge/lesson paths.
7. **UI-logic separation**: `AIAssistant` (ui/components/) is a pure UI widget that emits signals; business logic lives in `start_work.py`. `ClaudeAIClient` has zero Qt imports.
8. **AI 输出架构**：
   - 输出 Dock（AI 输出 / Log / 终端 / 代码编辑器）**只在「开始工作」界面显示**。`MainWindow._on_menu_changed(index)` 里按 `index == 0` 控制 `_output_docks` 的 `setVisible`，其它界面不做布局考虑。
   - 「开始工作」的 AI 输出**按项目持久化**：`core/ai_output.py` 提供 `ai_output_path` / `read_ai_output` / `append_ai_output`，文件为 `<项目>/.workbuddy/ai_out.md`。打开项目 Tab 时 `MainWindow._bind_workspace_project(ctx, project_dir)`（open_project 内）把该文件装载到本 workspace 的 AI 输出页；之后每次 AI 工作把分析过程追加写入。
   - **SKILL 管理的 AI 输出独立**：SKILL 面板自带底部 `skill_ai_output`（MarkdownPreview），AI 分析经 `run_ai(output_widget=self.skill_ai_output, workspace_key="_skill")` 路由到它，不进入开始工作的 AI 输出 Dock、不写 ai_out.md。`run_ai` 的 `output_widget=None` 时走默认（当前 workspace）AI 输出。
   - 输出目标随 workspace（`ProjectWorkspace.output_target`，`begin_run` 时设置）：`_handle_ai_output/_handle_ai_error/_handle_ai_finished/_handle_ai_usage/_handle_task_list/_handle_ask_user` 槽首参是 ctx，统一用 `target = ctx.display_target()`（自定义目标优先，否则本 ctx 的 AI 输出页），只有 target 为本 ctx 输出页时才做文件持久化 + Dock 提升（且仅激活 workspace 抢 Dock 焦点）。
   - **工具差异（`tool_diff(id)` 子类型，勿回退）**：`core/ai_module/message_handler.py` 的 `handle_user_message` 从 `UserMessage.tool_use_result` 提取 Edit/MultiEdit（`oldString/newString`）与 Write（`type=create`/`content`）的文件修改，用 `difflib.unified_diff` 生成差异（去掉 `---/+++` 文件名行、上限 150 行），以 `tool_diff(tool_use_id)` 子类型发射；`_handle_ai_output` 路由到 `MarkdownPreview.append_action_diff` 做彩色渲染（`@@` 蓝、`+` 绿、`-` 红，默认展开，summary 复用调用占位符）。非文件修改工具仍走通用 `tool_result(id)`。**差异代码块必须带 `class="hljs"`**：`_inject_dom` 追加后会对 `pre code:not(.hljs)` 跑 `hljs.highlightElement`，它会**整体替换 code 的 innerHTML**——不带 `hljs` class 时内联颜色 span 被抹掉，再由 hljs 按语言自动检测重染：Write（全 `+`）仍被识别为 diff 上色，而 Edit（`@@`/`-`/`+`/上下文混合）检测不出 → 表现「Write 有颜色、Edit 差异无色」。带上 `hljs` class 后 hljs 跳过该块，两种差异都保留内联颜色。
   - **思考过程**：`ThinkingBlock` 以 `thinking` 子类型发射，`_handle_ai_output` 渲染为逐行 `>` 前缀的引用块（多段保持在一个块内），并随普通输出一起持久化到 ai_out.md。
   - **SystemMessage 输出（勿回退）**：所有系统消息都要在 AI 输出面板可见。SDK 把 `task_*`/`mirror_error`/`hook_*` 解析成 `SystemMessage` 的**子类**（`TaskStartedMessage`/`TaskProgressMessage`/`TaskNotificationMessage`/`TaskUpdatedMessage`/`MirrorErrorMessage`/`HookEventMessage`），类名不是 `SystemMessage`，`client.py._run_query` 用 `_SYSTEM_MESSAGE_CLASS_NAMES` 集合统一路由到 `handle_system_message`（此前被静默丢弃）。`handle_system_message` 覆盖 `init`（会话 id + cwd/model）、`status`（⏳）、`compact`、`informational`（字段是 `message`/`content` 而非 `text`）、`progress`/`usage`（📈/📊 费用+令牌）、`input`（✏️ 截断）、`mirror_error`（⚠️）、`task_*`（⏳ 后台任务）、`thinking_tokens`（💭 思考中 N tokens，**不输出原始 JSON**）；**未知 subtype 兜底打印整个 data**（JSON 截断 300 字符），保证信息不丢。UI 侧 `_handle_ai_output` 把 `system:*` 渲染为 `>` 引用块并持久化；`status`/`progress`/`thinking_tokens` 高频行除行内容去重外再按 1.2s 时间节流（`_last_system_ts`），其余子类型始终展示。
   - **用量展示（勿回退）**：`_handle_ai_usage` 只展示 4 项（模型 / 输入输出 token / 缓存命中率 / 费用），不再把 SDK 原始 `usage` dict 一股脑用表格往外浮（信息过载）。`message_handler.build_usage_summary(ResultMessage)` 负责提炼：优先读 `model_usage`（含 `canonicalModel`/`costUSD`/cache 字段，多模型用 `+` 连接模型名、token 累加），缺失回退原始 `usage`（`input_tokens` 下划线键），费用取 `total_cost_usd`。缓存命中率 = `cache_read / (input + cache_read + cache_creation)`，分母为 0 显示 `—`。**费用辨析**：`total_cost_usd` 是**网关注**（SDK 源码 `total_cost_usd=data.get(...)` 只透传，非本地硬算），常按 Claude 价/加倍率，对自有便宜模型（如 glm）虚高——故在 AI 配置「模型」页提供**单价**（`price_input/output/cache_read/cache_write_per_m`，USD/百万 token），`core.ai_config.compute_cost` 配置了单价就按真实价自算（显示标注「配置单价计算」），未配置回退网关值（标注「网关注」）。验证：`scripts/scripts_verify_usage_summary.py`。
   - **原地更新（勿回退）**：`MarkdownPreview.update_transient(key, text)` 提供**停留式加载**——同 key 元素已存在时只原地替换其 outerHTML（保持滚动位置、不换行堆积），首次出现才追加到末尾。瞬态行**不写 `_buffer`/`_append_log`**（不持久化、不参与全量重渲回放）。`thinking_tokens`（每 ~1 token 一条的遥测）经 `_handle_ai_output` 路由到它（节流 + 原地更新），不再像以前那样把每条 JSON 追加成新块、刷屏且污染 ai_out.md。验证：`scripts/scripts_verify_transient_update.py`（FakeWeb 桩，只查生成的 JS 字符串）。
   - **项目切换渲染性能（勿回退）**：ai_out.md 随 AI 使用无限增长（实测 1.7MB），`_markdown_to_html` 的 `_restore_code_blocks` 曾用逐项 `text.replace()` 恢复代码块占位符 → **O(K·N) 平方复杂度**，切换项目时 UI 线程冻结 18-29 秒（用户视为崩溃）。已改为**单次正则扫描**（`_CODE_BLOCK_PLACEHOLDER_RE.sub`），1.7MB 渲染从 20s → 1.1s；顺带修复逐项 replace 会把恢复代码里恰好含 `CODE_BLOCK_N` 的字样误替换的隐藏 bug。另：页面 `setHtml` 异步加载期间，`append_markdown`/`_append_html` 不再逐块整文档重渲，只累积标记 `_needs_render`，由 `_on_web_load_finished` 加载完成统一重渲一次（否则大文档 + 流式输出会无限追着重渲冻结 UI）。
   - **大文档加载（勿回退）**：`MarkdownPreview._render` 用 `_load_html` 加载完整 HTML。小文档（< 200KB）走 `web.setHtml`；大文档（实测 AICoding 1.7MB）写**临时文件 + `web.setUrl(file://)`**——`setHtml` 内部把整份 HTML 塞进 data URL（base64 后 ~1.33 倍），超过 Chromium 的 URL 长度限制时**导航静默失败**（页面空白、`loadFinished` 不触发），表现为「切回大项目 ai_out.md 不显示」。临时文件在替换/清空时经 `_cleanup_temp_html` 删除。另：每次 `_render` 调度**看门狗**（`_LOAD_WATCHDOG_MS`=15s，令牌 `_last_render_token` 防过期回调），若 `loadFinished` 丢失导致 `_page_ready` 永久 False，看门狗强制恢复就绪并按需重渲——否则该页后续所有 append 全部被延迟、看似卡死。
   - **资源内联（勿回退）**：markdown 渲染模板（`MarkdownPreview` + `MarkdownTextEdit` 的 `_html_template`）的 github-markdown-css / highlight.js / marked.js **曾从 CDN（cdnjs/jsdelivr）加载**。QtWebEngine 默认 `LocalContentCanAccessRemoteUrls=False`，`file://` 页面（大文档走 `setUrl`）加载不了 `https://` CDN → 大项目 ai_out.md **样式全丢**（「启动后第一个项目渲染风格变了」）。已改为内联 `ui/markdown_assets/` 本地副本：模块级 `_read_asset(name)`（进程级缓存）在 `__init__` 构建模板时把 `@@GITHUB_MARKDOWN_CSS@@`/`@@HIGHLIGHT_GITHUB_CSS@@`/`@@HIGHLIGHT_JS@@`/`@@MARKED_JS@@` 哨兵替换成资源内容，`setHtml` 与 `setUrl` 都不再依赖外网、离线可用。模板是**普通字符串 + `.replace`**（含大量 JS 花括号，不能用 f-string/format）。新增内联资源须放进 `ui/markdown_assets/` 并在验证脚本 `scripts/scripts_verify_inline_assets.py` 覆盖。
   - **项目切换显示正确性（勿回退）**：历史上「切换后 ai_out.md 显示旧项目内容」排查出多个成因（on_show 强制切回第一个项目、旧项目 AI 流式输出不停、`set_markdown` 不清 `_last_task_items`）。多项目并行（#10）后前两条成因的载体已消失——项目不再随面板切换（一 Tab 一项目，`_bind_workspace_project` 只在开 Tab 时执行一次），`set_markdown` 清空 `_last_task_items` 的修复保留。
9. **AI 会话续接**（老会话内容复用，三个机制互补）：
   - **session_id 捕获**（前置）：SDK 生成的 session_id 出现在 `SystemMessage subtype="init"` 的 `data["session_id"]`。`client.py._run_query` 捕获后经 `on_session_id` 回传 → `start_work._on_session_id` → `_persist_session_id` 写入 `.workbuddy/session_id.txt`。跨运行续接依赖这条链路，勿删除。
   - **fork 继承**（完整历史）：`ClaudeConfig(fork_session=True)` + `resume=<旧id>`（`resolve_session_control` 在 session 存在时设置 `opts["resume"]` + `opts["fork_session"]=True`）→ SDK 生成**新 session_id**，继承老会话全部历史，老会话不变。入口：会话管理对话框「🔀 分叉此会话」→ `start_work.set_fork_source` → 下次 AI 调用走 fork。
   - **摘要续接**（仅结论）：`core/session_context.py` 本地启发式提炼最近会话结论（`extract_session_conclusions`，取最后 1-3 条 assistant 文本 + 最后 user 意图，不调 LLM）→ 写 `.workbuddy/inherited_context.md` → `start_work._run_ai_with_prompt` 一次性 `consume_inherited_context`（读完即删）注入 `_build_system_prompt`，并强制新建会话（不 resume）。入口：对话框「📄 新会话（继承结论）」。
   - **SessionStore 持久化**：`core/session_store.py` 的 `WorkBuddySessionStore`（文件后端）经 `build_options.apply_session_store` 挂到 `ClaudeAgentOptions.session_store` + `session_store_flush="batched"`，把转录镜像到 `<项目>/.workbuddy/sessions/`，摆脱 `~/.claude/projects/` 被清理即丢失。`check_session_exists`（async）同时查本地 + store；SDK 在 resume/continue 时用 `materialize_resume_session` 从 store 物化回临时 CLAUDE_CONFIG_DIR。会话管理对话框优先从 store 列出/读取（`list_sessions_from_store` / `get_session_messages_from_store`），store 为空回退本地。`ClaudeConfig.enable_session_store=False` 可关。
   - **认证 env 注入（关键坑）**：resume + session_store 时 SDK 的 `materialize_resume_session` 会把子进程的 `CLAUDE_CONFIG_DIR` 重定向到临时目录，且 `_copy_auth_files` 只复制 `.credentials.json`/`.claude.json`、**不复制 `settings.json`**。若认证全部在 `~/.claude/settings.json` 的 `env` 块里（API-token 网关，无 OAuth），子进程读不到 `ANTHROPIC_AUTH_TOKEN`/`ANTHROPIC_BASE_URL` → 报 "Not logged in · Please run /login"。修复：`options_builder.apply_auth_env` 读取 settings.json 的 `env` 块注入 `ClaudeAgentOptions.env`（`apply_materialized_options` 的 `env={**options.env, "CLAUDE_CONFIG_DIR": tmp}` 会保留它）。`client.py` 重建 options（Task hook、`_handle_run_error` 降级）时必须带上 `env`，勿删。
   - **会话占用自愈（勿回退）**：报 "Session ID ... is already in use" 是因为上一个 Claude CLI 子进程仍未退出（后台任务保持会话的 `receive_messages` 停在 `asyncio.wait_for(iter_msgs.__anext__(), 600)` 里，`interrupt()` 唤不醒），还持有该 session 锁。修复两处：
     1. `client.stop()` 在 `interrupt()` + `join(5s)` 后线程仍存活时调 `_force_disconnect()`（`run_coroutine_threadsafe(client.disconnect(), loop)`）强断 SDK 传输、终止 CLI 子进程释放锁；`_run_query` 的 `except Exception` 里 `if self._cancelled: return` 让强断触发的流关闭异常静默返回，不当运行失败重试报错。
     2. `_handle_run_error` 判定会话占用（CLI 把真实原因写 `ProcessError.stderr`，`str(error)` 只有壳，须经 `_error_text()` 合并 stderr 再用 `_is_session_conflict()` 判，"already in use"/"in use"+session → 降级为全新会话并重建 options——同样带上 `apply_ai_env`/`apply_session_store`）。降级新会话 `init` 会回传新 id 持久化，一次后自愈，不再复现该 id。
10. **多项目并行（勿回退）**：「开始工作」页 = `QTabWidget`，第 0 个固定 Tab 是项目选择页（`ui/project_picker.py`，列表/新建/刷新；新建项目对话框从 start_work 迁来），每打开一个项目 `MainWindow.open_project(name)` 追加一个 Tab。启动首次显示自动打开第一个项目（`showEvent` → `_auto_open_first_project`）。
    - **每项目一套**：`StartWorkPanel(project_name, main_window)` 构造即绑定项目（无项目下拉框/爬父链，main_window 注入）；`ProjectWorkspace`（`ui/project_workspace.py`）持有该项目独立的 AI 输出页/Log/终端 dict/编辑器 + AI run 级状态。**key = `os.path.normcase(os.path.abspath(project_dir))`**（路径形态不同不会开双 Tab；key 同时是 AI client_key）。
    - **Dock 内容 = QStackedWidget 换页**：6 个输出 Dock 的内容固定 stack，各 workspace 控件作为 page 挂入，`activate_workspace(key)` 只 `setCurrentWidget`（零 reparent/零销毁，隐藏页 WebEngine/PTY 照常运行——后台项目流式输出继续写自己的面板）。**不能用 dock.setWidget 换装**（旧控件变孤儿顶层窗口）。
    - **惰性创建**：终端/编辑器推迟到 workspace 首次 activate（`_ensure_terminal`/`_ensure_editor`，首建按 `panel._project.local_path` 对齐目录）；ai_output/log 创建 workspace 时即建。TerminalWidget 构造即拉 PTY，不惰性则开 N 项目 = 3N 个 shell。
    - **跨线程信号带 ctx**：MainWindow 的 7 个 AI 信号首参是 ProjectWorkspace；UI 事件用 `functools.partial(self._slot, ctx)` 固定；槽侧 `_ws_alive(ctx)`（sip.isdeleted + `_workspaces.get(ctx.key) is ctx`）丢弃已关 workspace 的排队信号。AskUser/权限作答按全局唯一 id 经 `resolve_any` 跨 workspace 路由。
    - **关 Tab 流程（`_close_workspace`，顺序勿改）**：先 `_workspaces.pop`（在飞信号判死）→ `QTimer.singleShot(0)` 延迟 `stop_claude(key)`（join 不卡 UI）→ 终端 stop → 各 stack `removeWidget` → `ai_output.clear()` + `_cleanup_temp_html()`（大文档临时文件）→ ctx/panel `deleteLater`。AI 在跑时先确认。
    - **AIAssistant.set_client_key**：面板的停止/强杀按钮只停本项目 client（未绑定时 None=全部兜底）。`run_ai(workspace_key=None)` 未指定时路由到当前激活 workspace，无 workspace 时报错返回（`pr_review_panel` 直接 `run_claude` 默认 key，行为同旧）。`"_skill"` 是无输出控件的轻量 ctx（`lightweight=True`，不建终端/编辑器/输出页，流式走自带预览区）。
    - 验证：`scripts/scripts_verify_workspace_routing.py`（栈换页/惰性创建/partial 固定 ctx/_ws_alive/开关流程）、`scripts/scripts_verify_multi_client.py`（client 注册表/双桥隔离）、`scripts/scripts_verify_ai_out.py`（双 ctx ai_out.md 隔离）。
11. **主题系统（勿回退）**：`ui/theme.py` 是全局主题引擎——`Theme`（token 调色板）+ `THEMES`（light/dark）+ `build_qss(theme)`（由 token 生成全局 QSS）+ `theme_palette(theme)`（QPalette）+ `apply_theme(app, name, persist)`。目标：界面观感**跟随应用内选择、不随系统**。实现要点：
    - **Fusion style（只设一次）**：`apply_theme` 用 `app.setStyle("Fusion")`（flag `app._wb_theme_style_set` 防重复设），Qt 自定义 QSS 才完全受控、不泄系统原生渲染；再 `setPalette` + `setStyleSheet`。
    - **token 化 + 占位符拼接**：QSS 模板含大量 `{}`，**不能 f-string/str.format**，一律 `@@TOKEN@@` 占位符 `.replace`（`mapping` 表在 build_qss 内轮换替换）。新增 token 需同时改 `Theme` dataclass + `THEMES[light/dark]` + `mapping`。
    - **objectName 主题化**：主界面框架性控件统一走 objectName 选中器（`#leftNav` 左导航、`#projectTabs` 项目页签、`#primaryBtn` 主按钮、`#pickerTitle`/`#mutedText`/`#projectList` 项目选择页、`#startBanner`/`#startBannerTitle` 开始工作 banner），**不在各控件里硬编码框架色**（settings_panel / project_picker / start_work / project_workspace 已去框架级 setStyleSheet）。
    - **功能色保留（有意为之）**：AI 绿/会话紫/停止红/文件树 VS Code Dark/编辑器·终端 HTML 暗色/`_.md` 预览模板等**功能性**配色不随主题（只统一主背景/面板/文字/边框等框架色）。
    - **settings.theme 持久化**：`AppSettings.theme`（默认 "light"）→ `config/settings.py` 读写 → `main.py` 启动时 `apply_theme(app, current_theme_name(app))`；切换入口在「视图→主题」子菜单（`QActionGroup`，需从 `PyQt6.QtGui` import，**不在 QtWidgets**）与设置面板的主题下拉。
    - **选中态刷新**：切主题时 Qt 派发 StyleChange/repolish，应用级 `setStyleSheet` 会自动重刷 `:selected`——**不手动 setCurrentRow 重设**（`QListWidget#leftNav` 的选中态由 QSS `:selected` 呈现）。
    - 验证：`scripts/scripts_verify_theme.py`（FakeQApplication 桩、不建真窗口：token 完整/build_qss 无残留 `@@` + 关键选中器/theme_palette 角色对齐/apply_theme Fusion 一次 + 持久化到临时 settings.json/settings.theme 缺省回退 light/关键控件已去硬编码）。
12. **Markdown 围栏插件系统（勿回退）**：markdown 增强语法统一成**标准围栏代码块**（见下），由 `core/md_plugins/` 承载，**零 Qt/WebEngine 依赖**，可被外部工具（Typora 等）import 复用——无插件的标准工具当普通代码块优雅降级，有插件才特殊渲染。`@LESSON`/`@OUTPUT`/`<!-- @OUTPUT_SHOW -->`/`<!-- @INOUT -->`/`[ACTION_USE:x]`/`[ACTION_RESULT:x]`/`#### 任务列表` 等旧形式**保留**（backward-compat aliases），能力与对应围栏插件**同一份实现**（`core/md_plugins/builtins.py`）。
    - **围栏语法总表**（info string = 插件名）+ 对应旧形式：
      | 插件名（别名） | 围栏形式 | 兼容的旧形式 | 渲染 |
      |---|---|---|---|
      | `exec`（`wsl`/`powershell`/`ps`/`pwsh`/`gitbash`/`git_bash`/`bash`） | ```` ```wsl\n cmd \n``` ```` | 同现状（本就围栏） | 可折叠 + 执行按钮 + `OUT:` 行 |
      | `tasklist` | ```` ```tasklist\n 标题\n - [ ] 任务\n 正文\n``` ```` | `#### 标题` + `- [ ]` | 交互式任务列表 |
      | `lesson` | ```` ```lesson\n name(param=v)\n``` ```` | `@LESSON name(params)` | 加载外部 .md，可折叠 |
      | `output` | ```` ```output\n path\n``` ```` | `@OUTPUT path` | 文件内容可折叠 |
      | `output_show` | ```` ```output_show\n path\n``` ```` | `<!-- @OUTPUT_SHOW path -->` | 文件内容可折叠 |
      | `inout` | ```` ```inout\n IN:\n...\nOUT:\n...\n``` ```` | `<!-- @INOUT -->…<!-- @ENDINOUT -->` | IN/OUT 可折叠 |
      | `action` | ```` ```action\n 摘要\n 内容\n``` ```` | `[ACTION_USE:x]`/`[ACTION_RESULT:x]` | 操作结果可折叠 |
    - **三段式流水线**（`core/md_plugins/process.py`）：`extract_plugin_fences(md, ctx) -> (prose, [(token, html)])`（单次正则，已注册围栏→`<!-- MDPLUGIN_N -->`，普通 ```python``` 原样保留）→ `md_lib.markdown(prose)` → `restore_plugin_tokens(html, tokens)`（单次正则 sub，兼容 md_lib 包 `<p>`）。**性能约束勿回退**：extract/restore 均单次正则扫描，不逐项 `.replace()`——大文档（ai_out.md 实测 1.7MB）+ 大量围栏时逐项替换是 O(K·N) 平方级，会冻结 UI（对齐 `_restore_code_blocks` 已修复的问题）。**围栏嵌套（勿回退）**：`_PLUGIN_FENCE_RE` 支持**变长反引号**（`(?P<mark>\`{3,})` + 闭合 `(?P=mark)(?!\x60)`），使「外层围栏内嵌套另一个围栏」能正确切分：外层用**更多**反引号（如 4 个），内层用更少（3 个），外层 body 完整含内层、不提前截断。**相同反引号数嵌套（3 套 3）是 Markdown 语法限制，无法可靠区分，必须用外层更多反引号**。容器插件（tasklist 任务正文、lesson 加载的外部 .md）用 `render_markdown` 递归渲染：内层插件围栏会被继续提取/渲染成真正的折叠块/交互组件（exec/task/action 等），而非退化成一坨普通代码块。`build_tasklist_html` 新增可选 `ctx` 参数（有 ctx 走 `render_markdown`，旧 `####`/`@` 路径无 ctx 回落纯 `md_lib`）。
    - **`ui/markdown_preview.py` 接线**：`_markdown_to_html` 首步（在 `_protect_code_blocks` 之前）调 `extract_plugin_fences`（`PluginContext(project_path=..., lesson_path=..., code_blocks=self._code_blocks)`），末段（任务 token 恢复之后）调 `restore_plugin_tokens`——顺序保证任务正文里内嵌的插件围栏 token 也被统一还原。`_add_execute_buttons` 已删除（exec 由 exec 围栏插件处理）；`_expand_lessons`/`_expand_output_blocks` 等旧 @ 处理器保留，负责解析参数。
    - **插件 render 只产 HTML 片段，交互留在宿主**：exec 按钮 `onExecClicked(index, terminal_type)`、任务状态下拉 `onTaskStatusChange(this)` 等经 QWebChannel `_JsBridge` 走自建信号；`PluginContext.code_blocks` 是 `MarkdownPreview._code_blocks` 的**活引用**，保证执行按钮索引与 `_on_execute_clicked` 对齐。
    - **exec 每终端别名一个插件**：`render(content, ctx)` 拿不到 info string，无法从 content 判断终端类型，故每个终端别名注册成独立插件（闭包固定 `terminal_type`/`lang`），共用 `_exec_internal` 实现。
    - 验证：`scripts/scripts_verify_md_plugins.py`（纯 Python 无 Qt：注册表完整/extract 识别+普通代码块保留/restore 无残留/各插件产出预期 class/render_markdown 端到端/源码断言 `_add_execute_buttons`/`_CODE_BLOCK_RE`/`_OUT_LINE_RE` 已删）。
13. **提示词长度（令牌感知，勿回退）**: 网关按 **token** 限长（实测报 "API Error: 400 Prompt exceeds max length"），字符级 `MAX_INPUT_LENGTH=262144` 太宽松——中文每字≈1 token，262144 字符可达 13 万+ token，再加 CLI 工具定义（~1-2万）+ resume 会话历史必超窗。三层处理：
    - **令牌估算**（`core/ai_module/constants.py`）：`estimate_tokens(text)`，CJK 每字≈1 token、其余按 ~4 字符/token（`MAX_INPUT_TOKENS = 64_000` 为「新 prompt」预算，预留工具定义 + 会话历史 + 生成输出余量）；`clip_to_tokens(text, budget)` 从尾部二分截断（保留开头 + 加截断标记），仅在真正超预算时才裁剪、单调、确定性。
    - **源头裁剪**（`ui/start_work.py`，背景段优先，不挤占核心步骤内容）：任务列表→10k token、步骤内容→30k token、项目规格→4k、继承结论→5k。各段经 `clip_to_tokens` 截尾；步骤内容是核心任务、预算最大。
    - **双门槛检查**（`check_input_length`）：字符级兜底 + 令牌级预算——`estimate_tokens(user_prompt)+estimate_tokens(system_prompt) > MAX_INPUT_TOKENS` 即中止并给出可执行提示（缩短步骤/任务/规格或开新会话）。
    - **400 max-length 优雅处理**：SDK 以 `ResultMessage is_error=True` 抛给宿主（非异常）。`is_prompt_too_long`/`prompt_too_long_message` 在 `message_handler.handle_result_message`、`client._handle_run_error`、`format_api_error` 三处识别并换成中文可执行提示（触法源为 resume 会话历史过长时建议「新会话（继承结论）」）。
    - 验证：`scripts/scripts_verify_prompt_length.py`（纯 Python 无 Qt：estimate_tokens/clip_to_tokens/check_input_length 双门槛/is_prompt_too_long+message/源码断言 options_builder+start_work+message_handler+client 接线）。

### UI Layout

- **Left sidebar**: Fixed menu (开始工作, 工作产出, 库管理, SKILL管理, 设置)
- **Top**: Toolbar
- **Center**: Main work area (Dock-based layout with `QDockWidget`, supports nesting and tabbing)；「开始工作」页是 **项目 Tab 页**（`QTabWidget`：第 0 个固定 Tab 是项目选择页，每打开一个项目追加一个 Tab，见 Key Design Decisions #10）
- **Bottom**: Output panel (tabs: Command/WSL/PowerShell, Log, AI Output) — 仅在「开始工作」界面显示（见 Key Design Decisions #8）
- **Floating**: `FloatingAIWindow` — draggable AI assistant window with frameless window hint

### Key Modules

| Module | Purpose |
|---|---|
| `core/ai_output.py` | Per-project AI output persistence — path/read/append of `<项目>/.workbuddy/ai_out.md` (纯逻辑，无 Qt) |
| `core/md_plugins/` | Markdown 围栏插件系统 — 零 Qt/WebEngine 依赖；内置 exec（wsl/powershell/gitbash）/tasklist/lesson/output/output_show/inout/action 插件；`render_markdown(md, ctx)` 端到端渲染，可被外部工具 import 复用 |
| `core/schedule_parser.py` | Parse and modify schedule.md — update status, add comments, modify content by step name |
| `core/gitcode_api.py` | GitCode SDK wrapper — sync/async repos, MRs with filters (state, date range, author) |
| `core/ai_module/` | Claude Agent SDK integration — threaded async runtime, message dispatch, session management, client_key 注册表（多项目并行） |
| `core/ai_module/task_queue.py` | Thread-safe task queue fed by PostToolUse hook, emits full snapshots to UI（client 实例自持） |
| `ui/project_workspace.py` | 每项目工作区上下文 — 独占一套输出控件 + AI run 级状态（多项目并行的核心抽象） |
| `ui/project_picker.py` | 项目选择页 — 项目列表/新建/刷新，固定第 0 个 Tab |
| `core/skill_manager.py` | Discover SKILLs, sync `skill_list.json` with actual files, AI-generated descriptions |
| `core/project_manager.py` | Create/select/load projects, manage `.workbuddy/` directory |
| `core/knowledge_base/` | ChromaDB vector search for file summaries, scanner, summarizer |
| `ui/terminal_widget.py` | Embedded PowerShell and WSL terminals with Tab completion |
| `ui/markdown_preview.py` | QWebEngineView-based Markdown renderer — 首步提取 `core/md_plugins` 围栏插件，保留 `@`/`####` 旧形式；代码块执行按钮 / 交互任务列表随插件走 |
| `ui/floating_ai_window.py` | Frameless draggable AI assistant window |
| `utils/async_worker.py` | QThread + asyncio bridge for running coroutines off the UI thread |

## Terminal Implementation Notes

`TerminalWidget`（`ui/terminal_widget.py`）基于 **pywinpty（PtyProcess，ConPTY 后端）+ QWebEngineView + xterm.js** 实现：
- **PowerShell**：`powershell.exe -NoLogo -NoExit`（Windows PowerShell 5.1，启动后注入 `[Console]::OutputEncoding = UTF8`）
- **WSL**：`wsl.exe bash -i`；**GitBash**：Git for Windows 的 `bin/bash.exe --login -i`（`_on_user_input` 把 GitBash 的 `\r` 换 `\n`）
- 环境变量由 `_build_full_environment` 从注册表 Machine+User 合并重建（PATH 拼接），保证终端与系统新开终端一致
- 数据流：PTY → `_read_loop` → `writeData` 信号 → xterm.js `term.write`（ANSI 解析/光标定位由 xterm.js 负责）；用户输入 → `_on_user_input` → `_pty.write`

### PowerShell 乱码修复（尺寸同步，勿回退）

症状：PowerShell 交互时字符重叠错乱（提示符被截断、命令以 `>> ` 续行片段重复显示）。根因：`fitAddon.fit()` 在 `initTerminal()` 里先于 `frontendReady` 触发 `onResize`，而那时 `_pty` 尚未就绪，`_on_resize` 里 `if self._pty:` 直接丢弃该 resize → PTY 一直停在 spawn 默认 `(24, 80)`。ConPTY 输出**按自身假定的列数做绝对光标定位/换行**（`\x1b[1;18H`、窄列时 wrap 到 row 2），与 xterm.js 实际宽度不一致时逐次重绘落到错误行 → 重叠乱码。修复：`xterm.html` 新增 `fitTerminal()`（重新 `fitAddon.fit()`），`_init_pty` 在 PTY 启动后 `runJavaScript("fitTerminal()")` 再次触发 onResize → `_on_resize` → `setwinsize` 同步（此时 `_pty` 已就绪）；`_on_resize` 守卫非正尺寸。改动点是：`xterm.html:getTerminalSize` 后的 `fitTerminal` 函数 + `terminal_widget.py` 的 `_init_pty` 末尾调用。

### Tab Completion (WSL)

The WSL terminal implements local file/command completion via Python's `os.listdir` instead of bash `compgen` to avoid command echo issues:

- **Trigger**: Tab key in WSL terminal
- **Command completion**: First word → caches output of `compgen -abck` via `wsl.exe` (10s retry on failure), falls back to hardcoded command list
- **File completion**: After first word → lists files/directories using `os.listdir` on Windows-converted WSL paths
- **Selection**: Tab/Shift+Tab or Up/Down arrows to cycle, Enter to confirm, click to select
- **Display**: Multiple candidates shown in-console (bash-style); single candidate or common prefix auto-completed

**Key implementation details**:
- `_current_wsl_cwd` tracks the WSL working directory (updated by parsing bash prompt in `on_stdout_ready`)
- `_wsl_to_win_path()` converts `/mnt/x/...` paths to Windows format (fast path for `/mnt/`, cached `wslpath` for other paths)
- `_get_local_file_completions()` handles relative paths by resolving against `_current_wsl_cwd`, normalizes `.` and `..` components
- The completion prefix is extracted from `_input_buffer` based on cursor position using word boundary detection (` \t|&;<>()$\`"\\`)
- When applying completion, the prefix text is replaced with the selected candidate

## SKILL System

SKILLs are organized as subdirectories under a configurable path. Each SKILL has:
- A directory named after the skill (e.g., `test-analysis/`)
- Optionally a `SKILL.md` describing the skill
- AI-generated description stored in `.workbuddy/skills/<skill-name>.md`

The `externals/skills/` directory contains skill tooling (analysis-review, test-analysis, code generation, etc.) that is separate from the application's own skill management.
