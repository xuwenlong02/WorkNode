"""Verified loop checkpoints. Legacy snapshots without a plan cannot be resumed safely."""
from copy import deepcopy
from hashlib import sha256
import json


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


def history_paths(root, spec):
    """Find the latest logical loop even when editing an inline body changes its key."""
    from pathlib import Path
    base = Path(root) / '.worknode/loop_runs'
    paths = list((base / spec.key).glob('*.json'))
    if not paths:
        for path in base.glob('*/*.json'):
            try:
                definition = json.loads(path.read_text(encoding='utf-8')).get('definition', {})
                if definition and json.dumps(_definition(definition, ignore=('execution', 'concurrency')), sort_keys=True) == json.dumps(_definition(spec.definition, ignore=('execution', 'concurrency')), sort_keys=True):
                    paths.append(path)
            except (OSError, ValueError, AttributeError):
                continue
    return sorted(paths, key=lambda p: (p.stat().st_mtime_ns, p.name), reverse=True)


def restore_rows(data, spec, plan, fingerprint, skill_source=''):
    if not isinstance(data, dict):
        raise ValueError('运行记录格式错误')
    if data.get('version') != 2 or not data.get('fingerprint'):
        raise ValueError('旧记录没有完整流程快照，无法验证定义；请重新执行全部')
    canonical = lambda value: json.dumps(value, ensure_ascii=False, sort_keys=True)
    old_plan = data.get('plan')
    appended = False
    if isinstance(old_plan, dict) and isinstance(data.get('definition'), dict):
        from .loop import LoopSpec
        old_steps = old_plan.get('steps', [])
        old_ids = {n for n, _ in old_steps}
        # New nodes must follow the complete old plan, and cannot add incoming
        # dependencies to an old node or change any old executor/requirement.
        appended = (bool(old_steps) and len(plan['steps']) >= len(old_steps)
            and (len(plan['steps']) > len(old_steps) or data['definition'].get('concurrency') != spec.concurrency)
            and canonical(plan['steps'][:len(old_steps)]) == canonical(old_steps)
            and canonical(sorted((a,b) for a,b in plan['edges'] if b in old_ids)) == canonical(sorted(old_plan.get('edges', [])))
            and canonical({k:v for k,v in plan.get('executors', {}).items() if k in old_ids}) == canonical(old_plan.get('executors', {}))
            and canonical(_definition(data['definition'], ignore=('execution', 'concurrency'))) == canonical(_definition(spec.definition, ignore=('execution', 'concurrency'))))
        if appended:
            old_spec = LoopSpec(**data['definition'])
            # Validate the original checkpoint before allowing a prefix upgrade.
            restore_rows(data, old_spec, old_plan, plan_fingerprint(old_spec, old_plan, skill_source), skill_source)
    # Older checkpoints predate the view tree. Only bridge that known schema
    # change, verifying both the original fingerprint and execution semantics.
    legacy_views = (isinstance(old_plan, dict) and 'views' not in old_plan
                    and data['fingerprint'] == plan_fingerprint(spec, old_plan, skill_source)
                    and all(canonical(old_plan.get(k, default)) == canonical(plan.get(k, default))
                            for k, default in [('steps', []), ('edges', []), ('executors', {})]))
    if data['fingerprint'] != fingerprint and not (legacy_views or appended):
        raise ValueError('容器、提示词或流程/技能定义已变化，不能沿用旧进度；请重新执行全部')
    if not appended and (canonical(_definition(data.get('definition'))) != canonical(spec.definition) or (canonical(old_plan) != canonical(plan) and not legacy_views)):
        raise ValueError('记录中的定义快照不一致，不能恢复')
    rows = data.get('rows')
    steps = plan['steps']
    if not isinstance(rows, list) or len(rows) != len(spec.items):
        raise ValueError('运行记录中的容器数量不一致')
    restored = []
    for index, (raw, item) in enumerate(zip(rows, spec.ordered_items), 1):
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
        if raw['status'] == 'ai_done' and step != len(old_plan['steps'] if appended else steps):
            raise ValueError('运行记录的完成状态不一致')
        if not isinstance(raw.get('session_id'), str) or not isinstance(raw.get('cwd', ''), str):
            raise ValueError('运行记录的会话或工作目录无效')
        overrides = raw.get('node_overrides', {})
        from .task_list import STATUS_ALL
        if not isinstance(overrides, dict):
            raise ValueError('节点状态记录无效')
        for node, override in overrides.items():
            if node not in {n for n,_ in old_plan['steps']} or not isinstance(override, dict) or override.get('status') not in STATUS_ALL:
                raise ValueError('节点状态与流程定义不一致')
            if override['status'] in ('ai_done', 'done'):
                completion = override.get('completion')
                if not isinstance(completion, dict) or completion.get('node') != node or not isinstance(completion.get('result'), str):
                    raise ValueError('人工完成节点缺少结论')
                require_verified_prefix([dict(item=item,results=[completion])])
        row = deepcopy(raw)
        row.update(status='ai_done' if step == len(steps) else 'pending', run_id='', generation=0,
                   in_flight=False, error='', recheck=bool(raw.get('recheck') or raw.get('in_flight') or raw['status'] == 'failed'))
        restored.append(row)
    return restored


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
        states.append(state)
    return states


def completed_count(row, steps):
    return sum(s in ('done','confirmed') for s in node_states(row, steps))


def row_status_label(row, steps):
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
    """Preserve independently confirmed later nodes when execution reaches them."""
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
