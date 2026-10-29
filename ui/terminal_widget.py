"""终端控件 - 基于 QWebEngineView + xterm.js 的伪终端实现

使用 pywinpty 提供真正的 PTY 支持，解决 PowerShell 键盘输入和编码问题。
"""

import os
import json
import re
import shlex
import shutil
import sys
import threading
from collections import deque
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
from core.execution.flow_control import OutputCredits


def command_enter(name: str) -> str:
    """Submit once, using the same input as the terminal's Enter key."""
    return '\n' if name.lower() in ('gitbash', 'bash') else '\r'


def terminal_family(name: str, family: str | None = None) -> str:
    """Shell syntax is independent from a profile's user-facing name."""
    if family is not None:
        if family not in ('powershell', 'cmd', 'bash', 'wsl', 'generic'):
            raise ValueError('不支持的 shell family: ' + family)
        return family
    return {'powershell': 'powershell', 'pwsh': 'powershell', 'cmd': 'cmd',
            'gitbash': 'bash', 'bash': 'bash', 'wsl': 'wsl'}.get(name.lower(), 'generic')


# ──────────────────────────── 环境变量构建 ────────────────────────────

from core.execution.environment import (
    _read_registry_env, _expand_env_refs, _build_full_environment,
)


# ──────────────────────────── Git Bash 定位 ────────────────────────────

