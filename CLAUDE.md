# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

WorkBuddy is a PyQt6 desktop application that helps manage development workflows, GitCode repositories, PRs, SKILLs, and knowledge bases. The user's work involves many processes that are error-prone, so this tool provides reminders, progress tracking, AI assistance, and output management.

## Tech Stack

- **Python 3.14** on Windows 10
- **PyQt6** for the desktop UI
- **requests** for GitCode API (GitLab v4 compatible)
- **markdown** library for parsing `schedule.md` files
- Virtual environment at `.venv/` (created with `python -m venv .venv`)

## Commands

```bash
# Activate virtual environment (Windows)
.venv\Scripts\activate

# Install dependencies
.venv\Scripts\pip.exe install -r requirements.txt

# Run the application
.venv\Scripts\python.exe main.py
```

## Architecture

The application follows a layered architecture:

- **`main.py`** — Entry point, initializes QApplication and main window
- **`ui/`** — All PyQt6 UI components (main window, panels, dialogs)
- **`core/`** — Business logic (project management, schedule parsing, AI module, GitCode API, SKILL management)
- **`models/`** — Data classes and models
- **`config/`** — Settings persistence (JSON-based config file)
- **`utils/`** — Helper utilities

### Key Design Decisions

1. **schedule.md format**: `#` = level-1 step, `##` = level-2 substep, `###` = level-3 step. Special markers:
   - `@STATUS <状态>` — step status (未开始/正在进行/已完成/阻塞)
   - `@SKILLS <skill1,skill2>` — skills used in this step
   - `@LESSON <text>` — lessons learned / experience notes
   - `@OUTPUT <path>` — output file paths for this step
   - `> <text>` — comments
   Everything else is work content.
2. **GitCode API**: Compatible with GitLab v4 API at `https://gitcode.net/api/v4`. Auth via `PRIVATE-TOKEN` header (not Bearer).
3. **AI integration**: Calls `claude` CLI via `subprocess.Popen`, captures stdout/stderr in real-time for display in the output panel. Supports `--session-id` and `--resume` for per-project AI session continuity.
4. **Project storage**: Each project is a directory under the configured workspace path. WorkBuddy metadata lives in a `.workbuddy/` subdirectory within each project, which contains:
   - `schedule.md` — the project schedule/plan file
   - `output/` — AI-generated outputs and reports
   - `session_id.txt` — per-project Claude session ID for AI continuity
   
   On project creation (`core/project_manager.py:create_project`), `_init_claude_session()` runs `claude -p "..." --session-id <uuid>` to initialize the Claude CLI session for that project directory.
5. **Shared config**: Application-wide `.workbuddy/` directory (at repo root) stores shared AI analysis results (e.g., `skills/`).
6. **Settings**: Stored as JSON in the user's config directory, including workspace path, GitCode token, email, organizations.

### UI Layout

- **Left sidebar**: Fixed menu (开始工作, 工作产出, 库管理, SKILL管理, 设置)
- **Top**: Toolbar
- **Center**: Main work area (stacked widget, switches by menu selection)
- **Bottom**: Output panel (tabs: Command/WSL/PowerShell, Log, AI Output) — hideable

### Key Modules

| Module | Purpose |
|---|---|
| `core/schedule_parser.py` | Parse and modify schedule.md — update status, add comments, modify content by step name |
| `core/gitcode_api.py` | GitCode REST API — list repos in org, list MRs with filters (state, date range, author) |
| `core/ai_module.py` | Execute `claude` CLI with SKILL context, provide callback for streaming output |
| `core/skill_manager.py` | Discover SKILLs, sync `skill_list.json` with actual files, AI-generated descriptions |
| `core/project_manager.py` | Create/select/load projects, clone repos, manage `.workbuddy/` directory |
