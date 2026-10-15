"""Execution and instance rendering owned by the built-in plugins."""

from dataclasses import replace
from .execution import compile_document, compile_plugin, join, render_plan


def compile_nested_loop(content, ctx):
    raise ValueError(
        "暂不支持循环内再次调度循环；请将内层任务放入当前执行区，或拆为独立循环"
    )


def compile_flow(content, ctx):
    from .flowchart_ai import parse_flowchart_content

    chart = parse_flowchart_content(
        content,
        name=str(ctx.args.get("name", "")),
        direction=str(ctx.args.get("direction", "")),
    )
    ids = [n.id for n in chart.nodes]
    syntax_hint = '节点格式为「[] 节点名: 任务内容」，不要在 [] 前添加列表符号 -，节点名后必须有冒号。'
    if not ids:
        raise ValueError('流程没有识别到节点定义。' + syntax_hint)
    if len(set(ids)) != len(ids):
        raise ValueError('流程存在重复节点：' + '、'.join(dict.fromkeys(n for n in ids if ids.count(n) > 1)))
    undefined = [n.id for n in chart.nodes if not n.defined]
    if undefined:
        raise ValueError('流程连线引用了未定义节点：' + '、'.join(undefined) + '。' + syntax_hint)
    empty = [n.id for n in chart.nodes if not n.body.strip()]
    if empty:
        raise ValueError('流程节点没有任务内容：' + '、'.join(empty) + '。请在冒号后或后续行填写任务。')
    if any(a == b for a, b, _ in chart.edges):
        raise ValueError("流程存在自循环依赖")
    ordered = []
    done = set()
    remaining = list(chart.nodes)
    while remaining:
        ready = [n for n in remaining if set(n.deps) <= done]
        if not ready:
            raise ValueError("流程存在循环依赖")
        for n in ready:
            ordered.append(n)
            done.add(n.id)
            remaining.remove(n)
    steps = []
    edges = []
    children = []
    boundaries = {}
    executors = {}
    for node in ordered:
        plan = compile_document(node.body, ctx)
        if not plan["steps"]:
            raise ValueError("流程节点没有可执行任务")
        names = {
            n: (node.id if len(plan["steps"]) == 1 else node.id + " / " + n)
            for n, _ in plan["steps"]
        }
        steps.extend((names[n], b) for n, b in plan["steps"])
        executors.update({names[n]: v for n, v in plan.get("executors", {}).items()})
        edges.extend((names[a], names[b]) for a, b in plan["edges"])
        incoming = {b for a, b in plan["edges"]}
        outgoing = {a for a, b in plan["edges"]}
        boundaries[node.id] = (
            [names[n] for n, _ in plan["steps"] if n not in incoming],
            [names[n] for n, _ in plan["steps"] if n not in outgoing],
        )
        children.extend(
            {
                **v,
                "owner": node.id,
                "bindings": {k: names[n] for k, n in v["bindings"].items()},
            }
            for v in plan["views"]
        )
    for node in ordered:
        for dep in node.deps:
            edges.extend(
                (a, b) for a in boundaries[dep][1] for b in boundaries[node.id][0]
            )
    return dict(steps=steps, edges=edges, views=children, executors=executors)


def compile_ref(content, ctx):
    from .flowchart_ai import parse_flowchart_fences
    from .prompt_context import task_prose

    name = str(ctx.args.get("name", ""))
    if not name or name in ctx.reference_stack:
        raise ValueError("流程引用为空或形成循环：" + name)
    charts = [c for c in parse_flowchart_fences(ctx.document) if c.name == name]
    if len(charts) != 1:
        raise ValueError(f"流程定义需唯一匹配：{name}（找到 {len(charts)} 个）")
    c = charts[0]
    # Preserve exact node bodies including nested fences; use a long carrier.
    body = "\n".join(f"[] {n.id}: {n.body}" for n in c.nodes if n.defined)
    body += "\n" + "\n".join(f"{a} --> {b}" for a, b, _ in c.edges)
    plan = compile_plugin(
        "flowchart",
        body,
        dict(name=name, direction=c.direction),
        replace(ctx, reference_stack=ctx.reference_stack + (name,)),
    )
    content = task_prose(content)
    if content:
        plan = {
            **plan,
            "steps": [
                (n, b if n in plan.get("executors", {}) else content + "\n\n" + b)
                for n, b in plan["steps"]
            ],
        }
    return plan


