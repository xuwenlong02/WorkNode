"""Freeze a fence's origin and confirmed AI options before starting any work."""
from copy import deepcopy

from core.ai_module import ai_config


def request_plugin_ai(panel, title, launch, *, source_identity=None, scope=None):
    """Cancellation has no side effects; changed source must be requested again."""
    owner = panel._project
    if owner is None:
        return
    project_dir = owner.local_path
    editor = panel.editor
    source_identity = source_identity or editor.document_text
    source = source_identity()
    step = getattr(editor, 'current_step', None)
    origin = (getattr(step, 'title', ''), getattr(step, 'level', 0))

    def confirmed(text, permission, options):
        current = getattr(editor, 'current_step', None)
        location = (getattr(current, 'title', ''), getattr(current, 'level', 0))
        if (panel._project is not owner or owner.local_path != project_dir or
                location != origin or source_identity() != source):
            panel.ai_output_signal.emit('⛔ 项目、步骤或围栏内容已变化，请从目标围栏重新发起 AI 执行。\n')
            return
        options = deepcopy(options)
        cfg = ai_config.load_config(project_dir)
        if options.get('preset'):
            cfg = ai_config.apply_preset(options['preset'], cfg)
        options['skills'] = list(panel._skills_for_run(cfg, panel._active_curated()) or [])
        options['tools'] = list(panel._tools_for_run(cfg) or [])
        options['permission_explicit'] = True
        launch(text, permission, options)

    panel.ai_assistant.request_execution(title, confirmed, scope=scope)


def flow_request_identity(panel, name, task_title):
    """Other runs' status writebacks must not invalidate this pending request."""
    from core.md_plugins.flowchart_ai import (find_flowchart_by_name, count_flowchart_name,
                                             flow_fence_fingerprint, resolve_pipeline_goal)
    from core.project.predefined_tasks import project_definition_document
    source = panel.editor.document_text()
    definitions = project_definition_document(source, panel._project.local_path)
    chart = find_flowchart_by_name(definitions, name)
    if chart is None:
        return source
    step_text = getattr(panel.editor, 'editor_text', source)
    return (count_flowchart_name(definitions, name), flow_fence_fingerprint(definitions, name),
            resolve_pipeline_goal(step_text, chart, task_title=task_title, step_scope=step_text))


def loop_request_identity(panel, key):
    from core.md_plugins.loop import find_loops, loop_for_key, execution_plan
    from core.md_plugins.prompt_context import enclosing_task_prose
    from core.project.predefined_tasks import project_definition_document
    source = panel.editor.document_text()
    document = project_definition_document(source, panel._project.local_path)
    try:
        spec = loop_for_key(source, key, document)
    except ValueError:
        return None
    return (spec, execution_plan(spec, document),
            enclosing_task_prose(source, lambda text: any(s.key == key for s in find_loops(text, document))))
