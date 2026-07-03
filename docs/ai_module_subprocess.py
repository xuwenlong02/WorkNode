"""AI 调用模块 - 通过 claude 命令行完成任务

使用 threading + subprocess 实现实时流式输出，
替代 QProcess 方案（QProcess 在 WSL 模式下有兼容性问题）。

线程安全说明：
- stdout/stderr 读取在后台线程中进行
- 输出回调通过 Qt 信号机制投递到主线程，避免 UI 更新线程安全问题
"""

import os
import re as _re
import shlex
import shutil
import subprocess
import threading
from typing import Callable, Optional

from PyQt6.QtCore import QObject, pyqtSignal, QCoreApplication


class _AIOutputBridge(QObject):
    """Qt 信号桥接器：将后台线程的输出安全地投递到主线程"""
    # output_received 信号现在传递 (text, subtype) 两个参数
    output_received = pyqtSignal(str, str)
    error_received = pyqtSignal(str)
    finished_received = pyqtSignal(int)
    session_id_received = pyqtSignal(str)   # 新增：session_id 更新
    status_received = pyqtSignal(str)       # 新增：状态更新（如 requesting）
    usage_received = pyqtSignal(dict)       # 新增：用量统计

    def __init__(self, on_output, on_error, on_finished,
                 on_session_id=None, on_status=None, on_usage=None):
        super().__init__()
        self._on_output = on_output
        self._on_error = on_error
        self._on_finished = on_finished
        self._on_session_id = on_session_id
        self._on_status = on_status
        self._on_usage = on_usage
        # 连接信号到回调（使用 QueuedConnection，确保回调在主线程执行，避免 UI 操作 crash）
        from PyQt6.QtCore import Qt
        if on_output:
            self.output_received.connect(on_output, type=Qt.ConnectionType.QueuedConnection)
        if on_error:
            self.error_received.connect(on_error, type=Qt.ConnectionType.QueuedConnection)
        if on_finished:
            self.finished_received.connect(on_finished, type=Qt.ConnectionType.QueuedConnection)
        if on_session_id:
            self.session_id_received.connect(on_session_id, type=Qt.ConnectionType.QueuedConnection)
        if on_status:
            self.status_received.connect(on_status, type=Qt.ConnectionType.QueuedConnection)
        if on_usage:
            self.usage_received.connect(on_usage, type=Qt.ConnectionType.QueuedConnection)

    def emit_output(self, text: str, subtype: str = ""):
        """从任何线程安全地发射输出信号（带 subtype）"""
        self.output_received.emit(text, subtype)

    def emit_error(self, text: str):
        """从任何线程安全地发射错误信号"""
        self.error_received.emit(text)

    def emit_finished(self, code: int):
        """从任何线程安全地发射完成信号"""
        self.finished_received.emit(code)

    def emit_session_id(self, session_id: str):
        """从任何线程安全地发射 session_id 信号"""
        self.session_id_received.emit(session_id)

    def emit_status(self, status: str):
        """从任何线程安全地发射状态信号"""
        self.status_received.emit(status)

    def emit_usage(self, usage: dict):
        """从任何线程安全地发射 usage 信号"""
        self.usage_received.emit(usage)


# 全局进程实例（单例，避免重复启动）
_process: Optional[subprocess.Popen] = None
# 已启动进程的 PID（用于进程树强制 kill，应对 .cmd 派生的子进程）
_process_pid: Optional[int] = None


def _kill_process_tree(pid: int) -> bool:
    """杀掉进程及其所有子进程（进程树，强制 kill）。

    Windows 上 claude.cmd 会派生 Node 子进程，单杀 .cmd 壳会导致 Node 孤儿进程残留，
    故用 taskkill /T /F 杀整棵树。非 Windows 用 pkill -P。
    """
    import sys
    try:
        if sys.platform == "win32":
            # /T 杀进程树，/F 强制
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(pid)],
                capture_output=True, timeout=10,
            )
        else:
            # Unix：先 kill 子进程，再 kill 主进程
            subprocess.run(["pkill", "-9", "-P", str(pid)],
                           capture_output=True, timeout=5)
            try:
                os.kill(pid, 9)
            except ProcessLookupError:
                pass
        return True
    except Exception as e:
        print(f"[DEBUG] 进程树 kill 失败 pid={pid}: {e}")
        return False


