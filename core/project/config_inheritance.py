"""Snapshot the nearest ancestor project's configuration when setting a base directory."""
import os
from pathlib import Path
import tempfile
import uuid
import copy

import yaml


def find_parent_project(project_dir: str) -> Path | None:
    """Exclude the child itself; the first ancestor with a .worknode directory wins."""
    root = Path(os.path.abspath(project_dir))
    for ancestor in root.parents:
        if (ancestor / '.worknode').is_dir():
            return ancestor
    return None


_META = '__worknode_inheritance__'


def _read(path):
    if not path.exists():
        return {}
    data = yaml.safe_load(path.read_bytes()) or {}
    if not isinstance(data, dict):
        raise ValueError(f'配置必须是 YAML 对象：{path}')
    return data


def _changes(before, after, prefix=()):
    for key in before.keys() | after.keys():
        if key not in after:
            yield prefix + (key,), None, True
        elif key not in before or before[key] != after[key]:
            if isinstance(before.get(key, {}), dict) and isinstance(after[key], dict) and after[key]:
                yield from _changes(before.get(key, {}), after[key], prefix + (key,))
            else:
                yield prefix + (key,), after[key], False


def _track(overrides, before, after):
    changes = list(overrides)
    for path, value, deleted in _changes(before, after):
        changes = [entry for entry in changes if tuple(entry['path'][:len(path)]) != path]
        if not deleted:
            changes.append({'path': list(path), 'value': value})
    return changes


def _apply(data, overrides):
    result = copy.deepcopy(data)
    for entry in overrides:
        target = result
        for key in entry['path'][:-1]:
            if not isinstance(target.get(key), dict):
                target[key] = {}
            target = target[key]
        target[entry['path'][-1]] = copy.deepcopy(entry['value'])
    return result


def preserve_inheritance_on_save(project_dir, data):
    """Track actual UI changes; a full form save must not pin unchanged inherited fields."""
    from core.ai_module.ai_config import from_dict, to_dict
    old = _read(Path(project_dir) / '.worknode/settings.yaml')
    meta = old.pop(_META, None)
    if not isinstance(meta, dict):
        return data
    overrides = _track(meta.get('overrides', []), meta.get('effective', {}), old)
    overrides = _track(overrides, to_dict(from_dict(old)), data)
    return dict(data, **{_META: dict(meta, effective=copy.deepcopy(data), overrides=copy.deepcopy(overrides))})


def inherit_parent_config(project_dir: str) -> Path | None:
    from core.ai_module.ai_config import default_config, to_dict, merge_config
    parent = find_parent_project(project_dir)
    if parent is None:
        return None
    source = _read(parent / '.worknode/settings.yaml')
    source.pop(_META, None)
    source = merge_config(to_dict(default_config()), source)
    destination = Path(project_dir) / '.worknode/settings.yaml'
    local = _read(destination)
    meta = local.pop(_META, None)
    if isinstance(meta, dict):
        overrides = _track(meta.get('overrides', []), meta.get('effective', {}), local)
    else:
        # Existing configuration without provenance belongs to the child.
        overrides = _track([], {}, local)
    effective = _apply(source, overrides)
    data = dict(effective, **{_META: {'parent': str(parent), 'effective': copy.deepcopy(effective), 'overrides': overrides}})
    content = yaml.safe_dump(data, allow_unicode=True, sort_keys=False).encode('utf-8')
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        previous = destination.read_bytes()
        if previous == content:
            return parent
        backups = destination.parent / 'config_backups'
        backups.mkdir(exist_ok=True)
        (backups / f'settings-{uuid.uuid4().hex}.yaml').write_bytes(previous)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=destination.parent, prefix='.settings-', suffix='.tmp', delete=False) as stream:
            temporary = stream.name
            stream.write(content)
        os.replace(temporary, destination)
        temporary = None
    finally:
        if temporary is not None:
            os.unlink(temporary)
    return parent
