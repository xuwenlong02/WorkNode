"""Browse, preview and customize whole workflow template sets."""
from ui.i18n import tr
from copy import deepcopy

from PyQt6.QtCore import Qt
from ui.widgets.buttons import set_primary
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.described_item_delegate import configure_described_list
from ui.widgets.qt import (QDialog,QFileDialog,QFormLayout,QHBoxLayout,
    QLabel,QLineEdit,QListWidget,QListWidgetItem,QMessageBox,QPlainTextEdit,QPushButton,
    QSplitter,QTabWidget,QVBoxLayout,QWidget)

from core.documents.working_copy import read_revision
from core.specifications.presets import (PresetCatalog,STAGES,preset_digest,validate_preset)
from .specification_template_preview import SpecificationTemplatePreview,plain_label


class SpecificationTemplatesDialog(QDialog):
    def __init__(self,current,parent=None,*,catalog=None,can_apply=True):
        super().__init__(parent)
        self.catalog = catalog or PresetCatalog()
        self.current = current
        self.selected_preset = None
        self._draft = self._saved = None
        self._loading = False
        self._stage = 'requirements'
        self._editable = False
        self._baseline = 'missing'
        self._can_apply = can_apply
        self.setWindowTitle(tr('流程模板 · 预览与自定义'))
        self.resize(1080,800)
        self.setMinimumSize(920,700)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        heading = plain_label(tr('选择一套模板，贯穿需求到交付'),'pickerTitle')
        layout.addWidget(heading)
        layout.addWidget(plain_label(tr('先预览特点与开发流程，再选用。自定义模板在所有项目共享；每个功能保留自己的模板版本。'),'mutedText'))
        body = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        side = QVBoxLayout(left)
        side.setContentsMargins(0,0,10,0)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('搜索模板名称或特点'))
        self.search.textChanged.connect(self._filter)
        side.addWidget(self.search)
        self.list = QListWidget()
        configure_described_list(self.list, description_role=Qt.ItemDataRole.AccessibleDescriptionRole)
        self.list.currentItemChanged.connect(self._select)
        side.addWidget(self.list,1)
        self.clone_button = QPushButton(tr('复制为自定义模板'))
        self.clone_button.clicked.connect(self.clone)
        side.addWidget(self.clone_button)
        files = QHBoxLayout()
        self.import_button = QPushButton(tr('导入 JSON'))
        self.import_button.clicked.connect(self.import_file)
        files.addWidget(self.import_button)
        self.export_button = QPushButton(tr('导出'))
        self.export_button.clicked.connect(self.export_file)
        files.addWidget(self.export_button)
        side.addLayout(files)
        body.addWidget(left)
        self.tabs = QTabWidget()
        self.preview = SpecificationTemplatePreview()
        self.tabs.addTab(self.preview,tr('模板预览'))
        self.edit_page = QWidget()
        edit = QVBoxLayout(self.edit_page)
        self.edit_hint = plain_label(object_name='mutedText')
        edit.addWidget(self.edit_hint)
        form = QFormLayout()
        self.fields = {}
        for key,title in (('name','名称'),('summary','一句话特点'),('suitable','适用场景'),('traits','特点标签')):
            field = QLineEdit()
            field.setMaxLength(80 if key=='name' else 800)
            field.setPlaceholderText(tr('用中文逗号分隔') if key=='traits' else '')
            self.fields[key] = field
            form.addRow(title,field)
        edit.addLayout(form)
        edit.addWidget(QLabel(tr('整套流程的共同要求')))
        self.policy = QPlainTextEdit()
        self.policy.setMaximumHeight(90)
        edit.addWidget(self.policy)
        row = QHBoxLayout()
        row.addWidget(QLabel(tr('定制阶段')))
        self.stage = ChoiceBox()
        for key,title in STAGES:
            self.stage.addItem(title,key)
        self.stage.currentIndexChanged.connect(self._stage_changed)
        row.addWidget(self.stage)
        row.addStretch()
        edit.addLayout(row)
        form = QFormLayout()
        self.stage_summary = QLineEdit()
        self.stage_output = QLineEdit()
        form.addRow(tr('本阶段做什么'),self.stage_summary)
        form.addRow(tr('产出说明'),self.stage_output)
        edit.addLayout(form)
        sections = QTabWidget()
        self.stage_fields = {}
        for key,title in (('instructions','执行要求'),('outline','Markdown 产出结构'),('reference','参考模板 / 命令')):
            editor = QPlainTextEdit()
            editor.setPlaceholderText(tr('填写本阶段的具体要求') if key=='instructions' else '填写 Markdown 示例结构' if key=='outline' else '可保留上游参考内容，也可按需修改')
            self.stage_fields[key] = editor
            sections.addTab(editor,title)
        edit.addWidget(sections,1)
        self.tabs.addTab(self.edit_page,tr('自定义规则'))
        self.tabs.currentChanged.connect(self._tab_changed)
        body.addWidget(self.tabs)
        body.setStretchFactor(1,1)
        body.setSizes([230,800])
        layout.addWidget(body,1)
        self.status = plain_label(object_name='mutedText')
        layout.addWidget(self.status)
        footer = QHBoxLayout()
        self.save_button = QPushButton(tr('保存自定义模板'))
        self.save_button.clicked.connect(self.save)
        footer.addWidget(self.save_button)
        footer.addStretch()
        close = QPushButton(tr('关闭'))
        close.clicked.connect(self.reject)
        footer.addWidget(close)
        self.apply_button = QPushButton(tr('使用此模板'))
        set_primary(self.apply_button)
        self.apply_button.clicked.connect(self.apply)
        footer.addWidget(self.apply_button)
        layout.addLayout(footer)
        self.reload(preset_digest(current))

    def reload(self,selected_digest=''):
        entries = self.catalog.entries()
        current_digest = preset_digest(self.current)
        if all(preset_digest(value)!=current_digest for value in entries):
            entries.insert(0,self.current)
        self.list.blockSignals(True)
        self.list.clear()
        selected = 0
        for index,value in enumerate(entries):
            digest = preset_digest(value)
            marker = '当前功能版本' if digest==current_digest else '自定义' if value['id'].startswith('custom-') else '内置'
            item = QListWidgetItem(value['name'])
            item.setData(Qt.ItemDataRole.AccessibleDescriptionRole, marker+' · '+value['version'])
            item.setData(Qt.ItemDataRole.UserRole,value)
            item.setToolTip(value['summary'])
            self.list.addItem(item)
            if digest==selected_digest:
                selected = index
        self.list.setCurrentRow(selected)
        self.list.blockSignals(False)
        self._load(self.list.currentItem().data(Qt.ItemDataRole.UserRole))
        self._filter(self.search.text())
        if self.catalog.errors:
            self.status.setText('部分模板未能读取：'+'；'.join(self.catalog.errors))

    def _filter(self,text):
        for index in range(self.list.count()):
            item = self.list.item(index)
            value = item.data(Qt.ItemDataRole.UserRole)
            item.setHidden(text.casefold() not in (' '.join([value['name'],value['summary'],*value['traits']])).casefold())

    def _select(self,item,previous):
        if self._loading or item is None:
            return
        value = deepcopy(item.data(Qt.ItemDataRole.UserRole))
        previous_value = deepcopy(previous.data(Qt.ItemDataRole.UserRole)) if previous else None
        if not self.ensure_saved():
            self.list.blockSignals(True)
            if previous_value:
                for index in range(self.list.count()):
                    if preset_digest(self.list.item(index).data(Qt.ItemDataRole.UserRole))==preset_digest(previous_value):
                        self.list.setCurrentRow(index)
                        break
            self.list.blockSignals(False)
            return
        self.list.blockSignals(True)
        for index in range(self.list.count()):
            if preset_digest(self.list.item(index).data(Qt.ItemDataRole.UserRole))==preset_digest(value):
                self.list.setCurrentRow(index)
                break
        self.list.blockSignals(False)
        self._load(value)

    def _load(self,value):
        self._loading = True
        self._draft = deepcopy(value)
        self._saved = deepcopy(value)
        custom = value['id'].startswith('custom-')
        try:
            live = self.catalog.get(value['id']) if custom else None
        except (OSError,ValueError):
            live = None
        self._editable = bool(custom and live and preset_digest(live)==preset_digest(value))
        self._baseline = read_revision(str(self.catalog.root/(value['id']+'.json')))[1] if self._editable else 'missing'
        for key,field in self.fields.items():
            field.setText('，'.join(value[key]) if key=='traits' else value[key])
            field.setReadOnly(not self._editable)
        self.policy.setPlainText(value['policy'])
        self.policy.setReadOnly(not self._editable)
        self.save_button.setEnabled(self._editable)
        self.edit_hint.setText(tr('修改后可切回预览查看效果；保存只更新模板库，点击“使用此模板”才应用到当前功能。') if self._editable else tr('此版本只读，可复制为自定义模板，再调整整套规则和各阶段产出结构。'))
        self._show_stage(self.stage.currentData())
        self.preview.set_preset(value)
        self._loading = False
        same = preset_digest(value)==preset_digest(self.current)
        self.apply_button.setEnabled(self._can_apply and not same)
        self.status.setText(tr('当前功能正在使用这一版本。') if same else '选用后保留已有文件，需求与设计需按新模板检查并重新确认；下游文档需要更新。' if self._can_apply else '运行期间可预览和编辑模板库，结束后可选用模板。')

    def _stash_stage(self):
        if not self._draft:
            return
        stage = self._draft['stages'][self._stage]
        stage['summary'] = self.stage_summary.text()
        stage['output'] = self.stage_output.text()
        for key,editor in self.stage_fields.items():
            stage[key] = editor.toPlainText()

    def draft(self):
        self._stash_stage()
        for key,field in self.fields.items():
            self._draft[key] = [part.strip() for part in field.text().replace(',', '，').split('，') if part.strip()] if key=='traits' else field.text().strip()
        self._draft['policy'] = self.policy.toPlainText()
        return deepcopy(self._draft)

    def _show_stage(self,kind):
        self._stage = kind
        stage = self._draft['stages'][kind]
        self.stage_summary.setText(stage['summary'])
        self.stage_output.setText(stage['output'])
        self.stage_summary.setReadOnly(not self._editable)
        self.stage_output.setReadOnly(not self._editable)
        for key,editor in self.stage_fields.items():
            editor.setPlainText(stage[key])
            editor.setReadOnly(not self._editable)

    def _stage_changed(self):
        if self._loading or not self._draft:
            return
        self._stash_stage()
        self._show_stage(self.stage.currentData())

    def _tab_changed(self,index):
        if index==0 and self._draft:
            self.preview.set_preset(self.draft())
            self.apply_button.setEnabled(self._can_apply and preset_digest(self._draft)!=preset_digest(self.current))

    def dirty(self):
        return bool(self._editable and preset_digest(self.draft())!=preset_digest(self._saved))

    def ensure_saved(self):
        if not self.dirty():
            return True
        answer = QMessageBox.question(self,tr('模板尚未保存'),tr('保存自定义模板的修改？'),
            QMessageBox.StandardButton.Save|QMessageBox.StandardButton.Discard|QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Save)
        return self.save() if answer==QMessageBox.StandardButton.Save else answer==QMessageBox.StandardButton.Discard

    def save(self):
        if not self._editable:
            return False
        try:
            value = validate_preset(self.draft())
            if preset_digest(value)!=preset_digest(self._saved):
                old = value['version']
                value['version'] = str(int(old)+1) if old.isdigit() else old+'.1'
                self.catalog.save(value,expected=self._baseline)
            self.reload(preset_digest(value))
            self.status.setText(tr('模板已保存到共享模板库。已有功能继续使用各自版本，点击“使用此模板”可应用到当前功能。'))
            return True
        except (OSError,ValueError) as exc:
            self.status.setText(str(exc))
            return False

    def clone(self):
        if not self.ensure_saved():
            return
        try:
            value = self.catalog.clone(self._saved)
            self.catalog.save(value)
            self.reload(preset_digest(value))
            self.tabs.setCurrentIndex(1)
        except (OSError,ValueError) as exc:
            self.status.setText(str(exc))

    def import_file(self):
        if not self.ensure_saved():
            return
        path,_ = QFileDialog.getOpenFileName(self,tr('导入 WorkNode 流程模板'),'','流程模板 (*.json)')
        if path:
            try:
                value = self.catalog.import_file(path)
                self.reload(preset_digest(value))
            except (OSError,ValueError) as exc:
                self.status.setText(str(exc))

    def export_file(self):
        path,_ = QFileDialog.getSaveFileName(self,tr('导出流程模板'),'workflow-template.json','流程模板 (*.json)')
        if path:
            try:
                self.catalog.export_file(self.draft(),path)
                self.status.setText(tr('已导出，可在其他 WorkNode 中导入此模板。'))
            except (OSError,ValueError) as exc:
                self.status.setText(str(exc))

    def apply(self):
        if not self._can_apply:
            return
        if self.dirty() and not self.save():
            return
        self.selected_preset = validate_preset(self._saved)
        self.accept()

    def reject(self):
        if self.ensure_saved():
            super().reject()

    def closeEvent(self,event):
        if self.ensure_saved():
            event.accept()
        else:
            event.ignore()
