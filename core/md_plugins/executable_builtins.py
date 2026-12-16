"""Execution-plan compilers for built-in plugins. Rendering belongs to each plugin."""

from dataclasses import replace
from .node_parameters import remap_parameters
from .execution import apply_resources, compile_document, compile_plugin, join


def compile_nested_loop(content, ctx):
    raise ValueError(
        "暂不支持循环内再次调度循环；请将内层任务放入当前执行区，或拆为独立循环"
    )


def compile_flow(content, ctx):
    from .flowchart_ai import parse_flowchart_content
    from .flowchart_graph import validated_node_order
    from .node_execution import node_execution

    chart = parse_flowchart_content(
        content,
        name=str(ctx.args.get("name", "")),
        direction=str(ctx.args.get("direction", "")),
    )
    ordered = validated_node_order(chart)
    steps = []
    edges = []
    children = []
    boundaries = {}
    executors = {}
    resources = {}
    parameters = {}
    for node in ordered:
        execution = node_execution(node.body)
        if execution.parameters:
            parameters[node.id] = execution.parameters
        if execution.kind != 'ai':
            steps.append((node.id, execution.body))
            executors[node.id] = (dict(kind='local', terminal=execution.terminal, script=True)
                                  if execution.kind == 'script' else dict(kind='user'))
            if execution.resources:
                resources[node.id] = execution.resources
            boundaries[node.id] = ([node.id], [node.id])
            continue
        # A parameterized node has one receipt even when its instructions contain headings.
        plan = compile_document(execution.body, ctx, split_sections=not execution.parameters)
        apply_resources(plan, execution.resources)
        if not plan["steps"]:
            raise ValueError("流程节点没有可执行任务")
        names = {
            n: (node.id if len(plan["steps"]) == 1 else node.id + " / " + n)
            for n, _ in plan["steps"]
        }
        if execution.parameters and (len(names) != 1 or plan.get('parameters')):
            raise ValueError(f'节点「{node.id}」包含多个任务或嵌套参数，请在各子节点上配置参数')
        parameters.update(remap_parameters(plan.get('parameters', {}), names))
        steps.extend((names[n], b) for n, b in plan["steps"])
        executors.update({names[n]: v for n, v in plan.get("executors", {}).items()})
        resources.update({names[n]: v for n, v in plan.get('resources', {}).items()})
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
    result = dict(steps=steps, edges=edges, views=children, executors=executors)
    if parameters:
        result['parameters'] = parameters
    if resources:
        result['resources'] = resources
    return result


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
    from .flowchart_graph import validated_node_order
    validated_node_order(c)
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
    from .task_status import AI_TASK_STATUSES, STATUS_AI_DONE, STATUS_DONE
    from .task_list import parse_tasklist_content

    _, tasks = parse_tasklist_content(content, str(ctx.args.get("name", "")))
    plans = []
    for task in tasks:
        if task.status in (STATUS_AI_DONE, STATUS_DONE):
            continue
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
        elif task.status in AI_TASK_STATUSES:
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
        raise ValueError("任务列表没有待处理任务")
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
