"""Repository selection and generic plugin document instances."""
from html import escape
import json
from pathlib import Path
from .loop_state import node_states, plan_fingerprint, restore_rows, history_paths, completed_count, row_status_label
from .loop_results import render_conclusions

LABELS = {'ai_done': '已完成', 'running': '执行中', 'failed': '失败', 'pending': '未开始', 'cancelled': '已停止'}


def completion_time_label(row):
    from datetime import datetime
    value = row.get('last_completed_at')
    if not value:
        return '暂无记录'
    try:
        return datetime.fromisoformat(value).astimezone().strftime('%Y-%m-%d %H:%M:%S')
    except (ValueError, TypeError):
        return '暂无记录'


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
    parts = [f'<p>{escape(note)}</p><div class="loop-items">']
    for i, row in enumerate(rows):
        from core.analysis_owner import analysis_button
        parts.append(f'<details class="loop-item" data-loop-row="{i}" data-loop-repository="{i}">'
                     f'<summary class="loop-item-heading"><span class="loop-item-info"><strong class="loop-item-title" title="{escape(row["item"],quote=True)}">{escape(row["item"])}</strong><span class="loop-item-meta">'
                     f'<span data-loop-status>{escape(row_status_label(row,plan["steps"]))}</span> '
                     f'<span data-loop-count>{completed_count(row,plan["steps"])}/{len(plan["steps"])}</span>'
                     f'<span data-loop-completed>上次完成：{escape(completion_time_label(row))}</span></span></span>'
                     f'<span class="loop-item-actions">'
                     f'<button type="button" class="flow-run-btn" title="重新执行此项" aria-label="重新执行此项" data-loop-key="{spec.key}" data-loop-action="retry:{i}" '
                     f'onclick="event.preventDefault(); event.stopPropagation(); onLoopActionClick(this)">↻</button>')
        from .task_list import STATUS_ALL, status_label
        states = node_states(row, plan['steps'])
        parts.append(analysis_button('loop', spec.name, row['index'], row['item']))
        parts.append('</span>')
        parts.append('<span class="loop-item-states" onclick="event.stopPropagation()">')
        for n, (node, _) in enumerate(plan['steps']):
            selected = {'done':'ai_done','confirmed':'done','running':'in_progress','manual_running':'in_progress','blocked':'blocked','failed':'blocked','interrupted':'blocked'}.get(states[n], 'pending')
            options = ''.join(f'<option value="{s}"{" selected" if s==selected else ""}>{escape(status_label(s))}</option>' for s in STATUS_ALL)
            parts.append(f'<label>{escape(node)} <select aria-label="{escape(node,quote=True)}状态" data-loop-node-state="{n}" data-saved-state="{selected}" data-loop-key="{spec.key}" onchange="this.dataset.loopAction=\'edit:{i}:{n}:\'+this.value; this.value=this.dataset.savedState; onLoopActionClick(this)">{options}</select></label>')
        parts.append('</span></summary><div class="loop-item-content"><div data-loop-document>' + render_repository(spec, plan, row, ctx) + '</div>')
        parts.append(f'<section class="loop-item-results"><h4>任务结论</h4><div data-loop-results>{render_conclusions(row) or "<p>暂无结论，执行后会显示在这里。</p>"}</div></section></div></details>')
    return ''.join(parts) + '</div>'



def render_repository(spec, plan, row, ctx=None):
    from dataclasses import replace
    from .plugin import PluginContext
    from .execution import render_plan
    ctx = ctx or PluginContext()
    states = dict(zip((n for n, _ in plan['steps']), node_states(row, plan['steps'])))
    return render_plan(plan, replace(ctx, instance_path=(spec.key, str(row['index'])),
        variables=dict(item=row['item'], index=row['index'], total=len(spec.items)), instance_states=states))
