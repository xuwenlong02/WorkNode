"""Compact local actions for input editors and copy-only device controls."""
from math import ceil

from PyQt6.QtCore import Qt, QSize
from PyQt6.QtWidgets import QWidget, QToolButton


class MappedInputActions(QWidget):
    button_width = 36
    button_height = 20
    spacing = 4

    def __init__(self, editor, *, editable=True):
        super().__init__(editor)
        self.editable = editable
        self.setObjectName('mirrorInputActions')
        copy_spec = ('copy_button', '复制', '复制此控件的全部内容', editor.copy_value)
        specs = (
            ('clear_button', '清空', '清空本地内容，确认后回传手机', editor.clear_value),
            copy_spec,
            ('paste_button', '粘贴', '在光标处粘贴，替换选中的内容', editor.paste_value),
            ('confirm', '确认', '将当前内容回传到手机对应输入框', editor._confirm),
        ) if editable else (copy_spec,)
        self.buttons = []
        for name, title, hint, callback in specs:
            button = QToolButton(self)
            button.setObjectName('mirrorInputConfirm' if name == 'confirm' else 'mirrorInputAction')
            button.setText(title)
            button.setAccessibleName(title + ('当前输入框内容' if editable else '当前控件文字'))
            button.setToolTip(hint)
            button.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            button.setCursor(Qt.CursorShape.PointingHandCursor)
            button.clicked.connect(callback)
            setattr(self,name,button)
            self.buttons.append(button)

    def _columns(self, width):
        return max(1,min(len(self.buttons),(width+self.spacing)//(self.button_width+self.spacing)))

    def size_for_width(self, width):
        columns = self._columns(width)
        rows = ceil(len(self.buttons)/columns)
        return QSize(min(width,columns*(self.button_width+self.spacing)-self.spacing),
                     rows*(self.button_height+self.spacing)-self.spacing)

    def resizeEvent(self, event):
        columns = self._columns(self.width())
        rows = ceil(len(self.buttons)/columns)
        for index,button in enumerate(self.buttons):
            # Keep the final action at the lower right, including partial rows.
            slot = rows*columns-len(self.buttons)+index
            row,column = divmod(slot,columns)
            button.setGeometry(column*(self.button_width+self.spacing),row*(self.button_height+self.spacing),
                               min(self.button_width,self.width()),self.button_height)
        super().resizeEvent(event)

    def update_state(self, *, editable, has_text, composing):
        enabled = editable and not composing
        self.copy_button.setEnabled(has_text and not composing)
        if not self.editable:
            return
        self.clear_button.setEnabled(enabled and has_text)
        self.paste_button.setEnabled(enabled)
        self.confirm.setEnabled(enabled)
