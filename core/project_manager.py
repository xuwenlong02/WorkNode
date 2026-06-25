"""项目管理模块 - 创建、选择、加载项目"""

import os
import shutil
import subprocess
import uuid
from typing import Optional

from models.data_models import Project
from core.schedule_parser import parse_schedule
from utils.helpers import ensure_dir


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
    # 3. 回退到 bare "claude"，让 subprocess 尝试解析
    return ["claude"]


def create_project(name: str, url: str, workspace_dir: str, schedule_content: str) -> Optional[Project]:
    """
    创建新项目：
    1. 在 workspace_dir 下创建项目目录（不自动 git clone）
    2. 创建 .workbuddy 目录
    3. 在 .workbuddy 内创建 output 子目录（存放AI产出）
    4. 生成 session_id 并写入 .workbuddy/session_id.txt
    5. 写入 schedule.md
    6. 返回 Project 对象
    """
    project_dir = os.path.join(workspace_dir, name)

    # 如果目录已存在则直接复用
    if not os.path.exists(project_dir):
        os.makedirs(project_dir, exist_ok=True)

    # 创建 .workbuddy 目录
    wb_dir = os.path.join(project_dir, ".workbuddy")
    ensure_dir(wb_dir)

    # 创建 output 子目录（存放AI工作产出）
    output_dir = os.path.join(wb_dir, "output")
    ensure_dir(output_dir)

    # 生成 session_id 并持久化
    session_id = str(uuid.uuid4())
    session_file = os.path.join(wb_dir, "session_id.txt")
    with open(session_file, "w", encoding="utf-8") as f:
        f.write(session_id)

    # 执行 claude 初始化，为该项目创建工作目录和会话上下文
    # 传入设置中的知识库、SKILL、经验库路径，让 AI 写入 CLAUDE.md
    from config.settings import load_settings
    settings = load_settings()
    _init_claude_session(
        project_dir,
        session_id,
        skill_path=settings.skill_path,
        knowledge_path=settings.knowledge_path,
        lesson_path=settings.lesson_path,
    )

    # 写入 schedule.md
    schedule_path = os.path.join(wb_dir, "schedule.md")
    with open(schedule_path, "w", encoding="utf-8") as f:
        f.write(schedule_content)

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


def load_project(project_dir: str) -> Optional[Project]:
    """加载已有项目，检查并补齐缺失的 CLAUDE.md、session_id 和 output 目录"""
    name = os.path.basename(project_dir)
    wb_dir = os.path.join(project_dir, ".workbuddy")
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
        import uuid
        session_id = str(uuid.uuid4())
        try:
            with open(session_file, "w", encoding="utf-8") as f:
                f.write(session_id)
        except Exception:
            pass

    # 确保 output 目录存在
    output_dir = os.path.join(wb_dir, "output")
    ensure_dir(output_dir)

    # 检查 CLAUDE.md 是否存在，不存在则重新执行初始化
    claude_md_path = os.path.join(project_dir, "CLAUDE.md")
    if not os.path.exists(claude_md_path):
        from config.settings import load_settings
        settings = load_settings()
        _init_claude_session(
            project_dir,
            session_id,
            skill_path=settings.skill_path,
            knowledge_path=settings.knowledge_path,
            lesson_path=settings.lesson_path,
        )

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
    on_finished: Optional[Callable[[bool, str], None]] = None,
) -> None:
    """
    异步执行 claude 初始化命令，为项目创建工作目录和会话上下文。
    使用 --session-id 参数启动新会话，让 claude 识别并初始化该项目目录。
    同时指示 AI 生成项目的 CLAUDE.md 文件，包含知识库、SKILL、经验库路径。

    此函数在后台线程中执行，不会阻塞调用方。
    """
    import threading

    def _run() -> None:
        context_parts = [
            f"请初始化项目工作目录: {project_dir}。",
            "这是该项目的专属 Claude 会话，后续所有 AI 协助都将在此会话上下文中进行。",
            "",
            "请为该项目创建一个 CLAUDE.md 文件（放在项目根目录），内容要求如下：",
            "1. 项目概述和工作目标",
            "2. 技术栈和关键信息",
        ]

        if knowledge_path and os.path.isdir(knowledge_path):
            context_parts.append(f"3. 知识库路径: {knowledge_path}（包含项目可参考的文档）")
        if skill_path and os.path.isdir(skill_path):
            context_parts.append(f"4. SKILL 路径: {skill_path}（包含可用的技能工具）")
        if lesson_path and os.path.isdir(lesson_path):
            context_parts.append(f"5. 经验库路径: {lesson_path}（包含历史经验教训）")

        context_parts.extend([
            "",
            "如果上述路径存在，请在 CLAUDE.md 中列出这些路径的具体子目录或文件清单，",
            "方便后续 AI 协助时快速定位资源。",
            "CLAUDE.md 应该简洁但信息完整，作为该项目的 AI 上下文指南。",
        ])

        init_prompt = "\n".join(context_parts)
        cmd = _get_claude_cmd() + [
            "-p", init_prompt,
            "--session-id", session_id,
            "--allowedTools", "Bash,Read,Write,Glob,Grep",
        ]
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=120,
                encoding="utf-8",
                errors="replace",
            )
            if result.returncode != 0:
                msg = f"Claude 初始化警告: {result.stderr}"
                print(msg)
                if on_finished:
                    on_finished(False, msg)
                return
            msg = f"Claude 初始化成功: {project_dir}"
            print(msg)
            if on_finished:
                on_finished(True, msg)
        except FileNotFoundError:
            msg = "警告: 未找到 claude 命令，请确保已安装 Claude CLI。跳过初始化。"
            print(msg)
            if on_finished:
                on_finished(False, msg)
        except subprocess.TimeoutExpired:
            msg = "警告: Claude 初始化超时（120秒）。跳过初始化。"
            print(msg)
            if on_finished:
                on_finished(False, msg)
        except Exception as e:
            msg = f"Claude 初始化异常: {e}"
            print(msg)
            if on_finished:
                on_finished(False, msg)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()


def list_projects(workspace_dir: str) -> list[str]:
    """列出工作目录下的所有项目（目录名）"""
    if not os.path.isdir(workspace_dir):
        return []
    projects = []
    for name in os.listdir(workspace_dir):
        full_path = os.path.join(workspace_dir, name)
        if os.path.isdir(full_path):
            wb_dir = os.path.join(full_path, ".workbuddy")
            if os.path.isdir(wb_dir):
                projects.append(name)
    return sorted(projects)
