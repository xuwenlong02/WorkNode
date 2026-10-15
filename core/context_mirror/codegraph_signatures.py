"""Conservative current-source checks of indexed, confirmed Python callers."""
import ast
import hashlib
from pathlib import Path
from time import monotonic

from .codegraph import GraphStore
from .codegraph_evidence import confidence, metadata
from .codegraph_traversal import resolve
from .python_contracts import FunctionBody, arguments_match, definitions

MAX_SOURCE_BYTES = 1024 * 1024


def read_python(root, file):
    path = Path(file)
    path = (root / path).resolve() if not path.is_absolute() else path.resolve()
    if not path.is_relative_to(root) or path.suffix.lower() != '.py':
        raise ValueError('仅核验项目内 Python 源码')
    with path.open('rb') as stream:
        source = stream.read(MAX_SOURCE_BYTES + 1)
    if len(source) > MAX_SOURCE_BYTES:
        raise ValueError('源码超过 1 MiB 检查预算')
    tree = ast.parse(source, filename=str(path))
    return dict(path=path, digest=hashlib.sha256(source).hexdigest(), tree=tree, definitions=definitions(tree))


def symbol_name(row):
    parts = row['qualified_name'].rsplit('::', 2)
    owner = parts[-2] if len(parts) == 3 else ''
    return (owner + '.' if owner else '') + row['name']


def check_symbol(conn, root, symbol, limit, deadline):
    result = dict(status='unverified', symbol=dict(id=symbol['id'], qualified_name=symbol['qualified_name']),
                  findings=[], checked_calls=0, skipped=[], truncated=False,
                  note='仅检查已索引且可静态确认的 Python 调用，不执行源码；未报告不代表完整兼容。')
    facts = metadata(symbol.get('metadata'))
    if facts.get('black_box') or facts.get('inferred') or Path(symbol.get('file_path') or '').suffix.lower() != '.py':
        result['skipped'].append(dict(reason='黑盒、推断节点或非 Python 符号未核验'))
        return result
    cache = {}
    def load(file):
        if file not in cache:
            if len(cache) >= 32 or monotonic() > deadline:
                raise ValueError('达到文件数量或检查时间预算')
            cache[file] = read_python(root, file)
        return cache[file]
    try:
        target_file = load(symbol['file_path'])
        targets = target_file['definitions'].get(symbol_name(symbol), [])
        if len(targets) != 1:
            raise ValueError('定义缺失、重载或重定义，未核验')
        target, target_owner = targets[0]
        module_bindings = FunctionBody([statement for statement in target_file['tree'].body
                                       if not isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))]).bound
        if not target_owner and target.name in module_bindings:
            raise ValueError('模块名称绑定不唯一，未核验')
        callers = conn.execute('SELECT n.*,e.metadata AS edge_metadata FROM edges e JOIN nodes n ON n.id=e.source_id '
                               'WHERE e.target_id=? AND e.type=\'CALLS\' ORDER BY n.id LIMIT ?',
                               (symbol['id'], limit + 1)).fetchall()
        result['truncated'] = len(callers) > limit
        for raw in callers[:limit]:
            if monotonic() > deadline or result['checked_calls'] >= 200:
                result['truncated'] = True
                break
            caller = dict(raw)
            evidence = metadata(caller['edge_metadata'])
            reason = None
            if confidence('CALLS', evidence, metadata(caller['metadata']), facts) != 'confirmed':
                reason = '调用边缺少已确认的静态依据'
            elif caller['file_path'] != symbol['file_path']:
                reason = '跨文件导入与遮蔽尚未核验'
            else:
                choices = load(caller['file_path'])['definitions'].get(symbol_name(caller), [])
                if len(choices) != 1:
                    reason = '调用方定义缺失或不唯一'
                else:
                    caller_node, caller_owner = choices[0]
                    body = FunctionBody(caller_node.body)
                    matched = False
                    for call in body.calls:
                        if monotonic() > deadline or result['checked_calls'] >= 200:
                            result['truncated'] = True
                            break
                        issue, skipped = arguments_match(call, target, target_owner, caller_node, caller_owner, body.bound)
                        if issue is None and skipped is None:
                            continue
                        matched = True
                        if skipped:
                            reason = skipped
                            continue
                        result['checked_calls'] += 1
                        if issue and len(result['findings']) < limit:
                            result['findings'].append(dict(file=caller['file_path'], line=call.lineno,
                                caller=caller['qualified_name'], target=symbol['qualified_name'],
                                confidence='confirmed', reason=issue[:500]))
                        elif issue:
                            result['truncated'] = True
                    if not matched:
                        reason = '当前调用未定位，索引可能已变化'
            if reason and len(result['skipped']) < limit:
                result['skipped'].append(dict(caller=caller['qualified_name'], reason=reason))
        for source in cache.values():
            with source['path'].open('rb') as stream:
                digest = hashlib.sha256(stream.read(MAX_SOURCE_BYTES + 1)).hexdigest()
            if digest != source['digest']:
                result.update(status='changed_during_check', findings=[], note='核验期间源码发生变化，本次未返回过期诊断')
                return result
        result['status'] = 'checked' if result['checked_calls'] else 'unverified'
    except (OSError, SyntaxError, ValueError) as error:
        result.update(status='unverified', findings=[])
        result['skipped'].append(dict(reason=str(error)[:300]))
    return result


def signature_check(database, qualified_name, node_id=None, limit=30):
    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError('limit 必须是 1–100 的整数')
    with GraphStore(database).connect() as conn:
        symbol = resolve(conn, qualified_name, node_id)
        if symbol is None:
            return dict(status='not_found', qualified_name=qualified_name, findings=[])
        project = conn.execute("SELECT file_path FROM nodes WHERE type='Project' ORDER BY id LIMIT 1").fetchone()
        if not project:
            raise ValueError('索引缺少项目根目录')
        return check_symbol(conn, Path(project[0]).resolve(), symbol, limit, monotonic() + 2)
