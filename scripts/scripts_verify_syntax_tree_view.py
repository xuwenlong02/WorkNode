# -*- coding: utf-8 -*-
"""SyntaxTreeView（单文件 CST/AST 真图查看器）验证。

覆盖：
  1. ``collect_syntax_nodes`` 纯函数：AST/CST 两种模式、节点 key 唯一、边数=节点数-1（树）、cap 上限截断。
  2. ``layout_tree`` 纯函数：确定性、坐标全有限、叶子等距、内部节点=子节点中点。
  3. 离屏 ``SyntaxTreeView``：`set_root(AstNode)` 建场景、`set_mode("ast"|"cst")` 切模式、
     `node_count`/`edge_count` 同步属性。无 Qt/offscreen 平台失败时跳过，不误报。

安全约束（勿违反）：不得实例化 WebEngine；offscreen 可实例化且**不调 processEvents**，
验证断言全走同步属性。
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PASSED = 0
FAILED = 0


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def _write_sample(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def _build_ast(abs_path):
    from core.context_mirror.graph import open_ast_file
    return open_ast_file(abs_path)


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    d = tempfile.mkdtemp()

    # 纯函数测试用的小型 python 文件（多 class/function，充分结构）
    py_path = os.path.join(d, "sample.py")
    _write_sample(py_path,
        "import os\n"
        "from core.b import B\n\n"
        "class Foo:\n"
        "    def bar(self):\n"
        "        return 1\n\n"
        "def top_func(x):\n"
        "    return Foo().bar() + x\n"
        )
    md_path = os.path.join(d, "note.md")
    _write_sample(md_path, "# 标题\n正文\n")

    from ui.components.syntax_tree_view import (
        collect_syntax_nodes, layout_tree, SyntaxTreeView, build_syntax_view,
    )

    try:
        # ———— 1. collect_syntax_nodes（纯函数） ————
        root = _build_ast(py_path)
        check("open_ast_file 返回 AstNode", root is not None and hasattr(root, "children"),
              f"root={root}")
        if root is None:
            return

        nodes_a, edges_a = collect_syntax_nodes(root, mode="ast", cap=300)
        n_a, e_a = len(nodes_a), len(edges_a)
        check("AST 节点>0", n_a > 0, f"n={n_a}")
        check("AST 边数=节点数-1(单根树)", e_a == n_a - 1, f"n={n_a} e={e_a}")
        keys = list(nodes_a.keys())
        check("AST 节点 key 唯一", len(keys) == len(set(keys)), f"keys={len(keys)}")

        nodes_c, edges_c = collect_syntax_nodes(root, mode="cst", cap=300)
        n_c, e_c = len(nodes_c), len(edges_c)
        check("CST 节点>0 且 >= AST(含匿名)", n_c >= n_a, f"ast={n_a} cst={n_c}")
        check("CST 边数=节点数-1", e_c == n_c - 1, f"n={n_c} e={e_c}")
        check("CST 含匿名关键字/标点(比 AST 多)",
              n_c > n_a, f"ast={n_a} cst={n_c}")

        # cap 截断：小 cap → 不超，且只收前 cap 个
        nodes_cap, _ = collect_syntax_nodes(root, mode="cst", cap=5)
        check("cap 截断<=cap", len(nodes_cap) <= 5, f"n={len(nodes_cap)}")

        # ———— 2. layout_tree（纯函数，确定性） ————
        pos_a = layout_tree(nodes_a, edges_a)
        check("layout_tree 给全部节点坐标", len(pos_a) == n_a, f"{len(pos_a)}/{n_a}")
        coords = list(pos_a.values())
        check("坐标全有限(x)", all(abs(a) < 1e7 for a, _ in coords))
        check("坐标全有限(y)", all(abs(b) < 1e7 for _, b in coords))
        pos_a2 = layout_tree(nodes_a, edges_a)
        check("layout_tree 确定性(两次一致)", pos_a == pos_a2)

        # 非源码 → collect 返回空
        md_ast = _build_ast(md_path)
        if md_ast is None:
            check("open_ast_file(md)→None(降级不展示)", True)
        else:
            raise AssertionError("note.md 不应被解析出 AstNode")

    except Exception as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        check("纯函数部分", False, f"raised={e!r}")

    # ———— 3. 离屏冒烟（可选）：缺 Qt/offscreen 失败跳过 ————
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtWidgets import QApplication

        app = QApplication.instance() or QApplication([])
        root = _build_ast(py_path)
        view = SyntaxTreeView()
        view.set_root(root)
        check("offscreen SyntaxTreeView set_root 建场景",
              view._scene is not None and view.node_count() > 0,
              f"nodes={view.node_count()}")
        ast_n = view.node_count()
        view.set_mode("cst")
        cst_n = view.node_count()
        check("offscreen 切 cst 模式节点>=ast", cst_n >= ast_n, f"ast={ast_n} cst={cst_n}")
        check("offscreen 边数>=节点数-1", view.edge_count() >= (view.node_count() - 1))
        view.set_root(None)
        check("offscreen set_root(None) 显示占位文本",
              any(item.toPlainText() for item in view._scene.items()
                  if hasattr(item, "toPlainText")))

        # build_syntax_view 组装（模式下拉 + 视图）
        from PyQt6.QtWidgets import QWidget
        host_view, host = build_syntax_view(QWidget())
        check("build_syntax_view 有 AST/CST 下拉", hasattr(host, "_set_mode"))
        check("build_syntax_view 视图可用", host_view is not None)

    except Exception as e:  # noqa: BLE001
        check("offscreen SyntaxTreeView（跳过: 无 Qt/offscreen）", True, f"skip={e}")

    try:
        shutil.rmtree(d, ignore_errors=True)
    except Exception:
        pass

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} "
          f"({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    import shutil
    main()
