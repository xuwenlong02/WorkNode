"""Managed codegraph runtime shared by the UI and every AI provider."""
from pathlib import Path
import sys

from core.ai_module.mcp.codegraph import ensure_runtime, runtime_directory

APP_ROOT = Path(__file__).resolve().parents[2]


def builtin_server(project):
    project = Path(project).resolve()
    return dict(name='codegraph-mcp', type='stdio', command=sys.executable,
                args=[str(APP_ROOT / 'scripts' / 'codegraph_mcp_server.py')],
                env=dict(CODEGRAPH_DB=str(project / '.worknode' / 'codegraph' / 'graph.db'),
                         CODEGRAPH_PROJECT_ROOT=str(project)))


def effective_servers(project, servers=None):
    """Replace legacy per-project installation paths with the managed service."""
    others = [item for item in servers or [] if item.get('name') not in ('code_analysis', 'codegraph-mcp')]
    return others + ([builtin_server(project)] if project else [])


def install_codegraph(options, config):
    if not config.cwd or not Path(config.cwd).is_dir():
        return False
    from core.context_mirror.codegraph import GRAPH_POLICY
    from core.ai_module.ai_config import resolve_mcp_prompt
    policy = (getattr(config, 'mcp_prompts', None) or {}).get('codegraph-mcp') or resolve_mcp_prompt('codegraph-mcp') or GRAPH_POLICY
    entry = builtin_server(config.cwd)
    options.mcp_servers = {key: value for key, value in (options.mcp_servers or {}).items()
                           if key not in ('code_analysis', 'codegraph-mcp')}
    options.mcp_servers['codegraph-mcp'] = {k: v for k, v in entry.items() if k != 'name'}
    prompt = options.system_prompt
    if isinstance(prompt, dict):
        existing = prompt.get('append') or ''
        if policy not in existing:
            options.system_prompt = {**prompt, 'append': existing + '\n\n' + policy}
    elif policy not in (prompt or ''):
        options.system_prompt = (prompt or '') + '\n\n' + policy
    allow = 'mcp__codegraph-mcp__*'
    if allow not in (options.allowed_tools or []):
        options.allowed_tools = list(options.allowed_tools or []) + [allow]
    return True
