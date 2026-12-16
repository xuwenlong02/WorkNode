"""Rebuildable UI-only positions; no execution configuration is stored here."""
import hashlib
import json
import math

from PyQt6.QtCore import QSettings
from core.md_plugins.flowchart_edit import canvas_document
from core.md_plugins.flowchart_layout import GEOMETRY
from ui.settings_store import app_settings


class FlowchartViewState:
    def __init__(self, settings=None):
        self.settings = settings if settings is not None else app_settings('FlowchartViews',factory=QSettings)

    @staticmethod
    def _key(document):
        names = {n['id']: n['data']['name'] for n in document['nodes']}
        graph = ['dagre-balanced-v1', GEOMETRY, document['name'], document['direction'], sorted(names.values()),
                 sorted((names[e['sourceNodeID']], names[e['targetNodeID']]) for e in document['edges'])]
        return hashlib.sha256(json.dumps(graph, ensure_ascii=True).encode()).hexdigest()

    def restore(self, document):
        try:
            positions = json.loads(self.settings.value(self._key(document), '{}'))
            if not isinstance(positions, dict):
                return document
            restored = []
            for node in document['nodes']:
                position = positions.get(node['data']['name'])
                if isinstance(position, dict) and all(isinstance(position.get(k), (float, int))
                        and math.isfinite(position[k]) and abs(position[k]) < 10_000_000 for k in ('x', 'y')):
                    restored.append((node, position))
            if restored and len(restored) == len(document['nodes']):
                for node, position in restored:
                    node['meta']['position'] = position
                document['autoLayout'] = False
        except (ValueError, TypeError):
            pass  # View caches can always be discarded.
        return document

    def save(self, raw, document, *, feedback=False):
        positions = {n['data']['name']: n.get('meta', {}).get('position') for n in document['nodes']}
        self.settings.setValue(self._key(canvas_document(raw, feedback=feedback)), json.dumps(positions))
