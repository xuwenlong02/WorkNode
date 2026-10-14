"""Automatic public API inventories. No symbol resolution or implementation call graph."""
import ast
from collections import defaultdict
import json
import fnmatch
from pathlib import Path
import re

MAX_FILE_BYTES = 192 * 1024
MAX_FILES = 64
MAX_APIS = 256


def _text(node):
    return node.text.decode('utf-8', 'replace') if node is not None else ''


def _field(node, *names):
    return next((child for key in names if (child := node.child_by_field_name(key)) is not None), None)


def _body(node):
    return _field(node, 'body') or next((child for child in node.named_children
                                       if child.type in ('block', 'class_body', 'statement_block', 'field_declaration_list')), None)


def _doc(node, source):
    body = _body(node)
    if body is not None and body.named_children:
        first = body.named_children[0]
        if first.type == 'expression_statement' and first.named_children and first.named_children[0].type == 'string':
            try:
                value = ast.literal_eval(_text(first.named_children[0]))
                if isinstance(value, str):
                    return value[:3000]
            except (ValueError, SyntaxError):
                pass
    before = source[:node.start_byte].decode('utf-8', 'replace').splitlines()
    collected = []
    for line in reversed(before[-16:]):
        stripped = line.strip()
        if stripped.startswith(('#', '//', '*', '/**')) or stripped.endswith('*/'):
            collected.append(stripped)
        elif not stripped and not collected:
            continue
        else:
            break
    return '\n'.join(reversed(collected))[:3000]


def _entry(node, source, rel, name, kind, owner='', prefix=''):
    body = _body(node)
    end = body.start_byte if body is not None else node.end_byte
    header = source[node.start_byte:end].decode('utf-8', 'replace').strip().rstrip('{:; ').strip()
    # A public variable declaration may have an implementation initializer.
    if kind in ('Property', 'Constant'):
        header = header.split('=', 1)[0].strip()
    qualified = (owner + '.' if owner else '') + name
    parameters = _text(_field(node, 'parameters'))[:2000]
    args = '' if parameters.strip('() \n\t') in ('', 'self', 'cls') else '...'
    decorators = source[node.parent.start_byte:node.start_byte].decode('utf-8', 'replace') if node.parent is not None and node.parent.type == 'decorated_definition' else ''
    static = bool(re.search(r'\bstatic\b|@(?:static|class)method', header + decorators))
    usage = qualified
    if kind == 'Method':
        usage = owner + ('.' if static else '(...).') + name + '(' + args + ')'
    elif kind == 'Constructor':
        usage = owner + '(' + args + ')'
    elif kind == 'Function':
        usage = qualified + '(' + args + ')'
    return dict(name=name, qualified_name=qualified, kind=kind, file=rel, line=node.start_point[0] + 1,
                signature=(prefix + header)[:3000], parameters=parameters,
                returns=_text(_field(node, 'return_type', 'result', 'type'))[:500],
                documentation=_doc(node, source), evidence='public_declaration',
                usage=usage)


