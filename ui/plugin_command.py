"""Local executor for compiled plugin steps; one runner per invocation."""

import json

from PyQt6.QtCore import QObject
from ui.preview_exec import PreviewCommandRunner


class PluginCommand(QObject):
    def __init__(
        self, cwd, result, finished, parent=None, runner_factory=PreviewCommandRunner
    ):
        super().__init__(parent)
        self.runner = runner_factory(cwd=cwd, parent=self)
        self.result, self.finished = result, finished
        self.runner.job_finished.connect(self._finished)

    def start(self, terminal, command):
        if not self.runner.run(terminal, command):
            raise ValueError("本地命令未能启动")

    def stop(self):
        self.runner.stop_current()

    def _finished(self, job_id, code, path):
        # Exit status proves command completion, not a business assertion.
        # Keep the actual log as evidence; never manufacture an AI answer.
        text = f"本地命令退出码：{code}\n日志：{path}"
        if code == 0 and path:
            data = dict(
                status="completed",
                summary="本地命令执行完成",
                remaining=[],
                checks=[
                    dict(
                        requirement="本地命令退出码为 0", status="passed", evidence=path
                    )
                ],
            )
            text += (
                "\n```loop_result\n" + json.dumps(data, ensure_ascii=False) + "\n```"
            )
        self.result(text)
        self.finished(code, "" if path else "命令日志未能保存，不能确认完成")
        self.deleteLater()
