"""终端桥接服务 - 基于 node-pty 的伪终端封装

架构:
    Python (QWebEngineView + xterm.js)  <--WebSocket/QWebChannel-->  node-pty (spawn shell)

数据流:
    用户按键 → xterm.js onData → Python → WebSocket → node-pty.write() → shell stdin
    shell stdout → node-pty onData → WebSocket → Python → xterm.js write()
"""

import asyncio
import json
import os
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from PyQt6.QtCore import QObject, pyqtSignal, QThread


@dataclass
class TerminalProfile:
    """终端配置 Profile"""
    name: str
    shell: str
    args: list[str]
    env: dict = field(default_factory=dict)
    cwd: str = ""
    encoding: str = "utf-8"


# 预定义终端 Profile
POWERSHELL_PROFILE = TerminalProfile(
    name="PowerShell",
    shell="powershell.exe",
    args=["-NoLogo", "-NoExit"],
    env={},
    cwd="",
    encoding="utf-8",
)

WSL_PROFILE = TerminalProfile(
    name="WSL",
    shell="wsl.exe",
    args=["bash", "-i"],
    env={},
    cwd="",
    encoding="utf-8",
)


class TerminalBridge(QObject):
    """终端桥接基类 - 抽象接口"""

    # 信号：数据从 shell 输出到前端
    data_received = pyqtSignal(str)
    # 信号：shell 进程退出
    process_exited = pyqtSignal(int)
    # 信号：错误发生
    error_occurred = pyqtSignal(str)

    def __init__(self, profile: TerminalProfile, parent=None):
        super().__init__(parent)
        self.profile = profile
        self._is_running = False

    def start(self) -> None:
        """启动终端"""
        raise NotImplementedError

    def write(self, data: str) -> None:
        """向终端写入数据（用户输入）"""
        raise NotImplementedError

    def resize(self, cols: int, rows: int) -> None:
        """调整终端大小"""
        raise NotImplementedError

    def terminate(self) -> None:
        """终止终端进程"""
        raise NotImplementedError

    def is_running(self) -> bool:
        return self._is_running


class NodePtyBridge(TerminalBridge):
    """node-pty 桥接实现

    启动一个 node-pty 子进程，通过 WebSocket 或 stdin/stdout 与其通信。
    为简化实现，这里使用 node-pty 的 Python 封装（通过 subprocess 启动 node 脚本）。
    """

    def __init__(self, profile: TerminalProfile, parent=None):
        super().__init__(profile, parent)
        self._process: subprocess.Popen | None = None
        self._read_thread: threading.Thread | None = None
        self._write_queue: list[str] = []
        self._queue_lock = threading.Lock()
        self._node_script_path = os.path.join(
            os.path.dirname(__file__), "terminal_bridge_node.js"
        )

    def start(self) -> None:
        """启动 node-pty 进程"""
        if self._is_running:
            return

        # 确保 node 脚本存在
        self._ensure_node_script()

        # 构建启动参数
        cmd = [
            "node",
            self._node_script_path,
            self.profile.shell,
            json.dumps(self.profile.args),
            self.profile.cwd or os.getcwd(),
            self.profile.encoding,
        ]

        try:
            self._process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=False,  # 使用二进制模式，避免编码问题
                bufsize=0,   # 无缓冲
            )
            self._is_running = True

            # 启动读取线程
            self._read_thread = threading.Thread(target=self._read_loop, daemon=True)
            self._read_thread.start()

        except FileNotFoundError:
            self.error_occurred.emit("[错误] 找不到 node 命令，请确保已安装 Node.js")
        except Exception as e:
            self.error_occurred.emit(f"[错误] 启动终端失败: {e}")

    def _ensure_node_script(self) -> None:
        """确保 node-pty 脚本存在"""
        if os.path.exists(self._node_script_path):
            return

        script_content = '''const { spawn } = require('child_process');

const shell = process.argv[2];
const args = JSON.parse(process.argv[3]);
const cwd = process.argv[4];
const encoding = process.argv[5];

// 尝试加载 node-pty
let pty;
try {
    pty = require('node-pty');
} catch (e) {
    console.error('node-pty not found, trying to install...');
    const { execSync } = require('child_process');
    try {
        execSync('npm install node-pty', { cwd: __dirname, stdio: 'inherit' });
        pty = require('node-pty');
    } catch (installErr) {
        console.error('Failed to install node-pty:', installErr.message);
        process.exit(1);
    }
}

const ptyProcess = pty.spawn(shell, args, {
    name: 'xterm-color',
    cols: 80,
    rows: 24,
    cwd: cwd,
    env: process.env,
});

// 将 pty 输出转发到 stdout
ptyProcess.onData((data) => {
    process.stdout.write(data);
});

// 处理 stdin 输入
process.stdin.on('data', (data) => {
    ptyProcess.write(data.toString());
});

// 处理进程退出
ptyProcess.onExit(({ exitCode }) => {
    process.exit(exitCode);
});

// 处理大小调整信号
process.on('SIGWINCH', () => {
    // 无法直接获取新大小，需要通过其他方式传递
});
'''
        with open(self._node_script_path, 'w', encoding='utf-8') as f:
            f.write(script_content)

    def _read_loop(self) -> None:
        """读取 node-pty 输出的线程"""
        if not self._process or not self._process.stdout:
            return

        try:
            while self._is_running and self._process.poll() is None:
                data = self._process.stdout.read(4096)
                if data:
                    # 尝试用多种编码解码
                    text = self._decode_data(data)
                    if text:
                        self.data_received.emit(text)
                else:
                    time.sleep(0.01)
        except Exception as e:
            if self._is_running:
                self.error_occurred.emit(f"[错误] 读取终端输出失败: {e}")

    def _decode_data(self, data: bytes) -> str:
        """尝试用多种编码解码数据"""
        for encoding in [self.profile.encoding, 'utf-8', 'gbk', 'latin-1']:
            try:
                return data.decode(encoding)
            except (UnicodeDecodeError, LookupError):
                continue
        return data.decode('utf-8', errors='replace')

    def write(self, data: str) -> None:
        """向终端写入数据"""
        if self._process and self._process.stdin and not self._process.stdin.closed:
            try:
                self._process.stdin.write(data.encode(self.profile.encoding))
                self._process.stdin.flush()
            except Exception as e:
                self.error_occurred.emit(f"[错误] 写入终端失败: {e}")

    def resize(self, cols: int, rows: int) -> None:
        """调整终端大小（通过发送特殊信号）"""
        # node-pty 支持 resize，但需要通过 stdin 发送命令
        # 这里简化处理，实际 resize 在 node 脚本中处理
        pass

    def terminate(self) -> None:
        """终止终端进程"""
        self._is_running = False
        if self._process:
            try:
                self._process.terminate()
                self._process.wait(timeout=2)
            except Exception:
                try:
                    self._process.kill()
                except Exception:
                    pass
            self._process = None


