"""An owned interactive ADB/HDC client in a local PTY, with queued GUI input."""
import queue
import os
import sys
import threading
from .tools import system_environment


class DevicePty:
    def __init__(self,service,device,owner,rows=24,cols=80,spawn=None):
        self.service,self.device,self.owner = service,device,str(owner)
        self._closed = threading.Event()
        self._ready = threading.Event()
        self.done = threading.Event()
        self._input = queue.Queue(maxsize=64)
        self._lock = threading.RLock()
        self._size = None
        self._closing = False
        self._error = ''
        self._lease = service.acquire(device,self.owner,'设备终端')
        self._pty = None
        try:
            if spawn is None and device.platform == 'harmony':
                from .hdc_shell import HdcShell
                self._pty = HdcShell(service,device)
            else:
                self._pty = self._spawn(spawn,rows,cols)
        except BaseException:
            service.release(self._lease)
            self.done.set()
            raise
        threading.Thread(target=self._pump,name='device-shell-input',daemon=True).start()

    def _spawn(self,spawn,rows,cols):
        if spawn is None:
            from winpty import PtyProcess
            spawn = PtyProcess.spawn
        argv = self.service.argv(self.device)+(['shell','-tt'] if self.device.platform == 'android' else ['shell'])
        options = dict(dimensions=(rows,cols),env=system_environment())
        if os.name == 'nt':
            options['backend'] = '0' if sys.getwindowsversion().build >= 17763 else '1'
        return spawn(argv,**options)

    @property
    def exitstatus(self):
        try:
            return getattr(self._pty,'exitstatus',None)
        except Exception:
            return None

    def _pump(self):
        try:
            while not self._closed.is_set():
                with self._lock:
                    size,self._size = self._size,None
                if size:
                    self._pty.setwinsize(*size)
                try:
                    data = self._input.get(timeout=.04)
                except queue.Empty:
                    continue
                # Retain early keystrokes until the remote shell has connected.
                while not self._ready.wait(.05):
                    if self._closed.is_set():
                        return
                limit = 4096
                for offset in range(0,len(data),limit):
                    pending = data[offset:offset+limit].encode('utf-8')
                    while pending and not self._closed.is_set():
                        sent = self._pty.write(pending.decode('utf-8'))
                        if sent is None or sent == 0:
                            pending = b''
                        elif not isinstance(sent,int) or sent <= 0 or sent > len(pending):
                            raise OSError('Invalid terminal write count')
                        else:
                            pending = pending[sent:]
                    if offset+limit < len(data) and self._closed.wait(.003):
                        return
        except Exception:
            self._error = '设备终端输入通道已断开'
        finally:
            self.close()

    def read(self,size=4096):
        try:
            text = self._pty.read(size)
        except (EOFError,OSError):
            self.close()
            raise
        if text:
            self._ready.set()
        return text

    def write(self,text):
        if len(text.encode('utf-8')) > 65536:
            raise BufferError('单次终端输入不能超过 64 KiB')
        with self._lock:
            if self._closed.is_set():
                raise EOFError('设备终端已关闭')
            try:
                self._input.put_nowait(text)
            except queue.Full as exc:
                raise BufferError('终端输入繁忙，请稍后重试') from exc
        return len(text)

    def setwinsize(self,rows,cols):
        with self._lock:
            self._size = (max(2,min(rows,500)),max(2,min(cols,1000)))

    def isalive(self):
        return not self.done.is_set()

    def close(self,force=True):
        self._closed.set()
        with self._lock:
            if self.done.is_set() or self._closing:
                return
            self._closing = True
        def finish():
            try:
                try:
                    self._pty.close(force=True)
                except Exception:
                    self._pty.terminate(force=True)
                if self._pty.isalive():
                    self._pty.terminate(force=True)
                if not self._pty.isalive():
                    self.service.release(self._lease)
                    while not self._input.empty():
                        try:
                            self._input.get_nowait()
                        except queue.Empty:
                            break
                    self.done.set()
            except Exception:
                self._error = '设备终端进程关闭失败'
            finally:
                with self._lock:
                    self._closing = False
        threading.Thread(target=finish,name='close-device-shell',daemon=True).start()
