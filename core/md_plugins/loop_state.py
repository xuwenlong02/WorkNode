"""Verified loop checkpoints. Legacy snapshots without a plan cannot be resumed safely."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re

LOOKBACK_RECORDS = 6
NOTE_NOT_RUN = '尚未运行'
NOTE_LOADED = '已载入最近记录；运行中的状态由宿主刷新'
NOTE_CHANGED = ('提示词或流程改过，旧进度不套用：▶ 不能接着上次的进度，需要点 ↻ 重新执行；'
                '修改前的结论仍显示在各项里，仅供参考')
NOTE_UNUSABLE = '旧记录与当前定义不匹配或已损坏，未套用旧进度'
# Edits may move a loop's records to a new folder without changing its identity.
EDITABLE = ('execution', 'concurrency', 'items')


def plan_fingerprint(spec, plan, skill_source=''):
    payload = {'definition': spec.definition, 'plan': plan, 'skill_source': skill_source}
    return sha256(json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def _definition(value, *, ignore=()):
    """An absent call id is the legacy inline-loop identity, never a wildcard."""
    if not isinstance(value, dict):
        return value
    result = {k: v for k, v in value.items() if k not in ignore}
    if not result.get('instance_id'):
        result.pop('instance_id', None)
    return result


def _identity(definition):
    """Which loop a record belongs to: a loopref's call id, else an inline loop's name.

    Deliberately independent of items, prompt and execution — those get edited, the loop
    stays the same loop and its earlier results must stay reachable.
    """
    if not isinstance(definition, dict):
        return None
    if definition.get('instance_id'):
        return ('loopref', definition['instance_id'])
    return ('loop', definition.get('name'))


_definitions = {}   # record path -> ((mtime_ns, size), definition)


def _definition_of(path):
    """The definition a record was written for, without re-parsing an unchanged file.

    ``history_paths`` reads the definition of every record kept under other keys (the loop's
    earlier definitions); some records are several hundred KB and the loop block polls.
    """
    try:
        info = path.stat()
    except OSError:
        return None
    stamp = (info.st_mtime_ns, info.st_size)
    cached = _definitions.get(path)
    if cached is not None and cached[0] == stamp:
        return cached[1]
    try:
        definition = json.loads(path.read_text(encoding='utf-8')).get('definition', {})
    except (OSError, ValueError, AttributeError):
        return None
    if not isinstance(definition, dict):
        return None
    if len(_definitions) > 2000:
        _definitions.clear()
    _definitions[path] = (stamp, definition)
    return definition


def history_paths(root, spec):
    """Every record of this loop, newest first, across all definitions it ever had.

    Records are stored under the definition's key, so editing items, the prompt or the
    execution body moves the next run to a new folder. They are one history: the current
    key's records plus older ones matched by call identity (2026-12-04: one item finished,
    more were added and the finished one read 未完成 with its conclusions gone).
    """
    base = Path(root) / '.worknode/loop_runs'
    current = base / spec.key
    paths = list(current.glob('*.json'))
    wanted = _identity(spec.definition)
    for path in base.glob('*/*.json'):
        if path.parent == current:
            continue
        if _identity(_definition_of(path)) == wanted:
            paths.append(path)
    return sorted(paths, key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)


def _align_rows(rows, items):
    """Line recorded rows up with the current items.

    Rows are matched by item name (the k-th occurrence of a name pairs with the k-th
    occurrence in the new list), so items added later get ``None`` and removed or
    reordered items keep their own history. Identical containers pair positionally.
    """
    waiting = {}
    for raw in rows if isinstance(rows, list) else []:
        if isinstance(raw, dict):
            waiting.setdefault(raw.get('item'), []).append(raw)
    aligned = []
    for item in items:
        same = waiting.get(item) or []
        aligned.append(same.pop(0) if same else None)
    return aligned


def _node_changes(old_plan, plan):
    """Match unique task names across compiler ordinals; invalidate dependency descendants."""
    def names(steps):
        found = {}
        for node, _ in steps:
            # execution.join prefixes block positions ("2. 1. A"); inserting a
            # sibling block must not rename the task's completion evidence.
            found.setdefault(re.sub(r'^(?:\d+\. )+', '', node), []).append(node)
        return found

    old_names, new_names = names(old_plan['steps']), names(plan['steps'])
    if [node for node, _ in old_plan['steps']] == [node for node, _ in plan['steps']]:
        matches = {node: node for node, _ in plan['steps']}
    else:
        matches = {nodes[0]: old_names[key][0] for key, nodes in new_names.items()
                   if len(nodes) == 1 and len(old_names.get(key, [])) == 1}
    reverse = {old: new for new, old in matches.items()}
    old_bodies, bodies = dict(old_plan['steps']), dict(plan['steps'])

    def parents(value):
        result = {node: set() for node, _ in value['steps']}
        for before, after in value.get('edges', []):
            result[after].add(before)
        return result

    old_parents, new_parents = parents(old_plan), parents(plan)
    affected = set(bodies) - set(matches)
    for node, old in matches.items():
        if (old_bodies[old] != bodies[node]
                or old_plan.get('executors', {}).get(old) != plan.get('executors', {}).get(node)
                or old_plan.get('parameters', {}).get(old) != plan.get('parameters', {}).get(node)
                or old_plan.get('resources', {}).get(old, []) != plan.get('resources', {}).get(node, [])
                or any(parent not in reverse for parent in old_parents[old])
                or {reverse[parent] for parent in old_parents[old] if parent in reverse} != new_parents[node]):
            affected.add(node)
    children = {node: [] for node in bodies}
    for before, after in plan.get('edges', []):
        children[before].append(after)
    waiting = list(affected)
    while waiting:
        for child in children[waiting.pop()]:
            if child not in affected:
                affected.add(child)
                waiting.append(child)
    return matches, affected


def _reconcile_rows(rows, spec, old_plan, plan):
    matches, affected = _node_changes(old_plan, plan)
    same_order = [node for node, _ in old_plan['steps']] == [node for node, _ in plan['steps']]
    aligned = _align_rows(rows, spec.ordered_items)
    reconciled = []
    for index, (previous, fresh) in enumerate(zip(aligned, fresh_rows(spec)), 1):
        if previous is None:
            reconciled.append(fresh)
            continue
        row = deepcopy(previous)
        row['index'] = index
        if not affected and same_order:
            reconciled.append(row)
            continue
        # Never promote a legacy unverified result into a later completed node.
        require_verified_prefix([row])
        states = dict(zip((node for node, _ in old_plan['steps']), node_states(row, old_plan['steps'])))
        completed = {result['node']: result for result in row['results']}
        overrides = {}
        for node, old in matches.items():
            if node in affected:
                continue
            change = deepcopy(row.get('node_overrides', {}).get(old, {}))
            if not change and old in completed:
                result = completed[old]
                change = dict(status='done' if result.get('manual_confirmation') else 'ai_done',
                              completion=deepcopy(result))
            if not change and states[old] in ('failed', 'interrupted', 'running'):
                change = dict(status='pending', execution_state='interrupted' if states[old] == 'running' else states[old],
                              reason=row.get('error', ''))
            if not change:
                continue
            completion = change.get('completion')
            if completion:
                completion['node'] = node
                if completion.get('manual_confirmation'):
                    completion['manual_confirmation']['node'] = node
            overrides[node] = change
        retained = {old for node, old in matches.items() if node not in affected}
        row.setdefault('superseded_results', []).extend(
            deepcopy(result) for result in row['results'] if result['node'] not in retained)
        old_current = old_plan['steps'][row['step']][0] if row['step'] < len(old_plan['steps']) else None
        was_in_flight = row.get('in_flight', False)
        row.update(step=0, results=[], node_overrides=overrides, run_id='', generation=0, in_flight=False)
        advance_manual_nodes(row, plan['steps'])
        current = plan['steps'][row['step']][0] if row['step'] < len(plan['steps']) else None
        if current is None:
            row.update(status='ai_done', error='', recheck=False)
        elif current in affected or matches.get(current) != old_current:
            row.update(status='pending', error='', recheck=False)
            row.pop('last_attempt', None)
        elif row['status'] == 'ai_done':
            row['status'] = 'pending'
        else:
            row['recheck'] = bool(row.get('recheck') or was_in_flight)
        reconciled.append(row)
    return reconciled


def restore_rows(data, spec, plan, fingerprint, skill_source='', *, for_display=False):
    """Validate the original checkpoint, then reconcile edits by node dependencies.

    Completed nodes beyond a newly opened gap use the existing independent-node
    overrides; the runner already skips their verified completions when reached.
    """
    if not isinstance(data, dict):
        raise ValueError('运行记录格式错误')
    if data.get('version') != 2 or not data.get('fingerprint'):
        raise ValueError('旧记录没有完整流程快照，无法验证定义；请重新执行全部')
    from .loop import LoopSpec
    definition = data.get('definition')
    old_plan = data.get('plan')
    if not isinstance(old_plan, dict) or not _same_definition_but_editable(definition, spec.definition):
        raise ValueError('容器、提示词或流程/技能定义已变化，不能沿用旧进度；请重新执行全部')
    try:
        old_spec = LoopSpec(**definition)
    except TypeError as exc:
        raise ValueError('运行记录的定义快照无效') from exc
    if (data['fingerprint'] != plan_fingerprint(old_spec, old_plan, skill_source)
            or fingerprint != plan_fingerprint(spec, plan, skill_source)):
        raise ValueError('记录中的定义快照不一致，不能恢复')
    rows = _restore_checkpoint_rows(data, old_spec, old_plan)
    if data['fingerprint'] != fingerprint:
        rows = _reconcile_rows(rows, spec, old_plan, plan)
    if not for_display:
        for row in rows:
            previous_status = row['status']
            row.update(status='ai_done' if row['step'] == len(plan['steps']) else 'pending',
                       run_id='', generation=0, in_flight=False, error='',
                       recheck=bool(row.get('recheck') or row.get('in_flight') or previous_status == 'failed'))
    return rows


def _restore_checkpoint_rows(data, spec, plan):
    """Validate rows against the snapshot they were actually written for."""
    rows = data.get('rows')
    steps = plan['steps']
    if not isinstance(rows, list) or len(rows) != len(spec.items):
        raise ValueError('运行记录中的容器数量不一致')
    aligned = _align_rows(rows, spec.ordered_items)
    if any(raw is None for raw in aligned):
        raise ValueError('运行记录中的容器数量不一致')
    restored = []
    for index, (raw, item) in enumerate(zip(aligned, spec.ordered_items), 1):
        if not isinstance(raw, dict) or raw.get('item') != item or raw.get('index') != index:
            raise ValueError('运行记录中的容器顺序或元素不一致')
        step, results = raw.get('step'), raw.get('results')
        if type(step) is not int or not 0 <= step <= len(steps) or not isinstance(results, list) or len(results) != step:
            raise ValueError('运行记录的完成节点与结论数量不一致，拒绝跳过未验证节点')
        for n, result in enumerate(results):
            if not isinstance(result, dict) or result.get('node') != steps[n][0] or not isinstance(result.get('result'), str) or not result['result'].strip():
                raise ValueError('运行记录缺少连续完成节点的有效结论')
        if raw.get('status') not in ('pending', 'running', 'failed', 'cancelled', 'ai_done'):
            raise ValueError('未知的运行状态')
        if raw['status'] == 'ai_done' and step != len(steps):
            raise ValueError('运行记录的完成状态不一致')
        if not isinstance(raw.get('session_id'), str) or not isinstance(raw.get('cwd', ''), str):
            raise ValueError('运行记录的会话或工作目录无效')
        overrides = raw.get('node_overrides', {})
        from .task_list import STATUS_ALL
        if not isinstance(overrides, dict):
            raise ValueError('节点状态记录无效')
        for node, override in overrides.items():
            if node not in {n for n,_ in steps} or not isinstance(override, dict) or override.get('status') not in STATUS_ALL:
                raise ValueError('节点状态与流程定义不一致')
            if override.get('execution_state') not in (None, 'failed', 'interrupted'):
                raise ValueError('节点执行状态记录无效')
            if override['status'] in ('ai_done', 'done'):
                completion = override.get('completion')
                if not isinstance(completion, dict) or completion.get('node') != node or not isinstance(completion.get('result'), str):
                    raise ValueError('人工完成节点缺少结论')
                require_verified_prefix([dict(item=item,results=[completion])])
        row = deepcopy(raw)
        row['index'] = index
        restored.append(row)
    return restored


def rows_with_status(data, spec, plan, fingerprint, skill_source=''):
    """Use the same reconciliation for display, preserving valid recorded statuses."""
    return restore_rows(data, spec, plan, fingerprint, skill_source, for_display=True)


def fresh_rows(spec):
    return [dict(item=item, index=i+1, status='pending', step=0, results=[], session_id='')
            for i, item in enumerate(spec.ordered_items)]


def _same_definition_but_editable(old, new):
    """True when two definitions differ at most in what the user may edit in place
    (items, concurrency, execution body); such a record may still fit and is read in
    full. A record of another prompt, target or container type can never fit."""
    canonical = lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True)
    return (isinstance(old, dict) and isinstance(new, dict)
            and canonical(_definition(old, ignore=EDITABLE)) == canonical(_definition(new, ignore=EDITABLE)))


def _read(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None


def _settled(rows):
    """A process that died mid-run leaves rows marked running; nothing is in flight any
    more, so they read 已停止. Rows that never started stay 未开始."""
    result = []
    for row in rows:
        if row['status'] == 'running' or row.get('resource_wait'):
            row = dict(row, status='cancelled', in_flight=False,
                       recheck=bool(row.get('recheck') or row.get('in_flight')))
            row.pop('resource_wait', None)
        result.append(row)
    return result


def latest_record(paths, spec, plan, skill_source=''):
    """(path, data, rows) of the newest record whose progress still fits the definition.

    The newest record is not always that one: it may have been written for a prompt or
    an execution body that was changed again since (the definition was changed and put
    back), so the recent records are searched, newest first, for one that still fits.
    Only a few are searched: older ones are superseded by a newer record of the same
    definition.
    """
    fingerprint = plan_fingerprint(spec, plan, skill_source)
    for path in paths[:LOOKBACK_RECORDS]:
        if not _same_definition_but_editable(_definition_of(path), spec.definition):
            continue
        data = _read(path)
        if data is None:
            continue
        try:
            return path, data, _settled(rows_with_status(data, spec, plan, fingerprint, skill_source))
        except (ValueError, TypeError, KeyError):
            continue
    return None, None, None


def carry_earlier(data, rows):
    """Keep conclusions written for another prompt / execution body on items that have none.

    Display only: ``restore_rows`` does not look at ``earlier`` and nothing in it counts
    as progress. Items are paired by name, so each keeps its own earlier conclusions.
    """
    if not isinstance(data, dict):
        return rows
    for raw, row in zip(_align_rows(data.get('rows'), [row['item'] for row in rows]), rows):
        if not isinstance(raw, dict) or not isinstance(raw.get('results'), list) or not raw['results'] or row.get('results'):
            continue
        row['earlier'] = deepcopy(raw['results'])
        if raw.get('last_completed_at'):
            row['last_completed_at'] = raw['last_completed_at']
    return rows


def display_rows(root, spec, plan, skill_source='', paths=None):
    """What the loop block shows while nothing is in flight: (rows, note).

    Node edits reconcile the newest valid checkpoint with the current dependency
    graph. Incompatible global prompt/skill changes keep conclusions as reference
    instead of claiming progress under different requirements.
    """
    rows = fresh_rows(spec)
    paths = history_paths(root, spec) if paths is None else paths
    if not paths:
        return rows, NOTE_NOT_RUN
    path, data, kept = latest_record(paths, spec, plan, skill_source)
    if path is not None:
        return kept, NOTE_LOADED
    newest = _read(paths[0])
    if isinstance(newest, dict) and newest.get('version') == 2 and isinstance(newest.get('rows'), list):
        return carry_earlier(newest, rows), NOTE_CHANGED
    return rows, NOTE_UNUSABLE


def record_to_extend(paths, spec, plan, skill_source=''):
    """What a manual status change or a fresh run builds on: (path, data, rows).

    Node edits preserve independent progress. Incompatible global requirements use
    fresh rows with reference conclusions (``earlier``), leaving old evidence attached.
    """
    path, data, rows = latest_record(paths, spec, plan, skill_source)
    if path is not None:
        return path, data, rows
    return None, {}, carry_earlier(_read(paths[0]) if paths else None, fresh_rows(spec))


def skill_source_of(spec):
    """Skill-executor loops count the skill template in their fingerprint."""
    if spec.executor != 'skill':
        return ''
    from core.ai_module.skills import get_skill_registry
    skill = get_skill_registry().get(spec.target)
    if not skill:
        raise ValueError(f'找不到技能：{spec.target}，请先在 AI 配置中添加')
    return getattr(skill, 'template', '')


def node_states(row, steps):
    """UI uses exactly the checkpoint's completion prefix, never template status marks."""
    completed = row.get('step', 0)
    states = []
    for index, _ in enumerate(steps):
        state = 'done' if index < completed else 'pending'
        if index < completed and index < len(row.get('results', [])) and row['results'][index].get('manual_confirmation'):
            state = 'confirmed'
        if index == completed:
            if row.get('status') == 'failed':
                state = 'failed'
            elif row.get('in_flight') and row.get('status') == 'running':
                state = 'running'
            elif row.get('recheck'):
                state = 'interrupted'
        override = row.get('node_overrides', {}).get(steps[index][0])
        if override and not (index == completed and row.get('in_flight')):
            state = {'pending':'pending', 'in_progress':'manual_running', 'ai_done':'done',
                     'done':'confirmed', 'blocked':'blocked'}[override['status']]
            if override['status'] == 'pending':
                state = override.get('execution_state', state)
        states.append(state)
    return states


