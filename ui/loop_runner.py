"""Concurrent items, sequential steps within each item; all callbacks run on Qt's thread."""
from PyQt6.QtCore import QObject, QTimer
from datetime import datetime
import time
from ui.node_scheduling import wait_expired, watch_deadline
from core.md_plugins.loop import substitute
from core.md_plugins.node_parameters import accepted_node_result, checked_outputs, input_text, output_instruction, resolve_inputs
from core.md_plugins.loop_completion import INSTRUCTION, parse_completion, task_conclusion


class LoopRunner(QObject):
    def __init__(self, spec, steps, *, launch, changed, finished, cancel, parent=None, rows=None,
                 resources=None, pool=None, parameters=None, executors=None):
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
        self.resources = resources or {}
        self.parameters = parameters or {}
        self.executors = executors or {}
        if self.resources and pool is None:
            from core.execution.resources import resource_pool
            pool = resource_pool()
        self.pool = pool
        self._pump_queued = False
        self._resource_retry = False
        self._wait_since, self._draining = {}, {}
        for row in self.rows:
            row.pop('resource_wait', None)
        self.busy = set()
        self._ended = False

    def start(self):
        if self.started:
            return
        self.started = self.active = True
        self.changed()
        self.schedule_pump()

    def schedule_pump(self):
        """Coalesce completions and concurrency changes into one Qt event."""
        if self.active and not self._pump_queued:
            self._pump_queued = True
            QTimer.singleShot(0, self._pump)

    def _pump(self):
        self._pump_queued = False
        if not self.active:
            return
        blocked = {}
        changed = False
        # Continue an item's next step in its reserved slot before filling free slots.
        order = sorted(range(len(self.rows)), key=lambda n: (n not in self.busy, self.rows[n].get('queue_order', n)))
        for i in order:
            if not self.active:
                return
            row = self.rows[i]
            if i in self.busy:
                if row.get('in_flight'):
                    continue
            else:
                if len(self.busy) >= self.spec.concurrency:
                    break
                if row['status'] != 'pending' or i in self._draining:
                    continue
                row['status'] = 'running'
                self.busy.add(i)
            if self._step(i, blocked):
                changed = True
        if changed:
            self.changed()
        if not self.active:
            return
        if not self.busy and not self._draining and all(row['status'] != 'pending' for row in self.rows):
            self.active = False
            self._finish()
        elif blocked and not self._resource_retry:
            self._resource_retry = True
            def retry():
                self._resource_retry = False
                self.schedule_pump()
            QTimer.singleShot(250, retry)

    def enqueue_restart(self, index):
        """Requeue a row in this run; never start another run or exceed its limit."""
        if type(index) is not int or not 0 <= index < len(self.rows):
            raise ValueError('任务列表已变化，请刷新后重试')
        if not self.active:
            raise ValueError('循环已结束，请重新载入运行记录')
        row = self.rows[index]
        if row.get('restart_requested') or (row['status'] == 'pending' and row.get('explicit_restart')):
            return '已在重跑队列中'
        if index in self.busy:
            # Finish the in-flight step before reusing its session. Coalesce clicks.
            row['restart_requested'] = True
            self.changed()
            return '已加入重跑队列，当前步骤结束后从头执行'
        self._reset_for_restart(index)
        self.changed()
        self.schedule_pump()
        return '已加入重跑队列，按循环并发配置执行'

    def _reset_for_restart(self, index):
        row = self.rows[index]
        self._wait_since.pop(index, None)
        row.pop('resource_wait', None)
        row.setdefault('superseded_results', []).extend(row.get('results', []))
        orders = [r.get('queue_order', n) for n, r in enumerate(self.rows)]
        order = min(orders) - 1 if self.spec.container == 'stack' else max(orders) + 1
        row.update(status='pending', step=0, results=[], node_overrides={}, error='', run_id='',
                   in_flight=False, recheck=True, explicit_restart=True, restart_requested=False,
                   generation=row.get('generation', 0) + 1, queue_order=order)
        row.pop('last_attempt', None)
        self.busy.discard(index)

    def _step(self, i, blocked):
        """Return true for state changes that can share the pass's final checkpoint."""
        row = self.rows[i]
        if not self.active or row['status'] != 'running':
            return
        if row.get('restart_requested') and not row.get('in_flight'):
            self._reset_for_restart(i)
            self.schedule_pump()
            return True
        from core.md_plugins.loop_state import advance_manual_nodes
        advance_manual_nodes(row, self.steps)
        if row['step'] == len(self.steps):
            row['status'] = 'ai_done'
            row['last_completed_at'] = datetime.now().astimezone().isoformat(timespec='seconds')
            self.busy.discard(i)
            return True
        manual = row.get('node_overrides', {}).get(self.steps[row['step']][0], {})
        if manual.get('status') in ('in_progress', 'blocked'):
            row.update(status='cancelled', in_flight=False, error='节点由人工处理或已阻塞，请修改状态后再继续')
            self.busy.discard(i)
            return True
        if manual.get('execution_state') in ('failed', 'interrupted'):
            row['recheck'] = True
        node = self.steps[row['step']][0]
        requests = self.resources.get(node, [])
        lease = None
        if requests:
            requests = [dict(request, name=substitute(request['name'], row['item'], row['index'], len(self.rows)))
                        for request in requests]
            # Only names vary within a node. Share denials for this pass, never grants.
            key = node, tuple(request['name'] for request in requests)
            waiting = blocked.get(key)
            if waiting is None:
                try:
                    lease, waiting = self.pool.try_acquire(requests, f'{self.spec.name} / {row["item"]} / {node}')
                except (OSError, ValueError) as exc:
                    row.pop('resource_wait', None)
                    row.update(status='failed', error='资源配置或调度失败：' + str(exc))
                    self.busy.discard(i)
                    return True
                if waiting:
                    blocked[key] = waiting
            if waiting:
                since = self._wait_since.setdefault(i, time.monotonic())
                expired = wait_expired(requests, since)
                message = '等待资源超时：' + waiting if expired else waiting
                notify = row.get('resource_wait') != message
                row.update(status='cancelled' if expired else 'pending', in_flight=False, recheck=False)
                row['resource_wait'] = '' if expired else message
                if expired:
                    row['error'] = message
                self.busy.discard(i)
                return notify
        self._wait_since.pop(i, None)
        row.pop('resource_wait', None)
        self._launch_step(i, lease)

    def _prepare(self, row, node, body, params):
        def expand(text):
            return substitute(text, row['item'], row['index'], len(self.rows))

        sources = {item['source'] for item in params.get('inputs', ()) if 'source' in item}
        values = {}
        if sources:
            for result in row['results']:
                source = result['node']
                if source in sources:
                    try:
                        receipt = parse_completion(result['result'])
                        values[source] = checked_outputs(self.parameters[source]['outputs'], receipt)
                    except ValueError as exc:
                        raise ValueError(f'请重新执行「{source}」以获取有效输出：{exc}') from exc
        inputs = resolve_inputs(params, values, expand)
        body = expand(body)
        executor = self.executors.get(node, {})
        if executor.get('kind') == 'local':
            return body, inputs
        body = input_text(body, inputs)
        if executor.get('kind') == 'user':
            return body, inputs
        # Preserve prose context in legacy loops. Parameterized flows bind only named data.
        history = [] if self.parameters else row['results']
        previous = task_conclusion(history[-1]['result'])[-4000:] if history else ''
        earlier = '\n'.join(task_conclusion(r['result'])[:500] for r in history[:-1])[:3000]
        from core.md_plugins.prompt_context import task_prose
        instruction = task_prose(self.spec.prompt)
        if self.spec.executor == "skill":
            instruction += f"\n按技能「{self.spec.target}」执行；先按需读取该技能的完整说明。"
        if self.spec.executor == 'flowchart' and '```' not in self.spec.execution:
            instruction += '\n' + self.spec.execution
        prompt = (f'处理对象：{row["item"]}\n\n'
                  + substitute(instruction, row['item'], row['index'], len(self.rows))
                  + '\n\n任务要求：\n'
                  + body
                  + (f'\n\n已有工作结论摘要：\n{earlier}' if earlier else '')
                  + (f'\n\n最近工作结论（必要时核对）：\n{previous}' if previous else '')
                  + '\n\n完成后先直接回答本项任务的问题，给出具体判断、原因或改完后的实际行为；'
                    '多个问题逐项回答。只补充支持结论的文件位置和实际验证结果，不复述执行过程；'
                    '未解决的问题及缺少的证据明确注明。')
        prompt += '\n\n' + INSTRUCTION + output_instruction(params.get('outputs'))
        if row.get('recheck'):
            prompt += '\n\n此前工作未确认完成，可能已修改文件或产生外部操作。先核对 Git 差异、已有产物和执行记录，再补完并验证当前任务要求。已完成且合规的外部操作只需验证，避免重复提交、发布或覆盖。'
        return prompt, inputs

    def _launch_step(self, i, lease):
        row = self.rows[i]
        row['in_flight'] = True
        row['generation'] += 1
        generation = row['generation']
        node, body = self.steps[row['step']]
        params = self.parameters.get(node, {})
        result = []
        def valid():
            return self.active and row['status'] == 'running' and row['generation'] == generation
        def received(text):
            if valid() and text and str(text).strip():
                result[:] = [str(text)]
        def completed(code, error=''):
            if lease is not None:
                self.pool.release(lease)
            if self._draining.get(i) == generation:
                self._draining.pop(i, None)
                row['in_flight'] = False
                self.changed()
                self.schedule_pump()
            if not valid():
                return
            if row.get('restart_requested'):
                if result:
                    row.setdefault('superseded_results', []).append(dict(node=node, result=result[0]))
                self._reset_for_restart(i)
                self.changed()
                self.schedule_pump()
                return
            # Invalidate duplicated/late callbacks before scheduling another node.
            row['generation'] += 1
            row['run_id'] = ''
            row['in_flight'] = False
            acceptance = None
            if code == 0 and not error and result:
                try:
                    acceptance = parse_completion(result[0])
                    report, outputs = accepted_node_result(result[0], 'loop_result', acceptance, params.get('outputs'))
                    acceptance.pop('outputs', None)
                except ValueError as exc:
                    error = str(exc)
            if result:
                row['last_attempt'] = dict(node=node, result=result[0], error=str(error or ''))
            if code != 0 or error or not result:
                row.update(status='failed', recheck=True, error=str(error or ('没有收到完成结论' if not result else f'退出码 {code}')))
                self.busy.discard(i)
            else:
                row.get('node_overrides', {}).pop(node, None)
                row['results'].append(dict(node=node, result=result[0], acceptance=acceptance,
                                           inputs=inputs, outputs=outputs, report=report))
                row['step'] += 1
                row['recheck'] = False
                if row['step'] == len(self.steps):
                    row['status'] = 'ai_done'
                    row['last_completed_at'] = datetime.now().astimezone().isoformat(timespec='seconds')
                    self.busy.discard(i)
            self.changed()
            self.schedule_pump()
        try:
            self.changed()
            if not valid():
                if lease is not None:
                    self.pool.release(lease)
                return
            prompt, inputs = self._prepare(row, node, body, params)
            local = self.executors.get(node, {}).get('kind') == 'local'
            options = {'inputs': inputs} if local and inputs else {}
            run_id = self.launch(row, node, prompt, received, completed, **options)
            if valid():
                row['run_id'] = run_id or ''
                def expired():
                    row.update(status='failed', recheck=True, error='资源最长占用时长或可用时段已结束，正在停止节点')
                    row['generation'] += 1
                    self._draining[i] = generation
                    self.busy.discard(i)
                    try:
                        self.cancel(row['run_id'])
                    except Exception as exc:
                        row['error'] += '；停止失败：' + str(exc)
                    self.changed()
                    self.schedule_pump()
                watch_deadline(self.pool, lease, valid, expired)
        except Exception as exc:
            completed(1, str(exc))

    def stop(self, reason='用户已停止'):
        if not self.active:
            return
        self.active = False  # Before cancel; code=0 from cancellation cannot count as success.
        for row in self.rows:
            row['restart_requested'] = False
            row.pop('resource_wait', None)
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
