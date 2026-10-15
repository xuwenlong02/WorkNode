"""Read-only access to a codegraph-mcp SQLite graph and its source evidence."""
from contextlib import contextmanager
import json
from pathlib import Path
import sqlite3

SERVER_NAME = 'codegraph-mcp'
GRAPH_POLICY = ('代码符号及关系查询优先使用 codegraph-mcp：symbol_search 定位符号，'
                '目标模糊时先用 code_overview 查看预计算模块枢纽与入口线索，再定位具体符号。'
                '理解单个符号优先 symbol_context，一次获取签名、参数、返回类型、文档摘要、定义范围和一跳入向/出向关系及调用点；'
                '使用搜索返回的精确 qualified_name，同名候选用 node_id 消歧，并留意截断标记。'
                'symbol_inbound/symbol_outbound 查询直接关系，symbol_trace 查询有限深度影响链。'
                '关系查询优先 compact=true，留意截断和 confidence（confirmed/inferred/candidate）。'
                'impact_analysis 的 regression_tests 是按导入推导的建议回归集，未执行测试且不保证完整覆盖。'
                'signature_check 静态核验已索引 Python 调用参数，区分不匹配与未核验项；编辑后的签名提示也只覆盖有限静态调用。'
                'graph_stats 检查索引规模和提取器来源；查询前服务自动检测新增、修改和删除并更新索引，失败则停止查询。首次使用 index_rebuild 明确范围，后续源码变化无需反复手动全量重建。'
                '每个项目使用独立 CODEGRAPH_DB。索引仅代表提取器已识别的关系，'
                '零入边不证明没有引用；动态调用和未支持语言需按需读取源码验证。'
                'index_rebuild 沿用项目已保存的重点目录。首次先明确 focus_directories；不得默认全仓解析。'
                '范围外自动分析黑盒公开接口与用法，查看 Module / API 的声明、文档与 IMPORTS 边界；需要深入时显式扩展重点目录。'
                'SDK、动态库与生成物可用 dependency_sources 映射到源码、接口目录和文档；声明产物不深入解析。来源可定位与接口已识别分层记录，路径无效或仅有名称不能忽略缺口。'
                '依赖接口依据可来自项目、可用技能中的接口资料或已取得内容的查询、公开标准接口；不能因缺少内部调用边就判为知识缺口。'
                'graph_stats 的 extraction.dependency_knowledge 汇总接口覆盖；graph_query 可查询 worknode_index_diagnostics 中 category=boundary_dependency 的 data，查看技能来源、查询证据和 has_gap。')


def default_database(project):
    return str(Path(project).resolve() / '.worknode' / 'codegraph' / 'graph.db')


def configured_server(project):
    from core.ai_module.mcp.code_analysis import builtin_server
    return builtin_server(project) if project else None


def database_path(project, entry=None):
    entry = entry or configured_server(project)
    raw = (entry or {}).get('env', {}).get('CODEGRAPH_DB')
    path = Path(raw).expanduser() if raw else Path(default_database(project))
    return str((Path(project) / path).resolve() if not path.is_absolute() else path.resolve())


def configure_project(project, repository=None):
    """Compatibility migration for previously saved installation settings."""
    from core.ai_module.ai_config import load_config, save_config
    from core.ai_module.mcp.code_analysis import builtin_server
    entry = builtin_server(project)
    cfg = load_config(project)
    cfg.mcp_servers = [item for item in cfg.mcp_servers if item.get('name') != SERVER_NAME] + [entry]
    # Existing explicit denials continue to win over this allow rule.
    allow = 'mcp__' + SERVER_NAME + '__*'
    if allow not in cfg.allowed_tools:
        cfg.allowed_tools.append(allow)
    save_config(project, cfg)
    return entry


def _metadata(row):
    data = dict(row)
    for field in ('metadata', 'properties', 'data'):
        raw = data.get(field)
        if isinstance(raw, dict):
            data = {**raw, **data}
        elif isinstance(raw, str):
            try:
                value = json.loads(raw)
            except (TypeError, ValueError):
                continue
            if isinstance(value, dict):
                data = {**value, **data}
    return data


def node_data(row):
    raw = _metadata(row)
    def first(*keys):
        return next((raw[key] for key in keys if raw.get(key) is not None), None)
    return dict(id=str(raw['id']), type=str(raw.get('type') or ''), name=str(raw.get('name') or ''),
                qualified_name=str(raw.get('qualified_name') or raw.get('name') or raw['id']),
                file=first('file_path', 'file', 'path'),
                line=first('line_start', 'start_line', 'line'),
                end_line=first('line_end', 'end_line'),
                extractor=first('extractor', 'extractor_name', 'provenance'), raw=raw)


