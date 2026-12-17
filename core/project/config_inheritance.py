"""Snapshot parent configuration for base-directory workspaces and explicit child projects."""
import os
from pathlib import Path
import tempfile
import uuid
import copy

import yaml


def find_parent_project(project_dir: str) -> Path | None:
    """Use an explicit child-project relationship, otherwise the nearest ancestor."""
    root = Path(os.path.abspath(project_dir))
    settings = root / '.worknode/settings.yaml'
    if settings.is_file():
        try:
            meta = _read(settings).get(_META)
            if isinstance(meta, dict) and meta.get('explicit_parent'):
                recorded = meta.get('parent')
                if not isinstance(recorded, str) or not recorded or not Path(recorded).is_absolute():
                    raise ValueError('子项目记录的父项目路径无效')
                parent = Path(recorded).resolve()
                if parent == root.resolve():
                    raise ValueError('子项目不能把自己作为父项目')
                return parent
        except yaml.YAMLError:
            pass  # Invalid child configuration must not prevent ancestor discovery.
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


def inherited_project_context(value, parent):
    from core.ai_module.project_context import rebase_context
    context = rebase_context(value, parent)
    # Default working directories are local to each project. Explicit folders
    # and referenced documents retain the parent's selected locations.
    if value.get('code_roots') and value['code_roots'][0] == '.':
        context['code_roots'][0] = '.'
    return context


def inherit_parent_config(project_dir: str, parent_dir: str | None = None) -> Path | None:
    parent = Path(parent_dir).resolve() if parent_dir is not None else find_parent_project(project_dir)
    if parent is None:
        return None
    if not (parent / '.worknode').is_dir() and parent_dir is None:
        return None  # A detached child remains independently usable with its saved snapshot.
    data = inherited_config(project_dir, parent, explicit=parent_dir is not None)
    write_inherited_config(project_dir, data)
    return parent


def inherited_config(project_dir, parent, *, explicit):
    """Resolve local overrides before generating or writing a new child's notebook."""
    from core.ai_module.ai_config import default_config, to_dict, merge_config
    if parent == Path(project_dir).resolve() or not (parent / '.worknode').is_dir():
        raise ValueError('父项目不可用：' + str(parent))
    source = _read(parent / '.worknode/settings.yaml')
    source.pop(_META, None)
    if source.get('project_context'):
        source['project_context'] = inherited_project_context(source['project_context'], parent)
    # Available connections are global; activating one is a project decision.
    source['mcp_servers'] = []
    source['selected_mcp_servers'] = []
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
    metadata = {'parent': str(parent), 'effective': copy.deepcopy(effective), 'overrides': overrides}
    if explicit or isinstance(meta, dict) and meta.get('explicit_parent'):
        metadata['explicit_parent'] = True
    return dict(effective, **{_META: metadata})


def write_inherited_config(project_dir, data):
    destination = Path(project_dir) / '.worknode/settings.yaml'
    content = yaml.safe_dump(data, allow_unicode=True, sort_keys=False).encode('utf-8')
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        previous = destination.read_bytes()
        if previous == content:
            return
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
