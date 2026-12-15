"""Native Qt RGB canvas with aspect-preserving device coordinate mapping."""
from ui.i18n import tr
from PyQt6.QtCore import Qt, QRectF, QPointF, QTimer, pyqtSignal
from PyQt6.QtGui import QAction, QImage, QPainter, QColor, QCursor, QKeySequence
from ui.widgets.qt import QWidget, QMenu

from ui.components.device_viewport import device_viewport


class MirrorCanvas(QWidget):
    input_requested = pyqtSignal(str, object)
    keyboard_requested = pyqtSignal(str, object)
    composition_changed = pyqtSignal(bool)
    mapping_changed = pyqtSignal(bool)
    hover_requested = pyqtSignal(object)
    device_hover_requested = pyqtSignal(object)
    geometry_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(240, 240)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_InputMethodEnabled)
        self.image = QImage()
        self.viewport_insets = (0, 0)
        self.message = '选择设备后启动投屏'
        self._pressed = False
        self.keyboard_enabled = False
        self.mapping_busy = False
        self.control = None
        self._preedit = ''
        self._hover_point = None
        self._pending_device_hover = None
        self._last_device_hover = None
        self._device_hover_timer = QTimer(self)
        self._device_hover_timer.setSingleShot(True)
        self._device_hover_timer.setInterval(33)
        self._device_hover_timer.timeout.connect(self._flush_device_hover)
        self.mapping_action = QAction(tr('映射控件'), self)
        self.mapping_action.setCheckable(True)
        self.mapping_action.setShortcut(QKeySequence('Ctrl+Shift+M'))
        self.mapping_action.setShortcutContext(Qt.ShortcutContext.WidgetShortcut)
        self.mapping_action.setShortcutVisibleInContextMenu(True)
        self.mapping_action.setAutoRepeat(False)
        self.mapping_action.setEnabled(False)
        self.mapping_action.toggled.connect(self._mapping_toggled)
        self.addAction(self.mapping_action)
        self.device_hover_action = QAction(tr('设备鼠标悬停'), self)
        self.device_hover_action.setToolTip(tr('向手机发送真实鼠标悬停；应用须支持鼠标事件。点按、滑动沿用触摸操作。'))
        self.device_hover_action.setCheckable(True)
        self.device_hover_action.setEnabled(False)
        self.device_hover_action.toggled.connect(self._device_hover_toggled)
        self.addAction(self.device_hover_action)

    @property
    def mapping_enabled(self):
        return self.mapping_action.isChecked()

    @property
    def device_hover_enabled(self):
        return self.device_hover_action.isChecked()

    def cancel_device_hover(self):
        self._device_hover_timer.stop()
        self._pending_device_hover = self._last_device_hover = None

    def _update_mouse_tracking(self):
        self.setMouseTracking(self.mapping_enabled or self.device_hover_enabled)

    def _device_hover_toggled(self, enabled):
        self.cancel_device_hover()
        self._update_mouse_tracking()
        self.update_mapping_action()
        if enabled:
            self._queue_device_hover(self.device_point(QPointF(self.mapFromGlobal(QCursor.pos()))))

    def _queue_device_hover(self, point):
        if point is None:
            self.cancel_device_hover()
        elif (self.device_hover_enabled and self.keyboard_enabled and self.isEnabled()
              and not self._pressed and point != self._last_device_hover):
            self._pending_device_hover = point
            if not self._device_hover_timer.isActive():
                self._device_hover_timer.start()

    def _flush_device_hover(self):
        point, self._pending_device_hover = self._pending_device_hover, None
        if (point is not None and self.device_hover_enabled and self.keyboard_enabled
                and self.isEnabled() and not self._pressed and not self.image.isNull()):
            self._last_device_hover = point
            self.device_hover_requested.emit(dict(x=point[0], y=point[1]))

    def update_mapping_action(self):
        # An active mode can always be unchecked, including during a query or
        # after the stream stops. Each canvas owns its own shortcut and mode.
        self.mapping_action.setEnabled(self.mapping_enabled or
            (self.keyboard_enabled and not self.image.isNull()))
        self.device_hover_action.setEnabled(self.device_hover_enabled or
            (self.keyboard_enabled and not self.image.isNull()))

    def _mapping_toggled(self, enabled):
        self._update_mouse_tracking()
        self.set_control(None)
        self.mapping_changed.emit(enabled)
        if enabled:
            if self._hover_point is None:
                self._hover_point = self.device_point(QPointF(self.mapFromGlobal(QCursor.pos())))
            self.hover_requested.emit(self._hover_point)
        else:
            self._hover_point = None
        self.update_mapping_action()

    def set_frame(self, frame):
        if not (0 < frame.width <= 8192 and 0 < frame.height <= 8192 and
                frame.width * 3 <= frame.stride <= frame.width * 3 + 4096 and
                frame.stride * frame.height == len(frame.rgb) and len(frame.rgb) <= 64 * 1024 * 1024):
            raise ValueError('无效的投屏 RGB 帧')
        changed = (self.image.width(),self.image.height()) != (frame.width,frame.height)
        self.image = QImage(frame.rgb, frame.width, frame.height, frame.stride, QImage.Format.Format_RGB888).copy()
        if changed:
            self.cancel_device_hover()
            self.geometry_changed.emit()
        self.message = ''
        self.update_mapping_action()
        self.update()

    def clear(self, message='投屏已停止'):
        self.cancel_device_hover()
        self.keyboard_enabled = False
        self.image = QImage()
        self.message = message
        self._pressed = False
        self._hover_point = None
        self.hover_requested.emit(None)
        self.update_mapping_action()
        self.set_control(None)
        self.reset_composition()
        self.update()

    def reset_composition(self):
        composing = bool(self._preedit)
        self._preedit = ''
        if composing:
            self.composition_changed.emit(False)
        # Cancel an unconfirmed IME composition before rebinding the canvas.
        from PyQt6.QtGui import QGuiApplication
        enabled = self.keyboard_enabled
        self.keyboard_enabled = False
        if self.hasFocus():
            QGuiApplication.inputMethod().reset()
        self.keyboard_enabled = enabled
        self.update()

    def focusNextPrevChild(self, next):
        if self.keyboard_enabled and not self.image.isNull():
            return False  # Deliver Tab to the device, rather than moving Qt focus.
        return super().focusNextPrevChild(next)

    def focusOutEvent(self, event):
        self.cancel_device_hover()
        self.reset_composition()
        super().focusOutEvent(event)

    def set_control(self, control):
        if self.control == control:
            return
        previous = self.control_rect()
        self.control = control
        self.setCursor(Qt.CursorShape.IBeamCursor if control and control.editable else
                       Qt.CursorShape.PointingHandCursor if control else Qt.CursorShape.ArrowCursor)
        self.setToolTip((('输入框' if control.editable else control.kind) +
                         (' · '+control.label if control.label else '')) if control else '')
        region = previous.united(self.control_rect()).adjusted(-3, -3, 3, 3)
        if not region.isEmpty():
            self.update(region.toAlignedRect())

    def control_rect(self):
        if not self.control or self.image.isNull():
            return QRectF()
        area = self.image_rect()
        l,t,r,b = self.control.bounds
        return QRectF(area.x()+l*area.width()/self.image.width(),area.y()+t*area.height()/self.image.height(),
                      (r-l)*area.width()/self.image.width(),(b-t)*area.height()/self.image.height())

    def image_rect(self):
        if self.image.isNull():
            return QRectF()
        return device_viewport(self.size(), (self.image.width(), self.image.height()), self.viewport_insets)

    def set_viewport_insets(self, insets):
        if self.viewport_insets != insets:
            self.viewport_insets = insets
            self.geometry_changed.emit()
            self.update()

    def device_point(self, position):
        rect = self.image_rect()
        if rect.isEmpty() or not rect.contains(position):
            return None
        return (min(self.image.width() - 1, int((position.x() - rect.x()) * self.image.width() / rect.width())),
                min(self.image.height() - 1, int((position.y() - rect.y()) * self.image.height() / rect.height())))

    def paintEvent(self, event):
        painter = QPainter(self)
        # In paired views, leave the shared inset transparent so the visible
        # live screen has the same bounds as the virtual phone's outline.
        if self.image.isNull() or self.viewport_insets == (0, 0):
            painter.fillRect(self.rect(), QColor('#ffffff'))
        if self.image.isNull():
            painter.setPen(QColor('#64748b'))
            painter.drawText(self.rect().adjusted(20, 20, -20, -20), Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, self.message)
        else:
            painter.drawImage(self.image_rect(), self.image)
            if self.control:
                from PyQt6.QtGui import QPen
                painter.setPen(QPen(QColor('#0891b2' if self.control.editable else '#2563eb'),2))
                painter.drawRect(self.control_rect())
            if self._preedit:
                painter.fillRect(self.rect().adjusted(8,self.height()-38,-8,-8),QColor('#ffffff'))
                painter.setPen(QColor('#0f172a'))
                painter.drawText(self.rect().adjusted(12,self.height()-38,-12,-8),Qt.AlignmentFlag.AlignVCenter,self._preedit)

    def keyPressEvent(self, event):
        if not self.keyboard_enabled or self.image.isNull():
            return super().keyPressEvent(event)
        if event.matches(QKeySequence.StandardKey.Paste):
            from ui.widgets.qt import QApplication
            text = QApplication.clipboard().text()
            if text:
                self.keyboard_requested.emit('text',{'text':text})
        elif event.matches(QKeySequence.StandardKey.SelectAll):
            self.keyboard_requested.emit('select_all',{})
        else:
            keys = {Qt.Key.Key_Return:'enter',Qt.Key.Key_Enter:'enter',Qt.Key.Key_Backspace:'backspace',
                    Qt.Key.Key_Delete:'delete',Qt.Key.Key_Left:'left',Qt.Key.Key_Right:'right',Qt.Key.Key_Up:'up',
                    Qt.Key.Key_Down:'down',Qt.Key.Key_Tab:'tab',Qt.Key.Key_Escape:'escape'}
            if event.key() in keys:
                self.keyboard_requested.emit('key',{'key':keys[event.key()]})
            elif event.text() and not event.modifiers() & (Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.AltModifier|Qt.KeyboardModifier.MetaModifier):
                self.keyboard_requested.emit('text',{'text':event.text()})
        event.accept()

    def inputMethodEvent(self, event):
        if not self.keyboard_enabled:
            return super().inputMethodEvent(event)
        self._preedit = event.preeditString()
        self.composition_changed.emit(bool(self._preedit))
        if event.commitString():
            self.keyboard_requested.emit('text',{'text':event.commitString()})
        self.update()
        event.accept()

    def inputMethodQuery(self, query):
        if query == Qt.InputMethodQuery.ImEnabled:
            return self.keyboard_enabled and not self.image.isNull()
        if query == Qt.InputMethodQuery.ImCursorRectangle:
            rect = self.control_rect()
            return QRectF(rect.left(),rect.bottom(),2,22) if not rect.isEmpty() else QRectF(8,8,2,22)
        if query in (Qt.InputMethodQuery.ImSurroundingText,Qt.InputMethodQuery.ImCurrentSelection):
            return ''
        if query in (Qt.InputMethodQuery.ImCursorPosition,Qt.InputMethodQuery.ImAnchorPosition):
            return 0
        return super().inputMethodQuery(query)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.cancel_device_hover()
            point = self.device_point(event.position())
            if point:
                if self.control:
                    l,t,r,b = self.control.bounds
                    if not (l <= point[0] < r and t <= point[1] < b):
                        self.set_control(None)
                self._pressed = True
                self.hover_requested.emit(None)
                self.setFocus()
                self.input_requested.emit('touch_down', dict(x=point[0], y=point[1]))

    def mouseMoveEvent(self, event):
        if self._pressed and (point := self.device_point(event.position())):
            self.input_requested.emit('touch_move', dict(x=point[0], y=point[1]))
        elif not self._pressed:
            point = self.device_point(event.position())
            self._queue_device_hover(point)
            if self.mapping_enabled:
                self._hover_point = point
                self.hover_requested.emit(point)

    def leaveEvent(self, event):
        self.cancel_device_hover()
        self._hover_point = None
        self.hover_requested.emit(None)
        super().leaveEvent(event)

    def contextMenuEvent(self, event):
        self.cancel_device_hover()
        self._hover_point = self.device_point(QPointF(event.pos()))
        self.update_mapping_action()
        self.setFocus(Qt.FocusReason.PopupFocusReason)
        menu = QMenu(self)
        menu.addAction(self.mapping_action)
        menu.addAction(self.device_hover_action)
        try:
            menu.exec(event.globalPos())
        finally:
            menu.deleteLater()
        event.accept()

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._pressed:
            rect = self.image_rect()
            pos = event.position()
            # Finish a gesture even when the pointer leaves the letterboxed image.
            x = min(max(pos.x(), rect.left()), rect.right() - .001)
            y = min(max(pos.y(), rect.top()), rect.bottom() - .001)
            point = self.device_point(QPointF(x, y))
            self._pressed = False
            if point:
                self.input_requested.emit('touch_up', dict(x=point[0], y=point[1]))
            if self.mapping_enabled:
                self._hover_point = self.device_point(pos)
                self.hover_requested.emit(self._hover_point)
            self._queue_device_hover(self.device_point(pos))
