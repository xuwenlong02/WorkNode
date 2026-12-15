"""A read-only Markdown preview tab sharing the application's document renderer."""
from ui.widgets.qt import QLabel, QVBoxLayout
from core.documents.text_files import read_text_file
from ui.document_links import bind_preview_links, set_preview_document
from .api import FileEditor


class MarkdownFilePreview(FileEditor):
    def __init__(self, parent, *, factory=None, project='', open_link=None):
        super().__init__(parent)
        if factory is None:
            from ui.widgets.markdown_preview import MarkdownPreview
            factory = MarkdownPreview
        self.preview = factory()
        self.preview.set_project_path(project)
        bind_preview_links(self.preview)
        receiver = getattr(self.preview, '_document_link_receiver', None)
        if receiver is not None:
            receiver.local_file_handler = open_link
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.preview)

    def open_file(self, path, read_only=True, *, text=None):
        self.path, self.read_only = str(path), True
        set_preview_document(self.preview, self.path)
        self.preview.set_markdown(read_text_file(path) if text is None else text)

    def save(self):
        return False

    def dispose(self):
        if hasattr(self.preview, '_exec_runner'):
            self.preview._exec_runner.shutdown()
        if hasattr(self.preview, '_cleanup_temp_html'):
            self.preview._cleanup_temp_html()


class UnavailableFileEditor(FileEditor):
    available = False

    def __init__(self, parent, path, read_only, message):
        super().__init__(parent)
        self.path, self.read_only = str(path), read_only
        layout = QVBoxLayout(self)
        label = QLabel(message + '\n可从主菜单“工具 → 文件编辑器插件管理”检查插件。')
        label.setWordWrap(True)
        layout.addWidget(label)

    def save(self):
        return False
