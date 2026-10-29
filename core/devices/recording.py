"""Owned Android screenrecord and MP4 validation, independent of a desktop window."""
import os
from pathlib import Path
import shlex
import struct
import threading
import time
import uuid


def validate_mp4(path):
    """Require a finalized ISO BMFF movie, without loading its media data."""
    path = Path(path)
    size = path.stat().st_size
    boxes = set()
    with path.open('rb') as stream:
        offset = 0
        while offset + 8 <= size:
            stream.seek(offset)
            length, kind = struct.unpack('>I4s', stream.read(8))
            header = 8
            if length == 1:
                raw = stream.read(8)
                if len(raw) != 8:
                    break
                length, header = struct.unpack('>Q', raw)[0], 16
            elif length == 0:
                length = size - offset
            if length < header or offset + length > size:
                raise RuntimeError('录屏文件不完整，未作为成功结果保存')
            if kind in (b'moov', b'mdat') and length <= header:
                raise RuntimeError('录屏文件没有有效视频数据')
            boxes.add(kind)
            offset += length
    if not {b'ftyp', b'moov', b'mdat'} <= boxes:
        raise RuntimeError('录屏文件尚未完成 MP4 收尾，未作为成功结果保存')
    return size


class AndroidRecording:
    def __init__(self, service, device, owner, destination, callback, shared_session=None):
        self.id = uuid.uuid4().hex
        self.service, self.device, self.owner = service, device, str(owner)
        self.destination, self.callback = Path(destination), callback
        self.shared_session = shared_session
        self.done, self._stop = threading.Event(), threading.Event()
        self.remote = '/data/local/tmp/worknode-record-' + self.id
        self.pid, self.start_time = None, ''
        self._thread = None

    def start(self):
        if self.device.platform != 'android':
            raise ValueError('此录屏后端仅用于 Android')
        self._thread = threading.Thread(target=self._run, name='screenrecord-' + self.id[:8], daemon=False)
        self._thread.start()
        return self

    def stop(self):
        self._stop.set()

    def _emit(self, **value):
        self.callback(dict(id=self.id, owner=self.owner, device_key=self.device.key, **value))

    def _shell(self, args, timeout=10):
        return self.service.shell(self.device, args, timeout=timeout)

    def _status(self):
        return self._shell(['sh', '-c', 'cat ' + shlex.quote(self.remote + '/exit') + ' 2>/dev/null || true']).strip()

    def _interrupt(self):
        if self.pid is None or self._status().isdigit():
            return
        command = self._shell(['cat', f'/proc/{self.pid}/cmdline']).replace('\0', ' ')
        stat = self._shell(['cat', f'/proc/{self.pid}/stat'])
        start = stat[stat.rindex(') ') + 2:].split()[19]
        if self.remote not in command or start != self.start_time:
            raise RuntimeError('录屏进程身份已变化，未向它发送停止信号')
        self._shell(['kill', '-INT', str(self.pid)])

    def _run(self):
        lease, created, finished = None, False, False
        error, result = '', ''
        cleanup_error = ''
        temporary = self.destination.with_name(self.destination.stem + '.' + self.id + '.part.mp4')
        try:
            shared = self.shared_session
            if not (shared and shared.device.key == self.device.key and shared.owner == self.owner
                    and shared.state == 'external_window'):
                lease = self.service.acquire(self.device, self.owner, 'recording')
            if self._stop.is_set():
                raise RuntimeError('录屏启动已取消')
            self._shell(['sh', '-c', 'command -v screenrecord'])
            self._shell(['mkdir', self.remote])
            created = True
            remote_file = self.remote + '/record.mp4'
            script = '( ' + shlex.join(['screenrecord', '--time-limit', '180', '--bit-rate', '8000000', remote_file])
            script += ' >' + shlex.quote(self.remote + '/log') + ' 2>&1 & p=$!; echo "$p" >' + shlex.quote(self.remote + '/pid')
            script += '; wait "$p"; echo "$?" >' + shlex.quote(self.remote + '/exit') + ' ) </dev/null >/dev/null 2>&1 &'
            self._shell(['sh', '-c', script])
            for _ in range(20):
                text = self._shell(['sh', '-c', 'cat ' + shlex.quote(self.remote + '/pid') + ' 2>/dev/null || true'])
                if text.isdecimal():
                    self.pid = int(text)
                    break
                time.sleep(.1)
            if not self.pid or self._status().isdigit():
                raise RuntimeError('设备录屏未启动：' + self._shell(['cat', self.remote + '/log'])[-1500:])
            stat = self._shell(['cat', f'/proc/{self.pid}/stat'])
            self.start_time = stat[stat.rindex(') ') + 2:].split()[19]
            self._emit(kind='state', state='recording', message='Android 正在录屏（无声，最长 180 秒）')
            deadline, stopping_at = time.monotonic() + 195, None
            while time.monotonic() < deadline:
                status = self._status()
                if status.isdecimal():
                    finished = True
                    if int(status) not in (0, 130):
                        raise RuntimeError('设备录屏失败：' + self._shell(['cat', self.remote + '/log'])[-1500:])
                    break
                if self._stop.is_set() and stopping_at is None:
                    self._interrupt()
                    stopping_at = time.monotonic()
                    self._emit(kind='state', state='finishing', message='正在完成 MP4 并拉取文件…')
                if stopping_at and time.monotonic() - stopping_at > 15:
                    raise RuntimeError('设备录屏停止超时，请检查设备连接')
                time.sleep(.2)
            if not finished:
                raise RuntimeError('设备录屏超时')
            size = self._shell(['sh', '-c', 'wc -c < ' + shlex.quote(remote_file)])
            if not size.isdecimal() or not 0 < int(size) <= 512 * 1024 * 1024:
                raise RuntimeError('录屏文件为空或超过 512 MiB 上限')
            self.destination.parent.mkdir(parents=True, exist_ok=True)
            self.service.pull(self.device, remote_file, temporary, timeout=120)
            validate_mp4(temporary)
            os.replace(temporary, self.destination)
            result = str(self.destination)
        except Exception as exc:
            error = str(exc)
        finally:
            try:
                if self.pid and not finished:
                    self._interrupt()
                    for _ in range(25):
                        if self._status().isdigit():
                            finished = True
                            break
                        time.sleep(.2)
                if created and (finished or self.pid is None):
                    self._shell(['rm', '-rf', self.remote])
                elif created:
                    cleanup_error = '设备录屏进程仍在收尾，临时目录已保留：' + self.remote
            except Exception as exc:
                cleanup_error = '清理未完成：' + str(exc)
            temporary.unlink(missing_ok=True)
            if lease:
                self.service.release(lease)
            self.done.set()
            self._emit(kind='finished', path=result, error=(error + '\n' + cleanup_error).strip())
