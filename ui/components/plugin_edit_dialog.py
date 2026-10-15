"""Parameter settings and content editing for an existing fence plugin."""
from dataclasses import dataclass

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QLabel, QLineEdit, QPlainTextEdit,
    QScrollArea, QTabWidget, QVBoxLayout, QWidget,
)

from core.md_plugins.editing import (
    flowchart_directions, plugin_body, plugin_source, update_flowchart_direction, update_plugin,
)
from core.md_plugins.params import parse_info_rest
from core.md_plugins.plugin import get
from core.md_plugins.templates import template_for


@dataclass(frozen=True)
class ParameterField:
    key: str
    label: str
    placeholder: str = ''
    choices: tuple = ()
    required: bool = False


_OUTPUT = ParameterField('output', '输出文件路径', '可留空；路径相对项目目录')
_NAME = ParameterField('name', '流水线名称', required=True)
_TASK = ParameterField('task', '归属任务标题', '留空时自动判断所属任务')
_PATH = ParameterField('path', '文件路径', '例如 .worknode/output/report.md', required=True)
_SHOW_TITLE = ParameterField('show_title', '显示标题', choices=(True, False))
PARAMETER_FIELDS = {
    'gitbash': (_OUTPUT,),
    'wsl': (_OUTPUT,),
    'powershell': (_OUTPUT,),
    'tasklist': (ParameterField('name', '任务列表标题'),),
    'flowchart': (
        ParameterField('name', '流水线名称'),
        ParameterField('direction', '图方向', choices=('TD', 'TB', 'LR', 'RL', 'BT')),
    ),
    'flowref': (_NAME, _TASK),
    'flow_status': (_NAME, _TASK),
    'lesson': (
        ParameterField('name', '经验名称', '经验库中的 .md 文件名', required=True),
        ParameterField('param', '项目目录（替换 {{project}}）', '留空使用当前项目目录，例如 E:/projects/my_app'),
    ),
    'output': (_PATH, _SHOW_TITLE),
    'output_show': (_PATH,),
    'loop': (
        ParameterField('name', '循环名称', required=True),
        ParameterField('container', '容器类型', choices=('queue', 'stack', 'list')),
        ParameterField('concurrency', '并发数', '默认 1'),
        ParameterField('executor', '执行方式', choices=('task', 'flowchart', 'skill')),
        ParameterField('target', '执行目标', '引用的流程名或技能名（如有）'),
    ),
}


class PluginEditDialog(QDialog):
    def __init__(self, raw, save_callback, parent=None, *, edit_content=False):
        super().__init__(parent)
        match = plugin_source(raw)
        self.raw = raw
        self.params, _ = parse_info_rest(match['args'])
        self.save_callback = save_callback
        template = template_for(match['info'])
        self.plugin_name = template.name if template else get(match['info']).name
        self.setWindowTitle(('修改插件内容' if edit_content else '插件设置') + ' · ' + match['info'])
        self.setMinimumSize(620, 440)
        self.resize(780, 600)
        self.setSizeGripEnabled(True)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(10)
        summary = QLabel(template.summary if template else match['info'])
        summary.setTextFormat(Qt.TextFormat.PlainText)
        summary.setWordWrap(True)
        layout.addWidget(summary)
        self.tabs = QTabWidget()
        host = QWidget()
        form = QVBoxLayout(host)
        form.setSpacing(8)
        self.fields = {field.key: field for field in PARAMETER_FIELDS.get(self.plugin_name, ())}
        # Parameters supplied by extensions remain visible and keep their types.
        for key in self.params:
            self.fields.setdefault(key, ParameterField(key, key))
        self.inputs = {}
        self.initial = {}
        for key, field in self.fields.items():
            label = QLabel(field.label + ('（必填）' if field.required else ''))
            label.setTextFormat(Qt.TextFormat.PlainText)
            form.addWidget(label)
            value = self.params.get(key)
            if self.plugin_name == 'flowchart' and key == 'direction':
                directions = list(flowchart_directions(plugin_body(raw)))
                if directions:
                    value = directions[-1][2].upper()
            widget = self._make_input(field, value)
            widget.setObjectName('pluginParameter_' + key)
            self.inputs[key] = widget
            self.initial[key] = self._input_value(widget)
            form.addWidget(widget)
        if not self.fields:
            form.addWidget(QLabel('此插件没有可设置的参数，可在“内容”中修改正文。'))
        form.addStretch()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(host)
        self.tabs.addTab(scroll, '参数设置')
        self.body_edit = QPlainTextEdit(plugin_body(raw))
        self.body_edit.setMinimumHeight(160)
        self.body_edit.setPlaceholderText('插件正文，支持 Markdown 和嵌套围栏')
        self.tabs.addTab(self.body_edit, '内容')
        self.tabs.setCurrentIndex(1 if edit_content else 0)
        layout.addWidget(self.tabs, 1)
        self.error = QLabel('')
        self.error.setWordWrap(True)
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.error)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setText('保存修改')
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName('primaryBtn')
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText('取消')
        for button in self.buttons.buttons():
            button.setMinimumHeight(32)
        self.buttons.accepted.connect(self.save)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

    @staticmethod
    def _make_input(field, value):
        choices = field.choices or ((True, False) if isinstance(value, bool) else ())
        if choices:
            widget = QComboBox()
            widget.addItem('默认（不设置）', None)
            for choice in choices:
                widget.addItem(('是' if choice else '否') if isinstance(choice, bool) else choice, choice)
            index = widget.findData(value)
            if value is not None and index < 0:
                widget.addItem(str(value), value)
                index = widget.count() - 1
            widget.setCurrentIndex(max(0, index))
            widget.setMinimumHeight(36)
        elif isinstance(value, list):
            widget = QPlainTextEdit('\n'.join(value))
            widget.setPlaceholderText('每行一个值')
            widget.setMinimumHeight(110)
        else:
            widget = QLineEdit(str(value) if value is not None else '')
            widget.setPlaceholderText(field.placeholder)
            widget.setMinimumHeight(36)
        return widget

    @staticmethod
    def _input_value(widget):
        if isinstance(widget, QComboBox):
            return widget.currentData()
        if isinstance(widget, QPlainTextEdit):
            return widget.toPlainText()
        return widget.text()

    def updated_source(self):
        params = dict(self.params)
        for key, widget in self.inputs.items():
            value = self._input_value(widget)
            if value == self.initial[key]:
                continue
            if isinstance(widget, QPlainTextEdit):
                value = [line for line in value.splitlines() if line.strip()]
            if value is None or value == '' or value == []:
                params.pop(key, None)
            else:
                params[key] = value
        for key, field in self.fields.items():
            if field.required and not str(params.get(key, '')).strip():
                raise ValueError('请填写' + field.label)
        body = self.body_edit.toPlainText()
        if self.plugin_name == 'flowchart' and self._input_value(self.inputs['direction']) != self.initial['direction']:
            body = update_flowchart_direction(body, params.get('direction'))
        updated = update_plugin(self.raw, params, body)
        if self.plugin_name == 'loop':
            from core.md_plugins.loop import parse_loop
            parse_loop(plugin_source(updated)['body'], params)
        return updated

    def save(self):
        try:
            self.save_callback(self.updated_source())
        except (ValueError, OSError) as exc:
            self.error.setText(str(exc) + '\n输入仍保留在此窗口，可继续编辑或复制。')
            return
        self.accept()
