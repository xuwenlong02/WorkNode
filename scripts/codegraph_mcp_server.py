"""Transparent upstream MCP bridge; index_rebuild also refreshes local language extractors."""
import asyncio
from datetime import timedelta
import json
import os
from pathlib import Path
import sys
import shutil
import sqlite3
import tempfile
from contextlib import closing, asynccontextmanager
import logging
from time import perf_counter

logging.basicConfig(level=logging.INFO if os.environ.get('CODEGRAPH_DEBUG') == '1' else logging.WARNING)
log = logging.getLogger('worknode.codegraph')

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


async def rebuild(session, arguments, project, database):
    """Upstream sees only project-owned PHP, not ignored vendors or .venv trees."""
    started = perf_counter()
    log.info('Preparing project-owned PHP source')
    from core.context_mirror.codegraph_enrich import enrich_graph
    from core.context_mirror.codegraph_scope import resolve_scope, save_scope, is_focused, scoped_inventory
    scope = resolve_scope(project, arguments)
    from core.context_mirror.codegraph_incremental import snapshot, save_state, invalidate_state
    before = await asyncio.to_thread(snapshot, project, scope)
    await asyncio.to_thread(invalidate_state, database)
    inventory, _ = await asyncio.to_thread(scoped_inventory, project, scope)
    folder = project / '.worknode' / 'codegraph'
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='php_source_', dir=folder) as temporary:
        stage = Path(temporary).resolve()
        def prepare():
            for rel in inventory:
                if Path(rel).suffix.lower() != '.php' or not is_focused(project, rel, scope):
                    continue
                source = (project / rel).resolve()
                destination = (stage / rel).resolve()
                if not source.is_relative_to(project) or not destination.is_relative_to(stage):
                    raise ValueError('源码路径超出项目范围')
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, destination)
        await asyncio.to_thread(prepare)
        log.info('Running upstream PHP indexing')
        upstream_args = {key: value for key, value in arguments.items() if key not in ('scope_mode', 'focus_directories', 'blackbox_descriptions', 'dependency_sources')}
        result = await session.call_tool('index_rebuild', dict(upstream_args, directory=str(stage),
                                                              project=project.name, db_path=database))
        if result.isError:
            return result
        def normalize():
            with closing(sqlite3.connect(database, timeout=30)) as conn, conn:
                for node_id, kind, value in conn.execute("SELECT id,type,file_path FROM nodes WHERE file_path != ''").fetchall():
                    path = Path(value).resolve()
                    if path.is_relative_to(stage):
                        actual = str(project / path.relative_to(stage))
                        conn.execute('UPDATE nodes SET file_path=? WHERE id=?', (actual, node_id))
                        if kind == 'File':
                            conn.execute('UPDATE nodes SET qualified_name=? WHERE id=?', (actual, node_id))
        await asyncio.to_thread(normalize)
    log.info('Running WorkNode language extractors')
    php_ms = (perf_counter() - started) * 1000
    report = await asyncio.to_thread(enrich_graph, str(project), database, scope, inventory)
    report['upstream_php_ms'] = round(php_ms, 2)
    report['index_total_ms'] = round((perf_counter() - started) * 1000, 2)
    with closing(sqlite3.connect(database, timeout=30)) as conn, conn:
        conn.execute('UPDATE worknode_index_manifest SET data=? WHERE id=1', (json.dumps(report, ensure_ascii=False),))
    after = await asyncio.to_thread(snapshot, project, scope)
    if before != after:
        raise ValueError('源码在重建期间发生变化，本次索引未确认有效，请重试；不会用它返回查询结果')
    await asyncio.to_thread(save_scope, project, scope)
    await asyncio.to_thread(save_state, database, after)
    log.info('Graph indexing finished')
    from mcp import types
    upstream = '\n'.join(block.text for block in result.content if getattr(block, 'type', '') == 'text')
    try:
        upstream = json.loads(upstream)
    except ValueError:
        pass
    final = dict(upstream_php=upstream, worknode_extraction=report,
                 totals=dict(nodes=report['node_count'], edges=report['edge_count']))
    return types.CallToolResult(content=[types.TextContent(type='text', text=json.dumps(final, ensure_ascii=False))],
                                structuredContent=final, isError=False)


