"""Boundary knowledge coverage, independent from static call target resolution.

Skill files are data here, never executable instructions. Only bounded local
documents and read-only HTTP GET retrieval can establish query evidence.
"""
import ast
from collections import Counter
from datetime import datetime, timezone
import html
import json
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlparse
from urllib.request import Request, urlopen
from urllib.error import HTTPError

MAX_BYTES = 128 * 1024
MAX_SKILLS = 128
MAX_DOCUMENTS = 24
MAX_QUERIES = 8
CPP_HEADERS = set('algorithm any array atomic barrier bit bitset charconv chrono codecvt compare complex concepts condition_variable coroutine deque exception execution expected filesystem format forward_list fstream functional future initializer_list iomanip ios iosfwd iostream istream iterator latch limits list locale map mdspan memory memory_resource mutex new numbers numeric optional ostream print queue random ranges ratio regex scoped_allocator semaphore set shared_mutex source_location span spanstream sstream stack stacktrace stdexcept stop_token streambuf string string_view strstream syncstream system_error thread tuple type_traits typeindex typeinfo unordered_map unordered_set utility valarray variant vector version'.split())
STANDARD_CALLS = {
    'ctypes': set('CDLL PyDLL WinDLL OleDLL POINTER pointer cast sizeof byref create_string_buffer create_unicode_buffer addressof'.split()),
    'math': set('sqrt sin cos tan asin acos atan atan2 ceil floor trunc fabs exp log log2 log10 pow hypot isfinite isnan isinf factorial gcd lcm fsum prod'.split()),
    'json': set('dump dumps load loads JSONDecoder JSONEncoder'.split()),
    'os': set('getenv getcwd chdir listdir scandir makedirs mkdir remove unlink rename replace stat walk'.split()),
    'os.path': set('join exists isfile isdir dirname basename abspath realpath relpath split splitext normpath'.split()),
    'pathlib': {'Path', 'PurePath', 'PosixPath', 'WindowsPath'},
    'collections': set('Counter defaultdict deque namedtuple OrderedDict ChainMap'.split()),
    'algorithm': set('sort stable_sort find find_if for_each transform copy copy_if fill count count_if reverse rotate lower_bound upper_bound binary_search min max min_element max_element remove remove_if unique equal all_of any_of none_of'.split()),
    'numeric': set('accumulate reduce inner_product iota partial_sum adjacent_difference'.split()),
    'memory': set('make_unique make_shared allocate_shared shared_ptr unique_ptr weak_ptr'.split()),
    'utility': set('move forward swap exchange make_pair pair'.split()),
    'tuple': set('tuple make_tuple tie get apply'.split()),
    'vector': {'vector'}, 'string': {'string', 'to_string', 'stoi', 'stol', 'stod'},
}
C_HEADERS = set('assert ctype errno fenv float inttypes iso646 limits locale math setjmp signal stdalign stdarg stdatomic stdbit stdbool stdckdint stddef stdint stdio stdlib stdnoreturn string tgmath threads time uchar wchar wctype'.split())
NODE_MODULES = set('assert async_hooks buffer child_process cluster console constants crypto dgram diagnostics_channel dns domain events fs http http2 https inspector module net os path perf_hooks process punycode querystring readline repl stream string_decoder sys timers tls trace_events tty url util v8 vm wasi worker_threads zlib test'.split())
GO_PACKAGES = set('archive/tar archive/zip bufio bytes cmp compress/flate compress/gzip compress/zlib container/heap container/list container/ring context crypto crypto/aes crypto/cipher crypto/rand crypto/sha256 crypto/tls crypto/x509 database/sql debug/buildinfo embed encoding encoding/base64 encoding/binary encoding/csv encoding/hex encoding/json encoding/xml errors expvar flag fmt go/ast go/parser go/token hash hash/crc32 html html/template image io io/fs io/ioutil iter log log/slog maps math math/big math/rand mime mime/multipart net net/http net/url os os/exec os/signal os/user path path/filepath plugin reflect regexp runtime runtime/debug runtime/pprof slices sort strconv strings sync sync/atomic syscall testing testing/fstest testing/quick text/scanner text/tabwriter text/template time unicode unicode/utf8 unsafe'.split())
API_PATTERN = re.compile(r'\b(?:def|class|interface|struct|enum|function)\s+[A-Za-z_$][A-Za-z0-9_$]*|\b[A-Za-z_]\w*(?:[.:]\w+)*\s*\([^\n)]*\)\s*(?:->|:|;|\{)|(?:参数|返回值|返回类型|签名|函数原型)\s*[:：]|\b(?:parameters|returns|signature)[\"\']?\s*:', re.I)


def read_document(path):
    with Path(path).open('rb') as stream:
        data = stream.read(MAX_BYTES + 1)
    return data[:MAX_BYTES].decode('utf-8', 'replace'), len(data) > MAX_BYTES


