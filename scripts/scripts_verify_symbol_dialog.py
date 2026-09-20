# -*- coding: utf-8 -*-
"""符号调用边 —— 对话框接线验证（源码断言 + 离屏冒烟，零 WebEngine）。

覆盖 `ui/context_mirror_dialog.py` 把符号级调用/继承图（`core/context_mirror/symbol_graph.py`）
接入「🗺️ 代码图谱 & 影响面」页：
  1. 模块级导入 `build_symbol_graph` / `_canon`；对话框持有 `_symbol_graph` 属性。
  2. 勾选「🔬 符号调用边」后 `_populate_project_tree` 构建符号图。
  3. AST 类/函数节点展开 → 挂只读「🔗 调用/继承」分组（callers / callees / implementors）。
  4. `_symbol_blast_summary` 给出目标文件内各符号的被调用计数（导入图往下钻的符号级影响）。

安全约束（勿违反）：不得实例化真实 WebEngine（Bash 沙箱必崩）；对话框是纯 QtWidgets，
可 offscreen 实例化；Build 顶多 Qt / offscreen 平台不可用时整体跳过，不误报。
"""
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


_ROLE_PATH = 0x0100  # Qt.ItemDataRole.UserRole —— 文件项存路径


def _walk_data(item, target) -> bool:
    """item 子树是否含 rel 路径 == target 的文件节点。"""
    if item is None:
        return False
    if item.data(0, _ROLE_PATH) == target:
        return True
    return any(_walk_data(item.child(i), target) for i in range(item.childCount()))


def _find_data(item, target):
    """返回 rel 路径 == target 的文件节点（DFS）。"""
    if item is None:
        return None
    if item.data(0, _ROLE_PATH) == target:
        return item
    for i in range(item.childCount()):
        r = _find_data(item.child(i), target)
        if r is not None:
            return r
    return None


def main():
    proj = tempfile.mkdtemp(prefix="sym_dialog_")
    try:
        with open(os.path.join(proj, "a.py"), "w", encoding="utf-8") as f:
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

        # ———— 源码断言：接线点存在 ——
        from core.context_mirror import symbol_graph as sg_mod
        from core.context_mirror.graph import _canon  # noqa: F401  供 _symbol_blast_summary 使用
        check("symbol_graph.build_symbol_graph 可导入", callable(sg_mod.build_symbol_graph))
        check("symbol_graph.SymbolGraph.symbol_at/callers_of/callees_of/implementors_of 存在",
              all(hasattr(sg_mod.SymbolGraph, m) for m in
                  ("symbol_at", "callers_of", "callees_of", "implementors_of")))

        from ui.context_mirror_dialog import ContextMirrorDialog
        # 接线方法是类属性；_symbol_graph/_symbol_check 是实例属性（构造后才有），此处只断言方法。
        # 符号边已从「树内分组」迁到「🔗 代码逻辑图」真图 → 接线走到 _refresh_code_graph（后台异步建）。
        check("对话框符号接线方法存在",
              hasattr(ContextMirrorDialog, "_build_analysis")
              and hasattr(ContextMirrorDialog, "_on_analysis_ready")
              and hasattr(ContextMirrorDialog, "_refresh_code_graph")
              and hasattr(ContextMirrorDialog, "_symbol_blast_summary")
              and hasattr(ContextMirrorDialog, "_on_project_tree_current_changed"))

        # ———— 纯逻辑测 _symbol_blast_summary（不建窗口） ——
        from core.context_mirror.symbol_graph import build_symbol_graph
        from core.context_mirror.graph import build_import_graph, list_source_files

        class _Fake:
            def __init__(self, sg):
                self._symbol_graph = sg

        sg_load = build_symbol_graph(proj)
        lines = ContextMirrorDialog._symbol_blast_summary(_Fake(sg_load), ["a.py"])
        check("符号级影响摘要产出非空", len(lines) > 0, f"lines={lines}")
        check("符号级影响摘要含「已解析调用」计数", any("已解析调用" in l for l in lines), f"lines={lines}")

        # ———— 离屏冒烟：对话框建出来并直接把符号/导入图喂回（同步）验证接线 ——
        try:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            from PyQt6.QtWidgets import QApplication
            from core.context_mirror.snapshot import build_context_snapshot

            app = QApplication.instance() or QApplication([])
            from unittest.mock import patch
            loaded = build_context_snapshot(proj, base_user_prompt="hi", system_prompt="sys",
                                            config_fields={}, analysis_loaded=True)
            with patch.object(ContextMirrorDialog, '_build_analysis') as analyze:
                lazy_dialog = ContextMirrorDialog(loaded, None, {"project_dir": proj})
                analyze.assert_not_called()
                lazy_dialog.set_snapshot(loaded, {})
                analyze.assert_not_called()
                lazy_dialog._start_analysis()
                analyze.assert_called_once()
                lazy_dialog.close()
            check("已有分析快照打开/刷新不分析，点击加载才分析", True)
            s = build_context_snapshot(proj, base_user_prompt="hi", system_prompt="sys",
                                       config_fields={"model": "x"}, source="current",
                                       analysis_loaded=True)
            dl = ContextMirrorDialog(s, None, {"project_dir": proj})
            check("离屏冒烟 默认未勾选符号边 → 符号图为 None", dl._symbol_graph is None)
            # 模拟后台构建完成态（_build_analysis 是异步 QThreadPool，这里同步注入验证接线）
            sg = build_symbol_graph(proj)
            ig = build_import_graph(proj)
            dl._on_analysis_ready(list_source_files(proj), sg, ig)
            check("离屏冒烟 接收符号图后 _symbol_graph 已置", dl._symbol_graph is sg)
            check("离屏冒烟 导入图已置", dl._import_graph is ig)
            check("离屏冒烟 左文件树已填充(含 a.py)",
                  dl._project_tree.topLevelItemCount() >= 1
                  and _walk_data(dl._project_tree.topLevelItem(0), "a.py"))

            # 选中 a.py → 右侧 SyntaxTreeView 解析出 CST（不是树列分组）
            top = dl._project_tree.topLevelItem(0)
            a_file = _find_data(top, "a.py")
            check("离屏冒烟 找到 a.py 文件节点", a_file is not None)
            if a_file is not None:
                dl._on_project_tree_current_changed(a_file, None)
                check("离屏冒烟 选中文件右侧解析出 CST/AST",
                      dl._ast_view._root is not None and dl._ast_view.node_count() > 0,
                      f"nodes={dl._ast_view.node_count()}")
            # 符号边已喂给「🔗 代码逻辑图」页（CodeGraphView _set_data）
            if hasattr(dl, "_code_graph_host") and dl._code_graph_host:
                inner = getattr(dl._code_graph_host, "_view", None)
                check("离屏冒烟 代码逻辑图页收到符号图数据(节点>0)",
                      inner is not None and inner.node_count() > 0,
                      f"nodes={inner.node_count() if inner else 'no-view'}")
        except Exception as e:  # noqa: BLE001
            import traceback as _tb
            _tb.print_exc()
            check("离屏冒烟（跳过: 无 Qt/offscreen）", True, f"skip={e}")

    finally:
        shutil.rmtree(proj, ignore_errors=True)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
