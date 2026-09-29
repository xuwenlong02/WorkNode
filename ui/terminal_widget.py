"""终端控件 - 基于 QWebEngineView + xterm.js 的伪终端实现

使用 pywinpty 提供真正的 PTY 支持，解决 PowerShell 键盘输入和编码问题。
"""

import os
import re
import shutil
import threading
from dataclasses import dataclass, field
from typing import Callable

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout,
    QSizePolicy,
)
from PyQt6.QtCore import pyqtSlot, pyqtSignal, QObject, QUrl, QTimer
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebChannel import QWebChannel

# 导入 pywinpty
from winpty import PtyProcess


def command_enter(name: str) -> str:
    """Submit once, using the same input as the terminal's Enter key."""
    return '\n' if name == 'GitBash' else '\r'


# ──────────────────────────── 环境变量构建 ────────────────────────────

def _read_registry_env(root, subkey: str) -> dict[str, tuple[str, int]]:
    """读取注册表中的环境变量，返回 {名称大写: (原始值, 类型)}。

    保留 REG_EXPAND_SZ 的原始未展开值和类型，供后续统一展开。
    读取失败（权限等）返回空 dict。
    """
    import winreg

    result: dict[str, tuple[str, int]] = {}
    try:
        with winreg.OpenKey(root, subkey) as key:
            index = 0
            while True:
                try:
                    name, value, vtype = winreg.EnumValue(key, index)
                except OSError:
                    break
                index += 1
                if name:
                    result[name.upper()] = (value, vtype)
    except OSError:
        pass
    return result


def _expand_env_refs(value: str, lookup: dict[str, str]) -> str:
    """展开字符串中的 %VAR% 引用（环境变量名不区分大小写）。

    lookup 中不存在的引用保留原样，与 Windows 行为一致。
    """
    if "%" not in value:
        return value
    return re.sub(
        r"%([^%]+)%",
        lambda m: lookup.get(m.group(1).upper(), m.group(0)),
        value,
    )


def _build_full_environment() -> dict[str, str]:
    """构建嵌入式终端的完整环境变量。

    pywinpty 启动的 shell 只继承 WorkNode 进程环境；若 WorkNode 的启动
    环境过时（如 DEVECO_SDK_HOME 仍是未展开的 %TOOL_HOME%\\sdk 旧值），
    终端里的构建工具（hvigor/flutter）就会与系统终端行为不一致。

    这里从注册表合并 Machine + User 环境变量并展开 REG_EXPAND_SZ：
    - 普通变量：User 覆盖 Machine（Windows 系统语义），再覆盖进程值
    - PATH：Machine + User 拼接（与系统新开终端一致）
    """
    import winreg

    machine = _read_registry_env(
        winreg.HKEY_LOCAL_MACHINE,
        r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment",
    )
    user = _read_registry_env(winreg.HKEY_CURRENT_USER, "Environment")

    # 展开引用的查找表：进程环境 + 注册表原始值（后写入的优先）
    lookup = {k.upper(): v for k, v in os.environ.items()}
    for source in (machine, user):
        for name, (value, _vtype) in source.items():
            if name != "PATH":
                lookup[name] = value

    env = dict(os.environ)
    for source in (machine, user):
        for name, (value, vtype) in source.items():
            if name == "PATH":
                continue
            env[name] = _expand_env_refs(value, lookup) if vtype == winreg.REG_EXPAND_SZ else value

    # PATH 单独处理：Machine 在前、User 在后拼接（系统新开终端的顺序）
    machine_path = machine.get("PATH", ("", 0))
    user_path = user.get("PATH", ("", 0))

    def _expand_path(entry: tuple[str, int]) -> str:
        value, vtype = entry
        if vtype == winreg.REG_EXPAND_SZ:
            return _expand_env_refs(value, lookup)
        return value

    path_parts = [p for p in (_expand_path(machine_path), _expand_path(user_path)) if p]
    if path_parts:
        env["PATH"] = ";".join(path_parts)
    return env


# ──────────────────────────── Git Bash 定位 ────────────────────────────

