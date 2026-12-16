"""项目管理模块 - 创建、选择、加载项目"""

import os
import shutil
import subprocess
import threading
import uuid
from typing import Callable, Optional

from models.data_models import Project
from core.project.schedule_parser import parse_schedule
from utils.helpers import ensure_dir, to_posix_path

# 哨兵文件：目录被「代码编辑器→设置基目录」当作独立项目空间打开时写入
# `<dir>/.worknode/.base_dir_project`，`list_projects` 据此把它从项目列表中剔除，
# 保证基目录项目「不加载到项目列表」。
BASE_DIR_PROJECT_SENTINEL = ".base_dir_project"

def migrate_legacy_meta_dir(project_dir: str) -> None:
    """旧版元数据目录 `.workbuddy` → `.worknode` 就地迁移（幂等、best-effort）。

    旧版本创建的项目带的是 `.workbuddy/`；检测到旧目录且新目录不存在时整体
    重命名，schedule.md / session_id / sessions / ai_out / usage 等全部随之保留。
    目录被占用等 OSError 静默跳过（下次打开再试），绝不影响调用方。
    """
    old = os.path.join(project_dir, ".workbuddy")
    new = os.path.join(project_dir, ".worknode")
    if not os.path.isdir(old) or os.path.exists(new):
        return
    try:
        os.rename(old, new)
    except OSError:
        pass


def _ensure_product_dirs(wb_dir: str) -> None:
    """确保工作产出目录存在（幂等、best-effort）。

    `.worknode/docs/{requirements,design,artifacts}` 三类文档目录 +
    `.worknode/diagrams/` 图产物目录（archify IR/HTML）。建目录失败由
    ``ensure_dir``/OSError 静默兜底（页面 ``set_project`` 另有 makedirs
    自愈，双保险覆盖存量项目）。
    """
    docs = os.path.join(wb_dir, "docs")
    for kind in ("requirements", "design", "artifacts"):
        try:
            os.makedirs(os.path.join(docs, kind), exist_ok=True)
        except OSError:
            pass
    try:
        os.makedirs(os.path.join(wb_dir, "diagrams"), exist_ok=True)
    except OSError:
        pass


def default_schedule():
    """Seed the same headings shown on the project canvas."""
    from core.project.workflow_policy import INITIAL_WORKFLOW, project_schedule
    return project_schedule('', INITIAL_WORKFLOW)


def _ensure_schedule(project_dir, schedule_path, content=''):
    """Initialize the notebook from this project's actual policy, once."""
    if os.path.exists(schedule_path):
        return
    from core.project.workflow_policy import initialize_project_workflow, project_schedule
    source = initialize_project_workflow(project_dir)
    if not content.strip() or content.strip() == default_schedule().strip():
        content = project_schedule('', source)
    with open(schedule_path, 'x', encoding='utf-8') as stream:
        stream.write(content)


def _get_claude_cmd() -> list[str]:
    """获取 claude 命令的完整路径，支持 Windows .cmd 包装器"""
    # 1. 优先查找 claude.cmd（Windows npm 全局安装）
    claude_cmd = shutil.which("claude.cmd")
    if claude_cmd:
        return [claude_cmd]
    # 2. 查找 claude（Unix / Git Bash）
    claude_exe = shutil.which("claude")
    if claude_exe:
        return [claude_exe]
    # 3. 回退到 bare "claude"
    return ["claude"]


