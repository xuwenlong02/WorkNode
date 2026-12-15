"""Native device controls, with a roomy editor for the current selection."""
from ui.i18n import tr
from PyQt6.QtCore import Qt, QRectF, QPointF, QSize, QSignalBlocker, pyqtSignal
from PyQt6.QtGui import QPainter, QPalette, QPen, QFont
from ui.widgets.qt import QApplication, QWidget, QLineEdit, QMenu

from core.devices.input_layout import input_context
from core.devices.control_identity import field_keys
from ui.components.device_viewport import device_viewport
from ui.components.mapped_text_editor import MappedField, MappedLineEdit, MappedTextEdit
from ui.components.mapped_control_readout import MappedReadout


class VirtualPhone(QWidget):
    viewport_insets = (14, 12)
    width_factor = 1.3
    font_pixels = 11
    selected_font_pixels = 14
    submitted = pyqtSignal(object)
    edited = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(260, 350)
        self._context = None
        self._selection_mode = False
        self._fields = {}
        self.readouts = []
        self._revision = 0
        self.controls = ()
        self.video_size = (360, 720)
        self.message = '启动投屏后，点击设备控件'
        self.setAccessibleName(tr('虚拟设备控件区'))

    @property
    def fields(self):
        return self._fields

    def sizeHint(self):
        return QSize(320, 540)

    def set_context(self, context):
        if self._context == context:
            return
        self.clear_fields()
        self._context = context
        self.message = '在投屏中点击控件，在这里查看、复制或输入' if context else '启动投屏后，点击设备控件'
        self._position_fields()
        self.update()

    def _discard_field(self, field):
        field.available = False
        field.editor.hide()
        with QSignalBlocker(field.editor):
            field.editor.set_value('')
        # A queued write still owns this editor until its completion callback.
        if not field.busy:
            field.editor.deleteLater()

    def clear_fields(self):
        for field in (*self.fields.values(),*self.readouts):
            self._discard_field(field)
        self._fields.clear()
        self.readouts.clear()
        self.controls = ()
        self._selection_mode = False
        self.message = '在投屏中点击控件，在这里查看、复制或输入'
        self.update()

    def screen_rect(self):
        if self._selection_mode:
            horizontal, vertical = self.viewport_insets
            return QRectF(self.rect()).adjusted(horizontal,vertical,-horizontal,-vertical)
        width,height = self.video_size
        return device_viewport(self.size(), (width*self.width_factor,height), self.viewport_insets)

    def control_rect(self, control):
        rect = self.screen_rect()
        width,height = self.video_size
        l,t,r,b = control.bounds
        return QRectF(rect.x()+l*rect.width()/width, rect.y()+t*rect.height()/height,
                      (r-l)*rect.width()/width, (b-t)*rect.height()/height)

    def apply_layout(self, controls, size, *, selected=False, frame=None):
        self._selection_mode = selected
        self.controls, self.video_size = tuple(controls) if selected else input_context(controls), size
        controls = self.controls
        for readout in self.readouts:
            self._discard_field(readout)
        self.readouts.clear()
        fields = self.fields
        self._revision += 1
        for field in fields.values():
            field.available = False
        for control,key in field_keys(controls,self._revision):
            field = fields.get(key)
            if field is None:
                editor = MappedLineEdit(self) if control.password else MappedTextEdit(self,multiline=control.multiline)
                editor.setAccessibleName(control.identifier or ('多行输入框' if control.multiline else '输入框'))
                if control.password:
                    editor.setEchoMode(QLineEdit.EchoMode.Password)
                editor.textChanged.connect(self.edited)
                field = fields[key] = MappedField(control,editor,control)
                field.accept(control)
                editor.submitted.connect(lambda field=field: self.submitted.emit(field))
                editor.reset_requested.connect(lambda field=field: self.reset_field(field))
            else:
                field.synchronize(control)
            field.latest = control
            field.available = True
            self._style_editor(field.editor)
            field.editor.setPlaceholderText(tr('密码（不读取设备内容）') if control.password else control.hint or '输入后点击“确认”回传')
            if isinstance(field.editor,QLineEdit):
                field.editor.setEchoMode(QLineEdit.EchoMode.Password if control.password else QLineEdit.EchoMode.Normal)
            field.editor.setToolTip(tr('确认或 Enter 回传 · Shift+Enter 换行 · Esc 采用设备内容') if control.multiline
                                    else tr('确认或 Enter 回传 · Esc 采用设备内容'))
        for key,field in tuple(fields.items()):
            if not field.available:
                self._discard_field(field)
                del fields[key]
        if selected and controls and not controls[0].editable:
            control = controls[0]
            readout = MappedReadout.create(control,self,frame)
            self._style_editor(readout.editor)
            self.readouts.append(readout)
        self.message = '' if self.readouts or any(control.editable for control in controls) else (
            '此处没有可映射控件，请点击手机上的文字、按钮或输入框' if selected else '当前页面没有可编辑输入框')
        self._position_fields()
        self.update()

    def _style_editor(self, editor):
        font_pixels = self.selected_font_pixels if self._selection_mode else self.font_pixels
        editor.setStyleSheet('QPlainTextEdit, QLineEdit {'
                            f'font-size: {font_pixels}px; border: 1px solid #65a4da; '
                            f'border-radius: 5px; padding: {6 if self._selection_mode else 1}px; }}')

    def contextMenuEvent(self, event):
        # Input labels are painted in place. Give them the same copy action
        # without adding an editor or expanding them over the input below.
        control = next((control for control in self.controls if not control.editable
                        and self.control_rect(control).contains(QPointF(event.pos()))),None)
        if control is None:
            return
        menu = QMenu(self)
        action = menu.addAction(tr('复制'),lambda:QApplication.clipboard().setText(control.display_text))
        action.setEnabled(bool(control.display_text))
        try:
            menu.exec(event.globalPos())
        finally:
            menu.deleteLater()

    def reset_field(self, field):
        if not field.busy:
            field.accept(field.latest)
            self.edited.emit()

    def editing(self):
        return any(field.available and (field.dirty or field.busy or field.editor._composing)
                   for field in self.fields.values())

    def composing(self):
        return any(field.available and field.editor._composing for field in self.fields.values())

    def _editor_rect(self, field, screen):
        if self._selection_mode:
            # Source bounds identify the write target; local editing need not
            # share its size, position or the device screen's aspect ratio.
            rect = screen.adjusted(10,10,-10,-10)
            if isinstance(field.editor,QLineEdit):
                rect.setHeight(min(rect.height(),max(72,field.editor.minimum_field_height(rect.width()))))
            return rect
        rect = self.control_rect(field.latest).toAlignedRect().adjusted(1,1,-1,-1)
        if not field.control.editable:
            rect.setWidth(max(rect.width(),min(180,screen.width()-8)))
        rect.setHeight(max(rect.height(),field.editor.minimum_field_height(rect.width())))
        if not field.control.editable:
            rect.moveLeft(max(screen.left()+3,min(rect.left(),screen.right()-rect.width()-3)))
            rect.moveTop(max(screen.top()+3,min(rect.top(),screen.bottom()-rect.height()-3)))
        return rect.intersected(screen.adjusted(3,3,-3,-3))

    def _position_fields(self):
        screen = self.screen_rect().toAlignedRect()
        for field in (*self.fields.values(),*self.readouts):
            if not field.available or self.message:
                field.editor.hide()
                continue
            field.editor.setGeometry(self._editor_rect(field,screen))
            field.editor.show()

    def resizeEvent(self, event):
        self._position_fields()
        super().resizeEvent(event)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        font = QFont(self.font())
        font.setPixelSize(self.font_pixels)
        painter.setFont(font)
        screen = self.screen_rect()
        painter.setBrush(self.palette().brush(QPalette.ColorRole.Base))
        painter.setPen(QPen(self.palette().color(QPalette.ColorRole.Mid),2))
        painter.drawRoundedRect(screen,18,18)
        painter.setClipRect(screen.adjusted(4,4,-4,-4))
        if self.message:
            painter.setPen(self.palette().color(QPalette.ColorRole.Text))
            painter.drawText(screen.adjusted(18,18,-18,-18),Qt.AlignmentFlag.AlignCenter|Qt.TextFlag.TextWordWrap,self.message)
            return
        if self._selection_mode:
            return
        for control in self.controls:
            if control.editable or any(readout.control is control for readout in self.readouts):
                continue
            rect = self.control_rect(control)
            if rect.width() < 3 or rect.height() < 3 or rect.width()*rect.height() > screen.width()*screen.height()*.85:
                continue
            painter.setPen(self.palette().color(QPalette.ColorRole.Text))
            painter.drawText(rect.adjusted(2,0,-2,0),
                             Qt.AlignmentFlag.AlignLeft|Qt.AlignmentFlag.AlignVCenter|Qt.TextFlag.TextWordWrap,
                             control.label)
