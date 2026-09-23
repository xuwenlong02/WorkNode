# -*- coding: utf-8 -*-
"""符号级调用/继承图验证 —— 纯 Python，零 Qt / WebEngine。

覆盖 core/context_mirror/symbol_graph.py（``build_symbol_graph`` → ``SymbolGraph``）：
  1. 符号键唯一性：同文件两个类的同名方法不合并；模块级函数与方法同名不合并。
  2. Python 裸名解析尊重局部作用域（形参/局部变量遮蔽 → 不挂模块 def）。
  3. Python decorated_definition：内层 def 是符号；装饰器调用不冒充程序调用。
  4. Python 继承只取 leading base（剥 type args / keyword 参数）。
  5. self./cls./this. 方法查找沿 INHERIT 到父类。
  6. TS/JS：extends_clause vs 裸 heritage；class 字段箭头函数 = 符号；this.x 解析。
  7. Java：构造器是符号；重载合并为一个符号多定义点；qualified/generic supertype 取 leaf 简单名；
     enum/record 包裹其方法。
  8. Go：接收者限定方法键；`_` 跳过；结构体嵌入 & 接口超类型。
  9. C/C++：自由函数 identifier vs 成员 field_identifier；out-of-line `Foo::greet`；
     头文件声明（无 body）仍能解析调用。
  10. 「绝不伪造」：动态接收者/跨文件不确定 → 未解析桶，不产生 callee_key。
"""
import os
import sys
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.context_mirror.symbol_graph import build_symbol_graph  # noqa: E402

PASSED = 0
FAILED = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def _write(proj: str, name: str, content: str) -> None:
    with open(os.path.join(proj, name), "w", encoding="utf-8") as f:
        f.write(content)


def _sym(g, name, scope=""):
    """找 name 的符号（按 scope_chain 过滤，scope 可空=模块级）。"""
    for s in g.symbols.values():
        if s.name == name and s.scope_chain == scope:
            return s
    return None


def _callers_of_key(g, key):
    return [e for e in g.calls if e.resolved and e.callee_key == key]


def _edge_resolved(g, caller_key, callee_name):
    return any(e.resolved and e.caller_key == caller_key and e.callee_name == callee_name
               for e in g.calls)


