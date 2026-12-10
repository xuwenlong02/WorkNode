"""Own real mirroring processes, device leases and their bounded video stream.

Callbacks run in worker threads. Qt clients must relay events through signals.
No discovery operation launches an agent, and stop/shutdown never block the UI.
"""
from __future__ import annotations

from collections import deque
import json
import logging
import os
from pathlib import Path
import re
import subprocess
import threading
import time
import uuid

from .harmony import compile_bridge
from .models import Frame, MirrorError, MirrorEvent, MirrorOptions, read_packet
from .ownership import WORKNODE_EXTENSION_PREFIX, assert_unoccupied, uitest_daemons

log = logging.getLogger(__name__)
_HARMONY_KEYS = {'home': 1, 'back': 2, 'power': 18, 'volume_up': 16, 'volume_down': 17,
                 'enter': 2054, 'escape': 2070, 'backspace': 2055, 'delete':2071,
                 'tab':2049, 'left':2014, 'right':2015, 'up':2012, 'down':2013}
_ANDROID_KEYS = {'home': 3, 'back': 4, 'power': 26, 'volume_up': 24, 'volume_down': 25,
                 'enter': 66, 'escape': 111, 'backspace': 67, 'delete':112,
                 'tab':61, 'left':21, 'right':22, 'up':19, 'down':20}


