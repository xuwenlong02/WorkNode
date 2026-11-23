"""One persistent architecture; zoom only reveals children in existing regions."""
from collections import Counter, defaultdict, deque
from pathlib import Path


class CodeMap:
    def __init__(self, snapshot):
        self.snapshot = snapshot
        self.nodes = {node['id']: dict(node) for node in snapshot['nodes']}
        self.edges = list(snapshot['edges'])
        self.expanded = {'project', *(node['id'] for node in self.nodes.values() if node['kind'] == 'layer')}
        self.loaded_regions = {}
        self._index()

    def _index(self):
        self.children = defaultdict(list)
        self.adjacent = defaultdict(list)
        for node in self.nodes.values():
            if node.get('parent') in self.nodes:
                self.children[node['parent']].append(node['id'])
        for edge in self.edges:
            self.adjacent[edge['src']].append(edge)
            self.adjacent[edge['dst']].append(edge)

    def ancestors(self, key):
        result, seen = [], set()
        while key in self.nodes and key not in seen:
            seen.add(key)
            result.append(key)
            key = self.nodes[key].get('parent')
        return list(reversed(result))

    def search(self, text, limit=60):
        text = text.strip().casefold()
        return [node for node in self.nodes.values() if text and text in (
            node['label']+' '+node.get('file', '')).casefold()][:limit]

    def overview(self):
        return 'project'

    def needs_region(self, key):
        node = self.nodes[key]
        return key not in self.loaded_regions and bool(node.get('source_files') or node.get('file'))

    def merge(self, region):
        root = region['root']
        old = self.loaded_regions.get(root)
        if old:
            return  # Repeated viewport requests are idempotent.
        for node in region['nodes']:
            current = self.nodes.get(node['id'])
            if current:
                node = {**current, **node, 'parent': current.get('parent')}
            self.nodes[node['id']] = node
        self.edges.extend(region['edges'])
        self.loaded_regions[root] = region
        self.snapshot['loaded_regions'] = list(self.loaded_regions)
        self.nodes[root]['detail'] = region['summary']
        self.expanded.add(root)
        self._index()

    def metrics(self):
        # A subregion reuses facts, so count only non-overlapping region coverage.
        covered, coverage = set(), []
        for region in sorted(self.loaded_regions.values(), key=lambda value: -len(value['source_files'])):
            if not covered.intersection(region['source_files']):
                coverage.extend(region.get('coverage', []))
                covered.update(region['source_files'])
        return dict(coverage=coverage, unsupported=self.snapshot.get('unsupported', []),
                    symbols=sum(node['kind'] not in ('file', 'directory', 'project', 'layer', 'module', 'group', 'dependency', 'sdk', 'external')
                                for node in self.nodes.values()), indexed_files=len(covered))

    def project(self, focus='project'):
        if focus not in self.nodes:
            focus = 'project'
        visible, pending = set(), deque(self.children['project'])
        while pending:
            key = pending.popleft()
            if key in visible:
                continue
            visible.add(key)
            if key in self.expanded:
                pending.extend(self.children[key])
        def representative(key):
            return next((item for item in reversed(self.ancestors(key)) if item in visible), None)
        counts, roads = Counter(), {}
        for edge in self.edges:
            a, b = representative(edge['src']), representative(edge['dst'])
            if a and b and a != b:
                key = (a, b, edge['kind'], edge.get('label', edge['kind']))
                counts[key] += edge.get('count', 1)
                roads[key] = edge
        nodes = []
        order = {key: index for index, key in enumerate(self.nodes)}
        for key in sorted(visible, key=lambda key: (len(self.ancestors(key)), order[key])):
            node = self.nodes[key]
            nodes.append(dict(id=key, label=node['label'], kind=node['kind'], parent_id=node.get('parent', 'project'),
                              depth=len(self.ancestors(key))-1, detail=node.get('detail', ''),
                              confidence=node.get('confidence', 'verified'),
                              expandable=bool(node.get('expandable') or self.children[key]), expanded=key in self.expanded,
                              needs_analysis=self.needs_region(key),
                              analyzed=key in self.loaded_regions, children=len(self.children[key]),
                              weight=max(1, len(node.get('source_files', [])))))
        edges = [dict(id=f'road{index}', source=a, target=b, kind=kind, count=count, label=label,
                      detail=roads[key].get('detail', ''), evidence=roads[key].get('evidence', []),
                      confidence=roads[key].get('confidence', 'verified'))
                 for index, (key, count) in enumerate(counts.items()) for a, b, kind, label in [key]]
        return {'map_id': self.snapshot.get('map_id', ''), 'focus': focus, 'nodes': nodes, 'edges': edges,
            'geometry': self.snapshot.get('geometry', {}), 'total': len(nodes),
            'breadcrumbs': [{'id': key, 'label': self.nodes[key]['label']} for key in self.ancestors(focus)]}


def add_file(nodes, path, project, roots):
    path, project = Path(path).resolve(), Path(project).resolve()
    base = project if path.is_relative_to(project) else next(root for root in roots if path.is_relative_to(root))
    parent = 'project'
    if base!=project:
        key = 'dir:'+str(base)
        nodes.setdefault(key, {'id': key, 'label': str(base), 'kind': 'directory', 'parent': parent})
        parent = key
    current = base
    for part in path.relative_to(base).parts[:-1]:
        current /= part
        key = 'dir:'+str(current)
        nodes.setdefault(key, {'id': key, 'label': part, 'kind': 'directory', 'parent': parent})
        parent = key
    key = 'file:'+str(path)
    nodes[key] = {'id': key, 'label': path.name, 'kind': 'file', 'parent': parent, 'file': str(path), 'line': 1}
    return key
