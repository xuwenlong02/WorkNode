"""The existing xterm front end with an agent-owned POSIX PTY."""
import base64
import codecs
import queue
import threading

from ui.terminal_widget import TerminalWidget
from utils.async_worker import run_cpu


class AgentPty:
    def __init__(self, client):
        self.client = client
        self.id = client.call("pty.open", cwd=client.hello["root"])["id"]
        self.exitstatus = None
        self._closed = threading.Event()
        self._chunks = queue.Queue(maxsize=8)
        self._input = queue.Queue(maxsize=64)
        self._input_lock = threading.Lock()
        self._size = None
        self._pending_input = b""
        self._decoder = codecs.getincrementaldecoder("utf-8")("replace")
        threading.Thread(target=self._pump, daemon=True).start()

    def _pump(self):
        try:
            while not self._closed.is_set():
                if self._size:
                    rows, cols = self._size
                    self._size = None
                    self.client.call("pty.resize", id=self.id, rows=rows, cols=cols)
                for _ in range(8):
                    if not self._pending_input:
                        try:
                            self._pending_input = self._input.get_nowait()
                        except queue.Empty:
                            break
                    written = self.client.call("pty.write", id=self.id, data=base64.b64encode(self._pending_input).decode())
                    self._pending_input = self._pending_input[written:]
                    if self._pending_input:
                        break
                result = self.client.call("pty.read", id=self.id)
                data = base64.b64decode(result["data"])
                if data:
                    text = self._decoder.decode(data)
                    while not self._closed.is_set():
                        try:
                            self._chunks.put(text, timeout=.1)
                            break
                        except queue.Full:
                            pass
                elif result["exit_code"] is not None:
                    self.exitstatus = result["exit_code"]
                    break
                else:
                    self._closed.wait(.04)
        except (OSError, ValueError) as exc:
            self.exitstatus = 1
            try:
                self._chunks.put_nowait(f"\r\n[远程终端断开] {exc}\r\n")
            except queue.Full:
                pass
        finally:
            self._closed.set()
            if not self.client.closed:
                try:
                    self.client.call("pty.close", id=self.id)
                except (OSError, ValueError):
                    pass

    def read(self, _size):
        try:
            return self._chunks.get(timeout=.2)
        except queue.Empty:
            if self._closed.is_set():
                raise EOFError()
            return ""

    def write(self, text):
        data = text.encode("utf-8")
        chunks = [data[offset:offset + 4096] for offset in range(0, len(data), 4096)]
        with self._input_lock:
            if self._closed.is_set():
                raise EOFError('远程终端已关闭')
            # Reject before queuing a partial command. The pump only frees slots.
            if self._input.qsize() + len(chunks) > self._input.maxsize:
                raise BufferError('远程终端输入队列已满，请稍后重试')
            for chunk in chunks:
                self._input.put_nowait(chunk)
        return len(data)

    def isalive(self):
        return not self._closed.is_set() or not self._chunks.empty()

    def setwinsize(self, rows, cols):
        self._size = (rows, cols)

    def close(self, force=True):
        self._closed.set()


class RemoteTerminalWidget(TerminalWidget):
    def __init__(self, client, parent=None):
        self.client = client
        self._connecting = False
        self._connection_requests = {}
        super().__init__("Remote", "remote-agent", [], parent, family='bash')

    def _init_pty(self):
        if (not self._accept_pty_start or self._connecting
                or (self._pty is not None and self._pty.isalive() and self._running)):
            return
        generation, stopped, credits = self._begin_session()
        self._link_cwd = ''  # Local process cwd does not describe the remote PTY.
        self._connecting = True
        def connected(pty):
            from PyQt6 import sip
            if sip.isdeleted(self):
                pty.close()
                return
            self._connection_requests.pop(generation, None)
            if (generation != self._session_generation or stopped.is_set()
                    or not self._accept_pty_start):
                pty.close()
                return
            self._connecting = False
            pty.setwinsize(*self._terminal_size)
            self._attach_pty(pty, generation, stopped, credits)
            self._notify_connection('connected')
        def failed(error):
            self._connection_requests.pop(generation, None)
            if generation != self._session_generation or stopped.is_set():
                return
            self._connecting = False
            stopped.set()
            credits.close()
            self._bridge.writeData.emit("[远程终端启动失败] " + error + "\r\n")
            self._notify_connection('failed')
        self._notify_connection('connecting')
        self._worker = run_cpu(self._open_pty, connected, failed)
        self._connection_requests[generation] = self._worker

    def _open_pty(self):
        return AgentPty(self.client)

    def _notify_connection(self,state):
        pass

    def stop(self):
        self._connecting = False
        super().stop()
        self._notify_connection('stopped')

    def get_terminal_metadata(self):
        return {'backend': None, 'buildNumber': None, 'family': self.family}

    def set_working_directory(self, path):
        # Local project navigation cannot silently cd a remote terminal.
        pass

    def get_link_directory(self):
        return self._link_cwd or self.client.hello['root']

    def _on_user_input(self, data):
        # The remote PTY owns termios; raw-mode programs need CR/escapes intact.
        if self._pty and self._pty.isalive():
            try:
                self._pty.write(data)
            except (OSError, ValueError, BufferError) as exc:
                self._bridge.writeData.emit('[远程终端发送失败] ' + str(exc) + '\r\n')

    def execute_command_directly(self, command):
        if self._pty and self._pty.isalive() and command:
            try:
                self._pty.write(command + "\r")
                return True
            except (OSError, ValueError, BufferError) as exc:
                self._bridge.writeData.emit('[远程终端发送失败] ' + str(exc) + '\r\n')
        return False
