"""API version 1 for installable QWidget file editors."""
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QWidget


class FileEditor(QWidget):
    modified_changed = pyqtSignal(bool)
    saved = pyqtSignal(str)
    message = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.path = ''
        self.modified = False
        self.read_only = False

    def set_modified(self, modified):
        if bool(modified) != self.modified:
            self.modified = bool(modified)
            self.modified_changed.emit(self.modified)

    def open_file(self, path, read_only=False):
        raise NotImplementedError

    def save(self):
        """Return True when saved; async providers emit saved after committing."""
        raise NotImplementedError

    def dispose(self):
        """Release subscriptions, document sessions and owned servers."""

    def text_content(self):
        """Optional text working copy for a separate preview tab."""
        return None

    def rename_file(self, path):
        self.path = str(path)
