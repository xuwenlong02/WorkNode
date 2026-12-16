"""Asynchronous control selection, local readouts and explicit input writes."""
from ui.i18n import tr
from PyQt6.QtCore import Qt, QTime, QTimer, pyqtSignal
from ui.widgets.qt import QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton

from core.devices.input_layout import is_sole_focused_input
from core.devices.control_selection import clicked_control_context
from core.devices.input_focus import ClickedInputFocus
from ui.components.virtual_phone import VirtualPhone
from ui.components.mirror_views import MirrorViews
from utils.async_worker import run_cpu


class MirrorTextPanel(QWidget):
    message = pyqtSignal(str)

    def __init__(self, parent=None, *, preview=None):
        super().__init__(parent)
        self.session = None
        self._generation = 0
        self._jobs = []
        self._query_busy = False
        self._write_count = 0
        self._active = False
        self._available = False
        self._closed = False
        self._last_synced = ''
        self._last_sync_mode = '手动同步'
        self._focus_pending = False
        self._focus_attempts = 0
        self._focus_point = None
        self._selection_point = None
        self._clicked_focus = None
        self._touch_origin = None
        self._touch_dragged = False
        self._focus_timer = QTimer(self)
        self._focus_timer.setSingleShot(True)
        self._focus_timer.setInterval(300)
        self._focus_timer.timeout.connect(self._refresh_focused)
        layout = QVBoxLayout(self)
        if preview is not None:
            layout.setContentsMargins(0, 0, 0, 0)
        self.toolbar = QWidget(self)
        row = QHBoxLayout(self.toolbar)
        row.setContentsMargins(0, 0, 0, 0)
        self.status = QLabel(tr('点击手机控件，查看或复制内容'))
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(36)
        row.addWidget(self.status,1)
        self.refresh_button = QPushButton(tr('更新同步'))
        self.refresh_button.setToolTip(tr('更新当前点击的控件；未选择控件时读取手机输入框'))
        self.refresh_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.refresh_button.clicked.connect(self.refresh)
        row.addWidget(self.refresh_button)
        self.phone_button = QPushButton(tr('隐藏虚拟设备'))
        self.phone_button.setCheckable(True)
        self.phone_button.setChecked(True)
        self.phone_button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.phone_button.setToolTip(tr('隐藏虚拟控件区，让真实投屏放大并居中；可随时恢复显示'))
        self.phone_button.toggled.connect(self._sync_phone_visibility)
        row.addWidget(self.phone_button,0,Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.toolbar)
        self.phone = VirtualPhone(self)
        self.phone.submitted.connect(self.commit)
        self.phone.edited.connect(self._show_sync_status)
        self.views = MirrorViews(preview, self.phone, self) if preview is not None else self.phone
        layout.addWidget(self.views,1)
        self.hint = QLabel(tr('在投屏中点击哪个控件，旁边就显示哪个控件。只读控件可复制文字，无文字时复制控件画面；输入框编辑后点击“确认”或按 Enter 回传，Shift+Enter 换行。'))
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self._set_available(False)
        self._update_refresh_button()
        if preview is not None:
            preview.keyboard_requested.connect(self.device_input)
            preview.composition_changed.connect(self._canvas_composition)
            preview.geometry_changed.connect(self._invalidate_focus_request)

    @property
    def _write_busy(self):
        return self._write_count > 0

    def _set_available(self, available):
        self._available = available
        self.toolbar.setVisible(available)
        self._sync_phone_visibility()

    def _sync_phone_visibility(self):
        visible = self._available and self.phone_button.isChecked()
        self.phone_button.setText(tr('隐藏虚拟设备') if self.phone_button.isChecked() else tr('显示虚拟设备'))
        self.status.setVisible(visible)
        self.refresh_button.setVisible(visible)
        self.hint.setVisible(visible)
        if isinstance(self.views, MirrorViews):
            self.views.set_phone_visible(visible)
        else:
            self.phone.setVisible(visible)

    def _update_refresh_button(self):
        self.refresh_button.setEnabled(bool(self.session and self._active and not self._closed
                                            and not self._query_busy and not self._write_busy))
        self.refresh_button.setText(tr('同步中…') if self._query_busy else tr('更新同步'))
        if isinstance(self.views,MirrorViews):
            self.views.canvas.setEnabled(not self._write_busy)

    def _show_sync_status(self):
        count = sum(field.available for field in self.phone.fields.values())
        summary = '只读控件 · 可复制' if self.phone.readouts else f'{count} 个输入框'
        text = f'{self._last_synced} {self._last_sync_mode} · {summary}' if self._last_synced else '请在投屏中点击手机控件'
        if self.phone.editing():
            text += ' · 点击“确认”回传输入内容'
        self.status.setText(text)

    def bind(self, session):
        usable = bool(session and getattr(session,'mode','') == 'embedded'
                      and getattr(session,'state','') == 'streaming'
                      and getattr(session,'latest_frame',None) is not None
                      and callable(getattr(session,'inspect_controls',None)))
        session = session if usable else None
        if self.session is session:
            return
        self.session = session
        self._selection_point = None
        self._clear_clicked_focus()
        self._cancel_focus_request()
        self._generation += 1
        self._last_synced = ''
        self.phone.set_context((session.device.key, session.id) if session else None)
        self.status.setText(tr('请在投屏中点击手机控件') if session else tr('启动投屏后可同步控件'))
        self._set_available(bool(session))
        self._update_refresh_button()

    def resume(self):
        if not self._closed:
            self._active = True
            self._update_refresh_button()

    def pause(self):
        self._active = False
        self._selection_point = None
        self._clear_clicked_focus()
        self._generation += 1
        self._cancel_focus_request()
        self.phone.clear_fields()
        self._update_refresh_button()

    def _cancel_focus_request(self):
        self._focus_timer.stop()
        self._focus_pending = False
        self._focus_attempts = 0
        self._focus_point = None
        self._touch_origin = None

    def _clear_clicked_focus(self):
        if self._clicked_focus is not None:
            self._clicked_focus.invalidate()
            self._clicked_focus = None

    def _invalidate_focus_request(self):
        self._selection_point = None
        if self.phone.readouts:
            self.phone.clear_fields()
        self._clear_clicked_focus()
        self._generation += 1
        self._cancel_focus_request()

    def _canvas_composition(self, composing):
        if composing:
            self._invalidate_focus_request()

    def device_input(self, kind, payload):
        """Called after an accepted live-screen gesture; no periodic tree polling."""
        if self._closed or not self._active or not self.session:
            return
        self._clear_clicked_focus()
        if kind == 'touch_down':
            self._selection_point = None
            self._cancel_focus_request()
            self._generation += 1
            self._touch_origin = (payload['x'],payload['y'])
            self._touch_dragged = False
        elif kind == 'touch_move' and self._touch_origin:
            self._touch_dragged |= max(abs(payload['x']-self._touch_origin[0]),
                                      abs(payload['y']-self._touch_origin[1])) > 8
        elif kind == 'touch_up' and self._touch_origin:
            self._touch_dragged |= max(abs(payload['x']-self._touch_origin[0]),
                                      abs(payload['y']-self._touch_origin[1])) > 8
            self._touch_origin = None
            if not self._touch_dragged:
                self._focus_point = (payload['x'],payload['y'])
                self._selection_point = self._focus_point
                self._focus_pending = True
                self._focus_attempts = 3
                self._schedule_focus_request()
            else:
                self.phone.clear_fields()
        elif kind in ('key','rotate','text','select_all'):
            self._invalidate_focus_request()

    def _schedule_focus_request(self):
        if (self._focus_pending and self._active and not self._closed
                and not self._query_busy and not self._write_busy):
            self._focus_timer.start()

    def _refresh_focused(self):
        if self._focus_pending:
            self.refresh(focused_only=True)

    def refresh(self, *, focused_only=False):
        session = self.session
        if self._closed or not self._active or not session or self._query_busy or self._write_busy:
            return
        if self.phone.composing():
            if not focused_only:
                self.status.setText(tr('请先完成输入法组词，再点击“更新同步”'))
            self._cancel_focus_request()
            return
        point = self._focus_point if focused_only else self._selection_point
        selected = focused_only or point is not None
        if not focused_only:
            if not selected:
                self._clear_clicked_focus()
            self._cancel_focus_request()
        frame = session.latest_frame
        if frame is None:
            return
        size = (frame.width,frame.height)
        generation = self._generation
        self._query_busy = True
        self._update_refresh_button()
        self.status.setText(tr('正在同步…'))
        def finish(controls=None, error=''):
            self._query_busy = False
            self._jobs.remove(signals)
            if self._closed:
                return
            self._update_refresh_button()
            if self.session is not session or generation != self._generation:
                self._schedule_focus_request()
                return
            frame = session.latest_frame
            if frame is None or size != (frame.width,frame.height):
                self._cancel_focus_request()
                return
            if error:
                self._cancel_focus_request()
                self.status.setText(tr('同步失败，请点击“更新同步”重试'))
                self.status.setToolTip(str(error))
                self.message.emit('输入区同步失败：'+str(error))
                return
            sync_mode = '手动同步'
            if selected:
                context = clicked_control_context(controls,point)
                target = context[0] if context else None
                if focused_only:
                    focused = bool(target and is_sole_focused_input(controls,target))
                    sync_mode = '点击获焦' if focused else '点击同步'
                    # Give a clicked editor time to report focus. A missing
                    # flag may display that editor, never every other field.
                    if target and target.editable and not focused:
                        self._focus_attempts -= 1
                        if self._focus_attempts > 0:
                            self._schedule_focus_request()
                            return
                    self._clear_clicked_focus()
                    if target and target.editable:
                        self._clicked_focus = ClickedInputFocus.capture(controls,point)
                    self._cancel_focus_request()
                elif self._clicked_focus is not None and (
                        target is None or not self._clicked_focus.matches(controls,target)):
                    self._clear_clicked_focus()
                controls = context
            self.phone.apply_layout(controls,size,selected=selected,frame=frame)
            self._last_sync_mode = sync_mode
            self._last_synced = QTime.currentTime().toString('HH:mm:ss')
            self.status.setToolTip('')
            self._show_sync_status()
        signals = run_cpu(lambda:session.inspect_controls(include_text=True,include_static=True),
                          lambda controls:finish(controls),lambda error:finish(error=error))
        self._jobs.append(signals)

    def commit(self, field):
        session = self.session
        if not session or self._closed or not field.available or field.busy or not field.control.editable:
            return
        if not any(current is field for current in self.phone.fields.values()):
            return
        if not field.dirty:
            self.status.setText(tr('内容未修改'))
            return
        text, target = field.editor.value(),field.control
        clicked_focus = self._clicked_focus
        self._cancel_focus_request()
        self._generation += 1  # Discard a read that began before this write.
        self._write_count += 1
        self._update_refresh_button()
        field.busy = True
        field.editor.setReadOnly(True)
        self.status.setText(tr('正在回填…'))
        def finish(control=None, error=''):
            self._write_count -= 1
            field.busy = False
            self._jobs.remove(signals)
            if self._closed:
                return
            self._update_refresh_button()
            if self.session is not session or not any(current is field for current in self.phone.fields.values()):
                field.editor.deleteLater()
                return
            field.editor.setReadOnly(False)
            if not error and control is None:
                error = '设备未确认输入结果'
            if not error:
                field.accept(control)
            if error:
                self.status.setText('回填失败：'+str(error))
                self.status.setToolTip(str(error))
                self.message.emit(str(error))
            else:
                self.status.setToolTip('')
                self.status.setText(tr('已回填，其他输入框正在处理…') if self._write_busy else
                                    '已回填到设备' if not control.password else '已回填（密码不回读）')
        def write():
            if self._closed or not self._active or self.session is not session or (
                    clicked_focus is not None and self._clicked_focus is not clicked_focus):
                raise ValueError('设备或输入目标已变化，请重新点击手机输入框')
            return session.replace_control_text(target,text,use_current_focus=True,
                **({'clicked_focus':clicked_focus} if clicked_focus is not None else {}))
        signals = run_cpu(write,
                          lambda control:finish(control),lambda error:finish(error=error))
        self._jobs.append(signals)

    def shutdown(self):
        self._closed = True
        self.pause()
        return not self._jobs
