"""Remember directories explicitly added from the project home page."""
import json
import os
import uuid
from pathlib import Path


def _registry_path():
    from config.settings import SETTINGS_FILE
    return Path(SETTINGS_FILE).with_name('project_dirs.json')


def registered_project_dirs():
    path = _registry_path()
    if not path.exists():
        return []
    directories = json.loads(path.read_text(encoding='utf-8'))
    if not isinstance(directories, list) or any(not isinstance(p, str) for p in directories):
        raise ValueError('项目目录记录格式无效')
    return directories


def register_project_dir(directory):
    directory = os.path.abspath(directory)
    if not os.path.isdir(directory):
        raise ValueError('所选目录不存在')
    paths = registered_project_dirs()
    key = os.path.normcase(os.path.realpath(directory))
    if any(os.path.normcase(os.path.realpath(p)) == key for p in paths):
        return
    path = _registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
    try:
        temporary.write_text(json.dumps(paths + [directory], ensure_ascii=False, indent=2), encoding='utf-8')
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def project_entries(workspace_dir):
    """Workspace names and registered absolute paths; one entry per directory."""
    from core.project.project_manager import list_projects
    entries = [name for name in list_projects(workspace_dir) if name != 'WorkNode']
    seen = {os.path.normcase(os.path.realpath(os.path.join(workspace_dir, name))) for name in entries}
    for path in registered_project_dirs():
        key = os.path.normcase(os.path.realpath(path))
        if key not in seen and os.path.isfile(os.path.join(path, '.worknode', 'schedule.md')):
            entries.append(path)
            seen.add(key)
    return entries