def stop_claude() -> bool:
    """温和停止当前 Claude 进程（先 terminate，超时才 kill 单进程）。

    适用于正常停止场景，让 Claude 有机会收尾。
    只有在进程确实被停止后才重置全局变量，失败时保留以便后续强制停止。
    """
    global _process, _process_pid
    if _process is None:
        return False
    try:
        _process.terminate()
        try:
            _process.wait(timeout=2)
        except subprocess.TimeoutExpired:
            _process.kill()
            _process.wait(timeout=1)
        # 进程成功停止后才重置全局变量
        _process = None
        _process_pid = None
        return True
    except Exception:
        # 进程停止失败，保留全局变量以便后续强制停止
        return False


def force_kill_claude() -> bool:
    """强制停止：杀掉整个进程树（含所有 Node 子进程）。

    适用于 stop_claude 无效（进程卡住、孤儿进程残留）时手动触发。
    即使 _process 为 None，只要 _process_pid 还在就尝试杀进程树。
    """
    global _process, _process_pid
    if _process_pid is None and _process is None:
        return False
    pid = _process_pid
    proc = _process
    # 先重置全局变量，避免重复操作
    _process = None
    _process_pid = None
    killed = False
    if pid is not None:
        killed = _kill_process_tree(pid) or killed
    if proc is not None:
        try:
            proc.kill()
            proc.wait(timeout=2)
            killed = True
        except Exception:
            pass
    return killed


def is_claude_running() -> bool:
    """检查 Claude 进程是否正在运行。

    Returns:
        bool: 是否正在运行
    """
    global _process
    if _process is None:
        return False
    return _process.poll() is None


def _get_claude_cmd(cwd: str | None = None) -> tuple[list[str], str | None, str | None]:
    """获取 claude 命令。

    Windows 上直接使用 claude.cmd（Node.js 脚本），不通过 WSL 桥接。
    回退到 Unix 环境下的 claude（Linux/Mac + stdbuf）。

    Returns:
        (cmd, wsl_cwd, wsl_claude_path):
        - cmd: program + arguments 列表
        - wsl_cwd: None（不使用 WSL）
        - wsl_claude_path: None（不使用 WSL）
    """
    # 优先：Windows 原生 claude（npm 安装的脚本）
    claude_exe = shutil.which("claude")
    if claude_exe:
        # Windows 上 claude 是 npm 脚本，不需要 stdbuf
        return [claude_exe], None, None

    # 回退：Windows 原生 claude.cmd
    claude_cmd = shutil.which("claude.cmd")
    if claude_cmd:
        return [claude_cmd], None, None

    # 回退：Unix 环境下的 claude（Linux/Mac + stdbuf）
    import sys
    if sys.platform != "win32":
        stdbuf = shutil.which("stdbuf")
        if stdbuf:
            return [stdbuf, "-oL", "claude"], None, None
    return ["claude"], None, None


def _win_to_wsl_path(win_path: str) -> str:
    """将 Windows 路径转换为 WSL 路径格式 (E:\\work -> /mnt/e/work)"""
    win_path = os.path.abspath(win_path)
    # 匹配盘符路径如 E:\work\RN\WorkBuddy
    match = _re.match(r'^([A-Za-z]):[\\\\/]?(.*)$', win_path)
    if match:
        drive = match.group(1).lower()
        rest = match.group(2).replace('\\', '/').strip('/')
        return f"/mnt/{drive}/{rest}"
    return win_path.replace('\\', '/')


def _remove_ansi_escapes(text: str) -> str:
    """清除 ANSI 转义序列"""
    ansi_escape = _re.compile(r'\x1B(?:[@-Z\\-_]|\[[0-?]*[ -/]*[@-~])')
    return ansi_escape.sub('', text)


