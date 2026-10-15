"""Explicit SDK/build provenance, checked without loading or executing artifacts."""
from datetime import datetime, timezone
from fnmatch import fnmatchcase
from functools import lru_cache
from fnmatch import translate
import glob
import os
from pathlib import Path
import re

MAX_RULES = 64
MAX_SOURCE_FILES = 64
MAX_SOURCE_DIRECTORIES = 2048
MAX_ARTIFACTS = 128
CODE_EXTENSIONS = {'.py', '.pyi', '.ts', '.tsx', '.js', '.mjs', '.c', '.h', '.cpp', '.hpp', '.cc', '.cxx',
                   '.hh', '.hxx', '.dart', '.java', '.go', '.php', '.rs', '.cs', '.kt', '.swift', '.ets'}
SKIP_DIRS = {'.git', '.worknode', '.venv', '__pycache__', 'node_modules', 'build', 'dist', '.cxx', '.hvigor'}
DOCUMENT_EXTENSIONS = {'.md', '.txt', '.rst', '.json', '.yaml', '.yml', '.html', '.xml'}


def _strings(value, field):
    if not isinstance(value, list) or len(value) > 128 or any(not isinstance(item, str) or not item.strip() or len(item) > 2000 for item in value):
        raise ValueError(field + '必须是路径或名称列表，最多 128 项')
    return list(dict.fromkeys(item.strip().replace('\\', '/') for item in value))


def normalize_sources(project, value):
    root = Path(project).resolve()
    if not isinstance(value, list) or len(value) > MAX_RULES:
        raise ValueError('依赖来源必须是列表，最多配置 64 条')
    result = []
    for item in value:
        if not isinstance(item, dict):
            raise ValueError('每条依赖来源必须是一个配置对象')
        name = item.get('name', '')
        if not isinstance(name, str) or not name.strip() or len(name) > 200:
            raise ValueError('请填写依赖来源名称，最多 200 字')
        kind = item.get('kind', 'sdk')
        if kind not in ('sdk', 'shared_library', 'generated'):
            raise ValueError('依赖类型必须为 sdk、shared_library 或 generated')
        row = dict(name=name.strip(), kind=kind)
        for key in ('matches', 'artifacts'):
            row[key] = _strings(item.get(key, []), key)
        if not row['matches'] and not row['artifacts']:
            raise ValueError('请至少填写依赖匹配名称或产物路径')
        for key in ('source_directories', 'interface_directories', 'documents'):
            paths = _strings(item.get(key, []), key)
            row[key] = []
            for raw in paths:
                path = (root / raw).resolve()
                row[key].append(path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix())
        if not any(row[key] for key in ('source_directories', 'interface_directories', 'documents')):
            raise ValueError('请至少指定源码目录、接口目录或说明文档，不能仅用名称忽略缺口')
        note = item.get('note', '')
        if not isinstance(note, str):
            raise ValueError('备注必须是文字')
        row['note'] = note[:4000]
        result.append(row)
    if len({row['name'] for row in result}) != len(result):
        raise ValueError('依赖来源名称不能重复')
    if sum(len(row['artifacts']) for row in result) > 512:
        raise ValueError('产物路径或模式总计最多 512 项')
    return result


@lru_cache(maxsize=512)
def _compiled_pattern(project, pattern):
    root = Path(project).resolve()
    path = root / pattern
    parts = path.parts
    position = next((index for index, part in enumerate(parts) if any(char in part for char in '*?[')), len(parts))
    path = Path(*parts[:position]).resolve().joinpath(*parts[position:])
    absolute = path.as_posix()
    absolute = absolute.casefold() if os.name == 'nt' else absolute
    return re.compile(translate(absolute)), absolute


def _path_matches(project, path, pattern):
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = Path(project) / candidate
    value = os.path.normpath(str(candidate)).replace('\\', '/')
    value = value.casefold() if os.name == 'nt' else value
    expression, absolute = _compiled_pattern(str(project), pattern)
    return bool(expression.fullmatch(value)) or value.startswith(absolute.rstrip('/') + '/') or absolute.endswith('/**') and value == absolute[:-3]


