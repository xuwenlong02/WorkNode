"""Embedded scrcpy 5.0.1 video/control transport; no desktop window capture.

Wire format follows Genymobile/scrcpy v5.0.1 Streamer.java/control_msg.c.
That version adds SESSION records on rotation; older formats are not guessed.
"""
from __future__ import annotations

from pathlib import Path
import re
import shlex
import socket
import struct
import threading
import time

from .models import Frame, MirrorError

VERSION = '5.0.1'
MAX_ENCODED_PACKET = 16 * 1024 * 1024


def video_record(stream):
    """Read one bounded 5.x session/config/media record from an exact reader."""
    header = stream(12)
    flags, size = struct.unpack('>QI', header)
    if flags & (1 << 63):
        _, width, height = struct.unpack('>III', header)
        if not 0 < width <= 8192 or not 0 < height <= 8192 or width * height * 3 > 64 * 1024 * 1024:
            raise MirrorError('scrcpy 视频尺寸无效')
        return 'session', (width, height)
    if not 0 < size <= MAX_ENCODED_PACKET:
        raise MirrorError('scrcpy 视频包长度无效')
    return ('config' if flags & (1 << 62) else 'media'), stream(size)


def control_packet(command, size):
    kind = command['type']
    if kind in ('replace_text','focus_text','replace_focused_text'):
        steps = []
        if kind != 'replace_focused_text':
            steps = [dict(type=event,x=command['x'],y=command['y']) for event in ('touch_down','touch_up')]
        if kind != 'focus_text':
            steps += [dict(type='select_all'),dict(type='key',key_code=67)]
        if kind != 'focus_text' and command['text']:
            steps.append(dict(type='text',text=command['text']))
        return b''.join(control_packet(step,size) for step in steps)
    if kind == 'text':
        text = command['text'].encode('utf-8')
        return struct.pack('>BQBI',9,0,1,len(text)) + text  # Clipboard + PASTE, full Unicode.
    if kind == 'select_all':
        return b''.join(struct.pack('>BBIII',0,action,29,0,0x1000) for action in (0,1))
    if kind == 'key':
        return b''.join(struct.pack('>BBIII', 0, action, command['key_code'], 0, 0) for action in (0, 1))
    if kind == 'mouse_hover':
        # scrcpy v5.0.1 mouse_sdk.c: HOVER_MOVE + POINTER_ID_MOUSE selects
        # Android SOURCE_MOUSE / TOOL_TYPE_MOUSE, with no buttons held.
        return struct.pack('>BBQiiHHHII', 2, 7, (1 << 64)-1, command['x'], command['y'],
                           size[0], size[1], 0xffff, 0, 0)
    action = {'touch_down': 0, 'touch_up': 1, 'touch_move': 2}.get(kind)
    if action is None:
        raise MirrorError('Android 内嵌投屏不支持：' + kind)
    # scrcpy's generic (-2) and virtual (-3) fingers remain simultaneously down.
    return struct.pack('>BBQiiHHHII', 2, action, (1 << 64) - 2 - command.get('finger', 0), command['x'], command['y'],
                       size[0], size[1], 0 if action == 1 else 0xffff, 0, 0)


class H264Decoder:
    def __init__(self):
        try:
            import av
        except ImportError as exc:
            raise MirrorError('Android 内嵌投屏需要 PyAV，请安装项目 requirements.txt') from exc
        self.av = av
        self.reset()

    def reset(self):
        self.codec = self.av.CodecContext.create('h264', 'r')
        self.codec.thread_count = 1
        self.config = b''

    def decode(self, kind, payload):
        if kind == 'config':
            self.config += payload
            if len(self.config) > MAX_ENCODED_PACKET:
                raise MirrorError('scrcpy 编码配置过大')
            return ()
        packet = self.av.Packet(self.config + payload)
        self.config = b''
        frames = []
        for frame in self.codec.decode(packet):
            if frame.width * frame.height * 3 > 64 * 1024 * 1024:
                raise MirrorError('scrcpy 解码尺寸过大')
            rgb = frame.reformat(format='rgb24')
            plane = rgb.planes[0]
            frames.append(Frame(rgb.width, rgb.height, plane.line_size,
                                bytes(plane)[:plane.line_size * rgb.height]))
        return frames


