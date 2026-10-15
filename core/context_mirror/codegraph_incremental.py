"""Content fingerprints and reusable per-file extraction for graph synchronization."""
from contextlib import closing
from contextvars import ContextVar
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
from time import perf_counter

VERSION = 3
INTERFACE_CACHE = ContextVar('codegraph_interface_cache', default=None)


def fingerprint(path, limit=None):
    path = Path(path)
    try:
        stat = path.stat()
        if not path.is_file():
            return dict(directory=path.is_dir())
        if limit == 0:
            return dict(size=stat.st_size)
        digest = hashlib.sha256()
        with path.open('rb') as stream:
            remaining = limit
            while remaining is None or remaining > 0:
                block = stream.read(65536 if remaining is None else min(65536, remaining))
                if not block:
                    break
                digest.update(block)
                if remaining is not None:
                    remaining -= len(block)
        return dict(size=stat.st_size, digest=digest.hexdigest())
    except FileNotFoundError:
        return None


def snapshot(project, scope):
    from .codegraph_scope import scoped_inventory, is_focused, blackbox_root
    from .codegraph_dependency_sources import _source_files, artifact_dependencies, CODE_EXTENSIONS, DOCUMENT_EXTENSIONS
    root = Path(project).resolve()
    inventory, truncated = scoped_inventory(root, scope)
    files = {}
    for relative in inventory:
        files[relative] = fingerprint(root / relative, None if is_focused(root, relative, scope) else 192 * 1024)
    documents = {root / name for name in ('README.md', 'package.json', 'pubspec.yaml')}
    for relative in inventory:
        boundary = blackbox_root(root, relative, scope)
        directory = root / boundary
        if not directory.is_dir():
            directory = directory.parent
        documents.update(directory / name for name in ('README.md', 'readme.md', 'README.rst', 'package.json', 'pubspec.yaml'))
    for rule in scope.get('dependency_sources', []):
        documents.update((root / path).resolve() for path in rule['documents'])
        for key in ('source_directories', 'interface_directories'):
            for raw in rule[key]:
                directory = (root / raw).resolve()
                documents.add(directory)
                if directory.is_dir():
                    found, _ = _source_files(directory)
                    documents.update(found)
        # Track presence, never read or load binary artifacts.
        for row in artifact_dependencies(root, {'dependency_sources': [rule]}):
            location = row['file']
            files['artifact:' + location] = dict(available=row['artifact_available'])
    for path in sorted(documents):
        files['evidence:' + str(path)] = fingerprint(path, 192 * 1024 if path.suffix.lower() in CODE_EXTENSIONS | DOCUMENT_EXTENSIONS else 0)
    return dict(version=VERSION, scope=scope, files=files, inventory=inventory, truncated=truncated)


def saved_state(database):
    if not Path(database).is_file():
        return None
    with closing(sqlite3.connect(Path(database).as_uri() + '?mode=ro', uri=True)) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='worknode_sync_state'").fetchone():
            return None
        row = conn.execute('SELECT data FROM worknode_sync_state WHERE id=1').fetchone()
        return json.loads(row[0]) if row else None


def save_state(database, state):
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute('CREATE TABLE IF NOT EXISTS worknode_sync_state(id INTEGER PRIMARY KEY,data TEXT NOT NULL)')
        conn.execute('INSERT OR REPLACE INTO worknode_sync_state VALUES(1,?)', (json.dumps(state, ensure_ascii=False),))


def invalidate_state(database):
    if not Path(database).is_file():
        return
    with closing(sqlite3.connect(database)) as conn, conn:
        if conn.execute("SELECT 1 FROM sqlite_master WHERE name='worknode_sync_state'").fetchone():
            conn.execute('DELETE FROM worknode_sync_state')


def changes(before, after):
    old, new = (before or {}).get('files', {}), after['files']
    return dict(added=sorted(new.keys() - old.keys()), deleted=sorted(old.keys() - new.keys()),
                modified=sorted(key for key in new.keys() & old.keys() if new[key] != old[key]))


class PhpRefreshRequired(ValueError):
    pass


def synchronize(project, database):
    """Caller holds the project writer lock. Fail closed; never serve a stale graph."""
    from .codegraph_scope import load_scope
    from .codegraph_enrich import enrich_graph
    scope = load_scope(project)
    if scope is None:
        raise ValueError('请先重建索引并选择重点目录；自动更新不会默认解析整个项目')
    current = snapshot(project, scope)
    before = saved_state(database)
    delta = changes(before, current)
    if before and before.get('version') == VERSION and before.get('scope') == scope and not any(delta.values()):
        return dict(status='current', **delta)
    from .codegraph_scope import is_focused
    php = lambda state: {rel: state['files'].get(rel) for rel in state['inventory'] if rel.endswith('.php') and is_focused(project, rel, state['scope'])}
    if not before or before.get('version') != VERSION or not Path(database).is_file() or php(before) != php(current) or before.get('scope') != scope:
        raise PhpRefreshRequired('需要初始化索引缓存或刷新上游 PHP 索引')
    invalidate_state(database)
    for attempt in range(3):
        report = enrich_graph(project, database, scope, current['inventory'], incremental=True)
        after = snapshot(project, scope)
        if current == after:
            save_state(database, after)
            return dict(status='updated', **delta, parsed_files=report['incremental']['parsed_files'])
        if php(current) != php(after):
            raise PhpRefreshRequired('更新期间 PHP 源码继续变化')
        current = after
    raise ValueError('源码在更新索引期间持续变化，本次未返回图谱查询结果，请稍后重试')


