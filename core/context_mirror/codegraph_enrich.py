"""Supplement upstream PHP extraction with WorkNode's local multi-language facts."""
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
import json
from pathlib import Path
import sqlite3
from time import perf_counter


def enrich_graph(project, database, scope=None, inventory=None, incremental=False):
    from .codegraph_incremental import INTERFACE_CACHE
    entries = {}
    if incremental:
        with closing(sqlite3.connect(database)) as conn:
            if conn.execute("SELECT 1 FROM sqlite_master WHERE name='worknode_interface_cache'").fetchone():
                entries = {row[0]: json.loads(row[1]) for row in conn.execute('SELECT file,data FROM worknode_interface_cache')}
    token = INTERFACE_CACHE.set(dict(entries=entries, used={}))
    try:
        return _enrich_graph(project, database, scope, inventory, incremental)
    finally:
        INTERFACE_CACHE.reset(token)


def _enrich_graph(project, database, scope=None, inventory=None, incremental=False):
    from core.context_mirror.graph import _canon, _manual_language
    from core.context_mirror.symbol_graph import _LANG_BY_EXT
    from core.context_mirror.codegraph_scope import is_focused, blackbox_root, boundary_description, scoped_inventory
    started = perf_counter()
    root = Path(project).resolve()
    scope = scope or dict(mode='full', focus_directories=[], blackbox_descriptions={})
    if inventory is None:
        inventory, inventory_truncated = scoped_inventory(root, scope)
    else:
        from core.context_mirror.graph import _MAX_FILES
        inventory_truncated = len(inventory) >= _MAX_FILES
    focused_files = [rel for rel in inventory if is_focused(root, rel, scope)]
    blackbox_files = [rel for rel in inventory if not is_focused(root, rel, scope)]
    blackbox_set = set(blackbox_files)
    files = [rel for rel in inventory if Path(rel).suffix.lower() != '.php' or rel in blackbox_set]
    boundaries = {rel: blackbox_root(root, rel, scope) for rel in blackbox_files}
    descriptions = {rel: boundary_description(root, rel, scope) for rel in sorted(set(boundaries.values()))}
    # Upstream parses PHP. Local indexing never downloads grammars implicitly;
    # unsupported languages retain file nodes and explicit coverage warnings.
    def supported(path):
        ext = Path(path).suffix.lower()
        return is_focused(root, path, scope) and ext in _LANG_BY_EXT and _manual_language(ext) is not None
    focus_paths = [str(root / rel) for rel in focused_files if Path(rel).suffix.lower() != '.php']
    from .codegraph_incremental import extract_files, INTERFACE_CACHE
    graph, imports, cache, file_facts, reused_files, saved_candidates, timings = extract_files(root, database, focus_paths, supported, incremental)
    parse_ms, extract_ms = timings['parse_ms'], timings['extract_ms']
    interface_started = perf_counter()
    from .codegraph_interfaces import analyze_boundaries
    interface_report = analyze_boundaries(root, descriptions, boundaries, inventory, imports, graph.calls)
    interface_ms = (perf_counter() - interface_started) * 1000
    dependency_started = perf_counter()
    from .codegraph_dependencies import analyze_dependencies
    dependency_rows, dependency_report = analyze_dependencies(root, focused_files, inventory, scope, descriptions)
    dependency_ms = (perf_counter() - dependency_started) * 1000
    diagnostics = []
    language_files = {}
    symbol_counts = Counter(symbol.file for symbol in graph.symbols.values())
    dependency_counts = Counter()
    for rel in files:
        key, ext = _canon(rel), Path(rel).suffix.lower()
        tree = cache.get(key)
        focused = is_focused(root, rel, scope)
        fact = file_facts.get(key, {})
        if not focused:
            status, reason = 'black_box', '主动作为黑盒：自动分析对外接口与用法，未构建内部符号和调用图'
        elif ext not in _LANG_BY_EXT:
            status, reason = 'file_only', '尚未实现该语言的符号提取规则'
        elif not supported(rel):
            status, reason = 'file_only', '本机缺少离线语法解析器'
        elif tree is None and not fact.get('parsed'):
            try:
                empty = not (root / rel).read_text(encoding='utf-8', errors='replace').strip()
            except OSError:
                empty = False
            status, reason = ('empty', '文件为空，没有待提取的语法或符号') if empty else ('not_parsed', '文件读取或语法解析失败，未生成语法树')
        elif fact.get('syntax_error'):
            status, reason = 'syntax_error', '语法树含错误节点；保留可提取的符号，关系可能不完整'
        else:
            status, reason = 'parsed', '已构建语法树并执行符号提取'
        maximum_depth = fact.get('ast_depth', 0)
        try:
            stat = (root / rel).stat()
            stamp, size = stat.st_mtime_ns, stat.st_size
        except OSError:
            stamp, size = None, None
        data = dict(file=rel, language=ext, status=status, reason=reason, symbols=symbol_counts[key],
                    ast_depth=maximum_depth, mtime_ns=stamp, size=size, boundary=boundaries.get(rel))
        diagnostics.append(('file', rel, status, json.dumps(data, ensure_ascii=False)))
        counts = language_files.setdefault(ext, dict(files=0, focused_files=0, blackbox_files=0, parsed_files=0, symbol_files=0, symbols=0, ast_depth=0))
        counts['files'] += 1
        counts['focused_files'] += focused
        counts['blackbox_files'] += not focused
        counts['parsed_files'] += fact.get('parsed', False)
        counts['symbol_files'] += symbol_counts[key] > 0
        counts['symbols'] += symbol_counts[key]
        counts['ast_depth'] = max(counts['ast_depth'], maximum_depth)
    for dependency in dependency_rows:
        state = ('project' if is_focused(root, dependency['resolved_file'], scope) else 'black_box') if dependency['resolved_file'] else 'outside_or_unresolved'
        dependency_counts[state] += 1
        data = json.dumps(dependency, ensure_ascii=False)
        diagnostics.append(('boundary_dependency', dependency['file'], dependency['status'], data))
        if dependency['has_gap']:
            diagnostics.append(('dependency', dependency['file'], dependency['status'], data))
    boundary_by_file = {_canon(rel): boundary for rel, boundary in boundaries.items()}
    call_covered = 0
    dependencies_by_file, shadow_cache = {}, {}
    for dependency in dependency_rows:
        dependencies_by_file.setdefault(_canon(dependency['file']), []).append(dependency)
    for call in graph.calls:
        if not call.resolved:
            blackbox_dependencies = sorted({boundary_by_file[target] for target in imports.get(call.file, set()) if target in boundary_by_file})
            data = dict(file=call.file, line=call.line, caller=call.caller_name, target=call.callee_name,
                        kind=call.kind, confidence='candidate', blackbox_dependencies=blackbox_dependencies,
                        reason='静态解析未定位到唯一的项目内目标；可能是外部依赖、动态接收者或当前规则未覆盖'
                        + ('。当前文件还依赖未深入的黑盒：' + '、'.join(blackbox_dependencies) + '；未推断此调用的黑盒内部目标' if blackbox_dependencies else ''))
            from .codegraph_dependencies import covered_call, covered_candidate
            dependencies = dependencies_by_file.get(call.file, [])
            if call.file in reused_files:
                candidates = saved_candidates.get((call.file, call.line, call.callee_name), [])
                proof = covered_candidate(candidates, dependencies)
            else:
                candidates = []
                proof = covered_call(call, cache, dependencies, candidates, shadow_cache)
            data.update(has_gap=proof is None, interface_coverage=proof, import_candidates=candidates)
            if proof:
                call_covered += 1
                data['reason'] = '静态调用目标尚未定位，但此接口已有依赖资料依据，不计接口知识缺口'
            serialized = json.dumps(data, ensure_ascii=False)
            diagnostics.append(('call_resolution', call.file, 'covered' if proof else 'unresolved', serialized))
            if proof is None:
                diagnostics.append(('call', call.file, 'unresolved', serialized))
    report = dict(updated_at=datetime.now(timezone.utc).isoformat(), project=str(root),
                  provider='worknode:tree-sitter', file_extensions=dict(Counter(Path(rel).suffix.lower() for rel in files)),
                  semantic_extensions=sorted({Path(s.rel).suffix.lower() for s in graph.symbols.values()}),
                  file_level_only_extensions=sorted({Path(rel).suffix.lower() for rel in files if is_focused(root, rel, scope) and not supported(rel)}),
                  syntax_error_files=[key for key, fact in file_facts.items() if fact['syntax_error']],
                  unresolved_calls=sum(not edge.resolved for edge in graph.calls),
                  call_interfaces_covered=call_covered, call_interface_gaps=sum(not edge.resolved for edge in graph.calls) - call_covered,
                  unresolved_inheritance=0, truncated=graph.truncated or inventory_truncated, source_files=len(files),
                  languages=language_files, parse_ms=round(parse_ms, 2), extract_ms=round(extract_ms, 2),
                  resolved_calls=sum(edge.resolved for edge in graph.calls),
                  dependencies=dict(dependency_counts), dependency_knowledge=dependency_report, dependency_ms=round(dependency_ms, 2),
                  scope=scope, focused_source_files=len(focused_files), blackbox_source_files=len(blackbox_files),
                  inventory_source_files=len(inventory), blackbox_modules=len(descriptions),
                  blackbox_api_count=sum(row['api_count'] for row in interface_report.values()),
                  blackbox_interface_report=interface_report, interface_ms=round(interface_ms, 2),
                  ast_max_depth=max((row['ast_depth'] for row in language_files.values()), default=0))
    report['incremental'] = dict(enabled=incremental, parsed_files=len(file_facts) - len(reused_files), reused_files=len(reused_files))
    with closing(sqlite3.connect(database, timeout=30)) as conn, conn:
        conn.execute('PRAGMA foreign_keys=ON')
        # The upstream owns PHP types. Per-row metadata owns the provenance of
        # supplemental nodes/edges, avoiding the registry's one-provider-per-type limit.
        conn.execute('CREATE TABLE IF NOT EXISTS worknode_index_manifest (id INTEGER PRIMARY KEY, data TEXT NOT NULL)')
        conn.execute('CREATE TABLE IF NOT EXISTS worknode_index_diagnostics '
                     '(id INTEGER PRIMARY KEY, category TEXT, file TEXT, status TEXT, data TEXT)')
        conn.execute('DELETE FROM worknode_index_diagnostics')
        existing_nodes = {(row[1], row[3], row[4]): row for row in conn.execute(
            "SELECT id,type,name,qualified_name,file_path,start_line,end_line,metadata FROM nodes WHERE json_extract(metadata, '$.worknode_provider') = 1")}
        existing_edges = {(row[1], row[2], row[3]): row for row in conn.execute(
            "SELECT id,source_id,target_id,type,metadata FROM edges WHERE json_extract(metadata, '$.worknode_provider') = 1")}
        used_nodes, desired_edges = set(), {}
        project_row = conn.execute("SELECT id FROM nodes WHERE type='Project' AND file_path=?", (str(root),)).fetchone()
        if not project_row:
            raise ValueError('上游索引缺少当前项目节点，未追加多语言数据')
        project_id = project_row[0]
        ids, symbol_ids = {}, {}
        def node(kind, name, qualified, path, line, end_line, provider, **details):
            metadata = json.dumps(dict(worknode_provider=1, extractor=provider, language=Path(path).suffix.lower(), **details), ensure_ascii=False)
            values = (kind, name, qualified, str(root / path), line, end_line, metadata)
            previous = existing_nodes.get((kind, qualified, str(root / path)))
            if previous:
                node_id = previous[0]
                if previous[1:] != values:
                    conn.execute('UPDATE nodes SET type=?,name=?,qualified_name=?,file_path=?,start_line=?,end_line=?,metadata=? WHERE id=?', (*values, node_id))
            else:
                node_id = conn.execute('INSERT INTO nodes(type,name,qualified_name,file_path,start_line,end_line,metadata) VALUES(?,?,?,?,?,?,?)', values).lastrowid
            used_nodes.add(node_id)
            return node_id
        def edge(source, target, kind, provider, **evidence):
            from .codegraph_evidence import confidence
            details = dict(worknode_provider=1, extractor=provider, **evidence)
            details['confidence'] = confidence(kind, details)
            desired_edges[(source, target, kind)] = json.dumps(details, ensure_ascii=False)
        module_ids = {}
        for rel, description in descriptions.items():
            module_ids[rel] = node('Module', Path(rel).name, 'blackbox::' + rel, rel, None, None,
                                   'worknode:boundary', black_box=True, boundary_path=rel, **description)
            edge(project_id, module_ids[rel], 'CONTAINS_MODULE', 'worknode:boundary')
            diagnostics.append(('boundary', rel, 'black_box', json.dumps(dict(file=rel, status='black_box',
                                reason=description['note'], **description), ensure_ascii=False)))
        for rel in files:
            key = _canon(rel)
            boundary = boundaries.get(rel)
            ids[key] = node('File', Path(rel).name, str(root / rel), rel, 1, None, 'worknode:file',
                            black_box=boundary is not None, boundary_path=boundary, boundary_node_id=module_ids.get(boundary))
            edge(project_id, ids[key], 'CONTAINS_FILE', 'worknode:file')
            if boundary is not None:
                edge(module_ids[boundary], ids[key], 'CONTAINS_FILE', 'worknode:boundary')
        for boundary, description in descriptions.items():
            for api in description.get('interfaces', []):
                api_id = node('API', api['name'], 'api::' + api['file'] + '::' + api['qualified_name'],
                              api['file'], api['line'], api['line'], 'worknode:public-interface',
                              black_box=True, boundary_path=boundary, analysis_level='interface', api_kind=api['kind'], **{
                                  key: value for key, value in api.items() if key not in ('name', 'qualified_name', 'file', 'line', 'kind')})
                edge(module_ids[boundary], api_id, 'EXPOSES_API', 'worknode:public-interface')
                if _canon(api['file']) in ids:
                    edge(ids[_canon(api['file'])], api_id, 'DECLARES_API', 'worknode:public-interface')
        for row in conn.execute("SELECT id,file_path FROM nodes WHERE type='File' AND json_extract(metadata, '$.worknode_provider') IS NULL"):
            try:
                ids[_canon(Path(row[1]).relative_to(root).as_posix())] = row[0]
            except ValueError:
                continue
        kinds = dict(function='Function', method='Method', constructor='Method', **{'class': 'Class'},
                     interface='Interface', enum='Enum', field='Property', type='Type', struct='Struct', lambda_='Function')
        for key, symbol in graph.symbols.items():
            if symbol.file not in ids:
                continue
            provider = 'worknode:symbol:' + _LANG_BY_EXT.get(Path(symbol.rel).suffix.lower(), 'unknown')
            symbol_ids[key] = node(kinds.get(symbol.kind, symbol.kind.title()), symbol.name,
                                   symbol.key, symbol.rel, symbol.line, symbol.end_line, provider,
                                   signature=symbol.signature, params=symbol.params, returns=symbol.returns,
                                   doc=symbol.doc, metadata_truncated=symbol.metadata_truncated,
                                   declarations=symbol.declarations)
            edge(ids[symbol.file], symbol_ids[key], 'DEFINES', provider)
        for key, symbol in graph.symbols.items():
            if key not in symbol_ids or not symbol.scope_chain:
                continue
            parents = [other for other in graph.symbols.values()
                       if other.file == symbol.file and other.qualified == symbol.scope_chain and other.key in symbol_ids]
            if len(parents) == 1:
                edge(symbol_ids[parents[0].key], symbol_ids[key],
                     'HAS_PROPERTY' if symbol.kind == 'field' else 'HAS_METHOD', 'worknode:symbol')
        call_sites = {}
        for call in graph.calls:
            if call.resolved and call.caller_key in symbol_ids and call.callee_key in symbol_ids:
                identity = (symbol_ids[call.caller_key], symbol_ids[call.callee_key])
                call_sites.setdefault(identity, set()).add((call.file, call.line, call.col))
        for (caller, callee), locations in call_sites.items():
            sites = [dict(file=file, line=line, col=col) for file, line, col in sorted(locations)]
            edge(caller, callee, 'CALLS', 'worknode:call', resolved=True, **sites[0], call_sites=sites)
        for inherit in graph.inherits:
            if inherit.child_key not in symbol_ids:
                continue
            candidates = [s for s in graph.symbols.values() if s.key in symbol_ids and s.kind in ('class', 'interface', 'struct')
                          and (s.qualified == inherit.parent_name or s.name == inherit.parent_name)]
            local = [s for s in candidates if s.file == inherit.file]
            candidates = local or candidates
            if inherit.resolved and len(candidates) == 1:
                edge(symbol_ids[inherit.child_key], symbol_ids[candidates[0].key],
                     'IMPLEMENTS' if inherit.kind == 'implements' else 'EXTENDS', 'worknode:inheritance',
                     file=inherit.file, line=inherit.line, resolved=True)
            else:
                report['unresolved_inheritance'] += 1
                data = dict(file=inherit.file, line=inherit.line, caller=inherit.child_name, target=inherit.parent_name,
                            reason='继承或实现目标未解析，或项目中存在多个同名候选，未强行连接')
                diagnostics.append(('inheritance', inherit.file, 'unresolved', json.dumps(data, ensure_ascii=False)))
        for source, targets in imports.items():
            for target in targets:
                if source in ids and target in ids:
                    edge(ids[source], ids[target], 'IMPORTS', 'worknode:import')
        for kind in set(kinds.values()) | {'File', 'Module', 'API'}:
            conn.execute('INSERT OR IGNORE INTO type_registry(type,kind,extractor,description) VALUES(?,?,?,?)',
                         (kind, 'node', 'worknode:boundary' if kind == 'Module' else 'worknode:public-interface' if kind == 'API' else 'worknode:symbol',
                          'Black-box boundary; internals not parsed' if kind == 'Module' else 'Public declaration only; no implementation call resolution' if kind == 'API' else 'Local multi-language extraction; see per-node metadata'))
        for kind in ('CALLS', 'EXTENDS', 'IMPLEMENTS', 'IMPORTS', 'DEFINES', 'CONTAINS_FILE', 'CONTAINS_MODULE', 'HAS_METHOD', 'HAS_PROPERTY', 'EXPOSES_API', 'DECLARES_API'):
            conn.execute('INSERT OR IGNORE INTO type_registry(type,kind,extractor,description) VALUES(?,?,?,?)',
                         (kind, 'edge', 'worknode:boundary' if kind == 'CONTAINS_MODULE' else 'worknode:public-interface' if kind in ('EXPOSES_API', 'DECLARES_API') else 'worknode:graph', 'Local extraction; see per-edge metadata'))
        for identity, previous in existing_edges.items():
            if identity not in desired_edges:
                conn.execute('DELETE FROM edges WHERE id=?', (previous[0],))
        for identity, metadata in desired_edges.items():
            previous = existing_edges.get(identity)
            if previous:
                if previous[4] != metadata:
                    conn.execute('UPDATE edges SET metadata=? WHERE id=?', (metadata, previous[0]))
            else:
                conn.execute('INSERT OR IGNORE INTO edges(source_id,target_id,type,metadata) VALUES(?,?,?,?)', (*identity, metadata))
        for previous in existing_nodes.values():
            if previous[0] not in used_nodes:
                conn.execute('DELETE FROM edges WHERE source_id=? OR target_id=?', (previous[0], previous[0]))
                conn.execute('DELETE FROM nodes WHERE id=?', (previous[0],))
        conn.execute('CREATE TABLE IF NOT EXISTS worknode_file_facts(file TEXT PRIMARY KEY,data TEXT NOT NULL)')
        conn.execute('DELETE FROM worknode_file_facts')
        conn.executemany('INSERT INTO worknode_file_facts VALUES(?,?)', [(key, json.dumps(fact, ensure_ascii=False)) for key, fact in file_facts.items()])
        conn.execute('CREATE TABLE IF NOT EXISTS worknode_interface_cache(file TEXT PRIMARY KEY,data TEXT NOT NULL)')
        conn.execute('DELETE FROM worknode_interface_cache')
        conn.executemany('INSERT INTO worknode_interface_cache VALUES(?,?)', [(key, json.dumps(item, ensure_ascii=False)) for key, item in INTERFACE_CACHE.get()['used'].items()])
        report['symbol_count'] = len(symbol_ids)
        from .codegraph_evidence import annotate_edges
        from .codegraph_overview import cache_overview
        annotate_edges(conn)
        cache_overview(conn, root)
        report['node_count'] = conn.execute('SELECT COUNT(*) FROM nodes').fetchone()[0]
        report['edge_count'] = conn.execute('SELECT COUNT(*) FROM edges').fetchone()[0]
        report['local_total_ms'] = round((perf_counter() - started) * 1000, 2)
        conn.executemany('INSERT INTO worknode_index_diagnostics(category,file,status,data) VALUES(?,?,?,?)', diagnostics)
        conn.execute('INSERT OR REPLACE INTO worknode_index_manifest(id,data) VALUES(1,?)', (json.dumps(report, ensure_ascii=False),))
    return report