def find_git_bash() -> str:
    """Compatibility entry point shared by interactive and preview execution."""
    from core.terminal.profiles import find_git_bash as discover_git_bash
    program = discover_git_bash()
    if program is None:
        raise FileNotFoundError('未找到 Git Bash，请安装 Git for Windows 或配置终端路径')
    return program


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
    renderData = pyqtSignal(str, int)  # PTY stream + parser acknowledgement ticket
    clearTerminal = pyqtSignal()      # 清空终端
    resetTerminal = pyqtSignal()      # New PTY: clear modes as well as scrollback
    terminalOptions = pyqtSignal(str)

    # JS -> Python 信号（通过槽接收）
    dataReceived = pyqtSignal(str)    # 用户输入数据
    resizeRequested = pyqtSignal(int, int)  # 终端大小调整请求

    # 前端就绪信号，用于触发 PTY 启动
    frontendReady = pyqtSignal()
    rendered = pyqtSignal(int)
    linkActivated = pyqtSignal(str)
    directoryChanged = pyqtSignal(str)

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

    @pyqtSlot(int)
    def onRendered(self, ticket):
        self.rendered.emit(ticket)

    @pyqtSlot(str)
    def onLinkActivated(self, reference):
        self.linkActivated.emit(reference)

    @pyqtSlot(str)
    def onDirectoryChanged(self, directory):
        self.directoryChanged.emit(directory)

    @pyqtSlot(result=str)
    def getOptions(self):
        return json.dumps(self.parent().get_terminal_metadata())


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
        return TerminalStrategy(name, name)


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
    _session_output = pyqtSignal(int, str, int)
    _session_ended = pyqtSignal(int, object, str)
    link_activated = pyqtSignal(str)

    def __init__(self, name: str, program: str, args: list[str] = None, parent=None,
                 *, family: str | None = None, env: dict | None = None):
        super().__init__(parent)
        self.name = name
        self.program = program
        self.args = args or []
        self.family = terminal_family(name, family)
        self._environment_overrides = dict(env or {})

        # ── 终端策略 ──
        # Launch is already resolved by a profile; constructing a widget must not
        # discover a different executable based on its display name.
        self._strategy = TerminalStrategy(name, program, self.args)

        # ── PTY 进程 ──
        self._pty: PtyProcess | None = None
        self._read_thread: threading.Thread | None = None
        self._running = False
        self._output_credits = OutputCredits()
        self._session_stop = threading.Event()
        self._session_generation = 0
        self._session_lock = threading.RLock()
        self._terminal_backend = None
        self._temporary_scripts = set()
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
        self._link_cwd: str = ""

        # ── 命令执行结果保存 ──
        self._last_command: str = ""
        self._command_output_buffer = deque(maxlen=128)
        self._is_collecting_output: bool = False
        self._save_output_enabled: bool = False
        self._project_path: str = ""
        self._step_title: str = ""

        # ── 命令历史 ──
        self._command_history: list[str] = []
        self._history_index: int = -1
        self._history_temp_buffer: str = ""

        self._session_output.connect(self._render_session_output)
        self._session_ended.connect(self._on_session_ended)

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
        self._bridge.rendered.connect(self._acknowledge_output)
        self._bridge.linkActivated.connect(self.link_activated)
        self._bridge.directoryChanged.connect(self._on_link_directory_changed)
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
        if self._pty is not None and self._pty.isalive() and self._running:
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
        if self._pty is not None and self._pty.isalive() and self._running:
            return
        generation, stopped, credits = self._begin_session()
        pty = None
        try:
            argv, environment, cwd, backend = self._launch_spec()
            # pywinpty uses `backend or os.environ[...]` before int(backend).
            # The string '0' preserves an explicit ConPTY choice against a
            # different parent-process environment, without mutating os.environ.
            spawn_backend = str(backend) if backend is not None else None
            pty = PtyProcess.spawn(argv, dimensions=self._terminal_size, env=environment,
                                   cwd=cwd, backend=spawn_backend)
            self._terminal_backend = {0: 'conpty', 1: 'winpty'}.get(backend)
            self._attach_pty(pty, generation, stopped, credits)
        except Exception as e:
            import traceback
            print(f"[Terminal] {self.name} PTY 启动失败: {e}", file=sys.stderr, flush=True)
            traceback.print_exc(file=sys.stderr)
            credits.close()
            stopped.set()
            if pty is not None:
                self._close_pty(pty)
            if generation == self._session_generation:
                self._running = False
                self._bridge.writeData.emit(f"[错误] 无法启动 PTY ({self.name}): {e}\r\n")

    def _launch_spec(self):
        """Resolve the executable and spawn options against the same environment."""
        environment = _build_full_environment()
        for key, value in self._environment_overrides.items():
            if os.name == 'nt':
                for old in list(environment):
                    if old.upper() == key.upper():
                        del environment[old]
                key = key.upper()
            if value is None:
                environment.pop(key, None)
                continue
            environment[key] = value
        argv = [shutil.which(self.program, path=environment.get('PATH')) or self.program]
        args = list(self.args)
        cwd = self._pending_cwd or None
        if self.family == 'powershell':
            explicit_entry = any(a.lower() in ('-command', '-encodedcommand', '-file', '-c', '-f')
                                 for a in args)
            if not explicit_entry:
                if '-noexit' not in [a.lower() for a in args]:
                    args.append('-NoExit')
                args += ['-Command', '[Console]::InputEncoding = [System.Text.UTF8Encoding]::new($false); '
                         '[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false); '
                         '$global:OutputEncoding = [Console]::OutputEncoding']
        elif self.family == 'wsl' and cwd:
            args = self._wsl_directory_args(args, self._win_to_wsl_path(cwd))
            cwd = None
        argv += args
        backend = None
        if os.name == 'nt':
            from winpty import Backend
            value = environment.get('PYWINPTY_BACKEND')
            backend = int(value) if value is not None else (
                Backend.ConPTY if sys.getwindowsversion().build >= 17763 else Backend.WinPTY)
            if backend not in (Backend.ConPTY, Backend.WinPTY):
                raise ValueError('PYWINPTY_BACKEND 必须为 0 (ConPTY) 或 1 (WinPTY)')
        return argv, environment, cwd, backend

    @staticmethod
    def _wsl_directory_args(args, cwd):
        args = list(args)
        # --cd must be a wsl option, before --exec/-- or the shell command.
        index = 0
        valued = {'-d', '--distribution', '-u', '--user', '--shell-type'}
        while index < len(args):
            arg = args[index]
            if arg == '--cd':
                del args[index:index + 2]
            elif arg in valued:
                index += 2
            elif arg in ('--', '-e', '--exec') or not arg.startswith('-'):
                break
            else:
                index += 1
        args[index:index] = ['--cd', cwd]
        return args

    def get_terminal_metadata(self):
        build = sys.getwindowsversion().build if os.name == 'nt' else None
        return {'backend': self._terminal_backend, 'buildNumber': build, 'family': self.family}

    def _begin_session(self):
        self._link_cwd = self._pending_cwd or os.getcwd()
        with self._session_lock:
            previous, self._pty = self._pty, None
            self._session_stop.set()
            self._output_credits.close()
            self._session_generation += 1
            self._session_stop = threading.Event()
            self._output_credits = OutputCredits()
            self._running = False
            self._terminal_backend = None
            session = self._session_generation, self._session_stop, self._output_credits
        if previous is not None:
            if self._close_pty(previous):
                self._cleanup_scripts()
        return session

    def _session_current(self, pty, stopped, generation):
        return (generation == self._session_generation and self._pty is pty
                and not stopped.is_set())

    def _attach_pty(self, pty, generation, stopped, credits):
        with self._session_lock:
            if (generation != self._session_generation or stopped.is_set()
                    or not self._accept_pty_start):
                self._close_pty(pty)
                return
            self._pty, self._running = pty, True
            self._bridge.resetTerminal.emit()
            self._bridge.terminalOptions.emit(json.dumps(self.get_terminal_metadata()))
            self._read_thread = threading.Thread(target=self._read_loop,
                args=(pty, stopped, credits, generation), daemon=True)
            self._read_thread.start()

    def _read_loop(self, pty, stopped, credits, generation):
        """A reader owns exactly one PTY, cancellation event and credit window."""
        error = ''
        try:
            while not stopped.is_set() and pty.isalive():
                text = pty.read(4096)
                if not text:
                    continue
                if stopped.is_set():
                    break
                ticket = credits.reserve(len(text.encode('utf-8')))
                if ticket is None:
                    break
                with self._session_lock:
                    if not self._session_current(pty, stopped, generation):
                        credits.acknowledge(ticket)
                        break
                    self._session_output.emit(generation, text, ticket)
        except EOFError:
            pass
        except Exception as exc:
            if not stopped.is_set():
                error = str(exc)
        finally:
            if not stopped.is_set():
                try:
                    self._session_ended.emit(generation, pty, error)
                except RuntimeError:
                    credits.close()  # The owning widget may already be deleted.

    @pyqtSlot(int, str, int)
    def _render_session_output(self, generation, text, ticket):
        # Recheck on the UI thread: queued output may outlive stop/start.
        if generation != self._session_generation or self._session_stop.is_set():
            return
        self._bridge.renderData.emit(text, ticket)
        if self._is_collecting_output and text.strip():
            self._command_output_buffer.append(text)
        if self._is_collecting_output and self._detect_prompt(text):
            self._is_collecting_output = False
            command = self._last_command
            if self._save_output_enabled and command and self._command_output_buffer:
                output = self._strip_prompt_from_output(''.join(self._command_output_buffer))
                if output.strip():
                    self._save_and_emit_command_result(command, output)
            self._save_output_enabled = False
            self._command_output_buffer = deque(maxlen=128)
            self._last_command = ''
            if command:
                self.direct_command_finished.emit(command)

    @pyqtSlot(int, object, str)
    def _on_session_ended(self, generation, pty, error):
        if not self._session_current(pty, self._session_stop, generation):
            return
        self._running = False
        self._session_stop.set()
        self._output_credits.close()
        if error:
            self._bridge.writeData.emit('[终端读取失败] ' + error + '\r\n')
        else:
            try:
                exited = not pty.isalive()
            except Exception:
                exited = False
            if exited:
                code = getattr(pty, 'exitstatus', None)
                suffix = f'，退出码 {code}' if code is not None else ''
                self._bridge.writeData.emit('[终端已退出' + suffix + ']\r\n')
                self._cleanup_scripts()

    @pyqtSlot(int)
    def _acknowledge_output(self, ticket):
        # Globally unique tickets make a late ACK harmless for a new session.
        self._output_credits.acknowledge(ticket)

    def start(self):
        """启动进程（若尚未启动）"""
        self._accept_pty_start = True
        if not self._pty or not self._pty.isalive() or not self._running:
            self._init_pty()

    def stop(self):
        """终止进程"""
        with self._session_lock:
            self._accept_pty_start = False
            self._running = False
            self._session_generation += 1
            self._session_stop.set()
            self._output_credits.close()
            pty, self._pty = self._pty, None
            self._is_collecting_output = False
            self._last_command = ''
        if pty is not None and self._close_pty(pty):
            self._cleanup_scripts()

    @staticmethod
    def _close_pty(pty):
        try:
            pty.close(force=True)
            return not pty.isalive()
        except Exception:
            return False

    def _cleanup_scripts(self):
        for path in list(self._temporary_scripts):
            try:
                os.unlink(path)
            except FileNotFoundError:
                pass
            except OSError:
                continue
            self._temporary_scripts.discard(path)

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
                if getattr(self, 'family', terminal_family(self.name)) == 'bash':
                    data = data.replace('\r\n', '\n').replace('\r', '\n')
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
        self._command_output_buffer = deque(maxlen=128)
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
            sent = self._execute_multiline_command(command)
        else:
            # 单行命令：直接发送到终端
            try:
                eol = command_enter(getattr(self, 'family', self.name))
                self._pty.write(command + eol)
                sent = True
            except Exception as exc:
                self._bridge.writeData.emit('[错误] 发送命令失败: ' + str(exc) + '\r\n')
                sent = False
        if not sent:
            self._is_collecting_output = False
            self._save_output_enabled = False
            self._last_command = ''
        return sent

    def _execute_multiline_command(self, command: str) -> bool:
        """执行多行命令：写入临时脚本文件后调用终端执行。"""
        import tempfile

        # 根据终端类型确定脚本扩展名和解释器
        family = getattr(self, 'family', terminal_family(self.name))
        if family == 'powershell':
            ext = ".ps1"
            # 写入 UTF-8 BOM 以避免中文乱码
            encoding = "utf-8-sig"
        elif family in ('bash', 'wsl'):
            ext = ".sh"
            encoding = "utf-8"
        else:
            self._bridge.writeData.emit('[错误] 此终端不支持多行脚本，请使用任务执行器\r\n')
            return False

        script_path = None
        try:
            # 创建临时脚本文件（放在系统临时目录）
            fd, script_path = tempfile.mkstemp(suffix=ext, prefix="wb_cmd_")
            try:
                with os.fdopen(fd, "w", encoding=encoding, newline="\n") as f:
                    if family == 'powershell':
                        # PowerShell 脚本：设置编码并写入命令
                        f.write(command)
                    elif family in ('bash', 'wsl'):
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
            if family == 'powershell':
                exec_cmd = "& '" + script_path.replace("'", "''") + "'"
            elif family == 'bash':
                # Git Bash: 使用 bash 执行脚本
                bash_path = self._win_to_gitbash_path(script_path)
                exec_cmd = 'bash ' + shlex.quote(bash_path)
            else:
                exec_cmd = 'bash ' + shlex.quote(self._win_to_wsl_path(script_path))

            self._pty.write(exec_cmd + command_enter(family))
            self._temporary_scripts.add(script_path)
            return True

        except Exception as e:
            self._bridge.writeData.emit(f"[错误] 创建临时脚本失败: {e}\n")
            if script_path:
                try:
                    os.unlink(script_path)
                except OSError:
                    pass
            return False

    def set_working_directory(self, path: str) -> None:
        """Use this directory on the next spawn; never type into a live program."""
        if path:
            self._pending_cwd = os.fspath(path)

    def get_link_directory(self):
        return self._link_cwd or self._pending_cwd or self._project_path

    def _on_link_directory_changed(self, directory):
        url = QUrl(directory)
        if not url.isLocalFile():
            return
        if getattr(self, 'client', None) is not None:
            self._link_cwd = url.path()
        elif os.path.isabs(url.toLocalFile()):
            self._link_cwd = url.toLocalFile()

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
