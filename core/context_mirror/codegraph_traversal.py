"""Bounded SQLite traversals with stable symbol identities and exact hop counts."""
from collections import deque

from .codegraph import GraphStore
from .codegraph_evidence import compact_relations, confidence, metadata

IMPACT_EDGES = ['CALLS', 'DISPATCHES_JOB', 'TRIGGERS_OBSERVER', 'DISPATCHES_EVENT', 'HANDLES_EVENT']
MAX_SCAN_EDGES = 10000


def resolve(conn, qualified_name, node_id=None):
    if not isinstance(qualified_name, str) or not qualified_name.strip():
        raise ValueError('qualified_name 必须是 symbol_search 返回的精确限定名')
    if node_id is not None and type(node_id) is not int:
        raise ValueError('node_id 必须是整数')
    where, params = 'qualified_name=?', [qualified_name]
    if node_id is not None:
        where += ' AND id=?'
        params.append(node_id)
    rows = conn.execute('SELECT * FROM nodes WHERE ' + where + ' ORDER BY id LIMIT 2', params).fetchall()
    if len(rows) > 1:
        raise ValueError('限定名存在多个符号，请先用 symbol_context 获取候选，再附带 node_id 消歧')
    return dict(rows[0]) if rows else None


def limits(depth, limit, edge_type):
    if type(depth) is not int or not 1 <= depth <= 10:
        raise ValueError('关系追踪跳数必须为 1–10 的整数')
    if type(limit) is not int or not 1 <= limit <= 500:
        raise ValueError('limit 必须是 1–500 的整数')
    types = [edge_type] if isinstance(edge_type, str) else edge_type
    if types is not None and (not isinstance(types, list) or not 1 <= len(types) <= 32 or
                              any(not isinstance(item, str) or not item for item in types)):
        raise ValueError('edge_type 必须是关系类型或包含 1–32 个类型的列表')
    return types


def relation(raw, via_id):
    row = dict(raw)
    row['metadata'] = metadata(row['metadata'])
    row['edge_metadata'] = metadata(row['edge_metadata'])
    row['confidence'] = confidence(row['edge_type'], row['edge_metadata'],
                                   metadata(row.pop('source_metadata')), metadata(row.pop('target_metadata')))
    row['via_id'] = via_id
    return row


def symbol_relations(database, qualified_name, direction, edge_type=None, limit=50, compact=False, node_id=None):
    types = limits(1, limit, edge_type)
    this_end, other_end = ('target_id', 'source_id') if direction == 'inbound' else ('source_id', 'target_id')
    with GraphStore(database).connect() as conn:
        root = resolve(conn, qualified_name, node_id)
        if root is None:
            return dict(groups=[], returned=0, total=0, truncated=False, status='not_found') if compact else []
        where, params = f'e.{this_end}=?', [root['id']]
        if types:
            where += ' AND e.type IN (' + ','.join('?' for _ in types) + ')'
            params.extend(types)
        total = conn.execute('SELECT COUNT(*) FROM edges e WHERE ' + where, params).fetchone()[0]
        rows = [relation(row, root['id']) for row in conn.execute(
            f'SELECT n.*,e.id AS edge_id,e.type AS edge_type,e.metadata AS edge_metadata, '
            f's.file_path AS call_file,s.metadata AS source_metadata,t.metadata AS target_metadata '
            f'FROM edges e JOIN nodes n ON n.id=e.{other_end} JOIN nodes s ON s.id=e.source_id '
            f'JOIN nodes t ON t.id=e.target_id WHERE {where} ORDER BY e.id LIMIT ?', params + [limit])]
        if compact:
            return dict(compact_relations(rows, total > len(rows)), total=total, status='ok')
        for row in rows:
            row['truncated'] = total > len(rows)
        return rows