def _close_windows_for_pid(pid):
    """Ask only this scrcpy process's windows to close before terminating it."""
    if os.name != 'nt':
        return False
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32
    found = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.GetWindowThreadProcessId.argtypes = (wintypes.HWND, ctypes.POINTER(wintypes.DWORD))
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    user32.IsWindowVisible.argtypes = (wintypes.HWND,)
    user32.IsWindowVisible.restype = wintypes.BOOL
    user32.PostMessageW.argtypes = (wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    user32.PostMessageW.restype = wintypes.BOOL
    user32.EnumWindows.argtypes = (callback_type, wintypes.LPARAM)
    user32.EnumWindows.restype = wintypes.BOOL

    @callback_type
    def visit(hwnd, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(owner))
        if owner.value == pid and user32.IsWindowVisible(hwnd):
            user32.PostMessageW(hwnd, 0x0010, 0, 0)  # WM_CLOSE, never another process.
            found.append(hwnd)
        return True

    user32.EnumWindows(visit, 0)
    return bool(found)


class MirrorSession:
    def __init__(self, manager, device, owner, options, lease):
        self.manager = manager
        self.service = manager.service
        self.id = uuid.uuid4().hex
        self.session_id = self.id
        self.device = device
        self.owner = str(owner)
        self.options = options
        self.lease = lease
        self.mode = 'embedded' if device.platform == 'harmony' or options.android_embedded else 'external_window'
        self._android = None
        self.state = 'starting'
        self.message = ''
        self.error = ''
        self.reason = ''
        self.latest_frame: Frame | None = None
        self._lock = threading.RLock()
        self._write_lock = threading.Lock()
        self._listeners = []
        self._cancelled = threading.Event()
        self._done = threading.Event()
        self._first_frame = threading.Event()
        self._process = None
        self._process_cleaned = threading.Event()
        self._stop_started = False
        self._stderr = deque(maxlen=60)
        self._resources = {'forwards': [], 'processes': {}}
        self._extension = WORKNODE_EXTENSION_PREFIX + self.id[:16] + '.z.so'
        self._input = deque(maxlen=256)
        self._input_ready = threading.Event()
        self._inspection_lock = threading.Lock()
        self._text_edit_lock = threading.Lock()
        self._inspections = {}

    def add_listener(self, listener):
        with self._lock:
            if listener not in self._listeners:
                self._listeners.append(listener)
            event = self._event('state')
        self._deliver(listener, event)
        return lambda: self.remove_listener(listener)

    def remove_listener(self, listener):
        with self._lock:
            if listener in self._listeners:
                self._listeners.remove(listener)

    def _event(self, kind, message='', frame=None):
        return MirrorEvent(kind, self.id, self.device.key, self.state,
                           message or self.message, frame, self.reason)

    @staticmethod
    def _deliver(listener, event):
        try:
            listener(event)
        except Exception:
            log.exception('Mirroring event listener failed')

    def _emit(self, kind, message='', frame=None):
        with self._lock:
            listeners = tuple(self._listeners)
            event = self._event(kind, message, frame)
        for listener in listeners:
            self._deliver(listener, event)
        self.manager._notify(event)

    def _state(self, state, message=''):
        with self._lock:
            if self.state == 'failed' and state not in ('failed',):
                return
            self.state, self.message = state, message
        self._emit('state')

    def _fail(self, error):
        with self._lock:
            if self._cancelled.is_set() or self.error:
                return
            self.error = str(error)
            self.reason = getattr(error, 'reason', '')
        log.warning('Device mirroring failed for %s: %s', self.device.key, self.error)
        self._state('failed', self.error)
        self._emit('error', self.error)

    def _start(self):
        threading.Thread(target=self._run, name='mirror-' + self.id[:8], daemon=True).start()

    def _spawn(self, argv, **kwargs):
        if self._cancelled.is_set():
            raise MirrorError('投屏启动已取消')
        process = self.manager._popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), **kwargs)
        with self._lock:
            self._process = process
        threading.Thread(target=self._read_stderr, args=(process,), daemon=True).start()
        if self._cancelled.is_set():
            self._stop_process()
        return process

    def _read_stderr(self, process):
        try:
            for raw in iter(process.stderr.readline, b''):
                line = raw.decode('utf-8', errors='replace').strip()
                if line:
                    with self._lock:
                        self._stderr.append(line[:2000])
        except (OSError, ValueError):
            pass

    def _run(self):
        try:
            if self.device.platform == 'harmony':
                self._run_harmony()
            else:
                self._run_android()
        except Exception as exc:
            if not self._cancelled.is_set():
                self._fail(exc)
        finally:
            self._cancelled.set()
            self._input_ready.set()
            self._stop_process()
            self.service.release(self.lease)
            if not self.error:
                self._state('stopped', '投屏已停止')
            self._done.set()
            self.manager._finished(self)

    def _run_harmony(self):
        self._check_harmony_ownership('正在检查设备 HDC 命令通道及 uitest 占用')
        self._state('starting', '正在检查并编译 HarmonyOS 投屏桥接')
        command = compile_bridge(self.service, self.options, cancelled=self._cancelled)
        if self._cancelled.is_set():
            return
        self._check_harmony_ownership('正在复查设备 uitest 占用')
        command += ['--serial', self.device.serial, '--hdc', self.service.tool('harmony'),
                    '--host', self.options.hdc_host, '--port', str(self.options.hdc_port),
                    '--fps', str(self.options.frame_rate), '--bitrate', str(self.options.bit_rate_mbps),
                    '--max-size', str(self.options.max_size),
                    '--extension', self._extension]
        process = self._spawn(command)
        self._state('connecting', '正在连接 HarmonyOS 投屏，等待首帧')
        threading.Thread(target=self._input_loop, daemon=True).start()
        threading.Thread(target=self._connection_watchdog, daemon=True).start()
        # Continue draining while stopping. A full RGB frame can exceed 10 MiB;
        # abandoning stdout after cancel would block the JVM writer and its
        # synchronized shutdown, forcing termination instead of clean disposal.
        while True:
            try:
                kind, data = read_packet(process.stdout)
            except EOFError:
                if not self._cancelled.is_set():
                    process.wait(timeout=5)
                    detail = '\n'.join(self._stderr)[-4000:]
                    raise MirrorError('HarmonyOS 投屏桥接提前退出' + (': ' + detail if detail else ''))
                break
            if kind == 2:
                if self._cancelled.is_set():
                    continue
                with self._lock:
                    self.latest_frame = data
                if not self._first_frame.is_set():
                    self._first_frame.set()
                    self._state('streaming', 'HarmonyOS 实时投屏已连接')
                self._emit('frame', frame=data)
            elif kind == 4:
                with self._lock:
                    pending = self._inspections.get(data.get('request_id'))
                    if pending:
                        pending['result'] = data
                        pending['ready'].set()
            elif kind == 3:
                raise MirrorError(data.get('message', 'HarmonyOS 投屏失败'))
            elif data.get('state') == 'resources':
                self._resources = data
            elif data.get('state') == 'input_error':
                self._emit('error',data.get('message','设备输入失败'))
            elif data.get('state') in ('connecting', 'connected') and not self._first_frame.is_set():
                self._state('connecting', '设备已连接，等待第一帧' if data['state'] == 'connected'
                            else '正在启动设备投屏代理')

    def _check_harmony_ownership(self, message):
        self._state('starting', message)
        # Startup checks have a session-specific owner. Stop must be able to
        # reap a stuck HDC client without cancelling uploads or other sessions.
        with self.service.operation('mirror-start-'+self.id) as cancelled:
            if self._cancelled.is_set():
                cancelled.set()
                raise MirrorError('投屏启动已取消')
            # 本进程还在跑的投屏会话的进程不算残留（同一台手机的另一条传输可能在投屏）
            assert_unoccupied(self.service, self.device,
                              live=[session._extension for session in self.manager.sessions()
                                    if session.state not in ('stopped', 'failed')])

    def _run_android(self):
        if self.options.android_embedded:
            from .android import AndroidStream
            self._android = AndroidStream(self)
            self._android.run()
            return
        path = self.options.scrcpy_path or self.service.tool('scrcpy')
        if not Path(path).is_file():
            raise MirrorError('未找到 scrcpy，请在工具路径中选择 scrcpy.exe')
        env = os.environ.copy()
        # Use the same ADB as discovery/install, rather than another bundled server.
        env['ADB'] = self.service.tool('android')
        command = [str(path), '--serial', self.device.serial, '--window-title',
                   'WorkNode · ' + (self.device.name or self.device.serial), '--no-audio',
                   '--max-size', str(self.options.max_size), '--max-fps', str(self.options.frame_rate),
                   '--video-bit-rate', str(self.options.bit_rate_mbps) + 'M']
        process = self._spawn(command, env=env, cwd=str(Path(path).parent))
        # This state describes process ownership, not receipt of an invented frame.
        self._state('external_window', 'Android 投屏使用 scrcpy 独立窗口，请在该窗口操作设备')
        threading.Thread(target=self._drain_stdout, args=(process,), daemon=True).start()
        threading.Thread(target=self._input_loop, daemon=True).start()
        while process.poll() is None and not self._cancelled.wait(0.15):
            pass
        if not self._cancelled.is_set() and process.returncode:
            time.sleep(0.05)  # Let the stderr reader finish the final error line.
            raise MirrorError('scrcpy 退出（' + str(process.returncode) + '）：' + '\n'.join(self._stderr)[-5000:])

    def _drain_stdout(self, process):
        try:
            for raw in iter(process.stdout.readline, b''):
                line = raw.decode('utf-8', errors='replace').strip()
                if line:
                    with self._lock:
                        self._stderr.append(line[:2000])
        except (OSError, ValueError):
            pass

    def _connection_watchdog(self):
        deadline = time.monotonic() + self.options.connect_timeout
        while not self._cancelled.wait(0.2) and not self._first_frame.is_set():
            if time.monotonic() >= deadline:
                self._fail('HarmonyOS 投屏等待首帧超时；请检查设备版本、uitest 和 HDC 连接')
                self.stop()
                break

    def send_input(self, kind, **payload):
        if self._cancelled.is_set() or self.state not in ('streaming', 'external_window'):
            raise MirrorError('投屏尚未连接')
        if kind == 'key':
            mapping = _HARMONY_KEYS if self.device.platform == 'harmony' else _ANDROID_KEYS
            if 'key_code' not in payload:
                key = str(payload.get('key', '')).lower()
                if key not in mapping:
                    raise MirrorError('不支持的设备按键：' + key)
                payload = {'key_code': mapping[key]}
            key_code = payload['key_code']
            if isinstance(key_code, bool) or not isinstance(key_code, int) or not 0 <= key_code <= 4095:
                raise MirrorError('设备按键编码无效')
            payload = {'key_code': key_code}
        elif kind in ('touch_down', 'touch_move', 'touch_up', 'mouse_hover'):
            if self.mode != 'embedded' or self.latest_frame is None:
                raise MirrorError('请在 scrcpy 独立窗口直接操作 Android 设备')
            x, y = payload.get('x'), payload.get('y')
            frame = self.latest_frame
            if (isinstance(x, bool) or isinstance(y, bool) or not isinstance(x, int)
                    or not isinstance(y, int) or not 0 <= x < frame.width or not 0 <= y < frame.height):
                raise MirrorError('触摸坐标超出投屏画面')
            payload = {'x': x, 'y': y}
        elif kind in ('text', 'replace_text', 'replace_focused_text', 'focus_text'):
            if kind == 'focus_text':
                payload['text'] = ''
            text = payload.get('text')
            if (self.mode != 'embedded' or not isinstance(text,str) or (not text and kind == 'text') or '\x00' in text
                    or len(text.encode('utf-8')) > 16384):
                raise MirrorError('文本必须为有效 UTF-8 字符串，且不超过 16 KiB')
            if kind != 'text':
                if not re.fullmatch('[a-f0-9]{32}', str(payload.get('request_id', ''))):
                    raise MirrorError('输入操作标识无效')
            if kind in ('replace_text', 'focus_text'):
                frame = self.latest_frame
                x,y = payload.get('x'),payload.get('y')
                if (frame is None or type(x) is not int or type(y) is not int
                        or not 0 <= x < frame.width or not 0 <= y < frame.height):
                    raise MirrorError('输入框坐标无效')
                payload = dict(text=text, x=x, y=y, request_id=payload['request_id'])
            elif kind == 'replace_focused_text':
                payload = dict(text=text, request_id=payload['request_id'])
            else:
                payload = {'text':text}
        elif kind == 'select_all' and self.mode == 'embedded':
            payload = {}
        elif kind == 'barrier' and self.mode == 'embedded':
            if not re.fullmatch('[a-f0-9]{32}',str(payload.get('request_id',''))):
                raise MirrorError('输入同步标识无效')
            payload = {'request_id':payload['request_id']}
        elif kind == 'inspect' and self.device.platform == 'harmony':
            if not re.fullmatch('[a-f0-9]{32}',str(payload.get('request_id',''))):
                raise MirrorError('控件查询标识无效')
            payload = {'request_id':payload['request_id']}
        elif kind == 'rotate' and self.device.platform == 'harmony':
            if not isinstance(payload.get('horizontal'), bool):
                raise MirrorError('horizontal 必须是布尔值')
            payload = {'horizontal': payload['horizontal']}
        elif kind == 'request_idr' and self.device.platform == 'harmony':
            payload = {}
        else:
            raise MirrorError('此投屏后端不支持输入：' + str(kind))
        command = {'type': kind, **payload}
        with self._lock:
            if kind in ('touch_move', 'mouse_hover') and self._input and self._input[-1]['type'] == kind:
                self._input[-1] = command
            elif len(self._input) >= 256:
                raise MirrorError('设备输入队列繁忙')
            else:
                self._input.append(command)
        self._input_ready.set()

    def inspect_controls(self, timeout=8, *, include_text=False, include_static=False):
        """Worker-only; share the existing mirror transport, never create Hypium."""
        from ..controls import android_layout, parse_layout
        with self._inspection_lock:
            frame = self.latest_frame
            if self._cancelled.is_set() or self.state != 'streaming' or frame is None:
                raise MirrorError('投屏尚未就绪')
            size = (frame.width,frame.height)
            if self.device.platform == 'android':
                with self.service.operation('mirror-inspect-'+self.id):
                    return android_layout(self.service,self.device,size,
                        include_text=include_text, include_static=include_static)
            result = self._input_request('inspect', timeout=timeout)
            return parse_layout(result.get('layout',''),size,tuple(result['source_size']),
                                include_text=include_text, include_static=include_static)

    def _input_request(self, kind, timeout=12, **payload):
        """Worker-only request/reply multiplexing over the existing mirror pipe."""
        request = uuid.uuid4().hex
        pending = {'ready':threading.Event()}
        with self._lock:
            self._inspections[request] = pending
        try:
            self.send_input(kind, request_id=request, **payload)
            deadline = time.monotonic()+timeout
            while not pending['ready'].wait(.1):
                if self._cancelled.is_set():
                    raise MirrorError('设备操作已取消')
                if time.monotonic() >= deadline:
                    raise MirrorError('设备操作超时，请刷新后重试')
            result = pending['result']
            if result.get('error'):
                raise MirrorError(result['error'])
            return result
        finally:
            with self._lock:
                self._inspections.pop(request,None)

    def replace_text_at(self, x, y, text):
        if self._input_request('replace_text', x=x, y=y, text=text).get('ok') is not True:
            raise MirrorError('设备没有确认文本回填，请刷新后重试')

    def focus_text_at(self, x, y):
        if self._input_request('focus_text', x=x, y=y).get('ok') is not True:
            raise MirrorError('设备没有确认输入框聚焦')

    def replace_focused_text(self, text):
        if self._input_request('replace_focused_text', text=text).get('ok') is not True:
            raise MirrorError('设备没有确认文本回填')

    def replace_control_text(self, control, text, *, use_current_focus=False, clicked_focus=None):
        from ..text_editing import replace_control_text
        with self._text_edit_lock:
            if use_current_focus:
                return replace_control_text(self, control, text, use_current_focus=True,
                                            **({'clicked_focus':clicked_focus} if clicked_focus is not None else {}))
            return replace_control_text(self, control, text)

    def replace_native_control_text(self, control, text):
        from ..hypium_text import HypiumRpc,input_port,replace_node_text
        with self._inspection_lock:
            if self._cancelled.is_set() or self.state != 'streaming':
                raise MirrorError('投屏尚未就绪')
            with HypiumRpc(self.options.hdc_host,input_port(self._resources),self._cancelled) as rpc:
                return replace_node_text(rpc,control,text)

    def flush_inputs(self, cancel):
        """Wait for queued mouse/key operations before a script uses the transport."""
        if cancel.is_set():
            raise MirrorError('脚本已停止')
        if self._input_request('barrier').get('ok') is not True:
            raise MirrorError('设备未确认之前的输入操作已结束')
        if cancel.is_set():
            raise MirrorError('脚本已停止')

    def execute_script_action(self, action, cancel):
        """Worker-only. Complete a native action before the script advances.

        The Android control lock excludes interleaved pointer packets. Harmony
        shares this mirror's existing UiTest forward and inspection lock.
        """
        from ..action_script import gesture_paths, size_of
        from .gestures import android_gesture, harmony_gesture
        session = self
        class Cancelled:
            def is_set(self):
                return cancel.is_set() or session._cancelled.is_set()
        cancelled = Cancelled()
        def check():
            if cancelled.is_set():
                raise MirrorError('脚本已停止')
            if size_of(self) != action['size']:
                raise MirrorError('设备旋转或断开，脚本已停止')
        check()

        kind = action['action']
        if kind == 'text':
            if action.get('control') is not None:
                self.replace_control_text(action['control'], action['text'])
            else:
                w, h = action['size']
                x, y = action['point']
                self.replace_text_at(round(x*(w-1)), round(y*(h-1)), action['text'])
            check()
            return
        paths, duration = gesture_paths(action) if kind != 'key' else (None, 0)
        if self.device.platform == 'android':
            stream = self._android
            if stream is None:
                raise MirrorError('Android 控制连接尚未就绪')
            from .android import control_packet
            with stream._lock:
                check()
                if stream.control is None:
                    raise MirrorError('Android 控制连接已关闭')
                if kind == 'key':
                    stream.send(dict(type='key', key_code=_ANDROID_KEYS[action['key']]))
                else:
                    def send(event, finger, point):
                        frame = self.latest_frame
                        size = (frame.width, frame.height) if frame else action['size']
                        x = max(0, min(point[0], size[0]-1))
                        y = max(0, min(point[1], size[1]-1))
                        stream.control.sendall(control_packet(dict(type=event, finger=finger, x=x, y=y), size))
                    android_gesture(send, paths, duration, cancel, check)
        else:
            from ..hypium_text import HypiumRpc, input_port
            with self._inspection_lock:
                check()
                with HypiumRpc(self.options.hdc_host, input_port(self._resources), cancelled, timeout=15) as rpc:
                    if kind == 'key':
                        rpc.call('Driver.triggerKey', [_HARMONY_KEYS[action['key']]], 'Driver#0')
                    else:
                        harmony_gesture(rpc, paths, duration, action['size'])
        check()

    def paste_from_ime(self, text):
        from ..hypium_text import HypiumRpc,input_port,ime_windows,paste_ime_candidate
        with self._inspection_lock:
            if self._cancelled.is_set() or self.state != 'streaming':
                raise MirrorError('投屏尚未就绪')
            with self.service.operation('mirror-ime-'+self.id):
                raw = self.service.shell(self.device,['hidumper','-s','WindowManagerService','-a','-a'],timeout=5)
            with HypiumRpc(self.options.hdc_host,input_port(self._resources),self._cancelled,timeout=8) as rpc:
                return paste_ime_candidate(rpc,text,ime_windows(raw))

    def wake_unlock(self):
        """Worker-only. Wake the display and dismiss a lock screen without a password."""
        if self._cancelled.is_set() or self.state != 'streaming':
            raise MirrorError('投屏尚未就绪')
        from ..screen_lock import wake_unlock
        return wake_unlock(self)

    def _input_loop(self):
        while not self._cancelled.is_set():
            self._input_ready.wait(0.2)
            with self._lock:
                command = self._input.popleft() if self._input else None
                if not self._input:
                    self._input_ready.clear()
            if command is None:
                continue
            try:
                if self._android is not None:
                    if command['type'] != 'barrier':
                        self._android.send(command)
                    if command['type'] in ('replace_text','focus_text','replace_focused_text','barrier'):
                        with self._lock:
                            pending = self._inspections.get(command['request_id'])
                            if pending:
                                pending['result'] = {'ok':True}
                                pending['ready'].set()
                elif self.mode == 'external_window':
                    self.service.shell(self.device, ['input', 'keyevent', str(command['key_code'])], timeout=5)
                else:
                    self._write_command(command)
            except Exception as exc:
                with self._lock:
                    pending = self._inspections.get(command.get('request_id'))
                    if pending:
                        pending['result'] = {'error':'设备操作失败，请刷新后重试'}
                        pending['ready'].set()
                if not self._cancelled.is_set():
                    self._emit('error', '设备输入失败：' + str(exc))

    def _write_command(self, command):
        data = json.dumps(command, ensure_ascii=False).encode('utf-8') + b'\n'
        # Pipe backpressure must never hold the state lock used by GUI input,
        # frame delivery and Stop. Only the transport writers serialize here.
        with self._write_lock:
            with self._lock:
                process = self._process
            if process is None or process.poll() is not None or process.stdin is None:
                raise MirrorError('投屏桥接已关闭')
            process.stdin.write(data)
            process.stdin.flush()

    def _request_bridge_stop(self):
        try:
            self._write_command({'type': 'stop'})
        except (OSError, ValueError, MirrorError):
            pass

    def screenshot(self, destination):
        if self._done.is_set() or self._cancelled.is_set():
            raise MirrorError('投屏会话已停止')
        with self._lock:
            frame = self.latest_frame
        if frame is not None:
            return frame.save_png(destination)
        if self.mode == 'external_window':
            return self.service.screenshot(self.device, destination)
        raise MirrorError('尚未收到投屏画面，暂不能保存截图')

    def stop(self):
        with self._lock:
            if self._done.is_set() or self._stop_started:
                return
            self._stop_started = True
            self._cancelled.set()
            self._input_ready.set()
        if hasattr(self.service,'cancel_owner'):
            self.service.cancel_owner('mirror-start-'+self.id)
            self.service.cancel_owner('mirror-inspect-'+self.id)
        if not self.error:
            self._state('stopping', '正在停止投屏并清理本次连接')
        threading.Thread(target=self._stop_process, name='stop-mirror-' + self.id[:8], daemon=True).start()

    def wait(self, timeout=None):
        return self._done.wait(timeout)

    def _stop_process(self):
        if self._android is not None:
            self._android.close()
        with self._lock:
            process = self._process
            # One cleanup owner. The reader/stop workers may finish concurrently.
            if process is None:
                return
            other_owner = getattr(self, '_cleaning_process', False)
            if not other_owner:
                self._cleaning_process = True
        if other_owner:
            self._process_cleaned.wait()
            return
        forced = False
        try:
            if process.poll() is None:
                try:
                    if self._android is not None:
                        pass  # Closing our sockets makes this server exit; no global process kill.
                    elif self.mode == 'embedded':
                        # A stuck pipe cannot prevent the process wait deadline
                        # below from running and terminating our own bridge.
                        threading.Thread(target=self._request_bridge_stop, daemon=True).start()
                    elif not _close_windows_for_pid(process.pid):
                        process.terminate()
                    process.wait(timeout=14 if self.device.platform == 'harmony' else 4)
                except (OSError, ValueError, MirrorError, subprocess.TimeoutExpired):
                    forced = True
                    process.terminate()
                    try:
                        process.wait(timeout=3)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait(timeout=3)
            if forced and self.device.platform == 'harmony':
                self._cleanup_resources()
        except Exception:
            log.exception('Mirroring process cleanup failed for %s', self.device.key)
            try:
                if process.poll() is None:
                    process.kill()
                    process.wait(timeout=3)
            except Exception:
                log.exception('Could not terminate the owned mirroring process')
            if self.device.platform == 'harmony':
                self._cleanup_resources()
        finally:
            for stream in (process.stdin, process.stdout, process.stderr):
                try:
                    if stream:
                        stream.close()
                except (OSError, ValueError):
                    pass
            self._process_cleaned.set()

    def _cleanup_resources(self):
        # Remove only exact mappings reported by our bridge, never fport rm-all.
        resources = self._resources
        for mapping in resources.get('forwards', []):
            local, remote = mapping.get('local', ''), mapping.get('remote', '')
            if not re.fullmatch(r'tcp:[0-9]{1,5}', local):
                continue
            if not re.fullmatch(r'tcp:[0-9]{1,5}|localabstract:(scrcpy_grpc_socket|uitest_socket)', remote):
                continue
            try:
                argv = [self.service.tool('harmony'), '-s', self.options.hdc_host + ':' + str(self.options.hdc_port),
                        '-t', self.device.serial, 'fport', 'rm', local, remote]
                self.service.run(argv, timeout=6)
            except Exception as exc:
                self._emit('error', '清理本次 HDC 转发失败：' + str(exc))
        processes = resources.get('processes', {})
        if not processes:
            return
        try:
            current = self.service.shell(self.device, ['ps', '-ef'], timeout=6)
            for daemon in uitest_daemons(current):
                if daemon.owned_by(self._extension) and daemon.command == processes.get(daemon.pid):
                    self.service.shell(self.device, ['kill', '-9', daemon.pid], timeout=5)
        except Exception as exc:
            self._emit('error', '清理本次投屏进程失败：' + str(exc))


