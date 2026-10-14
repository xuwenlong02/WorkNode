"""Registry-driven composition and isolated document instances (no Qt)."""

from dataclasses import replace
from html import escape
import re
from .plugin import get, PluginContext
from .params import parse_info_rest


def empty_plan():
    return {"steps": [], "edges": [], "views": [], "executors": {}}


def join(plans):
    result = empty_plan()
    leaves = []
    for index, plan in enumerate(plans, 1):
        names = {name: f"{index}. {name}" for name, _ in plan["steps"]}
        incoming = {b for a, b in plan["edges"]}
        outgoing = {a for a, b in plan["edges"]}
        roots = [names[n] for n, _ in plan["steps"] if n not in incoming]
        result["edges"].extend((a, b) for a in leaves for b in roots)
        if names:
            leaves = [names[n] for n, _ in plan["steps"] if n not in outgoing]
        result["steps"].extend((names[n], b) for n, b in plan["steps"])
        result["executors"].update(
            {names[n]: v for n, v in plan.get("executors", {}).items()}
        )
        result["edges"].extend((names[a], names[b]) for a, b in plan["edges"])
        for view in plan.get("views", []):
            result["views"].append(
                {
                    **view,
                    "bindings": {
                        local: names[global_id]
                        for local, global_id in view["bindings"].items()
                    },
                }
            )
    return result


def compile_plugin(name, body, args, ctx):
    plugin = get(name)
    if plugin is None:
        raise ValueError(f"未注册插件：{name}")
    if len(ctx.instance_path) >= 16:
        raise ValueError("插件嵌套超过 16 层")
    child = replace(ctx, args=args, instance_path=ctx.instance_path + (name,))
    if plugin.compile is None:
        # A display-only plugin stays visible but is never silently submitted
        # as executable prose. Explicit executors must register compile.
        plan = empty_plan()
    else:
        plan = plugin.compile(body, child)
    ids = [n for n, _ in plan["steps"]]
    if len(ids) != len(set(ids)) or any(
        a not in ids or b not in ids for a, b in plan["edges"]
    ):
        raise ValueError(f"{name} 返回了无效执行计划")
    ordered, done = [], set()
    remaining = list(plan["steps"])
    while remaining:
        ready = [
            (n, b)
            for n, b in remaining
            if all(a in done for a, c in plan["edges"] if c == n)
        ]
        if not ready:
            raise ValueError(f"{name} 返回的执行计划存在循环依赖")
        ordered.extend(ready)
        done.update(n for n, _ in ready)
        remaining = [(n, b) for n, b in remaining if n not in done]
    plan = {**plan, "steps": ordered}
    plan = {
        **plan,
        "views": [
            dict(
                plugin=plugin.name,
                body=body,
                args=args,
                bindings={n: n for n in ids},
                children=plan.get("views", []),
            )
        ],
    }
    return plan


def compile_document(text, ctx):
    """One scanner shields all code fences; plugins use the registry."""
    parts, prose, title = [], [], ""

    def flush():
        nonlocal title
        content = "\n".join(prose).strip()
        if content:
            name = title or "任务"
            parts.append(
                {
                    "steps": [(name, content)],
                    "edges": [],
                    "views": [
                        dict(plugin="", body=content, args={}, bindings={name: name})
                    ],
                }
            )
        prose.clear()
        title = ""

    lines = text.splitlines()
    # Each ### section is a separate task. Only its non-plugin prose is shared
    # with the plugins it contains; sibling plugin bodies remain private.
    from .prompt_context import task_prose
    from core.markdown.fences import FenceState
    fence = FenceState()
    starts = [0]
    for index, line in enumerate(lines):
        if not fence.in_fence and re.match(r'^###\s+\S', line) and index:
            starts.append(index)
        fence.update(line)
    starts.append(len(lines))
    shared = {}
    for start, end in zip(starts, starts[1:]):
        context = task_prose('\n'.join(lines[start:end]))
        shared.update((index, context) for index in range(start, end))
    i = 0
    while i < len(lines):
        marker = re.match(r"^\s*(`{3,}|~{3,})(.*)$", lines[i])
        if marker:
            end = i + 1
            while end < len(lines) and lines[end].strip() != marker[1]:
                end += 1
            if end == len(lines):
                raise ValueError("未闭合代码围栏")
            head = re.match(r"([\w-]+)(.*)", marker[2].strip())
            if head and get(head[1]) and marker[1].startswith("`"):
                flush()
                args, _ = parse_info_rest(head[2])
                plan = compile_plugin(head[1], "\n".join(lines[i + 1 : end]), args, ctx)
                context = shared.get(i, '')
                if context:
                    plan = {**plan, 'steps': [
                        (name, body if name in plan.get('executors', {}) else context + '\n\n' + body)
                        for name, body in plan['steps']
                    ]}
                parts.append(plan)
            else:
                prose.extend(lines[i : end + 1])
            i = end + 1
            continue
        if re.match(r"^###\s+\S", lines[i]):
            flush()
            title = lines[i].strip()[4:].strip()
        else:
            prose.append(lines[i])
        i += 1
    flush()
    return join(parts)


def render_plan(plan, ctx):
    from .process import render_markdown
    from .loop import substitute

    if len(ctx.instance_path) > 32:
        raise ValueError("插件渲染嵌套超过 32 层")
    labels = {
        "pending": "未开始",
        "running": "执行中",
        "done": "已完成",
        "confirmed": "人工确认完成",
        "manual_running": "进行中（人工）",
        "blocked": "阻塞",
        "failed": "失败",
        "interrupted": "中断待重试",
    }

    def resolve(value):
        if isinstance(value, str):
            return substitute(
                value,
                ctx.variables.get("item", ""),
                ctx.variables.get("index", 1),
                ctx.variables.get("total", 1),
            )
        if isinstance(value, dict):
            return {k: resolve(v) for k, v in value.items()}
        if isinstance(value, list):
            return [resolve(v) for v in value]
        return value

    parts = []
    for index, view in enumerate(plan.get("views", [])):
        path = ctx.instance_path + (str(index),)
        states = {
            local: ctx.instance_states.get(global_id, "pending")
            for local, global_id in view["bindings"].items()
        }
        child = replace(
            ctx,
            args=resolve(view["args"]),
            instance_path=path,
            instance_states=states,
            instance_plan=view,
        )
        body = resolve(view["body"])
        plugin = get(view["plugin"]) if view["plugin"] else None
        if plugin:
            render = plugin.render_instance or plugin.render
            html = render(body, child)
        else:
            html = render_markdown(body, child)
            if view.get("children"):
                html += render_plan({"views": view["children"]}, child)
        badges = " ".join(
            f'<span data-instance-state="{escape(s,quote=True)}">{escape(n)}：{escape(labels.get(s,s))}</span>'
            for n, s in states.items()
        )
        if not plugin or not plugin.render_instance:
            html = f'<fieldset disabled style="border:0;padding:0;margin:0">{html}</fieldset>'
        parts.append(
            f'<section data-plugin-instance="{escape("/".join(path),quote=True)}"><div>{badges}</div>{html}</section>'
        )
    return "".join(parts)