def available_skills(project):
    """Match WorkNode's configured skill directory plus native project skills."""
    from config.settings import load_settings
    from core.ai_module.ai_config import load_config
    settings, config = load_settings(), load_config(str(project))
    roots = [(Path(project) / name / 'skills', False) for name in ('.claude', '.agents', '.codex')]
    global_root = settings.skill_path or (str(Path(settings.workspace_dir) / 'skills') if settings.workspace_dir else '')
    if global_root:
        roots.append((Path(global_root), 'skill_path' in (config.default_dirs_disabled or [])))
    result, seen, errors = [], set(), []
    for root, selected_only in roots:
        if not root.is_dir():
            continue
        for path in sorted(root.glob('*/SKILL.md')):
            if selected_only and path.parent.name not in (config.skills or []):
                continue
            real = path.resolve()
            if real in seen:
                continue
            seen.add(real)
            if len(result) >= MAX_SKILLS:
                errors.append('技能目录达到扫描上限，部分技能未检查')
                break
            try:
                content, truncated = read_document(real)
                result.append(dict(name=path.parent.name, source=str(real), text=content, truncated=truncated,
                                   selected=path.parent.name in (config.skills or [])))
            except OSError as error:
                errors.append(f'{path}: {error}')
    return result, errors


def _clean_comments(text, ext):
    # Preserve quoted strings (import specs) and line positions.
    pattern = r'("(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')|(/\*[\s\S]*?\*/|//[^\n]*)'
    if ext in ('.py', '.pyi'):
        return text
    return re.sub(pattern, lambda m: m[1] if m[1] else '\n' * m[0].count('\n'), text)


def collect_dependencies(project, focused_files):
    """Declaration-level imports, including languages lacking deep extraction."""
    root = Path(project).resolve()
    rows, notices = [], []
    for rel in focused_files:
        path = root / rel
        if not path.resolve().is_relative_to(root):
            continue
        try:
            text, truncated = read_document(path)
        except OSError as error:
            notices.append(f'{rel}: {error}')
            continue
        ext = path.suffix.lower()
        if truncated:
            notices.append(f'{rel}: 依赖扫描仅检查前 {MAX_BYTES // 1024} KiB')
        clean = _clean_comments(text, ext)
        literal_spans = [(match.start(), match.end()) for match in re.finditer(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`(?:\\.|[^`\\])*`', clean)]
        def in_code(offset):
            return not any(start < offset < end for start, end in literal_spans)
        found = []
        if ext in ('.py', '.pyi'):
            try:
                tree = ast.parse(text)
            except SyntaxError:
                notices.append(f'{rel}: Python 导入语法无法完整读取')
                tree = None
            for node in ast.walk(tree) if tree is not None else []:
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        found.append((node.lineno, alias.name, 'import', {alias.asname or alias.name.split('.')[0]: alias.name}))
                elif isinstance(node, ast.ImportFrom):
                    target = '.' * node.level + (node.module or '')
                    found.append((node.lineno, target, 'from', {alias.asname or alias.name: target + '.' + alias.name for alias in node.names if alias.name != '*'}))
        patterns = []
        if ext in ('.c', '.h', '.cpp', '.cc', '.cxx', '.hpp', '.hh', '.hxx'):
            patterns = [(r'(?m)^\s*#\s*include\s*(<[^>]+>|"[^"]+")', 'include')]
        elif ext in ('.js', '.jsx', '.ts', '.tsx', '.mts', '.cts', '.mjs', '.cjs', '.ets'):
            patterns = [(r'\b(?:import|export)\s+(?:[^;\n]*?\s+from\s*)?[\'"]([^\'"]+)[\'"]', 'import'),
                        (r'\b(?:require|import)\s*\(\s*[\'"]([^\'"]+)[\'"]\s*\)', 'require')]
        elif ext == '.dart':
            patterns = [(r'\b(?:import|export)\s+[\'"]([^\'"]+)[\'"]', 'import')]
        elif ext == '.java':
            patterns = [(r'\bimport\s+(?:static\s+)?([\w.*]+)\s*;', 'import')]
        elif ext == '.go':
            patterns = [(r'(?m)^\s*import\s+(?:\w+\s+)?"([^"]+)"', 'import')]
            for group in re.finditer(r'\bimport\s*\(([^)]+)\)', clean):
                if not in_code(group.start()):
                    continue
                for match in re.finditer(r'"([^"]+)"', group[1]):
                    found.append((clean.count('\n', 0, group.start() + match.start()) + 1, match[1], 'import', {}))
        elif ext == '.php':
            patterns = [(r'\buse\s+([\w\\]+)(?:\s+as\s+\w+)?\s*;', 'import'),
                        (r'\b(?:require|require_once|include|include_once)\s*\(?\s*[\'"]([^\'"]+)[\'"]', 'include')]
        for pattern, kind in patterns:
            for match in re.finditer(pattern, clean):
                if not in_code(match.start()):
                    continue
                target = match[1]
                found.append((clean.count('\n', 0, match.start()) + 1, target, kind, {}))
        # Literal runtime library loads are dependencies too; never load a binary.
        for match in re.finditer(r'\b(?:dlopen|CDLL|LoadLibrary|loadLibrary|DynamicLibrary\.open|DynamicLibrary\.process)\s*\(\s*[\'"]([^\'"]+)[\'"]', clean):
            if in_code(match.start()):
                found.append((clean.count('\n', 0, match.start()) + 1, match[1], 'runtime_library', {}))
        seen = set()
        for line, target, kind, bindings in found:
            quoted = target.startswith('"')
            target = target.strip('<>"')
            if target in seen:
                continue
            seen.add(target)
            rows.append(dict(file=rel, line=line, target=target, language=ext, import_kind=kind,
                             system_include=kind == 'include' and not quoted, bindings=bindings))
    return rows, notices


def local_target(project, row, inventory):
    root = Path(project).resolve()
    spec, ext = row['target'], row['language']
    candidates = []
    if ext in ('.py', '.pyi'):
        if spec.startswith('.'):
            count = len(spec) - len(spec.lstrip('.'))
            base = (root / row['file']).parent
            for _ in range(count - 1):
                base = base.parent
            candidates.append(base / spec.lstrip('.').replace('.', '/'))
        else:
            candidates.append(root / spec.replace('.', '/'))
    elif ext == '.java':
        candidates.extend([root / spec.removesuffix('.*').replace('.', '/'), root / 'src/main/java' / spec.removesuffix('.*').replace('.', '/')])
    elif ext == '.dart' and spec.startswith('package:'):
        package, _, relative = spec[8:].partition('/')
        manifest = root / 'pubspec.yaml'
        if manifest.is_file():
            content, _ = read_document(manifest)
            if re.search(r'(?m)^name:\s*' + re.escape(package) + r'\s*$', content):
                candidates.append(root / 'lib' / relative)
    elif ':' not in spec:
        candidates.extend([(root / row['file']).parent / spec, root / spec])
        if row['import_kind'] == 'include':
            candidates.append(root / 'include' / spec)
            matches = [rel for rel in inventory if rel == spec or rel.endswith('/' + spec)]
            if len(matches) == 1:
                candidates.append(root / matches[0])
    indexed = {str(Path(rel)).casefold(): rel for rel in inventory}
    for base in candidates:
        for path in [base] + [Path(str(base) + suffix) for suffix in ('.py', '.pyi', '.ts', '.tsx', '.ets', '.js', '.dart', '.java', '.php')] + [base / name for name in ('__init__.py', 'index.ts', 'index.js')]:
            path = path.resolve()
            if path.is_relative_to(root):
                relative = path.relative_to(root)
                if str(relative).casefold() in indexed:
                    return indexed[str(relative).casefold()]
    return None


def standard_interface(row):
    spec, ext = row['target'], row['language']
    if ext in ('.py', '.pyi') and not spec.startswith('.') and spec.split('.')[0] in sys.stdlib_module_names:
        return dict(name='Python 标准库', source='https://docs.python.org/3/library/' + spec.split('.')[0] + '.html',
                    note='由当前 Python 运行时标准库目录确认；目标项目版本需另行核对')
    if ext in ('.c', '.h', '.cpp', '.cc', '.cxx', '.hpp', '.hh', '.hxx') and row.get('system_include'):
        if spec in CPP_HEADERS or spec.removesuffix('.h') in C_HEADERS and spec.endswith('.h') or spec.startswith('c') and spec[1:] in C_HEADERS:
            return dict(name='C / C++ 标准接口', source='https://eel.is/c++draft/headers', note='按标准头文件白名单识别；具体标准版本、编译器扩展及运行行为未验证')
    if ext in ('.js', '.jsx', '.ts', '.tsx', '.mts', '.cts', '.mjs', '.cjs') and spec.removeprefix('node:').split('/')[0] in NODE_MODULES:
        return dict(name='Node.js 标准模块', source='https://nodejs.org/api/' + spec.removeprefix('node:').split('/')[0] + '.html', note='Node.js 运行时接口；浏览器及目标 Node.js 版本兼容性需核对')
    if ext == '.dart' and spec in {'dart:' + name for name in ('async', 'collection', 'convert', 'core', 'developer', 'ffi', 'io', 'isolate', 'math', 'typed_data', 'ui', 'html', 'js', 'js_interop')}:
        return dict(name='Dart / Flutter 平台接口', source='https://api.dart.dev/', note='已识别平台库入口；具体平台与 SDK 版本需核对')
    if ext == '.java' and any(spec.startswith('java.' + name + '.') for name in ('lang', 'util', 'io', 'nio', 'net', 'time', 'math', 'text', 'security', 'sql')):
        return dict(name='Java 标准库', source='https://docs.oracle.com/en/java/javase/', note='按标准包名识别；具体成员与 JDK 版本需核对')
    if ext == '.go' and spec in GO_PACKAGES:
        return dict(name='Go 标准库', source='https://pkg.go.dev/' + spec, note='按标准包目录识别；具体接口与目标 Go 版本需核对')
    return None


def _terms(target):
    if target.startswith(('@ohos.', '@hms.', '@kit.')):
        return [target]
    names = {target, target.removeprefix('package:').split('/')[0], target.removeprefix('node:').split('/')[0]}
    if '/' not in target and not target.startswith('.'):
        names.add(target.split('.')[0])
    return [name for name in names if len(name) >= 2]


def _evidence(text, target):
    for term in _terms(target):
        for index, match in enumerate(re.finditer(r'(?<![\w-])' + re.escape(term) + r'(?![\w-])', text, re.I)):
            if index >= 8:
                break
            window = text[max(0, match.start() - 400):match.end() + 1800]
            if API_PATTERN.search(window):
                return window[:2200]
    return ''


def fetch_document(url):
    """Bounded GET; no skill code, shell commands, credentials or request bodies."""
    parsed = urlparse(url)
    if parsed.scheme not in ('http', 'https') or parsed.username or parsed.password:
        raise ValueError('仅支持无嵌入凭据的 HTTP / HTTPS 资料查询')
    try:
        response = urlopen(Request(url, headers={'User-Agent': 'WorkNode-Interface-Evidence/1.0'}), timeout=2)
    except HTTPError as error:
        message = str(error)
        error.close()
        raise ValueError(message) from None
    with response:
        mime = response.headers.get('Content-Type', '')
        if not any(kind in mime for kind in ('text/', 'json', 'xml')):
            raise ValueError('查询结果不是可读取的接口文档')
        body = response.read(MAX_BYTES + 1)
        if response.status != 200:
            raise ValueError(f'HTTP {response.status}')
        text = body[:MAX_BYTES].decode('utf-8', 'replace')
        if 'html' in mime:
            text = re.sub(r'<(?:script|style)\b[^>]*>[\s\S]*?</(?:script|style)>', '', text, flags=re.I)
            text = html.unescape(re.sub('<[^>]+>', ' ', text))
        return text, len(body) > MAX_BYTES


def _skill_documents(skill, cache):
    """Index names, not contents, in skill-owned documentation collections."""
    source = Path(skill['source'])
    key = ('document_names', str(source))
    if key not in cache:
        folders = {'references', 'api-references', 'docs'}
        folders.update(re.findall(r'`([\w-]+)/`', skill['text']))
        documents = []
        for folder in sorted(folders):
            directory = source.parent / folder
            if not directory.is_dir() or not directory.resolve().is_relative_to(source.parent):
                continue
            for current, dirs, names in os.walk(directory):
                dirs[:] = [name for name in sorted(dirs) if name not in ('.git', 'node_modules', '__pycache__', 'media', 'figures')
                           and (Path(current) / name).resolve().is_relative_to(source.parent)]
                for name in sorted(names):
                    if Path(name).suffix.lower() in ('.md', '.txt', '.rst', '.json', '.pyi', '.h', '.hpp'):
                        documents.append((Path(current) / name).relative_to(source.parent).as_posix())
                    if len(documents) >= 20000:
                        break
                if len(documents) >= 20000:
                    break
            if len(documents) >= 20000:
                break
        cache[key] = documents
    return cache[key]


def _document_rank(file, target):
    name = str(file).casefold()
    exact = {target, target.removeprefix('package:')}
    if '/' in target:
        exact.add(target.rsplit('/', 1)[-1])
    if any(len(term) >= 3 and re.search(r'(?<![\w])' + re.escape(term.casefold()) + r'(?![\w])', name) for term in exact):
        return 0
    leaf = target.split('.')[-1].split('/')[-1]
    variants = {leaf, re.sub(r'([a-z])([A-Z])', r'\1 \2', leaf), Path(leaf).stem}
    if any(len(term) >= 5 and term.casefold() in name for term in variants):
        return 1
    return 2


def skill_evidence(row, skills, query_cache, budget):
    target, candidates, failures = row['target'], [], []
    for skill in skills:
        text, source = skill['text'], Path(skill['source'])
        related = any(re.search(r'(?<![\w-])' + re.escape(term) + r'(?![\w-])', text, re.I) for term in _terms(target))
        attached = _skill_documents(skill, query_cache)
        ranked = sorted(((_document_rank(file, target), file) for file in attached), key=lambda item: item)
        matching = [file for rank, file in ranked if rank < 2]
        if not related and not matching:
            continue
        snippet = _evidence(text, target)
        inline_snippet = snippet
        links = re.findall(r'\[[^\]]*\]\(([^)]+)\)', text)
        local_links = [link for link in links if urlparse(link).scheme == '' and not link.startswith('#')]
        document_links = list(dict.fromkeys(matching + local_links + (attached if related and not matching else [])))
        if len(attached) >= 20000:
            failures.append(f'{skill["name"]}: 资料文件名达到 20000 个的扫描上限')
        if len(document_links) > MAX_DOCUMENTS:
            failures.append(f'{skill["name"]}: 本地资料候选超过 {MAX_DOCUMENTS} 份，部分尚未读取')
        for link in document_links[:MAX_DOCUMENTS]:
            path = (source.parent / unquote(link.split('#')[0])).resolve()
            if not path.is_relative_to(source.parent) or path.suffix.lower() not in ('.md', '.txt', '.rst', '.json', '.yaml', '.yml', '.h', '.hpp', '.pyi', '.ts'):
                continue
            try:
                cache_key = ('document', str(path))
                if cache_key not in query_cache:
                    query_cache[cache_key] = read_document(path)
                content, truncated = query_cache[cache_key]
            except OSError as error:
                failures.append(f'{skill["name"]}: {path.name} 无法读取：{error}')
                continue
            snippet = _evidence(content, target)
            if not snippet and _document_rank(path.name, target) == 0:
                signature = API_PATTERN.search(content)
                if signature:
                    snippet = '匹配资料：' + path.name + '\n' + content[:300] + '\n接口片段：\n' + content[max(0, signature.start() - 300):signature.end() + 1500]
            if snippet:
                return dict(kind='skill_document', skill=skill['name'], source=str(path), excerpt=snippet,
                            checked_at=datetime.now(timezone.utc).isoformat(), truncated=truncated), failures
        if inline_snippet:
            return dict(kind='skill_document', skill=skill['name'], source=str(source), excerpt=inline_snippet,
                        checked_at=datetime.now(timezone.utc).isoformat(), truncated=skill.get('truncated', False)), failures
        remote = list(dict.fromkeys(re.findall(r'https?://[^\s<>`\)\]\"\']+', text)))
        for url in remote[:3]:
            # Ignore unrelated navigation links; document must still match target after retrieval.
            candidates.append(dict(skill=skill['name'], source=str(source), query=url))
            if url not in query_cache:
                if budget[0] <= 0:
                    failures.append('本次技能查询达到预算，仍有查询方式尚未验证')
                    continue
                budget[0] -= 1
                try:
                    query_cache[url] = fetch_document(url)
                except Exception as error:
                    query_cache[url] = str(error)
            result = query_cache[url]
            if isinstance(result, str):
                failures.append(f'{skill["name"]}: 查询失败：{result}')
                continue
            content, truncated = result
            snippet = _evidence(content, target)
            if snippet:
                return dict(kind='skill_query', skill=skill['name'], source=url, excerpt=snippet,
                            checked_at=datetime.now(timezone.utc).isoformat(), truncated=truncated), failures
            failures.append(f'{skill["name"]}: 查询可达，但未取得与 {target} 匹配的接口说明')
        if not remote:
            failures.append(f'{skill["name"]}: 有相关技能，但未找到可验证的接口文档；脚本 / MCP 查询方式需取得真实结果后确认')
    return dict(kind='unconfirmed', candidates=candidates), failures