def _parse_stream_json(
    text: str,
    on_output: Callable[[str, str], None] | None = None,
    on_session_id: Callable[[str], None] | None = None,
    on_status: Callable[[str], None] | None = None,
    on_usage: Callable[[dict], None] | None = None,
    on_error: Callable[[str], None] | None = None,
) -> None:
    """解析 stream-json 格式的输出，提取文本内容。

    根据 docs/CLAUDE会话分析.md 中的实际会话数据，Claude CLI
    --output-format=stream-json 输出格式如下（每行一个 JSON）：

    1. system + init:       初始化，包含 session_id（需更新）
    2. system + status:     状态更新（如 requesting，需在界面体现）
    3. stream_event + message_start:       消息开始（可忽略）
    4. stream_event + content_block_start: 内容块开始（text 通常为空）
    5. stream_event + content_block_delta: 增量文本（核心输出，text_delta.text）
    6. stream_event + content_block_stop:  内容块结束（可忽略）
    7. stream_event + message_delta:       消息增量，包含 usage（可显示用量）
    8. stream_event + message_stop:        消息停止（可忽略）
    9. assistant:            完整回复（增量已输出，跳过避免重复）
    10. result:             最终结果，包含 usage 和统计信息

    提取规则：
    - stream_event + content_block_delta + text_delta → 增量文本（实时输出到界面）
    - system + subtype:init → 提取 session_id（用于会话续接）
    - system + subtype:status → 提取状态（界面显示请求中/完成等）
    - stream_event + message_delta → 提取 usage（input_tokens/output_tokens 等）
    - result → 提取 usage（最终统计）
    - assistant / message_start / message_stop / content_block_start/stop → 跳过
    """
    if not text:
        return
    import json

    # 工具调用跟踪：tool_use_id -> 工具信息
    # 格式: {tool_id: {"name": str, "summary": str}}

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
            if not isinstance(data, dict):
                continue

            msg_type = data.get("type")
            if not msg_type:
                continue

            # 1. system 类型：提取 session_id 和状态
            if msg_type == "system":
                subtype = data.get("subtype")
                if subtype == "init":
                    session_id = data.get("session_id")
                    if session_id and on_session_id:
                        on_session_id(session_id)
                elif subtype == "status":
                    status = data.get("status")
                    if status and on_status:
                        on_status(status)
                # system 消息也传递给 on_output，带 subtype
                if on_output:
                    system_text = data.get("text", "")
                    if system_text:
                        on_output(system_text, f"system:{subtype}")
                continue

            # 2. stream_event 包装格式（Claude CLI 实际输出）—— 全部忽略，
            #    只等完整的 assistant 消息
            if msg_type == "stream_event":
                event = data.get("event", {})
                if isinstance(event, dict):
                    event_type = event.get("type")
                    # 仅提取 usage（来自 message_delta）
                    if event_type == "message_delta":
                        usage = event.get("usage", {})
                        if isinstance(usage, dict) and usage and on_usage:
                            on_usage(usage)
                continue

            # 3. 直接格式（兼容旧版或其他输出源）—— 同样忽略分片
            if msg_type == "content_block_delta":
                continue

            if msg_type == "content_block_start":
                continue

            # 4. message_start / message_delta: 可忽略
            if msg_type in ("message_start", "message_delta"):
                continue

            # 5. result: 提取最终结果和 usage
            if msg_type == "result":
                usage = data.get("usage", {})
                if isinstance(usage, dict) and usage and on_usage:
                    on_usage(usage)
                # 提取 result 字段（最终输出内容）
                result_content = data.get("result", "")
                is_error = data.get("is_error", False)
                subtype = data.get("subtype", "")
                if result_content:
                    if is_error and on_error:
                        on_error(result_content)
                    elif on_output:
                        on_output(result_content, subtype)
                continue

            # 6. assistant: 完整消息（一次性输出完整内容）
            if msg_type == "assistant":
                message = data.get("message", {})
                if isinstance(message, dict):
                    content = message.get("content", [])
                    if isinstance(content, list):
                        for block in content:
                            if not isinstance(block, dict):
                                continue
                            block_type = block.get("type")
                            if block_type == "text":
                                text_content = block.get("text", "")
                                if text_content and on_output:
                                    on_output(text_content, "assistant")
                            elif block_type == "tool_use":
                                # 工具调用：提取 tool_id 和 summary，通知上层
                                tool_id = block.get("id", "")
                                tool_name = block.get("name", "")
                                tool_input = block.get("input", {})
                                if tool_name and on_output:
                                    # 提取关键输入用于摘要
                                    input_summary = ""
                                    if isinstance(tool_input, dict):
                                        if "command" in tool_input:
                                            input_summary = tool_input["command"]
                                        elif "description" in tool_input:
                                            input_summary = tool_input["description"]
                                        else:
                                            for v in tool_input.values():
                                                if isinstance(v, str):
                                                    input_summary = v
                                                    break
                                    # 组装 summary: tool_name: command
                                    summary = f"{tool_name}: {input_summary}" if input_summary else tool_name
                                    # 通过 subtype 传递 tool_id，格式: tool_use({tool_id})
                                    on_output(f"\n🔧 {summary}\n", f"tool_use({tool_id})")
                continue

            # 7. user: 工具执行结果（来自 server 的 tool_result）
            if msg_type == "user":
                message = data.get("message", {})
                if isinstance(message, dict):
                    content = message.get("content", [])
                    if isinstance(content, list):
                        for block in content:
                            if not isinstance(block, dict):
                                continue
                            if block.get("type") == "tool_result":
                                tool_use_id = block.get("tool_use_id", "")
                                result_content = block.get("content", "")
                                is_error = block.get("is_error", False)
                                if on_output:
                                    status_icon = "❌" if is_error else "✅"
                                    # 截断过长的输出
                                    display_content = result_content
                                    if len(display_content) > 500:
                                        display_content = display_content[:500] + "... (已截断)"
                                    # 通过 subtype 传递 tool_id，格式: tool_result({tool_id})
                                    on_output(
                                        f"\n{status_icon} 工具结果\n{display_content}\n",
                                        f"tool_result({tool_use_id})"
                                    )
                continue

            # 8. 其他未知类型：忽略

        except json.JSONDecodeError:
            # 非 JSON 行（可能是 ANSI 转义序列残留或格式问题）
            # 尝试去除 ANSI 转义后再解析
            try:
                clean_line = _remove_ansi_escapes(raw_line).strip()
                if clean_line:
                    data = json.loads(clean_line)
                    if isinstance(data, dict):
                        outer_type = data.get("type")
                        event = data.get("event", {}) if isinstance(data.get("event"), dict) else {}
                        event_type = event.get("type")
                        # 优先匹配 stream_event 包装格式
                        if outer_type == "stream_event" and event_type == "content_block_delta":
                            delta = event.get("delta", {})
                            if isinstance(delta, dict) and delta.get("type") == "text_delta":
                                text_delta = delta.get("text", "")
                                if text_delta and on_output:
                                    on_output(text_delta)
                        elif outer_type == "content_block_delta":
                            delta = data.get("delta", {})
                            if isinstance(delta, dict) and delta.get("type") == "text_delta":
                                text_delta = delta.get("text", "")
                                if text_delta and on_output:
                                    on_output(text_delta)
            except Exception:
                # 解析失败，打印原始行以便诊断
                print(f"[JSON解析失败] {raw_line[:200]}")
        except Exception as e:
            # 其他解析错误，忽略
            print(f"[解析异常] {e}: {raw_line[:200]}")


