"""Editable package name with case-insensitive substring completion."""
from ui.i18n import tr
from PyQt6.QtCore import Qt, QStringListModel, pyqtSignal
from ui.widgets.qt import QCompleter, QLineEdit


class DeviceSandboxInput(QLineEdit):
    applications_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setPlaceholderText(tr('输入或筛选调试应用包名'))
        self.setAccessibleName(tr('应用沙箱包名'))
        self._applications = QStringListModel(self)
        completer = QCompleter(self._applications, self)
        completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.setCompleter(completer)
        self.textEdited.connect(lambda _text: self.applications_requested.emit())

    def focusInEvent(self, event):
        super().focusInEvent(event)
        self.applications_requested.emit()

    def set_applications(self, applications):
        self._applications.setStringList(sorted(set(applications), key=str.casefold))

    def dismiss_choices(self):
        self.completer().popup().hide()

    def show_choices(self):
        if self.hasFocus():
            self.completer().setCompletionPrefix(self.text().strip())
            self.completer().complete()
