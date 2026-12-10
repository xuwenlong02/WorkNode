"""Independent AI settings sections copied from the recorded or nearest parent project."""
from copy import deepcopy
from pathlib import Path
import yaml

from core.ai_module.ai_config import from_dict, default_config
from .config_inheritance import find_parent_project, _read

PAGE_FIELDS = {
    '工具': ('allowed_tools',),
    '权限': ('permission_mode', 'permission_prompt_tool_name', 'disallowed_tools', 'strict'),
    '技能': ('skills', 'skill_descriptions', 'skill_context_mode'),
    '项目配置': ('project_context', 'project_spec', 'project_context_defaults'),
    '预定义工作流': ('predefined_tasks',),
    '附加目录': ('add_dirs', 'add_dirs_note', 'default_dirs_disabled'),
    '提示词': ('system_prompt_preset', 'system_prompt_append'),
    'MCP': ('mcp_servers', 'mcp_prompts', 'enable_hypium', 'enable_user_tool', 'enable_code_analysis',
            'enable_ask_user', 'enable_history', 'enable_actions', 'enable_harmony_docs', 'enable_agent_memory'),
    '模型': ('model', 'fallback_model', 'tier_models', 'price_input_per_m', 'price_output_per_m',
           'price_cache_read_per_m', 'price_cache_write_per_m'),
    '环境': ('env_vars',),
    '会话': ('max_turns', 'max_budget_usd', 'continue_conversation', 'max_thinking_tokens', 'thinking',
           'effort', 'output_format', 'auto_handoff_tokens', 'auto_handoff_policy_version', 'agent_memory_handoff'),
    '高级': ('enable_session_store', 'session_store_flush', 'include_project_tree', 'tool_output_limit'),
}


def read_parent_section(project_dir, page, provider='claude'):
    """Read fresh disk data; invalid YAML must never silently reset the child to defaults."""
    if page == '项目规格':
        page = '项目配置'
    if page not in PAGE_FIELDS:
        raise ValueError('此页面没有可同步的配置：' + page)
    parent = find_parent_project(project_dir)
    if parent is None:
        raise ValueError('未找到父项目；上级目录中需要存在 .worknode 目录')
    if not (parent / '.worknode').is_dir():
        raise ValueError('记录的父项目不可用：' + str(parent))
    source = parent / '.worknode/settings.yaml'
    try:
        config = from_dict(_read(source))
        from core.ai_module.mcp_catalog import resolve_project
        config = resolve_project(config)
    except yaml.YAMLError as error:
        mark = getattr(error, 'problem_mark', None)
        position = f'（第 {mark.line + 1} 行）' if mark else ''
        raise ValueError(f'父项目配置 YAML 格式错误{position}：{source}') from None
    from core.ai_module.service_profiles import config_for_service, CLAUDE_DEFAULTS, profile_fields
    config = config_for_service(config, provider)
    values = {field: deepcopy(getattr(config, field)) for field in PAGE_FIELDS[page]
              if provider == 'claude' or field not in CLAUDE_DEFAULTS or field in profile_fields(provider)}
    defaults = default_config()
    for field, value in values.items():
        if field == 'project_context':
            from core.ai_module.project_context import rebase_context
            values[field] = rebase_context(value, parent)
            continue
        default = getattr(defaults, field)
        valid = True
        if isinstance(default, bool):
            valid = isinstance(value, bool)
        elif isinstance(default, str):
            valid = isinstance(value, str)
        elif isinstance(default, int):
            valid = isinstance(value, int) and not isinstance(value, bool)
        elif default is None:
            valid = value is None or isinstance(value, (int, float)) and not isinstance(value, bool)
        elif isinstance(default, list):
            valid = isinstance(value, list) and all(isinstance(item, dict if field in ('env_vars', 'mcp_servers') else str) for item in value)
        elif isinstance(default, dict):
            valid = isinstance(value, dict) and all(isinstance(key, str) and isinstance(item, str) for key, item in value.items())
        if not valid:
            raise ValueError(f'父项目的 {field} 格式不正确，未同步本页')
    if page == '附加目录':
        # Relative directories keep pointing at the parent's declared location.
        if any(not path.strip() for path in values['add_dirs']):
            raise ValueError('父项目的附加目录包含空路径，未同步本页')
        values['add_dirs'] = [str((parent / path.strip()).resolve()) if not Path(path.strip()).is_absolute() else path.strip()
                              for path in values['add_dirs']]
    return parent, values
