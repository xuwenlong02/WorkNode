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
.venv\Scripts\python.exe tests\test_ai_module.py
.venv\Scripts\python.exe tests\test_tool_markers.py
.venv\Scripts\python.exe tests\test_markdown_full.py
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
- **`client.py`** — `ClaudeAIClient` class; runs SDK queries in a daemon thread with its own asyncio event loop. Module-level functions `run_claude()`, `stop_claude()`, `force_kill_claude()` operate on a global singleton
- **`options_builder.py`** — Constructs `ClaudeAgentOptions` from `ClaudeConfig`: session existence check, resume vs new session, system prompt config, tool whitelist
- **`message_handler.py`** — Dispatches SDK message types (`SystemMessage`, `AssistantMessage`, `UserMessage`, `ResultMessage`) to callback functions
- **`constants.py`** — Tool whitelists (`DEFAULT_ALLOWED_TOOLS`, `STRICT_ALLOWED_TOOLS`), `MAX_INPUT_LENGTH`
- **`utils.py`** — ANSI escape removal, tool list resolution, error formatting
- **`logger.py`** — Dedicated `ai_module` logger with `[AI]` prefix on stderr, `_truncate` and `_to_json_serializable` helpers

**Threading model**: `ClaudeAIClient.run()` spawns a daemon thread → creates its own `asyncio.EventLoop` → runs `_run_with_sdk()` coroutine. Cancellation uses `asyncio.run_coroutine_threadsafe(client.interrupt(), loop)`. Qt UI updates go through `pyqtSignal` in `MainWindow`.

**Task tracking**: `TaskQueue` (in `core/ai_module/task_queue.py`) is maintained by `client.py`, which feeds it via a `PostToolUse` hook on TaskCreate/TaskUpdate/TaskList tools. It keeps the full task list (thread-safe) and emits complete snapshots through `ClaudeConfig.on_task_list`; the UI renders them as an in-place task board (`MarkdownPreview.update_task_list`) showing pending/running/done/failed per task. Task-tool calls are excluded from the per-action stream blocks.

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

   - [✓] 2. 优化首页加载

     > 已用懒加载解决
   ```
   - 章节起点 = **任意 `####`（4 级）标题**，只要其内容里带勾选列表项就生效：`#### 📋 任务列表`、`#### 任务:`、`#### PF review问题:` 等标题文字不限；每个任务为一个勾选列表项 `- [ ] 标题` 或 `- [] 标题`（未解决，中括号可为空）或 `- [✓] 标题`（已解决，打勾写 `✓`，兼容旧写法 x/X/✔/√）
   - 任务正文 = 该列表项之后、下一个列表项之前的任意 markdown（表格、代码块等）
   - 章节结束于下一个 `#{1,4}` 标题或文件末尾；代码围栏内的 `####`/`- [ ]` 不计入
   - 预览页渲染为交互式任务列表（点击勾选框写回 `[ ]`↔`[✓]`）；AI 提示词注入时「未解决=本次目标，已解决=仅背景参考」，由「包含任务列表」选择框控制
2. **GitCode API**: Uses `gitcode-api` SDK (v5) at `api.gitcode.com/api/v5`, not raw REST. Organization names are normalized (strips URL prefix, trailing slash). Supports both sync (`GitCode`) and async (`AsyncGitCode`) clients.
3. **AI integration**: `claude-agent-sdk` replaces the former `subprocess.Popen` CLI approach. Session continuity via `session_id` + `resume` flag. Supports `fork_session` for branching conversations. Tool hooks allow intercepting `PostToolUse` events.
4. **Project storage**: Each project is a directory under the configured workspace path. WorkBuddy metadata lives in a `.workbuddy/` subdirectory:
   - `schedule.md` — the project schedule/plan file
   - `output/` — AI-generated outputs and reports
   - `results/` — command execution results (timestamped `.md` files)
   - `session_id.txt` — per-project Claude session ID for AI continuity
   - `ai_out.md` — 「开始工作」AI 分析过程记录（每项目独立，切换项目时重载，见第 8 条）