def _ast_interfaces(source, rel, parser):
    tree = parser.parse(source)
    ext = Path(rel).suffix.lower()
    entries = []
    exports = None
    named_exports = set()
    for child in tree.root_node.named_children:
        if child.type == 'export_statement' and not re.search(r'\bfrom\s+[\'"]', _text(child)):
            clause = re.search(r'export\s*\{([^}]+)\}', _text(child))
            if clause:
                named_exports.update(part.strip().split(' as ')[0] for part in clause[1].split(','))
    if ext in ('.py', '.pyi'):
        for child in tree.root_node.named_children:
            text = _text(child)
            match = re.fullmatch(r'\s*__all__\s*=\s*(.+)', text, re.S)
            if match:
                try:
                    value = ast.literal_eval(match[1])
                    if isinstance(value, (list, tuple)) and all(isinstance(name, str) for name in value):
                        exports = set(value)
                except (ValueError, SyntaxError):
                    pass

    def visit(node, owner='', exported=False, visibility='public', interface=False):
        if len(entries) >= MAX_APIS:
            return
        kind = node.type
        if kind == 'decorated_definition':
            child = _field(node, 'definition')
            if child is not None:
                visit(child, owner, exported, visibility, interface)
            return
        if kind == 'export_statement':
            child = _field(node, 'declaration', 'value')
            if child is not None:
                visit(child, owner, True, visibility, interface)
            return
        if kind in ('class_definition', 'class_declaration', 'interface_declaration', 'class_specifier', 'struct_specifier'):
            name = _text(_field(node, 'name'))
            modifiers = ' '.join(_text(child) for child in node.named_children if child.type == 'modifiers')
            if not name or name.startswith('_'):
                return
            if ext in ('.py', '.pyi') and not owner and exports is not None and name not in exports:
                return
            if ext in ('.js', '.jsx', '.ts', '.tsx', '.mts', '.cts', '.mjs') and not owner and not exported and name not in named_exports and not rel.endswith('.d.ts'):
                return
            if ext == '.java' and 'public' not in modifiers and not interface:
                return
            entries.append(_entry(node, source, rel, name, 'Interface' if 'interface' in kind else 'Class', owner))
            body = _body(node)
            if body is not None:
                access = 'private' if kind == 'class_specifier' else 'public'
                for member in body.named_children:
                    if member.type == 'access_specifier':
                        access = _text(member)
                    else:
                        visit(member, (owner + '.' if owner else '') + name, True, access, kind == 'interface_declaration')
            return
        if kind in ('function_definition', 'function_declaration', 'method_definition', 'method_declaration', 'constructor_declaration', 'function_signature', 'method_signature'):
            name_node = _field(node, 'name')
            if name_node is None and _field(node, 'declarator') is not None:
                declarator = _field(node, 'declarator')
                while declarator is not None and _field(declarator, 'declarator') is not None:
                    declarator = _field(declarator, 'declarator')
                name_node = declarator
            name = _text(name_node) or ('default' if exported else '')
            header = source[node.start_byte:(_body(node).start_byte if _body(node) is not None else node.end_byte)].decode('utf-8', 'replace')
            if not name or (name.startswith(('_', '#')) and name != '__init__') or visibility != 'public':
                return
            if re.search(r'\b(private|protected)\b', header):
                return
            if ext in ('.py', '.pyi') and not owner and exports is not None and name not in exports:
                return
            if ext in ('.js', '.jsx', '.ts', '.tsx', '.mts', '.cts', '.mjs') and not owner and not exported and name not in named_exports and not rel.endswith('.d.ts'):
                return
            if ext == '.java' and 'public' not in header and not interface:
                return
            if ext == '.go' and not name[0].isupper():
                return
            if ext in ('.c', '.cpp', '.cc', '.cxx') and re.search(r'\bstatic\b', header):
                return
            receiver = _field(node, 'receiver')
            if receiver is not None:
                receiver_type = re.findall(r'\*?([A-Za-z_]\w*)', _text(receiver))
                if receiver_type:
                    owner = receiver_type[-1]
            entries.append(_entry(node, source, rel, name, 'Constructor' if name in ('__init__', 'constructor') or 'constructor' in kind else 'Method' if owner else 'Function', owner))
            return  # Never visit callable bodies.
        if kind in ('lexical_declaration', 'variable_declaration'):
            for declaration in node.named_children:
                if declaration.type != 'variable_declarator':
                    continue
                name = _text(_field(declaration, 'name'))
                if not exported and name not in named_exports:
                    continue
                value = _field(declaration, 'value')
                if value is not None and value.type in ('arrow_function', 'function_expression'):
                    entry = _entry(value, source, rel, name, 'Function', owner, prefix='export const ' + name + ' = ')
                else:
                    entry = _entry(declaration, source, rel, name, 'Constant', owner, prefix='export const ')
                if name and not name.startswith('_'):
                    entries.append(entry)
            return
        if kind in ('public_field_definition', 'property_signature') and owner and visibility == 'public':
            header = _text(node)
            name = _text(_field(node, 'name'))
            if name and not name.startswith(('_', '#')) and not re.search(r'\b(private|protected)\b', header):
                entries.append(_entry(node, source, rel, name, 'Property', owner))
            return
        if kind in ('declaration', 'field_declaration') and ext in ('.h', '.hpp', '.hh', '.hxx', '.cpp', '.c', '.cc'):
            declarator = _field(node, 'declarator')
            if declarator is not None and declarator.type == 'function_declarator' and visibility == 'public':
                name = _text(_field(declarator, 'declarator'))
                if name and not name.startswith('_') and not re.search(r'\bstatic\b', _text(node)):
                    entry = _entry(node, source, rel, name, 'Method' if owner else 'Function', owner)
                    entry['parameters'] = _text(_field(declarator, 'parameters'))
                    entry['usage'] = (owner + '(...).' if owner else '') + name + ('(...)' if entry['parameters'].strip('() ') not in ('', 'void') else '()')
                    entries.append(entry)
            return
        if kind == 'type_spec' and ext == '.go':
            name = _text(_field(node, 'name'))
            if name and name[0].isupper():
                entry = _entry(node, source, rel, name, 'Type', owner)
                entry['signature'] = 'type ' + name + ' ' + (_field(node, 'type').type if _field(node, 'type') is not None else '')
                entries.append(entry)
            return
        # Only declaration containers; no expressions, statements or initializer traversal.
        if kind in ('module', 'program', 'translation_unit', 'source_file', 'namespace_definition',
                    'declaration_list', 'type_declaration', 'ambient_declaration'):
            for child in node.named_children:
                visit(child, owner, exported, visibility, interface)
    visit(tree.root_node)
    references = []
    for child in tree.root_node.named_children:
        text = _text(child)
        if child.type == 'export_statement':
            match = re.search(r'\bfrom\s+[\'"]([^\'"]+)', text)
            if match:
                names = re.search(r'export\s*\{([^}]+)\}', text)
                references.append(dict(path=match[1], names=[part.strip().split(' as ')[0] for part in names[1].split(',')] if names else None))
        if Path(rel).name == '__init__.py' and child.type == 'import_from_statement':
            match = re.match(r'from\s+([.\w]+)\s+import\s+(.+)', text, re.S)
            if match:
                names = [part.strip().split(' as ')[0] for part in match[2].strip('() ').split(',')]
                references.append(dict(path=match[1], names=None if '*' in names else names, python=True))
    return entries, bool(tree.root_node.has_error), references


