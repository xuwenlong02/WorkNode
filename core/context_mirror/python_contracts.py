"""Python argument contracts without importing or executing project code."""
import ast
import inspect

_VALUE = object()


def definitions(tree):
    found = {}
    def collect(body, owner=''):
        for node in body:
            if isinstance(node, ast.ClassDef):
                collect(node.body, (owner + '.' if owner else '') + node.name)
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                key = (owner + '.' if owner else '') + node.name
                found.setdefault(key, []).append((node, owner))
    collect(tree.body)
    return found


def signature(node):
    """inspect.Signature.bind checks required/default/pos-only/kw-only/variadic rules."""
    args, params = node.args, []
    positional = args.posonlyargs + args.args
    for index, arg in enumerate(positional):
        kind = inspect.Parameter.POSITIONAL_ONLY if index < len(args.posonlyargs) else inspect.Parameter.POSITIONAL_OR_KEYWORD
        default = _VALUE if index >= len(positional) - len(args.defaults) else inspect.Parameter.empty
        params.append(inspect.Parameter(arg.arg, kind, default=default))
    if args.vararg:
        params.append(inspect.Parameter(args.vararg.arg, inspect.Parameter.VAR_POSITIONAL))
    for arg, default in zip(args.kwonlyargs, args.kw_defaults):
        params.append(inspect.Parameter(arg.arg, inspect.Parameter.KEYWORD_ONLY,
                                        default=inspect.Parameter.empty if default is None else _VALUE))
    if args.kwarg:
        params.append(inspect.Parameter(args.kwarg.arg, inspect.Parameter.VAR_KEYWORD))
    return inspect.Signature(params)


def binding(node, owner):
    names = [decorator.id if isinstance(decorator, ast.Name) else '' for decorator in node.decorator_list]
    if any(name not in ('staticmethod', 'classmethod') for name in names):
        return None
    return 'static' if 'staticmethod' in names else 'class' if 'classmethod' in names else 'instance' if owner else 'function'


class FunctionBody(ast.NodeVisitor):
    def __init__(self, body):
        self.calls, self.bound = [], set()
        for node in body:
            self.visit(node)

    def visit_Call(self, node):
        self.calls.append(node)
        self.generic_visit(node)

    def visit_Name(self, node):
        if isinstance(node.ctx, (ast.Store, ast.Del)):
            self.bound.add(node.id)

    def visit_Import(self, node):
        self.bound.update(alias.asname or alias.name.split('.')[0] for alias in node.names)

    def visit_ImportFrom(self, node):
        self.bound.update(alias.asname or alias.name for alias in node.names)

    def visit_FunctionDef(self, node):
        self.bound.add(node.name)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node):
        self.bound.add(node.name)

    def visit_Lambda(self, node):
        pass


def arguments_match(call, target, target_owner, caller, caller_owner, bound_names):
    """Only recognize literal same-file names and same-class self/cls calls."""
    mode = binding(target, target_owner)
    if mode is None:
        return None, '装饰器可能改变签名，未核验'
    func = call.func
    if mode == 'function':
        if not isinstance(func, ast.Name) or func.id != target.name:
            return None, None
        local = {arg.arg for arg in caller.args.posonlyargs + caller.args.args + caller.args.kwonlyargs}
        local.update(arg.arg for arg in (caller.args.vararg, caller.args.kwarg) if arg)
        if target.name in bound_names | local:
            return None, '名称被局部绑定遮蔽，未核验'
        bound = False
    else:
        if not isinstance(func, ast.Attribute) or func.attr != target.name or not isinstance(func.value, ast.Name):
            return None, None
        receiver = func.value.id
        if receiver not in ('self', 'cls') or caller_owner != target_owner:
            return None, '动态接收者或继承绑定未核验'
        caller_mode = binding(caller, caller_owner)
        args = caller.args.posonlyargs + caller.args.args
        if caller_mode not in ('instance', 'class') or not args or args[0].arg != receiver or receiver in bound_names:
            return None, '接收者未确认，未核验'
        bound = mode == 'class' or (mode == 'instance' and caller_mode == 'instance')
    if any(isinstance(arg, ast.Starred) for arg in call.args) or any(key.arg is None for key in call.keywords):
        return None, '动态 *args / **kwargs，未核验'
    names = [key.arg for key in call.keywords]
    if len(set(names)) != len(names):
        return '重复命名参数', None
    contract = signature(target)
    if bound:
        params = list(contract.parameters.values())
        if not params or params[0].kind not in (inspect.Parameter.POSITIONAL_ONLY, inspect.Parameter.POSITIONAL_OR_KEYWORD):
            return None, '方法接收者声明异常，未核验'
        contract = contract.replace(parameters=params[1:])
    try:
        contract.bind(*[_VALUE for _ in call.args], **{key: _VALUE for key in names})
    except TypeError as error:
        return str(error), None
    return '', None
