"""Persistent task-to-many-workspace links without changing task Markdown."""
from datetime import datetime, timezone
from collections import Counter
import hashlib
import json
import os
from pathlib import Path
import re
import uuid

from .schedule_edit import heading_spans
from .schedule_parser import normalize_title


def _path(project):
    return Path(project).resolve() / '.worknode/subprojects.json'


def _tasks(document):
    spans = heading_spans(document)
    lines = document.splitlines(keepends=True)
    titles = {}
    for path, (start, _, _) in spans.items():
        if path:
            title = re.sub(r'^#{1,3}\s+', '', lines[start]).strip()
            title = re.sub(r'\s*\[(未开始|正在进行|已完成|阻塞)\]\s*$', '', title)
            titles[path] = normalize_title(title)
    outline = hashlib.sha256(json.dumps(sorted((path, title) for path, title in titles.items()), ensure_ascii=False).encode()).hexdigest()
    result = {}
    for path, (start, end, _) in spans.items():
        text = ''.join(lines[start:end]).replace('\r\n', '\n')
        body = ''.join(lines[start + 1:end]).replace('\r\n', '\n') if path else text
        result[path] = dict(path=list(path), titles=[titles[path[:size]] for size in range(1, len(path) + 1)],
                            content=hashlib.sha256(text.encode()).hexdigest(),
                            body=hashlib.sha256(body.encode()).hexdigest() if body.strip() else '', outline=outline)
    peers = Counter(tuple(task['titles']) for task in result.values())
    for task in result.values():
        task['peers'] = peers[tuple(task['titles'])]
    return result


def _resolve(reference, tasks):
    if not reference['path']:
        return ()
    path = tuple(reference['path'])
    current = tasks.get(path)
    if current and reference['outline'] == current['outline'] and reference['titles'] == current['titles']:
        return path
    same_titles = [path for path, task in tasks.items() if path and task['titles'] == reference['titles']]
    exact = [path for path in same_titles if tasks[path]['content'] == reference['content']]
    if len(exact) == 1:
        return exact[0]
    if len(same_titles) == 1 and reference.get('peers', 1) == 1:
        return same_titles[0]
    same_body = [path for path, task in tasks.items() if path and reference['body'] and task['body'] == reference['body']]
    return same_body[0] if len(same_body) == 1 else None


def _read(project):
    path = _path(project)
    if not path.exists():
        return []
    rows = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(rows, list):
        raise ValueError('子项目关联记录格式错误')
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get('directory'), str) or not Path(row['directory']).is_absolute():
            raise ValueError('子项目关联目录格式错误')
        reference = row.get('task')
        if not isinstance(reference, dict) or not isinstance(reference.get('path'), list) or any(type(index) is not int or index < 0 for index in reference['path']):
            raise ValueError('子项目关联任务位置格式错误')
        if not isinstance(reference.get('titles'), list) or any(not isinstance(title, str) for title in reference['titles']) or any(not isinstance(reference.get(key), str) for key in ('outline', 'content', 'body')):
            raise ValueError('子项目关联任务信息格式错误')
    return rows


def _key(directory):
    return os.path.normcase(str(Path(directory).resolve()))


def validate_links(project):
    _read(project)


def project_subprojects(project):
    """Read all child workspaces for home navigation, without changing task links.

    Recorded children remain reachable even after their source task is renamed or
    removed. Older immediate children can also be found by their explicit parent.
    """
    import yaml
    from .config_inheritance import _read as read_config

    root = Path(project).resolve()
    directories = {_key(row['directory']): Path(row['directory']).resolve() for row in _read(root)}
    if root.is_dir():
        for directory in root.iterdir():
            if directory.name.startswith('.') or not directory.is_dir() or _key(directory) in directories:
                continue
            try:
                metadata = read_config(directory / '.worknode/settings.yaml').get('__worknode_inheritance__', {})
                if not isinstance(metadata, dict):
                    continue
                parent = metadata.get('parent')
                if (metadata.get('explicit_parent') and isinstance(parent, str)
                        and Path(parent).is_absolute() and _key(parent) == _key(root)):
                    directories[_key(directory)] = directory.resolve()
            except (OSError, ValueError, yaml.YAMLError):
                continue
    result = []
    for directory in directories.values():
        if directory == root:
            continue
        exists = directory.is_dir()
        available = exists and (directory / '.worknode/schedule.md').is_file()
        result.append(dict(directory=str(directory), name=directory.name, available=available,
                           reason='' if available else '任务计划不存在' if exists else '目录不存在'))
    return sorted(result, key=lambda item: (item['name'].casefold(), item['directory'].casefold()))


