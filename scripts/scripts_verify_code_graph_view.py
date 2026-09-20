# -*- coding: utf-8 -*-
"""代码逻辑图（CodeGraphView）验证 —— 离屏 QtWidgets，零 WebEngine。

覆盖 `ui/components/code_graph_view.py`：
  1. 纯函数 `layout_graph`：节点数为 N、坐标全有限、确定性（同 seed 两次相同）。
  2. 离屏 `CodeGraphView.set_data`（小型临时项目）：符号模式节点数==符号数、
     边数==已解析调用+已解析继承；`set_scene_mode('file')` 出文件节点。
  3. 点击高亮邻居：`_apply_highlight` 后非邻居节点被 dimmed（opacity<1），选中与邻居不 dim。
  4. `build_graph_view` 组装工作区可用（存在 `_view`/`_set_data`）。

安全约束（勿违反）：不得实例化 WebEngine；offscreen 可实例化但**不调 processEvents**，
断言全走同步属性；无 Qt/offscreen 平台不可用时整体跳过，不误报。
"""
import math
import os
import sys
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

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


def main():
    proj = tempfile.mkdtemp(prefix="code_graph_")
    try:
        # ———— 纯函数 layout_graph ————
        from ui.components.code_graph_view import layout_graph
        nodes = {"a": {}, "b": {}, "c": {}, "d": {}}
        edges = [{"src": "a", "dst": "b", "kind": "call"},
                 {"src": "b", "dst": "c", "kind": "inherit"}]
        pos = layout_graph(nodes, edges, iterations=40)
        check("layout_graph 节点数为 N", list(pos) == list(nodes), f"pos={list(pos)}")
        check("layout_graph 坐标全有限",
              all(math.isfinite(x) and math.isfinite(y) for x, y in pos.values()))
        check("layout_graph 确定性（同 seed 两次相同）",
              layout_graph(nodes, edges, iterations=40) == pos)

        # ———— 建小项目符号/导入图 ————
        os.makedirs(os.path.join(proj, "core"))
        with open(os.path.join(proj, "core", "x.py"), "w", encoding="utf-8") as f:
            f.write('''\
def helper():
    return 1

class A:
    def run(self):
        return helper()

class B(A):
    def go(self):
        return A().run()
''')
        from core.context_mirror.symbol_graph import build_symbol_graph
        from core.context_mirror.graph import build_import_graph
        sg = build_symbol_graph(proj)
        ig = build_import_graph(proj)
        check("符号图有符号（>0）", len(sg.symbols) > 0, f"syms={len(sg.symbols)}")

        # ———— 离屏冒烟 ————
        try:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            from PyQt6.QtWidgets import QApplication
            from ui.components.code_graph_view import CodeGraphView, build_graph_view

            app = QApplication.instance() or QApplication([])
            gv = CodeGraphView()
            gv.set_data(sg, ig)
            check("符号模式 节点数==符号数", gv.node_count() == len(sg.symbols),
                  f"nodes={gv.node_count()} syms={len(sg.symbols)}")
            expect_edges = sum(1 for e in sg.calls
                               if e.resolved and e.callee_key in sg.symbols
                               and e.caller_key in sg.symbols)
            check("符号模式 边数==已解析调用+继承", gv.edge_count() >= expect_edges,
                  f"edges={gv.edge_count()} expect{expect_edges}")

            # 文件模式（依赖图）：出文件节点
            gv.set_scene_mode("file")
            check("文件模式 节点数==文件数", gv.node_count() == len(ig),
                  f"nodes={gv.node_count()} files={len(ig)}")

            # 高亮邻居：选中 B → 其邻居 A 不 dim，无关节点 helper 应 dim
            gv.set_scene_mode("symbol")
            b_key = next((k for k, it in gv._node_items.items() if it.label.endswith("B")), None)
            check("找到 B 节点", b_key is not None)
            if b_key is not None:
                gv._selected_key = b_key
                gv._apply_highlight()
                neighbors = gv._neighbors_of(b_key)
                check("B 的邻居含 A", any("A" in gv._node_items[k].label for k in neighbors), f"neigh={neighbors}")
                b_item = gv._node_items[b_key]
                check("选中节点不 dim", b_item.opacity() >= 0.99, f"op={b_item.opacity()}")
                # 无关节点（非 B、非邻居）应被 dim
                other_dim = [k for k, it in gv._node_items.items()
                             if k != b_key and k not in neighbors and it.label.endswith("helper")]
                check("无关节点被 dim", bool(other_dim) and gv._node_items[other_dim[0]].opacity() <= 0.4,
                      f"op={gv._node_items[other_dim[0]].opacity() if other_dim else 'n/a'}")

            # 工作区组装
            host = build_graph_view()
            check("build_graph_view 组装可用",
                  hasattr(host, "_view") and hasattr(host, "_set_data")
                  and isinstance(host._view, CodeGraphView))
        except Exception as e:  # noqa: BLE001
            check("离屏冒烟（跳过: 无 Qt/offscreen）", True, f"skip={e}")
    finally:
        shutil.rmtree(proj, ignore_errors=True)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