5. **Shared config**: Application-wide `.workbuddy/` directory (at repo root) stores shared AI analysis results (e.g., `skills/` directory with per-SKILL `.md` description files).
6. **Settings**: Stored as `settings.json` at repo root (not user config dir). Includes workspace path, GitCode token, email, organizations, skill/knowledge/lesson paths.
7. **UI-logic separation**: `AIAssistant` (ui/components/) is a pure UI widget that emits signals; business logic lives in `start_work.py`. `ClaudeAIClient` has zero Qt imports.
8. **AI 输出架构**：
   - 输出 Dock（AI 输出 / Log / 终端 / 代码编辑器）**只在「开始工作」界面显示**。`MainWindow._on_menu_changed(index)` 里按 `index == 0` 控制 `_output_docks` 的 `setVisible`，其它界面不做布局考虑。
   - 「开始工作」的 AI 输出**按项目持久化**：`core/ai_output.py` 提供 `ai_output_path` / `read_ai_output` / `append_ai_output`，文件为 `<项目>/.workbuddy/ai_out.md`。切换项目时 `StartWorkPanel` 在 `load_project()` **之前** emit `project_loaded(project_dir)` → `MainWindow._on_project_loaded` 重新加载该文件到 AI 输出 Dock；之后每次 AI 工作把分析过程追加写入。
   - **SKILL 管理的 AI 输出独立**：SKILL 面板自带底部 `skill_ai_output`（MarkdownPreview），AI 分析经 `run_ai(output_widget=self.skill_ai_output)` 路由到它，不进入开始工作的 AI 输出 Dock、不写 ai_out.md。`run_ai` 的 `output_widget=None` 时走默认（开始工作）AI 输出。
   - `MainWindow._ai_output_target` 保存本次 `run_ai` 的输出目标；`_handle_ai_output/_handle_ai_error/_handle_ai_finished/_handle_ai_usage/_handle_task_list/_handle_ask_user` 统一用 `target = self._ai_output_target or self.ai_output`，只有 `target is self.ai_output` 时才做文件持久化 + Dock 提升。
   - **工具差异（`tool_diff(id)` 子类型）**：`core/ai_module/message_handler.py` 的 `handle_user_message` 从 `UserMessage.tool_use_result` 提取 Edit/MultiEdit（`oldString/newString`）与 Write（`type=create`/`content`）的文件修改，用 `difflib.unified_diff` 生成差异（去掉 `---/+++` 文件名行、上限 150 行），以 `tool_diff(tool_use_id)` 子类型发射；`_handle_ai_output` 路由到 `MarkdownPreview.append_action_diff` 做彩色渲染（`@@` 蓝、`+` 绿、`-` 红，默认展开，summary 复用调用占位符）。非文件修改工具仍走通用 `tool_result(id)`。
   - **思考过程**：`ThinkingBlock` 以 `thinking` 子类型发射，`_handle_ai_output` 渲染为逐行 `>` 前缀的引用块（多段保持在一个块内），并随普通输出一起持久化到 ai_out.md。

### UI Layout

- **Left sidebar**: Fixed menu (开始工作, 工作产出, 库管理, SKILL管理, 设置)
- **Top**: Toolbar
- **Center**: Main work area (Dock-based layout with `QDockWidget`, supports nesting and tabbing)
- **Bottom**: Output panel (tabs: Command/WSL/PowerShell, Log, AI Output) — 仅在「开始工作」界面显示（见 Key Design Decisions #8）
- **Floating**: `FloatingAIWindow` — draggable AI assistant window with frameless window hint

### Key Modules

| Module | Purpose |
|---|---|
| `core/ai_output.py` | Per-project AI output persistence — path/read/append of `<项目>/.workbuddy/ai_out.md` (纯逻辑，无 Qt) |
| `core/schedule_parser.py` | Parse and modify schedule.md — update status, add comments, modify content by step name |
| `core/gitcode_api.py` | GitCode SDK wrapper — sync/async repos, MRs with filters (state, date range, author) |
| `core/ai_module/` | Claude Agent SDK integration — threaded async runtime, message dispatch, session management |
| `core/ai_module/task_queue.py` | Thread-safe task queue fed by PostToolUse hook, emits full snapshots to UI |
| `core/skill_manager.py` | Discover SKILLs, sync `skill_list.json` with actual files, AI-generated descriptions |
| `core/project_manager.py` | Create/select/load projects, manage `.workbuddy/` directory |
| `core/knowledge_base/` | ChromaDB vector search for file summaries, scanner, summarizer |
| `ui/terminal_widget.py` | Embedded PowerShell and WSL terminals with Tab completion |
| `ui/markdown_preview.py` | QWebEngineView-based Markdown renderer with code block execution buttons and structured list |
| `ui/floating_ai_window.py` | Frameless draggable AI assistant window |
| `utils/async_worker.py` | QThread + asyncio bridge for running coroutines off the UI thread |

## Terminal Implementation Notes

The application embeds two interactive terminals via `QProcess`:
- **PowerShell**: Launched with `powershell.exe -NoLogo -NoExit -Command -`. Tab key inserts 4 spaces.
- **WSL**: Launched with `wsl.exe bash -i`. Output goes through ANSI/OSC escape sequence stripping (`_remove_ansi_escapes`, `_remove_osc_sequences`) and WSL startup noise filtering (`_filter_wsl_startup_noise`) before display.

Both terminals use `TerminalWidget` which implements custom key event filtering for terminal-like input (arrow keys, home/end, backspace, Ctrl+C to terminate).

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
