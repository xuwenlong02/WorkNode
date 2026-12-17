"""SDK / library / generated file provenance editor, using global controls."""
from ui.i18n import tr
from copy import deepcopy
from PyQt6.QtCore import pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.list_style import configure_list_table
from ui.widgets.qt import (QDialog, QWidget, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel, QLineEdit,
                            QPlainTextEdit, QPushButton, QFileDialog, QStyle, QScrollArea,
                            QTableWidget, QTableWidgetItem, QAbstractItemView)
from core.context_mirror.codegraph_dependency_sources import normalize_sources
from .directory_multi_select import DirectoryMultiSelectDialog


def _button(owner, text, icon, slot):
    button = QPushButton(text)
    button.setIcon(owner.style().standardIcon(icon))
    button.setAutoDefault(False)
    button.clicked.connect(slot)
    return button


class DependencySourceDialog(QDialog):
    def __init__(self, project, parent=None, rule=None):
        super().__init__(parent)
        self.project = project
        self.setWindowTitle(tr('依赖来源 · SDK / 动态库 / 生成文件'))
        self.resize(820, 740)
        layout = QVBoxLayout(self)
        hint = QLabel(tr('将依赖名称或产物路径关联到真实源码、头文件 / 声明、接口说明。\n'
                      '可选择项目外目录。产物只登记来源，不加载二进制；重建时不把生成内容作为重点实现解析。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        host = QWidget()
        form = QFormLayout(host)
        self.name = QLineEdit()
        self.name.setPlaceholderText(tr('例如：地图原生引擎'))
        form.addRow(tr('名称'), self.name)
        self.kind = ChoiceBox()
        for label, value in [('SDK', 'sdk'), ('动态库 / 静态库', 'shared_library'), ('编译 / 代码生成产物', 'generated')]:
            self.kind.addItem(label, value)
        form.addRow(tr('类型'), self.kind)
        self.inputs = {}
        fields = [('matches', '依赖匹配名称', '每行一项，如 native_engine、engine/*.h 或 @vendor/sdk'),
                  ('artifacts', '产物路径 / 模式', '每行一项，如 libs/**/libengine.so 或 app/generated/**'),
                  ('source_directories', '源码目录', '每行一个目录，可使用项目外的绝对路径'),
                  ('interface_directories', '接口目录', '公开头文件、声明文件目录，优先浅层分析'),
                  ('documents', '说明文档', 'README、接口说明或 SDK 使用文档，路径每行一项')]
        for key, label, placeholder in fields:
            field = QPlainTextEdit()
            field.setPlaceholderText(placeholder)
            field.setMinimumHeight(55)
            field.setMaximumHeight(85)
            self.inputs[key] = field
            widget = QWidget()
            box = QVBoxLayout(widget)
            box.setContentsMargins(0, 0, 0, 0)
            box.addWidget(field)
            if key != 'matches':
                row = QHBoxLayout()
                if key != 'documents':
                    row.addWidget(_button(self, '选择多个目录', QStyle.StandardPixmap.SP_DirOpenIcon,
                                          lambda checked=False, name=key: self._pick_directories(name)))
                if key in ('artifacts', 'documents'):
                    row.addWidget(_button(self, '选择多个文件', QStyle.StandardPixmap.SP_FileDialogContentsView,
                                          lambda checked=False, name=key: self._pick_files(name)))
                row.addStretch()
                box.addLayout(row)
            form.addRow(label, widget)
        self.note = QLineEdit()
        self.note.setPlaceholderText(tr('可选，如目标平台、ABI、SDK 版本或构建目标'))
        form.addRow(tr('备注'), self.note)
        scroll.setWidget(host)
        layout.addWidget(scroll, 1)
        self.error = QLabel()
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(_button(self, '取消', QStyle.StandardPixmap.SP_DialogCancelButton, self.reject))
        row.addWidget(_button(self, '应用到本次重建', QStyle.StandardPixmap.SP_DialogApplyButton, self._accept))
        layout.addLayout(row)
        if rule:
            self.name.setText(rule['name'])
            self.kind.setCurrentIndex(self.kind.findData(rule['kind']))
            self.note.setText(rule.get('note', ''))
            for key, field in self.inputs.items():
                field.setPlainText('\n'.join(rule.get(key, [])))

    def _append(self, key, paths):
        field = self.inputs[key]
        lines = [line.strip() for line in field.toPlainText().splitlines() if line.strip()]
        field.setPlainText('\n'.join(dict.fromkeys(lines + paths)))

    def _pick_directories(self, key):
        dialog = DirectoryMultiSelectDialog(self.project, self, within_project=False)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._append(key, dialog.paths())

    def _pick_files(self, key):
        paths, _ = QFileDialog.getOpenFileNames(self, tr('选择多个文件'), self.project)
        self._append(key, paths)

    def value(self):
        values = {key: [line.strip() for line in field.toPlainText().splitlines() if line.strip()] for key, field in self.inputs.items()}
        return normalize_sources(self.project, [dict(values, name=self.name.text(), kind=self.kind.currentData(), note=self.note.text())])[0]

    def _accept(self):
        try:
            self.value()
        except ValueError as error:
            self.error.setText(str(error))
            return
        self.accept()


class DependencySourcesPanel(QWidget):
    changed = pyqtSignal()

    def __init__(self, project, parent=None):
        super().__init__(parent)
        self.project = project
        self.rules = []
        layout = QVBoxLayout(self)
        hint = QLabel(tr('适用于 SDK、其他目录编译后复制来的 .so / .dll / .a，以及生成的源码或声明文件。\n'
                      '配置的是来源关系。目录或文档可读取时登记为已关联边界；路径失效、来源为空或规则冲突仍显示待确认。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels([tr('名称'), tr('类型'), tr('依赖 / 产物'), tr('源码 / 接口 / 文档')])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        configure_list_table(self.table)
        self.table.cellDoubleClicked.connect(lambda *_: self._edit())
        layout.addWidget(self.table, 1)
        row = QHBoxLayout()
        row.addWidget(_button(self, '添加依赖来源', QStyle.StandardPixmap.SP_FileDialogNewFolder, self._add))
        row.addWidget(_button(self, '编辑', QStyle.StandardPixmap.SP_FileDialogDetailedView, self._edit))
        row.addWidget(_button(self, '移除', QStyle.StandardPixmap.SP_TrashIcon, self._remove))
        row.addStretch()
        layout.addLayout(row)

    def set_rules(self, rules):
        self.rules = deepcopy(rules)
        self.table.setRowCount(len(self.rules))
        types = dict(sdk='SDK', shared_library='动态 / 静态库', generated='生成产物')
        for row, rule in enumerate(self.rules):
            values = [rule['name'], types[rule['kind']], '\n'.join(rule['matches'] + rule['artifacts']),
                      '\n'.join(rule['source_directories'] + rule['interface_directories'] + rule['documents'])]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setToolTip(value)
                self.table.setItem(row, col, item)
        self.table.resizeRowsToContents()
        self.changed.emit()

    def _add(self):
        dialog = DependencySourceDialog(self.project, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.set_rules(self.rules + [dialog.value()])

    def _edit(self):
        row = self.table.currentRow()
        if row < 0:
            return
        dialog = DependencySourceDialog(self.project, self, self.rules[row])
        if dialog.exec() == QDialog.DialogCode.Accepted:
            rules = deepcopy(self.rules)
            rules[row] = dialog.value()
            self.set_rules(rules)

    def _remove(self):
        row = self.table.currentRow()
        if row >= 0:
            self.set_rules([rule for index, rule in enumerate(self.rules) if index != row])

    def value(self):
        return normalize_sources(self.project, self.rules)
