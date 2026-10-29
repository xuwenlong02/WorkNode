"""Shared model/permission configuration and output routing for document AI tasks."""
from copy import deepcopy

from core.ai_module import ai_config
from core.ai_module.runtime_choices import panel_run_options


def run_document_ai(page, prompt, label, permission_mode, options, on_finished):
    if page._ai_runner is None or not page._project_dir:
        return False
    cfg = ai_config.load_config(page._project_dir)
    kwargs = panel_run_options(cfg, deepcopy(options or {}), permission_mode)
    output = page._ensure_ai_output()
    page.tabs.setCurrentWidget(output)
    started = page._ai_runner.run(prompt=prompt, cwd=page._project_dir, run_label=label,
                                  output_widget=output, on_finished=on_finished, **kwargs)
    if not started:
        page._report_ai_status('AI 正在运行中（或宿主不可用），请稍后再试')
    return started