def compile_tasks(content, ctx):
    from .task_list import parse_tasklist_content

    _, tasks = parse_tasklist_content(content, str(ctx.args.get("name", "")))
    plans = []
    for task in tasks:
        if task.local:
            from .exec_fences import extract_exec_fences

            commands = extract_exec_fences(task.body)
            if not commands:
                raise ValueError("本地任务没有可执行命令围栏")
            plans.append(
                join(
                    [
                        compile_command(command, ctx, terminal)
                        for terminal, command in commands
                    ]
                )
            )
        else:
            plan = (
                compile_document(task.body, ctx)
                if task.body.strip()
                else compile_document(task.title, ctx)
            )
            if task.body.strip():
                plan = {
                    **plan,
                    "steps": [
                        (
                            n,
                            (
                                b
                                if n in plan.get("executors", {})
                                else task.title + "\n" + b
                            ),
                        )
                        for n, b in plan["steps"]
                    ],
                }
            plans.append(plan)
    if not plans:
        raise ValueError("任务列表为空")
    result = join(plans)
    # Keep each task's view tree grouped; bindings map it into the joined plan.
    result["views"] = [
        dict(
            plugin="",
            body="",
            args={},
            bindings={n: f"{i}. {n}" for n, _ in p["steps"]},
            children=p["views"],
        )
        for i, p in enumerate(plans, 1)
    ]
    return result


def status_for(states, name):
    values = [s for k, s in states.items() if k == name or k.startswith(name + " / ")]
    if not values:
        return "pending"
    if all(s in ("done", "confirmed") for s in values):
        return "done" if "confirmed" in values else "ai_done"
    if "failed" in values or "interrupted" in values or "blocked" in values:
        return "blocked"
    if "running" in values or "manual_running" in values or "done" in values or "confirmed" in values:
        return "in_progress"
    return "pending"


def render_flow_instance(content, ctx):
    from .flowchart_ai import parse_flowchart_content
    from .builtins import build_flow_graph_html, build_flow_header_html
    from .loop import substitute

    chart = parse_flowchart_content(
        content,
        name=str(ctx.args.get("name", "")),
        direction=str(ctx.args.get("direction", "")),
    )
    children = ctx.instance_plan.get("children", [])
    resolved = lambda text: substitute(
        text,
        ctx.variables.get("item", ""),
        ctx.variables.get("index", 1),
        ctx.variables.get("total", 1),
    )
    states = {resolved(k): v for k, v in ctx.instance_states.items()}
    for n in chart.nodes:
        n.status = status_for(states, n.id)

    def body_for(node):
        views = [v for v in children if resolved(v.get("owner", "")) == node.id]
        return render_plan(
            {"views": views},
            replace(ctx, instance_path=ctx.instance_path + ("node", node.id)),
        )

    return (
        '<div class="flow-block">'
        + build_flow_header_html(chart)
        + build_flow_graph_html(chart, ctx, body_renderer=body_for)
        + "</div>"
    )


def render_ref_instance(content, ctx):
    return render_plan({"views": ctx.instance_plan.get("children", [])}, ctx)


def render_tasks_instance(content, ctx):
    from .task_list import parse_tasklist_content
    from .builtins import build_tasklist_html

    heading, tasks = parse_tasklist_content(content, str(ctx.args.get("name", "")))
    views = ctx.instance_plan.get("children", [])
    for i, task in enumerate(tasks, 1):
        # Aggregate all descendant steps instead of trusting template marks.
        values = {
            str(i) + " / " + k: v
            for k, v in ctx.instance_states.items()
            if k.startswith(f"{i}. ")
        }
        task.status = status_for(values, str(i))
    return build_tasklist_html(
        tasks,
        heading,
        ctx,
        body_renderer=lambda i: render_plan(
            {"views": [views[i]]},
            replace(ctx, instance_path=ctx.instance_path + ("task", str(i))),
        ),
    )


def compile_command(content, ctx, terminal):
    from .exec_fences import strip_out_lines

    content = strip_out_lines(content).strip()
    if not content:
        raise ValueError("本地命令不能为空")
    return dict(
        steps=[("命令", content)],
        edges=[],
        executors={"命令": dict(kind="local", terminal=terminal)},
        views=[
            dict(
                plugin="",
                body="```text\n" + content + "\n```",
                args={},
                bindings={"命令": "命令"},
            )
        ],
    )
