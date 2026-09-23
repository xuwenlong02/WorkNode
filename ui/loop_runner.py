"""Concurrent items, sequential steps within each item; all callbacks run on Qt's thread."""
from PyQt6.QtCore import QObject, QTimer
from core.md_plugins.loop import substitute
from core.md_plugins.loop_completion import INSTRUCTION, parse_completion, task_conclusion


class LoopRunner(QObject):
    def __init__(self, spec, steps, *, launch, changed, finished, cancel, parent=None, rows=None):
        super().__init__(parent)
        self.spec, self.steps = spec, tuple(steps)
        self.launch, self.changed, self.finished, self.cancel = launch, changed, finished, cancel
        self.active = False
        self.started = False
        self.rows = [dict(item=value, index=i + 1, status='pending', step=0,
                          session_id='', run_id='', results=[], error='', generation=0, in_flight=False, recheck=False)
                     for i, value in enumerate(spec.ordered_items)]
        if rows is not None:
            self.rows = rows
        self.busy = set()
        self._ended = False

    def start(self):
        if self.started:
            return
        self.started = self.active = True
        self.changed()
        QTimer.singleShot(0, self._pump)

    def _pump(self):
        if not self.active:
            return
        for i, row in enumerate(self.rows):
            if len(self.busy) >= self.spec.concurrency:
                break
            if row['status'] == 'pending':
                row['status'] = 'running'
                self.busy.add(i)
                self._step(i)
        if not self.busy and all(row['status'] != 'pending' for row in self.rows):
            self.active = False
            self._finish()

    def _step(self, i):
        row = self.rows[i]
        if not self.active or row['status'] != 'running':
            return
        from core.md_plugins.loop_state import advance_manual_nodes
        advance_manual_nodes(row, self.steps)
        if row['step'] == len(self.steps):
            row['status'] = 'ai_done'
            self.busy.discard(i)
            self.changed()
            QTimer.singleShot(0, self._pump)
            return
        manual = row.get('node_overrides', {}).get(self.steps[row['step']][0], {})
        if manual.get('status') in ('in_progress', 'blocked'):
            row.update(status='cancelled', in_flight=False, error='节点由人工处理或已阻塞，请修改状态后再继续')
            self.busy.discard(i)
            self.changed()
            QTimer.singleShot(0, self._pump)
            return
        row['in_flight'] = True
        row['generation'] += 1
        generation = row['generation']
        node, body = self.steps[row['step']]
        previous = task_conclusion(row['results'][-1]['result'])[-4000:] if row['results'] else ''
        earlier = '\n'.join(task_conclusion(r['result'])[:500] for r in row['results'][:-1])[:3000]
        instruction = self.spec.prompt
        if self.spec.executor == "skill":
            instruction += f"\n按技能「{self.spec.target}」执行；先按需读取该技能的完整说明。"
        if self.spec.executor == 'flowchart' and '```' not in self.spec.execution:
            instruction += '\n' + self.spec.execution
        prompt = (f'处理对象：{row["item"]}\n\n'
                  + substitute(instruction, row['item'], row['index'], len(self.rows))
                  + '\n\n任务要求：\n'
                  + substitute(body, row['item'], row['index'], len(self.rows))
                  + (f'\n\n已有工作结论摘要：\n{earlier}' if earlier else '')
                  + (f'\n\n最近工作结论（必要时核对）：\n{previous}' if previous else '')
                  + '\n\n完成后给出本项结论、修改文件与实际验证结果；未验证的明确注明。')
        prompt += '\n\n' + INSTRUCTION
        if row.get('recheck'):
            prompt += '\n\n此前工作未确认完成，可能已修改文件或产生外部操作。先核对 Git 差异、已有产物和执行记录，再补完并验证当前任务要求。已完成且合规的外部操作只需验证，避免重复提交、发布或覆盖。'
        result = []
        def valid():
            return self.active and row['status'] == 'running' and row['generation'] == generation
        def received(text):
            if valid() and text and str(text).strip():
                result[:] = [str(text)]
        def completed(code, error=''):
            if not valid():
                return
            # Invalidate duplicated/late callbacks before scheduling another node.
            row['generation'] += 1
            row['run_id'] = ''
            row['in_flight'] = False
            acceptance = None
            if code == 0 and not error and result:
                try:
                    acceptance = parse_completion(result[0])
                except ValueError as exc:
                    error = str(exc)
            if result:
                row['last_attempt'] = dict(node=node, result=result[0], error=str(error or ''))
            if code != 0 or error or not result:
                row.update(status='failed', recheck=True, error=str(error or ('没有收到完成结论' if not result else f'退出码 {code}')))
                self.busy.discard(i)
            else:
                row.get('node_overrides', {}).pop(node, None)
                row['results'].append(dict(node=node, result=result[0], acceptance=acceptance))
                row['step'] += 1
                row['recheck'] = False
                if row['step'] == len(self.steps):
                    row['status'] = 'ai_done'
                    self.busy.discard(i)
                else:
                    QTimer.singleShot(0, lambda: self._step(i))
            self.changed()
            QTimer.singleShot(0, self._pump)
        try:
            self.changed()
            if not valid():
                return
            run_id = self.launch(row, node, prompt, received, completed)
            if valid():
                row['run_id'] = run_id or ''
        except Exception as exc:
            completed(1, str(exc))

    def stop(self, reason='用户已停止'):
        if not self.active:
            return
        self.active = False  # Before cancel; code=0 from cancellation cannot count as success.
        for row in self.rows:
            if row['status'] in ('pending', 'running'):
                row['recheck'] = bool(row.get('recheck') or row.get('in_flight'))
                row['in_flight'] = False
                row['status'], row['error'] = 'cancelled', reason
                if row['run_id']:
                    self.cancel(row['run_id'])
        self.busy.clear()
        self.changed()
        self._finish()

    def _finish(self):
        if not self._ended:
            self._ended = True
            self.changed()
            self.finished()
