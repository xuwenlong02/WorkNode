"""One project-wide form for code focus, requirements and binding documents."""
from ui.i18n import tr
from copy import deepcopy
from pathlib import Path

from PyQt6 import sip
from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QLineEdit, QPlainTextEdit, QListWidget, QAbstractItemView, QTabWidget, QFileDialog, QDialog)

from core.ai_module.project_context import DOCUMENTS, normalize_context, build_project_context


class ProjectContextPanel(QWidget):
    changed = pyqtSignal()
    generate_requested = pyqtSignal()

    def __init__(self, project, parent=None, *, workflow_canvas_factory=None):
        super().__init__(parent)
        self.project = str(Path(project).resolve())
        self._job = None
        layout = QVBoxLayout(self)
        heading = QHBoxLayout()
        title = QLabel(tr('项目配置 · 所有 AI 任务共同遵循'))
        title.setObjectName('projectContextTitle')
        heading.addWidget(title)
        heading.addStretch()
        self.generate_button = QPushButton(tr('扫描项目 · 生成默认配置'))
        self.generate_button.clicked.connect(self.generate_requested)
        heading.addWidget(self.generate_button)
        layout.addLayout(heading)
        hint = QLabel(tr('开发、测试、工作流，以及工作产出的文档生成和评审修改都会携带这些约束。'
                      '与约束冲突时停止相关任务；需调整时回到这里修改。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr('代码关注目录')))
        row.addStretch()
        self.add_directory = QPushButton(tr('添加目录…'))
        self.add_directory.clicked.connect(self.choose_directory)
        row.addWidget(self.add_directory)
        self.remove_directory = QPushButton(tr('移除'))
        self.remove_directory.clicked.connect(self.remove_directories)
        row.addWidget(self.remove_directory)
        layout.addLayout(row)
        self.code_roots = QListWidget()
        self.code_roots.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.code_roots.setMaximumHeight(105)
        self.code_roots.setMinimumHeight(72)
        self.code_roots.setToolTip(tr('“.”表示当前项目。分析、文档、架构图、示意图和代码修改围绕这些目录展开。'
                                  '关注目录不限制其他目录的读写权限。添加目录保留已有条目；移除条目可调整关注重点。'
                                  '项目内显示相对路径，项目外显示绝对路径。留空时关注整个当前项目。'))
        layout.addWidget(self.code_roots)
        note = QLabel('默认项目目录：' + self.project + '\n文档和图示以关注目录中的真实代码为依据，代码修改围绕这些目录展开。'
                      '\n此处只设置工作重点，不限制其他目录的读写权限。')
        note.setWordWrap(True)
        layout.addWidget(note)
        self.tabs = QTabWidget()
        self.documents = {}
        for key, title in [('requirements', '需求内容'), ('ai_spec', '项目 AI 规格'),
                           *[(key, title) for key, title in DOCUMENTS.items() if key != 'requirements']]:
            page = QWidget()
            fields = QVBoxLayout(page)
            text = QPlainTextEdit()
            text.setObjectName('projectContext_' + key)
            text.setPlaceholderText('填写' + title + '，也可引用下方文件；两者同时填写时一起作为依据。')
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
            self.tabs.addTab(page, title)
        from .project_workflow_panel import ProjectWorkflowPanel
        self.workflow = ProjectWorkflowPanel(canvas_factory=workflow_canvas_factory)
        self.workflow.changed.connect(self.changed)
        self.tabs.addTab(self.workflow, tr('开发流程'))
        layout.addWidget(self.tabs, 1)
        self.preview_button = QPushButton(tr('查看实际发送的项目约束…'))
        self.preview_button.clicked.connect(self.preview)
        layout.addWidget(self.preview_button)
        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

    def _display_path(self, value):
        path = Path(value).resolve()
        try:
            return path.relative_to(self.project).as_posix() or '.'
        except ValueError:
            return str(path)

    def choose_directory(self):
        value = QFileDialog.getExistingDirectory(self, tr('选择项目关注的代码目录'), self.project)
        if value:
            value = self._display_path(value)
            if not self.code_roots.findItems(value, Qt.MatchFlag.MatchExactly):
                self.code_roots.addItem(value)
                self.changed.emit()

    def remove_directories(self):
        for item in self.code_roots.selectedItems():
            self.code_roots.takeItem(self.code_roots.row(item))
        self.changed.emit()

    def choose_file(self, key):
        value, _ = QFileDialog.getOpenFileName(self, '选择' + self.tabs.tabText(list(self.documents).index(key)) + '依据',
            self.project, '项目依据 (*.md *.markdown *.txt *.docx *.doc)')
        if value:
            self.documents[key]['file'].setText(self._display_path(value))

    def load(self, config):
        context = normalize_context(config.project_context)
        self.code_roots.clear()
        self.code_roots.addItems(context.get('code_roots') or ['.'])
        for key, fields in self.documents.items():
            document = dict(text=config.project_spec, file=context.get('ai_spec_file', '')) if key == 'ai_spec' else context.get(key, {})
            fields['text'].setPlainText(document.get('text', ''))
            fields['file'].setText(document.get('file', ''))
        self.workflow.load(context)

    def collect(self, config):
        context = {}
        roots = [self.code_roots.item(i).text() for i in range(self.code_roots.count())]
        context['code_roots'] = roots or ['.']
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

    def preview(self):
        if self._job is not None:
            return
        from core.ai_module.ai_config import default_config
        from utils.async_worker import run_cpu
        try:
            config = self.collect(default_config())
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.preview_button.setEnabled(False)
        self.status.setText(tr('正在读取并核对文件依据…'))
        def finish(snapshot=None, error=''):
            if sip.isdeleted(self):
                return
            self._job = None
            self.preview_button.setEnabled(True)
            self.status.setText(error or ('未设置项目约束，当前默认关注项目目录。' if not snapshot else
                f'已核对全部依据 · {len(snapshot["text"])} 字符 · 版本 {snapshot["revision"][:12]}'))
            if not snapshot:
                return
            dialog = QDialog(self)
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
