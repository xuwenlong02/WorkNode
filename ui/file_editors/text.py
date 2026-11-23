"""Use the application's existing Monaco widget and conflict-aware working copy."""
from PyQt6.QtWidgets import QVBoxLayout

from core.documents.working_copy import WorkingCopy, atomic_write
from .api import FileEditor

TEXT_EXTENSIONS = {'.md', '.markdown', '.txt', '.csv', '.tsv', '.json', '.yaml', '.yml', '.xml',
                   '.html', '.css', '.js', '.ts', '.py', '.log', '.ini', '.toml', '.rst', '.svg',
                   '.c', '.cpp', '.h', '.hpp', '.java', '.go', '.rs', '.jsx', '.tsx', '.vue', '.sql', '.sh', '.ps1'}
BUILTIN_TEXT_EDITOR = dict(id='monaco', name='Monaco 文本与代码编辑器', version='内置', builtin=True,
    enabled=True, extensions=sorted(TEXT_EXTENSIONS),
    description='与代码编辑界面使用同一个 Monaco 控件，自动打开文本与源码文件。',
    features=['代码高亮、查找与替换、多标签编辑', '保留换行符及编码，检测文件外部修改冲突', 'Markdown 可另开预览标签'],
    usage='选择文本文件即可编辑。Ctrl+S 保存；文件列表或标签上右键可保存、重新加载、重命名和关闭标签。',
    effects='文本和源码显示为代码编辑器，Markdown 支持源码和预览双标签。CSV/TSV 显示为文本；需要表格界面时可安装对应插件。\n\n内置能力随主程序提供，无需安装或配置。')


class TextFileEditor(FileEditor):
    def __init__(self, parent=None, editor_factory=None):
        super().__init__(parent)
        if editor_factory is None:
            from ui.editor.editor_widget import EditorWidget
            editor_factory = EditorWidget
        self.editor = editor_factory()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.editor)
        self.editor.content_changed.connect(self._changed)
        self.editor.save_requested.connect(self.save)
        self.copy = None
        self._loading = False

    def open_file(self, path, read_only=False):
        self.copy = WorkingCopy.open(path)
        self.path, self.read_only = str(path), read_only
        self._loading = True
        try:
            self.editor.open_file(self.path, self.copy.text)
            self.editor._monaco.set_readonly(read_only)
            self.set_modified(False)
        finally:
            self._loading = False

    def _changed(self, path, text):
        if self.copy and not self._loading and not self.read_only and path == self.path:
            self.copy.edit(text)
            self.set_modified(self.copy.dirty)

    def save(self):
        if not self.copy or self.read_only:
            return False
        try:
            text = self.copy.text
            revision = atomic_write(self.path, self.copy.encoded(), self.copy.disk_revision)
            self.copy.accept_saved(text, revision)
            self.set_modified(self.copy.dirty)
            self.saved.emit(self.path)
            return True
        except (OSError, UnicodeError) as error:
            self.message.emit('保存失败：' + str(error))
            return False

    def text_content(self):
        return self.copy.text if self.copy else None

    def rename_file(self, path):
        from core.documents.working_copy import document_uri
        self.path = str(path)
        if self.copy:
            self.copy.uri = document_uri(path)
            self._loading = True
            try:
                self.editor.open_file(self.path, self.copy.text)
            finally:
                self._loading = False
