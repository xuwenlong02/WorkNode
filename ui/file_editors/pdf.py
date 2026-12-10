"""A built-in read-only PDF viewer tab; no editor plugin is required.

Chromium 自带 PDF 查看器（``PdfViewerEnabled``）随 QWebEngineView 提供，
``file://`` 页面需 ``LocalContentCanAccessFileUrls``。PDF 在 WorkNode 里是
只读对象：生成/修改交给 AI 或外部工具，本控件只负责「所有编辑界面都能打开」
（见 docs/工作产出与文档编辑统一）。
"""
from PyQt6.QtWidgets import QVBoxLayout

from .api import FileEditor


class PdfFileEditor(FileEditor):
    """内置 PDF 查看标签页（只读）。"""

    def __init__(self, parent=None, *, view_factory=None):
        super().__init__(parent)
        if view_factory is None:
            from PyQt6.QtWebEngineWidgets import QWebEngineView
            view_factory = QWebEngineView
        from PyQt6.QtWebEngineCore import QWebEngineSettings
        self.view = view_factory()
        for attribute in (QWebEngineSettings.WebAttribute.LocalContentCanAccessFileUrls,
                          QWebEngineSettings.WebAttribute.PdfViewerEnabled,
                          QWebEngineSettings.WebAttribute.PluginsEnabled):
            self.view.settings().setAttribute(attribute, True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.view)

    def open_file(self, path, read_only=False):
        from PyQt6.QtCore import QUrl
        self.path, self.read_only = str(path), True  # PDF 恒只读
        self.set_modified(False)
        self.view.setUrl(QUrl.fromLocalFile(self.path))

    def save(self):
        if self.path:
            self.message.emit('PDF 为只读查看；需要修改请通过 AI 生成或外部工具编辑。')
        return False

    def dispose(self):
        pass