def _lexical_interfaces(source, rel):
    """PHP/Dart declaration-only fallback; brace bodies are skipped, not analyzed."""
    text = source.decode('utf-8', 'replace')
    entries, scopes, references = [], [], []
    buffer, line, start_line, parens, body_depth = '', 1, 1, 0, 0
    quote, comment, literal = None, None, ''
    index = 0

    def declaration(header, at_line):
        header = re.sub(r'^\s*<\?php\s*', '', header.strip())
        if not header or re.search(r'\b(private|protected)\b', header):
            return None
        cls = re.search(r'\b(class|interface|trait|enum|mixin)\s+(\w+)', header)
        match = re.search(r'(?:function\s+&?\s*)?([A-Za-z_]\w*(?:\.\w+)?)\s*\((.*)\)', header, re.S)
        if cls:
            name, kind, params = cls[2], 'Class', ''
        elif match:
            if Path(rel).suffix == '.php' and not re.search(r'\bfunction\b', header):
                return None
            if '=' in header[:header.find('(')]:
                return None
            name, kind, params = match[1], 'Method' if scopes else 'Function', '(' + match[2].strip() + ')'
            if name in ('if', 'for', 'while', 'switch', 'catch', 'new'):
                return None
        else:
            return None
        if name.startswith('_') and name not in ('__construct',):
            return None
        owner = '.'.join(scopes)
        if scopes and (name == scopes[-1] or name.startswith(scopes[-1] + '.') or name == '__construct'):
            kind = 'Constructor'
        qualified = (owner + '.' if owner and kind != 'Class' else '') + name
        returns = ''
        if match and not cls and kind != 'Constructor':
            if Path(rel).suffix == '.php':
                returns = header[match.end():].strip().lstrip(':').strip()
            else:
                prefix = header[:match.start()].strip()
                returns = re.sub(r'\b(static|external|abstract|override)\b', '', prefix).strip()
        preceding = text.splitlines()[max(0, at_line - 17):max(0, at_line - 1)]
        docs = []
        for doc_line in reversed(preceding):
            if doc_line.strip().startswith(('//', '*', '/**')):
                docs.append(doc_line.strip())
            elif doc_line.strip():
                break
        usage = qualified
        if kind == 'Constructor':
            usage = (owner if name == '__construct' else name) + '(...)'
        elif kind == 'Method':
            usage = owner + ('.' if re.search(r'\bstatic\b', header) else '(...).') + name + '(...)'
        elif kind == 'Function':
            usage += '(...)'
        return dict(name=name, qualified_name=qualified, kind=kind, file=rel, line=at_line,
                    signature=' '.join(header.split())[:3000], parameters=params[:2000], returns=returns[:500], documentation='\n'.join(reversed(docs)),
                    evidence='declaration_scan', usage=usage)

    while index < len(text) and len(entries) < MAX_APIS:
        ch = text[index]
        nxt = text[index:index + 2]
        if ch == '\n':
            line += 1
        if comment == 'line':
            if ch == '\n':
                comment = None
            index += 1
            continue
        if comment == 'block':
            if nxt == '*/':
                comment = None
                index += 2
            else:
                index += 1
            continue
        if quote:
            if ch == '\\':
                if not body_depth:
                    literal += text[index:index + 2]
                index += 2
                continue
            if ch == quote:
                if not body_depth:
                    buffer += quote + literal + quote if re.match(r'^\s*export\b', buffer) else '"…"'
                quote = None
            elif not body_depth and len(literal) < 1000:
                literal += ch
            index += 1
            continue
        if nxt in ('//', '/*'):
            comment = 'line' if nxt == '//' else 'block'
            index += 2
            continue
        if ch in ('"', "'", '`'):
            quote = ch
            literal = ''
            index += 1
            continue
        if body_depth:
            if ch == '{':
                body_depth += 1
            elif ch == '}':
                body_depth -= 1
            index += 1
            continue
        if not buffer.strip() and not ch.isspace():
            start_line = line
        if ch == '(':
            parens += 1
        elif ch == ')':
            parens = max(0, parens - 1)
        if ch == '{' and not parens:
            entry = declaration(buffer, start_line)
            if entry:
                entries.append(entry)
            if entry and entry['kind'] == 'Class':
                scopes.append(entry['name'])
            else:
                body_depth = 1
            buffer = ''
        elif ch == '}' and not parens:
            if scopes:
                scopes.pop()
            buffer = ''
        elif ch == ';' and not parens:
            reference = re.match(r'\s*export\s+[\'"]([^\'"]+)[\'"]([^;]*)', buffer)
            if reference:
                shown = re.search(r'\bshow\s+([\w, ]+)', reference[2])
                references.append(dict(path=reference[1], names=[name.strip() for name in shown[1].split(',')] if shown else None))
            entry = declaration(buffer.split('=>', 1)[0], start_line)
            if entry:
                entries.append(entry)
            buffer = ''
        else:
            buffer += ch
        index += 1
    return entries, references