class MirrorManager:
    def __init__(self, service=None, on_event=None, *, popen=None):
        if service is None:
            from ..service import get_device_service
            service = get_device_service()
        self.service = service
        self._popen = popen or subprocess.Popen
        self._lock = threading.RLock()
        self._sessions = {}
        self._listeners = [on_event] if on_event else []
        self._closed = False

    def subscribe(self, callback):
        with self._lock:
            self._listeners.append(callback)
        def unsubscribe():
            with self._lock:
                if callback in self._listeners:
                    self._listeners.remove(callback)
        return unsubscribe

    def _notify(self, event):
        with self._lock:
            listeners = tuple(self._listeners)
        for callback in listeners:
            MirrorSession._deliver(callback, event)

    def start(self, device, owner, options=None):
        opts = MirrorOptions.parse(options)
        with self._lock:
            if self._closed:
                raise MirrorError('投屏管理器已关闭')
            if device.key in self._sessions:
                raise MirrorError('该设备已有投屏会话')
            lease = self.service.acquire(device, str(owner), '设备投屏')
            session = MirrorSession(self, device, str(owner), opts, lease)
            self._sessions[device.key] = session
        session._start()
        return session

    def sessions(self):
        with self._lock:
            return tuple(self._sessions.values())

    def _finished(self, session):
        with self._lock:
            if self._sessions.get(session.device.key) is session:
                self._sessions.pop(session.device.key, None)

    def stop_owner(self, owner):
        for session in self.sessions():
            if session.owner == str(owner):
                session.stop()

    def shutdown(self):
        with self._lock:
            self._closed = True
        for session in self.sessions():
            session.stop()

    close = shutdown
