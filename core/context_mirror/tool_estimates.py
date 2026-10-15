"""Estimate the small definitions actually published by built-in lazy gateways."""
import json
from pathlib import Path
from core.ai_module.constants import estimate_tokens
from core.ai_module.lazy_mcp import entry_specs


def tool_rows(config, project_dir=''):
    rows = [dict(key='tools', label='CLI 工具定义（未知）', tokens=0, unknown=True,
                 note='CLI 原生工具 schema 尚未取得，不虚构数量或占用')]
    servers = ['worknode'] if config.get('enable_ask_user', True) else []
    if config.get('enable_user_tool', True):
        servers.append('user')
    if config.get('enable_hypium'):
        servers.append('hypium')
    from core.ai_module.actions import get_action_registry
    if config.get('enable_actions', True) and len(get_action_registry()):
        servers.append('ai_actions')
    if config.get('enable_history', True) and project_dir and (Path(project_dir) / '.worknode/context_history').is_dir():
        servers.append('context_history')
    specs = [{**spec, 'name': f'mcp__{name}__{spec["name"]}'} for name in servers for spec in entry_specs(name)]
    rows.append(dict(key='mcp', label=f'内建 MCP 按需入口（{len(specs)} 个）',
                     tokens=estimate_tokens(json.dumps(specs, ensure_ascii=False, separators=(',', ':'))),
                     note='与实际入口共用定义：仅能力摘要和 describe/call schema；完整定义查询后才进入后续请求。未挂载的服务器不产生开销；不含 CLI 协议包装'))
    if project_dir and config.get('enable_code_analysis', False):
        rows.append(dict(key='mcp:codegraph', label='代码图谱 MCP 定义（未知）', tokens=0, unknown=True,
                         note='codegraph-mcp 已按项目配置启用；真实 tools/list 尚未取得，不虚构定义占用'))
    if any((entry.get('name') if isinstance(entry, dict) else str(entry)) not in ('codegraph-mcp', 'code_analysis')
           for entry in config.get('mcp_servers') or []):
        rows.append(dict(key='mcp:unknown', label='其他外部 MCP 定义（未知）', tokens=0, unknown=True,
                         note='外部 MCP 尚未获取 tools/list，不虚构数量或占用'))
    for row in rows:
        row.update(color='#8A8A9A', estimated=True)
    return rows
