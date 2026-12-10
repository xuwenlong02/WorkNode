"""Configured transports and existing built-in factories, never tool-specific UI."""
from dataclasses import dataclass,field
import os


@dataclass
class Target:
    name: str
    config: dict
    project: str
    builtin: str = ''
    env: dict = field(default_factory=dict)
    denied: list = field(default_factory=list)
    prompts: dict = field(default_factory=dict)


def configured_targets(project,config):
    from core.ai_module.ai_config import resolved_mcp_prompts
    from core.ai_module.external_mcp import normalize_servers
    env = {str(item['key']):str(item.get('value','')) for item in config.env_vars if item.get('key')}
    prompts = resolved_mcp_prompts(config)
    targets = [Target(name,value,project,env=env,denied=list(config.disallowed_tools),prompts=dict(prompts))
               for name,value in normalize_servers(config.mcp_servers).items()]
    builtins = [('hypium','enable_hypium'),('harmony_docs','enable_harmony_docs'),
                ('user','enable_user_tool'),('worknode','enable_ask_user'),
                ('ai_actions','enable_actions'),('context_history','enable_history'),
                ('codegraph-mcp','enable_code_analysis'),('agentmemory','enable_agent_memory')]
    names = {target.name for target in targets}
    for name,flag in builtins:
        if getattr(config,flag,False) and name not in names:
            targets.append(Target(name,{'type':'sdk'},project,name,env,list(config.disallowed_tools),dict(prompts)))
    return targets


def build_builtin(target,on_question):
    name,project = target.builtin,target.project
    if name=='codegraph-mcp':
        from core.ai_module.mcp.code_analysis import builtin_server
        return builtin_server(project)
    if name=='agentmemory':
        from pathlib import Path
        from core.ai_module.mcp.agent_memory import build_memory_server
        from core.ai_module.mcp.agent_memory.service import memory_service
        client = memory_service().client()
        if client is None:
            raise ValueError('项目记忆服务未就绪：' + str(memory_service().status().get('detail') or '尚未启动'))
        server = build_memory_server(client,Path(project).name)
    elif name=='harmony_docs':
        from core.ai_module.mcp.harmony_docs import build_harmony_docs_server
        server = build_harmony_docs_server(project,{**os.environ,**target.env})
    elif name=='context_history':
        from pathlib import Path
        if not (Path(project)/'.worknode/context_history').is_dir():
            raise ValueError('当前项目没有交接历史归档')
        from core.ai_module.history_tool import build_history_server
        server = build_history_server(project)
    elif name=='ai_actions':
        from core.ai_module.actions import build_actions_mcp_server
        server = build_actions_mcp_server()
    else:
        from core.bridge.ask_user import AskUserBridge
        bridge = AskUserBridge()
        bridge.configure(on_ask=lambda question_id,payload:on_question(bridge,question_id,payload))
        if name=='worknode':
            from core.ai_module.ask_user_tool import build_ask_user_mcp_server
            server = build_ask_user_mcp_server(bridge)
        elif name=='user':
            from core.ai_module.mcp.user_tool import build_user_mcp_server
            server = build_user_mcp_server(bridge,confirm_description=target.prompts.get('user',''))
        elif name=='hypium':
            from core.ai_module.mcp.hypium_tool import build_hypium_mcp_server
            server = build_hypium_mcp_server(bridge=bridge,project_dir=project)
        else:
            raise ValueError('未知内建 MCP：'+name)
    if server is None:
        raise ValueError('服务未就绪：没有已注册动作，或运行依赖未安装')
    from types import SimpleNamespace
    from core.ai_module.lazy_mcp import configure_lazy_servers
    options = SimpleNamespace(mcp_servers={name:server},disallowed_tools=target.denied,
        allowed_tools=[],cwd=project,setting_sources=None,settings=None)
    configure_lazy_servers(options,target.prompts)
    return server
