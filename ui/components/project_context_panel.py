"""Project canvas with separate dialogs for its directory and specification drafts."""
from ui.i18n import tr
from copy import deepcopy
from pathlib import Path

from PyQt6 import sip
from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.list_style import configure_navigation_list
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QPlainTextEdit, QListWidget, QAbstractItemView, QStackedWidget, QFileDialog, QDialog, QDialogButtonBox)

from core.ai_module.project_context import DOCUMENTS, normalize_context, build_project_context
from core.project.product_settings import DEFAULT_OUTPUT_DIR, product_output_dir, save_product_settings
from .project_workflow_panel import ProjectWorkflowPanel


_TITLES = {**DOCUMENTS, 'ai_spec': '项目 AI 规格'}
_SPEC_KEYS = ('ai_spec', 'acceptance')


def _finish_row(dialog):
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.button(QDialogButtonBox.StandardButton.Ok).setText(tr('确定'))
    buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('取消'))
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    dialog.layout().addWidget(buttons)


class ProjectContextPanel(QWidget):
    changed = pyqtSignal()
    generate_requested = pyqtSignal()

    def __init__(self, project, parent=None, *, workflow_canvas_factory=None):
        super().__init__(parent)
        self.project = str(Path(project).resolve())
        self._job = None
        layout = QVBoxLayout(self)
        heading = QHBoxLayout()
        layout.setContentsMargins(0, 4, 0, 0)
        title = QLabel(tr('项目流程'))
        title.setObjectName('projectContextTitle')
        heading.addWidget(title)
        heading.addStretch()
        self.directories_button = QPushButton(tr('核心目录'))
        self.directories_button.clicked.connect(self.edit_directories)
        heading.addWidget(self.directories_button)
        self.spec_button = QPushButton(tr('需求规格'))
        heading.addWidget(self.spec_button)
        self.materials_button = QPushButton(tr('项目资料'))
        heading.addWidget(self.materials_button)
        self.generate_button = QPushButton(tr('扫描项目'))
        self.generate_button.setToolTip(tr('扫描项目 · 生成默认配置'))
        self.generate_button.clicked.connect(self.generate_requested)
        heading.addWidget(self.generate_button)
        layout.addLayout(heading)
        self.workflow = ProjectWorkflowPanel(canvas_factory=workflow_canvas_factory)
        self.workflow.changed.connect(self.changed)
        self.workflow.setMinimumHeight(420)
        layout.addWidget(self.workflow, 1)
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        self.status.hide()
        layout.addWidget(self.status)
        self._build_directories()
        self.documents = {}
        self.specs = self._document_dialog(self.spec_button, _SPEC_KEYS)
        self.materials = self._document_dialog(self.materials_button, [k for k in DOCUMENTS if k not in _SPEC_KEYS])

    def _build_directories(self):
        self.directories = QDialog(self)
        self.directories.setWindowTitle(tr('核心目录'))
        self.directories.resize(620, 380)
        layout = QVBoxLayout(self.directories)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr('工作目录')))
        row.addStretch()
        for title, action in [('添加目录…', self.choose_directory), ('设为主目录', self.make_primary),
                              ('移除', self.remove_directories)]:
            button = QPushButton(tr(title))
            button.clicked.connect(action)
            row.addWidget(button)
        layout.addLayout(row)
        self.code_roots = QListWidget()
        self.code_roots.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.code_roots.setToolTip(tr('这里设置工作重点，不限制其他目录的读写权限。'))
        layout.addWidget(self.code_roots, 1)
        hint = QLabel(tr('首项为流程的工作目录。代码项目可选择代码目录，留空使用项目根目录。') + '\n' + self.project)
        hint.setWordWrap(True)
        layout.addWidget(hint)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr('产出目录')))
        self.output_dir = QLineEdit()
        self.output_dir.setPlaceholderText(tr('默认') + ' · ' + str(Path(self.project) / DEFAULT_OUTPUT_DIR))
        self.output_dir.setClearButtonEnabled(True)
        row.addWidget(self.output_dir, 1)
        choose = QPushButton(tr('选择…'))
        choose.clicked.connect(self.choose_output)
        row.addWidget(choose)
        layout.addLayout(row)
        _finish_row(self.directories)
        self.load_output()

    def _document_dialog(self, button, keys):
        """Project-wide documents are independent of the editable flow and its node names."""
        dialog = QDialog(self)
        dialog.setWindowTitle(button.text())
        dialog.resize(820, 545)
        layout = QVBoxLayout(dialog)
        body = QHBoxLayout()
        names = QListWidget()
        configure_navigation_list(names)
        stack = QStackedWidget()
        names.currentRowChanged.connect(stack.setCurrentIndex)
        body.addWidget(names)
        body.addWidget(stack, 1)
        layout.addLayout(body, 1)
        for key in keys:
            title = tr(_TITLES[key])
            page = QWidget()
            fields = QVBoxLayout(page)
            text = QPlainTextEdit()
            text.setObjectName('projectContext_' + key)
            text.setPlaceholderText(title)
            text.setMinimumHeight(200)
            fields.addWidget(text, 1)
            source = QHBoxLayout()
            source.addWidget(QLabel(tr('依据文件')))
            file = QLineEdit()
            file.setObjectName('projectContextFile_' + key)
            file.setPlaceholderText(tr('可选：Markdown / 文本 / Word 文件'))
            source.addWidget(file, 1)
            choose = QPushButton(tr('选择…'))
            choose.clicked.connect(lambda checked=False, name=key: self.choose_file(name))
            source.addWidget(choose)
            fields.addLayout(source)
            note = QLabel(tr('文件保持引用，每次调用 AI 读取最新正文。相对路径均以当前项目根目录为基准。'))
            note.setWordWrap(True)
            fields.addWidget(note)
            count = QLabel(tr('0 字符'))
            fields.addWidget(count)
            def changed(edit=text, label=count):
                label.setText(f'{len(edit.toPlainText())} 字符')
                self.changed.emit()
            text.textChanged.connect(changed)
            file.textChanged.connect(self.changed)
            self.documents[key] = dict(text=text, file=file, count=count)
            names.addItem(title)
            stack.addWidget(page)
        names.setFixedWidth(min(245, max(137, names.sizeHintForColumn(0) + 36)))
        names.setCurrentRow(0)
        preview = QPushButton(tr('查看实际发送的项目约束…'))
        preview.clicked.connect(lambda: self.preview(dialog, preview))
        layout.addWidget(preview)
        _finish_row(dialog)

        def edit():
            fields = [self.documents[key] for key in keys]
            before = [(d['text'].toPlainText(), d['file'].text()) for d in fields]
            if not dialog.exec():
                for field, (text, path) in zip(fields, before):
                    field['text'].setPlainText(text)
                    field['file'].setText(path)

        button.clicked.connect(edit)
        return dialog

    def load_output(self):
        value = self._display_path(product_output_dir(self.project))
        self._saved_output = '' if value == DEFAULT_OUTPUT_DIR else value
        self.output_dir.setText(self._saved_output)

    def save_output(self):
        value = self.output_dir.text().strip()
        if value != self._saved_output:
            save_product_settings(self.project, output_dir=value or DEFAULT_OUTPUT_DIR)
            self.load_output()

    def edit_directories(self):
        roots, output = self.roots(), self.output_dir.text()
        if self.directories.exec():
            self.changed.emit()
        else:
            self.code_roots.clear()
            self.code_roots.addItems(roots)
            self.output_dir.setText(output)
            self.changed.emit()

    def roots(self):
        return [self.code_roots.item(i).text() for i in range(self.code_roots.count())]

    def make_primary(self):
        index = self.code_roots.currentRow()
        if index > 0:
            self.code_roots.insertItem(0, self.code_roots.takeItem(index))
            self.code_roots.setCurrentRow(0)

    def choose_output(self):
        value = QFileDialog.getExistingDirectory(self.directories, tr('选择产出目录'), self.project)
        if value:
            self.output_dir.setText(self._display_path(value))

    def _display_path(self, value):
        path = Path(value).resolve()
        try:
            return path.relative_to(self.project).as_posix() or '.'
        except ValueError:
            return str(path)

    def choose_directory(self):
        value = QFileDialog.getExistingDirectory(self.directories, tr('选择工作目录'), self.project)
        if value:
            value = self._display_path(value)
            if not self.code_roots.findItems(value, Qt.MatchFlag.MatchExactly):
                self.code_roots.addItem(value)
                if self.code_roots.count() == 2 and self.code_roots.item(0).text() == '.':
                    self.code_roots.setCurrentRow(1)
                    self.make_primary()
                self.changed.emit()

    def remove_directories(self):
        for item in self.code_roots.selectedItems():
            self.code_roots.takeItem(self.code_roots.row(item))
        self.changed.emit()

    def choose_file(self, key):
        edit = self.documents[key]['file']
        value, _ = QFileDialog.getOpenFileName(edit.window(), tr(_TITLES[key]) + ' · ' + tr('依据文件'),
            self.project, '项目依据 (*.md *.markdown *.txt *.docx *.doc)')
        if value:
            edit.setText(self._display_path(value))

    def load(self, config):
        context = normalize_context(config.project_context)
        self.code_roots.clear()
        self.code_roots.addItems(context.get('code_roots') or ['.'])
        self.status.hide()
        for key, fields in self.documents.items():
            document = dict(text=config.project_spec, file=context.get('ai_spec_file', '')) if key == 'ai_spec' else context.get(key, {})
            fields['text'].setPlainText(document.get('text', ''))
            fields['file'].setText(document.get('file', ''))
        self.workflow.load(context)

    def collect(self, config):
        context = {}
        context['code_roots'] = self.roots() or ['.']
        for key, fields in self.documents.items():
            text, file = fields['text'].toPlainText(), fields['file'].text().strip()
            if key == 'ai_spec':
                config.project_spec = text
                if file:
                    context['ai_spec_file'] = file
            elif text.strip() or file:
                context[key] = dict(text=text, file=file)
        config.project_context = normalize_context(self.workflow.collect(context))
        return config

    def preview(self, parent, button):
        if self._job is not None:
            return
        self.status.show()
        from core.ai_module.ai_config import default_config
        from utils.async_worker import run_cpu
        try:
            config = self.collect(default_config())
        except ValueError as error:
            self.status.setText(str(error))
            return
        button.setEnabled(False)
        self.status.setText(tr('正在读取并核对文件依据…'))
        def finish(snapshot=None, error=''):
            if sip.isdeleted(self):
                return
            self._job = None
            button.setEnabled(True)
            self.status.setText(error or ('未设置项目约束，当前默认关注项目目录。' if not snapshot else
                f'已核对全部依据 · {len(snapshot["text"])} 字符 · 版本 {snapshot["revision"][:12]}'))
            if not snapshot:
                return
            dialog = QDialog(parent)
            dialog.setWindowTitle(tr('每次 AI 调用携带的项目约束'))
            dialog.resize(850, 650)
            layout = QVBoxLayout(dialog)
            text = QPlainTextEdit()
            text.setReadOnly(True)
            text.setPlainText(snapshot['text'])
            layout.addWidget(text)
            close = QPushButton(tr('关闭'))
            close.clicked.connect(dialog.accept)
            layout.addWidget(close)
            dialog.open()
        self._job = run_cpu(lambda: build_project_context(self.project, deepcopy(config.project_context), config.project_spec),
                            finish, lambda error: finish(error=error))
