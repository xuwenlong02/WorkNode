"""Registry-driven composition and isolated document instances (no Qt)."""

from dataclasses import replace
import re
from .fences import fence_end, match_plugin_fence, validate_nested_fences
from .plugin import get
from .node_parameters import remap_parameters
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
        if plan.get('resources'):
            result.setdefault('resources', {}).update({names[n]: v for n, v in plan['resources'].items()})
        if plan.get('parameters'):
            result.setdefault('parameters', {}).update(remap_parameters(plan['parameters'], names))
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


def compile_document(text, ctx, *, split_sections=True):
    """One scanner shields all code fences; plugins use the registry."""
    from .node_resources import split_resources
    text, resources = split_resources(text)
    parts, prose, title = [], [], ""

    def flush():
        nonlocal title
        content = task_prose("\n".join(prose))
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
    from core.md_plugins.fences import FenceState
    fence = FenceState()
    starts = [0]
    for index, line in enumerate(lines):
        if split_sections and not fence.in_fence and re.match(r'^###\s+\S', line) and index:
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
            end = fence_end(lines, i)
            if end == len(lines):
                raise ValueError("未闭合代码围栏")
            head = re.match(r"([\w-]+)(.*)", marker[2].strip())
            if head and get(head[1]) and marker[1].startswith("`"):
                validate_nested_fences(match_plugin_fence('\n'.join(lines[i:end + 1])))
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
        if split_sections and re.match(r"^###\s+\S", lines[i]):
            flush()
            title = lines[i].strip()[4:].strip()
        else:
            prose.append(lines[i])
        i += 1
    flush()
    return apply_resources(join(parts), resources)


def apply_resources(result, resources):
    if resources:
        for node, _ in result['steps']:
            existing = result.setdefault('resources', {}).get(node, [])
            from core.execution.resources import normalize_requests
            result['resources'][node] = normalize_requests([*resources, *existing])
    return result


def render_plan(plan, ctx):
    # Compatibility entry point; compilation and presentation stay separate.
    from .instance_render import render_plan as render
    return render(plan, ctx)