def is_artifact(project, path, scope):
    return any(_path_matches(project, path, pattern) for rule in scope.get('dependency_sources', []) for pattern in rule['artifacts'])


def _aliases(name):
    leaf = str(name).replace('\\', '/').rsplit('/', 1)[-1]
    names = {str(name).replace('\\', '/'), leaf}
    stem = re.sub(r'\.(?:so(?:\.[\d.]+)?|dll|dylib|a|lib|har|aar|jar)$', '', leaf, flags=re.I)
    if stem != leaf:
        names.add(stem)
        names.add(stem.removeprefix('lib'))
    return {name for name in names if name and not any(char in name for char in '*?[')}


def matching_rules(project, row, scope):
    result = []
    target = row['target'].replace('\\', '/')
    for rule in scope.get('dependency_sources', []):
        direct = any(fnmatchcase(target, pattern) for pattern in rule['matches'])
        artifact = any((bool(row.get('resolved_file')) and _path_matches(project, row['resolved_file'], pattern))
                       or (row.get('import_kind') == 'configured_artifact' and _path_matches(project, row['file'], pattern))
                       or bool(_aliases(target).intersection(_aliases(pattern))) or fnmatchcase(target, pattern)
                       or (bool(re.search(r'\.(?:so(?:\.[\d.*?]+)?|dll|dylib|a|lib|jar|aar|har)$', pattern.rsplit('/', 1)[-1], re.I))
                           and fnmatchcase(target.rsplit('/', 1)[-1], pattern.rsplit('/', 1)[-1]))
                       for pattern in rule['artifacts'])
        if direct or artifact:
            result.append(rule)
    return result


def artifact_dependencies(project, scope):
    root = Path(project).resolve()
    rows, seen = [], set()
    for rule in scope.get('dependency_sources', []):
        for pattern in rule['artifacts']:
            matches = []
            for raw in glob.iglob(str(root / pattern), recursive=True):
                path = Path(raw)
                if path.is_dir():
                    # Directories are one declared generated boundary, not a file crawl.
                    matches.append(path.resolve())
                    if rule['kind'] == 'generated':
                        break
                elif path.is_file():
                    matches.append(path.resolve())
                if len(matches) >= MAX_ARTIFACTS:
                    break
            for path in matches or [(root / pattern)]:
                location = path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()
                key = (rule['name'], location)
                if key in seen:
                    continue
                seen.add(key)
                rows.append(dict(file=location, line=1, target=location, language=path.suffix.lower(), import_kind='configured_artifact',
                                 bindings={}, resolved_file=None, configured_rule=rule['name'], artifact_available=path.exists(),
                                 artifact_listing_truncated=len(matches) >= MAX_ARTIFACTS))
    return rows


def _source_files(directory):
    found = []
    for visited, (current, dirs, files) in enumerate(os.walk(directory)):
        if visited >= MAX_SOURCE_DIRECTORIES:
            return found, True
        dirs[:] = [name for name in sorted(dirs) if name not in SKIP_DIRS and not (Path(current) / name).is_symlink()]
        for name in sorted(files, key=lambda name: (Path(name).suffix.lower() not in ('.h', '.hpp', '.pyi'), name)):
            path = Path(current) / name
            if path.suffix.lower() in CODE_EXTENSIONS and path.resolve().is_relative_to(directory):
                found.append(path)
                if len(found) >= MAX_SOURCE_FILES:
                    return found, True
    return found, False


