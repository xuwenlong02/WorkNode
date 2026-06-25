"""AI 调用模块 - 通过 claude 命令行完成任务"""

import shutil
import subprocess
import threading
from typing import Callable, Optional


def _get_claude_cmd() -> list[str]:
    """获取 claude 命令的完整路径，支持 Windows .cmd 包装器"""
    claude_cmd = shutil.which("claude.cmd")
    if claude_cmd:
        return [claude_cmd]
    claude_exe = shutil.which("claude")
    if claude_exe:
        return [claude_exe]
    return ["claude"]


def run_claude(
    prompt: str,
    skill_path: Optional[str] = None,
    session_id: Optional[str] = None,
    resume: bool = False,
    on_output: Optional[Callable[[str], None]] = None,
    on_error: Optional[Callable[[str], None]] = None,
    on_finished: Optional[Callable[[int], None]] = None,
) -> None:
    """
    异步调用 claude 命令行。

    Args:
        prompt: 用户提示
        skill_path: SKILL 文件路径（可选）
        session_id: Claude 会话 ID，用于保持同一个项目的 AI 会话上下文
        resume: 是否使用 --resume 参数恢复会话（需要配合 session_id）
        on_output: stdout 回调
        on_error: stderr 回调
        on_finished: 完成回调（传入 returncode）
    """
    cmd = _get_claude_cmd() + ["-p", prompt]

    if skill_path:
        cmd.extend(["--skill", skill_path])

    if session_id:
        if resume:
            cmd.extend(["--resume", session_id])
        else:
            cmd.extend(["--session-id", session_id])

    def _run() -> None:
        try:
            process = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                bufsize=1,
            )
            # 实时读取 stdout
            if process.stdout:
                for line in iter(process.stdout.readline, ""):
                    if on_output:
                        on_output(line)
            # 读取 stderr
            if process.stderr:
                for line in iter(process.stderr.readline, ""):
                    if on_error:
                        on_error(line)
            process.wait()
            if on_finished:
                on_finished(process.returncode)
        except FileNotFoundError:
            if on_error:
                on_error("错误: 未找到 claude 命令，请确保已安装 Claude CLI\n")
            if on_finished:
                on_finished(-1)
        except Exception as e:
            if on_error:
                on_error(f"AI 执行异常: {e}\n")
            if on_finished:
                on_finished(-1)

    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
