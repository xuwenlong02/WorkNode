"""Resolve the same effective skill set used when dispatching pipeline AI calls."""
from config.settings import load_settings
from core.ai_module import ai_config
from core.ai_module.skills import get_skill_registry


def pipeline_skill_names(panel, run_options):
    if 'skills' in run_options:
        names = run_options['skills'] or []
    else:
        cfg = getattr(panel, '_ai_cfg', None)
        getter = getattr(panel, '_skills_for_run', None)
        names = getter(cfg, panel._active_curated()) if getter else getattr(cfg, 'skills', [])
    return list(names or [])


def pipeline_rules_revision(panel, run_options):
    names = pipeline_skill_names(panel, run_options)
    if not names:
        return ''
    ai_config.ensure_skills_registered(getattr(load_settings(), 'skill_path', ''))
    return get_skill_registry().revision(names)