def create_project(
    name: str,
    url: str,
    workspace_dir: str,
    schedule_content: str,
    on_log: Optional[Callable[[str], None]] = None,
) -> Optional[Project]:
    """
    创建新项目：
    1. 在 workspace_dir 下创建项目目录（不自动 git clone）
    2. 创建 .worknode 目录
    3. 在 .worknode 内创建 output 子目录（存放AI产出）
    4. 生成 session_id 并写入 .worknode/session_id.txt
    5. 写入 schedule.md
    6. 异步初始化 Claude 会话并生成 CLAUDE.md
    7. 返回 Project 对象
    """
    project_dir = os.path.join(workspace_dir, name)

    # 如果目录已存在则直接复用
    if not os.path.exists(project_dir):
        os.makedirs(project_dir, exist_ok=True)

    # 创建 .worknode 目录（目录里若有旧版 .workbuddy 则先整体迁移）
    migrate_legacy_meta_dir(project_dir)
    wb_dir = os.path.join(project_dir, ".worknode")
    ensure_dir(wb_dir)

    # 创建 output 子目录（存放AI工作产出）
    output_dir = os.path.join(wb_dir, "output")
    ensure_dir(output_dir)
    _ensure_product_dirs(wb_dir)

    # 生成 session_id 并持久化
    session_id = str(uuid.uuid4())
    session_file = os.path.join(wb_dir, "session_id.txt")
    with open(session_file, "w", encoding="utf-8") as f:
        f.write(session_id)

    schedule_path = os.path.join(wb_dir, "schedule.md")
    _ensure_schedule(project_dir, schedule_path, schedule_content)

    # 异步初始化 Claude 会话
    from config.settings import load_settings
    settings = load_settings()
    _init_claude_session(
        project_dir,
        session_id,
        skill_path=settings.skill_path,
        knowledge_path=settings.knowledge_path,
        lesson_path=settings.lesson_path,
        on_log=on_log,
    )

    # 解析并返回 Project
    project = Project(
        name=name,
        url=url,
        local_path=project_dir,
        schedule_path=schedule_path,
        session_id=session_id,
    )
    project.root_step = parse_schedule(schedule_path)
    return project


def clone_project_repo(project_dir: str, url: str) -> bool:
    """
    为已有项目执行 git clone（或 git pull）。
    如果目录为空则 clone，否则尝试 pull。
    """
    if not url:
        return False

    try:
        # 检查是否已有 .git 目录
        git_dir = os.path.join(project_dir, ".git")
        if os.path.isdir(git_dir):
            result = subprocess.run(
                ["git", "-C", project_dir, "pull"],
                capture_output=True,
                text=True,
                timeout=300,
            )
            if result.returncode != 0:
                print(f"Git pull 失败: {result.stderr}")
                return False
            return True
        else:
            # 目录非空时不能 clone，需要清空或让用户处理
            if os.listdir(project_dir):
                print("项目目录非空，无法直接 clone。请手动清空目录后重试。")
                return False
            result = subprocess.run(
                ["git", "clone", url, project_dir],
                capture_output=True,
                text=True,
                timeout=300,
            )
            if result.returncode != 0:
                print(f"Git clone 失败: {result.stderr}")
                return False
            return True
    except (subprocess.TimeoutExpired, FileNotFoundError) as e:
        print(f"Git 操作异常: {e}")
        return False


def _write_placeholder_claude_md(project_dir: str) -> None:
    """写一份最简 CLAUDE.md（存在则跳过）。

    仅用于「基目录项目」首次打开时给 `load_project` 一个可用的 CLAUDE.md 占位，
    避免 load_project 因 CLAUDE.md 缺失再次触发 `_init_claude_session` 的 CLI
    子进程扫描（双重初始化）。真正的完整模板与 claude 扫描由 `_init_claude_session`
    后台线程覆盖写入（见 ensure_project）。
    """
    claude_md_path = os.path.join(project_dir, "CLAUDE.md")
    if os.path.exists(claude_md_path):
        return
    content = (
        "# CLAUDE.md\n\n"
        "## 项目概述\n"
        f"项目路径: {project_dir}\n\n"
        "## 备注\n"
        "此文件由 WorkNode 自动生成，用于指导 AI 协助。\n"
    )
    try:
        with open(claude_md_path, "w", encoding="utf-8") as f:
            f.write(content)
    except Exception:
        pass


