"""Prepare a fresh pipeline run while preserving the prior invocation's records."""
from core.ai_module import flow_run_store
from core.md_plugins.flowchart_ai import find_flow_state


def restart_pipeline(editor, project_dir, chart, task_title, site=""):
    """Archive first; never launch with stale progress or the previous session."""
    source = editor.editor_text
    state = find_flow_state(source, chart.name, task_title, exact=True)
    if state is None:
        raise OSError("找不到当前调用处的流水线状态清单")
    progress = "".join(source.splitlines(keepends=True)[state.opener:state.closer + 1])
    archive = flow_run_store.archive_run_state(
        project_dir, chart.name, task_title, site, progress=progress)
    try:
        if not editor.reset_flow_state(chart, task_title):
            raise OSError("流水线进度未保存，已取消重新执行")
    except Exception:
        flow_run_store.restore_archived_run(project_dir, chart.name, task_title, archive, site)
        raise
    return archive
