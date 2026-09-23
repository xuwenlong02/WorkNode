"""Repository selection and generic plugin document instances."""
from html import escape
import json
from pathlib import Path
from .loop_state import node_states, plan_fingerprint, restore_rows, history_paths, completed_count, row_status_label
from .loop_results import render_conclusions

LABELS = {'ai_done': '已完成', 'running': '执行中', 'failed': '失败', 'pending': '未开始', 'cancelled': '已停止'}


def render_progress(spec, plan, root='', ctx=None):
    rows = [dict(item=item, index=i+1, status='pending', step=0, results=[], session_id='')
            for i, item in enumerate(spec.ordered_items)]
    note = '尚未运行'
    if root:
        folder = Path(root) / '.worknode/loop_runs' / spec.key
        try:
            paths = history_paths(root, spec)
            if paths:
                data = json.loads(paths[0].read_text(encoding='utf-8'))
                restored = restore_rows(data, spec, plan, plan_fingerprint(spec, plan))
                rows = [dict(old, step=new['step'], status=new['status'] if old['status']=='ai_done' else old['status'])
                        for old,new in zip(data['rows'],restored)]
                rows = [dict(r, status='cancelled', in_flight=False,
                             recheck=bool(r.get('recheck') or r.get('in_flight')))
                        if r['status'] in ('running', 'pending') else r for r in rows]
                note = '已载入最近记录；运行中的状态由宿主刷新'
        except (OSError, ValueError, TypeError, KeyError):
            note = '旧记录与当前定义不匹配或已损坏，未套用旧进度'
    parts = [f'<p>{escape(note)}</p><table style="width:100%"><thead><tr><th>仓库（点击查看流程）</th><th>状态</th><th>节点进度</th></tr></thead><tbody>']
    for i, row in enumerate(rows):
        parts.append(f'<tr data-loop-row="{i}"><td><button onclick="event.stopPropagation(); wbLoopSelect(this,{i})">{escape(row["item"])}</button></td>'
                     f'<td data-loop-status>{row_status_label(row,plan["steps"])}</td><td data-loop-count>{completed_count(row,plan["steps"])}/{len(plan["steps"])}</td></tr>')
    parts.append('</tbody></table>')
    # One graph per row preserves independent selection and exposes conclusions.
    for i, row in enumerate(rows):
        parts.append(f'<div data-loop-repository="{i}" style="display:{"block" if i == 0 else "none"}"><b>{escape(row["item"])}</b>')
        parts.append('<div data-loop-document>' + render_repository(spec, plan, row, ctx) + '</div>')
        parts.append(f'<details><summary>节点结论</summary><div data-loop-results>{render_conclusions(row)}</div></details>')
        from .task_list import STATUS_ALL, status_label
        states = node_states(row, plan['steps'])
        parts.append('<details><summary>修改节点状态</summary>')
        for n, (node, _) in enumerate(plan['steps']):
            selected = {'done':'ai_done','confirmed':'done','running':'in_progress','manual_running':'in_progress','blocked':'blocked','failed':'blocked','interrupted':'blocked'}.get(states[n], 'pending')
            options = ''.join(f'<option value="{s}"{" selected" if s==selected else ""}>{escape(status_label(s))}</option>' for s in STATUS_ALL)
            parts.append(f'<label>{escape(node)} <select data-loop-node-state="{n}" data-saved-state="{selected}" data-loop-key="{spec.key}" onchange="this.dataset.loopAction=\'edit:{i}:{n}:\'+this.value; this.value=this.dataset.savedState; onLoopActionClick(this)">{options}</select></label><br>')
        parts.append('</details></div>')
    return ''.join(parts)



def render_repository(spec, plan, row, ctx=None):
    from dataclasses import replace
    from .plugin import PluginContext
    from .execution import render_plan
    ctx = ctx or PluginContext()
    states = dict(zip((n for n, _ in plan['steps']), node_states(row, plan['steps'])))
    return render_plan(plan, replace(ctx, instance_path=(spec.key, str(row['index'])),
        variables=dict(item=row['item'], index=row['index'], total=len(spec.items)), instance_states=states))