@asynccontextmanager
async def project_lock(database):
    from filelock import FileLock
    Path(database).parent.mkdir(parents=True, exist_ok=True)
    lock = FileLock(str(Path(database).parent / 'rebuild.lock'), thread_local=False)
    await asyncio.to_thread(lock.acquire, timeout=600)
    try:
        yield
    finally:
        await asyncio.to_thread(lock.release)


async def ensure_current(session, project, database):
    from core.context_mirror.codegraph_incremental import synchronize, PhpRefreshRequired
    try:
        return await asyncio.to_thread(synchronize, project, database)
    except PhpRefreshRequired:
        result = await rebuild(session, {'directory': str(project)}, project, database)
        if result.isError:
            raise ValueError('索引自动更新失败，本次查询已停止')
        return dict(status='rebuilt', reason='上游 PHP 或首次缓存初始化')


async def query_current(session, name, arguments, project, database):
    from core.context_mirror.codegraph_incremental import snapshot, saved_state
    from core.context_mirror.codegraph_scope import load_scope
    for _ in range(3):
        synchronization = await ensure_current(session, project, database)
        result = await execute_query(session, name, arguments, database, synchronization)
        scope = await asyncio.to_thread(load_scope, project)
        after = await asyncio.to_thread(snapshot, project, scope)
        if after == await asyncio.to_thread(saved_state, database):
            return result
    raise ValueError('源码在查询期间持续变化，本次未返回旧关系，请稍后重试')


async def execute_query(session, name, arguments, database, synchronization):
    if name == 'graph_stats':
        result = await session.call_tool(name, arguments)
        if result.isError:
            return result
        from core.context_mirror.codegraph import GraphStore
        from mcp import types
        upstream_stats = json.loads(next(block.text for block in result.content if block.type == 'text'))
        local = await asyncio.to_thread(GraphStore(database).stats)
        data = dict(upstream_stats, extraction=local.get('extraction'), provenance=local['provenance'], synchronization=synchronization)
        return types.CallToolResult(content=[types.TextContent(type='text', text=json.dumps(data, ensure_ascii=False))],
                                    structuredContent=data, isError=False)
    if name in ('symbol_trace', 'impact_analysis'):
        depth = arguments.get('depth', 3 if name == 'symbol_trace' else 10)
        if type(depth) is not int or not 1 <= depth <= 10:
            raise ValueError('关系追踪跳数必须为 1–10 的整数')
        # The pinned upstream expands hop == depth once more.
        # Compensate at the boundary so requested N means N hops.
        result = await session.call_tool(name, dict(arguments, depth=depth - 1))
        if result.isError:
            return result
        from mcp import types
        data = json.loads(next(block.text for block in result.content if block.type == 'text'))
        if name == 'impact_analysis':
            for group in data.values():
                if isinstance(group, dict) and 'stats' in group:
                    group['stats']['depth'] = depth
        return types.CallToolResult(content=[types.TextContent(type='text', text=json.dumps(data, ensure_ascii=False))],
                                    structuredContent=data if isinstance(data, dict) else None, isError=False)
    return await session.call_tool(name, arguments)


