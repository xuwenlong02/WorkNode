"""验证：代码编辑器 — 隐藏文件显示 + 设置基目录。

用 offscreen QApplication（不触碰 WebEngine），只验证 FileTreeWidget：
1. 隐藏文件（. 开头）出现在文件树中。
2. 右键菜单对目录包含「设置基目录」动作，触发后发射 base_dir_selected(path)。
3. EditorPanel 透传 base_dir_selected 信号。
"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 必须先于 QApplication 设置该属性，editor 包导入 QtWebEngineWidgets 才不报错
from PyQt6.QtCore import Qt, QCoreApplication, QPoint
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from PyQt6.QtWidgets import QApplication, QTreeWidgetItem
from ui.editor.file_tree_widget import FileTreeWidget
from ui.editor.editor_panel import EditorPanel

app = QApplication.instance() or QApplication([])


def _collect_texts(item: QTreeWidgetItem, out: list):
    out.append(item.text(0))
    for i in range(item.childCount()):
        _collect_texts(item.child(i), out)


# ── 1. 隐藏文件显示 ──
tmp = tempfile.mkdtemp(prefix="wb_editor_test_")
for name in (".env", ".git", "app.py", "core", "README.md"):
    p = os.path.join(tmp, name)
    if name == "core":
        os.makedirs(p)
        open(os.path.join(p, "core_util.py"), "w", encoding="utf-8").close()
        inner = os.path.join(p, "inner")
        os.makedirs(inner)
        open(os.path.join(inner, "x.py"), "w", encoding="utf-8").close()
    elif name == ".git":
        os.makedirs(p)
    else:
        open(p, "w", encoding="utf-8").close()

tree = FileTreeWidget()
tree.set_root_path(tmp)
root_item = tree.tree.topLevelItem(0)
assert root_item is not None, "应有根节点"
names = []
_collect_texts(root_item, names)
print("[调试] 一级子项:", names)
assert ".env" in names, f"隐藏文件 .env 未显示: {names}"
assert ".git" in names, f"隐藏目录 .git 未显示: {names}"
assert "app.py" in names and "README.md" in names, "普通文件应仍显示"
assert "core" in names, "普通目录应仍显示"
print("[OK] 隐藏文件/目录（. 开头）已显示")

# ── 2. 设置基目录：发射 base_dir_as_project_selected（独立项目信号），不发射轻量导航信号 ──
sub = os.path.join(tmp, "core")
captured = []
cap_project = []
tree.base_dir_selected.connect(lambda p: captured.append(p))
tree.base_dir_as_project_selected.connect(lambda p: cap_project.append(p))
tree._set_base_dir(sub)
assert cap_project == [sub], f"应发射 base_dir_as_project_selected({sub!r})，实际 {cap_project}"
assert captured == [], f"轻量导航信号 base_dir_selected 不应发射，实际 {captured}"
print("[OK] 「设置基目录」→ 发射 base_dir_as_project_selected（不发射轻量导航信号）")

# ── 3. EditorPanel 透传 base_dir_as_project_selected ──
panel = EditorPanel()
panel_captured = []
panel.base_dir_as_project_selected.connect(lambda p: panel_captured.append(p))
panel.file_tree._set_base_dir(sub)
assert panel_captured == [sub], f"EditorPanel 应透传 base_dir_as_project_selected，实际 {panel_captured}"
print("[OK] EditorPanel 透传 base_dir_as_project_selected")

# ── 4. 右键菜单包含「设置基目录」（仅目录） ──
import ui.editor.file_tree_widget as ftw

class _SpyAction:
    def __init__(self):
        self.triggered = _SpySignal()
        self.callbacks = []
        self.enabled = True

    def setEnabled(self, en):
        self.enabled = en

    def _emit(self):
        for cb in self.triggered.callbacks:
            cb()


class _SpySignal:
    def __init__(self):
        self.callbacks = []

    def connect(self, cb):
        self.callbacks.append(cb)


class _SpyMenu:
    """替换 QMenu：拦截 addAction 文本，exec 置空"""

    def __init__(self, parent=None):
        self.actions = []

    def addAction(self, text):
        act = _SpyAction()
        self.actions.append((text, act))
        return act

    def addSeparator(self):
        pass

    def setStyleSheet(self, _css):
        pass

    def exec(self, pos):
        pass


dir_item = QTreeWidgetItem()
dir_item.setData(0, Qt.ItemDataRole.UserRole, sub)
tree.tree.addTopLevelItem(dir_item)

orig_qmenu = ftw.QMenu
orig_item_at = tree.tree.itemAt
spy = _SpyMenu()
ftw.QMenu = lambda parent=None: spy
tree.tree.itemAt = lambda pos: dir_item
try:
    tree._show_context_menu(QPoint(0, 0))
finally:
    tree.tree.itemAt = orig_item_at
    ftw.QMenu = orig_qmenu

assert any("设置基目录" in text for text, _ in spy.actions), f"目录右键菜单应含「设置基目录」，实际动作: {[t for t, _ in spy.actions]}"
print("[OK] 目录右键菜单包含「设置基目录」")

# 触发该动作 → 应再次发射 base_dir_as_project_selected
for text, act in spy.actions:
    if "设置基目录" in text:
        cap_project.clear()
        act._emit()
        break
assert cap_project == [sub], f"触发「设置基目录」动作应发射 base_dir_as_project_selected，实际 {cap_project}"
print("[OK] 触发「设置基目录」动作 → 发射 base_dir_as_project_selected")

# ── 5. 基目录导航：回到上一级 / 回到根目录（仍轻量导航，发射 base_dir_selected）──
nav_tree = FileTreeWidget()
nav_tree.set_root_path(tmp)          # 项目根 = tmp
assert nav_tree._original_root_path == tmp, "set_root_path 应记录原始根目录"
assert nav_tree._root_path == tmp, "初始根目录应为项目根"

# 5.1 设置基目录不再重挂当前树（根保持项目根；独立项目由 MainWindow 另开 Tab 承载）
nav_tree._set_base_dir(sub)
assert nav_tree._root_path == tmp, "设置基目录不应改变当前文件树根（独立项目另开承载）"
assert nav_tree._original_root_path == tmp, "原始根记录应保持"
print("[OK] 设置基目录不重挂当前树（根保持项目根），独立项目另开")

# 5.2 模拟基目录项目的编辑器以子目录为根：回到上一级仍发射 base_dir_selected
nav_tree.set_root_path(sub)          # 基目录项目编辑器以 sub 为根，原始根保持 tmp
assert nav_tree._root_path == sub, "set_root_path 应把根设为子目录"
assert nav_tree._original_root_path == tmp, "set_root_path(非项目) 不得覆盖原始根"
assert nav_tree._can_go_up() is True, "子目录应可回到上一级"
assert nav_tree._can_go_to_root() is True, "子目录应可回到根目录"

nav_captured = []
nav_tree.base_dir_selected.connect(lambda p: nav_captured.append(p))
nav_tree.go_up_one_level()
assert nav_tree._root_path == tmp, f"回到上一级后根应为 {tmp}，实际 {nav_tree._root_path}"
assert nav_captured == [tmp], f"回到上一级应发射 base_dir_selected，实际 {nav_captured}"
assert nav_tree._can_go_to_root() is False, "已在根目录时不应可回到根目录"
print("[OK] 回到上一级：根回到父目录并发射 base_dir_selected")

# 5.3 回到根目录：直接回到项目根并发射 base_dir_selected
nav_tree.set_root_path(sub)
nav_captured.clear()
nav_tree.go_to_root()
assert nav_tree._root_path == tmp, f"回到根目录后根应为 {tmp}，实际 {nav_tree._root_path}"
assert nav_captured == [tmp], f"回到根目录应发射 base_dir_selected，实际 {nav_captured}"
print("[OK] 回到根目录：直接回到项目根并发射 base_dir_selected")

# 5.4 回到上一级不能越过盘符根（C:\ 的 dirname 仍是 C:\）
drive_tree = FileTreeWidget()
drive_tree.set_root_path(os.path.splitdrive(tmp)[0] + os.sep)
assert drive_tree._can_go_up() is False, "盘符根不应能再向上"
print("[OK] 盘符根处「回到上一级」禁用")

# 5.5 右键菜单包含「回到上一级」「回到根目录」，且状态正确
# 注意：4 里触发「设置基目录」会重载树并销毁 dir_item，这里新建一个右键目标
# 基目录项目编辑器的状态 = 树以 sub 为根、原始根保持 tmp（同 5.2/5.3 的 set_root_path(sub) 模拟）
tree.set_root_path(sub)
nav_item = QTreeWidgetItem()
nav_item.setData(0, Qt.ItemDataRole.UserRole, sub)
spy2 = _SpyMenu()
ftw.QMenu = lambda parent=None: spy2
tree.tree.itemAt = lambda pos: nav_item
try:
    tree._show_context_menu(QPoint(0, 0))
finally:
    tree.tree.itemAt = orig_item_at
    ftw.QMenu = orig_qmenu
menu_texts = [t for t, _ in spy2.actions]
assert any("回到上一级" in t for t in menu_texts), f"菜单应含「回到上一级」，实际 {menu_texts}"
assert any("回到根目录" in t for t in menu_texts), f"菜单应含「回到根目录」，实际 {menu_texts}"
for text, act in spy2.actions:
    if "回到上一级" in text:
        assert act.enabled is True, "子目录下「回到上一级」应可用"
    if "回到根目录" in text:
        assert act.enabled is True, "子目录下「回到根目录」应可用"
print("[OK] 右键菜单含「回到上一级」「回到根目录」，状态正确")

print("\n=== ALL VERIFICATIONS PASSED ===")
