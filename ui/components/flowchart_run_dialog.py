"""A read-only canvas for one invocation, using the host's existing run controls."""
from ui.i18n import tr
from PyQt6.QtCore import QTimer
from ui.widgets.qt import QHBoxLayout, QLabel, QPushButton

from core.ai_module.flow_run_store import read_node_conclusion, run_folder
from core.md_plugins.flow_outputs import displayed_outputs, runtime_fields
from core.md_plugins.flowchart_ai import _find_fences, apply_flow_state, find_flow_state, parse_flowchart_fences
from core.md_plugins.flowchart_edit import canvas_document
from core.project.predefined_tasks import project_definition_document
from .flowchart_editor import FlowchartEditorDialog


def invocation_document(local_text, document_text, project_dir, name, task='', site='', include_project=True):
    document = project_definition_document(document_text, project_dir) if include_project else document_text
    matches = [(a, b) for a, b, n, _ in _find_fences(document) if n == name]
    if len(matches) != 1:
        raise ValueError('流程定义需唯一匹配：' + name)
    start, end = matches[0]
    raw = ''.join(document.splitlines(keepends=True)[start:end+1]).rstrip('\r\n')
    chart = apply_flow_state(parse_flowchart_fences(raw)[0], find_flow_state(local_text, name, task, exact=True))
    payload = canvas_document(raw)
    values = (displayed_outputs(run_folder(project_dir, name, task, site), chart)
              if project_dir and chart.has_parameters else {})
    for node in payload['nodes']:
        data = node['data']
        task_node = chart.node(data['name'])
        data['status'] = task_node.status
        report = read_node_conclusion(project_dir, name, task, data['name'], site) if project_dir else ''
        data.update(runtime_fields(task_node, values, report))
    return raw, payload


class FlowchartRunDialog(FlowchartEditorDialog):
    def __init__(self, parent, *, provider, project_dir, name, task='', site='', run=None, stop=None,
                 include_project=True, failures=None):
        self._provider = provider
        self._identity = dict(project_dir=project_dir, name=name, task=task, site=site, include_project=include_project)
        self._failures_provider, self._failures = failures, {}
        local, document = provider()
        raw, payload = invocation_document(local, document, **self._identity)
        from .flowchart_view_state import FlowchartViewState
        payload = FlowchartViewState().restore(payload)
        super().__init__(parent, raw=raw, readonly=True)
        self.canvas.editor_context = 'run'
        self._last_payload = payload
        self.canvas.set_document(payload, True)
        actions = QHBoxLayout()
        actions.addWidget(QLabel('当前引用：' + (task or site or name)))
        actions.addStretch()
        def prepare_run(restart):
            self.accept()
            # Let the modal viewer release its parent before opening the existing
            # AI configuration popup. The host remains the sole execution owner.
            QTimer.singleShot(0, lambda: run(restart))
        for label, callback in (('继续执行', (lambda: prepare_run(False)) if run else None),
                                ('重新执行全部', (lambda: prepare_run(True)) if run else None), ('停止', stop)):
            if callback:
                button = QPushButton(label)
                button.clicked.connect(callback)
                actions.addWidget(button)
        self.layout().insertLayout(0, actions)
        self.message.setText(tr('只读运行视图 · AI完成与人工验收完成分别展示；详细分析和文件差异保留在原界面。'))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(1000)
        self.finished.connect(self.timer.stop)

    def refresh(self):
        try:
            local, document = self._provider()
            raw, payload = invocation_document(local, document, **self._identity)
            if self._failures_provider:
                self._failures.update(self._failures_provider())
            for node in payload['nodes']:
                node['data']['runtime_error'] = self._failures.get(node['data']['name'], '')
            if raw != self._base:
                self.timer.stop()
                self._error('流程定义已变化，请重新打开运行视图')
                return
            if payload != self._last_payload:
                self._last_payload = payload
                self.canvas.update_runtime(payload)
        except (ValueError, OSError) as exc:
            self.timer.stop()
            self._error(str(exc))
