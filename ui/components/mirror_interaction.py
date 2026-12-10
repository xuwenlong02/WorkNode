"""Opt-in hover mapping and per-canvas keyboard input, without GUI I/O."""
import time
from PyQt6.QtCore import QObject, QTimer, pyqtSignal
from core.devices.controls import hit_test
from utils.async_worker import run_cpu


class MirrorInteraction(QObject):
    message = pyqtSignal(str)

    def __init__(self, canvas, parent=None):
        super().__init__(parent or canvas)
        self.canvas = canvas
        self.session = None
        self._closed = False
        self._generation = 0
        self._jobs = []
        self._point = None
        self._controls = ()
        self._cached_at = 0
        self._last_input = 0
        self._composing = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.setInterval(350)
        self.timer.timeout.connect(self.inspect)
        canvas.mapping_changed.connect(self.mapping_changed)
        canvas.hover_requested.connect(self.hover)
        canvas.device_hover_requested.connect(self.device_hover)
        canvas.input_requested.connect(self.touch)
        canvas.keyboard_requested.connect(self.keyboard)
        canvas.composition_changed.connect(self.composition_changed)
        canvas.geometry_changed.connect(self.frame_changed)

    def bind(self,session):
        if self.session is not session:
            self.canvas.reset_composition()
            self.pause()
        self.session = session
        self.canvas.keyboard_enabled = bool(session and getattr(session,'mode','') == 'embedded'
            and getattr(session,'state','') == 'streaming')
        if not self.canvas.keyboard_enabled:
            self.pause()
        self.canvas.update_mapping_action()

    def frame_changed(self):
        self.pause()
        self.bind(self.session)

    def mapping_changed(self, enabled):
        self.pause()
        if not self._closed:
            self.message.emit('控件映射已开启，悬停识别控件；Ctrl+Shift+M 关闭' if enabled else '控件映射已关闭')

    def hover(self, point):
        if self._closed or not self.canvas.mapping_enabled or not self.canvas.keyboard_enabled:
            return
        self._point = point
        if point is None:
            self.timer.stop()
            self.canvas.set_control(None)
        elif self._cached_at and time.monotonic()-self._cached_at < 1.5:
            self.canvas.set_control(hit_test(self._controls,point))
        elif not self.canvas.mapping_busy:
            self._schedule_inspection()

    def device_hover(self, payload):
        if (self._closed or self.session is None or not self.canvas.device_hover_enabled
                or not self.canvas.keyboard_enabled or not self.canvas.isEnabled()):
            return
        try:
            self.session.send_input('mouse_hover', **payload)
        except Exception as exc:
            self.canvas.device_hover_action.setChecked(False)
            self.message.emit('设备鼠标悬停已关闭：' + str(exc))

    def _schedule_inspection(self):
        if (self._closed or self._composing or self.canvas.mapping_busy
                or not self.canvas.mapping_enabled or not self.canvas.keyboard_enabled
                or self._point is None):
            return
        delay = max(.35, .8 - (time.monotonic() - self._last_input))
        self.timer.start(round(delay * 1000))

    def inspect(self):
        self.timer.stop()
        session = self.session
        if (self._closed or not self.canvas.mapping_enabled or self.canvas.mapping_busy
                or self._point is None or session is None
                or not self.canvas.keyboard_enabled or self.canvas.image.isNull()):
            return
        if self._composing or time.monotonic() - self._last_input < .8:
            self._schedule_inspection()
            return
        self.canvas.mapping_busy = True
        generation = self._generation
        size = (self.canvas.image.width(),self.canvas.image.height())
        def finish(controls=None,error=''):
            self.canvas.mapping_busy = False
            if signals in self._jobs:
                self._jobs.remove(signals)
            if self._closed:
                return
            if (generation != self._generation or self.session is not session
                    or not self.canvas.mapping_enabled or not self.canvas.keyboard_enabled
                    or size != (self.canvas.image.width(),self.canvas.image.height())):
                if self.canvas.mapping_enabled and self.canvas.keyboard_enabled and self._point is not None:
                    self._schedule_inspection()
                return
            self._controls = controls or ()
            self._cached_at = time.monotonic()
            if error:
                self.message.emit('控件映射失败：' + str(error))
            self.canvas.set_control(hit_test(self._controls,self._point) if self._point is not None else None)
        signals = run_cpu(session.inspect_controls,lambda controls:finish(controls),lambda error:finish(error=error))
        self._jobs.append(signals)

    def touch(self, kind, payload):
        if kind == 'touch_down':
            self.pause()

    def keyboard(self,kind,payload):
        if self._closed or self.session is None or not self.canvas.keyboard_enabled:
            return
        try:
            self._input_activity()
            self.session.send_input(kind,**payload)
        except Exception as exc:
            self.message.emit(str(exc))

    def _input_activity(self):
        # Mapping is background work. An active keyboard or IME session always
        # wins, and a layout captured before an edit must never replace it.
        self.timer.stop()
        self._last_input = time.monotonic()
        self._cached_at = 0
        self._generation += 1
        self._schedule_inspection()

    def composition_changed(self, composing):
        self._composing = composing
        self._input_activity()

    def pause(self):
        self.canvas.cancel_device_hover()
        self.timer.stop()
        self._point = None
        self._controls = ()
        self._cached_at = 0
        self._last_input = 0
        self._generation += 1
        self.canvas.set_control(None)

    def shutdown(self):
        if self._closed:
            return not self._jobs
        self._closed = True
        self.canvas.device_hover_action.setChecked(False)
        self.canvas.mapping_action.setChecked(False)
        self.pause()
        self.canvas.keyboard_enabled = False
        self.canvas.update_mapping_action()
        return not self._jobs