def analyze_dependencies(project, focused_files, inventory, scope, descriptions, skills=None):
    from .codegraph_scope import is_focused, blackbox_root
    rows, notices = collect_dependencies(project, focused_files)
    from .codegraph_dependency_sources import artifact_dependencies, configured_evidence
    rows.extend(artifact_dependencies(project, scope))
    if skills is None:
        skills, errors = available_skills(project)
        notices.extend(errors)
    query_cache, proof_cache, configured_cache, budget = {}, {}, {}, [MAX_QUERIES]
    for row in rows:
        target = local_target(project, row, inventory)
        if row.get('import_kind') == 'configured_artifact':
            target = None
        evidence = []
        row.update(resolved_file=target, knowledge_status='gap', has_gap=True)
        configured = configured_evidence(project, row, scope, configured_cache)
        if configured and configured.get('available'):
            row.update(knowledge_status='configured_source', has_gap=False, evidence=[configured], status='configured_source', reason=configured['reason'])
            if row.get('artifact_available') is False:
                row['reason'] += '；声明产物尚未生成，来源仍可定位'
            if row.get('artifact_listing_truncated'):
                row['reason'] += '；产物列表已截断'
            continue
        if target:
            if is_focused(project, target, scope):
                row.update(knowledge_status='project', has_gap=False, reason='项目重点代码可定位，可直接核对源码')
                evidence.append(dict(kind='project', source=target))
            else:
                boundary = blackbox_root(project, target, scope)
                info = descriptions.get(boundary, {})
                row['boundary'] = boundary
                if info.get('interfaces'):
                    from .codegraph_interfaces import _resolve_reference
                    interfaces_by_file = {item['file']: item for item in info.get('interface_files', [])}
                    public_files, queue = set(), [target]
                    while queue:
                        current = queue.pop()
                        if current in public_files:
                            continue
                        public_files.add(current)
                        for reference in interfaces_by_file.get(current, {}).get('references', []):
                            linked = _resolve_reference(project, current, reference, inventory)
                            if linked in interfaces_by_file:
                                queue.append(linked)
                    relevant = [api for api in info['interfaces'] if api['file'] in public_files]
                    if relevant:
                        row.update(knowledge_status='project_interface', has_gap=False, reason='项目黑盒已有公开接口声明；内部调用无需展开')
                        evidence.append(dict(kind='project_interface', source=target, boundary=boundary,
                                             api_count=len(relevant), api_names=sorted({api['name'] for api in relevant}),
                                             declaration_files=sorted({api['file'] for api in relevant}), excerpt=info.get('usage_contract', ''),
                                             partial=info.get('interface_status') != 'identified', truncated=info.get('interface_truncated', False)))
                    else:
                        row['reason'] = '找到了项目黑盒文件，但其公开接口尚未识别；其他文件的接口不作为本文件依据'
                else:
                    row['reason'] = '找到了项目黑盒文件，但尚无可核对的公开接口说明'
        else:
            row['reason'] = '未定位到项目源码，且尚无可核对的接口资料'
        standard = standard_interface(row) if not target else None
        if standard:
            row.update(knowledge_status='standard', has_gap=False, reason='公开标准接口已有通用说明，不要求解析依赖内部实现')
            evidence.append(dict(kind='standard', **standard))
        if row['has_gap']:
            key = (row['target'], row['language'])
            if key not in proof_cache:
                proof_cache[key] = skill_evidence(row, skills, query_cache, budget)
            proof, failures = proof_cache[key]
            row['query_notes'] = failures
            if proof['kind'] != 'unconfirmed':
                row.update(knowledge_status=proof['kind'], has_gap=False, reason='技能已提供可读取的接口说明' if proof['kind'] == 'skill_document' else '技能提供的查询已取得相关接口内容')
                evidence.append(proof)
            else:
                row['query_candidates'] = proof['candidates']
        if configured and not configured.get('available'):
            row['query_notes'] = [configured['reason']] + configured.get('issues', []) + row.get('query_notes', [])
            if row['has_gap']:
                row['reason'] = configured['reason']
        row['evidence'] = evidence
        row['status'] = row['knowledge_status']
    counts = Counter(row['knowledge_status'] for row in rows)
    return rows, dict(total=len(rows), covered=sum(not row['has_gap'] for row in rows),
                      gaps=sum(row['has_gap'] for row in rows), by_status=dict(counts),
                      skills_checked=len(skills), http_queries=MAX_QUERIES - budget[0], notices=notices,
                      local_documents_read=sum(isinstance(key, tuple) and key[0] == 'document' for key in query_cache),
                      dependency_sources_checked=len(configured_cache),
                      note='依赖接口资料覆盖与静态调用绑定分别统计；已覆盖不代表已运行验证或内部关系已解析')