# 完整的 allowedTools 白名单（支持网络搜索和更多工具）
# 完整工具白名单（含探索类：Glob/Grep/WebSearch/WebFetch）
DEFAULT_ALLOWED_TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep",
    "Bash(git:*)", "Bash(npm:*)", "Bash(pip:*)", "Bash(python:*)",
    "WebSearch", "WebFetch",
    "TaskCreate", "TaskGet", "TaskList", "TaskUpdate", "TaskStop",
    "AskUserQuestion",
]

# 严格模式工具白名单：保留 Glob/Grep 供查询知识库/技能库，
# 仅禁用 WebSearch/WebFetch（避免上网漫游），靠 prompt 约束禁止漫游项目代码。
STRICT_ALLOWED_TOOLS = [
    "Read", "Write", "Edit", "Glob", "Grep",
    "Bash(git:*)", "Bash(npm:*)", "Bash(pip:*)", "Bash(python:*)",
    "TaskCreate", "TaskGet", "TaskList", "TaskUpdate", "TaskStop",
    "AskUserQuestion",
]


def run_claude(
    user_prompt: str,
    system_prompt: str = "",
    session_id: Optional[str] = None,
    resume: bool = False,
    cwd: Optional[str] = None,
    add_dirs: Optional[list[str]] = None,
    on_output: Optional[Callable[[str, str], None]] = None,
    on_error: Optional[Callable[[str], None]] = None,
    on_finished: Optional[Callable[[int], None]] = None,
    on_session_id: Optional[Callable[[str], None]] = None,
    on_status: Optional[Callable[[str], None]] = None,
    on_usage: Optional[Callable[[dict], None]] = None,
    model: Optional[str] = None,
    compact: bool = False,
    init: bool = False,
    output_format: str = "stream-json",
    max_turns: int = 5,
    allowed_tools: Optional[list[str]] = None,
    strict: bool = False,
) -> None:
    """
    异步调用 claude 命令行，支持实时流式输出、会话续接和额外目录加载。
    使用 threading + subprocess 实现实时输出（替代 QProcess，解决 WSL 兼容性问题）。

    Args:
        user_prompt: 用户提示
        system_prompt: 系统提示（通过 --system-prompt 传入）
        session_id: Claude 会话 ID，用于保持同一个项目的 AI 会话上下文
        resume: 是否使用 --resume 参数恢复会话（需要配合 session_id）
        cwd: 工作目录，Claude 将在此目录下执行
        add_dirs: 额外要加载的目录列表（通过 --add-dir 参数传入）
        on_output: stdout 回调（实时接收 Claude 的输出），签名: on_output(text, subtype)
                 subtype 可以是: "assistant"(AI回答), "success"(最终结果), "system:init", "system:status"
        on_error: stderr 回调（实时接收错误信息）
        on_finished: 完成回调（传入 returncode）
        on_session_id: session_id 更新回调（接收 system/init 中的 session_id）
        on_status: 状态更新回调（接收 system/status 中的状态，如 requesting）
        on_usage: 用量统计回调（接收 message_delta/result 中的 usage 字典）
        model: 指定模型（sonnet/opus/haiku 或全名）
        compact: 是否压缩对话历史
        output_format: 输出格式，可选 "stream-json"（默认）或 "json"
        max_turns: 最大对话轮数，默认 5
        allowed_tools: 允许的工具白名单，默认使用 DEFAULT_ALLOWED_TOOLS
    """
    global _process, _process_pid

    # 若已有进程在运行，先停止（含子进程树）
    if _process is not None and _process.poll() is None:
        stop_claude()

    # 构建命令行参数
    if cwd is None:
        cwd = os.getcwd()
    cmd, wsl_cwd, wsl_claude = _get_claude_cmd(cwd)

    # 根据 output_format 构建参数
    # init 模式：设置固定提示词
    if init:
        user_prompt = "请扫描项目代码，完善 CLAUDE.md 中的技术栈和关键信息。增加约束：不可以读取.workbuddy/schedule.md"

    # 当 prompt 过长时（超过 Windows 命令行安全阈值），通过 stdin 传入，避免命令行长度限制
    # Windows 命令行限制约 32767 字符，留出余量用 2000 作为阈值
    _USE_STDIN_THRESHOLD = 2000
    _use_stdin = len(user_prompt) > _USE_STDIN_THRESHOLD

    if _use_stdin:
        # stdin 模式：不传 -p，prompt 通过 stdin 写入
        base_args = ["--permission-mode", "auto"]
        if output_format == "json":
            base_args = ["--output-format", "json"] + base_args
        else:
            base_args = [
                "--output-format", "stream-json",
                "--include-partial-messages",
                "--verbose",
            ] + base_args
        claude_args = base_args
    elif output_format == "json":
        # json 模式：单次输出完整 JSON，不需要流式参数
        claude_args = [
            "--output-format", "json",
            "--permission-mode", "auto",
            "-p", user_prompt,
        ]
    else:
        # stream-json 模式：流式 JSON 输出（每行一个 JSON 对象）
        claude_args = [
            "--output-format", "stream-json",
            "--include-partial-messages",
            "--verbose",
            "--permission-mode", "auto",
            "-p", user_prompt,
        ]

    # WSL 模式下，将 claude_args 拼入 shell 命令
    _is_wsl_mode = bool(wsl_cwd and wsl_claude)

    # 添加额外目录（SKILL、知识库、经验库等）
    # WSL 模式下需要将 Windows 路径转换为 WSL 路径
    if add_dirs:
        for d in add_dirs:
            if os.path.isdir(d):
                if _is_wsl_mode:
                    wsl_d = _win_to_wsl_path(d)
                    claude_args.extend(["--add-dir", wsl_d])
                else:
                    claude_args.extend(["--add-dir", d])

    # 会话控制
    if session_id:
        if resume:
            claude_args.extend(["--resume", session_id])
        else:
            claude_args.extend(["--session-id", session_id])

    # 模型选择
    if model:
        claude_args.extend(["--model", model])

    # 压缩对话历史
    if compact:
        claude_args.append("--compact")

    # system_prompt：用 --append-system-prompt 追加（保留默认 system prompt，
    # 这样 Claude 仍会自动发现并读取项目的 CLAUDE.md）。
    # 若用 --system-prompt 会覆盖默认 prompt，导致 CLAUDE.md 不被注入。
    if system_prompt:
        claude_args.extend(["--append-system-prompt", system_prompt])
    print(f"[DEBUG] user_prompt: {user_prompt}")
    print(f"[DEBUG] system_prompt: {system_prompt}")

    # 权限白名单：支持网络搜索、文件操作、任务管理等
    # 注意：Read 工具会限制不能读取 schedule.md，由界面控制传入内容
    # 工具白名单：strict=True 禁用探索类工具（Glob/Grep/WebSearch/WebFetch），
    # 避免任务内容已在 prompt 中提供时 Claude 仍到处扫文件/搜索。
    if allowed_tools is not None:
        tools = allowed_tools
    elif strict:
        tools = STRICT_ALLOWED_TOOLS
    else:
        tools = DEFAULT_ALLOWED_TOOLS
    print(f"[DEBUG] strict={strict}, tools={tools}")
    for tool in tools:
        claude_args.extend(["--allowedTools", tool])

    # strict 模式：禁用网络搜索（避免上网漫游），保留 Glob/Grep 供查询知识库
    if strict:
        for tool in ("WebSearch", "WebFetch"):
            claude_args.extend(["--disallowedTools", tool])

    claude_args.extend(["--max-turns", str(max_turns)])
    # 构建最终命令
    if _is_wsl_mode:
        # WSL 模式：将 claude 参数拼入 shell 命令
        quoted_args = shlex.join(claude_args)
        shell_cmd = f"cd '{wsl_cwd}' && stdbuf -oL {wsl_claude} {quoted_args}"
        full_cmd = [cmd[0], "bash", "-lc", shell_cmd]
    else:
        full_cmd = [cmd[0]] + (cmd[1:] if len(cmd) > 1 else []) + claude_args

    # 设置环境变量
    env = os.environ.copy()
    env["PYTHONUNBUFFERED"] = "1"
    env["NODE_ENV"] = "development"
    env["NO_COLOR"] = "1"

    # 启动进程
    print(f"[DEBUG] full_cmd: {full_cmd}")
    print(f"[DEBUG] use_stdin: {_use_stdin}, prompt_len: {len(user_prompt)}")
    _process = subprocess.Popen(
        full_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        stdin=subprocess.PIPE,
        text=True,
        encoding='utf-8',
        cwd=cwd,
        env=env,
        bufsize=1,  # 行缓冲
    )
    # 记录 PID，供进程树强制 kill 使用（claude.cmd 会派生 Node 子进程）
    _process_pid = _process.pid
    if _use_stdin:
        # stdin 模式：写入 prompt 后关闭，claude 会从 stdin 读取
        try:
            _process.stdin.write(user_prompt)
            _process.stdin.close()
        except Exception as e:
            print(f"[DEBUG] 写入 stdin 失败: {e}")
    else:
        # 立即关闭 stdin，告诉 claude CLI 没有 stdin 数据，避免3秒等待警告
        _process.stdin.close()
    print(f"[DEBUG] 进程已启动，pid={_process.pid}")

    # 创建 Qt 信号桥接器，确保回调在主线程执行
    bridge = _AIOutputBridge(
        on_output, on_error, on_finished,
        on_session_id=on_session_id,
        on_status=on_status,
        on_usage=on_usage,
    )

    # stdout 读取线程
    def _read_stdout():
        if _process.stdout:
            # json 模式：直接输出原始内容，不做 stream-json 解析
            if output_format == "json":
                raw_lines = []
                for line in _process.stdout:
                    if line:
                        raw_lines.append(line)
                # 拼接所有行并输出
                full_output = "".join(raw_lines)
                if full_output:
                    bridge.emit_output(full_output, "success")
            else:
                # stream-json 模式：逐行解析
                for line in _process.stdout:
                    # print(f"[json raw] {line}")
                    if line:
                        clean = _remove_ansi_escapes(line)
                        # 打印原始 stdout 行以便诊断长 prompt 问题
                        _parse_stream_json(
                            clean,
                            on_output=bridge.emit_output,
                            on_session_id=bridge.emit_session_id,
                            on_status=bridge.emit_status,
                            on_usage=bridge.emit_usage,
                            on_error=bridge.emit_error,
                        )

    # stderr 读取线程
    def _read_stderr():
        if _process.stderr:
            for line in _process.stderr:
                if line:
                    text = line.strip()
                    if text:
                        # 不再过滤 "no stdin data received"，所有 stderr 都输出以便诊断
                        bridge.emit_error(f"[stderr] {text}")

    # 启动读取线程
    stdout_thread = threading.Thread(target=_read_stdout, daemon=True)
    stderr_thread = threading.Thread(target=_read_stderr, daemon=True)
    stdout_thread.start()
    stderr_thread.start()

    # 进程结束处理线程
    def _wait_for_finish():
        exit_code = _process.wait()
        bridge.emit_finished(exit_code)

    finish_thread = threading.Thread(target=_wait_for_finish, daemon=True)
    finish_thread.start()