def _write(project, rows):
    path = _path(project)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temporary.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def register_subproject(project, directory, document, task_path):
    from filelock import FileLock
    tasks = _tasks(document)
    reference = tasks.get(tuple(task_path))
    if reference is None:
        raise ValueError('任务已变化，无法保存子项目关联')
    with FileLock(str(_path(project).with_suffix('.lock')), timeout=10):
        rows = _read(project)
        identity = _key(directory)
        # One workspace directory must never appear twice after repeated registration.
        previous = next((row for row in rows if _key(row['directory']) == identity), None)
        row = dict(id=(previous or {}).get('id', uuid.uuid4().hex), task=reference,
                   directory=str(Path(directory).resolve()), created_at=(previous or {}).get('created_at', datetime.now(timezone.utc).isoformat()))
        rows = [item for item in rows if _key(item['directory']) != identity]
        rows.append(row)
        _write(project, rows)


def linked_subprojects(project, document, task_path):
    from filelock import FileLock
    tasks = _tasks(document)
    selected = tuple(task_path) if task_path is not None else None
    if selected not in tasks:
        return []
    result = []
    with FileLock(str(_path(project).with_suffix('.lock')), timeout=10):
        rows = _read(project)
        changed = False
        for row in rows:
            resolved = _resolve(row['task'], tasks)
            if resolved is not None and row['task'] != tasks[resolved]:
                row['task'] = tasks[resolved]
                changed = True
            if resolved != selected:
                continue
            directory = Path(row['directory'])
            exists = directory.is_dir()
            available = exists and (directory / '.worknode/schedule.md').is_file()
            result.append(dict(directory=str(directory), name=directory.name, available=available,
                               reason='' if available else '任务计划不存在' if exists else '目录不存在'))
        if changed:
            _write(project, rows)
    return result


def _legacy_schedule(body):
    """Reproduce the original two-heading format only for matching old notebooks."""
    from .subproject import _nested_lines
    copied = ''.join(_nested_lines(body)).replace('\r\n', '\n')
    if copied and not copied.endswith(('\n', '\r')):
        copied += '\n'
    if not copied.endswith('\n\n'):
        copied += '\n'
    return '# 1. 了解项目 [未开始]\n\n' + copied + '# 2. 开始工作 [未开始]\n\n> 从相关文件入手，逐步推进。\n'


def _schedule_matches(document, tasks, workflow):
    from .subproject import subproject_plan, task_snapshot
    from .workflow_policy import workflow_stages
    stages = workflow_stages(workflow)
    matches = {}
    for path in tasks:
        try:
            body = task_snapshot(document, path, include_title=False)
            variants = [subproject_plan(body, stages, whole_project=not path).text,
                        _legacy_schedule(body), _legacy_schedule(task_snapshot(document, path))]
        except ValueError:
            continue
        for text in variants:
            digest = hashlib.sha256(text.replace('\r\n', '\n').encode()).hexdigest()
            matches.setdefault(digest, set()).add(path)
    return matches


def discover_subprojects(project, document, candidates):
    """Migrate older children visible in open tabs or immediate subdirectories, without a repo crawl."""
    import yaml
    from .config_inheritance import _read as read_config
    from .workflow_policy import current_workflow
    root = Path(project).resolve()
    known = {_key(row['directory']) for row in _read(root)}
    tasks = _tasks(document)
    wrapped = {}
    paths = {Path(path).resolve() for path in candidates if isinstance(path, (str, Path))}
    # Existing pre-link children inside the parent can be recovered after restarting.
    paths.update(path for path in root.iterdir() if path.is_dir() and path.name not in ('.worknode', '.git'))
    for directory in sorted(paths):
        if directory == root or _key(directory) in known:
            continue
        try:
            config = read_config(directory / '.worknode/settings.yaml')
            metadata = config.get('__worknode_inheritance__', {})
            if not isinstance(metadata, dict) or not metadata.get('explicit_parent') or not isinstance(metadata.get('parent'), str) or _key(metadata['parent']) != _key(root):
                continue
            raw = (directory / '.worknode/schedule.md').read_text(encoding='utf-8').replace('\r\n', '\n')
        except (OSError, ValueError, yaml.YAMLError):
            continue
        digest = hashlib.sha256(raw.encode()).hexdigest()
        if tasks[()]['content'] == digest:
            matched = ()
        else:
            matches = [path for path, task in tasks.items() if path and task['content'] == digest]
            if len(matches) != 1:
                try:
                    workflow = current_workflow(config.get('project_context') or {})
                    if workflow not in wrapped:
                        wrapped[workflow] = _schedule_matches(document, tasks, workflow)
                except (ValueError, AttributeError):
                    continue
                matches_wrapped = wrapped[workflow].get(digest, set())
                if () in matches_wrapped:
                    matched = ()
                elif len(matches_wrapped) == 1:
                    matched = next(iter(matches_wrapped))
                else:
                    continue  # Never attach ambiguous same-name tasks by guessing.
            else:
                matched = matches[0]
        register_subproject(root, directory, document, matched)
        known.add(_key(directory))