def walk(conn, root, direction, types, depth, limit):
    if direction not in ('inbound', 'outbound'):
        raise ValueError('direction 必须是 inbound 或 outbound')
    this_end, other_end = ('target_id', 'source_id') if direction == 'inbound' else ('source_id', 'target_id')
    queue, visited, rows, scanned = deque([(root['id'], 0)]), {root['id']}, [], 0
    while queue:
        current, hop = queue.popleft()
        if hop >= depth:
            continue
        where, params = f'e.{this_end}=?', [current]
        if types:
            where += ' AND e.type IN (' + ','.join('?' for _ in types) + ')'
            params.extend(types)
        found = conn.execute(f'SELECT n.*, e.id AS edge_id, e.type AS edge_type, e.metadata AS edge_metadata, '
                             f's.file_path AS call_file, s.metadata AS source_metadata, t.metadata AS target_metadata '
                             f'FROM edges e JOIN nodes n ON n.id=e.{other_end} '
                             f'JOIN nodes s ON s.id=e.source_id JOIN nodes t ON t.id=e.target_id '
                             f'WHERE {where} ORDER BY e.id LIMIT ?', params + [MAX_SCAN_EDGES - scanned + 1])
        for raw in found:
            scanned += 1
            if scanned > MAX_SCAN_EDGES:
                return rows, True
            if raw['id'] in visited:
                continue
            if len(rows) >= limit:
                return rows, True
            row = relation(raw, current)
            row.update(hop=hop + 1, via_id=current)
            rows.append(row)
            visited.add(row['id'])
            queue.append((row['id'], hop + 1))
    return rows, False


def symbol_trace(database, qualified_name, direction='inbound', edge_type=None, depth=3, limit=100,
                 compact=False, node_id=None):
    types = limits(depth, limit, edge_type)
    with GraphStore(database).connect() as conn:
        root = resolve(conn, qualified_name, node_id)
        rows, truncated = walk(conn, root, direction, types, depth, limit) if root else ([], False)
        if compact:
            return dict(compact_relations(rows, truncated), status='ok' if root else 'not_found', depth=depth)
        for row in rows:
            row['truncated'] = truncated
        return rows


def table_mappings(conn, symbols, limit):
    """Retain the upstream's Laravel model-to-table evidence for visited members."""
    rows, seen, ids = [], set(), sorted({row['id'] for row in symbols})
    for start in range(0, len(ids), 400):
        batch = ids[start:start + 400]
        placeholders = ','.join('?' for _ in batch)
        found = conn.execute(
            'SELECT n.*,e.id AS edge_id,e.source_id AS via_id,e.type AS edge_type,e.metadata AS edge_metadata, '
            's.file_path AS call_file,s.metadata AS source_metadata,n.metadata AS target_metadata '
            'FROM edges e JOIN nodes n ON n.id=e.target_id JOIN nodes s ON s.id=e.source_id '
            f'WHERE e.type=\'MAPS_TO_TABLE\' AND (e.source_id IN ({placeholders}) OR e.source_id IN '
            f'(SELECT source_id FROM edges WHERE type IN (\'HAS_METHOD\',\'HAS_PROPERTY\') AND target_id IN ({placeholders}))) '
            'ORDER BY e.id LIMIT ?', batch + batch + [limit + 1])
        for raw in found:
            if raw['id'] in seen:
                continue
            if len(rows) >= limit:
                return rows, True
            row = relation(raw, raw['via_id'])
            row['hop'] = 0
            rows.append(row)
            seen.add(row['id'])
    return rows, False


def impact_analysis(database, qualified_name, direction='both', edge_type=None, depth=10, limit=200,
                    compact=False, node_id=None):
    types = limits(depth, limit, edge_type) or IMPACT_EDGES
    if direction not in ('both', 'inbound', 'outbound'):
        raise ValueError('direction 必须是 both、inbound 或 outbound')
    with GraphStore(database).connect() as conn:
        root = resolve(conn, qualified_name, node_id)
        affected, result = {root['file_path']} if root and root.get('file_path') else set(), {}
        for side in (['outbound', 'inbound'] if direction == 'both' else [direction]):
            rows, truncated = walk(conn, root, side, types, depth, limit) if root else ([], False)
            affected.update(row['file_path'] for row in rows if row.get('file_path'))
            groups = {}
            for row in rows:
                groups.setdefault(row['edge_type'], []).append(row)
            if root:
                tables, tables_truncated = table_mappings(conn, [root] + rows, max(0, limit - len(rows)))
                if tables:
                    groups['MAPS_TO_TABLE'] = tables
                truncated |= tables_truncated
            result['downstream' if side == 'outbound' else 'upstream'] = dict(
                by_edge_type={kind: compact_relations(items, truncated) if compact else items for kind, items in groups.items()},
                stats=dict(nodesVisited=len(rows) + bool(root), depth=depth), truncated=truncated)
        from .codegraph_regression import regression_tests
        result.update(regression_tests(conn, affected))
        result.update(status='ok' if root else 'not_found', affected_files=sorted(affected),
                      truncated=result['regression_tests_truncated'] or any(group.get('truncated') for group in result.values() if isinstance(group, dict)))
        return result
