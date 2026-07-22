"""终端控件 - 基于 QWebEngineView + xterm.js 的伪终端实现

使用 pywinpty 提供真正的 PTY 支持，解决 PowerShell 键盘输入和编码问题。
"""

import os
import re
import threading
from dataclasses import dataclass, field
from typing import Callable

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout,
    QSizePolicy,
)
from PyQt6.QtCore import pyqtSlot, pyqtSignal, QObject, QUrl
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebChannel import QWebChannel

# 导入 pywinpty
from winpty import PtyProcess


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


class TerminalStrategyFactory:
    """终端策略工厂"""

    _strategies = {
        "PowerShell": PowerShellStrategy,
        "WSL": WSLStrategy,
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
        self._init_pty()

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
        self._channel.registerObject("bridge", self._bridge)
        self.web.page().setWebChannel(self._channel)

        # 加载 xterm.html（使用 file:// 协议确保子资源正确加载）
        html_path = os.path.join(os.path.dirname(__file__), "terminal", "xterm.html")
        url = QUrl.fromLocalFile(html_path)
        self.web.load(url)

    # ---------- PTY 管理 ----------
    def _init_pty(self):
        """初始化 PTY 进程"""
        try:
            # 启动 PTY 进程
            cmd = self.program + " " + " ".join(self.args)
            self._pty = PtyProcess.spawn(cmd, dimensions=(24, 80))
            self._running = True

            # 启动读取线程
            self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._read_thread.start()

            # 如果是 PowerShell，设置 UTF-8 编码
            if self.name == "PowerShell":
                self._pty.write("[Console]::OutputEncoding = [System.Text.Encoding]::UTF8\r\n")
                self._pty.write("$OutputEncoding = [System.Text.Encoding]::UTF8\r\n")

        except Exception as e:
            self._bridge.writeData.emit(f"[错误] 无法启动 PTY: {e}\n")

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
                        if self._save_output_enabled and self._last_command and self._command_output_buffer:
                            full_output = "".join(self._command_output_buffer)
                            full_output = self._strip_prompt_from_output(full_output)
                            if full_output.strip():
                                self._save_and_emit_command_result(self._last_command, full_output)
                        self._save_output_enabled = False
                        self._command_output_buffer = []
                        self._last_command = ""

            except Exception:
                break

    def start(self):
        """启动进程（若尚未启动）"""
        if not self._pty or not self._pty.isalive():
            self._init_pty()

    def stop(self):
        """终止进程"""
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
        """用户输入数据 → PTY stdin"""
        if self._pty and self._pty.isalive():
            try:
                self._pty.write(data)
            except Exception:
                pass

    @pyqtSlot(int, int)
    def _on_resize(self, cols: int, rows: int):
        """调整终端大小"""
        if self._pty:
            try:
                self._pty.setwinsize(rows, cols)
            except Exception:
                pass

    # ---------- 命令执行 ----------
    def execute_command_directly(self, command: str) -> None:
        """程序内部执行命令（点击执行按钮时使用），会保存输出到文件"""
        if not command:
            return
        if not self._pty or not self._pty.isalive():
            self._bridge.writeData.emit("[错误] 终端进程未运行\n")
            return

        # PowerShell：将行继续符 \\ 去掉，合并为一行（避免多行参数被解析为独立命令）
        if self.name == "PowerShell":
            command = self._normalize_powershell_command(command)

        self._save_output_enabled = True
        self._last_command = command
        self._command_output_buffer = []
        self._is_collecting_output = True

        # 记录命令历史
        if not self._command_history or self._command_history[-1] != command:
            self._command_history.append(command)
        self._history_index = len(self._command_history)
        self._history_temp_buffer = ""

        # 在终端显示命令并执行
        self._bridge.writeData.emit(command + "\n")
        try:
            self._pty.write(command + "\r\n")
        except Exception:
            pass

    @staticmethod
    def _normalize_powershell_command(command: str) -> str:
        """规范化 PowerShell 命令：移除行继续符 \\，合并为一行。

        PowerShell 的 \\ 是行继续符，但在 PTY 中多行输入会导致
        每一行被当作独立命令解析。去掉 \\ 并把参数合并到一行。
        """
        lines = command.splitlines()
        result_parts: list[str] = []
        for line in lines:
            stripped = line.rstrip()
            if stripped.endswith("\\"):
                # 去掉行尾的 \\ 和空白，保留前面内容
                result_parts.append(stripped[:-1].rstrip())
            else:
                result_parts.append(stripped)
        # 用空格连接所有部分
        return " ".join(result_parts)

    def set_working_directory(self, path: str) -> None:
        """设置工作目录（cd 到指定路径）"""
        if self._pty and self._pty.isalive():
            if self.name == "WSL":
                wsl_path = self._win_to_wsl_path(path)
                try:
                    self._pty.write(f"cd '{wsl_path}'\r\n")
                except Exception:
                    pass
            else:
                try:
                    self._pty.write(f"cd '{path}'\r\n")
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
        """保存命令执行结果到 .workbuddy/results/ 目录"""
        import datetime
        import random

        if not self._project_path:
            return None

        try:
            results_dir = os.path.join(self._project_path, ".workbuddy", "results")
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

    # ---------- 清理 ----------
    def closeEvent(self, event):
        self.stop()
        event.accept()