def evidence_text(row):
    parts = [row['target'], row['reason'], '依赖位置：' + row['file'] + ':' + str(row['line'])]
    for item in row.get('evidence', []):
        parts.append('\n依据：' + item.get('source', ''))
        if item.get('skill'):
            parts.append('技能：' + item['skill'])
        for key in ('note', 'excerpt'):
            if item.get(key):
                parts.append(str(item[key]))
        if item.get('checked_at'):
            parts.append('核对时间：' + datetime.fromisoformat(item['checked_at']).astimezone().strftime('%Y-%m-%d %H:%M:%S'))
        if item.get('partial') or item.get('truncated'):
            parts.append('此份资料为部分识别或读取已截断，具体接口需按证据核对。')
    for item in row.get('query_candidates', []):
        parts.append('\n待验证查询：' + item['skill'] + '\n' + item['query'])
    parts.extend(row.get('query_notes', []))
    return '\n'.join(parts)


def covered_call(call, cache, dependencies, candidates=None, shadow_cache=None):
    """Only clear a call gap when its import binding AND API name have evidence."""
    tree = cache.get(call.file)
    if tree is None:
        return None
    point = (call.line - 1, call.col)
    node = tree.root_node.named_descendant_for_point_range(point, point)
    while node is not None and node.type not in ('call', 'call_expression'):
        node = node.parent
    if node is None:
        return None
    function = node.child_by_field_name('function')
    if function is None:
        return None
    expression = function.text.decode('utf-8', 'replace').strip()
    shadow_cache = {} if shadow_cache is None else shadow_cache
    for row in dependencies:
        if row['file'].replace('\\', '/').casefold() != call.file.replace('\\', '/').casefold():
            continue
        api_names = set()
        for proof in row['evidence']:
            api_names.update(proof.get('api_names', []))
            api_names.update(re.findall(r'\b(?:def|function)\s+(\w+)|\b(\w+)\s*\(', proof.get('excerpt', '')))
        # Flatten regex alternatives; no same-name-only guess without an import binding.
        api_names = {part for name in api_names for part in (name if isinstance(name, tuple) else (name,)) if part}
        matched = False
        if row['language'] in ('.py', '.pyi'):
            for alias, original in row.get('bindings', {}).items():
                if expression != alias and not expression.startswith(alias + '.'):
                    continue
                ancestor, shadowed = node.parent, False
                while ancestor is not None:
                    cache_key = (call.file, ancestor.id, alias)
                    if cache_key in shadow_cache:
                        if shadow_cache[cache_key]:
                            shadowed = True
                            break
                        ancestor = ancestor.parent
                        continue
                    params = ancestor.child_by_field_name('parameters')
                    if params is not None and re.search(r'\b' + re.escape(alias) + r'\b', params.text.decode('utf-8', 'replace')):
                        shadow_cache[cache_key] = True
                        shadowed = True
                        break
                    # A local assignment to this alias invalidates module binding evidence.
                    stack = list(ancestor.named_children) if ancestor.type in ('function_definition', 'module') else []
                    while stack and not shadowed:
                        child = stack.pop()
                        if child.type in ('function_definition', 'class_definition', 'lambda'):
                            name = child.child_by_field_name('name')
                            if name is not None and name.text.decode('utf-8', 'replace') == alias:
                                shadowed = True
                            continue
                        if child.type in ('assignment', 'augmented_assignment', 'for_statement', 'named_expression'):
                            left = child.child_by_field_name('left') or child.child_by_field_name('name')
                            if left is not None and re.search(r'\b' + re.escape(alias) + r'\b', left.text.decode('utf-8', 'replace')):
                                shadowed = True
                                break
                        stack.extend(child.named_children)
                    shadow_cache[cache_key] = shadowed
                    if shadowed:
                        break
                    ancestor = ancestor.parent
                if shadowed:
                    continue
                if row['import_kind'] == 'import' and alias == original.split('.')[0] and '.' in original:
                    full = expression
                else:
                    full = original + expression[len(alias):]
                api = full.split('.')[-1]
                if candidates is not None:
                    candidates.append(dict(target=row['target'], expression=expression, api=api,
                                           module=full.rsplit('.', 1)[0] if '.' in full else '', kind='python'))
                if row['knowledge_status'] == 'standard':
                    module = full.rsplit('.', 1)[0] if '.' in full else ''
                    matched = api in STANDARD_CALLS.get(module, set())
                else:
                    matched = api in api_names
                if matched:
                    break
        elif row['language'] in ('.cpp', '.cc', '.cxx', '.hpp', '.hh', '.hxx') and row['knowledge_status'] == 'standard':
            api = expression.removeprefix('std::').split('<')[0]
            matched = expression.startswith('std::') and api in STANDARD_CALLS.get(row['target'], set())
            if candidates is not None and matched:
                candidates.append(dict(target=row['target'], expression=expression, api=api, module=row['target'], kind='cpp'))
        if matched and not row['has_gap']:
            return dict(dependency=row['target'], knowledge_status=row['knowledge_status'], expression=expression,
                        evidence=row['evidence'], note='导入绑定和接口名称已有资料依据；静态内部目标未定位，不生成 CALLS 边，也不等于运行验证')
    return None


