"""Small settings form bound to content fields, sharing one source transaction."""
from PyQt6.QtCore import QTimer, Qt
from PyQt6.QtWidgets import QLabel, QPlainTextEdit, QVBoxLayout, QWidget

from core.md_plugins.content_parameters import content_parameters, update_content_parameters


class PluginContentSettings(QWidget):
    def __init__(self, raw, parent=None, *, prompt_label='提示词 / 每项目标'):
        super().__init__(parent)
        self.inputs = {}
        self.initial = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        for key in content_parameters(raw):
            label = QLabel('循环队列 · 每行一项' if key == 'items' else prompt_label)
            label.setTextFormat(Qt.TextFormat.PlainText)
            layout.addWidget(label)
            control = QPlainTextEdit()
            control.setObjectName('pluginContent_' + key)
            control.setAccessibleName(label.text())
            control.setMinimumHeight(130 if key == 'items' else 160)
            control.setPlaceholderText('每行填写一个路径、名称或 URL' if key == 'items' else '填写目标和约束；循环支持 {{item}}、{{index}}、{{total}}')
            label.setBuddy(control)
            self.inputs[key] = control
            layout.addWidget(control)
        self.load(raw)

    def load(self, raw):
        values = content_parameters(raw)
        for key, control in self.inputs.items():
            control.setPlainText(values[key])
        self.initial = values

    def apply(self, raw):
        changes = {key: control.toPlainText() for key, control in self.inputs.items()
                   if control.toPlainText() != self.initial[key]}
        return update_content_parameters(raw, changes)

    def focus_prompt(self, scroll):
        control = self.inputs.get('prompt')
        if control is not None:
            def focus():
                control.setFocus()
                scroll.ensureWidgetVisible(control)
            timer = QTimer(self)
            timer.setSingleShot(True)
            timer.timeout.connect(focus)
            timer.timeout.connect(timer.deleteLater)
            timer.start(0)
