"""Parameter settings and content editing for an existing fence plugin."""
from ui.i18n import tr
from dataclasses import dataclass

from PyQt6.QtCore import Qt
from ui.widgets.buttons import set_primary
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.line_items_editor import LineItemsEditor
from .workflow_reference_picker import ITEMS_HINT, WorkflowReferencePicker
from ui.widgets.qt import (
    QDialog, QDialogButtonBox, QLabel, QLineEdit, QPlainTextEdit,
    QPushButton, QScrollArea, QTabWidget, QVBoxLayout, QWidget,
)

from core.md_plugins.editing import (
    flowchart_directions, plugin_body, plugin_source, update_flowchart_direction, update_plugin,
)
from core.md_plugins.params import parse_info_rest
from core.md_plugins.lesson import BUILTIN_PARAMETERS, lesson_entry, lesson_parameters, lesson_variables
from core.md_plugins.plugin import get
from core.md_plugins.templates import template_for
from core.md_plugins.content_parameters import content_parameter_names
from core.md_plugins.web import address_scheme, parse_web


def _default_tester(parent):
    """web「测试请求」面板的默认工厂（惰性 import：其它插件不碰 HTTP 执行器，第一次点测试才建）。"""
    from .web_request_tester import WebRequestTester
    return WebRequestTester(parent)


@dataclass(frozen=True)
class ParameterField:
    key: str
    label: str
    placeholder: str = ''
    choices: tuple = ()
    required: bool = False
    multiline: bool = False
    choice_labels: tuple = ()


_OUTPUT = ParameterField('output', '输出文件路径', '可留空；路径相对项目目录')
_TAG = ParameterField('tag', '常用命令标签', '可留空；在 lesson 标题栏显示快捷执行按钮')
_NAME = ParameterField('name', '流水线名称', required=True)
_TASK = ParameterField('task', '归属任务标题', '留空时自动判断所属任务')
_PATH = ParameterField('path', '文件路径', '例如 .worknode/output/report.md', required=True)
_SHOW_TITLE = ParameterField('show_title', '显示标题', choices=(True, False))
_LESSON_PROJECT = ParameterField(
    'param', '项目目录（替换 {{project}}）', '留空使用当前项目；也可填相对目录，例如 example_auto',
)
# build_mode / device 等下拉参数的声明在 core.md_plugins.lesson（内置表 + 经验 front matter）。
_LESSON_FIELDS = {'param': _LESSON_PROJECT}
_CONTAINER_LABELS = (('queue', '队列 · 先进先出'), ('stack', '栈 · 后进先出'), ('list', '列表 · 按序遍历'))
PARAMETER_FIELDS = {
    'gitbash': (_TAG, _OUTPUT),
    'wsl': (_TAG, _OUTPUT),
    'powershell': (_TAG, _OUTPUT),
    'tasklist': (ParameterField('name', '任务列表标题'),),
    'flowchart': (
        ParameterField('name', '流水线名称'),
        ParameterField('direction', '图方向', choices=('TD', 'TB', 'LR', 'RL', 'BT')),
    ),
    'flowref': (ParameterField('name', '工作流名称', required=True), _TASK),
    'loopref': (
        ParameterField('name', '工作流名称', required=True),
        ParameterField('items', '本次处理列表', ITEMS_HINT, multiline=True),
        ParameterField('concurrency', '并发数', '留空沿用模板'),
        ParameterField('container', '容器类型', '留空沿用模板', choices=('queue', 'stack', 'list'), choice_labels=_CONTAINER_LABELS),
        ParameterField('id', '本次调用标识', '同一循环的每次调用应使用不同标识'),
    ),
    'flow_status': (_NAME, _TASK),
    # 下拉框的第一项（placeholder）= 不写这个参数；地址自带协议时「协议」自动跟着走（见 _sync_web_protocol）
    'web': (
        ParameterField('protocol', '协议', '跟随地址', choices=('http', 'https')),
        ParameterField('method', '方法', '默认（GET）', choices=('GET', 'POST', 'PUT', 'PATCH', 'DELETE', 'HEAD', 'OPTIONS')),
        ParameterField('address', '地址（完整的 URL，或 IP:端口/路径）', required=True),
        ParameterField('headers', '请求头（每行一个「名称: 值」）', multiline=True),
        ParameterField('timeout', '超时（秒）', '默认 30'),
        ParameterField('verify', 'https 校验证书', '默认（校验）', choices=(True, False)),
        ParameterField('redirects', '跟随跳转', '默认（跟随）', choices=(True, False)),
        ParameterField('proxy', '走系统代理', '默认（直连）', choices=(True, False)),
        ParameterField('format', '响应格式', '默认（按 Content-Type 判断）', choices=('auto', 'json', 'csv', 'text')),
        ParameterField('select', '只显示哪一部分（JSONPath）', '如 $.data'),
        ParameterField('fields', '输出字段（每行一个「标签: JSONPath」）', multiline=True),
        ParameterField('layout', '输出版式', '默认（表格）', choices=('table', 'list', 'custom'),
                       choice_labels=(('table', '表格'), ('list', '逐条'), ('custom', '自定义'))),
        ParameterField('template', '条目模板（自定义版式：每条记录照这几行输出，用 {{标签}} 引用输出字段；每行一条）',
                       '例如：- {{标签}}（{{另一个标签}}）', multiline=True),
        ParameterField('cell_width', '表格单元最宽多少列', '默认 40（汉字算 2）；0 = 不截断'),
        ParameterField('output', '响应体另存为', '项目内相对路径，如 .worknode/output/comments.json；留空不另存'),
        ParameterField('name', '显示名称（写在块标题里）'),
    ),
    'lesson': (
        ParameterField('name', '经验名称', '经验库里的同名文件夹（文件夹里放同名 .md）', required=True),
        _LESSON_PROJECT,
    ),
    'output': (_PATH, _SHOW_TITLE),
    'output_show': (_PATH,),
    'loop': (
        ParameterField('name', '循环名称', required=True),
        ParameterField('container', '容器类型', '默认：队列 · 先进先出', choices=('queue', 'stack', 'list'), choice_labels=_CONTAINER_LABELS),
        ParameterField('concurrency', '并发数', '默认 1'),
        ParameterField('executor', '执行方式', choices=('task', 'flowchart', 'skill')),
        ParameterField('target', '执行目标', '引用的流程名或技能名（如有）'),
    ),
}


