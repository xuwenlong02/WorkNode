"""Repository selection and generic plugin document instances."""
from html import escape
from .loop_state import (NOTE_NOT_RUN, display_rows, fresh_rows, node_states, completed_count, row_status_label,
                         skill_source_of)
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
        from core.analysis_owner import analysis_button
        # 序号 = 执行顺序里的位置（进度 / 历史结果窗口的「序号」列、日志里的「循环名 · 序号」都是它）；
        # 元素多的时候靠它对照，2026-12-04 用户要求
        parts.append(f'<details class="loop-item" data-loop-row="{i}" data-loop-repository="{i}">'
                     f'<summary class="loop-item-heading"><span class="loop-item-info">'
                     f'<strong class="loop-item-title" title="{escape(row["item"],quote=True)}">'
                     f'<span class="loop-item-index" data-loop-index="{row["index"]}">{row["index"]}</span>'
                     f'<span class="loop-item-name">{escape(row["item"])}</span></strong><span class="loop-item-meta">'
                     f'<span data-loop-status>{escape(row_status_label(row,plan["steps"]))}</span> '
                     f'<span data-loop-count>{completed_count(row,plan["steps"])}/{len(plan["steps"])}</span>'
                     f'<span data-loop-completed>上次完成：{escape(completion_time_label(row))}</span></span></span>'
                     f'<span class="loop-item-actions">'
                     f'<button type="button" class="flow-run-btn" title="重新执行此项" aria-label="重新执行此项" data-loop-key="{spec.key}" data-loop-action="retry:{i}" '
                     f'onclick="event.preventDefault(); event.stopPropagation(); onLoopActionClick(this)">↻</button>')
        parts.append(analysis_button('loop', spec.name, row['index'], row['item']))
        parts.append('</span>')
        # 这一项的执行内容（flowchart 就是它自己的节点图）直接显示在折叠态里，flowchart 怎么显示就怎么显示
        # （2026-12-04 用户原话「折叠的时候，直接显示节点图，而不是文字，展开之后的渲染保持不变」；
        # 2026-12-05 纠正：之前做成一排节点片 + 文字下拉，不是用户要的）。图放在 summary 里，折叠时也看得到。
        # 点图里的节点不能顺带折叠这一项：<summary> 的折叠是点击的「默认动作」，stopPropagation 拦不住它，
        # 得取消默认动作——见页面脚本 wbLoopGraphClick。展开后多出下面的任务结论。
        parts.append('<span class="loop-item-graph" onclick="wbLoopGraphClick(event)"><span data-loop-document>'
                     + render_repository(spec, plan, row, ctx) + '</span></span></summary>'
                     '<div class="loop-item-content"><section class="loop-item-results"><h4>任务结论</h4><div data-loop-results>'
                     + (render_conclusions(row) or '<p>暂无结论，执行后会显示在这里。</p>')
                     + '</div></section></div></details>')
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