def scan_interface_file(project, relative):
    from .codegraph_incremental import cached_interface
    return cached_interface(project, relative, _scan_interface_file)


def _scan_interface_file(project, relative):
    from .graph import _manual_parser
    root = Path(project).resolve()
    path = (root / relative).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        return dict(entries=[], status='unavailable', reason='接口文件不可读取', truncated=False)
    with path.open('rb') as stream:
        source = stream.read(MAX_FILE_BYTES + 1)
    truncated = len(source) > MAX_FILE_BYTES
    source = source[:MAX_FILE_BYTES]
    ext = path.suffix.lower()
    grammar_ext = '.py' if ext == '.pyi' else '.hpp' if ext == '.h' and re.search(rb'\b(class|namespace)\b', source) else ext
    parser = _manual_parser(grammar_ext)
    if parser is not None:
        entries, errors, references = _ast_interfaces(source, relative, parser)
        status, reason = ('partial', '接口声明存在语法错误，保留已识别项') if errors else ('identified', '已读取公开声明；未遍历函数体或解析内部调用关系')
    elif ext in ('.php', '.dart'):
        entries, references = _lexical_interfaces(source, relative)
        status, reason = 'partial', '使用声明扫描提取公开接口；复杂语法和动态导出尚未确认'
    else:
        entries, references, status, reason = [], [], 'unsupported', '该语言的浅层接口规则未实现；保留文档与调用资料'
    unique = {(entry['qualified_name'], entry['signature']): entry for entry in entries}
    return dict(entries=list(unique.values())[:MAX_APIS], references=references, status=status, reason=reason,
                truncated=truncated or len(entries) >= MAX_APIS)