def ensure_project(
    project_dir: str,
    on_log: Optional[Callable[[str], None]] = None,
    *, initialize_ai: bool = True,
) -> Optional[Project]:
    """把任意目录作为「独立项目空间」打开（幂等，注册进项目列表除外）。

    与 create_project 不同：它不要求目录在 workspace_dir 下，也不把目录加入
    项目列表（写入 `.worknode/.base_dir_project` 哨兵，让 list_projects 过滤掉）。
    若目录已有 `.worknode/` 契约则复用（保留 schedule.md / session_id / settings.yaml /
    CLAUDE.md，不重建），缺什么补什么 —— 因此重开同一目录 = 重新加载同一独立项目。
    """
    if not project_dir or not os.path.isdir(project_dir):
        return None

    wb_dir = os.path.join(project_dir, ".worknode")
    migrate_legacy_meta_dir(project_dir)
    ensure_dir(wb_dir)
    ensure_dir(os.path.join(wb_dir, "output"))
    _ensure_product_dirs(wb_dir)

    # session_id 复用不重建（保住 AI 会话续接）
    session_file = os.path.join(wb_dir, "session_id.txt")
    if not os.path.exists(session_file):
        try:
            with open(session_file, "w", encoding="utf-8") as f:
                f.write(str(uuid.uuid4()))
        except Exception:
            pass
    session_id = ""
    try:
        with open(session_file, "r", encoding="utf-8") as f:
            session_id = f.read().strip()
    except Exception:
        pass

    # 缺省 schedule.md（仅当不存在）
    schedule_path = os.path.join(wb_dir, "schedule.md")
    _ensure_schedule(project_dir, schedule_path)

    # 缺省 AI 配置 settings.yaml（仅当不存在）—— 让「独立环境变量 / AI 配置」生效
    # （start_work 侧只有 cfg_file_exists 时才把 env_vars 等注入 run_ai）
    from core.ai_module.ai_config import project_config_path
    cfg_path = project_config_path(project_dir)
    if not os.path.exists(cfg_path):
        try:
            with open(cfg_path, "w", encoding="utf-8") as f:
                f.write("# 该目录作为独立项目空间的 AI 配置（默认，可在 AI 配置页编辑）\n")
        except Exception:
            pass

    # 哨兵：标记为「基目录项目」= 永不进入项目列表
    sentinel = os.path.join(wb_dir, BASE_DIR_PROJECT_SENTINEL)
    if not os.path.exists(sentinel):
        try:
            with open(sentinel, "w", encoding="utf-8") as f:
                f.write("")
        except Exception:
            pass

    _ensure_project_guidance(project_dir, session_id, on_log, initialize_ai=initialize_ai)

    return load_project(project_dir, on_log=on_log, initialize_ai=initialize_ai)


def _ensure_project_guidance(project_dir, session_id, on_log, *, initialize_ai):
    """Separate file initialization from an optional model scan of the project."""
    if os.path.exists(os.path.join(project_dir, 'CLAUDE.md')):
        return
    _write_placeholder_claude_md(project_dir)
    if initialize_ai:
        from config.settings import load_settings
        settings = load_settings()
        _init_claude_session(project_dir, session_id, skill_path=settings.skill_path,
            knowledge_path=settings.knowledge_path, lesson_path=settings.lesson_path, on_log=on_log)


def load_project(
    project_dir: str,
    on_log: Optional[Callable[[str], None]] = None,
    *, initialize_ai: bool = True,
) -> Optional[Project]:
    """加载已有项目，检查并补齐缺失的 CLAUDE.md、session_id 和 output 目录"""
    name = os.path.basename(project_dir)
    migrate_legacy_meta_dir(project_dir)
    wb_dir = os.path.join(project_dir, ".worknode")
    schedule_path = os.path.join(wb_dir, "schedule.md")

    if not os.path.exists(schedule_path):
        return None

    # 读取 session_id（如果存在）
    session_id = ""
    session_file = os.path.join(wb_dir, "session_id.txt")
    if os.path.exists(session_file):
        try:
            with open(session_file, "r", encoding="utf-8") as f:
                session_id = f.read().strip()
        except Exception:
            pass

    # 如果 session_id 不存在，生成一个新的
    if not session_id:
        session_id = str(uuid.uuid4())
        try:
            with open(session_file, "w", encoding="utf-8") as f:
                f.write(session_id)
        except Exception:
            pass

    from core.ai_module.ai_config import load_config
    from core.project.workflow_policy import sync_project_schedule, upgrade_project_workflow
    try:
        context = load_config(project_dir).project_context
        sync_project_schedule(schedule_path, context)
        upgrade_project_workflow(project_dir, context)
    except (OSError, ValueError) as error:
        if on_log:
            on_log(f'项目流程未同步到任务树：{error}')

    # 确保 output 目录存在
    output_dir = os.path.join(wb_dir, "output")
    ensure_dir(output_dir)
    _ensure_product_dirs(wb_dir)

    _ensure_project_guidance(project_dir, session_id, on_log, initialize_ai=initialize_ai)

    project = Project(
        name=name,
        url="",
        local_path=project_dir,
        schedule_path=schedule_path,
        session_id=session_id,
    )
    project.root_step = parse_schedule(schedule_path)
    return project


