"""Harmony capabilities; process and device ownership stay in the WorkNode host."""
import asyncio
import json
import re
from pathlib import Path
from uuid import uuid4

from filelock import FileLock, Timeout
from core.ai_module.lazy_mcp import create_lazy_mcp_server
from core.ai_module.toolkit import Tool
from core.ai_module.mcp.transport import connect_config
from core.integrations.agent_tool_host import execute, device_lease, require_device_serial
from .launchers import tool_command


def object_schema(properties, required=()):
    return {'type': 'object', 'properties': properties, 'required': list(required), 'additionalProperties': False}


STRING = {'type': 'string', 'minLength': 1}
SPECS = (
    ('analyze', '调用 DevEco Code 助手只读分析当前项目、问题或实现方案，返回真实分析结果。使用项目保存的 DevEco 模型与账号配置；无需切换当前 AI 服务。不修改代码、不构建、不操作设备。',
     object_schema({'question': {'type': 'string', 'minLength': 1, 'maxLength': 20000},
                    'project': STRING, 'timeout': {'type': 'integer', 'minimum': 30, 'maximum': 900}}, ['question'])),
    ('build', '编译鸿蒙工程，保存完整日志；会写入工程构建目录。',
     object_schema({'product': STRING, 'mode': {'enum': ['debug', 'release']}, 'modules': {'type': 'array', 'items': STRING}})),
    ('check', '执行 ArkTS 或 lint 检查；会准备工具链和工程。',
     object_schema({'kind': {'enum': ['arkts', 'lint']}, 'path': STRING}, ['kind'])),
    ('docs_search', '在独立 DevEco CLI 的鸿蒙文档中检索。',
     object_schema({'query': STRING, 'limit': {'type': 'integer', 'minimum': 1, 'maximum': 20}}, ['query'])),
    ('docs_read', '读取 docs_search 返回的文档 ID。',
     object_schema({'id': STRING}, ['id'])),
    ('run', '构建并安装运行鸿蒙应用。必须指定设备序列号，服从宿主设备租约。',
     object_schema({'device': STRING, 'module': STRING}, ['device'])),
    ('log', '获取指定鸿蒙设备的有限条日志，服从宿主设备租约。',
     object_schema({'device': STRING, 'tail': {'type': 'integer', 'minimum': 1, 'maximum': 2000}}, ['device'])),
    ('language', '调用 DevEco MCP 语言工具。必须在扩展设置中开启语言服务；初始化可能执行依赖安装和工程同步。调用完成即回收本次服务。',
     object_schema({'tool': {'enum': ['check', 'hover', 'definition', 'declaration', 'references',
                                     'implementation', 'workspaceSymbol', 'documentSymbol', 'callHierarchy']},
                    'arguments': {'type': 'object'}}, ['tool', 'arguments'])),
)


