"""One bounded, read-only snapshot of a symbol and its direct relationships."""
import json

from .codegraph import GraphStore
from .codegraph_evidence import confidence

MAX_CALL_SITES = 50


def _metadata(raw):
    value = raw.get('metadata')
    return json.loads(value) if isinstance(value, str) and value else value or {}


def _symbol(row, declarations=True):
    raw = dict(row)
    metadata = _metadata(raw)
    result = {key: raw.get(key) for key in ('id', 'type', 'name', 'qualified_name')}
    result.update(source=dict(file=raw.get('file_path'), start_line=raw.get('start_line'), end_line=raw.get('end_line')),
                  signature=metadata.get('signature', ''), params=metadata.get('params', metadata.get('parameters', [])),
                  returns=metadata.get('returns', ''), doc=metadata.get('doc', metadata.get('documentation', '')),
                  metadata_truncated=metadata.get('metadata_truncated', []))
    for key in ('extractor', 'black_box', 'analysis_level'):
        if key in metadata:
            result[key] = metadata[key]
    if declarations and 'declarations' in metadata:
        result['declarations'] = metadata['declarations']
    return result


def _edge(row, source_file):
    raw = dict(row)
    metadata = _metadata(raw)
    result = dict(id=raw['id'], type=raw['type'])
    result['confidence'] = metadata.get('confidence') or confidence(raw['type'], metadata)
    for key in ('extractor', 'resolved', 'inferred'):
        if key in metadata:
            result[key] = metadata[key]
    sites = metadata.get('call_sites', [])
    if not sites and metadata.get('line') is not None:
        sites = [dict(file=metadata.get('file') or source_file, line=metadata['line'])]
    result.update(call_sites=sites[:MAX_CALL_SITES], call_sites_total=len(sites),
                  call_sites_truncated=len(sites) > MAX_CALL_SITES)
    return result


def _neighbors(conn, node_id, direction, edge_types, limit):
    this_end, other_end = ('target_id', 'source_id') if direction == 'inbound' else ('source_id', 'target_id')
    where, params = f'e.{this_end}=?', [node_id]
    if edge_types:
        where += ' AND e.type IN (' + ','.join('?' for _ in edge_types) + ')'
        params.extend(edge_types)
    total = conn.execute('SELECT COUNT(*) FROM edges e WHERE ' + where, params).fetchone()[0]
    rows = conn.execute(f'SELECT e.*, n.file_path AS source_file FROM edges e '
                        f'JOIN nodes n ON n.id=e.source_id WHERE {where} ORDER BY e.type,e.id LIMIT ?',
                        params + [limit]).fetchall()
    relations = []
    for row in rows:
        other = conn.execute('SELECT * FROM nodes WHERE id=?', (row[other_end],)).fetchone()
        if other is not None:
            relations.append(dict(symbol=_symbol(other, declarations=False), edge=_edge(row, row['source_file'])))
    return dict(total=total, returned=len(relations), truncated=total > len(relations), relations=relations)


def symbol_context(database, qualified_name, edge_type=None, limit=30, node_id=None):
    """Resolve exact names, then read both directions in the same SQLite transaction."""
    if not isinstance(qualified_name, str) or not qualified_name.strip():
        raise ValueError('qualified_name 必须是非空的精确限定名，请先用 symbol_search 定位')
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('每个方向的关系数量 limit 必须是 1–100 的整数')
    if node_id is not None and type(node_id) is not int:
        raise ValueError('node_id 必须是整数')
    edge_types = [edge_type] if isinstance(edge_type, str) else edge_type
    if edge_types is not None and (not isinstance(edge_types, list) or not edge_types or
                                   len(edge_types) > 32 or any(not isinstance(t, str) or not t for t in edge_types)):
        raise ValueError('edge_type 必须是关系类型或包含 1–32 个类型的列表')
    with GraphStore(database).connect() as conn:
        where, params = 'qualified_name=?', [qualified_name]
        if node_id is not None:
            where += ' AND id=?'
            params.append(node_id)
        total = conn.execute('SELECT COUNT(*) FROM nodes WHERE ' + where, params).fetchone()[0]
        rows = conn.execute('SELECT * FROM nodes WHERE ' + where + ' ORDER BY id LIMIT 21', params).fetchall()
        if not rows:
            return dict(status='not_found', qualified_name=qualified_name)
        if total > 1:
            return dict(status='ambiguous', qualified_name=qualified_name, total=total,
                        candidates=[_symbol(row, declarations=False) for row in rows[:20]], truncated=total > 20,
                        hint='使用 symbol_search 定位后，附带 node_id 消歧；不会自动合并同名符号')
        return dict(status='ok', symbol=_symbol(rows[0]),
                    inbound=_neighbors(conn, rows[0]['id'], 'inbound', edge_types, limit),
                    outbound=_neighbors(conn, rows[0]['id'], 'outbound', edge_types, limit))
