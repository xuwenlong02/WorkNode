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

**Task tracking**: `TaskTracker` (in `core/ai_module/task_tracker.py`) hooks into SDK `PostToolUse` events for TaskCreate/TaskUpdate/TaskList tools, maintains an in-memory `dict[str, StructuredListItem]`, and refreshes `MarkdownPreview`. It depends on `ui.markdown_preview.StructuredListItem`.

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
2. **GitCode API**: Uses `gitcode-api` SDK (v5) at `api.gitcode.com/api/v5`, not raw REST. Organization names are normalized (strips URL prefix, trailing slash). Supports both sync (`GitCode`) and async (`AsyncGitCode`) clients.
3. **AI integration**: `claude-agent-sdk` replaces the former `subprocess.Popen` CLI approach. Session continuity via `session_id` + `resume` flag. Supports `fork_session` for branching conversations. Tool hooks allow intercepting `PostToolUse` events.
4. **Project storage**: Each project is a directory under the configured workspace path. WorkBuddy metadata lives in a `.workbuddy/` subdirectory:
   - `schedule.md` — the project schedule/plan file
   - `output/` — AI-generated outputs and reports
   - `results/` — command execution results (timestamped `.md` files)
   - `session_id.txt` — per-project Claude session ID for AI continuity
5. **Shared config**: Application-wide `.workbuddy/` directory (at repo root) stores shared AI analysis results (e.g., `skills/` directory with per-SKILL `.md` description files).
6. **Settings**: Stored as `settings.json` at repo root (not user config dir). Includes workspace path, GitCode token, email, organizations, skill/knowledge/lesson paths.
7. **UI-logic separation**: `AIAssistant` (ui/components/) is a pure UI widget that emits signals; business logic lives in `start_work.py`. `ClaudeAIClient` has zero Qt imports.

### UI Layout

- **Left sidebar**: Fixed menu (开始工作, 工作产出, 库管理, SKILL管理, 设置)
- **Top**: Toolbar
- **Center**: Main work area (Dock-based layout with `QDockWidget`, supports nesting and tabbing)
- **Bottom**: Output panel (tabs: Command/WSL/PowerShell, Log, AI Output) — hideable
- **Floating**: `FloatingAIWindow` — draggable AI assistant window with frameless window hint

### Key Modules

| Module | Purpose |
|---|---|
| `core/schedule_parser.py` | Parse and modify schedule.md — update status, add comments, modify content by step name |
| `core/gitcode_api.py` | GitCode SDK wrapper — sync/async repos, MRs with filters (state, date range, author) |
| `core/ai_module/` | Claude Agent SDK integration — threaded async runtime, message dispatch, session management |
| `core/ai_module/task_tracker.py` | Track TaskCreate/Update/List events from AI, drive MarkdownPreview UI |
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