async def main():
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    from mcp.server import Server
    from mcp.server.stdio import stdio_server
    project = Path(os.environ['CODEGRAPH_PROJECT_ROOT']).resolve()
    database = str(Path(os.environ['CODEGRAPH_DB']).resolve())
    from core.context_mirror.codegraph_runtime import ensure_runtime
    node, upstream = await asyncio.to_thread(ensure_runtime)
    server = Server('codegraph-mcp-worknode')
    params = StdioServerParameters(command=node, args=[upstream], env=dict(os.environ), cwd=str(project))
    async with stdio_client(params) as streams:
        async with ClientSession(streams[0], streams[1], read_timeout_seconds=timedelta(seconds=600)) as session:
            await session.initialize()
            tools = (await session.list_tools()).tools
            for tool in tools:
                if tool.name == 'index_rebuild':
                    tool.description += ' WorkNode: only focus_directories are deeply parsed; other modules automatically get shallow public API signatures, parameter/return types, docs and candidate usage, without internal call resolution. No user-written contracts required. Reuse saved scope when omitted; first use must explicitly choose focus_directories or scope_mode=full.'
                    tool.inputSchema['properties'].update({
                        'scope_mode': dict(type='string', enum=['focus', 'full'], description='focus: 深入重点目录；full: 显式完整解析'),
                        'focus_directories': dict(type='array', items=dict(type='string'), minItems=1, description='项目内重点目录列表，按目录边界匹配'),
                        'blackbox_descriptions': dict(type='object', additionalProperties=dict(type='string'), description='兼容历史黑盒备注，可省略；公开接口和用法在重建时自动分析'),
                        'dependency_sources': dict(type='array', description='SDK、动态库与生成物的来源映射；产物不深入解析，按可读取源码 / 接口 / 文档核对边界', items=dict(type='object', required=['name', 'kind'], properties={
                            'name': dict(type='string'), 'kind': dict(type='string', enum=['sdk', 'shared_library', 'generated']),
                            **{key: dict(type='array', items=dict(type='string')) for key in ('matches', 'artifacts', 'source_directories', 'interface_directories', 'documents')},
                            'note': dict(type='string')})),
                    })
                if tool.name in ('symbol_trace', 'impact_analysis'):
                    tool.inputSchema['properties']['depth'].update(type='integer', minimum=1, maximum=10)
                if tool.name in ('symbol_search', 'symbol_inbound', 'symbol_outbound', 'symbol_trace', 'edge_search', 'graph_query', 'graph_stats'):
                    tool.description += ' WorkNode adds Module and API node types for black-box public interfaces, linked by EXPOSES_API and DECLARES_API. API metadata contains declaration signatures, docs and generated usage forms; these are not confirmed CALLS edges or full implementation analysis.'
                if tool.name != 'index_rebuild':
                    tool.description += ' WorkNode verifies source content before every query and automatically synchronizes changed, added and deleted files using saved scope; unchanged extraction is reused. A failed update stops the query instead of returning stale relations.'
                if tool.name == 'graph_query':
                    tool.description += ' Boundary knowledge evidence is available in worknode_index_diagnostics(category,file,status,data JSON): category=boundary_dependency lists all dependencies with knowledge_status, has_gap and evidence (project, skill documents, verified HTTP queries or standard interfaces); category=call_resolution keeps static unresolved calls, including calls with documented API coverage.'
            lock = asyncio.Lock()

            @server.list_tools()
            async def list_tools():
                return tools

            @server.call_tool()
            async def call_tool(name, arguments):
                if name == 'index_rebuild':
                    target = Path(arguments.get('directory', '')).resolve()
                    if target != project:
                        raise ValueError('本 MCP 实例只索引当前项目：' + str(project))
                    if arguments.get('db_path') and str(Path(arguments['db_path']).resolve()) != database:
                        raise ValueError('本项目 CODEGRAPH_DB 固定，不能切换其他项目数据库')
                    if arguments.get('project') not in (None, project.name):
                        raise ValueError('本项目图谱名称固定为：' + project.name)
                async with lock, project_lock(database):
                    if name == 'index_rebuild':
                        return await rebuild(session, arguments, project, database)
                    return await query_current(session, name, arguments, project, database)

            async with stdio_server() as transport:
                await server.run(transport[0], transport[1], server.create_initialization_options())


if __name__ == '__main__':
    asyncio.run(main())