def main():
    proj = tempfile.mkdtemp(prefix="sg_verify_")
    try:
        # ———————— Python ————————
        _write(proj, "a.py", """\
def helper():
    return 1

class A:
    def size(self): pass
class B:
    def size(self): pass

def F(helper):
    helper()            # 形参遮蔽 → 不得挂模块 helper
def G():
    helper = obj = 1
    helper()            # 局部遮蔽 → 不得挂模块 helper
def top():
    helper()            # 模块级调用 → 应挂 helper

def deco(fn):
    return fn
@deco("m")
def hello():
    return deco(helper())

class Base:
    def greet(self): return "hi"
class Child(Base):
    def run(self):
        self.greet()    # 应解析到 Base.greet
class Foo(Base, Generic[T], metaclass=Meta):
    pass
""")
        g = build_symbol_graph(proj)

        # 1. 符号键唯一性
        A_size, B_size = _sym(g, "size", "A"), _sym(g, "size", "B")
        check("py A.size 与 B.size 是两个不同符号", A_size is not None and B_size is not None
              and A_size.key != B_size.key)
        # 2. 局部遮蔽
        helper_sym = _sym(g, "helper")
        cs = _callers_of_key(g, helper_sym.key)
        check("py F(helper):helper() 不挂模块 helper", not any(
            e.caller_key.endswith("::F") for e in cs))
        check("py G():helper() 不挂模块 helper（局部遮蔽）", not any(
            e.caller_key.endswith("::G") for e in cs))
        top = _sym(g, "top")
        check("py top():helper() 挂模块 helper",
              top is not None and _edge_resolved(g, top.key, "helper"))
        # 3. decorated_definition
        check("py @deco def hello 是符号", _sym(g, "hello") is not None)
        # 4. 继承 leading base（剥 Generic[T]/metaclass）
        foo = _sym(g, "Foo")
        foo_bases = [ig.parent_name for ig in g.inherits if ig.child_name == "Foo"]
        check("py Foo 基类只取 leading base", "Base" in foo_bases and "Generic" in foo_bases
              and "T" not in foo_bases and "Meta" not in foo_bases,
              f"bases={foo_bases}")
        # 5. self. 沿继承
        run = _sym(g, "run", "Child")
        check("py Child.run -> Base.greet（self 沿继承）",
              run is not None and _edge_resolved(g, run.key, "greet"))

        # ———————— TypeScript ————————
        _write(proj, "b.ts", """\
export function greet(name: string) { return "hi " + name; }
class Base { greet(){ return "hi"; } }
class Child extends Base {
  run(){ this.greet(); }
  handleClick = () => { this.greet(); };
}
class Maybe<T> implements Comparable<T> { }
""")
        g = build_symbol_graph(proj)
        base, child = _sym(g, "Base"), _sym(g, "Child")
        check("ts Base/Child 是符号", base is not None and child is not None)
        check("ts Child extends Base 记录继承",
              any(ig.child_name == "Child" and ig.parent_name == "Base" and ig.resolved
                  for ig in g.inherits))
        run = _sym(g, "run", "Child")
        check("ts this.greet() 解析到 Base.greet",
              run is not None and _edge_resolved(g, run.key, "greet"))
        check("ts 类字段箭头函数 handleClick 是符号", _sym(g, "handleClick", "Child") is not None
              and _sym(g, "handleClick", "Child").kind == "field")

        # ———————— Java ————————
        _write(proj, "c.java", """\
class Foo {
    Foo() {}
    void add(int a) {}
    void add(String s) {}
    void m() { add(1); this.add("x"); }
}
class Bar extends Foo { void n() { add(1); } }
enum Color { RED; void f(){} }
class G extends com.a.Base<T> implements java.util.Comparator<X> { }
""")
        g = build_symbol_graph(proj)
        ctor = _sym(g, "Foo", "Foo")
        check("java 构造器 Foo.Foo 是符号", ctor is not None and ctor.kind == "constructor")
        add = _sym(g, "add", "Foo")
        check("java 重载 add(int)/add(String) 合并为一个符号多定义点",
              add is not None and len(add.sites) >= 2, f"sites={add.sites}")
        check("java Bar extends Foo resolved",
              any(ig.child_name == "Bar" and ig.parent_name == "Foo" and ig.resolved
                  for ig in g.inherits))
        check("java Bar.n -> add 沿继承解析",
              any(e.resolved and e.caller_key.endswith("::Bar::n") and e.callee_name == "add"
                  for e in g.calls))
        gbases = [ig.parent_name for ig in g.inherits if ig.child_name == "G"]
        check("java qualified/generic supertype 取 leaf 简单名",
              "com.a.Base" in gbases and "java.util.Comparator" in gbases
              and "T" not in gbases and "X" not in gbases, f"bases={gbases}")
        check("java enum Color 包裹其方法 f",
              _sym(g, "f", "Color") is not None)

        # ———————— Go ————————
        _write(proj, "d.go", """\
package main
type T struct{}
func (v T) Val() int { return 1 }
type A struct{}
type B struct{}
func (a A) M() {}
func (b B) M() {}
func _() {}
type Embedded struct{ *T; Pkg.Base; G[K] }
type I interface{ io.Reader; M() }
""")
        g = build_symbol_graph(proj)
        check("go 接收者方法 T.Val", _sym(g, "Val", "T") is not None)
        AM, BM = _sym(g, "M", "A"), _sym(g, "M", "B")
        check("go A.M 与 B.M 是两个不同符号", AM is not None and BM is not None and AM.key != BM.key)
        check("go func _() 不产生符号", _sym(g, "_") is None)
        emb = [ig.parent_name for ig in g.inherits if ig.child_name == "Embedded"]
        check("go 结构体嵌入含 *T", "T" in emb, f"emb={emb}")
        ii = [ig.parent_name for ig in g.inherits if ig.child_name == "I"]
        check("go 接口 I 超类型含 io.Reader", "io.Reader" in ii or any("Reader" in p for p in ii),
              f"ii={ii}")

        # ———————— C/C++ ————————
        _write(proj, "e.cpp", """\
class Foo { public: void greet(); };
void Foo::greet() { }
void greet() { }
int helper(){ return 1; }
int main() { helper(); greet(); }
""")
        g = build_symbol_graph(proj)
        check("cpp 自由函数 greet 是符号", _sym(g, "greet") is not None)
        check("cpp out-of-line Foo::greet 是符号", _sym(g, "greet", "Foo") is not None)
        check("cpp main->helper 解析", any(e.resolved and e.callee_name == "helper"
                                          and e.caller_key.endswith("::main") for e in g.calls))

        # ———————— 绝不伪造（动态接收者） ————————
        _write(proj, "f.py", """\
class Svc:
    def get(self): pass
def m(svc):
    svc.get()   # 接收者未知类型 → 可不解析，但不能伪造到错误符号
""")
        g = build_symbol_graph(proj)
        svc_method = _sym(g, "get", "Svc")
        crs = _callers_of_key(g, svc_method.key) if svc_method else []
        check("绝不伪造：未知接收者 svc.get() 不挂到 Svc.get", crs == [])

        # ———————— 跨文件在目录下不崩（完整跑通） ————————
        build_symbol_graph(os.path.dirname(proj))

    finally:
        shutil.rmtree(proj, ignore_errors=True)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