def find_git_bash() -> str:
    """查找 Git for Windows 的 bin/bash.exe（MINGW64 bash）。

    优先 bin/bash.exe 而非 usr/bin/bash.exe：前者是 MINGW64 包装器，
    会正确初始化 MSYS 运行时与路径转换，交互提示符与色彩完整。
    避免 git-bash.exe（会弹独立窗口）。

    查找顺序：
      1. PATH 中的 bash → 推导其 Git 安装根目录下的 bin/bash.exe
      2. 常见固定安装位置（含 ProgramData）
      3. 注册表
      4. shutil.which("bash") 回退

    用户可通过设置 → 运行环境变量 配置 PATH 来添加 Git bin 目录，
    确保 shutil.which("bash") 能正确定位。
    """
    # 1) PATH 中的 bash → 推导 Git 根目录，优先 bin/bash.exe
    found = shutil.which("bash")
    if found:
        # usr/bin/bash.exe -> 向上三级为 Git 根目录
        git_root = os.path.dirname(os.path.dirname(os.path.dirname(found)))
        preferred = os.path.join(git_root, "bin", "bash.exe")
        if os.path.isfile(preferred):
            return preferred
        return found

    # 2) 常见固定安装位置
    candidates: list[str] = []
    for env_var in ("ProgramFiles", "ProgramFiles(x86)", "ProgramW6432", "ProgramData"):
        base = os.environ.get(env_var)
        if base:
            candidates.append(os.path.join(base, "Git", "bin", "bash.exe"))
    local_appdata = os.environ.get("LOCALAPPDATA")
    if local_appdata:
        candidates.append(os.path.join(local_appdata, "Programs", "Git", "bin", "bash.exe"))

    for path in candidates:
        if os.path.isfile(path):
            return path

    # 3) 尝试通过注册表查找 Git 安装路径
    try:
        import subprocess as _sp
        for hive in (r"HKEY_LOCAL_MACHINE\SOFTWARE\GitForWindows",
                     r"HKEY_CURRENT_USER\SOFTWARE\GitForWindows"):
            result = _sp.run(
                ["reg", "query", hive, "/v", "InstallPath"],
                capture_output=True, text=True,
            )
            if result.returncode == 0:
                for line in result.stdout.splitlines():
                    if "InstallPath" in line:
                        parts = line.strip().split(None, 2)
                        if len(parts) >= 3:
                            install_path = parts[-1].strip()
                            bash_path = os.path.join(install_path, "bin", "bash.exe")
                            if os.path.isfile(bash_path):
                                return bash_path
    except Exception:
        pass

    # 4) shutil.which 回退（依赖用户配置的 PATH 环境变量）
    resolved = shutil.which("bash")
    if resolved:
        return resolved

    return "bash"


# ──────────────────────────── 补全源定义（保留用于未来扩展） ────────────────────────────

@dataclass
class CompletionSource:
    """补全源：命令、文件路径、历史、自定义等。"""
    name: str
    get_candidates: Callable[[str, 'TerminalWidget'], list[str]]
    priority: int = 0
    contexts: list[str] = field(default_factory=list)


# ──────────────────────────── JS 桥接对象 ────────────────────────────

class _TerminalJsBridge(QObject):
    """JavaScript 桥接对象，用于 xterm.js 与 Python 通信"""

    # Python -> JS 信号
    writeData = pyqtSignal(str)       # 向终端写入数据
    clearTerminal = pyqtSignal()      # 清空终端

    # JS -> Python 信号（通过槽接收）
    dataReceived = pyqtSignal(str)    # 用户输入数据
    resizeRequested = pyqtSignal(int, int)  # 终端大小调整请求

    # 前端就绪信号，用于触发 PTY 启动
    frontendReady = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._ready = False

    @pyqtSlot(str)
    def onData(self, data: str):
        """接收 xterm.js 的用户输入数据"""
        self.dataReceived.emit(data)

    @pyqtSlot(int, int)
    def onResize(self, cols: int, rows: int):
        """接收 xterm.js 的终端大小调整请求"""
        self.resizeRequested.emit(cols, rows)

    @pyqtSlot()
    def onReady(self):
        """xterm.js 前端就绪"""
        self._ready = True
        self.frontendReady.emit()


# ──────────────────────────── 终端策略模式 ────────────────────────────

