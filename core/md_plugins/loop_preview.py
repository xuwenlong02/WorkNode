"""Repository selection and generic plugin document instances."""
from html import escape
from .loop_state import (NOTE_NOT_RUN, display_rows, fresh_rows, node_states, completed_count, row_status_label,
                         skill_source_of)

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
    skill_source = ''
    if root and spec.executor == 'skill':
        # 技能执行器的循环把技能模板算进指纹：静态渲染也要按同一个指纹去找旧进度
        # （以前只有宿主轮询时才带，静态渲染一律「未套用旧进度」，1.5 秒后被轮询纠正）
        from core.ai_module import ai_config
        from config.settings import load_settings
        try:
            ai_config.ensure_skills_registered(getattr(load_settings(), 'skill_path', ''))
            skill_source = skill_source_of(spec)
        except (OSError, ValueError):
            skill_source = ''
    rows, note = display_rows(root, spec, plan, skill_source) if root else (fresh_rows(spec), NOTE_NOT_RUN)
    parts = [f'<p data-loop-note>{escape(note)}</p><div class="loop-items">']
    for i, row in enumerate(rows):
        # 序号 = 执行顺序里的位置（进度 / 历史结果窗口的「序号」列、日志里的「循环名 · 序号」都是它）；
        # 元素多的时候靠它对照，2026-12-04 用户要求
        parts.append(f'<div class="loop-item" data-loop-row="{i}" data-loop-repository="{i}">'
                     f'<div class="loop-item-heading"><span class="loop-item-info">'
                     f'<strong class="loop-item-title" title="{escape(row["item"],quote=True)}">'
                     f'<span class="loop-item-index" data-loop-index="{row["index"]}">{row["index"]}</span>'
                     f'<span class="loop-item-name">{escape(row["item"])}</span></strong><span class="loop-item-meta">'
                     f'<span data-loop-status>{escape(row_status_label(row,plan["steps"]))}</span> '
                     f'<span data-loop-count>{completed_count(row,plan["steps"])}/{len(plan["steps"])}</span>'
                     f'<span data-loop-completed>上次完成：{escape(completion_time_label(row))}</span></span></span>'
                     f'<span class="loop-item-actions">'
                     f'<button type="button" class="flow-run-btn" title="重新执行此项" aria-label="重新执行此项" data-loop-key="{spec.key}" data-loop-action="retry:{i}" '
                     f'onclick="event.preventDefault(); event.stopPropagation(); onLoopActionClick(this)">↻</button>')
        parts.append(f'<button type="button" class="flow-run-btn" title="查看执行结论" aria-label="查看执行结论" '
                     f'data-loop-key="{spec.key}" data-loop-action="result:{i}" '
                     'onclick="event.stopPropagation(); onLoopActionClick(this)">🔍</button></span>')
        # The original execution diagram stays visible; conclusions are opened on demand.
        parts.append('<div class="loop-item-graph" data-loop-document>'
                     + render_repository(spec, plan, row, ctx) + '</div></div></div>')
    return ''.join(parts) + '</div>'


def render_repository(spec, plan, row, ctx=None):
    """One item's execution content, rendered by the plugins that make up the plan (the flowchart
    plugin draws its own node graph). ``instance_edit`` lets the graph's own status dropdowns
    change this item's node status — the page routes the change to the loop block."""
    from dataclasses import replace
    from .plugin import PluginContext
    from .execution import render_plan
    ctx = ctx or PluginContext()
    states = dict(zip((n for n, _ in plan['steps']), node_states(row, plan['steps'])))
    return render_plan(plan, replace(ctx, instance_path=(spec.key, str(row['index'])),
        variables=dict(item=row['item'], index=row['index'], total=len(spec.items)), instance_states=states,
        instance_edit='loop'))