def inspect_source(project, rule):
    from .codegraph_interfaces import scan_interface_file
    from .codegraph_dependencies import read_document
    root = Path(project).resolve()
    files, apis, documents, issues, locations = [], [], [], [], []
    truncated = False
    # Headers/stubs take precedence over implementation sources.
    for key in ('interface_directories', 'source_directories'):
        for raw in rule[key]:
            if len(files) >= MAX_SOURCE_FILES:
                truncated = True
                break
            directory = (root / raw).resolve()
            if not directory.is_dir():
                issues.append('目录不可用：' + str(directory))
                continue
            found, limited = _source_files(directory)
            truncated |= limited
            locations.append(dict(path=str(directory), kind=key, source_files=len(found)))
            for path in found:
                if len(files) >= MAX_SOURCE_FILES:
                    truncated = True
                    break
                if str(path) in files:
                    continue
                files.append(str(path))
                if rule['kind'] == 'generated' and key == 'source_directories':
                    # Generator/input code is provenance, not the generated API.
                    continue
                try:
                    result = scan_interface_file(directory, path.relative_to(directory).as_posix())
                except (OSError, ValueError) as error:
                    issues.append(str(error))
                    continue
                truncated |= result['truncated']
                for api in result['entries']:
                    apis.append(dict(api, file=str(path)))
                if result['status'] != 'identified':
                    issues.append(str(path) + '：' + result['reason'])
                if len(apis) >= 256:
                    apis = apis[:256]
                    truncated = True
                    break
    for raw in rule['documents']:
        path = (root / raw).resolve()
        if path.suffix.lower() not in DOCUMENT_EXTENSIONS:
            issues.append('说明文档格式暂不支持：' + str(path))
            continue
        try:
            text, limited = read_document(path)
        except OSError as error:
            issues.append('说明文档不可用：' + str(path) + ' · ' + str(error))
            continue
        if text.strip() and '\x00' not in text:
            documents.append(dict(file=str(path), text=text[:6000], truncated=limited))
    source = bool(files)
    documented = bool(documents)
    if apis:
        level, reason = 'interface', '已关联依赖来源并提取公开接口，无需解析产物二进制或内部调用'
    elif documented:
        level, reason = 'document', '已关联可读取的依赖说明；具体接口签名尚需按文档核对'
    elif source:
        level, reason = 'source', '已定位产物 / SDK 的源码来源；公开接口暂未提取，不代表已确认调用方式'
    else:
        level, reason = 'unavailable', '依赖来源已配置，但未取得源码文件、接口声明或可读取说明'
    lines = ['### ' + rule['name'], reason]
    for key, label in (('source_directories', '源码 / 构建输入'), ('interface_directories', '接口目录')):
        lines.extend('- ' + label + '：' + str((root / path).resolve()) for path in rule[key])
    for api in apis[:24]:
        lines.append('```\n' + api['signature'] + '\n```')
    for document in documents[:4]:
        lines.append('### ' + document['file'] + '\n\n' + document['text'])
    lines.extend('> ' + issue for issue in issues[:12])
    return dict(kind='configured_source', name=rule['name'], source=(files[0] if files else documents[0]['file'] if documents else str(root)),
                api_names=sorted({api['name'] for api in apis}), declaration_files=sorted({api['file'] for api in apis}),
                excerpt='\n\n'.join(lines), checked_at=datetime.now(timezone.utc).isoformat(),
                source_locations=locations, artifact_patterns=rule['artifacts'], coverage_level=level, reason=reason,
                issues=issues, truncated=truncated or any(document['truncated'] for document in documents),
                note=rule['note'], available=source or documented or bool(apis), origin='project_configuration')


def configured_evidence(project, row, scope, cache):
    rules = matching_rules(project, row, scope)
    if not rules:
        return None
    # A declared artifact belongs to the rule that emitted its provenance row.
    if row.get('configured_rule'):
        rules = [rule for rule in rules if rule['name'] == row['configured_rule']]
    if len(rules) != 1:
        return dict(available=False, reason='多个依赖来源规则命中，请收窄匹配条件', issues=[rule['name'] for rule in rules])
    rule = rules[0]
    key = repr(rule)
    if key not in cache:
        cache[key] = inspect_source(project, rule)
    return cache[key]
