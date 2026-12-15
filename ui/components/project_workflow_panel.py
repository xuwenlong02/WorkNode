"""Project policy summary and entry into the existing flowchart editor."""
from ui.i18n import tr
from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.qt import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from core.ai_module.project_workflow import DEFAULT_SOURCE, KEY, workflow_source
from core.md_plugins.flowchart_graph import validated_node_order
from core.project.workflow_policy import policy_chart


class ProjectWorkflowPanel(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None, *, canvas_factory=None):
        super().__init__(parent)
        self._canvas_factory = canvas_factory
        self._draft = ''
        layout = QVBoxLayout(self)
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.summary)
        hint = QLabel(tr('可选：需要固定流程时再配置。实线表示顺序，虚线表示返工；不会删除已有笔记。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        actions = QHBoxLayout()
        edit = QPushButton(tr('编辑流程图…'))
        edit.clicked.connect(self._edit_canvas)
        actions.addWidget(edit)
        reset = QPushButton(tr('使用软件开发示例'))
        reset.clicked.connect(lambda: self.set_draft(DEFAULT_SOURCE))
        actions.addWidget(reset)
        clear = QPushButton(tr('不使用固定流程'))
        clear.clicked.connect(lambda: self.set_draft(''))
        actions.addWidget(clear)
        actions.addStretch()
        layout.addLayout(actions)
        layout.addStretch()
        self._show_summary()

    def _show_summary(self):
        if not self._draft.strip():
            self.summary.setText(tr('自由笔记：不规定工作阶段，按自己的方式组织内容和工具。'))
            return
        try:
            chart = policy_chart(self._draft)
            stages = validated_node_order(chart, feedback=True)
        except ValueError as error:
            self.summary.setText(f'{error}。可以选择示例或重新编辑流程。')
            return
        feedback = '；'.join(f'{a} ⇢ {b}' for a, b, kind in chart.edges if kind == '-.->')
        self.summary.setText('常规阶段：' + ' · '.join(n.id for n in stages)
                             + ('\n返工：' + feedback if feedback else ''))

    def set_draft(self, source):
        if source != self._draft:
            self._draft = source
            self._show_summary()
            self.changed.emit()

    def load(self, context):
        self.set_draft(workflow_source(context))

    def collect(self, context):
        source = workflow_source({KEY: self._draft})
        if source:
            context[KEY] = source
        else:
            context.pop(KEY, None)
        return context

    def _edit_canvas(self):
        if not self._draft.strip():
            self.set_draft(DEFAULT_SOURCE)
        try:
            policy_chart(self._draft)
        except ValueError as error:
            self.summary.setText(f'{error}。请先选择一个示例流程。')
            return
        from .flowchart_editor import FlowchartEditorDialog
        dialog = FlowchartEditorDialog(self, raw=self._draft, noun='项目流程', project_policy=True,
                                       canvas_factory=self._canvas_factory)
        try:
            if dialog.exec():
                self.set_draft(dialog.result_fence()[0])
        finally:
            dialog.deleteLater()