def _init_claude_session(
    project_dir: str,
    session_id: str,
    skill_path: str = "",
    knowledge_path: str = "",
    lesson_path: str = "",
    on_log: Optional[Callable[[str], None]] = None,
) -> None:
    """
    异步执行 claude 初始化命令，为项目创建工作目录和会话上下文。
    使用 --session-id 参数启动新会话，让 claude 识别并初始化该项目目录。
    同时指示 AI 生成项目的 CLAUDE.md 文件，包含知识库、SKILL 路径。
    lesson_path 保留调用兼容；经验模板只供本地插件，不写入 AI 项目说明。

    此函数在后台线程中执行，不会阻塞调用方。
    通过 on_log 回调实时输出执行过程和状态。
    """

    def _log(msg: str) -> None:
        if on_log:
            on_log(msg)
        else:
            print(msg)

    def _run() -> None:
        # 下方 isdir 检查在 to_posix_path 重绑定**之前**先读 skill_path：
        # 闭包内一旦赋值即整函数局部，少了 nonlocal 会先撞
        # UnboundLocalError（真机报过：初始化线程死在首行 isdir 检查）
        nonlocal skill_path

        # 1. 首先生成基础 CLAUDE.md（由 Python 直接写入）
        lines = [
            "# CLAUDE.md",
            "",
            "## 项目概述",
            f"项目路径: {project_dir}",
            "",
            "## 技术栈和关键信息",
            "- 待补充",
            "",
            "## 知识库使用说明",
            "当遇到未知问题（如鸿蒙接口、API文档等）时，请优先查询知识库。",
            "知识库路径和相关文件见下方。",
            "",
        ]

        if knowledge_path and os.path.isdir(knowledge_path):
            lines.append("## 知识库")
            lines.append(f"路径: {knowledge_path}")
            try:
                entries = os.listdir(knowledge_path)
                if entries:
                    lines.append("文件清单:")
                    for entry in entries[:20]:
                        lines.append(f"  - {entry}")
            except Exception:
                pass
            lines.append("")

        if skill_path and os.path.isdir(skill_path):
            lines.append("## SKILL 路径")
            lines.append(f"路径: {skill_path}")
            try:
                entries = os.listdir(skill_path)
                if entries:
                    lines.append("文件清单:")
                    for entry in entries[:20]:
                        lines.append(f"  - {entry}")
            except Exception:
                pass
            lines.append("")

        # 添加 schedule.md 标记说明（AI 处理工作流时需要了解的规则）
        lines.extend([
            "## WorkNode 标记说明",
            "",
            "本工作空间使用 `schedule.md` 保存笔记、任务和可执行经验。AI 在协助处理时，请注意以下标记规则：",
            "",
            "| 标记 | 含义 | 处理方式 |",
            "|---|---|---|",
            "| `@STATUS <状态>` | 步骤状态（未开始/正在进行/已完成/阻塞）| 可忽略，仅用于状态跟踪 |",
        ])
        if skill_path:
            skill_path = to_posix_path(skill_path)
            lines.append(f"| `@SKILLS name1,name2` | 该步骤需要的 SKILL | 加载对应技能文件：`{skill_path}/{{name1}}/SKILL.md` |")
        else:
            lines.append("| `@SKILLS name1,name2` | 该步骤需要的 SKILL | 加载对应技能文件：`{skill_path}/{name1}/SKILL.md` |")
        lines.extend([
            "| `@OUTPUT filename` | 产出文件路径 | 将分析结果或报告写入该文件（通常用 markdown 格式） |",
            "| `> text` | 评论/备注 | 可忽略，仅用于人工记录 |",
            "",
        ])

        # 知识库说明
        if knowledge_path and os.path.isdir(knowledge_path):
            lines.extend([
                "## 知识库参考",
                "",
                f"路径: {knowledge_path}",
                "- 如果查询鸿蒙接口说明或其他未知内容，可以查询知识库。",
                "",
            ])

        lines.extend([
            "## 备注",
            "此文件由 WorkNode 自动生成，用于指导 AI 协助。",
        ])

        # 写入 CLAUDE.md
        claude_md_path = os.path.join(project_dir, "CLAUDE.md")
        try:
            with open(claude_md_path, "w", encoding="utf-8") as f:
                f.write("\n".join(lines))
            _log(f"[初始化] CLAUDE.md 已生成: {claude_md_path}")
        except Exception as e:
            _log(f"[初始化] 生成 CLAUDE.md 失败: {e}")

        # 2. 启动 Claude 会话进行初始化（使用 --session-id 创建新会话）
        init_prompt = (
            f"请初始化项目工作目录: {project_dir}。"
            "这是该项目的专属 Claude 会话，后续所有 AI 协助都将在此会话上下文中进行。"
            "请扫描项目代码，完善 CLAUDE.md 中的技术栈和关键信息。"
        )
        cmd = _get_claude_cmd() + [
            "-p", init_prompt,
            "--session-id", session_id,
            "--allowedTools", "Read", "Write", "Glob", "Grep", "Bash(git:*)",
        ]

        _log(f"[初始化] 启动 Claude 会话: {session_id}")
        _log(f"[初始化] 命令: {' '.join(cmd)}")

        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
                cwd=project_dir,
            )

            # 实时读取 stdout
            if process.stdout:
                for line in iter(process.stdout.readline, ""):
                    if line:
                        _log(f"[Claude] {line.rstrip()}")

            # 读取 stderr
            if process.stderr:
                for line in iter(process.stderr.readline, ""):
                    if line:
                        _log(f"[Claude 错误] {line.rstrip()}")

            process.wait()
            if process.returncode == 0:
                _log(f"[初始化] Claude 初始化成功: {project_dir}")
            else:
                _log(f"[初始化] Claude 初始化失败，退出码: {process.returncode}")
        except FileNotFoundError:
            _log("[初始化] 警告: 未找到 claude 命令，请确保已安装 Claude CLI。跳过初始化。")
        except subprocess.TimeoutExpired:
            _log("[初始化] 警告: Claude 初始化超时（120秒）。跳过初始化。")
        except Exception as e:
            _log(f"[初始化] Claude 初始化异常: {e}")

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()


def list_projects(workspace_dir: str) -> list[str]:
    """列出工作目录下的所有项目（目录名）。

    排除被「设置基目录」当作独立项目空间打开的目录（.worknode/.base_dir_project
    哨兵），保证基目录项目不加载到项目列表，只在用户主动「设置基目录」时才当作
    独立项目对待。
    """
    if not os.path.isdir(workspace_dir):
        return []
    projects = []
    for name in os.listdir(workspace_dir):
        full_path = os.path.join(workspace_dir, name)
        if os.path.isdir(full_path):
            migrate_legacy_meta_dir(full_path)
            wb_dir = os.path.join(full_path, ".worknode")
            if os.path.isdir(wb_dir):
                sentinel = os.path.join(wb_dir, BASE_DIR_PROJECT_SENTINEL)
                if os.path.exists(sentinel):
                    continue  # 基目录项目：不进项目列表
                projects.append(name)
    return sorted(projects)
