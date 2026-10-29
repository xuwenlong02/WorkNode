"""Route a deliberate master gesture to selected device sessions.

Only normalized coordinates and named keys cross platforms. Physical key codes
and selectors are platform-specific and must never be copied as if equivalent.
"""
from dataclasses import dataclass


@dataclass
class _Touch:
    size: tuple[int, int]
    point: tuple[int, int]


class ComparisonInput:
    def __init__(self):
        self.sessions = {}
        self.master = ''
        self.targets = set()
        self.enabled = False
        self._gestures = {}

    @staticmethod
    def _size(session):
        frame = session.latest_frame
        if session.mode != 'embedded' or session.state != 'streaming' or frame is None:
            raise RuntimeError('投屏画面尚未就绪')
        return frame.width, frame.height

    def _send(self, key, kind, payload, errors):
        try:
            self.sessions[key].send_input(kind, **payload)
            return True
        except Exception as exc:
            errors[key] = str(exc)
            self.enabled = False  # Make divergence visible; never silently keep broadcasting.
            return False

    def dispatch(self, source, kind, payload, source_size=None):
        errors = {}
        if source not in self.sessions:
            return {source: '投屏会话已结束'}
        if kind == 'key':
            if set(payload) != {'key'}:
                return {source: '跨平台同步只接受命名按键'}
            keys = [source]
            if self.enabled and source == self.master:
                keys += sorted((self.targets & self.sessions.keys()) - {source})
            for key in keys:
                self._send(key, kind, payload, errors)
            return errors
        if kind not in ('touch_down', 'touch_move', 'touch_up'):
            return {source: '不支持的同步操作'}
        if kind == 'touch_down':
            self.release(source)
            try:
                current_size = self._size(self.sessions[source])
                size = source_size or current_size
                if size != current_size:
                    raise ValueError('源设备画面已旋转，请等待新画面后重试')
                x, y = payload['x'], payload['y']
                if not (isinstance(x, int) and isinstance(y, int) and 0 <= x < size[0] and 0 <= y < size[1]):
                    raise ValueError('源设备触摸坐标无效')
                recipients = [source]
                if self.enabled and source == self.master:
                    recipients += sorted((self.targets & self.sessions.keys()) - {source})
                touches = {}
                # Validate every recipient before sending the first down event.
                for key in recipients:
                    target_size = self._size(self.sessions[key])
                    touches[key] = _Touch(target_size, (0, 0))
            except Exception as exc:
                self.enabled = False
                return {source: str(exc)}
            self._gestures[source] = (size, touches)
        gesture = self._gestures.get(source)
        if gesture is None:
            return errors
        size, touches = gesture
        x = min(max(payload['x'], 0), size[0] - 1)
        y = min(max(payload['y'], 0), size[1] - 1)
        for key, touch in tuple(touches.items()):
            session = self.sessions.get(key)
            try:
                current_size = self._size(session) if session else None
            except Exception:
                current_size = None
            if current_size != touch.size:
                errors[key] = '设备旋转或断连，手势同步已暂停'
                self.enabled = False
                if current_size:
                    last = dict(x=min(touch.point[0], current_size[0]-1), y=min(touch.point[1], current_size[1]-1))
                    self._send(key, 'touch_up', last, errors)
                touches.pop(key)
                continue
            point = (round(x * (touch.size[0]-1) / max(1, size[0]-1)),
                     round(y * (touch.size[1]-1) / max(1, size[1]-1)))
            if self._send(key, kind, dict(x=point[0], y=point[1]), errors):
                touch.point = point
            else:
                # Best effort up if a full queue rejected a move; never report success.
                self._send(key, 'touch_up', dict(x=touch.point[0], y=touch.point[1]), errors)
                touches.pop(key)
        if kind == 'touch_up':
            self._gestures.pop(source, None)
        return errors

    def release(self, source=None):
        errors = {}
        for origin, (_, touches) in tuple(self._gestures.items()):
            if source is not None and origin != source:
                continue
            for key, touch in touches.items():
                if key in self.sessions:
                    self._send(key, 'touch_up', dict(x=touch.point[0], y=touch.point[1]), errors)
            self._gestures.pop(origin, None)
        return errors

    def pause(self):
        self.enabled = False
        return self.release()
