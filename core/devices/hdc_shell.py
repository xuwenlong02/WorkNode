"""An owned HDC client channel connected to the daemon's actual remote PTY.

Protocol: OpenHarmony developtools_hdc src/common/channel.{h,cpp} and
src/host/client.cpp. Bypass Windows console translation, retaining raw UTF-8
and control keys. Closing this channel closes only its own remote shell.
"""
import codecs
import socket
import struct
import threading

from .tools import system_environment


class HdcShell:
    MAX_PACKET = 8 * 1024 * 1024

    def __init__(self, service, device):
        self._closed = threading.Event()
        self._send_lock = threading.Lock()
        self._buffer = bytearray()
        self._decoder = codecs.getincrementaldecoder('utf-8')('replace')
        self._socket = None
        self.exitstatus = None
        target = device.serial.encode('utf-8')
        if not target or len(target) >= 32 or b'\0' in target:
            raise ValueError('HDC 设备标识长度或格式不正确')
        port = system_environment().get('OHOS_HDC_SERVER_PORT', '8710')
        if not str(port).isascii() or not str(port).isdigit() or not 0 < int(port) <= 65535:
            raise ValueError('OHOS_HDC_SERVER_PORT 必须是有效端口')
        # The normal CLI starts the same local server, using the discovered SDK.
        targets = service.run([service.tool('harmony'), 'list', 'targets'], timeout=12)
        if device.serial not in targets.splitlines():
            raise RuntimeError('设备已断开，请刷新设备列表')
        try:
            self._socket = socket.create_connection(('127.0.0.1', int(port)), timeout=8)
            handshake = self._packet()
            if len(handshake) not in (44, 108) or handshake[:8] != b'OHOS HDC':
                raise RuntimeError('当前 HDC 版本的终端握手不受支持')
            self._send(handshake[:12] + target.ljust(32, b'\0') + handshake[44:])
            self._send(b'shell\0')
            self._socket.settimeout(.2)
        except BaseException:
            self.close()
            raise

    def _packet(self):
        while True:
            if len(self._buffer) >= 4:
                size = struct.unpack_from('!I', self._buffer)[0]
                if not 0 < size <= self.MAX_PACKET:
                    raise OSError('HDC 终端数据包长度不正确')
                if len(self._buffer) >= size + 4:
                    data = bytes(self._buffer[4:size+4])
                    del self._buffer[:size+4]
                    return data
            data = self._socket.recv(65536)
            if not data:
                raise EOFError('HDC 终端已断开')
            self._buffer.extend(data)

    def _send(self, data):
        with self._send_lock:
            if self._closed.is_set():
                raise EOFError('HDC 终端已关闭')
            self._socket.sendall(struct.pack('!I', len(data)) + data)

    def write(self, text):
        data = text.encode('utf-8')
        self._send(data)
        return len(data)

    def read(self, size=4096):
        if self._closed.is_set():
            raise EOFError('HDC 终端已关闭')
        try:
            return self._decoder.decode(self._packet())
        except socket.timeout:
            return ''
        except (EOFError, OSError):
            self.close()
            raise

    def setwinsize(self, rows, cols):
        # HDC's shell channel does not expose a window-size message. Resizing
        # xterm is local; interactive programs retain the remote PTY's size.
        pass

    def isalive(self):
        return not self._closed.is_set()

    def close(self, force=True):
        self._closed.set()
        sock = self._socket
        if sock is not None:
            try:
                sock.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            sock.close()

    terminate = close