class TerminalStrategy:
    """终端策略：封装不同终端类型的行为差异"""

    def __init__(self, name: str, shell: str, args: list[str] = None):
        self.name = name
        self.shell = shell
        self.args = args or []

    def get_process_args(self) -> list[str]:
        """返回进程启动参数"""
        return self.args

    def get_encoding(self) -> str:
        """返回终端编码"""
        return "utf-8"

    def get_cwd(self) -> str:
        """返回默认工作目录"""
        return os.getcwd()


class PowerShellStrategy(TerminalStrategy):
    """PowerShell 终端策略"""

    def __init__(self):
        super().__init__("PowerShell", "powershell.exe", ["-NoLogo", "-NoExit"])

    def get_encoding(self) -> str:
        # 统一使用 UTF-8，避免中文乱码
        return "utf-8"


class WSLStrategy(TerminalStrategy):
    """WSL 终端策略"""

    def __init__(self):
        super().__init__("WSL", "wsl.exe", ["bash", "-i"])

    def get_encoding(self) -> str:
        # WSL 通常使用 UTF-8
        return "utf-8"


class GitBashStrategy(TerminalStrategy):
    """Git Bash 终端策略（Windows 上的 Git for Windows bash）。

    使用 --login -i 启动交互式登录 shell，编码默认 UTF-8。
    """

    def __init__(self):
        super().__init__("GitBash", find_git_bash(), ["--login", "-i"])

    def get_encoding(self) -> str:
        # Git for Windows 默认 UTF-8
        return "utf-8"


class TerminalStrategyFactory:
    """终端策略工厂"""

    _strategies = {
        "PowerShell": PowerShellStrategy,
        "WSL": WSLStrategy,
        "GitBash": GitBashStrategy,
    }

    @classmethod
    def get_strategy(cls, name: str) -> TerminalStrategy:
        if name in cls._strategies:
            return cls._strategies[name]()
        raise ValueError(f"未知的终端类型: {name}")


# ──────────────────────────── 终端控件 ────────────────────────────

