"""Consistent static-evidence labels and compact relationship rendering."""
from collections import defaultdict
import json

STRUCTURAL = {'CONTAINS_FILE', 'CONTAINS_MODULE', 'DEFINES', 'HAS_METHOD', 'HAS_PROPERTY',
              'EXPOSES_API', 'DECLARES_API', 'IMPORTS'}


def metadata(value):
    return json.loads(value) if isinstance(value, str) and value else value or {}


def confidence(kind, evidence, source=None, target=None):
    if evidence.get('candidate') or evidence.get('resolved') is False:
        return 'candidate'
    if any(item.get('inferred') for item in (evidence, source or {}, target or {})) or evidence.get('inherited'):
        return 'inferred'
    if evidence.get('resolved') is True or kind in STRUCTURAL:
        return 'confirmed'
    return 'inferred'


def annotate_edges(conn):
    """Persist evidence labels during indexing, including untouched upstream edges."""
    nodes = {row[0]: metadata(row[1]) for row in conn.execute('SELECT id,metadata FROM nodes')}
    updates = []
    for edge_id, src, dst, kind, encoded in conn.execute('SELECT id,source_id,target_id,type,metadata FROM edges'):
        data = metadata(encoded)
        label = confidence(kind, data, nodes.get(src), nodes.get(dst))
        if data.get('confidence') != label:
            updates.append((json.dumps(dict(data, confidence=label), ensure_ascii=False), edge_id))
    conn.executemany('UPDATE edges SET metadata=? WHERE id=?', updates)


def calls_summary(evidence, source_file=None):
    sites = evidence.get('call_sites') or ([dict(file=evidence.get('file') or source_file, line=evidence['line'])]
                                          if evidence.get('line') is not None else [])
    grouped = defaultdict(set)
    for site in sites:
        grouped[site.get('file') or source_file or ''].add((site.get('line'), site.get('col')))
    result = []
    for file, locations in sorted(grouped.items()):
        lines = sorted({line for line, _ in locations if isinstance(line, int)})
        result.append(dict(file=file or None, count=len(locations), lines=lines[:50], truncated=len(lines) > 50))
    return result


def compact_relations(rows, truncated=False):
    groups = defaultdict(list)
    seen = set()
    for row in rows:
        edge = metadata(row.get('edge_metadata'))
        identity = (row.get('id'), row.get('edge_type'), row.get('via_id'))
        if identity in seen:
            continue
        seen.add(identity)
        facts = metadata(row.get('metadata'))
        item = {key: row[key] for key in ('id', 'name', 'qualified_name', 'type', 'edge_type', 'hop', 'via_id', 'confidence') if key in row}
        item.update(start_line=row.get('start_line'), signature=facts.get('signature', ''),
                    doc=facts.get('doc', facts.get('documentation', '')),
                    calls=calls_summary(edge, row.get('call_file')), metadata_truncated=facts.get('metadata_truncated', []))
        groups[row.get('file_path') or ''].append(item)
    return dict(groups=[dict(file=file or None, relations=items) for file, items in sorted(groups.items())],
                returned=len(seen), truncated=truncated)
