"""Precomputed file summaries and a pull-only map of the indexed project."""
import json
from pathlib import Path, PurePosixPath

from .codegraph import GraphStore
from .codegraph_evidence import metadata

_STRUCTURAL = {'CONTAINS_FILE', 'CONTAINS_MODULE', 'DEFINES', 'HAS_METHOD', 'HAS_PROPERTY', 'EXPOSES_API', 'DECLARES_API'}


def cache_overview(conn, project):
    root = Path(project).resolve()
    nodes, files = {}, {}
    for raw in conn.execute('SELECT id,type,name,qualified_name,file_path,start_line,metadata FROM nodes'):
        node_id, kind, name, qualified, file, line, encoded = raw
        if not file or kind in ('Project', 'Module'):
            continue
        try:
            rel = Path(file).resolve().relative_to(root).as_posix()
        except ValueError:
            continue
        facts = metadata(encoded)
        nodes[node_id] = rel
        row = files.setdefault(rel, dict(file=rel, symbols=0, inbound=0, outbound=0, summary='', black_box=False, entries=[]))
        row['black_box'] |= bool(facts.get('black_box'))
        if kind != 'File':
            row['symbols'] += 1
            summary = facts.get('doc') or facts.get('documentation') or ''
            if summary and not row['summary']:
                row['summary'] = summary.splitlines()[0][:240]
        reason = None
        if kind in ('API', 'Route'):
            reason = 'public_api_declaration' if kind == 'API' else 'route_declaration'
        elif kind in ('Function', 'Method') and (name.lower() in ('main', '__main__', 'bootstrap', 'run_server') or
                                                name.lower().endswith('handler') or name.startswith(('handle_', 'on_'))):
            reason = 'name_heuristic'
        if reason:
            row['entries'].append(dict(id=node_id, name=name, qualified_name=qualified, type=kind,
                                       file=rel, start_line=line, reason=reason, confidence='inferred'))
    for source, target, kind in conn.execute('SELECT source_id,target_id,type FROM edges'):
        if kind in _STRUCTURAL:
            continue
        if source in nodes:
            files[nodes[source]]['outbound'] += 1
        if target in nodes:
            files[nodes[target]]['inbound'] += 1
    conn.execute('CREATE TABLE IF NOT EXISTS worknode_overview_files(path TEXT PRIMARY KEY,data TEXT NOT NULL)')
    conn.execute('DELETE FROM worknode_overview_files')
    conn.executemany('INSERT INTO worknode_overview_files VALUES(?,?)',
                     [(rel, json.dumps(row, ensure_ascii=False)) for rel, row in sorted(files.items())])


def code_overview(database, directory='', limit=20):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('limit 必须是 1–100 的整数')
    path = PurePosixPath(directory.replace('\\', '/'))
    if path.is_absolute() or '..' in path.parts or ':' in str(path):
        raise ValueError('directory 必须是项目内的相对目录')
    directory = '' if str(path) == '.' else str(path).rstrip('/')
    with GraphStore(database).connect() as conn:
        if not conn.execute("SELECT 1 FROM sqlite_master WHERE name='worknode_overview_files'").fetchone():
            raise ValueError('概览缓存尚未生成，请按已保存范围重建索引')
        prefix = directory + '/'
        rows = conn.execute('SELECT data FROM worknode_overview_files WHERE ?=\'\' OR path=? OR substr(path,1,length(?))=? ORDER BY path',
                            (directory, directory, prefix, prefix))
        modules, entries, total_files = {}, [], 0
        for encoded, in rows:
            file = json.loads(encoded)
            total_files += 1
            module = PurePosixPath(file['file']).parent.as_posix()
            row = modules.setdefault(module, dict(path=module, files=0, blackbox_files=0, symbols=0, inbound=0, outbound=0, summary=''))
            for key in ('symbols', 'inbound', 'outbound'):
                row[key] += file[key]
            row['files'] += 1
            row['blackbox_files'] += file['black_box']
            row['summary'] = row['summary'] or file['summary']
            entries.extend(dict(entry, degree=file['inbound'] + file['outbound']) for entry in file['entries'])
    ranked = sorted(modules.values(), key=lambda row: (-row['inbound'] - row['outbound'], row['path']))
    entries.sort(key=lambda row: (-row['degree'], row['qualified_name']))
    for entry in entries:
        entry.pop('degree')
    return dict(directory=directory or '.', indexed_files=total_files, modules=ranked[:limit], modules_total=len(ranked),
                entry_symbols=entries[:limit], entry_symbols_total=len(entries),
                truncated=len(ranked) > limit or len(entries) > limit,
                note='仅概览已索引范围；枢纽按非结构边入度/出度排序，摘要取声明文档，入口为命名或公开声明线索，不证明实际启动路径。')
