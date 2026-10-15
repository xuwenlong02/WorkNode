# -*- coding: utf-8 -*-
"""符号级调用/继承图 —— 把「代码图谱」从文件/AST 节点深化到符号（函数/方法/类）级。

与 graph.py 的关系（勿回退）：
- graph.py 建「文件级导入图 + 懒 AST 结构树」（树状、可逐层展开），回答「项目里有哪些模块/文件/语法结构」。
- 本模块补的是**符号级 CALLS + INHERIT** 边——每个类/函数节点可展开 callers/callees/implementors，
  影响面从「改了哪些文件」落到「改了哪个函数、被哪些函数调用、继承自哪个父类」，
  对齐自知之明.md 的核心概念「改这个函数影响谁」。

设计约束（对抗式评审后定稿，勿回退）：
1. **符号键绝不用裸名**：key = ``_canon(rel) + '::' + scope_chain + '::' + name``，
   scope_chain 是所属类/类型链（方法带上外层类，自由函数为模块）。裸 ``file#name`` 会碰撞
   ``class A.size`` 与 ``class B.size``、模块级 ``foo`` 与方法 ``foo``。
2. **一个 (file, qualified) 一个符号，多定义点**：重载/重定义记 ``sites`` 列表，不合并成错误符号。
3. **未知一律 resolved=False**：跨文件、动态接收者、别名追不全→标未解析桶，绝不伪造边。
4. **纯 Python、零 Qt / WebEngine / AI 调用**；缺 grammar/解析失败→该文件零符号（文件仍展示）。

单一入口：``build_symbol_graph(project_dir, file_ast_cache=None) -> SymbolGraph``。
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, asdict
from typing import Iterator, Optional

from .graph import _canon, _get_parser, _iter_source_files, _rel_posix  # noqa: F401 复用同一解析/扫描

# 语言 → 处理分支。缺 grammar 的扩展名（.dart/.astro 等）返回 None → 文件零符号，不崩。
_LANG_BY_EXT: dict[str, str] = {
    ".py": "python",
    ".ts": "typescript", ".mts": "typescript", ".cts": "typescript",
    ".tsx": "tsx", ".etsx": "tsx", ".arkts": "tsx",
    ".js": "javascript", ".jsx": "javascript", ".mjs": "javascript", ".cjs": "javascript",
    ".java": "java",
    ".go": "go",
    ".c": "c", ".h": "c",
    ".cpp": "cpp", ".cc": "cpp", ".cxx": "cpp", ".hpp": "cpp", ".hh": "cpp", ".hxx": "cpp",
}

# 语言族归类（用于展示与分辨率分组）。
_LANG_FAMILY = {
    "python": "python",
    "typescript": "js", "tsx": "js", "javascript": "js",
    "java": "java", "go": "go", "c": "cpp", "cpp": "cpp",
}

# tree-sitter 解析不了时不该崩的豁免：内置名（不当作符号、不产生伪调用边）。
_PY_BUILTINS = {
    "print", "len", "range", "str", "int", "float", "bool", "list", "dict", "tuple", "set",
    "super", "min", "max", "sum", "abs", "enumerate", "zip", "map", "filter", "sorted",
    "isinstance", "issubclass", "hasattr", "getattr", "setattr", "repr", "type", "id",
    "open", "format", "round", "any", "all", "next", "iter", "vars", "dir", "staticmethod",
    "classmethod", "property", "Exception", "ValueError", "TypeError", "KeyError", "RuntimeError",
}
_JS_BUILTINS = {
    "console", "window", "document", "setTimeout", "setInterval", "Promise", "JSON", "Math",
    "Object", "Array", "String", "Number", "Boolean", "Date", "parseInt", "parseFloat",
    "require", "module", "exports", "fetch", "then", "catch", "finally", "log", "error",
}
_GO_BUILTINS = {
    "len", "cap", "append", "copy", "delete", "make", "new", "panic", "println", "print",
    "printf", "sprintf", "panic", "recover", "close", "complex", "real", "imag", "string",
}
_JAVA_BUILTINS = {
    "System", "String", "Integer", "Long", "Double", "Float", "Boolean", "Object", "Math",
    "List", "Map", "Set", "ArrayList", "HashMap", "HashSet", "Runnable", "Thread",
}
_CPP_BUILTINS = {
    "std", "cout", "cin", "endl", "string", "vector", "map", "set", "printf", "malloc",
    "free", "sizeof", "new", "delete", "operator", "std::string", "std::vector",
}


# ———————————————————————————————— 数据模型 ————————————————————————————————
@dataclass
class SymbolInfo:
    """一个符号（函数/方法/类/构造函数/类型）。

    ``key`` 唯一标识 (file, scope_chain, name)；``sites`` 是该限定名下的全部定义点
    （重载/重定义/头-源分离），每站点带位置。leaf/dialog 用 ``(file_rel, line, col)`` 定位到站点。
    """
    key: str
    name: str
    kind: str          # function/method/constructor/class/interface/enum/struct/field/lambda/type
    file: str          # _canon(rel) —— 与 build_import_graph 同一键
    rel: str           # 项目相对 posix 路径
    line: int
    col: int
    end_line: int
    end_col: int
    scope_chain: str   # 所属类/类型链（点连接；自由函数为 ''）
    sites: list[tuple[int, int]] = field(default_factory=list)  # (line, col) 定义点
    params: list[str] = field(default_factory=list)
    returns: str = ""
    doc: str = ""
    static: bool = False
    signature: str = ""
    metadata_truncated: list[str] = field(default_factory=list)
    declarations: list[dict] = field(default_factory=list)

    @property
    def qualified(self) -> str:
        return (self.scope_chain + "." + self.name) if self.scope_chain else self.name

    def shown(self) -> str:
        """展示名（UI 第二列/列表）：带 scope 的限定名。"""
        return self.qualified


@dataclass
class CallEdge:
    """一条调用边：caller 符号 → callee 符号/名称。

    ``resolved=True`` 时 callee_key 指向真实符号；否则 ``resolved=False``，
    只有 ``callee_name``（供未解析桶分组），**绝不伪造** callee_key。
    """
    caller_key: str
    caller_name: str
    callee_key: str            # resolved 时有效
    callee_name: str
    resolved: bool
    line: int
    col: int
    kind: str = "call"        # call/method/static/new/attr
    file: str = ""            # 调用发生在哪个文件（_canon(rel)）


@dataclass
class InheritEdge:
    """一条继承/实现边：child 类型（类）→ parent 类型/名称。

    ``resolved`` 由「parent 是否映射到已扫描的类符号」决定；链上只存名称即可展示。
    """
    child_key: str
    child_name: str
    parent_name: str
    kind: str                  # extends/implements/embedded/interface
    resolved: bool
    line: int
    col: int
    file: str                  # child 所在文件（_canon(rel)）


class SymbolGraph:
    """符号级调用/继承图 + 查询 API。

    - ``symbols``: ``{key: SymbolInfo}``
    - ``calls`` / ``inherits``: 原始边列表
    - ``call_index``: ``{callee_key: [CallEdge]}`` 反向索引（callers_of）
    - ``callee_index``: ``{caller_key: [CallEdge]}``（callees_of）
    - ``impl_index``: ``{parent_key: [child_key]}``（implementors_of，经 import 可能未解析）
    - ``unresolved_calls``: ``{callee_name: [(file, line, col, caller_key)]}`` 未解析桶
    """
    def __init__(self) -> None:
        self.symbols: dict[str, SymbolInfo] = {}
        self.calls: list[CallEdge] = []
        self.inherits: list[InheritEdge] = []
        self.call_index: dict[str, list[CallEdge]] = {}
        self.callee_index: dict[str, list[CallEdge]] = {}
        self.impl_index: dict[str, list[str]] = {}
        self.unresolved_calls: dict[str, list[tuple[str, int, int, str]]] = {}
        self.truncated: bool = False
        self._max_nodes = 20_000
        self._max_edges = 50_000

    # —— 构建 ——
    def add_symbol(self, s: SymbolInfo) -> SymbolInfo:
        """按 (file,scope,name) 合并：同限定名多个定义点并入同一符号（重载/重定义/头-源）。"""
        if s.key not in self.symbols:
            self.symbols[s.key] = s
            return s
        existing = self.symbols[s.key]
        if (s.line, s.col) not in existing.sites:
            existing.sites.append((s.line, s.col))
        if s.params and not existing.params:
            existing.params = s.params
        if s.returns and not existing.returns:
            existing.returns = s.returns
        if s.doc and not existing.doc:
            existing.doc = s.doc
        from .symbol_metadata import MAX_DECLARATIONS
        for declaration in s.declarations:
            if declaration in existing.declarations:
                continue
            if len(existing.declarations) < MAX_DECLARATIONS:
                existing.declarations.append(declaration)
            elif 'declarations' not in existing.metadata_truncated:
                existing.metadata_truncated.append('declarations')
        return existing

    def add_call(self, e: CallEdge) -> None:
        if len(self.calls) >= self._max_edges:
            self.truncated = True
            return
        self.calls.append(e)
        self.callee_index.setdefault(e.caller_key, []).append(e)
        if e.resolved:
            self.call_index.setdefault(e.callee_key, []).append(e)
        else:
            self.unresolved_calls.setdefault(e.callee_name, []).append(
                (e.file, e.line, e.col, e.caller_key))

    def add_inherit(self, e: InheritEdge) -> None:
        self.inherits.append(e)
        arr = self.impl_index.setdefault(e.parent_name, [])
        if e.child_key and e.child_key not in arr:
            arr.append(e.child_key)

    # —— 查询 ——
    def callers_of(self, key: str) -> list[CallEdge]:
        return list(self.call_index.get(key, []))

    def callees_of(self, key: str) -> list[CallEdge]:
        return list(self.callee_index.get(key, []))

    def implementors_of(self, parent_name: str) -> list[SymbolInfo]:
        """实现/继承 child 的符号（按父类名匹配，含未解析名的桶）。"""
        out = []
        for k in self.impl_index.get(parent_name, []):
            if k in self.symbols:
                out.append(self.symbols[k])
        return out

    def symbol_at(self, rel: str, line: int, col: int) -> Optional[SymbolInfo]:
        """按 (rel, line, col) 定位符号站点。用于把 AST 叶子挂到符号。"""
        canon = _canon(rel)
        best: Optional[SymbolInfo] = None
        for s in self.symbols.values():
            if s.file != canon:
                continue
            for (sl, sc) in s.sites:
                if sl == line and sc == col:
                    return s
            # 落点在该符号定义区间内也算（宽松兜底），取最近者
            if s.line <= line <= s.end_line and s.col <= col <= s.end_col:
                if best is None or (abs(s.line - line) < abs(best.line - line)):
                    best = s
        return best

    def to_dict(self) -> dict:
        """可序列化摘要（供对话框/调试；不深拷贝 SymbolGraph 本体）。"""
        syms = [asdict(s) for s in self.symbols.values()]
        calls = [asdict(c) for c in self.calls]
        inherits = [asdict(e) for e in self.inherits]
        return {
            "symbols": syms,
            "calls": calls,
            "inherits": inherits,
            "unresolved_call_names": sorted(self.unresolved_calls.keys()),
            "truncated": self.truncated,
        }


# ———————————————————————————————— 工具 ————————————————————————————————
def _nd_text(node) -> str:
    try:
        return node.text.decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return ""


def _nd_type(node) -> str:
    return getattr(node, "type", None) or ""


def _named_children(node) -> list:
    try:
        return [c for c in (getattr(node, "children", None) or []) if getattr(c, "is_named", True)]
    except Exception:  # noqa: BLE001
        return []


def _child_of_type(node, t: str):
    for ch in _named_children(node):
        if _nd_type(ch) == t:
            return ch
    return None


def _start_pt(node) -> tuple[int, int]:
    sp = getattr(node, "start_point", None) or (0, 0)
    return int(sp[0]) + 1, int(sp[1]) + 1


def _end_pt(node) -> tuple[int, int]:
    ep = getattr(node, "end_point", None) or (0, 0)
    return int(ep[0]) + 1, int(ep[1]) + 1


def _field_child(node, field: str):
    """child_by_field_name，失败回退到按名称文本找命名子节点。"""
    try:
        ch = node.child_by_field_name(field)
        if ch is not None:
            return ch
    except Exception:  # noqa: BLE001
        pass
    return None


def _name_text(node) -> str:
    """取一个定义节点的「名称」文本。

    同名方法/函数/类的名字子节点是 identifier/field_identifier/property_identifier（后两者是
    Go 方法名 / JS 成员名），**必须在 type_identifier 之前**——否则 Go 方法会误把返回类型
    ``int`` 当方法名（``(v T) Val() int`` → 名应为 Val）。type_identifier 只作为类/接口/类型名兜底。
    """
    for ch in _named_children(node):
        if _nd_type(ch) in ("name", "identifier", "variable_name", "property_identifier",
                            "field_identifier"):
            txt = _nd_text(ch).strip()
            if txt:
                return txt
    # declarator 里再探一层（如 function_declarator -> identifier）
    decl = _child_of_type(node, "function_declarator")
    if decl is not None:
        txt = _name_text(decl)
        if txt:
            return txt
    # 晚退回 type_identifier（类/接口/Go type_spec/枚举等）
    for ch in _named_children(node):
        if _nd_type(ch) == "type_identifier":
            txt = _nd_text(ch).strip()
            if txt:
                return txt
    return ""


# ———————————————————————————————— 定义识别（DEFS） ————————————————————————————————
# 每种语言返回「潜在定义」列表：每项 dict{name, kind, node, owner_scope}。
# owner_scope 是语法上把该定义归属到的类/类型链（pop 栈在 walk 里推进）。


def _py_defs(node, in_class: str) -> list[dict]:
    t = _nd_type(node)
    out: list[dict] = []
    if t == "decorated_definition":
        # 递归到内层真正的 function/class 定义（装饰器是加载期应用，不是定义本身）
        for ch in _named_children(node):
            out.extend(_py_defs(ch, in_class))
        return out
    if t in ("function_definition", "class_definition"):
        name = _name_text(node)
        if not name:
            return []
        if t == "class_definition":
            kind = "class"
        else:
            kind = "method" if in_class else "function"
        out.append({"name": name, "kind": kind, "node": node, "owner": in_class,
                    "is_class": t == "class_definition"})
    return out


def _js_defs(node, in_class: str) -> list[dict]:
    t = _nd_type(node)
    out: list[dict] = []
    if t == "class_declaration":
        name = _name_text(node)
        if name:
            out.append({"name": name, "kind": "class", "node": node, "owner": in_class,
                        "is_class": True})
        return out
    if t == "function_declaration":
        name = _name_text(node)
        if name:
            out.append({"name": name, "kind": "method" if in_class else "function",
                        "node": node, "owner": in_class})
        return out
    if t == "method_definition":
        name = _name_text(node)
        if not name or name == "constructor":
            return []
        kind = "method"
        return [{"name": name, "kind": kind, "node": node, "owner": in_class}]
    if t == "public_field_definition":
        # 类字段，value 是箭头/函数表达式 → 当可调用符号（React handler）
        name = _name_text(node)
        if not name:
            return []
        value = _field_child(node, "value") or _child_of_type(node, "arrow_function") \
            or _child_of_type(node, "function_expression")
        if value is not None and _nd_type(value) in ("arrow_function", "function_expression"):
            return [{"name": name, "kind": "field", "node": node, "owner": in_class}]
        return []
    if t == "variable_declarator":
        name = _name_text(node)
        if not name:
            return []
        value = _field_child(node, "value") or _child_of_type(node, "arrow_function") \
            or _child_of_type(node, "function_expression")
        if value is not None and _nd_type(value) in ("arrow_function", "function_expression"):
            return [{"name": name, "kind": "function", "node": node, "owner": in_class}]
        return []
    return out


def _java_defs(node, in_type: str) -> list[dict]:
    t = _nd_type(node)
    out: list[dict] = []
    if t in ("class_declaration", "interface_declaration", "enum_declaration",
             "record_declaration", "annotation_type_declaration"):
        name = _name_text(node)
        if name:
            kind = {"class_declaration": "class", "interface_declaration": "interface",
                    "enum_declaration": "enum", "record_declaration": "record",
                    "annotation_type_declaration": "annotation"}[t]
            out.append({"name": name, "kind": kind, "node": node, "owner": in_type,
                        "is_class": True})
        return out
    if t == "method_declaration":
        name = _name_text(node)
        if name:
            out.append({"name": name, "kind": "method", "node": node, "owner": in_type})
        return out
    if t == "constructor_declaration":
        name = _name_text(node)
        if name:
            out.append({"name": name, "kind": "constructor", "node": node, "owner": in_type})
        return out
    return out


def _go_defs(node, in_type: str) -> list[dict]:
    t = _nd_type(node)
    out: list[dict] = []
    if t == "function_declaration":
        name = _name_text(node)
        if name and name != "_":
            out.append({"name": name, "kind": "function", "node": node, "owner": in_type})
        return out
    if t == "method_declaration":
        name = _name_text(node)
        # 接收者 owner 取第一个 parameter_list 里的 parameter_declaration 的 type_identifier
        # （剥 pointer/generic/qualified）；'receiver' 字段在 tree-sitter-go 里并不存在。
        owner = in_type
        for ch in _named_children(node):
            if _nd_type(ch) == "parameter_list":
                owner = _go_receiver_type(ch) or in_type
                break
        if name and name != "_":
            out.append({"name": name, "kind": "method", "node": node, "owner": owner})
        return out
    if t == "type_spec":
        name = _name_text(node)
        if name and name != "_":
            out.append({"name": name, "kind": "type", "node": node, "owner": in_type})
        return out
    return out


def _go_receiver_type(recv) -> str:
    """从 method 的 receiver 参数里取基础类型名（值/指针/泛型/限定接收者）。"""
    for param in _named_children(recv):
        if _nd_type(param) != "parameter_declaration":
            continue
        ptype = _field_child(param, "type") or _child_of_type(param, "type_identifier")
        if ptype is None:
            continue
        return _go_unwrap_type(ptype)
    return ""


def _go_unwrap_type(t) -> str:
    """剥 pointer_type / generic_type / qualified_type，返回最内层 type_identifier 文本。"""
    tt = _nd_type(t)
    if tt in ("pointer_type", "generic_type", "qualified_type", "parenthesized_expression",
              "type_instantiation_expression"):
        for ch in _named_children(t):
            name = _go_unwrap_type(ch)
            if name:
                return name
        return ""
    if tt == "type_identifier":
        return _nd_text(t).strip()
    return _nd_text(t).strip()


def _cpp_defs(node, in_type: str) -> list[dict]:
    t = _nd_type(node)
    out: list[dict] = []
    if t in ("class_specifier", "struct_specifier"):
        name = _name_text(node)
        if name:
            out.append({"name": name, "kind": "class", "node": node, "owner": in_type,
                        "is_class": True})
        return out
    if t == "function_definition":
        d = _cpp_declarator_name(node)
        if d:
            out.append({"name": d["name"], "kind": d["kind"], "node": node, "owner": d["owner"]})
        return out
    if t == "field_declaration":
        d = _cpp_declarator_name(node)
        if d and d["kind"] == "method":
            out.append(d)
        return out
    if t == "declaration":
        d = _cpp_declarator_name(node)
        if d and d["kind"] == "method":
            out.append(d)
        return out
    return out


def _cpp_declarator_name(node) -> dict | None:
    """C/C++ 函数声明名：identifier(自由) / field_identifier(成员) / qualified_identifier(::Foo::greet) / destructor / operator。"""
    # 找 function_declarator
    decl = _child_of_type(node, "function_declarator")
    if decl is None:
        from .symbol_metadata import _declarator
        candidate = _declarator(node)
        if _nd_type(candidate) == 'function_declarator':
            decl = candidate
    if decl is None:
        # field_declaration 里 declarator 可能直接是函数声明
        for ch in _named_children(node):
            if _nd_type(ch) in ("function_declarator", "qualified_identifier"):
                decl = ch
                break
    if decl is None:
        return None
    kid = _field_child(decl, "declarator") or _child_of_type(decl, "identifier") \
        or _child_of_type(decl, "field_identifier") or _child_of_type(decl, "qualified_identifier")
    if kid is None:
        return None
    kt = _nd_type(kid)
    if kt == "qualified_identifier":
        parts = _nd_text(kid).strip().split("::")
        if len(parts) >= 2:
            name = parts[-1]
            chain = "::".join(parts[:-1])
            return {"name": name, "kind": "method", "node": node, "owner": chain}
        return {"name": _nd_text(kid).strip(), "kind": "function", "node": node, "owner": ""}
    txt = _nd_text(kid).strip()
    if not txt:
        return None
    # 析构 ~Foo / 转换 operator bool / 运算符 operator[]
    if txt.startswith("~"):
        return {"name": txt.lstrip("~"), "kind": "destructor", "node": node, "owner": in_type_hint(node)}
    if txt.startswith("operator"):
        return {"name": txt, "kind": "operator", "node": node, "owner": in_type_hint(node)}
    # field_identifier 在 field_declaration_list 内 = 成员；否则按上下文
    if kt == "field_identifier":
        return {"name": txt, "kind": "method", "node": node, "owner": in_type_hint(node)}
    return {"name": txt, "kind": "function", "node": node, "owner": ""}


def in_type_hint(node) -> str:
    """向上找最近 class/struct/namespace 的 name 作为 owner（dummy，仅无上下文时兜底）。"""
    # 实际 owner 由 walk 栈传入；这里不递归父链，交给外层 owner。
    return ""


def _match_defs(lang: str, node, in_scope: str) -> list[dict]:
    """按语言分发定义识别。in_scope 是当前已归类的类型链（点连接）。"""
    if lang == "python":
        return _py_defs(node, in_scope)
    if lang in ("typescript", "tsx", "javascript"):
        return _js_defs(node, in_scope)
    if lang == "java":
        return _java_defs(node, in_scope)
    if lang == "go":
        return _go_defs(node, in_scope)
    if lang in ("c", "cpp"):
        return _cpp_defs(node, in_scope)
    return []


# ———————————————————————————————— 继承识别（INHERIT） ————————————————————————————————
def _py_bases(node) -> list[str]:
    """Python 继承基名：只取 leading base，剥 type args / dotted / keyword args。"""
    sup = _field_child(node, "superclasses") or _child_of_type(node, "argument_list")
    if sup is None:
        # 兜底：class_definition 下任一 argument_list
        sup = _child_of_type(node, "argument_list")
    if sup is None:
        return []
    bases: list[str] = []
    for ch in _named_children(sup):
        ct = _nd_type(ch)
        if ct in ("keyword_argument", "attribute", "identifier"):
            if ct == "keyword_argument":
                continue
            if ct == "attribute":
                # mod.Base → 取 Base；.Base → Base
                obj = _field_child(ch, "attribute") or _field_child(ch, "object")
                txt = _nd_text(obj).strip() if obj else ""
                bases.append(txt.strip().split(".")[-1] if txt else _nd_text(ch).strip().split(".")[-1])
            else:
                bases.append(_nd_text(ch).strip())
        elif ct == "subscript":
            # Generic[T] → Generic
            value = _field_child(ch, "value") or _child_of_type(ch, "identifier")
            if value is not None:
                bases.append(_nd_text(value).strip().split(".")[-1])
        elif ct == "dotted_name":
            bases.append(_nd_text(ch).strip().split(".")[-1])
    return bases


def _js_bases(node) -> list[dict]:
    """TS/JS 继承/实现：分支 by grammar（见评审 1.7）。"""
    heritage = _child_of_type(node, "class_heritage")
    if heritage is None:
        return []
    out: list[dict] = []
    for ch in _named_children(heritage):
        ct = _nd_type(ch)
        if ct in ("extends_clause", "implements_clause"):
            kind = "extends" if ct == "extends_clause" else "implements"
            # TS extends_clause 的基名在 value；implements_clause 在 name 或裸 type_identifier
            val = _field_child(ch, "value") or _field_child(ch, "name")
            if val is None:
                val = _child_of_type(ch, "type_identifier") or _child_of_type(ch, "identifier")
            if val is not None:
                out.append({"parent": _nd_text(val).strip().split(".")[-1], "kind": kind})
        elif ct in ("type_identifier", "identifier"):
            # JS：class_heritage 内 extends token 后第一个命名子节点就是基名
            out.append({"parent": _nd_text(ch).strip().split(".")[-1], "kind": "extends"})
        elif ct == "generic_type":
            val = _child_of_type(ch, "type_identifier") or _child_of_type(ch, "identifier")
            if val is not None:
                out.append({"parent": _nd_text(val).strip().split(".")[-1], "kind": "implements"})
    return out


def _java_bases(node) -> list[dict]:
    """Java 基类/接口：superclass + super_interfaces(type_list)，取限定名，不深入 type_arguments。

    ``super_interfaces`` 在 tree-sitter-java 里是一个**节点类型**而非 ``child_by_field_name``
    能取回的字段名，故按节点类型 ``_child_of_type`` 定位。
    """
    out: list[dict] = []
    sup = _field_child(node, "superclass")
    if sup is not None:
        out.append({"parent": _java_type_simple(sup), "kind": "extends"})
    sup_inter = _child_of_type(node, "super_interfaces") or _child_of_type(node, "type_list")
    if sup_inter is not None:
        # super_interfaces 包着 type_list
        tl = _child_of_type(sup_inter, "type_list") or sup_inter
        for ch in _named_children(tl):
            out.append({"parent": _java_type_simple(ch), "kind": "implements"})
    return out


def _java_type_simple(t) -> str:
    """Java 类型 → 限定名（保留 ``com.a.Base`` 完整路径，但剥 generic_type 的 type_arguments）。

    ``superclass``/``type_list``/``super_interfaces`` 节点包着 ``extends``/``implements``
    关键字或列表，需先降到内层真正的类型节点再取限定名。
    """
    tt = _nd_type(t)
    if tt in ("superclass", "type_list", "super_interfaces", "class_body"):
        kids = [c for c in _named_children(t) if _nd_type(c).endswith("identifier")
                or _nd_type(c) == "generic_type" or _nd_type(c) == "scoped_type_identifier"]
        if kids:
            return _java_type_simple(kids[0])
        for ch in _named_children(t):
            if _nd_type(ch) not in ("extends", "implements"):
                return _java_type_simple(ch)
        return ""
    if tt == "generic_type":
        name = _field_child(t, "name") or _child_of_type(t, "scoped_type_identifier") \
            or _child_of_type(t, "type_identifier")
        if name is not None:
            return _java_type_simple(name)  # 递归取 name（scoped/type_identifier），不深入 type_arguments
        return ""
    if tt in ("scoped_type_identifier", "type_identifier", "qualified_type", "annotated_type"):
        return _nd_text(t).strip()
    return _nd_text(t).strip()


def _go_bases(node) -> list[dict]:
    """Go 结构体嵌入 + 接口超类型。"""
    out: list[dict] = []
    # struct_type -> field_declaration_list -> field_declaration（未命名 = 嵌入）
    for st in [_child_of_type(node, "struct_type"), _child_of_type(node, "interface_type")] + \
              [c for c in _named_children(node) if _nd_type(c) in ("struct_type", "interface_type")]:
        if st is None:
            continue
        if _nd_type(st) == "struct_type":
            fdl = _child_of_type(st, "field_declaration_list")
            if fdl is None:
                continue
            for fd in _named_children(fdl):
                if _nd_type(fd) != "field_declaration":
                    continue
                # 未命名嵌入：无 name 字段，直接取类型
                name = _field_child(fd, "name")
                if name is not None:
                    continue
                tp = _field_child(fd, "type")
                if tp is not None:
                    b = _go_unwrap_type(tp)
                    if b:
                        out.append({"parent": b, "kind": "embedded"})
        else:  # interface_type
            for te in _named_children(st):
                # type_elem / embedded / method_spec 内的接口名
                for sub in _collect_interface_refs(te):
                    if sub:
                        out.append({"parent": sub, "kind": "interface"})
    # top-level type_declaration 里的 struct/interface 在 type_spec 分支，已在 _go_defs 处理为 type
    return out


def _collect_interface_refs(n) -> Iterator[str]:
    """界面类型里嵌入的接口名（跳过方法签名）。"""
    if n is None:
        return
    for ch in _named_children(n):
        ct = _nd_type(ch)
        if ct in ("type_identifier",):
            yield _nd_text(ch).strip()
        elif ct.startswith("type_"):
            yield _nd_text(ch).strip()
        else:
            for x in _collect_interface_refs(ch):
                yield x


def _cpp_bases(node) -> list[dict]:
    """C++ 基类：base_class_clause -> type_identifier / qualified_identifier。"""
    out: list[dict] = []
    bcc = _child_of_type(node, "base_class_clause")
    if bcc is None:
        # class_specifier 里可能嵌套 base_class_clause
        for ch in _named_children(node):
            if _nd_type(ch) == "base_class_clause":
                bcc = ch
                break
    if bcc is None:
        return []
    for ch in _named_children(bcc):
        ct = _nd_type(ch)
        if ct in ("type_identifier", "qualified_identifier", "template_type"):
            out.append({"parent": _nd_text(ch).strip().split("::")[-1], "kind": "extends"})
    return out


def _match_bases(lang: str, node) -> list[dict]:
    if lang == "python":
        return [{"parent": b, "kind": "extends", "node": node} for b in _py_bases(node)]
    if lang in ("typescript", "tsx", "javascript"):
        return _js_bases(node)
    if lang == "java":
        return _java_bases(node)
    if lang == "go":
        return _go_bases(node)
    if lang in ("c", "cpp"):
        return _cpp_bases(node)
    return []


# ———————————————————————————————— 调用识别（CALLS） ————————————————————————————————
def _py_call(node):
    """Python call -> (callee 表达式, 是属性链?)。跳过装饰器里的调用。"""
    fn = _field_child(node, "function")
    if fn is None:
        return None
    return fn


def _js_call(node):
    if _nd_type(node) != "call_expression":
        return None
    fn = _field_child(node, "function")
    if fn is None:
        # 兜底：第一个命名子节点（guard 匿名 .? token）
        for ch in _named_children(node):
            if _nd_type(ch) not in ("arguments",):
                fn = ch
                break
    return fn


def _java_call(node):
    # method_invocation -> object + name；object 可能是 this/identifier/field_access/链式
    obj = _field_child(node, "object")
    name = _field_child(node, "name")
    return obj, name


def _go_call(node):
    if _nd_type(node) != "call_expression":
        return None
    fn = _field_child(node, "function")
    if fn is None:
        for ch in _named_children(node):
            if allowed_go_call_child(_nd_type(ch)):
                fn = ch
                break
    return fn


def allowed_go_call_child(t: str) -> bool:
    return t in ("selector_expression", "identifier", "type_instantiation_expression",
                 "generic_type", "parenthesized_expression", "index_expression")


def _cpp_call(node):
    if _nd_type(node) != "call_expression":
        return None
    fn = _field_child(node, "function")
    if fn is None:
        for ch in _named_children(node):
            if _nd_type(ch) in ("identifier", "field_expression", "qualified_identifier"):
                fn = ch
                break
    return fn


# ———————————————————————————————— 主提取（逐文件） ————————————————————————————————
# ———————————————————————————————— 作用域/抽取（逐文件） ————————————————————————————————
class _Ctx:
    """一次语法遍历的上下文：类链 + 函数调用帧栈 + 函数局部名栈。

    - ``class_chain``：点连接的所属类/类型链（方法带外层类，自由函数为 ''）。
    - ``call_frames``：当前所在**函数/方法**的符号 key 栈（caller 定位用；类不是可调用帧）。
    - ``func_locals``：每个函数作用域的局部名集合栈（形参 + 赋值目标 + 嵌套 def/class 名），
      用于判「裸名是否被局部遮蔽」，从而避免把本地变量当模块级 def 引用。
    """
    __slots__ = ("class_chain", "call_frames", "func_locals")

    def __init__(self) -> None:
        self.class_chain = ""
        self.call_frames: list[str] = []
        self.func_locals: list[set[str]] = []

    def class_child(self, name: str) -> "_Ctx":
        c = _Ctx()
        c.class_chain = (self.class_chain + "." + name) if self.class_chain else name
        c.call_frames = self.call_frames
        c.func_locals = self.func_locals
        return c

    def call_push(self, key: str, locals_set: set[str]) -> "_Ctx":
        c = _Ctx()
        c.class_chain = self.class_chain
        c.call_frames = self.call_frames + [key]
        c.func_locals = self.func_locals + [locals_set]
        return c


def _mk_key(canon: str, scope: str, name: str) -> str:
    return f"{canon}::{scope}::{name}"


def _inner_of_decorated(node) -> bool:
    """本节点是否为 ``decorated_definition`` 的内层真实 def/class（避免重复注册/类链重复嵌套）。"""
    try:
        return getattr(node, "parent", None) is not None \
            and _nd_type(getattr(node, "parent")) == "decorated_definition"
    except Exception:  # noqa: BLE001
        return False


# ———— 函数局部名收集（仅 Python/JS 用，供「裸名遮蔽」判断） ————
def _collect_func_locals(def_node, lang: str) -> set[str]:
    """浅取一个函数内的局部名：形参 + 直接赋值目标 + 嵌套 def/class 名。

    足够判定「这个裸名是不是函数里的大小写局部变量」，避免误挂模块级 def。
    """
    out: set[str] = set()
    # 形参
    params = _child_of_type(def_node, "parameters") or _child_of_type(def_node, "formal_parameters")
    if params is not None:
        for p in _named_children(params):
            pn = _field_child(p, "name") or _field_child(p, "pattern") or p
            txt = _nd_text(pn).strip()
            if txt:
                out.update(x for x in _id_splits(txt))
    # 赋值目标（简单 identifier 左侧）+ 嵌套 def/class
    stack: list = [def_node]
    while stack:
        n = stack.pop()
        if n is None:
            continue
        t = _nd_type(n)
        if t in ("assignment", "augmented_assignment"):
            left = _field_child(n, "left")
            if left is not None:
                for x in _local_names(left):
                    out.add(x)
        if t in ("function_definition", "class_definition", "function_declaration",
                 "lexical_declaration", "variable_declarator"):
            nm = _name_text(n)
            if nm:
                out.add(nm.split(".")[0])
        stack.extend(_named_children(n))
    return out


def _local_names(node) -> list[str]:
    """取赋值左侧的裸标识符（不深入属性/下标）。"""
    t = _nd_type(node)
    if t == "identifier":
        return [_nd_text(node).strip()]
    if t in ("tuple", "list", "pattern_list", "assignment_pattern", "object_pattern",
             "array_pattern", "tuple_pattern"):
        out: list[str] = []
        for ch in _named_children(node):
            out.extend(_local_names(ch))
        return out
    if t in ("attribute", "dot_left_expression", "member_expression"):
        return []
    return []


def _id_splits(text: str) -> list[str]:
    import re
    return [x for x in re.split(r"[\s,:\[\]\(\)=]", text) if x and x[0].isalpha()]


def _resolve_bare_name(name: str, class_chain: str, func_locals: list[set[str]],
                       file_syms: dict[str, list[SymbolInfo]],
                       graph: Optional[SymbolGraph] = None) -> Optional[SymbolInfo]:
    """裸名解析：先在函数局部作用域看是否被遮蔽（是→不可解析），再查文件符号表。

    只挂 scope_chain 恰好等于当前类链的模块/类级 def；拿不准一律返回 None（不伪造）。
    类内裸方法调用还会沿「同文件已解析的 INHERIT 边」追到父类同名方法（Java/JS 常见）。
    """
    for local_set in func_locals:
        if name in local_set:
            return None
    for s in file_syms.get(name, []):
        if s.scope_chain == class_chain:
            return s
    if graph is not None and class_chain:
        cur = class_chain.split(".")[-1]
        for e in graph.inherits:
            if e.child_name == cur and e.resolved:
                pn = e.parent_name
                for s in file_syms.get(name, []):
                    if s.scope_chain == pn or s.scope_chain.endswith("." + pn):
                        return s
    return None


def _resolve_self_attr(attr_name: str, class_chain: str, file_syms: dict[str, list[SymbolInfo]],
                       graph: SymbolGraph) -> Optional[SymbolInfo]:
    """self.x / cls.x / this.x / super().x —— 在当前类（及同文件继承父类）里找方法。

    只沿**已记录且 resolved 的 INHERIT 边**追父类（同文件）；跨文件父类不伪造。
    """
    for s in file_syms.get(attr_name, []):
        if s.scope_chain == class_chain:
            return s
    cur_cls = class_chain.split(".")[-1] if class_chain else ""
    parent_names: set[str] = set()
    for e in graph.inherits:
        if e.child_name == cur_cls:
            parent_names.add(e.parent_name)
    for pn in parent_names:
        for s in file_syms.get(attr_name, []):
            if s.scope_chain == pn or s.scope_chain.endswith("." + pn):
                return s
    return None


def _lookup_cross_symbol(attr_name: str, target_canon: str) -> Optional[SymbolInfo]:
    """跨文件符号查找。当前为保守策略：只在已扫入 ``self.symbols`` 且 file 匹配时解析。

    拿不准一律返回 None（不伪造跨文件调用边）——正如图识图节「解析不到就标 low 别硬猜」。
    注：需在本文件符号全扫描之后调用，否则跨文件前向引用解析不到。
    """
    # 目前不实现真正的跨文件索引（SymbolGraph 已含全部文件符号）；调用方在扫完所有文件后
    # 可重建跨文件索引。这里保留接口，保守返回 None，避免给出错误边。
    return None


# ———————————————————————————————— 定义收集（两次遍历的第一遍） ————————————————————————————————
def _iter_file_defs(lang: str, tree, ctx: _Ctx, file_syms: dict[str, list[SymbolInfo]],
                    graph: SymbolGraph, rel: str, canon: str) -> None:
    """第一遍：收集全部 DEF（含类链、函数局部名），供第二遍调用解析用。"""
    root = tree.root_node
    from .symbol_metadata import declaration_metadata
    source = b' ' * root.start_byte + root.text

    def _walk(node, c: _Ctx):
        if node is None:
            return
        t = _nd_type(node)
        defs = _match_defs(lang, node, c.class_chain)
        if _inner_of_decorated(node):
            defs = []   # 内层真实 def 已由 decorated_definition 注册，勿重复
        child_ctx = c
        for d in defs:
            name = d["name"]
            if not name or name == "_":
                continue
            line, col = _start_pt(d["node"])
            eline, ecol = _end_pt(d["node"])
            metadata = declaration_metadata(d['node'], source, lang, d['kind'])
            si = SymbolInfo(
                key=_mk_key(canon, d["owner"], name), name=name, kind=d["kind"],
                file=canon, rel=rel, line=line, col=col, end_line=eline, end_col=ecol,
                scope_chain=d["owner"], sites=[(line, col)],
                **metadata,
                declarations=[dict(line=line, end_line=eline, **metadata)],
            )
            graph.add_symbol(si)
            file_syms.setdefault(name, [])
            if not any(s.scope_chain == d["owner"] for s in file_syms[name]):
                file_syms[name].append(si)
            if d.get("is_class"):
                child_ctx = child_ctx.class_child(name)
        for ch in _named_children(node):
            _walk(ch, child_ctx)

    _walk(root, ctx)


# ———————————————————————————————— 边抽取（第二遍） ————————————————————————————————
_CALLABLE_KINDS = {"function", "method", "constructor", "field", "lambda", "operator", "destructor"}


def _extract_edges(lang: str, tree, ctx: _Ctx, graph: SymbolGraph,
                   file_syms: dict[str, list[SymbolInfo]], rel: str, canon: str,
                   import_alias: dict[str, str]) -> None:
    root = tree.root_node

    def _walk(node, c: _Ctx):
        if node is None:
            return
        t = _nd_type(node)
        if t == "decorator":   # 装饰器是加载期调用，非程序调用（见评审 1.3），整段跳过不产生调用边
            return
        grand = c
        # 1) 本节点若是可调用定义 → 压函数帧 + 记录其局部名（供裸名遮蔽）
        pushed_key = None
        for d in _match_defs(lang, node, c.class_chain):
            if _inner_of_decorated(node):
                break   # 内层 def 已由 decorated_definition 注册，勿重复压帧/嵌套类链
            if d["kind"] in _CALLABLE_KINDS:
                key = _mk_key(canon, d["owner"], d["name"])
                locals_set = _collect_func_locals(d["node"], lang)
                grand = c.call_push(key, locals_set)
                pushed_key = key
                break
            if d.get("is_class"):
                grand = grand.class_child(d["name"])
        # 2) 调用边（caller = 最内层函数帧，否则模块桶）
        _extract_call(lang, node, grand, graph, file_syms, import_alias, canon, rel)
        # 3) 继承边（child = 当前类链 + 本类名）
        if t in _class_typed_nodes(lang):
            child_name = _name_text(node)
            child_scope = c.class_chain
            if child_name and not child_scope.endswith(child_name):
                child_scope = (child_scope + "." + child_name) if child_scope else child_name
            child_key = _mk_key(canon, c.class_chain, child_name)
            line, col = _start_pt(node)
            for b in _match_bases(lang, node):
                resolved = _base_resolved(b["parent"], canon, file_syms, graph)
                graph.add_inherit(InheritEdge(
                    child_key=child_key, child_name=child_name, parent_name=b["parent"],
                    kind=b["kind"], resolved=resolved, line=line, col=col, file=canon))
        # 4) 递归
        for ch in _named_children(node):
            _walk(ch, grand)

    _walk(root, ctx)


def _class_typed_nodes(lang: str) -> set:
    if lang == "python":
        return {"class_definition"}
    if lang in ("typescript", "tsx", "javascript"):
        return {"class_declaration", "class"}
    if lang == "java":
        return {"class_declaration", "interface_declaration", "enum_declaration",
                "record_declaration", "annotation_type_declaration"}
    if lang == "go":
        return {"type_declaration", "type_spec"}
    if lang in ("c", "cpp"):
        return {"class_specifier", "struct_specifier"}
    return set()


def _base_resolved(parent: str, canon: str, file_syms: dict[str, list[SymbolInfo]],
                   graph: SymbolGraph) -> bool:
    """父类名是否映射到同文件已扫描的类符号（跨文件一律标未解析，不伪造）。"""
    for s in file_syms.get(parent, []):
        if s.kind in ("class", "interface", "enum", "record", "annotation", "struct", "type"):
            return True
    return False


# ———————————————————————————————— 调用边发射 ————————————————————————————————
def _caller_of(c: _Ctx, canon: str) -> tuple[str, str]:
    """当前函数帧 → (caller 符号 key, caller 展示名)。无帧则模块桶。"""
    if c.call_frames:
        return c.call_frames[-1], (c.call_frames[-1].split("::")[-1] if c.call_frames[-1] else "")
    return f"{canon}::module", ""


def _emit_call_edge(caller_key: str, caller_name: str, graph: SymbolGraph, canon: str,
                    rel: str, pos: tuple[int, int], callee_name: str, *, kind: str = "call",
                    callee_key: str = "") -> None:
    line, col = pos
    e = CallEdge(caller_key=caller_key, caller_name=caller_name,
                 callee_key=callee_key, callee_name=callee_name,
                 resolved=bool(callee_key), line=line, col=col, kind=kind, file=canon)
    graph.add_call(e)


def _extract_call(lang: str, node, c: _Ctx, graph: SymbolGraph,
                  file_syms: dict[str, list[SymbolInfo]], import_alias: dict[str, str],
                  canon: str, rel: str) -> None:
    """识别一个 call 节点并发射调用边。按语言分支。"""
    if lang == "python":
        if _nd_type(node) != "call":
            return
        _py_call_edge(_py_call(node), node, c, graph, file_syms, import_alias, canon, rel)
        return
    if lang in ("typescript", "tsx", "javascript"):
        if _nd_type(node) != "call_expression":
            return
        _js_call_edge(_js_call(node), node, c, graph, file_syms, import_alias, canon, rel)
        return
    if lang == "java":
        if _nd_type(node) == "method_invocation":
            _java_call_edge(node, c, graph, file_syms, import_alias, canon, rel)
        elif _nd_type(node) == "object_creation_expression":
            t = _name_text(node)
            if t and t not in _JAVA_BUILTINS:
                ck, cn = _caller_of(c, canon)
                _emit_call_edge(ck, cn, graph, canon, rel, _start_pt(node), t, kind="new")
        return
    if lang == "go":
        if _nd_type(node) != "call_expression":
            return
        _go_call_edge(_go_call(node), node, c, graph, file_syms, import_alias, canon, rel)
        return
    if lang in ("c", "cpp"):
        if _nd_type(node) != "call_expression":
            return
        _cpp_call_edge(_cpp_call(node), node, c, graph, file_syms, import_alias, canon, rel)


def _py_call_edge(fn, node, c: _Ctx, graph: SymbolGraph,
                  file_syms: dict[str, list[SymbolInfo]], import_alias: dict[str, str],
                  canon: str, rel: str) -> None:
    if fn is None:
        return
    ck, cn = _caller_of(c, canon)
    pos = _start_pt(node)
    ft = _nd_type(fn)
    if ft == "identifier":
        name = _nd_text(fn).strip()
        if not name or name in _PY_BUILTINS:
            return
        target = _resolve_bare_name(name, c.class_chain, c.func_locals, file_syms, graph)
        if target is not None:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                            kind="call", callee_key=target.key)
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name, kind="call")
        return
    if ft == "attribute":
        attr = _field_child(fn, "attribute") or _field_child(fn, "attribute_identifier") \
            or _field_child(fn, "property_identifier")
        attr_name = _nd_text(attr).strip() if attr is not None else ""
        obj = _field_child(fn, "object")
        obj0 = _nd_text(obj).strip().split(".")[0] if obj is not None else ""
        if not attr_name:
            return
        if obj0 in ("self", "cls"):
            target = _resolve_self_attr(attr_name, c.class_chain, file_syms, graph)
            if target is not None:
                _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                                kind="method", callee_key=target.key)
            else:
                _emit_call_edge(ck, cn, graph, canon, rel, pos, attr_name, kind="method")
            return
        if obj0 in _PY_BUILTINS:
            return
        if obj0:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, attr_name, kind="attr")
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, attr_name, kind="attr")


def _js_call_edge(fn, node, c: _Ctx, graph: SymbolGraph,
                  file_syms: dict[str, list[SymbolInfo]], import_alias: dict[str, str],
                  canon: str, rel: str) -> None:
    if fn is None:
        return
    ck, cn = _caller_of(c, canon)
    pos = _start_pt(node)
    ft = _nd_type(fn)
    if ft in ("identifier", "property_identifier"):
        name = _nd_text(fn).strip()
        if not name or name in _JS_BUILTINS:
            return
        target = _resolve_bare_name(name, c.class_chain, c.func_locals, file_syms, graph)
        if target is not None:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                            kind="call", callee_key=target.key)
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name, kind="call")
        return
    if ft == "member_expression":
        prop = _field_child(fn, "property")
        prop_name = _nd_text(prop).strip() if prop is not None else ""
        obj = _field_child(fn, "object")
        obj0 = _nd_text(obj).strip().split(".")[0] if obj is not None else ""
        if not prop_name:
            return
        if obj0 in ("this", "self", "that"):
            target = _resolve_self_attr(prop_name, c.class_chain, file_syms, graph)
            if target is not None:
                _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                                kind="method", callee_key=target.key)
            else:
                _emit_call_edge(ck, cn, graph, canon, rel, pos, prop_name, kind="method")
            return
        if obj0:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, prop_name, kind="attr")
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, prop_name, kind="attr")


def _java_call_edge(node, c: _Ctx, graph: SymbolGraph,
                    file_syms: dict[str, list[SymbolInfo]], import_alias: dict[str, str],
                    canon: str, rel: str) -> None:
    ck, cn = _caller_of(c, canon)
    pos = _start_pt(node)
    obj = _field_child(node, "object")
    name = _field_child(node, "name")
    name_t = _nd_text(name).strip() if name is not None else ""
    if not name_t or name_t in _JAVA_BUILTINS:
        return
    obj0 = _nd_text(obj).strip().split(".")[0] if obj is not None else ""
    if obj0 in ("this", "super"):
        target = _resolve_self_attr(name_t, c.class_chain, file_syms, graph)
        if target is not None:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                            kind="method", callee_key=target.key)
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name_t, kind="method")
        return
    if obj is None:
        target = _resolve_bare_name(name_t, c.class_chain, c.func_locals, file_syms, graph)
        if target is not None:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                            kind="call", callee_key=target.key)
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name_t, kind="call")
        return
    if obj0:
        # 限定/静态：receiver 是类名最后一段；不深究，保守标 static
        parts = _nd_text(obj).strip().split(".")
        if len(parts) >= 2:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name_t, kind="static")
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name_t, kind="method")
    else:
        _emit_call_edge(ck, cn, graph, canon, rel, pos, name_t, kind="attr")


def _go_call_edge(fn, node, c: _Ctx, graph: SymbolGraph,
                  file_syms: dict[str, list[SymbolInfo]], import_alias: dict[str, str],
                  canon: str, rel: str) -> None:
    if fn is None:
        return
    ck, cn = _caller_of(c, canon)
    pos = _start_pt(node)
    ft = _nd_type(fn)
    if ft == "identifier":
        name = _nd_text(fn).strip()
        if not name or name in _GO_BUILTINS:
            return
        target = _resolve_bare_name(name, c.class_chain, c.func_locals, file_syms, graph)
        if target is not None:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                            kind="call", callee_key=target.key)
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name, kind="call")
        return
    if ft == "selector_expression":
        operand = _field_child(fn, "operand")
        field_el = _field_child(fn, "field")
        field_name = _nd_text(field_el).strip() if field_el is not None else ""
        op0 = _nd_text(operand).strip().split(".")[0] if operand is not None else ""
        if not field_name:
            return
        if op0:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, field_name, kind="method")
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, field_name, kind="method")
        return
    if ft == "type_instantiation_expression":
        inner = _field_child(fn, "function") or _field_child(fn, "name") or _child_of_type(fn, "identifier")
        if inner is not None:
            name = _nd_text(inner).strip()
            target = _resolve_bare_name(name, c.class_chain, c.func_locals, file_syms, graph)
            if target is not None:
                _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                                kind="call", callee_key=target.key)
            else:
                _emit_call_edge(ck, cn, graph, canon, rel, pos, name, kind="call")


def _cpp_call_edge(fn, node, c: _Ctx, graph: SymbolGraph,
                   file_syms: dict[str, list[SymbolInfo]], import_alias: dict[str, str],
                   canon: str, rel: str) -> None:
    if fn is None:
        return
    ck, cn = _caller_of(c, canon)
    pos = _start_pt(node)
    ft = _nd_type(fn)
    if ft == "identifier":
        name = _nd_text(fn).strip()
        if not name or name in _CPP_BUILTINS:
            return
        target = _resolve_bare_name(name, c.class_chain, c.func_locals, file_syms, graph)
        if target is not None:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                            kind="call", callee_key=target.key)
        else:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name, kind="call")
        return
    if ft == "field_expression":
        kids = _named_children(fn)
        field_el = _field_child(fn, "field") or _field_child(fn, "argument")
        field_name = _nd_text(field_el).strip() if field_el is not None else ""
        if not field_name:
            field_name = kids[-1].text.decode("utf-8", "replace").strip() if kids else ""
        obj = _field_child(fn, "argument")
        obj_nd = obj
        if obj_nd is None and kids:
            obj_nd = kids[0]
        op0 = _nd_text(obj_nd).strip().split(".")[0].split("->")[0] if obj_nd is not None else ""
        if not field_name:
            return
        if op0 in ("this",):
            target = _resolve_self_attr(field_name, c.class_chain, file_syms, graph)
            if target is not None:
                _emit_call_edge(ck, cn, graph, canon, rel, pos, target.name,
                                kind="method", callee_key=target.key)
            else:
                _emit_call_edge(ck, cn, graph, canon, rel, pos, field_name, kind="method")
            return
        _emit_call_edge(ck, cn, graph, canon, rel, pos, field_name, kind="method")
        return
    if ft == "qualified_identifier":
        parts = _nd_text(fn).strip().split("::")
        name = parts[-1] if parts else ""
        if name:
            _emit_call_edge(ck, cn, graph, canon, rel, pos, name, kind="static")


# ———————————————————————————————— 导入别名 —— ————————————————————————————————
def _build_import_alias(text: str, lang: str) -> dict[str, str]:
    """提取「本地别名 → 模块说明符」映射（轻量正则，仅粗判「是不是模块绑定」）。

    跨文件/包限定判定用；拿不准时返回空 → 该调用按未解析处理（不伪造）。
    """
    import re
    out: dict[str, str] = {}
    if lang == "python":
        for m in re.finditer(r"(?m)^\s*import\s+(?:([\w.]+)\s+as\s+(\w+)|([\w.]+))", text):
            if m.group(2):
                out[m.group(2)] = m.group(1)
            elif m.group(3):
                out[m.group(3).split(".")[0]] = m.group(3)
    elif lang in ("typescript", "tsx", "javascript"):
        for m in re.finditer(r"import\s+(?:(\w+)\s+as\s+(\w+)|(\w+))\s+from\s+['\"]([^'\"]+)['\"]", text):
            if m.group(2):
                out[m.group(2)] = m.group(4)
            elif m.group(3):
                out[m.group(3)] = m.group(4)
        for m in re.finditer(r"import\s+\*\s+as\s+(\w+)\s+from\s+['\"]([^'\"]+)['\"]", text):
            out[m.group(1)] = m.group(2)
    elif lang == "go":
        for m in re.finditer(r'\s([\w.]+)\s*"([^"]+)"', text):
            alias = m.group(1).split(".")[-1]
            if alias:
                out[alias] = m.group(2)
    return out


# ———————————————————————————————— 文件级扫描 ————————————————————————————————
def _scan_file(abs_path: str, project_dir: str, graph: SymbolGraph,
               cache: dict[str, tuple] | None) -> None:
    """解析单个文件，把 defs/calls/inherits 写入 ``graph``。缺 grammar 或失败→零符号，不崩。"""
    rel = _rel_posix(abs_path, project_dir)
    if not rel:
        return
    canon = _canon(rel)
    ext = os.path.splitext(abs_path)[1].lower()
    lang = _LANG_BY_EXT.get(ext)
    if lang is None:
        return
    parser = _get_parser(ext)
    if parser is None:
        return
    try:
        with open(abs_path, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        if not text.strip():
            return
        if cache is not None and canon in cache:
            tree = cache[canon]
        else:
            tree = parser.parse(text.encode("utf-8", "replace"))
            if cache is not None:
                cache[canon] = tree
    except Exception:  # noqa: BLE001
        return
    file_syms: dict[str, list[SymbolInfo]] = {}
    ctx = _Ctx()
    _iter_file_defs(lang, tree, ctx, file_syms, graph, rel, canon)
    import_alias = _build_import_alias(text, lang)
    _extract_edges(lang, tree, ctx, graph, file_syms, rel, canon, import_alias)


def build_symbol_graph(project_dir: str, file_ast_cache: dict | None = None, file_filter=None, source_files=None) -> SymbolGraph:
    """项目符号级调用/继承图。

    - 复用 graph.py 的 ``_iter_source_files``（跳过 SKIP_DIRS、软上限）、``_get_parser``
      （离线/缓存/按需 grammar 三级兜底）、``_canon``／``_rel_posix``（同一路径键）。
    - 纯 Python，缺任一 grammar / 解析失败 → 该文件零符号，命令永不因缺包崩。
    - ``file_ast_cache`` 可选：``{canon: tree}`` 复用已解析的 tree（对话框「加载」时传）。
    """
    graph = SymbolGraph()
    for abs_path in (source_files if source_files is not None else _iter_source_files(project_dir)):
        if file_filter is not None and not file_filter(abs_path):
            continue
        _scan_file(abs_path, project_dir, graph, file_ast_cache)
    return graph
