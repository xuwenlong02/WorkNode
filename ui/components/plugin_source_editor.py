"""File view and JSON view of the same editable plugin bundle."""
from ui.i18n import bind, tr
import json

from PyQt6.QtCore import QSignalBlocker
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QHBoxLayout, QLabel, QPlainTextEdit, QStackedWidget,
                           QToolButton, QVBoxLayout, QWidget)


class PluginSourceEditor(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 10, 10, 10)
        bar = QHBoxLayout()
        self.files_label = bind(QLabel(), '文件')
        bar.addWidget(self.files_label)
        self.files = ChoiceBox()
        bind(self.files, '编辑源码文件', 'accessibleName')
        self.files_label.setBuddy(self.files)
        bar.addWidget(self.files, 1)
        self.mode = QToolButton()
        self.mode.setText(tr('源码包 JSON'))
        self.mode.setCheckable(True)
        bind(self.mode, '在文件视图与完整源码包之间切换', 'toolTip')
        bar.addWidget(self.mode)
        layout.addLayout(bar)
        self.stack = QStackedWidget()
        self.editor = QPlainTextEdit()
        self.editor.setObjectName('pluginSourceEditor')
        bind(self.editor, '插件源码', 'accessibleName')
        self.bundle = QPlainTextEdit()
        self.bundle.setObjectName('pluginBundleEditor')
        bind(self.bundle, '完整插件源码包 JSON', 'accessibleName')
        for editor in (self.editor, self.bundle):
            editor.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
            self.stack.addWidget(editor)
        layout.addWidget(self.stack, 1)
        self.files.currentTextChanged.connect(self._show_file)
        self.mode.toggled.connect(self._switch_mode)
        self.bundle.textChanged.connect(self._sync_files)
        self.editor.textChanged.connect(self._edit_file)
        self._from_file = False

    def _read(self):
        try:
            value = json.loads(self.bundle.toPlainText())
        except ValueError:
            return None
        return value if isinstance(value, dict) and isinstance(value.get('files'), dict) else None

    def _switch_mode(self, show_json):
        if not show_json and self._read() is None:
            with QSignalBlocker(self.mode):
                self.mode.setChecked(True)
            return
        self.stack.setCurrentIndex(int(show_json))
        self.mode.setText(tr('返回文件列表') if show_json else tr('源码包 JSON'))
        self.files.setVisible(not show_json)
        self.files_label.setVisible(not show_json)
        self._sync_files()

    def _sync_files(self):
        if self._from_file:
            return
        value = self._read()
        if value is None:
            self.mode.setChecked(True)
            self.mode.setEnabled(False)
            bind(self.mode, '请先修复源码包 JSON，再返回文件视图', 'toolTip')
            return
        self.mode.setEnabled(True)
        bind(self.mode, '在文件视图与完整源码包之间切换', 'toolTip')
        names = ['plugin.json', *(key for key in value['files'] if key != 'plugin.json')]
        row = self.files.currentText()
        if names != [self.files.itemText(i) for i in range(self.files.count())]:
            with QSignalBlocker(self.files):
                self.files.clear()
                self.files.addItems(names)
                self.files.setCurrentText(row if row in names else names[0])
        self._show_file(self.files.currentText())

    def _show_file(self, name):
        value = self._read()
        if value is None:
            return
        content = value.get('manifest', {}) if name == 'plugin.json' else value['files'].get(name, '')
        text = content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, indent=2)
        if text != self.editor.toPlainText():
            with QSignalBlocker(self.editor):
                self.editor.setPlainText(text)

    def _edit_file(self):
        value = self._read()
        name, text = self.files.currentText(), self.editor.toPlainText()
        if value is None or not name:
            return
        if name == 'plugin.json':
            try:
                value['manifest'] = json.loads(text)
            except ValueError:
                value['manifest'] = text  # Keep incomplete typing recoverable.
        else:
            value['files'][name] = text
        self._from_file = True
        try:
            self.bundle.setPlainText(json.dumps(value, ensure_ascii=False, indent=2))
        finally:
            self._from_file = False
