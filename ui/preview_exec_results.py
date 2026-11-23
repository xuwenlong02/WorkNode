"""Execution result state independent of a preview's replaceable web page."""
from dataclasses import dataclass, field
import os
import traceback
import uuid

from ui.preview_exec import _STOPPED_EXIT


def _command_key(command):
    return command.replace('\r\n', '\n').rstrip()


def fence_keys(blocks):
    """Use command identity and duplicate occurrence, not a shifting DOM index."""
    counts, keys = {}, []
    for block in blocks:
        command = (block['terminal'], _command_key(block['code']))
        occurrence = counts.get(command, 0)
        counts[command] = occurrence + 1
        keys.append((*command, occurrence))
    return keys


@dataclass
class ExecutionResult:
    scope: tuple
    anchor: tuple | None
    slot: tuple
    result_id: str = field(default_factory=lambda: 'result-' + uuid.uuid4().hex)
    job_id: str = ''
    state: str = 'exec-running'
    status: str = '⏳ 运行中…'
    output: str = ''
    path: str = ''
    callbacks: list = field(default_factory=list)


class PreviewExecutionResults:
    """Tagged lessons share a display slot; each live job keeps its own state."""

    def __init__(self, runner, changed, removed):
        self.runner, self.changed, self.removed = runner, changed, removed
        self.results, self.jobs = {}, {}

    def run(self, scope, blocks, terminal, command, source_index=None, on_finished=None):
        anchors = fence_keys(blocks)
        if source_index is not None and not 0 <= source_index < len(anchors):
            return False
        anchor = anchors[source_index] if source_index is not None else None
        block = blocks[source_index] if source_index is not None else {}
        shared = bool(block.get('lesson_owner') and block.get('tag'))
        if shared:
            key = ('lesson-tags',)
        elif anchor is not None:
            key = ('fence', anchor)
        else:
            key = ('command', terminal, _command_key(command))
        slot = (scope, key)
        previous = result = self.results.get(slot)
        if shared and (result is None or result.anchor != anchor):
            result = next((job for job in self.jobs.values()
                           if job.slot == slot and job.anchor == anchor), None)
        if result is None or not result.job_id:
            job_id = self.runner.run(terminal, command)
            if not job_id:
                return False
            result = ExecutionResult(scope, anchor, slot)
            if previous is not None:
                result.result_id = previous.result_id
            result.job_id = job_id
            result.status = '⏳ 运行中…' if self.runner.current_job_id() == job_id else '⏳ 排队中…'
            self.jobs[job_id] = result
        self.results[slot] = result
        if on_finished is not None:
            result.callbacks.append(on_finished)
        self._publish(result)
        return True

    def _publish(self, result):
        if self.results.get(result.slot) is result:
            self.changed(result)

    def output(self, job_id, snapshot):
        result = self.jobs.get(job_id)
        if result is not None:
            result.output = snapshot
            result.status = '⏳ 运行中…'
            self._publish(result)

    def finish(self, job_id, code, path):
        result = self.jobs.pop(job_id, None)
        if result is None:
            return
        result.job_id = ''
        result.path = path
        if code == _STOPPED_EXIT:
            result.state, result.status = 'exec-stopped', '⏹ 已停止'
        elif code == 0:
            result.state, result.status = 'exec-ok', '✅ exit 0'
        else:
            result.state, result.status = 'exec-err', f'❌ exit {code}'
        callbacks, result.callbacks = result.callbacks, []
        self._publish(result)
        for callback in callbacks:
            try:
                callback(code, path)
            except Exception:
                traceback.print_exc()

    def payload(self, result, scope, blocks):
        return self._payload(result, scope, {key: index for index, key in enumerate(fence_keys(blocks))})

    @staticmethod
    def _payload(result, scope, positions):
        if result.scope != scope:
            return None
        index = None
        if result.anchor is not None:
            if result.anchor not in positions:
                return None  # A removed/edited fence must not attach to another command.
            index = positions[result.anchor]
        return [result.result_id, result.state, result.status, result.output,
                '📄 ' + os.path.basename(result.path) if result.path else '', index, result.job_id]

    def replay(self, scope, blocks):
        positions = {key: index for index, key in enumerate(fence_keys(blocks))}
        return [payload for result in self.results.values()
                if (payload := self._payload(result, scope, positions)) is not None]

    def delete(self, result_id, scope):
        for slot, result in list(self.results.items()):
            if result.result_id == result_id and result.scope == scope and not result.job_id:
                del self.results[slot]
                self.removed(result_id)
                return True
        return False