def completed_count(row, steps):
    return sum(s in ('done','confirmed') for s in node_states(row, steps))


def row_status_label(row, steps):
    if row.get('resource_wait'):
        return '等待资源：' + row['resource_wait']
    if row.get('status') != 'running' and row.get('step',0) < len(steps):
        current = row.get('node_overrides',{}).get(steps[row.get('step',0)][0],{}).get('status')
        if current == 'in_progress':
            return '人工处理中'
        if current == 'blocked':
            return '阻塞'
    if row.get('status') in ('pending','cancelled') and completed_count(row,steps):
        return '部分完成，待继续'
    return {'ai_done':'已完成','running':'执行中','failed':'失败','pending':'未开始','cancelled':'已停止'}.get(row.get('status'),'未开始')


def require_verified_prefix(rows):
    from .loop_completion import parse_completion
    for row in rows:
        for result in row['results']:
            manual = result.get('manual_confirmation', {})
            if (manual.get('node') == result['node'] and isinstance(manual.get('reason'), str)
                    and manual['reason'].strip() and isinstance(manual.get('at'), str) and manual['at']):
                continue
            try:
                parse_completion(result['result'])
            except ValueError as exc:
                raise ValueError(f'{row["item"]} / {result["node"]} 缺少有效完成验收；请从首个未验收节点重做，不能直接跳过旧进度') from exc


