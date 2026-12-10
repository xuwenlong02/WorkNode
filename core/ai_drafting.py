"""Shared passive AI drafting configuration, with no device or MCP execution."""
from copy import deepcopy


def drafting_config(project, config, provider, model, system_prompt):
    from core.ai_module.config import AIConfig
    from core.ai_module.service_profiles import config_for_service
    resolved = config_for_service(config, provider)
    extensions = deepcopy(resolved.extensions)
    for extension in extensions.values():
        if isinstance(extension, dict):
            extension['tools'] = {'enabled': False}
    return AIConfig(provider=provider, cwd=str(project), project_root=str(project), model=model or None,
        effort=resolved.effort or None, env_vars=deepcopy(resolved.env_vars),
        codex_cli_path=resolved.codex_cli_path, codex_request_timeout=resolved.codex_request_timeout,
        opencode_options=deepcopy(resolved.opencode_options), provider_options=deepcopy(resolved.provider_options),
        extensions=extensions,
        system_prompt=system_prompt, permission_mode='plan', strict=True, setting_sources=[],
        enable_session_store=False, auto_handoff_tokens=0, mcp_servers=[],
        enable_actions=False, enable_hypium=False, enable_user_tool=False, enable_ask_user=False,
        enable_history=False, enable_harmony_docs=False, enable_code_analysis=False)