class HarmonyTools:
    def __init__(self, config, settings, emit=None):
        self.config, self.settings, self.emit = config, settings.get('tools', {}), emit
        self.project = str(Path(config.cwd or Path.cwd()).resolve())

    def environment(self):
        from core.ai_module.auxiliary_files import ai_work_environment
        from .environment import tool_environment
        env = tool_environment(self.config, self.settings)
        env.update(ai_work_environment(self.project))
        return env

    def argv(self, name, args):
        if name == 'build':
            result = ['build', '--product', args.get('product', 'default'), '--build-mode', args.get('mode', 'debug')]
            if args.get('modules'):
                result += ['--modules', *args['modules']]
            return result
        if name == 'check':
            path = Path(self.project, args.get('path', '.')).resolve()
            if not path.is_relative_to(Path(self.project)):
                raise ValueError('检查路径必须位于当前工程内')
            return ['check', args['kind'], str(path)]
        if name == 'docs_search':
            return ['docs', 'search', args['query'], '--limit', str(args.get('limit', 8))]
        if name == 'docs_read':
            return ['docs', 'read', args['id']]
        if name == 'run':
            return ['run', '--device', args['device']] + (['--module', args['module']] if args.get('module') else [])
        if name == 'log':
            return ['log', '--device', args['device'], '--tail', str(args.get('tail', 200))]
        raise ValueError('未知的 DevEco 工具')

    async def invoke(self, name, args):
        service = lease = lock = None
        try:
            if name == 'analyze':
                from .analysis import analyze
                return {'is_error': False, 'content': [{'type': 'text', 'text': json.dumps(
                    await analyze(self.config, args, self.emit), ensure_ascii=False)}]}
            # A language query can initialize dependencies; do not silently run it in plans.
            if self.config.permission_mode in ('plan', 'rejectAll', 'dontAsk') and name not in ('docs_search', 'docs_read', 'log'):
                raise ValueError('当前权限模式不允许 DevEco 构建、部署或语言服务初始化')
            env = self.environment()
            command = tool_command(self.settings.get('cli_path'), env)
            if name in ('build', 'check', 'run', 'language'):
                if not Path(self.project, 'build-profile.json5').is_file():
                    raise ValueError('当前目录不是鸿蒙工程：缺少 build-profile.json5')
                root = Path(self.project, '.worknode/deveco')
                root.mkdir(parents=True, exist_ok=True)
                lock = FileLock(root / 'project-tool.lock')
                lock.acquire(timeout=0)
            if name in ('run', 'log'):
                existing = getattr(self.config, '_deveco_device_lease', None)
                if existing is None:
                    service, lease = device_lease(args['device'], 'deveco-tool-' + uuid4().hex)
                await asyncio.to_thread(require_device_serial, args['device'])
            if name == 'language':
                result = await self.language(command, env, args)
            else:
                result = await execute(self.project, command + self.argv(name, args), label='DevEco ' + name,
                                       env=env, timeout=600)
            error = bool(result.get('isError') or result.get('exit_code', 0) != 0)
            return {'is_error': error, 'content': [{'type': 'text', 'text': json.dumps(result, ensure_ascii=False)}]}
        except asyncio.CancelledError:
            raise
        except Timeout:
            return self.failure('当前工程已有 DevEco 构建或语言服务操作，请等待完成')
        except (OSError, ValueError, RuntimeError, TimeoutError) as exc:
            from core.ai_module.model_catalog import safe_service_error
            message = 'DevEco 操作超时，未完成；本次进程已回收' if isinstance(exc, TimeoutError) else exc
            return self.failure(safe_service_error(self.config, message))
        finally:
            if lease:
                service.release(lease)
            if lock and lock.is_locked:
                lock.release()

    async def language(self, command, env, args):
        if self.settings.get('language_service') is not True:
            raise ValueError('DevEco 语言服务未开启；请先在项目 AI 配置的 DevEco 扩展中启用')
        entry = {'type': 'stdio', 'command': command[0], 'args': command[1:] + ['serve', 'mcp'], 'env': env}
        async with asyncio.timeout(180):
            async with connect_config(entry, self.project) as (session, _):
                await session.initialize()
                tools, cursor = {}, None
                for _ in range(20):
                    page = await session.list_tools(cursor=cursor)
                    tools.update({tool.name: tool for tool in page.tools})
                    cursor = page.nextCursor
                    if not cursor:
                        break
                if args['tool'] not in tools:
                    raise ValueError('当前 SDK 未提供语言工具：' + args['tool'])
                from jsonschema import validate
                validate(args['arguments'], tools[args['tool']].inputSchema)
                while True:
                    response = await session.call_tool(args['tool'], args['arguments'])
                    text = '\n'.join(getattr(item, 'text', '') for item in response.content)
                    retry = re.search(r'please retry in\s+(\d+)\s+seconds?', text, re.I)
                    if not retry:
                        return response.model_dump(mode='json', by_alias=True, exclude_none=True)
                    # Keep this connection alive while the initial sync becomes ready.
                    await asyncio.sleep(max(.1, min(int(retry[1]), 10)))

    @staticmethod
    def failure(message):
        return {'is_error': True, 'content': [{'type': 'text', 'text': message}]}


def build_servers(config, settings, emit=None):
    service = HarmonyTools(config, settings, emit)
    tools = []
    for name, description, schema in SPECS:
        async def invoke(args, name=name):
            return await service.invoke(name, args)
        tools.append(Tool(name, description, schema, invoke))
    return {'deveco': create_lazy_mcp_server('deveco', tools=tools,
        description='DevEco 鸿蒙开发助手：analyze 调用只读助手分析项目和方案；还可查鸿蒙文档、构建、检查、运行及读取日志')}
