"""Delegate one read-only plan to the existing managed DevEco runtime."""
import asyncio
from dataclasses import replace
from pathlib import Path

from core.ai_module.readonly import readonly_config
from core.bridge.ask_user import AskUserBridge
from core.bridge.permission import PermissionBridge
from core.integrations.agent_tool_host import service_config, record_service_usage
from .provider.client import DevEcoAIClient

INSTRUCTIONS = '''你是 DevEco 鸿蒙工程方案分析助手。读取当前项目的必要文件，基于实际代码、SDK 声明和已有证据分析用户的问题。
只读分析，不修改代码，不构建、安装、操作设备或调用其他助手，不向用户提问。
给出结论、代码位置、可行方案与验证条件；区分已核实事实、推断和缺少的证据。没有实际执行的操作不得声称完成。'''


def analysis_config(parent, project):
    root = Path(parent.cwd or Path.cwd()).resolve()
    target = (root / project).resolve()
    if not target.is_relative_to(root) or not target.is_dir():
        raise ValueError('分析目录必须是当前项目内已存在的目录')
    config = service_config(parent, 'deveco')
    config.extensions.setdefault('deveco', {}).update(enabled=True, agent={'enabled': True})
    # The exposed tool authorizes this isolated plan; the standalone backend switch stays unchanged.
    config = readonly_config(config, INSTRUCTIONS)
    # Keep the project's initialized account/storage root when analyzing a nested package.
    return replace(config, cwd=str(root), enable_session_store=True,
                   system_prompt_append='本次重点分析目录：' + str(target))


async def analyze(parent, arguments, emit=None):
    question = arguments.get('question')
    if not isinstance(question, str) or not question.strip():
        raise ValueError('请提供需要 DevEco 分析的具体问题')
    config = analysis_config(parent, arguments.get('project', '.'))
    answers, errors, sessions, usages = [], [], [], []
    client = DevEcoAIClient()
    def usage_record(usage):
        usages.append(usage)
        record_service_usage(config, usage, 'DevEco 方案分析')
    if emit:
        emit('正在调用 DevEco Code 进行只读方案分析。', 'system:info')
    async with asyncio.timeout(arguments.get('timeout', 300)):
        await client._run_with_sdk(question, config,
            emit_output=lambda text, kind='': answers.append(text) if kind == 'success' else None,
            emit_error=errors.append, emit_usage=usage_record, on_session_id=sessions.append,
            ask_bridge=AskUserBridge(), perm_bridge=PermissionBridge())
        # Provider boundaries report cancellation after owned-process cleanup.
        if asyncio.current_task().cancelling():
            raise asyncio.CancelledError()
    if any(errors):
        raise RuntimeError('DevEco 分析未完成：' + next(error for error in errors if error))
    if not answers or not answers[-1].strip():
        raise RuntimeError('DevEco 未返回分析结果；请检查 DevEco 服务的模型、登录和产品协议配置')
    return {'status': 'completed', 'agent': 'plan', 'analysis': answers[-1],
            'session_id': sessions[-1] if sessions else None, 'usage': usages}
