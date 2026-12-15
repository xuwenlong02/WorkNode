"""Choose deep-analysis roots; other modules get automatic public API summaries."""
from ui.i18n import tr
from pathlib import Path
from PyQt6 import sip

from PyQt6.QtCore import Qt
from ui.widgets.buttons import set_primary
from ui.widgets.qt import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QRadioButton,
                            QListWidget, QLineEdit, QPushButton,
                            QGroupBox, QSplitter, QStyle, QTabWidget, QWidget, QAbstractItemView)

from core.context_mirror.codegraph_scope import load_scope, normalize_scope, is_focused, blackbox_root
from core.context_mirror.graph import list_source_files
from utils.async_worker import run_cpu
from .directory_multi_select import DirectoryMultiSelectDialog
from .codegraph_dependency_sources_dialog import DependencySourcesPanel


class CodeGraphScopeDialog(QDialog):
    def __init__(self, project, parent=None, extra_focus=None):
        super().__init__(parent)
        self.project = str(Path(project).resolve())
        self._inventory = None
        self._scope = None
        self.setWindowTitle(tr('重建索引 · 选择重点目录与黑盒边界'))
        self.resize(880, 650)
        self.setMinimumSize(660, 480)
        layout = QVBoxLayout(self)
        info = QLabel(tr('重点目录深入解析符号和调用关系；其他模块自动分析公开接口和用法。\n'
                      '只需选择开发重点，无需填写黑盒约定。之后可随时增加重点目录。'))
        info.setWordWrap(True)
        layout.addWidget(info)
        row = QHBoxLayout()
        self.focus_mode = QRadioButton(tr('重点目录 + 其他部分作为黑盒'))
        self.full_mode = QRadioButton(tr('整个项目深入解析'))
        row.addWidget(self.focus_mode)
        row.addWidget(self.full_mode)
        row.addStretch()
        layout.addLayout(row)
        split = QSplitter(Qt.Orientation.Horizontal)
        focus_box = QGroupBox(tr('重点目录 · 自动包含子目录'))
        box = QVBoxLayout(focus_box)
        self.directories = QListWidget()
        self.directories.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        box.addWidget(self.directories, 1)
        row = QHBoxLayout()
        self.path_input = QLineEdit()
        self.path_input.setPlaceholderText(tr('项目相对目录，如 lib、src 或 modules/orders'))
        self.path_input.returnPressed.connect(self._add_typed)
        row.addWidget(self.path_input, 1)
        row.addWidget(self._button(tr('添加'), QStyle.StandardPixmap.SP_FileDialogNewFolder, self._add_typed))
        box.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(self._button(tr('一次选择多个目录'), QStyle.StandardPixmap.SP_DirOpenIcon, self._pick_focus))
        row.addWidget(self._button(tr('移除选中'), QStyle.StandardPixmap.SP_TrashIcon, self._remove_focus))
        box.addLayout(row)
        split.addWidget(focus_box)
        boundary_box = QGroupBox(tr('黑盒接口 · 重建时自动分析'))
        box = QVBoxLayout(boundary_box)
        hint = QLabel(tr('自动读取包入口、公开导出和声明文件，跟踪再导出，提取参数、返回类型及接口文档。\n\n'
                      '结合 README、包清单和重点代码的调用线索生成用法摘要，并保留文件与行号依据。\n\n'
                      '不展开内部调用链。生成的调用形式不代表已运行验证；无法确认的接口、语法或动态导出会标明。'))
        hint.setWordWrap(True)
        box.addWidget(hint)
        self.boundaries = QListWidget()
        self.boundaries.setSelectionMode(QListWidget.SelectionMode.NoSelection)
        box.addWidget(self.boundaries, 1)
        split.addWidget(boundary_box)
        split.setSizes([390, 450])
        self.settings_tabs = QTabWidget()
        scope_page = QWidget()
        scope_box = QVBoxLayout(scope_page)
        scope_box.setContentsMargins(0, 0, 0, 0)
        scope_box.addWidget(split)
        self.settings_tabs.addTab(scope_page, tr('重点范围'))
        self.sources_panel = DependencySourcesPanel(self.project)
        self.settings_tabs.addTab(self.sources_panel, tr('SDK / 生成物来源'))
        layout.addWidget(self.settings_tabs, 1)
        self.preview = QLabel(tr('正在统计项目文件范围，不读取实现代码…'))
        self.preview.setWordWrap(True)
        layout.addWidget(self.preview)
        self.error = QLabel()
        self.error.setWordWrap(True)
        layout.addWidget(self.error)
        row = QHBoxLayout()
        row.addStretch()
        row.addWidget(self._button(tr('取消'), QStyle.StandardPixmap.SP_DialogCancelButton, self.reject))
        start = self._button(tr('开始解析'), QStyle.StandardPixmap.SP_MediaPlay, self._accept_scope)
        set_primary(start)
        row.addWidget(start)
        layout.addLayout(row)
        try:
            saved = load_scope(self.project)
        except (ValueError, OSError) as error:
            saved = None
            self.error.setText('已保存的范围不可用，请重新选择：' + str(error))
        saved = saved or dict(mode='focus', focus_directories=[], blackbox_descriptions={})
        initial = list(saved['focus_directories'])
        if not initial and saved['mode'] == 'focus':
            initial = next(([name] for name in ('lib', 'src', 'app') if (Path(self.project) / name).is_dir()), [])
        for path in initial + list(extra_focus or []):
            if path not in [self.directories.item(i).text() for i in range(self.directories.count())]:
                self.directories.addItem(path)
        self._legacy_notes = saved.get('blackbox_descriptions', {})
        self.sources_panel.set_rules(saved.get('dependency_sources', []))
        self.sources_panel.changed.connect(self._update_preview)
        self.full_mode.setChecked(saved['mode'] == 'full' and not extra_focus)
        self.focus_mode.setChecked(not self.full_mode.isChecked())
        self.focus_mode.toggled.connect(lambda enabled: (focus_box.setEnabled(enabled), self._update_preview()))
        focus_box.setEnabled(self.focus_mode.isChecked())
        self._worker = run_cpu(lambda: list_source_files(self.project), self._got_inventory,
                               self._preview_failed)

    def _button(self, text, icon, slot):
        button = QPushButton(text)
        button.setIcon(self.style().standardIcon(icon))
        button.setAutoDefault(False)
        button.clicked.connect(slot)
        return button

    def _got_inventory(self, files):
        if sip.isdeleted(self):
            return
        self._inventory = files
        self._update_preview()

    def _preview_failed(self, error):
        if not sip.isdeleted(self):
            self.preview.setText('文件统计失败，仍可设置范围：' + str(error))

    def _add_typed(self):
        raw = self.path_input.text().strip()
        if not raw:
            return
        try:
            value = normalize_scope(self.project, dict(mode='focus', focus_directories=[raw]))
        except ValueError as error:
            self.error.setText(str(error))
            return
        path = value['focus_directories'][0]
        if path not in [self.directories.item(i).text() for i in range(self.directories.count())]:
            self.directories.addItem(path)
        self.path_input.clear()
        self.error.clear()
        self._update_preview()

    def _pick_focus(self):
        dialog = DirectoryMultiSelectDialog(self.project, self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._add_focus_paths(dialog.paths())

    def _add_focus_paths(self, paths):
        try:
            existing = [self.directories.item(i).text() for i in range(self.directories.count())]
            value = normalize_scope(self.project, dict(mode='focus', focus_directories=existing + list(paths)))
        except ValueError as error:
            self.error.setText(str(error))
            return
        self.directories.clear()
        self.directories.addItems(value['focus_directories'])
        self.error.clear()
        self._update_preview()

    def _remove_focus(self):
        for item in self.directories.selectedItems():
            self.directories.takeItem(self.directories.row(item))
        self._update_preview()

    def value(self):
        return normalize_scope(self.project, dict(mode='focus' if self.focus_mode.isChecked() else 'full',
                               focus_directories=[self.directories.item(i).text() for i in range(self.directories.count())]
                               if self.focus_mode.isChecked() else [], blackbox_descriptions=self._legacy_notes,
                               dependency_sources=self.sources_panel.value()))

    def _update_preview(self):
        if self._inventory is None:
            return
        try:
            scope = self.value()
            count = sum(is_focused(self.project, path, scope) for path in self._inventory)
        except ValueError as error:
            self.preview.setText('范围或依赖配置待确认：' + str(error))
            return
        self.boundaries.clear()
        modules = {}
        for path in self._inventory:
            if not is_focused(self.project, path, scope):
                boundary = blackbox_root(self.project, path, scope)
                modules[boundary] = modules.get(boundary, 0) + 1
        for boundary, files in sorted(modules.items()):
            self.boundaries.addItem(f'{boundary} · {files} 文件 · 自动分析公开接口')
        if not modules:
            self.boundaries.addItem('当前范围没有黑盒模块')
        self.preview.setText(f'预计重点解析 {count} 个源码 / 配置文件，黑盒保留 {len(self._inventory) - count} 个文件；依赖来源 {len(scope.get("dependency_sources", []))} 条。'
                             '\n预览仅统计范围；重建时自动提取黑盒接口与用法，内部调用不展开。已有忽略规则继续生效。'
                             + ('\n文件统计可能已达扫描上限，重点目录会独立扫描，以上数量仅为预估。' if len(self._inventory) >= 20000 else ''))

    def _accept_scope(self):
        try:
            self._scope = self.value()
        except ValueError as error:
            self.error.setText(str(error))
            return
        self.accept()
