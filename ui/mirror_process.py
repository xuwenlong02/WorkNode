"""Detached launch and local single-instance activation; no device commands over IPC."""
import hashlib
import json
import os
from pathlib import Path
import sys

from PyQt6.QtCore import QObject, QLockFile, QProcess, QProcessEnvironment, QIODevice, QTimer, pyqtSignal
from PyQt6.QtNetwork import QLocalServer, QLocalSocket

from config.runtime_paths import APP_ROOT, data_root, state_dir


def launch_mirror(project=''):
    executable = Path(sys.executable)
    windowless = executable.with_name('pythonw.exe')
    if os.name == 'nt' and windowless.is_file():
        executable = windowless
    entry = APP_ROOT/'mirror_main.py'
    if not entry.is_file():
        raise OSError('缺少独立投屏入口，请更新或修复 WorkNode 安装')
    logs = state_dir()/'logs'
    logs.mkdir(parents=True, exist_ok=True)
    process = QProcess()
    process.setProgram(str(executable))
    process.setArguments(['-X', 'utf8', str(entry), '--project', str(project)])
    process.setWorkingDirectory(str(APP_ROOT))
    env = QProcessEnvironment.systemEnvironment()
    env.insert('PYTHONUTF8', '1')
    env.insert('QT_API', 'pyqt6')
    process.setProcessEnvironment(env)
    process.setStandardOutputFile(str(logs/'mirror-launcher.log'), QIODevice.OpenModeFlag.Append)
    process.setStandardErrorFile(str(logs/'mirror-launcher.log'), QIODevice.OpenModeFlag.Append)
    ok, pid = process.startDetached()
    if not ok:
        raise OSError('无法启动独立投屏进程：' + process.errorString())
    return pid


class MirrorInstance(QObject):
    activated = pyqtSignal(str)

    def __init__(self, parent=None, *, root=None):
        super().__init__(parent)
        root = Path(root) if root is not None else data_root()
        directory = root/'.worknode'
        directory.mkdir(parents=True, exist_ok=True)
        self.name = 'worknode-mirror-' + hashlib.sha256(os.path.normcase(str(root.resolve())).encode()).hexdigest()[:24]
        self.lock = QLockFile(str(directory/'mirror-window.lock'))
        self.lock.setStaleLockTime(0)
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._accept)

    def claim(self):
        if not self.lock.tryLock(0):
            return False
        QLocalServer.removeServer(self.name)  # Only the native lock owner may remove a stale endpoint.
        if not self.server.listen(self.name):
            self.lock.unlock()
            raise OSError('无法创建投屏窗口的本机通信通道：' + self.server.errorString())
        return True

    def notify(self, project='', timeout=100):
        socket = QLocalSocket()
        socket.connectToServer(self.name)
        if not socket.waitForConnected(timeout):
            return False
        socket.write(json.dumps(dict(project=str(project)), ensure_ascii=False).encode('utf-8') + b'\n')
        written = socket.bytesToWrite() == 0 or socket.waitForBytesWritten(timeout)
        socket.disconnectFromServer()
        return written

    def _accept(self):
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            socket.setParent(self)
            buffer = bytearray()
            def read(socket=socket, buffer=buffer):
                buffer.extend(bytes(socket.readAll()))
                if len(buffer) > 8192:
                    socket.abort()
                elif b'\n' in buffer:
                    try:
                        value = json.loads(buffer.split(b'\n', 1)[0])
                        project = value['project']
                        if set(value) != {'project'} or not isinstance(project, str) or '\x00' in project or len(project) > 4096:
                            raise ValueError('invalid activation')
                    except (ValueError, KeyError, TypeError):
                        socket.abort()
                    else:
                        self.activated.emit(project)
                        socket.disconnectFromServer()
            socket.readyRead.connect(read)
            socket.disconnected.connect(socket.deleteLater)
            timer = QTimer(socket)
            timer.setSingleShot(True)
            timer.timeout.connect(socket.abort)
            timer.start(2000)
            read()

    def close(self):
        self.server.close()
        self.lock.unlock()
