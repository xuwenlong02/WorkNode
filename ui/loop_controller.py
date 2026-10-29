"""StartWork adapter for loop fences: isolated sessions, progress and durable results."""
from datetime import datetime
from copy import deepcopy
import json
from pathlib import Path
import threading
from uuid import uuid4
from core.analysis_owner import owner_key

from PyQt6.QtCore import QObject, QTimer, pyqtSlot
from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QPushButton,
                            QTableWidget, QTableWidgetItem, QPlainTextEdit, QTextBrowser, QMessageBox, QComboBox)

from core.md_plugins.loop import find_loops, loop_for_key, execution_plan
from core.project.predefined_tasks import project_definition_document
from core.ai_module.options_builder import check_input_length
from ui.loop_runner import LoopRunner
from ui.plugin_ai_request import request_plugin_ai, loop_request_identity
from core.md_plugins.loop_state import plan_fingerprint, restore_rows, node_states, require_verified_prefix, rewind_repository, history_paths, completed_count, row_status_label
from core.md_plugins.loop_results import render_conclusions

LABELS = {'pending': '等待', 'running': '执行中', 'ai_done': '已完成', 'failed': '失败', 'cancelled': '已停止'}


class LoopController(QObject):
    def __init__(self, panel):
        super().__init__(panel)
        self.panel = panel
        self.runs = {}
        self.dialogs = []

    @property
    def active(self):
        return any(entry['runner'].active for entry in self.runs.values())

    def stop_all(self, reason='用户已停止'):
        for entry in list(self.runs.values()):
            entry['runner'].stop(reason)

    @pyqtSlot(str, str)
    def action(self, key, action, resume_path=None, *, execution=None):
        from core.ai_module.logger import logger
        if action == 'refresh':
            return self._action(key, action, resume_path)
        try:
            logger.info('Loop action received: key=%s action=%s', key, action)
            self.feedback(key, '宿主已收到请求，正在校验循环定义…')
            self._action(key, action, resume_path, execution=execution)
        except Exception as exc:
            logger.exception('Loop action failed: key=%s action=%s', key, action)
            self.feedback(key, f'循环启动失败：{type(exc).__name__}: {exc}')
            QMessageBox.warning(self.panel, '无法执行循环', f'{type(exc).__name__}: {exc}')

    def feedback(self, key, text):
        preview = getattr(self.panel.editor, 'detail_preview', None)
        if preview:
            preview.web.page().runJavaScript('wbLoopFeedback(' + json.dumps(key) + ',' + json.dumps(text) + ')')

    def _execution_settings(self, root, execution):
        text, permission, options = execution or ('', 'acceptEdits', {})
        from core.ai_module import ai_config
        self.panel._ai_cfg = ai_config.load_config(str(root))
        system = self.panel._build_system_prompt({}, use_task=False, use_task_list=False, run_options=options)
        system += '\n仅处理本次指定的仓库；执行命令前核对实际工作目录与目标仓库路径。'
        return dict(user_input=text, permission=permission, options=deepcopy(options), system=system)

    def _action(self, key, action, resume_path=None, *, execution=None):
        panel = self.panel
        if not panel._project:
            if action == 'refresh':
                return
            raise ValueError('当前未绑定项目，请先选择项目再执行循环')
        root = Path(panel._project.local_path).resolve()
        if len(key) != 24 or any(c not in '0123456789abcdef' for c in key):
            if action == 'refresh':
                return
            raise ValueError('循环标识无效，请刷新预览')
        if action == 'refresh':
            entry = self.runs.get((str(root), key))
            if entry and not getattr(entry['runner'], 'active', False) and hasattr(panel.editor, 'document_text'):
                current_doc = project_definition_document(panel.editor.document_text(), str(root))
                if current_doc != entry.get('document', current_doc):
                    # The freshly rendered preview owns the new definition. An
                    # ended run must not overwrite its upgraded 2/3 with 2/2.
                    return
            preview = getattr(panel.editor, 'detail_preview', None)
            if entry and preview:
                from core.md_plugins.loop_preview import render_repository, completion_time_label
                from core.md_plugins.plugin import PluginContext
                cache = entry.setdefault('preview_cache', {})
                def document_for(row):
                    states = tuple(node_states(row, entry['plan']['steps']))
                    cache_key = (row['index'], states)
                    if cache_key not in cache:
                        if len(cache) > len(entry['runner'].rows) * 3:
                            cache.clear()
                        cache[cache_key] = render_repository(entry['spec'], entry['plan'], row,
                            PluginContext(project_path=str(root), document=entry.get('document', '')))
                    return cache[cache_key]
                rows = [dict(status=r['status'], step=completed_count(r,entry['plan']['steps']), states=node_states(r, entry['plan']['steps']),
                             completed_at=completion_time_label(r),
                             status_label=row_status_label(r,entry['plan']['steps']) + (' · 已排队重跑' if r.get('restart_requested') else ''),
                             document=document_for(r),
                             results_html=render_conclusions(r),
                             results=(r.get('error', '') + '\n\n' + '\n\n'.join(f'【{v["node"]}】\n{v["result"]}' for v in r['results'])
                                      + ('\n\n【未通过验收的答复】\n' + r['last_attempt']['result'] if r.get('error') and r.get('last_attempt') else '')))
                        for r in entry['runner'].rows]
                preview.web.page().runJavaScript('wbLoopProgress(' + json.dumps(key) + ',' + json.dumps(rows) + ')')
            return
        if action == 'status':
            self.show_status(root, key)
            self.feedback(key, '已打开进度 / 历史结果窗口')
            return
        if action.startswith('concurrency:'):
            self.set_concurrency(root, key, int(action.split(':')[1]))
            return
        if action.startswith('edit:'):
            from core.md_plugins.task_list import STATUS_ALL
            _, index, node, status = action.split(':')
            if status not in STATUS_ALL:
                raise ValueError('未知节点状态')
            self.set_item_status(root, key, int(index), int(node), status)
            return
        requested_action = action
        retry_index = None
        if action.startswith('retry:'):
            retry_index = int(action.split(':')[1])
            action = 'rework'
        if action not in ('run', 'resume', 'rework'):
            return
        existing = self.runs.get((str(root), key))
        if existing and existing['runner'].active:
            if retry_index is None:
                self.show_status(root, key)
                self.feedback(key, '此循环正在运行，可在任务标题继续加入重跑任务')
                return
            current = project_definition_document(panel.editor.document_text(), str(root))
            if current != existing.get('document'):
                raise ValueError('循环定义已变化，请先结束旧循环，再按新定义执行')
        try:
            if existing and not existing['runner'].active and (existing.get('inflight') or any(not event.is_set() for event in existing.get('cancellations', []))):
                raise ValueError('上次运行仍在结束，请等待取消完成后再继续，避免复用仍被占用的会话')
            # Resolve from the current source, never execute a payload supplied by the browser.
            source = panel.editor.document_text()
            document = project_definition_document(source, str(root))
            spec = loop_for_key(source, key, document)
            if spec.instance_id and any(
                    location == str(root) and old_key != key and
                    getattr(state.get('spec'), 'instance_id', '') == spec.instance_id and
                    (state['runner'].active or state.get('inflight') or
                     any(not event.is_set() for event in state.get('cancellations', [])))
                    for (location, old_key), state in self.runs.items()):
                raise ValueError('此循环引用的旧版本仍在运行或停止中，请等待结束后再执行新配置')
            from core.md_plugins.prompt_context import enclosing_task_prose, task_prose
            task_context = enclosing_task_prose(source, lambda text: any(s.key == key for s in find_loops(text, document)))
            plan = execution_plan(spec, document)
            steps = plan['steps']
            if not steps:
                raise ValueError('执行区只有展示内容，没有可执行任务')
            if execution is None and any(not plan.get('executors', {}).get(node) for node, _ in steps):
                request_plugin_ai(panel, f'循环「{spec.name}」',
                                  lambda text, permission, options: self.action(
                                      key, requested_action, resume_path, execution=(text, permission, options)),
                                  source_identity=lambda: loop_request_identity(panel, key))
                self.feedback(key, '请在 AI 协助窗口确认本次执行配置')
                return
            settings = self._execution_settings(root, execution)
            if existing and existing['runner'].active:
                message = existing['runner'].enqueue_restart(retry_index)
                existing.setdefault('pending_executions', {})[retry_index + 1] = settings
                self.feedback(key, message)
                return
            skill_source = ''
            if spec.executor == 'skill':
                from core.ai_module import ai_config
                from core.ai_module.skills import get_skill_registry
                from config.settings import load_settings
                ai_config.ensure_skills_registered(getattr(load_settings(), 'skill_path', ''))
                skill = get_skill_registry().get(spec.target)
                if not skill:
                    raise ValueError(f'找不到技能：{spec.target}，请先在 AI 配置中添加')
                skill_source = getattr(skill, 'template', '')
            fingerprint = plan_fingerprint(spec, plan, skill_source)
            rows, source_path = None, None
            if action in ('resume', 'rework'):
                if retry_index is not None:
                    if not 0 <= retry_index < len(spec.items):
                        raise ValueError('任务列表已变化，请刷新后重试')
                    candidates = history_paths(root, spec)
                    if not candidates:
                        raise ValueError('尚无运行记录，请先执行循环，再对需要的任务单独重新执行')
                    resume_path = dict(path=str(candidates[0]), index=retry_index, step=0)
                selection = resume_path if action == 'rework' else None
                if selection:
                    resume_path = selection['path']
                candidates = history_paths(root, spec)
                source_path = Path(resume_path).resolve() if resume_path else (candidates[0] if candidates else None)
                if source_path is None:
                    raise ValueError('没有匹配的运行记录，或容器/提示词已变化；请重新执行全部')
                if not source_path.is_relative_to((root / '.worknode/loop_runs').resolve()) or source_path.suffix != '.json':
                    raise ValueError('运行记录必须位于当前项目的 loop_runs 目录')
                data = json.loads(source_path.read_text(encoding='utf-8'))
                rows = restore_rows(data, spec, plan, fingerprint, skill_source)
                if action == 'rework':
                    if retry_index is not None:
                        orders = [r.get('queue_order', n) for n, r in enumerate(rows)]
                        rows[retry_index] = rewind_repository([rows[retry_index]], 0, 0)[0]
                        rows[retry_index]['queue_order'] = min(orders)-1 if spec.container == 'stack' else max(orders)+1
                        rows[retry_index]['explicit_restart'] = True
                    else:
                        rows = rewind_repository(rows, selection['index'], selection['step'])
                else:
                    require_verified_prefix(rows)
            owner = panel._project
            workspace_key = panel._workspace.key if panel._workspace else ''
            run_token = 'loop-' + uuid4().hex
            folder = root / '.worknode/loop_runs' / key
            folder.mkdir(parents=True, exist_ok=True)
            path = folder / (datetime.now().strftime('%Y%m%d_%H%M%S_') + uuid4().hex[:8] + '.json')
            state = {'path': path, 'spec': spec, 'plan': plan, 'token': run_token, 'saving_error': False, 'inflight': set(), 'cancellations': []}
            state.update(document=document, local_jobs={}, execution=settings, executions={}, pending_executions={})

            def save():
                if state['saving_error']:
                    return
                current_spec = state['spec']
                data = dict(version=2, fingerprint=plan_fingerprint(current_spec, plan, skill_source), plan=plan, resumed_from=str(source_path or ''),
                            name=current_spec.name, definition=current_spec.definition, steps=[s[0] for s in steps],
                            active=state['runner'].active, rows=state['runner'].rows,
                            updated_at=datetime.now().isoformat(timespec='seconds'))
                temporary = path.with_suffix('.tmp')
                try:
                    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
                    temporary.replace(path)
                except OSError as exc:
                    state['saving_error'] = True
                    state['runner'].stop('结果保存失败：' + str(exc))
                    self.feedback(state['spec'].key, f'循环结果保存失败：{exc}')

            def cancel(run_id):
                if run_id in state['local_jobs']:
                    state['local_jobs'][run_id].stop()
                    return
                from core.ai_module import stop_claude
                from core.ai_module.client import run_client_key
                event = threading.Event()
                state['cancellations'].append(event)
                def stop_worker():
                    try:
                        stop_claude(run_client_key(workspace_key, run_id))
                    finally:
                        event.set()
                threading.Thread(target=stop_worker, daemon=True).start()

            def launch(row, node, prompt, on_result, on_finished):
                if panel._project is not owner or not panel._main_window:
                    raise ValueError('项目已切换或关闭，停止循环')
                cwd = root
                value = row['item']
                candidate = Path(value).expanduser()
                if not candidate.is_absolute():
                    candidate = root / candidate
                if '://' not in value and candidate.is_dir():
                    cwd = candidate.resolve()
                elif '://' not in value and (Path(value).is_absolute() or value.startswith(('./', '../'))):
                    raise ValueError(f'仓库目录不存在：{value}')
                if row.get('cwd') and Path(row['cwd']).resolve() != cwd:
                    raise ValueError('仓库工作目录与上次运行不一致，不能恢复旧会话')
                row['cwd'] = str(cwd)
                index = row['index']
                if row.get('explicit_restart') and index in state['pending_executions']:
                    state['executions'][index] = state['pending_executions'].pop(index)
                selected = state['executions'].get(index, state['execution'])
                system = selected['system']
                executor = plan.get('executors', {}).get(node, {})
                if executor:
                    if executor.get('kind') != 'local':
                        raise ValueError('不支持的执行器类型：' + str(executor.get('kind')))
                    if '://' in value or not candidate.is_dir():
                        raise ValueError('本地命令要求容器元素是已有仓库目录；请使用绝对路径，或项目根目录下的相对路径：' + value)
                    restart_authorized = row.pop('explicit_restart', False)
                    if row.get('recheck') and not restart_authorized:
                        raise ValueError('上次本地命令被中断或失败。请先核对命令日志和已有修改；不能自动重复执行可能已产生副作用的命令。')
                    from ui.plugin_command import PluginCommand
                    from core.md_plugins.loop import substitute
                    ticket = 'local-' + uuid4().hex
                    def local_finished(code, error=''):
                        state['inflight'].discard(ticket)
                        state['local_jobs'].pop(ticket, None)
                        on_finished(code, error)
                    command = PluginCommand(str(cwd), on_result, local_finished, parent=self)
                    state['local_jobs'][ticket] = command
                    state['inflight'].add(ticket)
                    save()
                    try:
                        if not state['runner'].active:
                            raise ValueError('循环已停止')
                        command.start(executor['terminal'], substitute(dict(steps)[node], row['item'], row['index'], len(spec.items)))
                    except Exception:
                        state['inflight'].discard(ticket)
                        state['local_jobs'].pop(ticket, None)
                        command.deleteLater()
                        raise
                    return ticket
                row.pop('explicit_restart', None)
                if task_context:
                    prompt = '当前任务正文：\n' + task_context + '\n\n' + prompt
                if selected['user_input']:
                    prompt += '\n\n本次执行补充要求：\n' + task_prose(selected['user_input'])
                ok, error = check_input_length(prompt, system)
                if not ok:
                    raise ValueError(error)
                generation = row.get('generation')
                def session_ready(sid):
                    if state['runner'].active and row['status'] == 'running' and row.get('generation') == generation:
                        row['session_id'] = sid
                        save()
                ticket = uuid4().hex
                state['inflight'].add(ticket)
                def finished_run(code, error=''):
                    state['inflight'].discard(ticket)
                    on_finished(code, error)
                save()
                if not state['runner'].active:
                    state['inflight'].discard(ticket)
                    raise ValueError('循环已停止')
                try:
                    run_id = panel._dispatch_ai_run(
                        prompt, system, f'{spec.name} · {row["index"]} · {node}', {},
                        permission_mode=selected['permission'], run_options_override=selected['options'],
                        on_result=on_result, on_finished=finished_run,
                        manage_running=False, run_label=f'{spec.name} [{row["index"]}/{len(spec.items)}] {node}',
                        analysis_owner=owner_key('loop', spec.instance_id or spec.name, row['index'], row['item']),
                        session_resume_id=row['session_id'], session_sink=session_ready,
                        session_title=f'{spec.name} · {row["item"]}', cwd_override=str(cwd),
                        skills_override=list(dict.fromkeys([spec.target, *selected['options'].get('skills', [])]))
                        if spec.executor == 'skill' else None)
                except Exception:
                    state['inflight'].discard(ticket)
                    raise
                if not run_id:
                    state['inflight'].discard(ticket)
                    raise ValueError('AI 未能启动，请检查当前工作区')
                return run_id

            def finished():
                panel.ai_assistant.remove_run(run_token)
                counts = {s: sum(row['status'] == s for row in state['runner'].rows) for s in LABELS}
                self.feedback(state['spec'].key, f'循环结束：AI完成 {counts["ai_done"]}，失败 {counts["failed"]}，停止 {counts["cancelled"]}；详情见节点结论和进度窗口。')

            runner = LoopRunner(spec, steps, launch=launch, changed=save, finished=finished, cancel=cancel, parent=self, rows=rows)
            if rows is None:
                try:
                    previous_paths = history_paths(root, spec)
                    if previous_paths:
                        previous = json.loads(previous_paths[0].read_text(encoding='utf-8'))
                        restored = restore_rows(previous, spec, plan, fingerprint, skill_source)
                        for row, old in zip(runner.rows, restored):
                            if old.get('last_completed_at'):
                                row['last_completed_at'] = old['last_completed_at']
                except (OSError, ValueError, TypeError, KeyError):
                    pass
            state['runner'] = runner
            state['save'] = save
            self.runs[(str(root), key)] = state
            save()
            if state['saving_error']:
                return
            panel.ai_assistant.add_run(run_token)
            runner.start()
            self.feedback(key, f'已启动：{1 if retry_index is not None else len(spec.items)} 项，{len(steps)} 个节点，并发 {spec.concurrency}')
            if retry_index is None:
                self.show_status(root, key)
        except (ValueError, OSError) as exc:
            self.feedback(key, '无法执行循环：' + str(exc))
            QMessageBox.warning(panel, '无法执行循环', str(exc))

    def set_concurrency(self, root, key, value):
        from core.md_plugins.loop import change_concurrency
        from PyQt6.QtCore import QTimer
        editor = self.panel.editor
        if getattr(editor, '_pending_preview_edit', None):
            raise ValueError('请先保存正在编辑的内容，再调整并发数')
        before_doc = project_definition_document(editor.document_text(), str(root))
        loop_for_key(editor.document_text(), key, before_doc)
        raw = editor.detail_edit.toPlainText()
        updated, spec = change_concurrency(raw, key, value, before_doc)
        entry = self.runs.get((str(root), key))
        if entry and entry['runner'].active and entry.get('document') != before_doc:
            raise ValueError('运行定义已发生其他变化，请先结束旧循环')
        if (str(root), spec.key) in self.runs and spec.key != key:
            other = self.runs[(str(root), spec.key)]
            if other['runner'].active or other.get('inflight'):
                raise ValueError('该配置对应的循环仍在运行')
        editor.detail_edit.blockSignals(True)
        editor.detail_edit.setPlainText(updated)
        editor.detail_edit.blockSignals(False)
        try:
            saved = editor.save()
        except OSError:
            editor.detail_edit.blockSignals(True)
            editor.detail_edit.setPlainText(raw)
            editor.detail_edit.blockSignals(False)
            raise
        if not saved:
            editor.detail_edit.blockSignals(True)
            editor.detail_edit.setPlainText(raw)
            editor.detail_edit.blockSignals(False)
            raise ValueError('并发配置保存失败，未调整运行上限')
        after_doc = project_definition_document(editor.document_text(), str(root))
        for current in self.runs.values():
            if current.get('document') == before_doc:
                current['document'] = after_doc
        if entry:
            self.runs.pop((str(root), key), None)
            self.runs[(str(root), spec.key)] = entry
            entry['spec'] = entry['runner'].spec = spec
            entry['preview_cache'] = {}
            entry['save']()
            if entry['runner'].active:
                QTimer.singleShot(0, entry['runner']._pump)
        preview = editor.detail_preview
        preview._sync_incremental_markdown(updated)
        preview.web.page().runJavaScript('''(function(oldKey,newKey,value){
            document.querySelectorAll('[data-loop-preview]').forEach(function(block){
                if(block.dataset.loopPreview!==oldKey)return;
                block.dataset.loopPreview=newKey;
                block.querySelectorAll('[data-loop-key]').forEach(function(el){
                    if(el.dataset.loopKey===oldKey)el.dataset.loopKey=newKey;
                });
                var input=block.querySelector('[data-loop-concurrency]');
                if(input)input.value=value;
                var output=block.querySelector('[data-loop-concurrency-value]');
                if(output)output.value=value;
            });
        })(''' + ','.join(json.dumps(v) for v in (key, spec.key, value)) + ');')
        self.feedback(spec.key, f'并发数已保存为 {value}；已启动任务继续执行，后续任务按新上限调度')

    def set_item_status(self, root, key, index, node, status):
        """Persist an inline status change for any compiled plugin task."""
        from core.md_plugins.loop_state import set_node_status
        from core.md_plugins.task_list import status_label
        entry = self.runs.get((str(root), key))
        if entry and (entry['runner'].active or entry.get('inflight') or
                      any(not e.is_set() for e in entry.get('cancellations', []))):
            raise ValueError('循环仍在运行或停止中，请结束后再修改状态')
        document = self.panel.editor.document_text()
        lookup = project_definition_document(document, str(root))
        spec = loop_for_key(document, key, lookup)
        plan = execution_plan(spec, lookup)
        skill_source = ''
        if spec.executor == 'skill':
            from core.ai_module import ai_config
            from core.ai_module.skills import get_skill_registry
            from config.settings import load_settings
            ai_config.ensure_skills_registered(getattr(load_settings(), 'skill_path', ''))
            skill = get_skill_registry().get(spec.target)
            if not skill:
                raise ValueError(f'找不到技能：{spec.target}')
            skill_source = getattr(skill, 'template', '')
        fingerprint = plan_fingerprint(spec, plan, skill_source)
        paths = history_paths(root, spec)
        source = paths[0] if paths else None
        if source:
            data = json.loads(source.read_text(encoding='utf-8'))
            restored = restore_rows(data, spec, plan, fingerprint, skill_source)
            rows = [dict(old, step=new['step'],
                         status=new['status'] if old['status'] == 'ai_done' else old['status'])
                    for old, new in zip(data['rows'], restored)]
        else:
            data = {}
            rows = [dict(item=item, index=i+1, status='pending', step=0,
                         results=[], session_id='') for i, item in enumerate(spec.ordered_items)]
        data.update(version=2, name=spec.name, definition=spec.definition, plan=plan,
                    fingerprint=fingerprint, steps=[n for n, _ in plan['steps']], rows=rows)
        data = set_node_status(data, index, node, status, '用户修改状态：' + status_label(status))
        data['resumed_from'] = str(source or '')
        folder = root / '.worknode/loop_runs' / key
        folder.mkdir(parents=True, exist_ok=True)
        path = folder / (datetime.now().strftime('%Y%m%d_%H%M%S_') + uuid4().hex[:8] + '.json')
        temp = path.with_suffix('.tmp')
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        temp.replace(path)
        self.runs.pop((str(root), key), None)
        self.panel.editor._refresh_preview()
        self.feedback(key, '状态已保存')

    def show_status(self, root, key, edit_request=None):
        from core.ai_module.logger import logger
        logger.info('Loop status dialog: create key=%s', key)
        dialog = QDialog(self.panel)
        dialog.setWindowIcon(self.panel.windowIcon())
        dialog.setWindowTitle('循环执行进度 / 历史结果')
        dialog.resize(1000, 820)
        layout = QVBoxLayout(dialog)
        history = QComboBox()
        history.addItem('当前 / 最近一次运行', '')
        folder = root / '.worknode/loop_runs' / key
        current_spec, current_plan = None, None
        if hasattr(self.panel.editor, 'document_text'):
            text = self.panel.editor.document_text()
            matches = [s for s in find_loops(text, project_definition_document(text, str(root))) if s.key == key]
            if len(matches) == 1:
                current_spec = matches[0]
                try:
                    current_plan = execution_plan(current_spec, project_definition_document(text, str(root)))
                except ValueError:
                    pass
        candidates = history_paths(root, current_spec) if current_spec else sorted(folder.glob('*.json'), key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)
        for path in candidates:
            history.addItem(path.stem, str(path))
        layout.addWidget(history)
        summary = QLabel()
        summary.setWordWrap(True)
        layout.addWidget(summary)
        table = QTableWidget(0, 4)
        table.setHorizontalHeaderLabels(['序号', '容器元素', '状态', '任务进度'])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(table, 1)
        graph_title = QLabel('选择容器元素查看任务')
        layout.addWidget(graph_title)
        graph = QTableWidget(0, 3)
        graph.setHorizontalHeaderLabels(['任务', '状态', '内容'])
        graph.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        graph.horizontalHeader().setStretchLastSection(True)
        graph.setObjectName('loopRepositoryGraph')
        layout.addWidget(graph, 1)
        layout.addWidget(QLabel('按实际执行内容展示任务；状态与渲染区保持一致'))
        detail = QTextBrowser()
        detail.setOpenExternalLinks(True)
        detail.setPlaceholderText('选择一项查看结论、错误和会话 ID')
        layout.addWidget(detail, 1)
        resume = QPushButton('继续所选记录')
        layout.addWidget(resume)
        restart_node = QComboBox()
        layout.addWidget(restart_node)
        rework = QPushButton('从所选节点重做当前仓库（沿用会话，保留历史）')
        layout.addWidget(rework)
        manual = QPushButton('手动修正当前仓库进度…')
        layout.addWidget(manual)
        stop = QPushButton('停止此循环')
        layout.addWidget(stop)
        cache = {'rows': [], 'file_key': None, 'data': {}, 'plan': {}, 'path': None, 'version': 0}
        def refresh():
            entry = self.runs.get((str(root), key))
            selected_path = history.currentData()
            live = entry and (not selected_path or Path(selected_path) == entry['path'])
            if live and not entry['runner'].active and current_plan and current_plan != entry['plan']:
                live = False
            if live:
                runner = entry['runner']
                rows, active = runner.rows, runner.active
                title, steps, path = runner.spec.name, len(runner.steps), entry['path']
                cache['plan'], cache['version'] = entry['plan'], 2
            else:
                candidates = history_paths(root, current_spec) if current_spec else sorted(folder.glob('*.json'), key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)
                path = Path(selected_path) if selected_path else (candidates[0] if candidates else None)
                try:
                    file_key = (str(path), path.stat().st_mtime_ns) if path else None
                    if file_key != cache['file_key']:
                        cache['data'] = json.loads(path.read_text(encoding='utf-8')) if path else {}
                        cache['file_key'] = file_key
                    data = cache['data']
                    if not path and current_spec and current_plan:
                        data = dict(version=2, name=current_spec.name, definition=current_spec.definition, plan=current_plan,
                            fingerprint=plan_fingerprint(current_spec,current_plan), steps=[n for n,_ in current_plan['steps']],
                            rows=[dict(item=item,index=i+1,status='pending',step=0,results=[],session_id='')
                                  for i,item in enumerate(current_spec.ordered_items)])
                        cache['data'] = data
                    rows, active = data.get('rows', []), False
                    cache['plan'] = data.get('plan') or {'steps': [(n, '') for n in data.get('steps', [])], 'edges': []}
                    cache['version'] = data.get('version', 0)
                    saved_plan = cache['plan']
                    if not isinstance(saved_plan, dict) or any(not isinstance(part, list) for part in (saved_plan.get('steps', []), saved_plan.get('edges', []))):
                        raise ValueError('流程快照格式错误')
                    if any(not isinstance(pair, (list, tuple)) or len(pair) != 2 or not all(isinstance(v, str) for v in pair) for pair in saved_plan.get('steps', []) + saved_plan.get('edges', [])):
                        raise ValueError('流程节点或连线格式错误')
                    title, steps = data.get('name', '暂无运行记录'), len(data.get('steps', []))
                    if current_plan:
                        try:
                            upgraded = restore_rows(data, current_spec, current_plan, plan_fingerprint(current_spec, current_plan))
                            rows = [dict(old, status=new['status'] if old['status']=='ai_done' else old['status'])
                                    for old,new in zip(rows,upgraded)]
                            cache['plan'] = current_plan
                            steps = len(current_plan['steps'])
                        except ValueError:
                            pass  # Keep incompatible history viewable in its original form.
                    if not isinstance(rows, list) or any(not isinstance(r, dict) or not {'status', 'index', 'item', 'step', 'session_id', 'results'} <= r.keys() for r in rows):
                        raise ValueError('运行记录格式错误')
                    # A previous process dying while active is not a successful completion.
                    rows = [dict(r, status='cancelled', in_flight=False, recheck=bool(r.get('recheck') or r.get('in_flight')), error='上次运行中断，可校验后继续')
                            if path and data['rows'][i]['status'] in ('running', 'pending') else r for i,r in enumerate(rows)]
                except (OSError, ValueError, TypeError, KeyError):
                    rows, active, title, steps = [], False, '无法读取运行记录', 0
                    cache['plan'], cache['version'] = {}, 0
            cache['rows'], cache['path'] = rows, path
            busy = bool(entry and (entry['runner'].active or entry.get('inflight') or any(not event.is_set() for event in entry.get('cancellations', []))))
            resume.setEnabled(bool(rows) and not busy and cache['version'] == 2 and any(r['status'] != 'ai_done' for r in rows))
            rework.setEnabled(bool(rows) and not busy and cache['version'] == 2)
            manual.setEnabled(bool(rows) and bool(cache['plan'].get('steps')) and not busy and cache['version'] == 2)
            resume.setToolTip('校验定义后从首个未完成节点继续；旧版无快照的记录不支持恢复')
            summary.setText(f'{title} · {"运行中" if active else "已结束"} · {sum(r["status"] == "ai_done" for r in rows)}/{len(rows)} 项已完成\n{path or ""}')
            stop.setEnabled(bool(live and active))
            selected = table.currentRow()
            table.setRowCount(len(rows))
            for i, row in enumerate(rows):
                for col, text in enumerate([str(row['index']), row['item'], row_status_label(row,cache['plan']['steps']), f'{completed_count(row,cache["plan"]["steps"])}/{steps}']):
                    existing = table.item(i, col)
                    if existing is None or existing.text() != text:
                        table.setItem(i, col, QTableWidgetItem(text))
            table.setColumnWidth(1, 360)
            if selected < 0 and rows:
                table.selectRow(0)
            show_detail()
        def show_detail():
            index = table.currentRow()
            if 0 <= index < len(cache['rows']):
                row = cache['rows'][index]
                choices = [n for n, _ in cache['plan'].get('steps', [])][:row['step']+1]
                if [restart_node.itemText(j) for j in range(restart_node.count())] != choices:
                    restart_node.clear()
                    restart_node.addItems(choices)
                graph_title.setText('任务内容：' + row['item'])
                from core.md_plugins.task_list import status_label
                states = node_states(row, cache['plan']['steps'])
                graph.setRowCount(len(states))
                for n, (task, content) in enumerate(cache['plan']['steps']):
                    state = {'done':'ai_done', 'confirmed':'done', 'running':'in_progress',
                             'manual_running':'in_progress', 'failed':'blocked',
                             'interrupted':'blocked'}.get(states[n], states[n])
                    for col, value in enumerate((task, status_label(state), content)):
                        cell = graph.item(n, col)
                        if cell is None or cell.text() != value:
                            cell = QTableWidgetItem(value)
                            cell.setToolTip(value)
                            graph.setItem(n, col, cell)
                from html import escape
                html = '<p>会话：'+escape(row['session_id'])+'</p>'+render_conclusions(row)
                for record in row.get('manual_history', []):
                    html += '<p>人工修正：'+escape(record['reason'])+'</p>'
                if detail.property('result_html') != html:
                    detail.setHtml(html)
                    detail.setProperty('result_html',html)
            else:
                detail.clear()
                graph_title.setText('选择容器元素查看任务')
                graph.setRowCount(0)
        def stop_current():
            entry = self.runs.get((str(root), key))
            if entry:
                entry['runner'].stop()
            refresh()
        def resume_selected():
            if self.panel._project and Path(self.panel._project.local_path).resolve() == root:
                self.action(key, 'resume', cache['path'])
                refresh()
        resume.clicked.connect(resume_selected)
        def rework_selected():
            if self.panel._project and Path(self.panel._project.local_path).resolve() == root and cache['path']:
                self.action(key, 'rework', dict(path=cache['path'], index=table.currentRow(), step=restart_node.currentIndex()))
                refresh()
        rework.clicked.connect(rework_selected)
        def manual_selected(request=None):
            from core.md_plugins.loop_state import confirm_progress, set_node_status
            from core.md_plugins.task_list import STATUS_ALL, status_label
            index, source = table.currentRow(), cache['path']
            if not 0 <= index < len(cache['rows']):
                return
            edit = QDialog(dialog)
            edit.setWindowTitle('手动修正：' + cache['rows'][index]['item'])
            form = QVBoxLayout(edit)
            form.addWidget(QLabel('按节点修改状态并填写结论；保存不会启动任务，原历史保留。进行中、阻塞的节点等待人工处理。'))
            mode = QComboBox()
            mode.setObjectName('loopEditMode')
            mode.addItems(['按节点修改状态', '批量确认完成进度'])
            form.addWidget(mode)
            progress = QComboBox()
            progress.setObjectName('loopCompletedPrefix')
            progress.addItem('全部未开始', 0)
            for i, (node, _) in enumerate(cache['plan']['steps'], 1):
                progress.addItem('已完成至：' + node, i)
            progress.setCurrentIndex(cache['rows'][index]['step'])
            form.addWidget(progress)
            node_choice = QComboBox()
            node_choice.setObjectName('loopEditNode')
            node_choice.addItems([n for n,_ in cache['plan']['steps']])
            form.addWidget(node_choice)
            status_choice = QComboBox()
            status_choice.setObjectName('loopEditStatus')
            for status in STATUS_ALL:
                status_choice.addItem(status_label(status),status)
            form.addWidget(status_choice)
            def change_mode():
                progress.setVisible(mode.currentIndex()==1)
                node_choice.setVisible(mode.currentIndex()==0)
                status_choice.setVisible(mode.currentIndex()==0)
            mode.currentIndexChanged.connect(change_mode)
            change_mode()
            reason = QPlainTextEdit()
            reason.setPlaceholderText('填写核对依据、报告路径或调整原因（必填）')
            form.addWidget(reason)
            def load_node():
                n = node_choice.currentIndex()
                row = cache['rows'][index]
                states = node_states(row,cache['plan']['steps'])
                status = {'done':'ai_done','confirmed':'done','running':'in_progress','manual_running':'in_progress',
                          'failed':'blocked','interrupted':'blocked','blocked':'blocked'}.get(states[n],'pending')
                status_choice.setCurrentIndex(status_choice.findData(status))
                node = cache['plan']['steps'][n][0]
                existing = row.get('node_overrides',{}).get(node,{})
                text = existing.get('reason') or next((r['result'] for r in row['results'] if r['node']==node),'')
                from core.md_plugins.loop_completion import task_conclusion
                reason.setPlainText(task_conclusion(text))
            node_choice.currentIndexChanged.connect(load_node)
            node_choice.setCurrentIndex(request[1] if isinstance(request,tuple) else min(cache['rows'][index]['step'],node_choice.count()-1))
            load_node()
            if isinstance(request,tuple):
                status_choice.setCurrentIndex(status_choice.findData(request[2]))
            save_button = QPushButton('保存进度（不执行）')
            form.addWidget(save_button)
            def save_manual():
                try:
                    if not self.panel._project or Path(self.panel._project.local_path).resolve() != root:
                        raise ValueError('项目已切换，请重新打开进度窗口')
                    entry = self.runs.get((str(root), key))
                    if entry and (entry['runner'].active or entry.get('inflight') or any(not e.is_set() for e in entry.get('cancellations', []))):
                        raise ValueError('循环仍在运行或停止中，请结束后再修正')
                    from copy import deepcopy
                    data = json.loads(Path(source).read_text(encoding='utf-8')) if source else deepcopy(cache['data'])
                    if current_plan and cache['plan'] == current_plan:
                        rows = restore_rows(data, current_spec, current_plan, plan_fingerprint(current_spec, current_plan))
                        data = dict(data, rows=rows, plan=current_plan, definition=current_spec.definition,
                                    fingerprint=plan_fingerprint(current_spec, current_plan), steps=[n for n,_ in current_plan['steps']])
                    if mode.currentIndex()==1:
                        data = confirm_progress(data, index, progress.currentData(), reason.toPlainText())
                    else:
                        data = set_node_status(data, index, node_choice.currentIndex(), status_choice.currentData(), reason.toPlainText())
                    data['resumed_from'] = str(source or '')
                    path = folder / (datetime.now().strftime('%Y%m%d_%H%M%S_') + uuid4().hex[:8] + '.json')
                    folder.mkdir(parents=True, exist_ok=True)
                    temp = path.with_suffix('.tmp')
                    temp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
                    temp.replace(path)
                    self.runs.pop((str(root), key), None)
                    history.addItem(path.stem, str(path))
                    history.setCurrentIndex(history.count()-1)
                    refresh()
                    refresh_preview = getattr(self.panel.editor, '_refresh_preview', None)
                    if refresh_preview:
                        refresh_preview()
                    edit.accept()
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    QMessageBox.warning(edit, '无法保存进度', str(exc))
            save_button.clicked.connect(save_manual)
            edit.resize(650, 330)
            edit.exec()
        manual.clicked.connect(manual_selected)
        stop.clicked.connect(stop_current)
        table.itemSelectionChanged.connect(show_detail)
        history.currentIndexChanged.connect(refresh)
        timer = QTimer(dialog)
        timer.setInterval(600)
        timer.timeout.connect(refresh)
        timer.start()
        dialog.finished.connect(timer.stop)
        self.dialogs.append(dialog)
        logger.info('Loop status dialog: populate key=%s', key)
        refresh()
        logger.info('Loop status dialog: show key=%s', key)
        dialog.show()
        if edit_request is not None:
            index, node, status = edit_request
            if not 0 <= index < table.rowCount() or not 0 <= node < len(cache['plan'].get('steps', [])):
                raise ValueError('仓库或节点已变化，请刷新预览')
            table.selectRow(index)
            QTimer.singleShot(0, lambda: manual_selected(edit_request))
        logger.info('Loop status dialog: shown key=%s', key)
