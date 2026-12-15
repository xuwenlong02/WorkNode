"""Read-only device text or image with a local copy action."""
from ui.i18n import tr
from dataclasses import dataclass

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
from ui.widgets.qt import QApplication, QWidget, QLabel, QMenu

from ui.components.mapped_input_actions import MappedInputActions
from ui.components.mapped_text_editor import MappedTextEdit


class ControlImage(QWidget):
    def __init__(self, frame, control, parent):
        super().__init__(parent)
        left,top,right,bottom=control.bounds
        self.image=QImage(frame.rgb,frame.width,frame.height,frame.stride,QImage.Format.Format_RGB888).copy(
            left,top,right-left,bottom-top)
        self.preview=QLabel(self)
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.actions=MappedInputActions(self,editable=False)
        self.actions.update_state(editable=False,has_text=not self.image.isNull(),composing=False)
        self.setAccessibleName(tr('只读控件画面'))
        self.setToolTip(tr('此控件没有文字，可复制当前控件画面'))

    def copy_value(self):
        if not self.image.isNull():
            QApplication.clipboard().setImage(self.image)

    def set_value(self, _):
        self.image=QImage()
        self.preview.clear()
        self.actions.update_state(editable=False,has_text=False,composing=False)

    def minimum_field_height(self, width):
        return 80

    def resizeEvent(self, event):
        size=self.actions.size_for_width(max(1,self.width()-4))
        self.actions.setGeometry(self.width()-size.width()-2,self.height()-size.height()-2,size.width(),size.height())
        self.preview.setGeometry(2,2,max(1,self.width()-4),max(1,self.height()-size.height()-6))
        self.preview.setPixmap(QPixmap.fromImage(self.image).scaled(self.preview.size(),
            Qt.AspectRatioMode.KeepAspectRatio,Qt.TransformationMode.SmoothTransformation))
        super().resizeEvent(event)

    def contextMenuEvent(self, event):
        menu=QMenu(self)
        action=menu.addAction(tr('复制'),self.copy_value)
        action.setEnabled(not self.image.isNull())
        try:
            menu.exec(event.globalPos())
        finally:
            menu.deleteLater()


@dataclass
class MappedReadout:
    control: object
    editor: QWidget
    available: bool=True
    busy: bool=False

    @classmethod
    def create(cls, control, parent, frame=None):
        if not control.display_text and frame is not None:
            return cls(control,ControlImage(frame,control,parent))
        editor=MappedTextEdit(parent,editable=False)
        editor.setAccessibleName(tr('只读控件文字'))
        editor.setToolTip(tr('只读控件 · 复制全部文字'))
        editor.setPlaceholderText(tr('此控件没有可复制的文字'))
        editor.set_value(control.display_text)
        return cls(control,editor)

    @property
    def latest(self):
        return self.control