class PluginEditDialog(QDialog):
    def __init__(self, raw, save_callback, parent=None, *, edit_content=False, lesson_path='', section='',
                 tester_factory=None, definition_provider=None):
        super().__init__(parent)
        self._definition_provider = definition_provider or getattr(parent, 'definition_document', None)
        match = plugin_source(raw)
        self.raw = raw
        self.params, _ = parse_info_rest(match['args'])
        self.save_callback = save_callback
        self._tester, self._tester_factory = None, tester_factory or _default_tester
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
        if self.plugin_name == 'loop':
            # Legacy routing remains editable when present; new loops compose
            # their execution through the canvas instead of hidden selectors.
            for key in ('executor', 'target'):
                if key not in self.params:
                    self.fields.pop(key, None)
        # Parameters supplied by extensions remain visible and keep their types.
        for key in self.params:
            self.fields.setdefault(key, ParameterField(key, key))
        self.inputs = {}
        self.initial = {}
        if self.plugin_name == 'lesson':
            self._add_parameter(form, self.fields['name'], self.params.get('name'))
            self._lesson_path = lesson_path
            self._lesson_controls = {}
            self._lesson_notice = QLabel()
            self._lesson_notice.setTextFormat(Qt.TextFormat.PlainText)
            self._lesson_notice.setWordWrap(True)
            form.addWidget(self._lesson_notice)
            self._lesson_form = QVBoxLayout()
            self._lesson_form.setSpacing(8)
            form.addLayout(self._lesson_form)
            self.inputs['name'].textChanged.connect(self._refresh_lesson_parameters)
            self._refresh_lesson_parameters()
        else:
            for key, field in self.fields.items():
                value = self.params.get(key)
                if self.plugin_name == 'flowchart' and key == 'direction':
                    directions = list(flowchart_directions(plugin_body(raw)))
                    if directions:
                        value = directions[-1][2].upper()
                self._add_parameter(form, field, value)
        if not self.fields:
            form.addWidget(QLabel(tr('此插件没有可设置的参数，可在“内容”中修改正文。')))
        self.content_settings = None
        content_error = ''
        if content_parameter_names(self.plugin_name):
            from .plugin_content_settings import PluginContentSettings
            label = ('本次补充提示词（可留空）' if self.plugin_name == 'loopref' else
                     '本次目标 / 私有提示词（可留空）' if self.plugin_name == 'flowref' else '提示词 / 每项目标')
            try:
                self.content_settings = PluginContentSettings(raw, prompt_label=label)
                form.addWidget(self.content_settings)
            except ValueError as exc:
                content_error = '正文参数暂时无法读取：' + str(exc) + '。请在围栏正文中修正，保存后重新打开设置。'
            available = self.screen().availableGeometry()
            self.resize(min(820, available.width()), min(820, available.height() - 48))
        form.addStretch()
        scroll = self.settings_scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        scroll.setWidget(host)
        self.tabs.addTab(scroll, tr('参数设置'))
        self.body_edit = QPlainTextEdit(plugin_body(raw))
        self.body_edit.setMinimumHeight(160)
        self.body_edit.setPlaceholderText(tr('插件正文，支持 Markdown 和嵌套围栏'))
        if self.plugin_name == 'loopref':
            self.body_edit.setPlaceholderText(tr('本次补充目标，追加到模板提示词；留空沿用模板。执行节点在 AI 配置中统一编排。'))
        self.tabs.addTab(self.body_edit, tr('围栏正文') if self.plugin_name == 'loop' else tr('内容'))
        self.tabs.setCurrentIndex(1 if content_error or (edit_content and section != 'prompt') else 0)
        layout.addWidget(self.tabs, 1)
        if self.plugin_name == 'web':
            # 标签栏右上角常驻「🧪 测试请求」：按当前输入（含没保存的改动）真发一次，结果占「测试结果」页
            self.test_btn = QPushButton(tr('🧪 测试请求'))
            self.test_btn.setMinimumHeight(32)
            self.test_btn.setToolTip(
                tr('按当前填的参数真发一次，结果显示在「测试结果」页（不会保存修改；POST 等会真的执行）'))
            self.test_btn.clicked.connect(self._test_request)
            self.tabs.setCornerWidget(self.test_btn, Qt.Corner.TopRightCorner)
            for widget in self.inputs.values():
                changed = (widget.currentIndexChanged if isinstance(widget, ChoiceBox) else widget.textChanged)
                changed.connect(self._sync_web_protocol)
        self.error = QLabel(content_error)
        self.error.setWordWrap(True)
        self.error.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.error)
        self.tabs.currentChanged.connect(self._content_tab_changed)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr('保存修改'))
        set_primary(self.buttons.button(QDialogButtonBox.StandardButton.Save))
        self.buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('取消'))
        for button in self.buttons.buttons():
            button.setMinimumHeight(32)
        self.buttons.accepted.connect(self.save)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        if section == 'prompt' and self.content_settings is not None:
            self.setWindowTitle('设置提示词 · ' + self.plugin_name)
            self.content_settings.focus_prompt(scroll)

    def _content_tab_changed(self, index):
        if self.content_settings is None:
            return
        try:
            raw = self._updated_source(use_content_settings=index == 1)
            if index == 1:
                self.body_edit.setPlainText(plugin_body(raw))
            self.content_settings.load(raw)
            self.error.clear()
        except ValueError as exc:
            self.error.setText(str(exc) + '\n输入仍保留，请修正后再切换。')
            self.tabs.blockSignals(True)
            self.tabs.setCurrentIndex(1 - index)
            self.tabs.blockSignals(False)

    def _add_parameter(self, form, field, value):
        label = QLabel(tr(field.label) + ('（' + tr('必填') + '）' if field.required else ''))
        label.setTextFormat(Qt.TextFormat.PlainText)
        form.addWidget(label)
        if self.plugin_name in ('loopref', 'flowref') and field.key == 'name':
            widget = WorkflowReferencePicker(self.plugin_name, self._definition_provider, current=value)
        elif self.plugin_name == 'loopref' and field.key == 'items':
            widget = LineItemsEditor(placeholder=tr(field.placeholder))
            self._set_input_value(widget, value)
        else:
            widget = self._make_input(field, value)
        widget.setObjectName('pluginParameter_' + field.key)
        label.setBuddy(widget)
        self.inputs[field.key] = widget
        self.initial[field.key] = value if isinstance(widget, WorkflowReferencePicker) else self._input_value(widget)
        form.addWidget(widget)
        return label, widget

    def _refresh_lesson_parameters(self):
        name = self.inputs['name'].text().strip()
        content = None
        declared = {}
        notice = '根据模板变量自动编号；{{lesson_dir}}（本经验的文件夹）和 {{library_dir}}（经验库根目录）由系统填写。'
        try:
            if not self._lesson_path:
                raise ValueError('未配置经验库路径')
            with open(lesson_entry(self._lesson_path, name), encoding='utf-8-sig') as source:
                content = source.read()
            declared = lesson_parameters(content)
        except (OSError, ValueError) as exc:
            if content is None:
                notice = f'无法读取经验模板：{exc}。当前显示已保存参数及项目目录。'
            else:
                # 经验自己的参数声明写坏了：参数仍可编辑，只是退回普通文本框。
                notice += f'\n经验参数声明无法读取：{exc}。'

        # Reuse controls when changing lesson names, retaining both unsaved
        # values and their original comparison baseline (including list/bool).
        while self._lesson_form.count():
            self._lesson_form.takeAt(0).widget().hide()
        for key in tuple(self.inputs):
            if key != 'name':
                self.inputs.pop(key)
                self.initial.pop(key)
        self.fields = {'name': self.fields['name']}
        project_key = 'project' if 'project' in self.params and 'param' not in self.params else 'param'
        variables = lesson_variables(content) if content is not None else ('project',)
        keys = dict.fromkeys(project_key if key == 'project' else key for key in variables if key != 'name')
        # 经验 front matter 里声明的参数排在最前、按声明顺序（内置声明不参与）。
        declared_first = [key for key in declared if key not in BUILTIN_PARAMETERS and key in keys]
        keys = dict.fromkeys(declared_first + [key for key in keys if key not in declared_first])
        keys.update(dict.fromkeys(key for key in self.params if key not in ('name', 'lesson_dir', 'library_dir')))
        for number, key in enumerate(keys, 1):
            # 经验 front matter 的声明（LessonParameter 与 ParameterField 同名属性）
            # 决定画下拉框还是多行框；未声明的变量是普通文本框。
            field = _LESSON_FIELDS.get(key) or declared.get(key) or ParameterField(
                key, key + '（替换 {{' + key + '}}）', '填写 ' + key + ' 的值')
            self.fields[key] = field
            if key not in self._lesson_controls:
                label, widget = self._add_parameter(self._lesson_form, field, self.params.get(key))
                self._lesson_controls[key] = label, widget, self.initial[key], field
            else:
                label, widget, initial, built = self._lesson_controls[key]
                if built != field:
                    # 同名变量在两个经验里的声明不同（下拉选项 / 多行 / 标签变了）：
                    # 按新声明重建控件，未保存的输入带过去，比较基线仍是已保存值。
                    unsaved = self._input_value(widget)
                    label, widget = self._add_parameter(self._lesson_form, field, self.params.get(key))
                    self._set_input_value(widget, unsaved)
                    self._lesson_controls[key] = label, widget, initial, field
                self.inputs[key], self.initial[key] = widget, initial
                self._lesson_form.addWidget(label)
                self._lesson_form.addWidget(widget)
            label.setText(f'参数 {number} · {field.label}' + ('（必填）' if field.required else ''))
            label.setObjectName('lessonParameterLabel_' + key)
            label.show()
            widget.show()
        if not keys:
            notice += '\n此经验没有需要填写的模板参数。'
        self._lesson_notice.setText(notice)

    @staticmethod
    def _make_input(field, value):
        choices = field.choices or ((True, False) if isinstance(value, bool) else ())
        if choices:
            widget = ChoiceBox()
            widget.addItem(field.placeholder or '默认（不设置）', None)
            for choice in choices:
                label = dict(field.choice_labels).get(choice, ('是' if choice else '否') if isinstance(choice, bool) else choice)
                widget.addItem(label, choice)
            index = widget.findData(value)
            if value is not None and index < 0:
                widget.addItem(str(value), value)
                index = widget.count() - 1
            widget.setCurrentIndex(max(0, index))
            widget.setMinimumHeight(36)
        elif isinstance(value, list) or field.multiline:
            widget = QPlainTextEdit('\n'.join(value) if isinstance(value, list) else str(value or ''))
            widget.setPlaceholderText(field.placeholder or '每行一个值')
            widget.setMinimumHeight(110)
        else:
            widget = QLineEdit(str(value) if value is not None else '')
            widget.setPlaceholderText(field.placeholder)
            widget.setMinimumHeight(36)
        return widget

    @staticmethod
    def _set_input_value(widget, value):
        if isinstance(widget, ChoiceBox):
            widget.setCurrentIndex(max(0, widget.findData(value)))
        elif isinstance(widget, (QPlainTextEdit, LineItemsEditor)):
            widget.setPlainText('\n'.join(value) if isinstance(value, list) else str(value or ''))
        else:
            widget.setText(str(value) if value is not None else '')

    @staticmethod
    def _input_value(widget):
        if isinstance(widget, ChoiceBox):
            return widget.currentData()
        if isinstance(widget, (QPlainTextEdit, LineItemsEditor)):
            return widget.toPlainText()
        return widget.text()

    def updated_source(self):
        return self._updated_source(use_content_settings=self.tabs.currentIndex() == 0)

    def _collected(self):
        """当前输入对应的 (参数, 正文)：没改过的参数保持原值，改空的删掉；必填没填报错。"""
        params = dict(self.params)
        for key, widget in self.inputs.items():
            value = self._input_value(widget)
            if value == self.initial[key]:
                continue
            if isinstance(widget, (QPlainTextEdit, LineItemsEditor)):
                value = [line for line in value.splitlines() if line.strip()]
            if value is None or value == '' or value == []:
                params.pop(key, None)
            else:
                params[key] = value
        for key, field in self.fields.items():
            if field.required and not str(params.get(key, '')).strip():
                raise ValueError('请填写' + field.label)
        return params, self.body_edit.toPlainText()

    def _updated_source(self, *, use_content_settings):
        params, body = self._collected()
        if self.plugin_name == 'flowchart' and self._input_value(self.inputs['direction']) != self.initial['direction']:
            body = update_flowchart_direction(body, params.get('direction'))
        updated = update_plugin(self.raw, params, body)
        if use_content_settings and self.content_settings is not None:
            updated = self.content_settings.apply(updated)
        if self.plugin_name == 'loop':
            from core.md_plugins.loop import parse_loop
            parse_loop(plugin_source(updated)['body'], params)
        if self.plugin_name == 'loopref':
            from core.md_plugins.loop_reference import reference_args
            reference_args(params)
            if self.inputs['name'].requires_items() and not params.get('items'):
                raise ValueError(tr('单次工作流需要填写处理列表，每行一项'))
        if self.plugin_name == 'web':
            parse_web(body, params)          # 参数写错不落盘（与 loop 一致）：原因显示在窗口底部
        return updated

    # ---- web 插件：测试请求（按当前输入真发一次，调试通不通 / 解析配置）----

    def _sync_web_protocol(self, *_):
        """地址里写了 https:// / http:// 时「协议」下拉跟着改（插件要求两者一致）；
        没显式选过协议（跟随地址）或下拉里没有的协议不动。"""
        combo, address = self.inputs.get('protocol'), self.inputs.get('address')
        scheme = address_scheme(address.text()) if address is not None else ''
        if (scheme and isinstance(combo, ChoiceBox) and combo.findData(scheme) >= 0
                and combo.currentData() not in (None, scheme)):
            combo.setCurrentIndex(combo.findData(scheme))

    def _test_request(self):
        """「🧪 测试请求」：按当前输入真发一次；在飞时按钮是「⏹ 停止」。"""
        tester = self._tester_page()
        if tester.is_busy():
            tester.stop()
            return
        self.tabs.setCurrentWidget(tester)
        try:
            params, body = self._collected()
            request = parse_web(body, params)
        except ValueError as exc:
            tester.show_error(str(exc))     # 参数写错了：不发请求，把原因摆出来
            return
        tester.start(request)

    def _tester_page(self):
        """测试面板（惰性创建）：建好即作为「测试结果」标签页。"""
        if self._tester is None:
            tester = self._tester = self._tester_factory(self)
            tester.busy_changed.connect(self._test_busy)
            tester.layout().setContentsMargins(12, 12, 12, 12)
            self.tabs.addTab(tester, tr('测试结果'))
        return self._tester

    def _test_busy(self, busy):
        self.test_btn.setText(tr('⏹ 停止') if busy else tr('🧪 测试请求'))

    def done(self, result):
        if self._tester is not None:
            self._tester.shutdown()         # 关对话框时不留还在发的测试请求
        super().done(result)

    def save(self):
        try:
            self.save_callback(self.updated_source())
        except (ValueError, OSError) as exc:
            self.error.setText(str(exc) + '\n输入仍保留在此窗口，可继续编辑或复制。')
            return
        self.accept()