def rewind_repository(rows, index, step):
    """Return a new run's rows, leaving the source history untouched."""
    if type(index) is not int or not 0 <= index < len(rows):
        raise ValueError('请选择有效仓库')
    rows = deepcopy(rows)
    row = rows[index]
    if type(step) is not int or not 0 <= step <= row['step']:
        raise ValueError('只能从已完成节点或当前未完成节点重做')
    prefix = dict(row, results=row['results'][:step])
    require_verified_prefix([prefix])
    for other in rows:
        if other['status'] == 'pending':
            other['status'] = 'cancelled'
    row.setdefault('superseded_results', []).extend(row['results'][step:])
    row['node_overrides'] = {n:v for n,v in row.get('node_overrides', {}).items()
                             if n in {r['node'] for r in row['results'][:step]}}
    row.update(step=step, results=row['results'][:step], status='pending', recheck=True, error='', in_flight=False)
    return rows


def confirm_progress(data, index, completed, reason):
    """Explicit human confirmation of a continuous prefix, never an AI verdict."""
    from datetime import datetime
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError('请填写核对依据或调整说明')
    snapshot = deepcopy(data)
    rows, steps = snapshot['rows'], snapshot['plan']['steps']
    if type(index) is not int or not 0 <= index < len(rows):
        raise ValueError('请选择仓库')
    if type(completed) is not int or not 0 <= completed <= len(steps):
        raise ValueError('完成节点数量无效')
    row = rows[index]
    row.pop('node_overrides', None)
    at = datetime.now().isoformat(timespec='seconds')
    row.setdefault('manual_history', []).append(dict(at=at, reason=reason.strip(),
        previous_step=row['step'], completed=completed, previous_results=deepcopy(row['results'])))
    previous = {r['node']:r for r in row['results']}
    row['results'] = [dict(node=node, result=previous.get(node, {}).get('result') or '人工确认完成：'+reason.strip(),
        manual_confirmation=dict(node=node, reason=reason.strip(), at=at)) for node,_ in steps[:completed]]
    row.update(step=completed, status='ai_done' if completed == len(steps) else 'pending',
               in_flight=False, run_id='', recheck=False, error='')
    row.pop('last_attempt', None)
    if row['status'] == 'ai_done' and data['rows'][index]['status'] != 'ai_done':
        row['last_completed_at'] = datetime.now().astimezone().isoformat(timespec='seconds')
    snapshot.update(active=False, updated_at=at)
    return snapshot