class AndroidStream:
    def __init__(self, session):
        self.session = session
        self.service = session.service
        self.device = session.device
        self.port = None
        self.remote = '/data/local/tmp/worknode-scrcpy-' + session.id + '.jar'
        self.pid_file = self.remote + '.pid'
        self.video = None
        self.control = None
        self._lock = threading.RLock()
        self._closed = threading.Event()

    def _check(self):
        if self._closed.is_set() or self.session._cancelled.is_set():
            raise MirrorError('Android 投屏已取消')

    def _socket(self):
        self._check()
        sock = socket.create_connection(('127.0.0.1', self.port), timeout=.5)
        sock.settimeout(.5)
        with self._lock:
            if self._closed.is_set() or self.session._cancelled.is_set():
                sock.close()
                raise MirrorError('Android 投屏已取消')
        return sock

    def _recv(self, sock, count, deadline=None):
        data = bytearray()
        while len(data) < count:
            self._check()
            if deadline is not None and time.monotonic() >= deadline:
                raise MirrorError('Android 投屏等待首帧超时')
            try:
                part = sock.recv(count - len(data))
            except socket.timeout:
                if self.session._process.poll() is not None:
                    raise MirrorError('scrcpy 设备端已退出：' + '\n'.join(self.session._stderr)[-3000:])
                continue
            if not part:
                raise MirrorError('scrcpy 视频连接已关闭')
            data.extend(part)
        return bytes(data)

    def run(self):
        decoder = H264Decoder()  # Check the dependency before modifying the device.
        opts = self.session.options
        executable = Path(opts.scrcpy_path or self.service.tool('scrcpy'))
        version = self.service.run([str(executable), '--version'], timeout=6)
        if not re.search(r'^scrcpy 5\.0\.1(?:\s|$)', version, re.M):
            raise MirrorError('多设备 Android 内嵌投屏需要 scrcpy 5.0.1；当前：' + version[:150])
        server = executable.parent / 'scrcpy-server'
        if not server.is_file():
            raise MirrorError('未找到与 scrcpy 5.0.1 配套的 scrcpy-server：' + str(server))
        args = self.service.argv(self.device)
        scid = int(self.session.id[:8], 16) & 0x7fffffff
        try:
            self._check()
            self.service.push(self.device, server, self.remote, timeout=20)
            self._check()
            result = self.service.run(args + ['forward', 'tcp:0', f'localabstract:scrcpy_{scid:08x}'], timeout=8)
            if not result.isdecimal() or not 0 < int(result) <= 65535:
                raise MirrorError('ADB 没有返回本次投屏转发端口')
            self.port = int(result)
            self._check()
            command = [f'CLASSPATH={self.remote}', 'app_process', '/', 'com.genymobile.scrcpy.Server', VERSION,
                       f'scid={scid:08x}', 'tunnel_forward=true', 'audio=false', 'video_codec=h264',
                       'control=true', 'clipboard_autosync=false', 'power_on=false', 'cleanup=false',
                       'log_level=warn', f'max_size={opts.max_size}', f'max_fps={opts.frame_rate}',
                       f'video_bit_rate={opts.bit_rate_mbps * 1000000}']
            # Save the child's PID AND kernel start time before waiting. Closing an
            # ADB client before socket acceptance does not reliably kill its child.
            script = (shlex.join(command) + ' & _worknode_pid=$!; cat "/proc/$_worknode_pid/stat" > '
                      + shlex.quote(self.pid_file) + '; wait "$_worknode_pid"')
            process = self.session._spawn(args + ['shell', script])
            threading.Thread(target=self.session._drain_stdout, args=(process,), daemon=True).start()
            self.session._state('connecting', '正在连接 Android 内嵌投屏')
            deadline = time.monotonic() + opts.connect_timeout
            # ADB may accept before app_process starts listening on the abstract socket.
            while time.monotonic() < deadline:
                self._check()
                sock = None
                try:
                    sock = self._socket()
                    if self._recv(sock, 1, min(deadline, time.monotonic() + 1)) != b'\0':
                        raise MirrorError('scrcpy 握手无效')
                    with self._lock:
                        self._check()
                        self.video = sock
                    break
                except (OSError, MirrorError):
                    if sock:
                        sock.close()
                    if process.poll() is not None:
                        raise MirrorError('scrcpy 启动失败：' + '\n'.join(self.session._stderr)[-3000:])
                    self.session._cancelled.wait(.1)
            else:
                raise MirrorError('Android 投屏连接超时')
            with self._lock:
                self.control = self._socket()
                self._check()
            self._recv(self.video, 64, deadline)  # UTF-8 device name, zero-padded.
            if self._recv(self.video, 4, deadline) != b'h264':
                raise MirrorError('scrcpy 未返回 H.264 视频流')
            threading.Thread(target=self.session._input_loop, daemon=True).start()
            size = None
            while not self.session._cancelled.is_set():
                first_deadline = None if self.session._first_frame.is_set() else deadline
                kind, payload = video_record(lambda count: self._recv(self.video, count, first_deadline))
                if kind == 'session':
                    size = payload
                    decoder.reset()
                    continue
                if size is None:
                    raise MirrorError('scrcpy 缺少视频会话尺寸')
                for frame in decoder.decode(kind, payload):
                    self._check()
                    if (frame.width, frame.height) != size:
                        raise MirrorError('scrcpy 解码尺寸与会话不一致')
                    self.session.latest_frame = frame
                    if not self.session._first_frame.is_set():
                        self.session._first_frame.set()
                        self.session._state('streaming', 'Android 实时投屏已连接')
                    self.session._emit('frame', frame=frame)
        finally:
            self.close()
            self._terminate_remote()
            if self.port is not None:
                try:
                    self.service.run(args + ['forward', '--remove', f'tcp:{self.port}'], timeout=5)
                except Exception as exc:
                    self.session._emit('error', '清理本次 ADB 转发失败：' + str(exc))
            try:
                self.service.shell(self.device, ['rm', '-f', self.remote, self.pid_file], timeout=5)
            except Exception as exc:
                self.session._emit('error', '清理本次 scrcpy 文件失败：' + str(exc))

    @staticmethod
    def _identity(stat):
        pid = stat.partition(' ')[0]
        fields = stat.rpartition(') ')[2].split()
        if not pid.isdecimal() or int(pid) <= 1 or len(fields) < 20 or not fields[19].isdecimal():
            raise MirrorError('无法验证本次 scrcpy 进程身份')
        return pid, fields[19]

    def _terminate_remote(self):
        if self.session._process is None:
            return
        try:
            recorded = self.service.shell(self.device, ['cat', self.pid_file], timeout=5)
            pid, start = self._identity(recorded)
            try:
                current = self.service.shell(self.device, ['cat', f'/proc/{pid}/stat'], timeout=5)
            except RuntimeError:
                return  # The process exited after our sockets closed.
            if self._identity(current) != (pid, start):
                return  # PID was reused: it no longer belongs to this session.
            # Recheck start time and kill in ONE remote shell, avoiding another
            # host round trip between identity validation and the signal.
            script = ('_worknode_stat=$(cat /proc/' + pid + '/stat 2>/dev/null) || exit 0; '
                      '_worknode_fields=${_worknode_stat##*) }; set -- $_worknode_fields; '
                      'shift 19; [ "$1" = ' + shlex.quote(start) + ' ] || exit 0; kill ' + pid)
            self.service.shell(self.device, ['sh', '-c', script], timeout=5)
        except Exception as exc:
            self.session._emit('error', '无法确认本次 scrcpy 设备进程已清理：' + str(exc))

    def send(self, command):
        with self._lock:
            frame = self.session.latest_frame
            if self.control is None or frame is None:
                raise MirrorError('Android 控制连接尚未就绪')
            self.control.sendall(control_packet(command, (frame.width, frame.height)))

    def close(self):
        self._closed.set()
        with self._lock:
            for sock in (self.video, self.control):
                if sock:
                    try:
                        sock.shutdown(socket.SHUT_RDWR)
                    except OSError:
                        pass
                    sock.close()