def edge_data(row):
    raw = _metadata(row)
    from .codegraph_evidence import confidence
    return dict(src=str(raw['source_id']), dst=str(raw['target_id']), kind=str(raw['type']),
                extractor=raw.get('extractor') or raw.get('extractor_name') or raw.get('provenance'),
                confidence=raw.get('confidence') or confidence(raw['type'], raw), raw=raw)


def type_registry(conn):
    exists = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='type_registry'").fetchone()
    if not exists:
        return {}
    return {(row['type'], row['kind']): row['extractor'] for row in conn.execute('SELECT * FROM type_registry')}


def apply_registry(data, registry, kind):
    if not data.get('extractor'):
        data['extractor'] = registry.get((data.get('type', data.get('kind')), kind))
    return data


class GraphStore:
    def __init__(self, path):
        self.path = Path(path).resolve()

    @contextmanager
    def connect(self):
        if not self.path.is_file():
            raise ValueError('索引数据库不存在，请先连接 MCP 并建立索引：' + str(self.path))
        conn = sqlite3.connect(self.path.as_uri() + '?mode=ro', uri=True, timeout=5)
        conn.row_factory = sqlite3.Row
        try:
            conn.execute('PRAGMA query_only=ON')
            conn.execute('BEGIN')
            for table, required in [('nodes', {'id', 'type'}), ('edges', {'source_id', 'target_id', 'type'})]:
                columns = {row['name'] for row in conn.execute('PRAGMA table_info(' + table + ')')}
                if not required <= columns:
                    raise ValueError('不兼容的 codegraph 数据库：' + table + ' 缺少 ' + ', '.join(sorted(required - columns)))
            yield conn
        finally:
            conn.close()

    def stats(self):
        with self.connect() as conn:
            result = dict(path=str(self.path), modified=self.path.stat().st_mtime, nodes={}, edges={}, provenance={})
            registry = type_registry(conn)
            for table in ('nodes', 'edges'):
                result[table] = {row['type']: row['count'] for row in conn.execute(
                    'SELECT type, COUNT(*) AS count FROM ' + table + ' GROUP BY type ORDER BY type')}
                columns = {row['name'] for row in conn.execute('PRAGMA table_info(' + table + ')')}
                providers = [f'x."{field}"' for field in ('extractor', 'extractor_name', 'provenance') if field in columns]
                for field in ('metadata', 'properties', 'data'):
                    if field in columns:
                        providers.append(f"json_extract(CASE WHEN json_valid(x.\"{field}\") THEN x.\"{field}\" ELSE '{{}}' END, '$.extractor')")
                join = ''
                if registry:
                    kind = 'node' if table == 'nodes' else 'edge'
                    join = f" LEFT JOIN type_registry r ON r.type=x.type AND r.kind='{kind}'"
                    providers.append('r.extractor')
                providers.append("'未提供'")
                expression = 'COALESCE(' + ','.join(providers) + ')' if len(providers) > 1 else providers[0]
                result['provenance'][table] = {str(row[0]): row[1] for row in conn.execute(
                    f'SELECT {expression}, COUNT(*) FROM {table} x {join} GROUP BY {expression}')}
            manifest = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='worknode_index_manifest'").fetchone()
            if manifest:
                row = conn.execute('SELECT data FROM worknode_index_manifest WHERE id=1').fetchone()
                result['extraction'] = json.loads(row['data']) if row else None
            result['type_registry'] = [{"type": kind, "kind": category, "extractor": provider}
                                       for (kind, category), provider in registry.items()]
            return result

    def search(self, query='', kind='', limit=100):
        limit = max(1, min(500, int(limit)))
        with self.connect() as conn:
            columns = {row['name'] for row in conn.execute('PRAGMA table_info(nodes)')}
            fields = [key for key in ('name', 'qualified_name', 'file_path', 'file', 'path') if key in columns]
            clauses, params = [], []
            if query and fields:
                # Literal substring search, including paths containing % or _.
                clauses.append('(' + ' OR '.join(f'instr(lower("{key}"), lower(?)) > 0' for key in fields) + ')')
                params.extend([query] * len(fields))
            elif query:
                raise ValueError('数据库没有可搜索的名称或路径字段')
            if kind:
                clauses.append('type = ?')
                params.append(kind)
            where = ' WHERE ' + ' AND '.join(clauses) if clauses else ''
            rows = conn.execute('SELECT * FROM nodes' + where + ' ORDER BY id LIMIT ?', params + [limit + 1]).fetchall()
            registry = type_registry(conn)
            return dict(nodes=[apply_registry(node_data(row), registry, 'node') for row in rows[:limit]], truncated=len(rows) > limit)

    def diagnostics(self, category='file', query='', limit=200):
        with self.connect() as conn:
            exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name='worknode_index_diagnostics'").fetchone()
            if not exists:
                return dict(rows=[], total=0, available=False, truncated=False)
            where = 'category=? AND (instr(lower(file), lower(?))>0 OR instr(lower(data), lower(?))>0)'
            params = [category, query, query]
            total = conn.execute('SELECT COUNT(*) FROM worknode_index_diagnostics WHERE ' + where, params).fetchone()[0]
            rows = conn.execute('SELECT data FROM worknode_index_diagnostics WHERE ' + where + ' ORDER BY id LIMIT ?',
                                params + [max(1, min(1000, limit))]).fetchall()
            return dict(rows=[json.loads(row[0]) for row in rows], total=total, available=True, truncated=total > len(rows))

    def coverage(self, project):
        result = self.stats()
        from .codegraph_incremental import saved_state, snapshot, changes
        state = saved_state(self.path)
        if state:
            from .codegraph_scope import load_scope
            scope = load_scope(project)
            delta = changes(state, snapshot(project, scope))
            result['freshness'] = dict(available=True, checked=len(state['inventory']), changed=delta['modified'],
                                       missing=delta['deleted'], added=delta['added'],
                                       note='按源码内容与文件清单核对；查询前自动同步变化')
            return result
        with self.connect() as conn:
            exists = conn.execute("SELECT 1 FROM sqlite_master WHERE name='worknode_index_diagnostics'").fetchone()
            if not exists:
                result['freshness'] = dict(available=False)
                return result
            rows = conn.execute("SELECT data FROM worknode_index_diagnostics WHERE category='file'").fetchall()
            changed, missing = [], []
            for row in rows:
                item = json.loads(row[0])
                try:
                    stat = (Path(project) / item['file']).stat()
                    if stat.st_mtime_ns != item['mtime_ns'] or stat.st_size != item['size']:
                        changed.append(item['file'])
                except OSError:
                    missing.append(item['file'])
            result['freshness'] = dict(available=True, checked=len(rows), changed=changed, missing=missing,
                                       note='按已索引文件的时间和大小检查；新增文件与 PHP 文件请重建确认')
        return result

    def neighborhood(self, node_id, direction='both', kind='', depth=1, node_limit=150, edge_limit=600):
        if direction not in ('both', 'in', 'out'):
            raise ValueError('关系方向无效')
        if not 1 <= int(depth) <= 5:
            raise ValueError('追踪深度应为 1–5')
        nodes, edges, seen_edges, truncated = {}, [], set(), False
        with self.connect() as conn:
            registry = type_registry(conn)
            row = conn.execute('SELECT * FROM nodes WHERE id = ?', (node_id,)).fetchone()
            if row is None:
                raise ValueError('符号已不存在，请刷新索引')
            nodes[str(row['id'])] = apply_registry(node_data(row), registry, 'node')
            frontier = [node_id]
            for _ in range(int(depth)):
                next_frontier = []
                for current in frontier:
                    where = {'in': 'target_id = ?', 'out': 'source_id = ?',
                             'both': '(source_id = ? OR target_id = ?)'}[direction]
                    params = [current, current] if direction == 'both' else [current]
                    if kind:
                        where += ' AND type = ?'
                        params.append(kind)
                    for raw in conn.execute('SELECT * FROM edges WHERE ' + where + ' LIMIT ?', params + [edge_limit + 1]):
                        edge = apply_registry(edge_data(raw), registry, 'edge')
                        signature = json.dumps(edge['raw'], sort_keys=True, default=str)
                        if signature in seen_edges:
                            continue
                        if len(edges) >= edge_limit:
                            truncated = True
                            break
                        ends = [edge['src'], edge['dst']]
                        new = [key for key in ends if key not in nodes]
                        if len(nodes) + len(new) > node_limit:
                            truncated = True
                            continue
                        valid = True
                        for key in new:
                            found = conn.execute('SELECT * FROM nodes WHERE id = ?', (key,)).fetchone()
                            if found is None:
                                valid = False
                                break
                            nodes[key] = apply_registry(node_data(found), registry, 'node')
                            next_frontier.append(key)
                        if valid:
                            edges.append(edge)
                            seen_edges.add(signature)
                frontier = next_frontier
                if not frontier:
                    break
        return dict(nodes=nodes, edges=edges, truncated=truncated)

    def validate(self):
        with self.connect() as conn:
            integrity = [row[0] for row in conn.execute('PRAGMA quick_check')]
            missing = conn.execute('SELECT COUNT(*) FROM edges e LEFT JOIN nodes s ON s.id=e.source_id '
                                   'LEFT JOIN nodes t ON t.id=e.target_id WHERE s.id IS NULL OR t.id IS NULL').fetchone()[0]
            return dict(integrity=integrity, dangling_edges=missing,
                        ok=integrity == ['ok'] and missing == 0,
                        note='一致性检查不代表语言覆盖完整，也不证明动态调用关系已全部解析。')


