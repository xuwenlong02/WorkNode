"""Persisted project analysis boundaries; outside code stays an explicit black box."""
import json
import os
from pathlib import Path


def scope_path(project):
    return Path(project).resolve() / '.worknode' / 'codegraph' / 'scope.json'


def normalize_scope(project, value, allow_missing=False):
    root = Path(project).resolve()
    mode = value.get('mode', 'focus')
    if mode not in ('focus', 'full'):
        raise ValueError('解析模式必须为 focus 或 full')
    paths = value.get('focus_directories') or []
    if not isinstance(paths, list) or any(not isinstance(item, str) or not item.strip() for item in paths):
        raise ValueError('重点目录必须为非空路径列表')
    selected = []
    for raw in paths:
        path = (root / raw).resolve()
        if not path.is_relative_to(root) or (not path.is_dir() and (not allow_missing or path.exists())):
            raise ValueError('重点目录必须位于当前项目内且存在：' + raw)
        selected.append(path)
    selected = sorted(set(selected), key=lambda path: (len(path.parts), str(path)))
    minimal = []
    for path in selected:
        if not any(path.is_relative_to(parent) for parent in minimal):
            minimal.append(path)
    if mode == 'focus' and not minimal:
        raise ValueError('请至少选择一个重点目录；完整解析需显式选择“整个项目”')
    descriptions = value.get('blackbox_descriptions') or {}
    if not isinstance(descriptions, dict) or any(not isinstance(k, str) or not isinstance(v, str) for k, v in descriptions.items()):
        raise ValueError('黑盒说明应为目录与文字说明的映射')
    contracts = {}
    for raw, text in descriptions.items():
        path = (root / raw).resolve()
        if not path.is_relative_to(root):
            raise ValueError('黑盒说明路径超出项目范围：' + raw)
        contracts[path.relative_to(root).as_posix() or '.'] = text[:16000]
    from .codegraph_dependency_sources import normalize_sources
    return dict(mode=mode, focus_directories=[path.relative_to(root).as_posix() or '.' for path in minimal] if mode == 'focus' else [],
                blackbox_descriptions=contracts, dependency_sources=normalize_sources(root, value.get('dependency_sources', [])))


def load_scope(project):
    path = scope_path(project)
    if not path.is_file():
        return None
    return normalize_scope(project, json.loads(path.read_text(encoding='utf-8')), allow_missing=True)


def save_scope(project, scope):
    value = normalize_scope(project, scope, allow_missing=True)
    path = scope_path(project)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix('.json.tmp')
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(temporary, path)
    return value


def is_focused(project, path, scope):
    root = Path(project).resolve()
    candidate = (root / path).resolve()
    if not candidate.is_relative_to(root):
        return False
    from .codegraph_dependency_sources import is_artifact
    if is_artifact(root, candidate, scope):
        return False
    if scope['mode'] == 'full':
        return True
    return any(candidate.is_relative_to((root / rel).resolve()) for rel in scope['focus_directories'])


def resolve_scope(project, arguments):
    explicit = any(key in arguments for key in ('scope_mode', 'focus_directories', 'blackbox_descriptions', 'dependency_sources'))
    try:
        current = load_scope(project)
    except (ValueError, OSError):
        if not explicit:
            raise
        current = None
    if not explicit:
        if current is None:
            raise ValueError('尚未设置解析范围。请打开重建索引对话框选择重点目录，或显式传入 focus_directories；完整解析传 scope_mode="full"。')
        return current
    value = dict(current or {}, mode=arguments.get('scope_mode', 'focus' if 'focus_directories' in arguments else (current or {}).get('mode', 'focus')))
    for key in ('focus_directories', 'blackbox_descriptions', 'dependency_sources'):
        if key in arguments:
            value[key] = arguments[key]
    return normalize_scope(project, value)


def blackbox_root(project, relative, scope):
    parts = Path(relative).parts
    focused = [(Path(project) / rel).resolve() for rel in scope['focus_directories']]
    for length in range(1, len(parts)):
        path = Path(*parts[:length])
        if not any(target.is_relative_to((Path(project) / path).resolve()) for target in focused):
            return path.as_posix()
    return Path(relative).as_posix()


def scoped_inventory(project, scope):
    from .graph import list_source_files, _MAX_FILES
    root = Path(project).resolve()
    inventory = [rel for rel in list_source_files(str(project)) if (root / rel).resolve().is_relative_to(root)]
    focused = list_source_files(str(project), file_filter=lambda path: is_focused(project, path, scope)) if scope['mode'] == 'focus' else inventory
    return sorted(set(inventory) | set(focused)), len(inventory) >= _MAX_FILES or len(focused) >= _MAX_FILES


def boundary_description(project, relative, scope):
    """Collect bounded documentation; public API analysis runs in a separate layer."""
    root = Path(project).resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root):
        raise ValueError('黑盒路径超出当前项目')
    directory = path if path.is_dir() else path.parent
    sources = []
    seen = set()
    for name in ('package.json', 'pubspec.yaml', 'README.md', 'readme.md', 'README.rst'):
        candidate = directory / name
        if not candidate.is_file() or not candidate.resolve().is_relative_to(root):
            continue
        actual = candidate.resolve()
        if actual in seen:
            continue
        seen.add(actual)
        with candidate.open('r', encoding='utf-8', errors='replace') as stream:
            content = stream.read(6000)
        sources.append(dict(file=actual.relative_to(root).as_posix(), text=content, kind='documentation'))
        if len(sources) >= 3:
            break
    contracts = scope.get('blackbox_descriptions') or {}
    applicable = [(key, text) for key, text in contracts.items() if path.is_relative_to((root / key).resolve())]
    contract = max(applicable, key=lambda pair: len(Path(pair[0]).parts))[1] if applicable else ''
    return dict(legacy_notes=contract, documentation=sources,
                note='重建时自动分析公开接口与用法，不解析内部调用链。')