def advance_manual_nodes(row, steps):
    """Skip verified later completions, including nodes preserved across plan edits."""
    while row['step'] < len(steps):
        node = steps[row['step']][0]
        override = row.get('node_overrides', {}).get(node, {})
        if override.get('status') not in ('done', 'ai_done'):
            break
        row['results'].append(deepcopy(override['completion']))
        row['step'] += 1


def set_node_status(data, index, node_index, status, reason):
    from datetime import datetime
    from .task_list import STATUS_ALL
    if status not in STATUS_ALL or not isinstance(reason, str) or not reason.strip():
        raise ValueError('请选择有效状态并填写处理说明或结论')
    snapshot = deepcopy(data)
    rows, steps = snapshot['rows'], snapshot['plan']['steps']
    if type(index) is not int or not 0 <= index < len(rows):
        raise ValueError('请选择仓库')
    if type(node_index) is not int or not 0 <= node_index < len(steps):
        raise ValueError('请选择节点')
    row = rows[index]
    node = steps[node_index][0]
    at = datetime.now().isoformat(timespec='seconds')
    row.setdefault('node_status_history', []).append(dict(node=node, status=status, reason=reason.strip(), at=at,
        previous_results=deepcopy(row['results']), previous_overrides=deepcopy(row.get('node_overrides', {})),
        previous_attempt=deepcopy(row.get('last_attempt'))))
    overrides = row.setdefault('node_overrides', {})
    if node_index < row['step']:
        # Keep other nodes' completion evidence; never silently reset them.
        for result in row['results'][node_index:]:
            overrides.setdefault(result['node'], dict(status='done' if result.get('manual_confirmation') else 'ai_done', completion=deepcopy(result)))
        row['results'] = row['results'][:node_index]
        row['step'] = node_index
    overrides[node] = dict(status=status, reason=reason.strip(), at=at)
    if status in ('done', 'ai_done'):
        overrides[node]['completion'] = dict(node=node, result=reason.strip(),
            manual_confirmation=dict(node=node, reason=reason.strip(), at=at))
    advance_manual_nodes(row, steps)
    row.update(status='ai_done' if row['step']==len(steps) else 'pending', in_flight=False,
               run_id='', error='', recheck=False)
    row.pop('last_attempt', None)
    if row['status'] == 'ai_done' and data['rows'][index]['status'] != 'ai_done':
        row['last_completed_at'] = datetime.now().astimezone().isoformat(timespec='seconds')
    snapshot.update(active=False, updated_at=at)
    return snapshot