def source_evidence(project, node):
    root = Path(project).resolve()
    raw = node.get('raw', node)
    if raw.get('black_box'):
        if raw.get('boundary_node_id') or raw.get('boundary'):
            with GraphStore(default_database(project)).connect() as conn:
                if raw.get('boundary_node_id'):
                    row = conn.execute('SELECT * FROM nodes WHERE id=?', (raw['boundary_node_id'],)).fetchone()
                else:
                    row = conn.execute("SELECT * FROM nodes WHERE type='Module' AND qualified_name=?", ('blackbox::' + raw['boundary'],)).fetchone()
                if row:
                    raw = node_data(row)['raw']
        text = raw.get('usage_contract') or '尚无自动接口分析结果，请重建索引；无需填写黑盒约定。'
        if raw.get('interface_status'):
            status = {'identified': '已识别公开声明（不代表完整语义理解）', 'partial': '部分识别', 'unknown': '尚未确认公开接口'}
            basis = {'entrypoints_and_reexports': '入口文件与再导出', 'public_declaration_candidates': '未发现明确入口，按公开声明候选收集'}
            text += '\n识别状态：' + status.get(raw['interface_status'], raw['interface_status'])
            text += '\n识别依据：' + basis.get(raw.get('interface_basis'), '未记录')
        interfaces = raw.get('interfaces', [])
        if raw.get('signature'):
            interfaces = [dict(raw, file=node.get('file'), line=node.get('line'))]
            text = '公开接口声明（未展开内部实现）'
        for api in interfaces:
            text += '\n\n' + str(api.get('file', '')) + ':' + str(api.get('line', '')) + '\n' + api.get('signature', '')
            if api.get('parameters'):
                text += '\n参数：' + api['parameters']
            if api.get('returns'):
                text += '\n返回类型：' + api['returns']
            if api.get('documentation'):
                text += '\n接口说明：' + api['documentation']
            if api.get('usage'):
                text += '\n调用形式（由声明生成，未运行验证）：' + api['usage']
        for item in raw.get('usage_sites', []):
            text += f'\n\n候选用法：{item["file"]}:{item["line"]} {item["expression"]}\n' + item['note']
        for item in raw.get('interface_files', []):
            text += '\n接口分析：' + item['file'] + ' · ' + item['status'] + ' · ' + item['reason']
        if raw.get('interface_truncated'):
            text += '\n已达到浅层分析预算，部分接口尚未分析。需要时可加入重点目录深入解析。'
        if raw.get('legacy_notes'):
            text += '\n\n历史备注（非自动分析证据）：' + raw['legacy_notes']
        documents = raw.get('documentation')
        for item in documents if isinstance(documents, list) else []:
            text += '\n\n资料：' + item['file'] + '\n' + item['text']
        return dict(status='黑盒公开接口与用法：内部调用链未展开，请核对声明和资料依据。', source=text,
                    path=raw.get('boundary_path'), details=raw)
    file = node.get('file')
    if not file:
        return dict(status='索引未提供源码路径', source='', path=None)
    path = (root / str(file)).resolve()
    if not path.is_relative_to(root):
        return dict(status='源码路径超出当前项目，未读取', source='', path=None)
    if not path.is_file():
        return dict(status='源码文件不存在，索引可能已过期', source='', path=str(path))
    line = node.get('line')
    if not isinstance(line, int) or line < 1:
        return dict(status='源码文件存在；索引未提供有效的起始行（不猜测行号）', source='', path=str(path))
    with path.open('r', encoding='utf-8', errors='replace') as stream:
        import itertools
        rows = list(itertools.islice(stream, max(0, line - 4), line + 20))
    start = max(1, line - 3)
    source = '\n'.join(f'{start + index}: {value.rstrip()}' for index, value in enumerate(rows))
    status = ('索引行号已超出文件长度，请重建索引' if len(rows) < line - start + 1
              else '源码位置可读取；请核对符号及关系证据')
    return dict(status=status, source=source, path=str(path))
