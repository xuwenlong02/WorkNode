"""Native mapped text editors and their local value bindings."""
from ui.i18n import tr
from dataclasses import dataclass

from PyQt6.QtCore import QEvent, Qt, QSignalBlocker, pyqtSignal
from PyQt6.QtGui import QTextCursor, QTextOption
from ui.widgets.qt import QApplication, QLineEdit, QPlainTextEdit, QMenu

from ui.components.mapped_input_actions import MappedInputActions


class _MappedEditor:
    _composing = False
    multiline = False
    _action_inset = 2

    def __init__(self, *args, editable=True, **kwargs):
        super().__init__(*args, **kwargs)
        self.device_editable = editable
        self.actions = MappedInputActions(self,editable=editable)
        self.confirm = getattr(self.actions,'confirm',None)
        self.setReadOnly(not editable)
        self.textChanged.connect(self._update_actions)
        self._update_actions()
        if isinstance(self,QPlainTextEdit):
            self.verticalScrollBar().rangeChanged.connect(self._position_actions)
            self.verticalScrollBar().parentWidget().installEventFilter(self)
            self.viewport().installEventFilter(self)

    def eventFilter(self, watched, event):
        if event.type() in (QEvent.Type.Move,QEvent.Type.Resize,QEvent.Type.Show,QEvent.Type.Hide):
            self._position_actions()
        return super().eventFilter(watched,event)

    def _position_actions(self, *_):
        if not hasattr(self,'actions') or getattr(self,'_positioning_actions',False):
            return
        self._positioning_actions = True
        try:
            content = self.contentsRect()
            if isinstance(self,QPlainTextEdit) and self.verticalScrollBar().isVisible():
                container = self.verticalScrollBar().parentWidget()
                edge = container.mapTo(self,container.rect().topLeft()).x()
                content.setRight(min(content.right(),edge-1))
            inset = self._action_inset
            size = self.actions.size_for_width(max(1,content.width()-2*inset))
            bottom = size.height()+2*inset
            if isinstance(self,QLineEdit):
                if self.textMargins().bottom() != bottom:
                    self.setTextMargins(0,0,0,bottom)
            elif self.viewportMargins().bottom() != bottom:
                self.setViewportMargins(0,0,0,bottom)
            self.actions.setGeometry(content.right()-inset-size.width()+1,
                                     content.bottom()-inset-size.height()+1,size.width(),size.height())
            self.actions.raise_()
        finally:
            self._positioning_actions = False

    def minimum_field_height(self, width):
        if isinstance(self,QPlainTextEdit):
            width -= self.verticalScrollBar().sizeHint().width()
        actions = self.actions.size_for_width(max(1,width-2*self._action_inset-8))
        return max(44 if self.device_editable else 60,
                   self.fontMetrics().height()+actions.height()+2*self._action_inset+8)

    def _update_actions(self):
        self.actions.update_state(editable=not self.isReadOnly(),has_text=bool(self.value()),
                                  composing=self._composing)

    def clear_value(self):
        if self.isReadOnly() or self._composing:
            return
        self.selectAll()
        if isinstance(self,QLineEdit):
            self.insert('')
        else:
            cursor = self.textCursor()
            cursor.removeSelectedText()
            self.setTextCursor(cursor)

    def copy_value(self):
        if not self._composing:
            QApplication.clipboard().setText(self.value())

    def paste_value(self):
        if not self.isReadOnly() and not self._composing:
            self.paste()

    def _confirm(self):
        if not self._composing and not self.isReadOnly():
            self.submitted.emit()

    def setReadOnly(self, value):
        super().setReadOnly(value)
        if hasattr(self,'actions'):
            self._update_actions()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._position_actions()

    def inputMethodEvent(self, event):
        self._composing = bool(event.preeditString())
        super().inputMethodEvent(event)
        self._update_actions()

    def keyPressEvent(self, event):
        if not self.device_editable or self.isReadOnly():
            return super().keyPressEvent(event)
        if not self._composing and event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            if not (self.multiline and event.modifiers() & Qt.KeyboardModifier.ShiftModifier):
                self.submitted.emit()
                event.accept()
                return
        if not self._composing and event.key() == Qt.Key.Key_Escape:
            self.reset_requested.emit()
            event.accept()
            return
        super().keyPressEvent(event)

    def contextMenuEvent(self, event):
        if self.device_editable:
            return super().contextMenuEvent(event)
        menu = QMenu(self)
        action = menu.addAction(tr('复制'),self.copy_value)
        action.setEnabled(bool(self.value()))
        try:
            menu.exec(event.globalPos())
        finally:
            menu.deleteLater()


class MappedLineEdit(_MappedEditor, QLineEdit):
    submitted = pyqtSignal()
    reset_requested = pyqtSignal()

    def value(self):
        return self.text()

    def set_value(self, value):
        self.setText(value)
        self._update_actions()


class MappedTextEdit(_MappedEditor, QPlainTextEdit):
    submitted = pyqtSignal()
    reset_requested = pyqtSignal()
    multiline = True

    def __init__(self, parent=None, *, multiline=True, editable=True):
        super().__init__(parent,editable=editable)
        # Visual wrapping also applies to device single-line inputs. Their
        # Enter/Shift+Enter behavior still follows the device field type.
        self.multiline = multiline
        self.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setTabChangesFocus(True)

    def value(self):
        return self.toPlainText()

    def set_value(self, value):
        self.setPlainText(value)
        self._update_actions()


@dataclass
class MappedField:
    control: object
    editor: object
    latest: object
    available: bool = True
    busy: bool = False

    @property
    def dirty(self):
        return self.control.editable and self.editor.value() != self.control.display_text

    def accept(self, control, *, preserve_selection=False):
        self.control = self.latest = control
        if self.editor.value() != control.display_text:
            if isinstance(self.editor,QLineEdit):
                position = self.editor.cursorPosition()
                start = self.editor.selectionStart()
                length = len(self.editor.selectedText().encode('utf-16-le'))//2
            else:
                cursor = self.editor.textCursor()
                position,anchor = cursor.position(),cursor.anchor()
                scroll = self.editor.verticalScrollBar().value()
            with QSignalBlocker(self.editor):
                self.editor.set_value(control.display_text)
                if preserve_selection:
                    if isinstance(self.editor,QLineEdit):
                        self.editor.setCursorPosition(position)
                        if start >= 0:
                            self.editor.setSelection(start,length)
                    else:
                        cursor = self.editor.textCursor()
                        limit = self.editor.document().characterCount()-1
                        cursor.setPosition(min(anchor,limit))
                        cursor.setPosition(min(position,limit),QTextCursor.MoveMode.KeepAnchor)
                        self.editor.setTextCursor(cursor)
                        self.editor.verticalScrollBar().setValue(scroll)

    def synchronize(self, control):
        self.latest = control
        if self.busy or self.editor._composing:
            self.control = control
        else:
            self.accept(control,preserve_selection=True)


