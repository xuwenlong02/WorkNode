# -*- coding: utf-8 -*-
"""代码编辑器右键「打开预览」验证（先支持 markdown：.md → MarkdownPreview 预览标签页）。

契约（勿回退）：
  ① 后缀注册表（纯逻辑）：``PREVIEW_SUFFIXES = {".md"}``、``is_previewable``
     大小写不敏感；.markdown/.py/.txt/无后缀/空路径不命中；注册表加后缀即
     自动生效（后续格式可扩展，菜单与预览标签零改动）；
  ② 文件树菜单门控（离屏 + SpyMenu 桩，勿真 exec）：.md/.MD 文件菜单含
     「👁 打开预览」且触发发 ``preview_requested(path)``（旧实现只是
     ``file_opened`` 再进一次编辑器、与双击重复，已删）；.py/.txt/目录
     不出现该动作，「用...打开」不受门控影响；
  ③ EditorPanel 预览标签（离屏 + FakePreview 桩防 WebEngine）：经真实信号链
     （file_tree.preview_requested → 面板）开 👁 标签（set_project_path =
     dirname + set_markdown = 文件全文）、同文件重复请求只切标签不重建、
     保存两路（工具栏 / Monaco 内）就地刷新预览、关标签清理登记且可重新
     预览、坏路径静默返回、顶部文件标签随预览页显示路径；
  ④ 源码守卫：信号声明 / 菜单接线 / 工厂注入点 / 旧 file_opened 假预览已删。

环境：offscreen QtWidgets（AA_ShareOpenGLContexts 先于 QApplication，editor
包导入 QtWebEngineWidgets 才不报错）；绝不实例化真 WebEngine（Fake 桩），
绝不 processEvents。
"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 必须先于 QApplication 设置该属性，editor 包导入 QtWebEngineWidgets 才不报错
from PyQt6.QtCore import Qt, QCoreApplication, QPoint, pyqtSignal
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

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


# ── Spy 桩（替换 ftw.QMenu：拦截 addAction，exec 置空，勿真弹菜单） ──
class _SpySignal:
    def __init__(self):
        self.callbacks = []

    def connect(self, cb):
        self.callbacks.append(cb)


class _SpyAction:
    def __init__(self):
        self.triggered = _SpySignal()
        self.enabled = True

    def setEnabled(self, en):
        self.enabled = en

    def setObjectName(self, name):
        self.name = name

    def setToolTip(self, _text):
        pass

    def fire(self):
        for cb in self.triggered.callbacks:
            cb()


class _SpyMenu:
    def __init__(self, parent=None):
        self.actions = []

    def addAction(self, text):
        act = _SpyAction()
        self.actions.append((text, act))
        return act

    def addSeparator(self):
        pass

    def setToolTipsVisible(self, _visible):
        pass

    def deleteLater(self):
        pass

    def exec(self, pos):
        pass


def main() -> int:
    from PyQt6.QtWidgets import QApplication, QTreeWidgetItem, QWidget

    app = QApplication.instance() or QApplication([])

    # ══════════════════ 1. 纯逻辑：后缀注册表 ══════════════════
    from ui.editor.file_tree_widget import PREVIEW_SUFFIXES, is_previewable

    check("1a .md 可预览", is_previewable("readme.md"))
    check("1b 大小写不敏感（.MD/.Md）",
          is_previewable("NOTE.MD") and is_previewable("note.Md"))
    check("1c .markdown/.py/.txt/无后缀/空 不命中",
          not is_previewable("a.markdown") and not is_previewable("a.py")
          and not is_previewable("a.txt") and not is_previewable("noext")
          and not is_previewable(""))
    check("1d 带目录的完整路径（只看最终后缀）",
          is_previewable(os.path.join("x", "y", "z.md"))
          and not is_previewable(os.path.join("x", "y.md", "z.py")))
    PREVIEW_SUFFIXES.add(".html")
    try:
        check("1e 注册表可扩展（加 .html 即生效）", is_previewable("page.html"))
    finally:
        PREVIEW_SUFFIXES.discard(".html")
    check("1f 移除后不再命中", not is_previewable("page.html"))

    # ══════════════════ 2. 文件树菜单门控 + 信号 ══════════════════
    import ui.editor.file_tree_widget as ftw
    from ui.editor.file_tree_widget import FileTreeWidget

    tmp = tempfile.mkdtemp(prefix="wb_preview_")
    md_path = os.path.join(tmp, "readme.md")
    md_upper = os.path.join(tmp, "NOTE.MD")
    py_path = os.path.join(tmp, "app.py")
    txt_path = os.path.join(tmp, "data.txt")
    sub_dir = os.path.join(tmp, "docs")
    os.makedirs(sub_dir)
    md_text = "# 你好\n\n正文段落\n"
    for p, text in ((md_path, md_text), (md_upper, "# 大写后缀"),
                    (py_path, "print(1)"), (txt_path, "x")):
        with open(p, "w", encoding="utf-8") as f:
            f.write(text)

    tree = FileTreeWidget()
    tree.set_root_path(tmp)

    def _menu_for(path):
        """对该路径跑一次右键菜单构建（SpyMenu 拦截、itemAt 实例替换）"""
        item = QTreeWidgetItem()
        item.setData(0, Qt.ItemDataRole.UserRole, path)
        tree.tree.addTopLevelItem(item)
        spy = _SpyMenu()
        from ui.widgets import file_menu as menu_module
        orig_qmenu = menu_module.QMenu
        orig_item_at = tree.tree.itemAt
        menu_module.QMenu = lambda parent=None: spy
        tree.tree.itemAt = lambda pos: item
        try:
            tree._show_context_menu(QPoint(0, 0))
        finally:
            tree.tree.itemAt = orig_item_at
            menu_module.QMenu = orig_qmenu
        return spy

    def _find(spy, kw):
        for text, act in spy.actions:
            if kw in text:
                return act
        return None

    for label, path, want in (("2a .md 菜单含「打开预览」", md_path, True),
                              ("2b .MD 大写后缀同样命中", md_upper, True),
                              ("2c .py 不出现该动作", py_path, False),
                              ("2d .txt 不出现该动作", txt_path, False),
                              ("2e 目录不出现该动作", sub_dir, False)):
        spy = _menu_for(path)
        check(label, (_find(spy, "打开预览") is not None) == want,
              [t for t, _ in spy.actions])

    check("2f 「用...打开」不受门控影响（非 md 文件仍有）",
          _find(_menu_for(py_path), "用...打开") is not None)

    preview_hits = []
    opened_hits = []
    tree.preview_requested.connect(lambda p: preview_hits.append(p))
    tree.file_opened.connect(lambda p: opened_hits.append(p))
    act = _find(_menu_for(md_path), "打开预览")
    act.fire()
    check("2g 触发「打开预览」→ preview_requested(路径)",
          preview_hits == [md_path], preview_hits)
    check("2h 不再走 file_opened（旧假预览 = 再次进编辑器，已删）",
          opened_hits == [], opened_hits)

    # ══════════════════ 3. EditorPanel 预览标签（FakePreview 桩） ══════════════════
    from ui.editor.editor_panel import EditorPanel

    class FakePreview(QWidget):
        """MarkdownPreview 桩：只记录调用，零 WebEngine"""
        instances = []
        edit_block_committed = pyqtSignal(str,str,str)

        def __init__(self, parent=None):
            super().__init__(parent)
            self.calls = []
            type(self).instances.append(self)

        def set_project_path(self, path):
            self.calls.append(("project", path))

        def set_markdown(self, text, **kw):
            self.calls.append(("markdown", text))

        def enable_inline_edit(self):
            self.inline_enabled = True

    panel = EditorPanel()
    panel._preview_factory = FakePreview

    # 经真实信号链（file_tree.preview_requested → 面板 → 预览标签）
    panel.file_tree.preview_requested.emit(md_path)
    check("3a 开一个预览标签", panel.tab_widget.count() == 1)
    check("3b 标签标题 👁 + 文件名",
          panel.tab_widget.tabText(0) == f"👁 {os.path.basename(md_path)}",
          panel.tab_widget.tabText(0))
    fake1 = FakePreview.instances[-1]
    check("3c 预览装载（project=dirname + 全文 set_markdown）",
          ("project", os.path.dirname(md_path)) in fake1.calls
          and ("markdown", md_text) in fake1.calls, fake1.calls)
    check("3d 顶部文件标签显示预览路径",
          panel.file_label.text() == md_path, panel.file_label.text())

    panel.file_tree.preview_requested.emit(md_upper)
    check("3e 第二个 md 各开各的标签", panel.tab_widget.count() == 2)
    panel.file_tree.preview_requested.emit(md_path)
    check("3f 同文件重复请求只切标签不重建",
          panel.tab_widget.count() == 2 and len(FakePreview.instances) == 2
          and panel.tab_widget.currentIndex() == 0)
    check("3g 切回后文件标签跟随",
          panel.file_label.text() == md_path, panel.file_label.text())

    saved = []
    panel.file_saved.connect(lambda p, c: saved.append((p, c)))
    panel._on_editor_file_saved(md_path, "# 新内容（Monaco 内保存）")
    check("3h Monaco 内保存 → 预览就地刷新 + file_saved 照发",
          ("markdown", "# 新内容（Monaco 内保存）") in fake1.calls
          and saved == [(md_path, "# 新内容（Monaco 内保存）")], fake1.calls)
    panel._refresh_preview_if_open(md_path, "# 工具栏保存路径")
    check("3i 工具栏保存路径同样刷新",
          ("markdown", "# 工具栏保存路径") in fake1.calls, fake1.calls)

    panel._on_tab_close(panel.tab_widget.currentIndex())
    check("3j 关预览标签 → 登记清理",
          panel.tab_widget.count() == 1 and md_path not in panel._preview_tabs)
    check("3k 关后标签切换 → 文件标签仍正确（另一预览的路径）",
          panel.file_label.text() == md_upper, panel.file_label.text())
    panel.file_tree.preview_requested.emit(md_path)
    check("3l 关掉后可重新预览（新实例）",
          panel.tab_widget.count() == 2 and len(FakePreview.instances) == 3)
    panel.open_preview(os.path.join(tmp, "nope.md"))
    check("3m 坏路径静默返回（不加标签不抛）", panel.tab_widget.count() == 2)

    # ══════════════════ 4. 源码守卫 ══════════════════
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def read_src(rel):
        with open(os.path.join(root, rel), "r", encoding="utf-8") as f:
            return f.read()

    ftw_src = read_src("ui/editor/file_tree_widget.py")
    ep_src = read_src("ui/editor/editor_panel.py")
    menu_src = read_src('ui/components/local_path_menu.py')
    check("4a 后缀注册表存在（PREVIEW_SUFFIXES）",
          "PREVIEW_SUFFIXES = {'.md'}" in menu_src and 'import PREVIEW_SUFFIXES' in ftw_src)
    check("4b 信号 preview_requested 声明",
          "preview_requested = pyqtSignal(str)" in ftw_src)
    check("4c 菜单动作发 preview_requested",
          "preview=self.preview_requested.emit" in ftw_src and 'lambda: preview(path)' in menu_src)
    check("4d 旧假预览接线已删（预览 ≠ 再次进编辑器）",
          "lambda: self.file_opened.emit(path)" not in ftw_src)
    check("4e 面板接线（file_tree.preview_requested → 处理器）",
          "self.file_tree.preview_requested.connect(" in ep_src)
    check("4f 预览工厂注入点 + 路径登记表",
          "_preview_factory" in ep_src and "_preview_tabs" in ep_src)
    check("4g 复用标准 MarkdownPreview",
          "from ui.widgets.markdown_preview import MarkdownPreview" in ep_src)
    check("4h open_preview 公共入口 + 保存刷新",
          "def open_preview(" in ep_src and "_refresh_preview_if_open" in ep_src)

    print(f"\n=== editor_preview: {PASSED} passed, {FAILED} failed ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