class QProcessBridge(TerminalBridge):
    """QProcess 桥接实现（备用方案，当 node-pty 不可用时使用）

    直接使用 Qt 的 QProcess 启动 shell，通过 QProcess 的 readyRead 信号获取输出。
    这是当前 terminal_widget.py 的实现方式，保留作为降级方案。
    """

    def __init__(self, profile: TerminalProfile, parent=None):
        super().__init__(profile, parent)
        self._process = None

    def start(self) -> None:
        from PyQt6.QtCore import QProcess as QtProcess

        self._process = QtProcess(self)
        self._process.setProgram(self.profile.shell)
        self._process.setArguments(self.profile.args)
        self._process.setProcessChannelMode(QtProcess.ProcessChannelMode.MergedChannels)

        # 连接信号
        self._process.readyReadStandardOutput.connect(self._on_stdout_ready)
        self._process.finished.connect(self._on_process_finished)
        self._process.errorOccurred.connect(self._on_error)

        self._process.start()
        self._is_running = True

    def _on_stdout_ready(self) -> None:
        if not self._process:
            return
        data = self._process.readAllStandardOutput()
        raw_bytes = data.data()

        # 尝试多种编码
        text = self._decode_bytes(raw_bytes)
        self.data_received.emit(text)

    def _decode_bytes(self, raw_bytes: bytes) -> str:
        for encoding in [self.profile.encoding, 'utf-8', 'gbk']:
            try:
                return raw_bytes.decode(encoding)
            except (UnicodeDecodeError, LookupError):
                continue
        return raw_bytes.decode('utf-8', errors='replace')

    def _on_process_finished(self, exit_code: int) -> None:
        self._is_running = False
        self.process_exited.emit(exit_code)

    def _on_error(self, error) -> None:
        self.error_occurred.emit(f"[错误] 进程错误: {error}")

    def write(self, data: str) -> None:
        if self._process and self._process.state() != 0:  # NotRunning = 0
            self._process.write(data.encode(self.profile.encoding))

    def resize(self, cols: int, rows: int) -> None:
        pass

    def terminate(self) -> None:
        if self._process:
            self._process.terminate()
            if not self._process.waitForFinished(2000):
                self._process.kill()
            self._is_running = False


class TerminalBridgeFactory:
    """终端桥接工厂"""

    @staticmethod
    def create_bridge(name: str, use_node_pty: bool = True) -> TerminalBridge:
        """创建终端桥接

        Args:
            name: 终端名称 ("PowerShell" 或 "WSL")
            use_node_pty: 是否使用 node-pty（如果不可用则自动降级到 QProcess）
        """
        if name == "PowerShell":
            profile = POWERSHELL_PROFILE
        elif name == "WSL":
            profile = WSL_PROFILE
        else:
            raise ValueError(f"未知的终端类型: {name}")

        if use_node_pty:
            # 检查 node 是否可用
            if TerminalBridgeFactory._check_node_available():
                return NodePtyBridge(profile)

        # 降级到 QProcess
        return QProcessBridge(profile)

    @staticmethod
    def _check_node_available() -> bool:
        """检查 node 是否可用"""
        try:
            subprocess.run(
                ["node", "--version"],
                capture_output=True,
                timeout=5,
            )
            return True
        except (FileNotFoundError, subprocess.TimeoutExpired):
            return False