def ensure_local_current(project, database):
    """UI readers share the same synchronization policy as MCP readers."""
    return read_current(project, database, lambda: None)


def read_current(project, database, read):
    from filelock import FileLock
    from .codegraph_scope import scope_path
    if not Path(database).is_file() or not scope_path(project).is_file():
        return read()
    from .codegraph import configured_server
    from core.ai_module.mcp.code_analysis.client import run_server
    from .codegraph_scope import load_scope
    for _ in range(3):
        with FileLock(str(Path(database).parent / 'rebuild.lock'), timeout=600):
            try:
                synchronize(project, database)
            except PhpRefreshRequired:
                pass
            else:
                result = read()
                if snapshot(project, load_scope(project)) == saved_state(database):
                    return result
                continue
        # Release the writer lock before the subprocess takes it.
        run_server(configured_server(project), str(project), tool_name='graph_stats')
    raise ValueError('源码在查询期间持续变化，本次未返回图谱结果，请稍后重试')


def load_facts(database):
    with closing(sqlite3.connect(database)) as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='worknode_file_facts'").fetchone():
            return {}, {}
        facts = {row[0]: json.loads(row[1]) for row in conn.execute('SELECT file,data FROM worknode_file_facts')}
        candidates = {}
        for row in conn.execute("SELECT data FROM worknode_index_diagnostics WHERE category='call_resolution'"):
            item = json.loads(row[0])
            candidates[(item['file'], item['line'], item['target'])] = item.get('import_candidates', [])
        return facts, candidates


def extract_files(project, database, paths, supported, incremental):
    from .graph import preparse_ast_cache, _canon, _get_parser, _import_nodes, _specs_from_text, _resolve_spec
    from .symbol_graph import build_symbol_graph, SymbolGraph, SymbolInfo, CallEdge, InheritEdge
    old, candidates = load_facts(database) if incremental else ({}, {})
    graph, facts, imports = SymbolGraph(), {}, {}
    timings = dict(parse_ms=0, extract_ms=0)
    reused = set()
    selected, changed = [], []
    for absolute in paths:
        relative = Path(absolute).relative_to(project).as_posix()
        key = _canon(relative)
        if not supported(absolute):
            continue
        stamp = fingerprint(absolute)
        previous = old.get(key)
        selected.append((absolute, key, stamp, previous))
        if not previous or previous.get('fingerprint') != stamp:
            changed.append(absolute)
    started = perf_counter()
    # Keep the existing bounded parallel parser for full builds and multi-file edits.
    trees = preparse_ast_cache(str(project), source_files=changed)
    timings['parse_ms'] = (perf_counter() - started) * 1000
    for absolute, key, stamp, previous in selected:
        if previous and previous.get('fingerprint') == stamp:
            fact = previous
            reused.add(key)
        else:
            started = perf_counter()
            local = build_symbol_graph(str(project), file_ast_cache=trees, source_files=[absolute])
            tree = trees.get(key)
            depth = 0
            if tree is not None:
                stack = [(tree.root_node, 0)]
                while stack:
                    node, level = stack.pop()
                    depth = max(depth, level)
                    stack.extend((child, level + 1) for child in node.named_children)
            text = Path(absolute).read_text(encoding='utf-8', errors='ignore')
            ext = Path(absolute).suffix.lower()
            parser = _get_parser(ext)
            nodes = _import_nodes(text, ext, parser, tree=tree) if parser is not None and tree is not None else [text]
            specs = [spec for node in nodes or [] for spec in _specs_from_text(node, ext)]
            fact = dict(fingerprint=stamp, graph=local.to_dict(), specs=specs,
                        parsed=tree is not None, syntax_error=bool(tree is not None and tree.root_node.has_error),
                        ast_depth=depth, empty=not text.strip())
            timings['extract_ms'] += (perf_counter() - started) * 1000
        started = perf_counter()
        facts[key] = fact
        for symbol in fact['graph']['symbols']:
            graph.add_symbol(SymbolInfo(**deepcopy(symbol)))
        for call in fact['graph']['calls']:
            graph.add_call(CallEdge(**call))
        for inherit in fact['graph']['inherits']:
            graph.add_inherit(InheritEdge(**inherit))
        graph.truncated |= fact['graph']['truncated']
        imports[key] = {_canon(target) for spec in fact['specs']
                        if (target := _resolve_spec(spec, str(Path(absolute).parent), str(project)))}
        timings['extract_ms'] += (perf_counter() - started) * 1000
    return graph, imports, trees, facts, reused, candidates, timings


def cached_interface(project, relative, scan):
    cache = INTERFACE_CACHE.get()
    if cache is None:
        return scan(project, relative)
    path = (Path(project) / relative).resolve()
    if not path.is_relative_to(Path(project).resolve()):
        return scan(project, relative)
    key = str(path)
    stamp = fingerprint(path, 192 * 1024)
    item = cache['entries'].get(key)
    if not item or item.get('fingerprint') != stamp:
        item = dict(fingerprint=stamp, result=scan(project, relative))
    cache['used'][key] = item
    return deepcopy(item['result'])
