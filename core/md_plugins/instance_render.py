"""Bind execution state to the original fence renderers; no plugin HTML here."""
from dataclasses import replace
from html import escape

from .plugin import get
from .presentation import instance_source, render_plugin_body, wrap_plugin_html


def resolve(value, ctx):
    from .loop import substitute
    if isinstance(value, str):
        return substitute(value, ctx.variables.get('item', ''),
                          ctx.variables.get('index', 1), ctx.variables.get('total', 1))
    if isinstance(value, dict):
        return {k: resolve(v, ctx) for k, v in value.items()}
    if isinstance(value, list):
        return [resolve(v, ctx) for v in value]
    return value


def status_for(values):
    values = list(values)
    if not values:
        return 'pending'
    if all(s in ('done', 'confirmed') for s in values):
        return 'done' if 'confirmed' in values else 'ai_done'
    if any(s in ('failed', 'interrupted', 'blocked') for s in values):
        return 'blocked'
    if any(s in ('running', 'manual_running', 'done', 'confirmed') for s in values):
        return 'in_progress'
    return 'pending'


def node_status(ctx, name):
    return status_for(s for key, s in ctx.instance_states.items()
                      if resolve(key, ctx) == name or resolve(key, ctx).startswith(name + ' / '))


def child_views(ctx, owner=None):
    views = ctx.instance_plan.get('children', [])
    return views if owner is None else [v for v in views if resolve(v.get('owner', ''), ctx) == owner]


def render_children(ctx, owner=None):
    path = ctx.instance_path + (('content',) if owner is None else ('content', owner))
    return render_plan({'views': child_views(ctx, owner)}, replace(ctx, instance_path=path))


def bind_tasklist(tasks, ctx):
    """Return body bindings for the native task renderer, preserving skipped tasks."""
    from .process import render_markdown
    from .task_list import STATUS_AI_DONE, STATUS_DONE
    groups = iter(child_views(ctx))
    # Execution omits completed template tasks. Bind remaining view groups to
    # the original task positions without changing persisted execution plans.
    grouped = {}
    for index, task in enumerate(tasks, 1):
        view = None if task.status in (STATUS_DONE, STATUS_AI_DONE) else next(groups, None)
        grouped[str(index)] = [view] if view else []
    for index, task in enumerate(tasks, 1):
        task_views = grouped[str(index)]
        if task_views:
            task.status = status_for(ctx.instance_states.get(name, 'pending')
                                     for view in task_views for name in view['bindings'].values())

    def body_for(index):
        task, owner = tasks[index], str(index+1)
        if task.local or not grouped[owner]:
            # Local commands and skipped/completed tasks keep their original
            # fence presentation, even though they have no AI view tree.
            return render_markdown(task.body, replace(ctx, instance_plan={}, instance_states={},
                instance_path=ctx.instance_path + ('task', owner)))
        return render_plan({'views': grouped[owner]}, replace(ctx,
            instance_path=ctx.instance_path + ('task', owner)))
    return body_for


def render_plan(plan, ctx):
    from .process import render_markdown
    if len(ctx.instance_path) > 32:
        raise ValueError('插件渲染嵌套超过 32 层')
    labels = dict(pending='未开始', running='执行中', done='已完成', confirmed='人工确认完成',
                  manual_running='进行中（人工）', blocked='阻塞', failed='失败', interrupted='中断待重试')
    parts = []
    for index, view in enumerate(plan.get('views', [])):
        path = ctx.instance_path + (str(index),)
        states = {local: ctx.instance_states.get(global_id, 'pending')
                  for local, global_id in view['bindings'].items()}
        child = replace(ctx, args=resolve(view['args'], ctx), instance_path=path,
                        instance_states=states, instance_plan=view)
        body = resolve(view['body'], ctx)
        plugin = get(view['plugin']) if view['plugin'] else None
        if plugin:
            html = render_plugin_body(plugin, body, child)
            html = wrap_plugin_html(instance_source(view['plugin'], child.args, body),
                                    html, container=plugin.container)
        else:
            html = render_markdown(body, replace(child, instance_plan={}))
            if view.get('children'):
                html += render_children(child)
        # Containers already display native node/task state. Leaf prose and
        # plugins without a status presentation get a single execution badge.
        badges = '' if plugin and (plugin.container or plugin.nested_fences) else ' '.join(
            f'<span data-instance-state="{escape(s, quote=True)}">{escape(n)}：{escape(labels.get(s, s))}</span>'
            for n, s in states.items())
        parts.append(f'<section data-plugin-instance="{escape("/".join(path), quote=True)}">'
                     + (f'<div>{badges}</div>' if badges else '') + html + '</section>')
    return ''.join(parts)
