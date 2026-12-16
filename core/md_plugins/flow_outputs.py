"""Persist only verified, declared outputs within one flow invocation."""
from hashlib import sha256
import json
from pathlib import Path

from core.atomic_json import atomic_json
from .node_parameters import checked_outputs, resolve_inputs, value_text
from .node_execution import node_execution


class FlowOutputs:
    def __init__(self, folder, rules=''):
        self.path = Path(folder) / 'outputs.json'
        self.rules = rules
        self.signatures = {}

    def load(self, ordered):
        try:
            data = json.loads(self.path.read_text(encoding='utf-8'))
        except (FileNotFoundError, ValueError, RecursionError):
            data = {}
        values = {}
        completed = set()
        for node in ordered:
            # Keep a valid prefix even when new stages have been appended.
            key = [self.rules, node.id, node.body, [self.signatures[name] for name in node.deps]]
            self.signatures[node.id] = sha256(json.dumps(key).encode()).hexdigest()
            if node.submitted or not completed.issuperset(node.deps):
                continue
            completed.add(node.id)
            entry = data.get(node.id) if isinstance(data, dict) else None
            if not isinstance(entry, dict) or entry.get('signature') != self.signatures[node.id]:
                continue
            try:
                values[node.id] = checked_outputs(node_execution(node.body).parameters['outputs'], entry)
            except (KeyError, ValueError):
                continue
        return values

    def save(self, values):
        atomic_json(self.path, {node: dict(signature=self.signatures[node], outputs=output)
                                for node, output in values.items()})


def displayed_outputs(folder, chart):
    """Use the invocation's recorded rules for a read-only view, never for resuming."""
    try:
        rules = (Path(folder) / 'rules-fingerprint.txt').read_text(encoding='utf8').strip()
    except (OSError, ValueError):
        rules = ''
    try:
        return FlowOutputs(folder, rules).load(chart.ordered())
    except (OSError, KeyError, ValueError):
        return {}


def runtime_fields(node, values, report):
    outputs = values.get(node.id, {})
    if outputs:
        # Older builds appended this exact JSON block to the human-readable file.
        report = report.removesuffix('\n\n输出参数\n' + value_text(outputs))
    try:
        inputs = resolve_inputs(node_execution(node.body).parameters, values)
    except ValueError:
        inputs = {}
    return dict(inputs=inputs, outputs=outputs, conclusion=report[:16000])
