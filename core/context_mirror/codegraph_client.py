"""Use the server's advertised MCP schema, rather than guessing CLI parameters."""
import asyncio
import os
from datetime import timedelta
from time import perf_counter

EXPECTED_TOOLS = {'index_rebuild', 'symbol_search', 'symbol_inbound', 'symbol_outbound',
                  'symbol_trace', 'symbol_unreferenced', 'edge_search', 'graph_stats'}


def index_arguments(schema, project):
    properties = schema.get('properties') or {}
    path_fields = ('directory', 'path', 'root', 'root_dir', 'rootDir', 'codebase_path', 'codebasePath')
    target = next((field for field in path_fields if field in properties), None)
    if target is None:
        raise ValueError('index_rebuild 的 Schema 未声明可识别的目录参数；请检查真实工具定义')
    arguments = {target: project}
    for field in schema.get('required') or []:
        if field not in arguments:
            if 'default' in properties.get(field, {}):
                arguments[field] = properties[field]['default']
            else:
                raise ValueError('index_rebuild 需要额外参数：' + field)
    from jsonschema import validate
    validate(arguments, schema)
    return arguments


async def inspect_server(entry, project, rebuild=False, tool_name=None, arguments=None):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from core.ai_module.external_mcp import normalize_servers
    config = next(iter(normalize_servers([entry]).values()))
    if config['type'] != 'stdio':
        raise ValueError('codegraph-mcp 图谱界面目前要求本地 stdio 服务及可读取的 CODEGRAPH_DB')
    started = perf_counter()
    indexing = rebuild or tool_name == 'index_rebuild'
    async with asyncio.timeout(600 if indexing else 240):
        async with stdio_client(StdioServerParameters(command=config['command'], args=config.get('args', []),
                                env={**os.environ, **config.get('env', {})}, cwd=project)) as streams:
            async with ClientSession(streams[0], streams[1], read_timeout_seconds=timedelta(seconds=600 if indexing else 240)) as session:
                await session.initialize()
                tools, cursor = {}, None
                for _ in range(20):
                    result = await session.list_tools(cursor=cursor)
                    tools.update({tool.name: tool.inputSchema for tool in result.tools})
                    cursor = result.nextCursor
                    if not cursor:
                        break
                else:
                    raise ValueError('工具列表分页超过 20 页')
                report = dict(tools=tools, missing=sorted(EXPECTED_TOOLS - tools.keys()),
                              startup_ms=round((perf_counter() - started) * 1000, 2))
                name = 'index_rebuild' if rebuild else tool_name
                if name:
                    if name not in tools:
                        raise ValueError('服务没有提供接口：' + name)
                    params = {**index_arguments(tools[name], project), **(arguments or {})} if rebuild else arguments or {}
                    from jsonschema import validate
                    validate(params, tools[name])
                    call_started = perf_counter()
                    result = await session.call_tool(name, params)
                    report['query_ms'] = round((perf_counter() - call_started) * 1000, 2)
                    message = '\n'.join(block.text for block in result.content if getattr(block, 'type', '') == 'text')
                    if result.isError:
                        raise ValueError('接口执行失败：' + message[:4000])
                    output = getattr(result, 'structuredContent', None)
                    if output is None:
                        import json
                        try:
                            output = json.loads(message)
                        except ValueError:
                            output = message
                    report['result'] = output
                    if rebuild:
                        report['index_result'] = output
                report['total_ms'] = round((perf_counter() - started) * 1000, 2)
                return report


def run_server(entry, project, rebuild=False, tool_name=None, arguments=None):
    try:
        return asyncio.run(inspect_server(entry, project, rebuild, tool_name, arguments))
    except BaseExceptionGroup as group:
        def messages(error):
            if isinstance(error, BaseExceptionGroup):
                return '\n'.join(messages(child) for child in error.exceptions)
            return f'{type(error).__name__}: {error}'
        raise ValueError(messages(group)) from group
