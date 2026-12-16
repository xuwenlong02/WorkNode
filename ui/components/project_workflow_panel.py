"""Inline project designer using the same offline canvas and source adapter as flowchart."""
from PyQt6.QtCore import Qt, pyqtSignal
from ui.i18n import tr
from ui.widgets.qt import QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from core.ai_module.project_workflow import KEY, workflow_source
from core.md_plugins.flowchart_edit import canvas_document
from core.project.workflow_policy import EMPTY_WORKFLOW, INITIAL_WORKFLOW, current_workflow, update_project_source


def _node_origins(nodes, origins):
    """Trace visual node names back to the last successfully synchronized notebook."""
    if not nodes:
        return origins
    return {data['name']: origins.get(data['source_id'], data['source_id'])
            for node in nodes if (data := node['data']).get('source_id')}


class ProjectWorkflowPanel(QWidget):
    changed = pyqtSignal()
    edit_spec = pyqtSignal(str)

    def __init__(self, parent=None, *, canvas_factory=None):
        super().__init__(parent)
        self._canvas_factory = canvas_factory
        self.canvas = None
        self._creating_canvas = False
        self._draft = ''
        self._base = EMPTY_WORKFLOW
        self._invalid = ''
        self._snapshot = None
        self._origins = {}
        self._revision = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        actions = QHBoxLayout()
        self.summary = QLabel()
        self.summary.setWordWrap(True)
        self.summary.setTextFormat(Qt.TextFormat.PlainText)
        actions.addWidget(self.summary, 1)
        for title, action in [('放大编辑', self._edit_canvas), ('恢复默认流程', lambda: self.set_draft(INITIAL_WORKFLOW)),
                              ('清空流程', lambda: self.set_draft(''))]:
            button = QPushButton(tr(title))
            button.clicked.connect(action)
            actions.addWidget(button)
        layout.addLayout(actions)
        self._show_summary()

    def showEvent(self, event):
        super().showEvent(event)
        if self.canvas is not None:
            if hasattr(self.canvas, '_fit'):
                self.canvas._fit()
            return
        # WebEngine construction may cause Qt to show the parent again before
        # the constructor returns. Only the outermost event may mount a view.
        if self._creating_canvas:
            return
        self._creating_canvas = True
        try:
            factory = self._canvas_factory
            if factory is None:
                from .flowchart_editor import FlowchartCanvas
                factory = FlowchartCanvas
            canvas = factory(self)
            canvas.editor_context = 'project-policy'
            canvas.changed.connect(self._changed)
            canvas.error.connect(self.summary.setText)
            if hasattr(canvas, 'edit_spec'):
                canvas.edit_spec.connect(self.edit_spec)
            self.canvas = canvas
            self.layout().insertWidget(0, canvas, 1)
            self._render()
        finally:
            self._creating_canvas = False

    def _render(self):
        if self.canvas is None:
            return
        from .flowchart_view_state import FlowchartViewState
        self._revision += 1
        try:
            document = canvas_document(self._base, feedback=True)
            document['projectRevision'] = self._revision
            self.canvas.set_document(FlowchartViewState().restore(document))
        except ValueError as error:
            self._invalid = str(error)
            self.summary.setText(self._invalid)

    def _show_summary(self):
        self.summary.setText(self._invalid or (tr('拖动端口连线，虚线仅用于返工。') if self._draft else
                            tr('自由笔记 · 拖入节点开始设计，或恢复默认流程。')))

    def _changed(self, payload):
        if payload.get('projectRevision', self._revision) != self._revision:
            return
        try:
            self._snapshot = payload
            self._draft = update_project_source(self._base, payload)
            self._invalid = ''
        except (TypeError, KeyError, ValueError) as error:
            self._invalid = str(error)
        self._show_summary()
        self.changed.emit()

    def set_draft(self, source, *, origins=None):
        self._origins = origins or {}
        self._draft = source
        self._base = source or EMPTY_WORKFLOW
        self._invalid = ''
        self._snapshot = None
        self._show_summary()
        self._render()
        self.changed.emit()

    def load(self, context):
        self.set_draft(current_workflow(context))

    def collect(self, context):
        if self._invalid:
            raise ValueError(self._invalid)
        source = workflow_source({KEY: self._draft})
        if source:
            context[KEY] = source
        else:
            context.pop(KEY, None)
        return context

    def _draft_origins(self):
        return _node_origins((self._snapshot or {}).get('nodes'), self._origins)

    def renames(self):
        return {old: name for name, old in self._draft_origins().items() if name != old}

    def mark_synced(self):
        self._origins = {}
        nodes = (self._snapshot or {}).get('nodes', [])
        if any(n['data'].get('source_id') != n['data']['name'] for n in nodes):
            # Rebase new and renamed nodes before another edit in the same dialog.
            self._base = self._draft or EMPTY_WORKFLOW
            self._snapshot = None
            self._render()

    def save_layout(self):
        if self._snapshot and self._draft:
            from .flowchart_view_state import FlowchartViewState
            FlowchartViewState().save(self._draft, self._snapshot, feedback=True)

    def _edit_canvas(self):
        if self._invalid:
            self.summary.setText(self._invalid)
            return
        from .flowchart_editor import FlowchartEditorDialog
        self.save_layout()
        dialog = FlowchartEditorDialog(self, raw=self._draft or EMPTY_WORKFLOW, noun='项目流程',
                                       project_policy=True, canvas_factory=self._canvas_factory)
        try:
            if dialog.exec():
                origins = _node_origins(dialog.saved_nodes(), self._draft_origins())
                self.set_draft(dialog.result_fence()[0], origins=origins)
        finally:
            dialog.deleteLater()
