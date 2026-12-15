"""The plugin designer's request form; provider and filesystem choices are local UI state."""
from ui.i18n import bind, tr
from PyQt6.QtCore import pyqtSignal
from ui.widgets.collapsible_section import CollapsibleSection
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QFileDialog, QHBoxLayout, QLabel, QLineEdit,
                           QMenu, QPlainTextEdit, QPushButton, QVBoxLayout, QWidget)

from core.workbench_plugins import KINDS


def _labeled(label, control):
    column = QVBoxLayout()
    column.setSpacing(4)
    caption = bind(QLabel(), label)
    caption.setBuddy(control)
    column.addWidget(caption)
    column.addWidget(control)
    return column


class PluginRequestForm(QWidget):
    generate_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    configure_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)
        self.goal = QPlainTextEdit()
        bind(self.goal, '说明要接入的能力、使用位置和预期结果。', 'placeholderText')
        bind(self.goal, '插件需求', 'accessibleName')
        self.goal.setTabChangesFocus(True)
        self.goal.setMinimumHeight(96)
        self.goal.setMaximumHeight(220)
        layout.addLayout(_labeled('插件需求', self.goal))
        choices = QHBoxLayout()
        choices.setSpacing(12)
        self.kind = ChoiceBox()
        bind(self.kind, '插件挂载位置', 'accessibleName')
        for kind, name in KINDS.items():
            self.kind.addItem(tr(name), kind)
        choices.addLayout(_labeled('挂载位置', self.kind), 1)
        self.provider = ChoiceBox()
        bind(self.provider, '用于插件开发的 AI 服务', 'accessibleName')
        from core.ai_module.providers import SPECS
        for key, spec in SPECS.items():
            self.provider.addItem('Codex' if key == 'chatgpt' else spec.label, key)
        choices.addLayout(_labeled('AI 服务', self.provider), 1)
        layout.addLayout(choices)

        extra = QWidget()
        settings = QVBoxLayout(extra)
        settings.setContentsMargins(0, 2, 0, 2)
        browse_row = QHBoxLayout()
        self.source = QLineEdit()
        bind(self.source, '选填：软件目录或参考文件', 'placeholderText')
        bind(self.source, '参考软件或文件', 'accessibleName')
        browse_row.addWidget(self.source, 1)
        browse = bind(QPushButton(), '浏览')
        menu = QMenu(browse)
        bind(menu.addAction('', self._choose_directory), '选择目录…')
        bind(menu.addAction('', self._choose_file), '选择文件…')
        browse.setMenu(menu)
        browse_row.addWidget(browse)
        settings.addLayout(browse_row)
        bottom = QHBoxLayout()
        bottom.addStretch()
        configure = bind(QPushButton(), 'AI 配置…')
        configure.clicked.connect(self.configure_requested)
        bottom.addWidget(configure)
        settings.addLayout(bottom)
        self.options = CollapsibleSection('', extra)
        bind(self.options.toggle, '更多生成选项')
        layout.addWidget(self.options)
        actions = QHBoxLayout()
        self.context = QLabel()
        self.context.setProperty('designerRole', 'muted')
        self.context.setWordWrap(True)
        actions.addWidget(self.context, 1)
        self.generate = bind(QPushButton(), '生成草稿')
        self.generate.clicked.connect(self.generate_requested)
        self.stop = bind(QPushButton(), '停止生成')
        self.stop.setObjectName('pluginStopButton')
        self.stop.clicked.connect(self.stop_requested)
        actions.addWidget(self.generate)
        actions.addWidget(self.stop)
        layout.addLayout(actions)
        layout.addStretch(1)

    def set_running(self, value):
        for control in (self.goal, self.kind, self.provider, self.options):
            control.setEnabled(not value)
        self.generate.setVisible(not value)
        self.stop.setVisible(value)

    def _choose_directory(self):
        path = QFileDialog.getExistingDirectory(self, tr('选择软件目录'), self.source.text())
        if path:
            self.source.setText(path)

    def _choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, tr('选择参考文件'), self.source.text())
        if path:
            self.source.setText(path)
