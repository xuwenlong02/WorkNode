"""Local executor for compiled plugin steps; one runner per invocation."""

import json
from functools import partial

from core.md_plugins.node_parameters import script_result, value_text

from PyQt6.QtCore import QObject
from ui.preview_exec import PreviewCommandRunner, _default_spawn


def start_host_job(job, terminal, body, inputs, params):
    options = {}
    if terminal and inputs:
        options['inputs'] = inputs
    if params.get('outputs'):
        options['outputs'] = params['outputs']
    job.start(terminal, body, **options)


class PluginCommand(QObject):
    def __init__(
        self, cwd, result, finished, parent=None, runner_factory=PreviewCommandRunner
    ):
        super().__init__(parent)
        self.cwd, self.runner_factory = cwd, runner_factory
        self.runner = None
        self.result, self.finished = result, finished

    def start(self, terminal, command, *, inputs=None, outputs=()):
        kwargs = {}
        if inputs or outputs:
            env = {'WN_' + key: value_text(value) for key, value in (inputs or {}).items()}
            if any('\0' in value for value in env.values()):
                raise ValueError('脚本输入参数不能包含空字符')
            kwargs['pty_spawn'] = partial(_default_spawn, environment=env)
        self.runner = self.runner_factory(cwd=self.cwd, parent=self, **kwargs)
        self.outputs, self.output = outputs, ''
        if hasattr(self.runner, 'job_output'):
            self.runner.job_output.connect(self._output)
        self.runner.job_finished.connect(self._finished)
        if not self.runner.run(terminal, command):
            raise ValueError("本地命令未能启动")

    def _output(self, job_id, output):
        self.output = output

    def stop(self):
        if self.runner is not None:
            self.runner.stop_current()

    def _finished(self, job_id, code, path):
        # Exit status proves command completion, not a business assertion.
        # Keep the actual log as evidence; never manufacture an AI answer.
        text = f"本地命令退出码：{code}\n日志：{path}"
        error = "" if path else "命令日志未能保存，不能确认完成"
        if code == 0 and path:
            try:
                report, outputs = script_result(self.outputs, self.output)
                text = completion_result(report or text, "本地命令执行完成", "本地命令退出码为 0", path, outputs)
            except ValueError as exc:
                error = str(exc)
        self.result(text)
        self.finished(code, error)
        self.deleteLater()


def completion_result(text, summary, requirement, evidence, outputs=None):
    data = dict(status="completed", summary=summary, remaining=[],
                checks=[dict(requirement=requirement, status="passed", evidence=evidence)])
    if outputs:
        data['outputs'] = outputs
    return text + "\n```loop_result\n" + json.dumps(data, ensure_ascii=False) + "\n```"


class UserNode(QObject):
    """A non-modal checkpoint. Closing or stopping never counts as confirmation."""

    def __init__(self, title, result, finished, parent=None):
        super().__init__(parent)
        from ui.widgets.qt import (QDialog, QVBoxLayout, QPlainTextEdit, QPushButton,
                                   QHBoxLayout, QApplication, QLabel, QWidget)
        from ui.widgets.buttons import set_primary
        from ui.i18n import tr
        self.result, self.finished = result, finished
        self.dialog = QDialog(parent if isinstance(parent, QWidget) else QApplication.activeWindow())
        self.dialog.setWindowTitle(tr('等待用户操作') + ' · ' + title)
        self.dialog.resize(530, 360)
        layout = QVBoxLayout(self.dialog)
        self.instructions = QPlainTextEdit()
        self.instructions.setReadOnly(True)
        layout.addWidget(self.instructions, 2)
        self.notes = QPlainTextEdit()
        layout.addWidget(QLabel(tr('结论报告（可选）')))
        self.notes.setPlaceholderText(tr('记录本次操作的结论，仅供查看'))
        layout.addWidget(self.notes, 1)
        buttons = QHBoxLayout()
        buttons.addStretch()
        cancel = QPushButton(tr('暂停执行'))
        cancel.clicked.connect(self.dialog.reject)
        buttons.addWidget(cancel)
        self.done = done = QPushButton(tr('已完成，继续'))
        set_primary(done)
        done.clicked.connect(self.dialog.accept)
        buttons.addWidget(done)
        layout.addLayout(buttons)
        self.fields = {}
        self.dialog.finished.connect(self._finished)

    def start(self, terminal, command, *, outputs=()):
        self.instructions.setPlainText(command)
        if outputs:
            from ui.widgets.qt import QScrollArea, QFormLayout, QLineEdit, QLabel, QWidget
            from ui.i18n import tr
            pane = QScrollArea()
            pane.setWidgetResizable(True)
            pane.setFrameShape(QScrollArea.Shape.NoFrame)
            content = QWidget()
            form = QFormLayout(content)
            form.setContentsMargins(0, 4, 8, 4)
            for name in outputs:
                edit = QLineEdit()
                edit.setPlaceholderText(tr('必填'))
                edit.textChanged.connect(self._validate)
                self.fields[name] = edit
                form.addRow(name, edit)
            pane.setWidget(content)
            self.dialog.layout().insertWidget(1, QLabel(tr('输出参数')))
            self.dialog.layout().insertWidget(2, pane)
            self.dialog.resize(550, 360 + min(len(outputs) * 44, 240))
            self._validate()
        self.dialog.show()

    def _validate(self):
        self.done.setEnabled(all(field.text().strip() for field in self.fields.values()))

    def stop(self):
        self.dialog.reject()

    def _finished(self, accepted):
        accepted = accepted and self.done.isEnabled()
        if accepted:
            outputs = {key: edit.text() for key, edit in self.fields.items()}
            note = self.notes.toPlainText().strip() or '用户已确认完成'
            self.result(completion_result(note, '用户已确认完成', '用户手动确认', note, outputs))
        self.dialog.deleteLater()
        self.finished(0 if accepted else 1, '' if accepted else '用户未确认，已暂停执行')
        self.deleteLater()