def covered_candidate(candidates, dependencies):
    """Recheck saved import bindings without rebuilding implementation graphs."""
    for candidate in candidates:
        for row in dependencies:
            if row['target'] != candidate['target'] or row['has_gap']:
                continue
            if row['knowledge_status'] == 'standard':
                known = candidate['api'] in STANDARD_CALLS.get(candidate['module'], set())
            else:
                names = set()
                for proof in row['evidence']:
                    names.update(proof.get('api_names', []))
                    names.update(part for pair in re.findall(r'\b(?:def|function)\s+(\w+)|\b(\w+)\s*\(', proof.get('excerpt', '')) for part in pair if part)
                known = candidate['api'] in names
            if known:
                return dict(dependency=row['target'], knowledge_status=row['knowledge_status'], expression=candidate['expression'],
                            evidence=row['evidence'], note='按索引保存的导入绑定核对接口资料；未生成内部 CALLS 边，未运行验证')
    return None


def refresh_evidence(project, database):
    """Recheck evidence under the same writer lock used by the MCP indexer."""
    from contextlib import closing
    import sqlite3
    from time import perf_counter
    from filelock import FileLock
    from .codegraph import GraphStore
    from .codegraph_scope import scoped_inventory, is_focused
    database = Path(database)
    if not database.is_file():
        raise ValueError('请先重建索引并选择重点目录')
    with FileLock(str(database.parent / 'rebuild.lock'), timeout=0):
        started = perf_counter()
        store = GraphStore(str(database))
        report = store.stats().get('extraction') or {}
        scope = report.get('scope')
        if not scope:
            raise ValueError('旧索引未记录重点范围，请先重建并选择重点目录')
        with store.connect() as conn:
            from .codegraph import node_data
            descriptions = {item['raw']['boundary_path']: item['raw']
                            for row in conn.execute("SELECT * FROM nodes WHERE type='Module'")
                            if (item := node_data(row))['raw'].get('black_box')}
            calls = [json.loads(row[0]) for row in conn.execute("SELECT data FROM worknode_index_diagnostics WHERE category='call_resolution'")]
        inventory, _ = scoped_inventory(project, scope)
        focused = [rel for rel in inventory if is_focused(project, rel, scope)]
        rows, summary = analyze_dependencies(project, focused, inventory, scope, descriptions)
        freshness = store.coverage(project).get('freshness', {})
        stale = {file.replace('\\', '/').casefold() for file in freshness.get('changed', []) + freshness.get('missing', [])}
        for row in rows:
            source_files = {file.casefold() for proof in row['evidence'] for file in proof.get('declaration_files', [])}
            source_files.add((row.get('resolved_file') or '').casefold())
            if row['knowledge_status'] == 'project_interface' and source_files.intersection(stale):
                row.update(has_gap=True, status='gap', knowledge_status='gap', evidence=[], reason='黑盒源码已变化，接口摘要可能过期，请重建索引')
        summary.update(covered=sum(not row['has_gap'] for row in rows), gaps=sum(row['has_gap'] for row in rows),
                       by_status=dict(Counter(row['knowledge_status'] for row in rows)))
        for call in calls:
            proof = covered_candidate(call.get('import_candidates', []), [row for row in rows if row['file'].casefold() == call['file'].casefold()])
            if call['file'].replace('\\', '/').casefold() in stale:
                proof = None
                call['reason'] = '使用文件已变化，请重建索引后重新核对调用绑定'
            else:
                call['reason'] = ('静态调用目标尚未定位，但此接口已有依赖资料依据，不计接口知识缺口' if proof
                                  else '静态调用尚未定位到具体目标，暂无可确认的接口资料绑定；需要按源码核对')
            call.update(has_gap=proof is None, interface_coverage=proof)
        if calls:
            report.update(call_interfaces_covered=sum(not call['has_gap'] for call in calls), call_interface_gaps=sum(call['has_gap'] for call in calls))
        report.update(dependency_knowledge=summary, dependency_ms=round((perf_counter() - started) * 1000, 2),
                      dependency_evidence_at=datetime.now(timezone.utc).isoformat())
        with closing(sqlite3.connect(database, timeout=30)) as conn, conn:
            conn.execute("DELETE FROM worknode_index_diagnostics WHERE category IN ('dependency', 'boundary_dependency')")
            for row in rows:
                data = json.dumps(row, ensure_ascii=False)
                conn.execute('INSERT INTO worknode_index_diagnostics(category,file,status,data) VALUES(?,?,?,?)',
                             ('boundary_dependency', row['file'], row['status'], data))
                if row['has_gap']:
                    conn.execute('INSERT INTO worknode_index_diagnostics(category,file,status,data) VALUES(?,?,?,?)',
                                 ('dependency', row['file'], row['status'], data))
            if calls:
                conn.execute("DELETE FROM worknode_index_diagnostics WHERE category IN ('call', 'call_resolution')")
                for call in calls:
                    data = json.dumps(call, ensure_ascii=False)
                    conn.execute('INSERT INTO worknode_index_diagnostics(category,file,status,data) VALUES(?,?,?,?)',
                                 ('call_resolution', call['file'], 'unresolved' if call['has_gap'] else 'covered', data))
                    if call['has_gap']:
                        conn.execute('INSERT INTO worknode_index_diagnostics(category,file,status,data) VALUES(?,?,?,?)',
                                     ('call', call['file'], 'unresolved', data))
            conn.execute('UPDATE worknode_index_manifest SET data=? WHERE id=1', (json.dumps(report, ensure_ascii=False),))
        return summary