def _resolve_reference(project, source, reference, inventory):
    root = Path(project).resolve()
    spec = reference['path']
    if reference.get('python'):
        if spec.startswith('.'):
            count = len(spec) - len(spec.lstrip('.'))
            base = (root / source).parent
            for _ in range(count - 1):
                base = base.parent
            path = base / spec.lstrip('.').replace('.', '/')
        else:
            path = root / spec.replace('.', '/')
    else:
        if not spec.startswith('.') and not (Path(source).suffix == '.dart' and ':' not in spec):
            return None
        path = (root / source).parent / spec
    choices = [path] + [Path(str(path) + ext) for ext in ('.py', '.pyi', '.ts', '.tsx', '.js', '.mjs', '.dart')] + [path / name for name in ('__init__.py', 'index.ts', 'index.js')]
    for candidate in choices:
        candidate = candidate.resolve()
        if candidate.is_relative_to(root):
            relative = candidate.relative_to(root).as_posix()
            if relative in inventory:
                return relative
    return None


def analyze_boundaries(project, descriptions, boundaries, inventory, imports, calls):
    """Derive usage summaries automatically from declarations, docs and caller evidence."""
    from .graph import _canon
    modules = defaultdict(list)
    for rel, boundary in boundaries.items():
        modules[boundary].append(rel)
    imported = {target for targets in imports.values() for target in targets}
    reports = {}
    for module, data in descriptions.items():
        candidates = [rel for rel in modules[module] if Path(rel).suffix.lower() not in ('.json', '.yaml', '.yml', '.css', '.html', '.xml')]
        candidates.sort(key=lambda rel: (0 if _canon(rel) in imported else 1,
                                         0 if Path(rel).name.startswith(('__init__', 'index.')) or rel.endswith(('.pyi', '.d.ts', '.h', '.hpp')) else 1, rel))
        seeds = [rel for rel in candidates if _canon(rel) in imported or Path(rel).name.startswith(('__init__', 'index.'))
                 or rel.endswith(('.pyi', '.d.ts', '.h', '.hpp')) or Path(rel).stem == Path(module).name]
        manifest_paths = []
        for document in data.get('documentation', []):
            if Path(document['file']).name != 'package.json':
                continue
            try:
                manifest = json.loads(document['text'])
            except ValueError:
                continue
            def paths(value):
                if isinstance(value, str):
                    manifest_paths.append((Path(document['file']).parent / value).as_posix())
                elif isinstance(value, dict):
                    for item in value.values():
                        paths(item)
                elif isinstance(value, list):
                    for item in value:
                        paths(item)
            for key in ('exports', 'main', 'module', 'types'):
                paths(manifest.get(key))
        manifest_entries = [rel for rel in candidates if any(fnmatch.fnmatchcase(rel, pattern) for pattern in manifest_paths)]
        if manifest_entries:
            seeds = list(dict.fromkeys([rel for rel in seeds if _canon(rel) in imported] + manifest_entries))
        discovery = not seeds
        queue = [(rel, None) for rel in (seeds or candidates)[:MAX_FILES]]
        interfaces, files, visited, cached, unique = [], [], set(), {}, set()
        module_canon = {_canon(rel) for rel in modules[module]}
        while queue:
            rel, allowed = queue.pop(0)
            projection = (rel, None if allowed is None else frozenset(allowed))
            if projection in visited:
                continue
            if rel not in cached:
                if len(files) >= MAX_FILES:
                    queue.insert(0, (rel, allowed))
                    break
                try:
                    cached[rel] = scan_interface_file(project, rel)
                except (OSError, ValueError) as error:
                    cached[rel] = dict(entries=[], status='unavailable', reason=str(error), truncated=False)
                result = cached[rel]
                files.append(dict(file=rel, status=result['status'], reason=result['reason'], count=len(result['entries']), truncated=result['truncated'], references=result.get('references', [])))
            visited.add(projection)
            result = cached[rel]
            visible = result['entries'] if allowed is None else [entry for entry in result['entries']
                       if entry['qualified_name'].split('.')[0] in allowed or entry['name'] in allowed]
            for entry in visible:
                identity = (entry['file'], entry['qualified_name'], entry['signature'])
                if identity not in unique and len(interfaces) < MAX_APIS:
                    interfaces.append(entry)
                    unique.add(identity)
            for reference in result.get('references', []):
                target = _resolve_reference(project, rel, reference, inventory)
                if target is not None and _canon(target) in module_canon:
                    names = reference.get('names')
                    if allowed is not None:
                        names = list(set(allowed).intersection(names)) if names is not None else allowed
                        if not names:
                            continue
                    queue.append((target, names))
            if len(interfaces) >= MAX_APIS:
                break
        names = {entry['name'] for entry in interfaces}
        usage_sites = []
        for call in calls:
            if call.callee_name.split('.')[-1] not in names or not imported.intersection(module_canon):
                continue
            if not imports.get(call.file, set()).intersection(module_canon):
                continue
            usage_sites.append(dict(file=call.file, line=call.line, expression=call.callee_name + '(...)',
                                    confidence='candidate', note='重点代码中的同名调用线索，尚未确认绑定；不生成 CALLS 边'))
            if len(usage_sites) >= 30:
                break
        snippets = [doc['text'][:600] for doc in data.get('documentation', []) if Path(doc['file']).suffix.lower() in ('.md', '.rst')]
        summary = f'自动识别 {len(interfaces)} 个公开接口，来自 {len(files)} 个声明文件。'
        if interfaces:
            summary += '\n调用入口：' + '、'.join(entry['qualified_name'] for entry in interfaces[:12])
        if snippets:
            summary += '\n文档说明：\n' + '\n'.join(snippets)
        if not interfaces:
            summary += '\n尚未确认公开接口；仅有文档资料不等于已理解模块 API。'
        partial = discovery or any(item['status'] != 'identified' or item['truncated'] for item in files)
        data.update(usage_contract=summary, interfaces=interfaces, interface_files=files, usage_sites=usage_sites,
                    analysis_level='interface', interface_status='partial' if partial else 'identified' if interfaces else 'unknown',
                    interface_truncated=bool(queue) or len(seeds or candidates) > MAX_FILES or len(interfaces) >= MAX_APIS,
                    interface_basis='entrypoints_and_reexports' if not discovery else 'public_declaration_candidates',
                    note='自动分析公开声明、接口文档与使用线索；未解析内部调用链。调用形式由声明生成，候选用法未视为已验证调用。')
        reports[module] = dict(api_count=len(interfaces), files=len(files), status=data['interface_status'], truncated=data['interface_truncated'])
    return reports
