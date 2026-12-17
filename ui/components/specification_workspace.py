"""Compact feature-document workspace; persistence and AI execution live in its controller."""
from ui.i18n import tr
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.buttons import set_primary
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QAbstractItemView,QButtonGroup,QDialog,QFileDialog,
    QHBoxLayout,QInputDialog,QLabel,QListWidget,QListWidgetItem,QMessageBox,QPlainTextEdit,
    QPushButton,QSplitter,QTabWidget,QVBoxLayout,QWidget)

from ui.document_links import bind_preview_links,set_preview_document
from ui.widgets.markdown_preview import MarkdownPreview
from ui.widgets.theme import bind_markdown_preview_theme

STAGES = [('requirements','需求'),('design','设计'),('tasks','任务'),('verification','验证'),('artifacts','产出')]


class SpecificationWorkspace(QDialog):
    select_requested = pyqtSignal(str,str)
    create_requested = pyqtSignal(str)
    import_requested = pyqtSignal(list)
    stage_requested = pyqtSignal(str)
    execute_requested = pyqtSignal(bool)
    save_requested = pyqtSignal()
    approve_requested = pyqtSignal()
    accept_requested = pyqtSignal()
    bind_requested = pyqtSignal()
    source_requested = pyqtSignal(object)
    templates_requested = pyqtSignal()

    def __init__(self,project_dir,parent=None,*,preview_factory=MarkdownPreview):
        super().__init__(parent)
        self.project_dir = str(project_dir)
        self._preview_factory = preview_factory
        self.feature = ''
        self.kind = 'requirements'
        self.baseline = 'missing'
        self._saved_text = ''
        self._source = False
        self._busy = False
        self.setWindowTitle('规格开发 · '+Path(project_dir).name)
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setAcceptDrops(True)
        self.resize(1160,780)
        self.setMinimumSize(900,620)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        layout.setSpacing(10)
        top = QHBoxLayout()
        title = QLabel(tr('规格开发'))
        title.setObjectName('pickerTitle')
        top.addWidget(title)
        self.features = ChoiceBox()
        self.features.setMinimumWidth(220)
        self.features.setMaximumWidth(400)
        self.features.setPlaceholderText(tr('选择或新建一个功能'))
        self.features.currentIndexChanged.connect(lambda _:self.select_requested.emit(self.features.currentData() or '',self.kind))
        top.addWidget(self.features,1)
        self.new_button = QPushButton(tr('新建功能'))
        self.new_button.clicked.connect(self._new)
        top.addWidget(self.new_button)
        self.import_button = QPushButton(tr('导入需求'))
        set_primary(self.import_button)
        self.import_button.clicked.connect(self._import)
        top.addWidget(self.import_button)
        self.bind_button = QPushButton(tr('关联当前步骤'))
        self.bind_button.setToolTip(tr('后续从该工作步骤发起的普通 AI 运行复用本功能规格'))
        self.bind_button.clicked.connect(self.bind_requested)
        top.addWidget(self.bind_button)
        layout.addLayout(top)
        self.hint = QLabel(tr('导入 Markdown / Word，或点击“整理需求”输入描述。确认需求与设计后，即可按任务开发和验证。'))
        self.hint.setWordWrap(True)
        self.hint.setObjectName('mutedText')
        layout.addWidget(self.hint)
        templates = QHBoxLayout()
        self.template_label = QLabel(tr('流程模板：精简交付 · Lean'))
        self.template_label.setTextFormat(Qt.TextFormat.PlainText)
        self.template_label.setObjectName('mutedText')
        templates.addWidget(self.template_label,1)
        self.templates_button = QPushButton(tr('模板预览 / 选择'))
        self.templates_button.clicked.connect(self.templates_requested)
        templates.addWidget(self.templates_button)
        layout.addLayout(templates)
        steps = QHBoxLayout()
        group = QButtonGroup(self)
        self.stage_buttons = {}
        for index,(kind,label) in enumerate(STAGES):
            if index:
                steps.addWidget(QLabel('→'))
            button = QPushButton(label)
            button.setCheckable(True)
            button.setStyleSheet('QPushButton:checked { background-color: palette(highlight); '
                                'color: palette(highlighted-text); border-color: palette(highlight); }')
            button.setChecked(index==0)
            button.clicked.connect(lambda _=False,key=kind:self.select_requested.emit(self.feature,key))
            group.addButton(button)
            self.stage_buttons[kind] = button
            steps.addWidget(button)
        steps.addStretch()
        self.generate_button = QPushButton(tr('整理需求'))
        set_primary(self.generate_button)
        self.generate_button.clicked.connect(lambda:self.stage_requested.emit(self.kind))
        steps.addWidget(self.generate_button)
        self.approve_button = QPushButton(tr('确认需求'))
        self.approve_button.clicked.connect(self.approve_requested)
        steps.addWidget(self.approve_button)
        self.stop_button = QPushButton(tr('停止'))
        self.stop_button.setEnabled(False)
        steps.addWidget(self.stop_button)
        layout.addLayout(steps)
        body = QSplitter(Qt.Orientation.Horizontal)
        sidebar = QWidget()
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(0,0,6,0)
        side.setSpacing(8)
        task_heading = QHBoxLayout()
        task_heading.addWidget(QLabel(tr('任务 · 本次范围')),1)
        for label,state in (('全选',Qt.CheckState.Checked),('清空',Qt.CheckState.Unchecked)):
            button = QPushButton(label)
            button.setFlat(True)
            button.clicked.connect(lambda _=False,value=state:self._check_tasks(value))
            task_heading.addWidget(button)
        side.addLayout(task_heading)
        self.tasks = QListWidget()
        self.tasks.setWordWrap(True)
        self.tasks.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.tasks.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self.tasks.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        side.addWidget(self.tasks,3)
        action = QHBoxLayout()
        self.develop_button = QPushButton(tr('按任务开发'))
        self.develop_button.clicked.connect(lambda:self.execute_requested.emit(False))
        self.verify_button = QPushButton(tr('执行验证'))
        self.verify_button.clicked.connect(lambda:self.execute_requested.emit(True))
        action.addWidget(self.develop_button)
        action.addWidget(self.verify_button)
        side.addLayout(action)
        self.accept_button = QPushButton(tr('确认验收'))
        self.accept_button.clicked.connect(self.accept_requested)
        side.addWidget(self.accept_button)
        side.addWidget(QLabel(tr('参考资料 · 原文件保留')))
        self.sources = QListWidget()
        self.sources.setWordWrap(True)
        self.sources.setResizeMode(QListWidget.ResizeMode.Adjust)
        self.sources.itemClicked.connect(lambda item:self.source_requested.emit(item.data(Qt.ItemDataRole.UserRole)))
        side.addWidget(self.sources,2)
        body.addWidget(sidebar)
        right = QWidget()
        content = QVBoxLayout(right)
        content.setContentsMargins(0,0,0,0)
        header = QHBoxLayout()
        self.document_label = QLabel(tr('需求分析'))
        self.document_label.setWordWrap(True)
        header.addWidget(self.document_label,1)
        self.save_button = QPushButton(tr('保存修改'))
        self.save_button.clicked.connect(self.save_requested)
        self.save_button.setEnabled(False)
        header.addWidget(self.save_button)
        content.addLayout(header)
        self.tabs = QTabWidget()
        self.preview = preview_factory()
        bind_markdown_preview_theme(self.preview)
        self.preview.set_project_path(self.project_dir)
        bind_preview_links(self.preview,self.tabs)
        self.tabs.addTab(self.preview,tr('预览'))
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText(tr('可在此编辑生成的文档；也可点击上方按钮，通过 AI 协助描述需求。'))
        self.editor.textChanged.connect(self._edited)
        self.tabs.addTab(self.editor,tr('编辑'))
        self.tabs.currentChanged.connect(lambda index:self._render() if index==0 else None)
        self.output = None
        content.addWidget(self.tabs,1)
        body.addWidget(right)
        body.setStretchFactor(0,0)
        body.setStretchFactor(1,1)
        body.setSizes([285,825])
        layout.addWidget(body,1)
        self.status = QLabel(tr('先新建功能，再导入需求或输入描述。'))
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.set_busy(False)

    @property
    def dirty(self):
        return not self._source and self.editor.toPlainText()!=self._saved_text

    def ensure_saved(self):
        if not self.dirty:
            return True
        choice = QMessageBox.question(self,tr('未保存的文档'),tr('保存当前文档的修改？'),
            QMessageBox.StandardButton.Save|QMessageBox.StandardButton.Discard|QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save)
        if choice==QMessageBox.StandardButton.Cancel:
            return False
        if choice==QMessageBox.StandardButton.Save:
            self.save_requested.emit()
            return not self.dirty
        return True

    def set_features(self,features,selected=''):
        self.features.blockSignals(True)
        self.features.clear()
        for item in features:
            self.features.addItem(item['title'],item['id'])
        self.features.setCurrentIndex(self.features.findData(selected))
        self.features.blockSignals(False)

    def set_template(self,preset):
        self.template_label.setText('流程模板：'+preset['name']+' · '+preset['version'])
        self.template_label.setToolTip(preset['summary'])

    def load_document(self,feature,kind,text,path,digest,*,approved=False,current=False):
        self.feature,self.kind,self.baseline = feature,kind,digest
        self._source = False
        self._saved_text = text
        self.editor.setReadOnly(False)
        self.editor.setPlainText(text)
        title = dict(STAGES)[kind]
        self.document_label.setText(title+' · '+('已确认' if approved else '待确认' if text and kind in ('requirements','design') else '已保存' if text else '尚未生成')
                                    + (' · 上游有变化，请更新' if text and not current else ''))
        self.document_label.setToolTip(str(path))
        self.stage_buttons[kind].setChecked(True)
        self.generate_button.setText({'requirements':'整理需求','design':'生成设计','tasks':'拆分任务',
                                      'verification':'查看验证记录','artifacts':'生成产出'}[kind])
        self.approve_button.setText(tr('确认需求') if kind=='requirements' else tr('确认设计'))
        self.approve_button.setVisible(kind in ('requirements','design'))
        set_preview_document(self.preview,str(path))
        self._render()
        self.set_busy(self._busy)

    def set_tasks(self,tasks,states):
        checked = set(self.selected_tasks())
        self.tasks.clear()
        for task in tasks:
            item = QListWidgetItem(task.id+' · '+states.get(task.id,'待执行')+'\n'+task.title)
            item.setFlags(item.flags()|Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked if task.id in checked else Qt.CheckState.Unchecked)
            item.setData(Qt.ItemDataRole.UserRole,task.id)
            item.setToolTip(task.title)
            self.tasks.addItem(item)

    def selected_tasks(self):
        return [self.tasks.item(index).data(Qt.ItemDataRole.UserRole) for index in range(self.tasks.count())
                if self.tasks.item(index).checkState()==Qt.CheckState.Checked]

    def _check_tasks(self,state):
        for index in range(self.tasks.count()):
            self.tasks.item(index).setCheckState(state)

    def set_sources(self,sources):
        self.sources.clear()
        for source in sources:
            item = QListWidgetItem(source['name']+(' · 有导入提示' if source.get('warnings') else ''))
            item.setData(Qt.ItemDataRole.UserRole,source)
            item.setToolTip('\n'.join(source.get('warnings',[])))
            self.sources.addItem(item)

    def show_source(self,name,text,path):
        self._source = True
        self.editor.setReadOnly(True)
        self.editor.setPlainText(text)
        self.save_button.setEnabled(False)
        self.document_label.setText('参考资料 · '+name+'（原始资料只读）')
        set_preview_document(self.preview,str(path))
        self.preview.set_markdown(text)
        self.tabs.setCurrentIndex(0)

    def ensure_output(self):
        if self.output is None:
            self.output = self._preview_factory()
            bind_markdown_preview_theme(self.output)
            self.output.set_project_path(self.project_dir)
            self.tabs.addTab(self.output,tr('AI 输出'))
        self.tabs.setCurrentWidget(self.output)
        return self.output

    def _render(self):
        if self._source:
            return
        text = self.editor.toPlainText()
        self.preview.set_markdown(text or '*在上方生成文档，或切换到“编辑”输入内容。*')

    def _edited(self):
        self.save_button.setEnabled(self.dirty and not self._busy)

    def set_busy(self,busy):
        self._busy = busy
        for button in (self.new_button,self.import_button,self.generate_button,self.approve_button,
                       self.develop_button,self.verify_button,self.accept_button,self.bind_button):
            button.setEnabled(not busy and (button in (self.new_button,self.import_button) or bool(self.feature)))
        self.generate_button.setEnabled(bool(self.feature) and self.kind!='verification')
        self.develop_button.setEnabled(bool(self.feature))
        self.verify_button.setEnabled(bool(self.feature))
        self.editor.setReadOnly(busy or self._source)
        self.stop_button.setEnabled(busy)
        self._edited()

    def _new(self):
        title,ok = QInputDialog.getText(self,tr('新建功能'),tr('功能名称：'))
        if ok and title.strip():
            self.create_requested.emit(title.strip())

    def _import(self):
        paths,_ = QFileDialog.getOpenFileNames(self,tr('导入需求资料'),self.project_dir,
            '需求文档 (*.md *.markdown *.docx *.doc);;Markdown (*.md *.markdown);;Word (*.docx *.doc)')
        if paths:
            self.import_requested.emit(paths)

    def dragEnterEvent(self,event):
        if not self._busy and event.mimeData().hasUrls() and all(
                Path(url.toLocalFile()).suffix.lower() in ('.md','.markdown','.docx','.doc') for url in event.mimeData().urls()):
            event.acceptProposedAction()

    def dropEvent(self,event):
        paths = [url.toLocalFile() for url in event.mimeData().urls()]
        if paths:
            self.import_requested.emit(paths)
            event.acceptProposedAction()

    def closeEvent(self,event):
        if self.ensure_saved():
            event.accept()  # Hiding the nonmodal window leaves its owned run and controller alive.
        else:
            event.ignore()
