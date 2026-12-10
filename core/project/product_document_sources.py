"""Project-owned, explicit document directories, independent of output locations."""
from dataclasses import dataclass
import json
import os
from pathlib import Path

from core.documents.working_copy import atomic_write, read_revision

EXCLUDED_DOCUMENT_DIRS = frozenset({'.worknode', '.claude'})
#: 模板文件默认所在的目录（「按模板生成」对话框从这里列出可选模板）；生成的文件不放这里，
#: 放产出目录（见 core.project.product_settings）
TEMPLATE_FILES_SUBDIR = '.worknode/files/generate'
#: 旧名：以前生成的文件也放在这里，现已不是输出位置；保留别名给还在用旧名的调用方
TEMPLATE_OUTPUT_SUBDIR = TEMPLATE_FILES_SUBDIR


@dataclass(frozen=True)
class DirectorySelection:
    directories: tuple[str, ...] = ()
    revision: str = 'missing'


def selection_path(project_dir, *, scope='documents'):
    return Path(project_dir) / {'documents': '.worknode/work_product_directories.json',
                               'templates': '.worknode/template-files/directories.json'}[scope]


def is_excluded_document_path(path):
    return any(part.casefold() in EXCLUDED_DOCUMENT_DIRS for part in Path(path).resolve().parts)


def normalise_directories(project_dir, directories, *, scope='documents'):
    if not isinstance(directories, (list, tuple)):
        raise ValueError('文档目录配置必须是目录列表')
    project = Path(project_dir).resolve()
    found, seen = [], set()
    for value in directories:
        if not isinstance(value, str) or not value.strip() or '\x00' in value:
            raise ValueError('文档目录不能为空')
        path = Path(value).expanduser()
        path = (path if path.is_absolute() else project / path).resolve()
        if scope == 'documents' and is_excluded_document_path(path):
            raise ValueError('文档目录不能位于 .worknode 或 .claude 下：' + str(path))
        key = os.path.normcase(str(path))
        if key not in seen:
            seen.add(key)
            found.append(str(path))
    return tuple(found)


def default_document_directories(project_dir, *, scope='documents'):
    return normalise_directories(project_dir, [TEMPLATE_OUTPUT_SUBDIR if scope == 'templates' else '.'],
                                 scope=scope) if project_dir else ()


def read_directory_selection(project_dir, *, scope='documents'):
    if not project_dir:
        return DirectorySelection()
    raw, revision = read_revision(str(selection_path(project_dir, scope=scope)))
    if revision == 'missing':
        return DirectorySelection(default_document_directories(project_dir, scope=scope))
    try:
        data = json.loads(raw.decode('utf-8-sig'))
        if not isinstance(data, dict) or data.get('version') not in (1, 2):
            raise ValueError('不支持的目录配置版本')
        directories = normalise_directories(project_dir, data['directories'], scope=scope)
        if data['version'] == 1 and scope == 'documents':
            # Correct the earlier empty default, including already saved projects.
            # Version 2 then preserves any deliberate removal of the default root.
            directories = normalise_directories(project_dir, ['.', *directories])
    except (ValueError, KeyError, TypeError) as exc:
        raise ValueError('文档目录配置无法读取：' + str(exc)) from exc
    return DirectorySelection(directories, revision)


def save_directory_selection(project_dir, directories, *, expected=None, scope='documents'):
    if not project_dir:
        raise ValueError('请先选择项目')
    directories = normalise_directories(project_dir, directories, scope=scope)
    project = Path(project_dir).resolve()
    stored = [Path(path).relative_to(project).as_posix() if Path(path).is_relative_to(project) else path
              for path in directories]
    path = selection_path(project_dir, scope=scope)
    if expected is None:
        expected = read_revision(str(path))[1]
    path.parent.mkdir(parents=True, exist_ok=True)
    data = (json.dumps(dict(version=2, directories=stored), ensure_ascii=False, indent=2) + '\n').encode('utf-8')
    revision = atomic_write(str(path), data, expected)
    return DirectorySelection(directories, revision)
