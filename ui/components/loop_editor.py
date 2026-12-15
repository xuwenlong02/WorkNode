"""Loop configuration beside the shared per-item workflow canvas."""
from ui.i18n import tr
from PyQt6.QtCore import Qt
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.line_items_editor import LineItemsEditor
from ui.widgets.scroll_wrap import wrap_scroll
from ui.widgets.qt import QLabel, QLineEdit, QPlainTextEdit, QSplitter, QVBoxLayout, QWidget

from core.md_plugins import loop_edit
from core.md_plugins.editing import plugin_source
from core.md_plugins.loop import parse_loop
from core.md_plugins.params import parse_info_rest
from .flowchart_editor import VisualPluginEditorDialog


def loop_is_running(parent, raw):
    match = plugin_source(raw)
    params, _ = parse_info_rest(match['args'])
    spec = parse_loop(match['body'], params)
    while parent is not None:
        controller = getattr(parent, '__dict__', {}).get('_loops')
        if controller and any(entry['runner'].active and entry['runner'].spec.key == spec.key
                              for entry in controller.runs.values()):
            return True
        parent = parent.parentWidget() if hasattr(parent, 'parentWidget') else None
    return False


class LoopEditorDialog(VisualPluginEditorDialog):
    def __init__(self, parent=None, *, raw='', save_callback=None, canvas_factory=None, readonly=False,
                 initial_source='', noun='循环'):
        running = bool(raw) and loop_is_running(parent, raw)
        super().__init__(parent, adapter=loop_edit, raw=raw, save_callback=save_callback,
                         canvas_factory=canvas_factory, readonly=readonly, running=running,
                         initial_source=initial_source, noun=noun)
        self.resize(1240, 800)
        # Keep one canvas and one source transaction; the loop panel only edits
        # the outer configuration and does not own another draft or runner.
        self.tabs.blockSignals(True)
        self.tabs.removeTab(0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        panel = QWidget()
        form = QVBoxLayout(panel)
        form.setContentsMargins(12, 12, 12, 12)
        form.setSpacing(8)
        self.name = QLineEdit()
        self.container = ChoiceBox()
        for label, value in (('队列 · 先进先出', 'queue'), ('栈 · 后进先出', 'stack'), ('列表 · 按序遍历', 'list')):
            self.container.addItem(tr(label), value)
        self.concurrency = QLineEdit()
        self.concurrency.setPlaceholderText(tr('正整数，默认 1'))
        self.items = LineItemsEditor(placeholder=tr('每行一个路径、名称或 URL'))
        self.prompt = QPlainTextEdit()
        self.prompt.setMinimumHeight(88)
        for title, control in (('循环名称', self.name), ('容器类型', self.container), ('并发数', self.concurrency),
                               ('容器元素', self.items), ('每项的目标 / 约束', self.prompt)):
            label = QLabel(tr(title))
            label.setBuddy(control)
            form.addWidget(label)
            form.addWidget(control, 2 if control is self.items else 1 if control is self.prompt else 0)
        hint = QLabel(tr('右侧画布定义每个元素执行的步骤。\n支持 {{item}}、{{index}}、{{total}}；并发数作用于元素，同一元素内按依赖顺序执行。'))
        hint.setWordWrap(True)
        hint.setTextFormat(Qt.TextFormat.PlainText)
        form.addWidget(hint)
        self.routing = QLabel()
        self.routing.setWordWrap(True)
        self.routing.setTextFormat(Qt.TextFormat.PlainText)
        form.addWidget(self.routing)
        scroll = wrap_scroll(panel)
        scroll.setMinimumWidth(290)
        scroll.setMaximumWidth(440)
        splitter.addWidget(scroll)
        splitter.addWidget(self.canvas)
        splitter.setSizes([330, 870])
        splitter.setStretchFactor(1, 1)
        self.tabs.insertTab(0, splitter, tr('循环编排'))
        self.tabs.setCurrentIndex(0)
        self.canvas.show()  # removeTab hides it; reparenting alone does not reveal it.
        self._load_configuration(self._base)
        self.tabs.blockSignals(False)
        if not running and not readonly:
            self.message.setText(tr('左侧配置循环，右侧拖动节点、调整接线；原执行区的任务列表、命令和流程引用保留在节点正文中。'))
        for control in (self.name, self.container, self.concurrency, self.items, self.prompt):
            control.setEnabled(not self._readonly)

    def _load_configuration(self, raw):
        values = loop_edit.configuration(raw)
        self.name.setText(values['name'])
        self.container.setCurrentIndex(self.container.findData(values['container']))
        self.concurrency.setText(values['concurrency'])
        self.items.setPlainText(values['items'])
        self.prompt.setPlainText(values['prompt'])
        match = plugin_source(raw)
        params, _ = parse_info_rest(match['args'])
        spec = parse_loop(match['body'], params)
        self.routing.setText(tr('所有节点沿用技能：') + spec.target if spec.executor == 'skill' else
                             (tr('沿用流程引用：') + spec.target if spec.executor == 'flowchart' and spec.target else ''))

    def _update_source(self, raw, payload):
        updated = super()._update_source(raw, payload)
        return loop_edit.update_configuration(updated, dict(
            name=self.name.text(), container=self.container.currentData(), concurrency=self.concurrency.text(),
            items=self.items.toPlainText(), prompt=self.prompt.toPlainText()))

    def _load_source(self, raw):
        super()._load_source(raw)
        self._load_configuration(raw)