class TerminalWidget(QWidget):
    """
    基于 QWebEngineView + xterm.js 的终端控件。

    使用 pywinpty 启动真正的伪终端，通过 QWebChannel 与前端 xterm.js 通信。
    xterm.js 负责终端渲染（ANSI 解析、光标定位、颜色等），
    Python 负责 PTY 管理和数据转发。
    """

    # 信号：命令执行完成（命令文本，结果文件路径）
    command_finished = pyqtSignal(str, str)
    # 信号：程序内**直发**的命令执行完（命令文本）——read 线程在「检测到提示符、
    # 输出收集结束」时发射（跨线程 emit，Qt 自动队列到 UI 线程）。与上面的
    # command_finished（带落盘路径）互不影响：那个信号被 _save_and_emit_command_result
    # 开头的裸 return 禁用（逐命令落盘是刻意关掉的，勿删那行 return），本信号
    # **不含落盘语义**、无输出的命令（cd 等）也算完成——本地任务执行链靠它推进。
    # 提示符检测是启发式：交互式/长跑命令可能永不回调，输出恰含提示符样式行
    # 可能提前回调（已知限制，见 CLAUDE.md #1）。
    direct_command_finished = pyqtSignal(str)

    def __init__(self, name: str, program: str, args: list[str] = None, parent=None):
        super().__init__(parent)
        self.name = name
        self.program = program
        self.args = args or []

        # ── 终端策略 ──
        self._strategy = TerminalStrategyFactory.get_strategy(name)

        # ── PTY 进程 ──
        self._pty: PtyProcess | None = None
        self._read_thread: threading.Thread | None = None
        self._running = False
        self._terminal_size = (24, 80)
        # frontendReady 来自 Chromium/QWebChannel 的同步 IPC 回调。不能在该回调栈
        # 里启动 ConPTY 后再调用 runJavaScript，否则 Windows COM 会以
        # 0x8001010d（input-synchronous call 中禁止向外调用）原生终止进程。
        # 这两个标志配合 _schedule_pty_init 把初始化推迟到下一轮 Qt 事件循环，
        # 同时防止前端重复 onReady 或标签关闭后的迟到回调重新拉起 shell。
        self._pty_start_pending = False
        self._accept_pty_start = True
        # 待应用的工作目录：PTY 未就绪时 set_working_directory 先缓存，启动后应用
        self._pending_cwd: str = ""

        # ── 命令执行结果保存 ──
        self._last_command: str = ""
        self._command_output_buffer: list[str] = []
        self._is_collecting_output: bool = False
        self._save_output_enabled: bool = False
        self._project_path: str = ""
        self._step_title: str = ""

        # ── 命令历史 ──
        self._command_history: list[str] = []
        self._history_index: int = -1
        self._history_temp_buffer: str = ""

        self._init_ui()
        # PTY 在前端就绪后才启动，避免前端未初始化时丢失数据
        # self._init_pty() 由 _bridge.frontendReady 信号触发

    # ---------- UI 初始化 ----------
    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # QWebEngineView 用于渲染 xterm.js
        self.web = QWebEngineView(self)
        self.web.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.web)

        # 设置 WebChannel
        self._channel = QWebChannel(self)
        self._bridge = _TerminalJsBridge(self)
        self._bridge.dataReceived.connect(self._on_user_input)
        self._bridge.resizeRequested.connect(self._on_resize)
        self._bridge.frontendReady.connect(self._schedule_pty_init)
        self._channel.registerObject("bridge", self._bridge)
        self.web.page().setWebChannel(self._channel)

        # 加载 xterm.html（使用 file:// 协议确保子资源正确加载）
        html_path = os.path.join(os.path.dirname(__file__), "terminal", "xterm.html")
        url = QUrl.fromLocalFile(html_path)
        self.web.load(url)

    # ---------- PTY 管理 ----------
    @pyqtSlot()
    def _schedule_pty_init(self):
        """Escape the synchronous WebChannel callback before touching ConPTY/WebEngine."""
        if not self._accept_pty_start or self._pty_start_pending:
            return
        if self._pty is not None and self._pty.isalive():
            return
        self._pty_start_pending = True
        QTimer.singleShot(0, self._run_scheduled_pty_init)

    @pyqtSlot()
    def _run_scheduled_pty_init(self):
        self._pty_start_pending = False
        if self._accept_pty_start:
            self._init_pty()

    def _init_pty(self):
        """初始化 PTY 进程（仅在前端就绪后调用）"""
        if not self._accept_pty_start:
            return
        # 防止重复启动
        if self._pty is not None and self._pty.isalive():
            return
        import sys
        import subprocess as _subprocess
        try:
            # 使用列表形式传参给 PtyProcess.spawn，确保包含空格的路径被正确解析。
            # 当传入字符串时，spawn 内部使用 shlex.split(posix=False)，
            # 该模式不剥离引号，会导致带空格的路径被错误拆分。
            argv = [self.program] + self.args
            # 如果 program 不是绝对路径，用 which 解析，确保 PtyProcess.spawn
            # 内部的 which() 调用能找到命令（Git Bash 的 bin 目录可能不在 PATH 中）
            program_path = shutil.which(argv[0]) or argv[0]
            argv[0] = program_path
            cmd_display = _subprocess.list2cmdline(argv)
            print(f"[Terminal] 正在启动 {self.name}: {cmd_display}", file=sys.stderr, flush=True)
            self._pty = PtyProcess.spawn(
                argv, dimensions=self._terminal_size, env=_build_full_environment()
            )
            self._running = True
            print(f"[Terminal] {self.name} PTY 启动成功", file=sys.stderr, flush=True)

            # 启动读取线程
            self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._read_thread.start()

            # 如果是 PowerShell，设置 UTF-8 编码
            # （环境变量已在 spawn 时从注册表 Machine+User 完整构建，见 _build_full_environment）
            if self.name == "PowerShell":
                self._pty.write("[Console]::OutputEncoding = [System.Text.Encoding]::UTF8\r")
                self._pty.write("$OutputEncoding = [System.Text.Encoding]::UTF8\r")

            # 已按前端缓存尺寸启动；再显式同步一次，覆盖启动期间的布局变化。
            # fit 在尺寸未变化时不会发 onResize，fitTerminal 会主动上报尺寸。
            try:
                self.web.page().runJavaScript("fitTerminal()")
            except Exception:
                pass

            # 应用启动早期缓存的工作目录（软件启动时项目加载先于 PTY 就绪）
            if self._pending_cwd:
                pending = self._pending_cwd
                self._pending_cwd = ""
                self.set_working_directory(pending)

        except Exception as e:
            import traceback
            print(f"[Terminal] {self.name} PTY 启动失败: {e}", file=sys.stderr, flush=True)
            traceback.print_exc(file=sys.stderr)
            # 前端可能尚未就绪，emit 的消息可能被丢弃；stderr 已确保可见
            self._bridge.writeData.emit(f"[错误] 无法启动 PTY ({self.name}): {e}\r\n")

    def _read_loop(self):
        """后台读取线程：从 PTY 读取数据并发送到前端"""
        while self._running and self._pty and self._pty.isalive():
            try:
                # pywinpty 的 read 返回 str，使用循环读取获取完整输出
                data = self._pty.read(4096)
                if data:
                    text = data

                    # 发送到前端
                    self._bridge.writeData.emit(text)

                    # 收集输出（用于保存命令结果）
                    if self._is_collecting_output and text.strip():
                        self._command_output_buffer.append(text)

                    # 检测提示符（命令完成）
                    if self._is_collecting_output and self._detect_prompt(text):
                        self._is_collecting_output = False
                        done_command = self._last_command
                        if self._save_output_enabled and done_command and self._command_output_buffer:
                            full_output = "".join(self._command_output_buffer)
                            full_output = self._strip_prompt_from_output(full_output)
                            if full_output.strip():
                                self._save_and_emit_command_result(done_command, full_output)
                        self._save_output_enabled = False
                        self._command_output_buffer = []
                        self._last_command = ""
                        # 直发命令完成（read 线程 → UI 线程自动队列）：不带落盘门槛、
                        # 无输出的命令也算完成；本地任务执行链靠它串行推进
                        if done_command:
                            self.direct_command_finished.emit(done_command)

            except Exception:
                break

    def start(self):
        """启动进程（若尚未启动）"""
        self._accept_pty_start = True
        if not self._pty or not self._pty.isalive():
            self._init_pty()

    def stop(self):
        """终止进程"""
        self._accept_pty_start = False
        self._running = False
        if self._pty:
            try:
                self._pty.close(force=True)
            except Exception:
                pass
            self._pty = None

    # ---------- 数据流处理 ----------
    @pyqtSlot(str)
    def _on_user_input(self, data: str):
        """用户输入数据 → PTY stdin

        xterm.js 的 onData 对 Enter 键发送 \\r（回车），
        但 Git Bash 的 PTY 只接受 Unix 换行 \\n。
        PowerShell 和 WSL 保留键盘 Enter 的 \\r；不要自动补 \\n。
        """
        if self._pty and self._pty.isalive():
            try:
                if self.name == "GitBash" and "\r" in data:
                    data = data.replace("\r", "\n")
                self._pty.write(data)
            except Exception:
                pass

    @pyqtSlot(int, int)
    def _on_resize(self, cols: int, rows: int):
        """调整终端大小"""
        if cols <= 0 or rows <= 0:
            return
        self._terminal_size = (rows, cols)
        if self._pty and cols > 0 and rows > 0:
            try:
                self._pty.setwinsize(rows, cols)
            except Exception:
                pass

    # ---------- 命令执行 ----------
    def execute_command_directly(self, command: str) -> bool:
        """程序内部执行命令（点击执行按钮时使用）。

        多行命令自动写入临时脚本文件执行，避免逐行输入导致的问题。
        返回是否成功**发出**（空命令 / 终端未运行 → False）；命令何时跑完看
        ``direct_command_finished``（提示符检测是启发式，交互式命令可能不回调）。
        """
        if not command:
            return False
        if not self._pty or not self._pty.isalive():
            self._bridge.writeData.emit("[错误] 终端进程未运行\n")
            return False

        self._save_output_enabled = True
        self._last_command = command
        self._command_output_buffer = []
        self._is_collecting_output = True

        # 记录命令历史
        if not self._command_history or self._command_history[-1] != command:
            self._command_history.append(command)
        self._history_index = len(self._command_history)
        self._history_temp_buffer = ""

        # 判断是否为多行命令
        lines = command.strip().splitlines()
        is_multiline = len(lines) > 1

        if is_multiline:
            # 多行命令：写入临时脚本文件执行
            self._execute_multiline_command(command)
        else:
            # 单行命令：直接发送到终端
            try:
                eol = command_enter(self.name)
                self._pty.write(command + eol)
            except Exception:
                pass
        return True

    def _execute_multiline_command(self, command: str) -> None:
        """执行多行命令：写入临时脚本文件后调用终端执行。"""
        import tempfile

        # 根据终端类型确定脚本扩展名和解释器
        if self.name == "PowerShell":
            ext = ".ps1"
            # 写入 UTF-8 BOM 以避免中文乱码
            encoding = "utf-8-sig"
        elif self.name == "GitBash":
            ext = ".sh"
            encoding = "utf-8"
        else:
            ext = ".sh"
            encoding = "utf-8"

        try:
            # 创建临时脚本文件（放在系统临时目录）
            fd, script_path = tempfile.mkstemp(suffix=ext, prefix="wb_cmd_")
            try:
                with os.fdopen(fd, "w", encoding=encoding, newline="\n") as f:
                    if self.name == "PowerShell":
                        # PowerShell 脚本：设置编码并写入命令
                        f.write(command)
                    elif self.name == "GitBash":
                        # Git Bash 脚本：添加 shebang 并写入命令
                        f.write("#!/bin/bash\n")
                        f.write(command)
                        f.write("\n")
                    else:
                        f.write(command)
                        f.write("\n")
            except Exception:
                # 如果 fdopen 失败，关闭 fd
                try:
                    os.close(fd)
                except Exception:
                    pass
                raise

            # 根据终端类型构建执行命令
            if self.name == "PowerShell":
                # PowerShell: 使用 -File 参数执行脚本（关闭回显避免逐字符显示）
                exec_cmd = f"$ExecutionContext.SessionState.PSCommand.GetType().Assembly.GetType('Microsoft.PowerShell.PSConsoleReadLine')::GetReadLineOptions().HistorySaveStyle = 'SaveNothing'; & '{script_path}'"
                eol = command_enter(self.name)
            elif self.name == "GitBash":
                # Git Bash: 使用 bash 执行脚本
                bash_path = self._win_to_gitbash_path(script_path)
                exec_cmd = f"bash '{bash_path}'"
                eol = "\n"
            else:
                exec_cmd = f"bash '{script_path}'"
                eol = command_enter(self.name)

            self._pty.write(exec_cmd + eol)

        except Exception as e:
            self._bridge.writeData.emit(f"[错误] 创建临时脚本失败: {e}\n")
            # 回退到逐行发送
            try:
                eol = command_enter(self.name)
                self._pty.write(command + eol)
            except Exception:
                pass

    def set_working_directory(self, path: str) -> None:
        """设置工作目录（cd 到指定路径）。

        PTY 尚未就绪时（如软件启动时 xterm 前端还在加载），先缓存路径，
        待 PTY 启动成功后自动应用，避免 cd 命令被静默丢弃。
        """
        if not (self._pty and self._pty.isalive()):
            if path:
                self._pending_cwd = path
            return
        eol = command_enter(self.name)
        if self.name == "WSL":
            wsl_path = self._win_to_wsl_path(path)
            try:
                self._pty.write(f"cd '{wsl_path}'{eol}")
            except Exception:
                pass
        elif self.name == "GitBash":
            # Git Bash 使用 /c/Users/foo 格式（反斜杠在 bash 中是转义符，需转换）
            bash_path = self._win_to_gitbash_path(path)
            try:
                self._pty.write(f"cd '{bash_path}'{eol}")
            except Exception:
                pass
        else:
            try:
                quoted_path = path.replace("'", "''")
                self._pty.write(f"Set-Location -LiteralPath '{quoted_path}'{eol}")
            except Exception:
                pass

    # ---------- 命令历史 ----------
    def _history_navigate(self, direction: int) -> None:
        """导航命令历史（direction: -1=上一条, 1=下一条）"""
        if not self._command_history:
            return

        if direction == -1:
            if self._history_index > 0:
                if self._history_index == len(self._command_history):
                    self._history_temp_buffer = ""
                self._history_index -= 1
                self._send_input(self._command_history[self._history_index])
        elif direction == 1:
            if self._history_index < len(self._command_history) - 1:
                self._history_index += 1
                self._send_input(self._command_history[self._history_index])
            elif self._history_index == len(self._command_history) - 1:
                self._history_index = len(self._command_history)
                self._send_input(self._history_temp_buffer)

    def _send_input(self, text: str) -> None:
        """发送输入到终端（通过 xterm.js 的 writeData）"""
        self._bridge.writeData.emit(text)

    # ---------- 提示符检测 ----------
    def _detect_prompt(self, text: str) -> bool:
        """检测文本中是否包含 shell 提示符"""
        lines = text.split('\n')
        for line in lines:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith('PS ') and '>' in stripped:
                return True
            if stripped.endswith('$') or stripped.endswith('#') or stripped.endswith('>'):
                if any(c in stripped for c in [':', '/', '\\', '@', '~']):
                    return True
        return False

    def _strip_prompt_from_output(self, output: str) -> str:
        """从输出中移除提示符行"""
        lines = output.split('\n')
        filtered = []
        for line in lines:
            stripped = line.strip()
            if stripped.startswith('PS ') and '>' in stripped:
                continue
            if stripped.endswith('$') or stripped.endswith('#'):
                if any(c in stripped for c in [':', '/', '\\', '@', '~']):
                    continue
            filtered.append(line)
        return '\n'.join(filtered)

    # ---------- 项目信息 ----------
    def set_project_info(self, project_path: str = "", step_title: str = "") -> None:
        """设置当前项目和步骤信息"""
        self._project_path = project_path
        self._step_title = step_title

    def _save_command_result(self, command: str, output: str) -> str | None:
        """保存命令执行结果到 .worknode/results/ 目录"""
        import datetime
        import random

        if not self._project_path:
            return None

        try:
            results_dir = os.path.join(self._project_path, ".worknode", "results")
            os.makedirs(results_dir, exist_ok=True)

            timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
            random_num = random.randint(1000, 9999)
            filename = f"{timestamp}_{random_num}.md"
            filepath = os.path.join(results_dir, filename)

            with open(filepath, "w", encoding="utf-8") as f:
                f.write(f"# 命令执行结果\n\n")
                f.write(f"**终端**: {self.name}\n\n")
                f.write(f"**命令**: `{command}`\n\n")
                f.write(f"**时间**: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                f.write("---\n\n")
                f.write("```\n")
                f.write(output)
                f.write("\n```\n")

            return filepath
        except Exception:
            return None

    def _save_and_emit_command_result(self, command: str, output: str) -> None:
        """保存命令结果并发射信号"""
        return
        filepath = self._save_command_result(command, output)
        if filepath:
            self._bridge.writeData.emit(f"[命令结果已保存] {filepath}\n")
            if hasattr(self, 'command_finished'):
                self.command_finished.emit(command, filepath)

    # ---------- 路径转换 ----------
    @staticmethod
    def _win_to_wsl_path(win_path: str) -> str:
        """将 Windows 路径转换为 WSL 路径格式"""
        # 先统一将反斜杠替换为正斜杠
        normalized = win_path.replace('\\', '/')
        match = re.match(r'^([A-Za-z]):[/]?(.*)$', normalized)
        if match:
            drive = match.group(1).lower()
            rest = match.group(2).strip('/')
            return f"/mnt/{drive}/{rest}"
        return normalized

    @staticmethod
    def _win_to_gitbash_path(win_path: str) -> str:
        """将 Windows 路径转换为 Git Bash 路径格式

        例：C:\\Users\\foo → /c/Users/foo（区别于 WSL 的 /mnt/c/Users/foo）
        """
        normalized = win_path.replace('\\', '/')
        match = re.match(r'^([A-Za-z]):[/]?(.*)$', normalized)
        if match:
            drive = match.group(1).lower()
            rest = match.group(2).strip('/')
            return f"/{drive}/{rest}"
        return normalized

    # ---------- 清理 ----------
    def showEvent(self, event):
        """终端变为可见时重新适配尺寸。

        输出 Dock 在「开始工作」界面才显示：若 PTY 启动时容器不可见，
        fitAddon.fit() 抛异常（0 尺寸）被忽略，PTY 会停在默认 80x24。
        这里在每次可见时重新 fit，确保 ConPTY 与 xterm.js 宽度一致。
        """
        super().showEvent(event)
        if self._pty and self._pty.isalive():
            try:
                self.web.page().runJavaScript("fitTerminal()")
            except Exception:
                pass

    def closeEvent(self, event):
        self.stop()
        event.accept()
