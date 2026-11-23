"""EditorPanel 的 Office/PDF 共享文档编辑器路由 + 右下角显示按钮（与工作产出页同一套控件）。

覆盖两条用户需求：
- 「所有涉及文档编辑的界面应该共用编辑控件……PDF, ppt, excel, word 应该所有编辑
  界面都可以打开」——EditorPanel（💻 代码视图）也经 FileEditorHost 打开 Office/PDF。
- 「包括右下角的icon 按钮也一致」——EditorPanel 复用工作产出页的
  VerticalReader / ProductsDisplay / DisplayControls 三件套（含深嵌套面板的
  HideToParent 处理）。
全部离屏：Monaco 与文档宿主均用 Fake 桩，绝不实例化真 WebEngine。
"""
import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import (QApplication, QDockWidget, QLabel, QMainWindow, QMenu,
                             QPushButton, QStackedWidget, QTabWidget, QWidget)

from tests.test_developer_ui import FakeMonaco
from ui.editor.editor_panel import EditorPanel
from ui.work_products.display import ProductsDisplay
from ui.work_products.display_controls import DisplayControls
from ui.work_products.vertical_reader import VerticalReader


class FakeDocumentHost(QWidget):
    """FileEditorHost 的测试桩：记录调用，绝不创建编辑器插件。"""

    message = pyqtSignal(str)
    saved = pyqtSignal(str)
    active_file_changed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        from ui.components.local_path_actions import LocalPathActions
        self.file_actions = LocalPathActions(self)
        self.tab_widget = QTabWidget()  # _build_tab_context_menu 取 host 内当前编辑器
        self.opened = []          # [(path, read_only)]
        self.saved_calls = 0
        self.reload_calls = 0
        self.renamed_calls = []
        self.menu_calls = []
        self.root_paths = []
        self.confirm_result = True
        self._current_path = ""

    @property
    def current_path(self):
        return self._current_path

    def open_file(self, path, *, read_only=False):
        self.opened.append((str(path), read_only))
        self._current_path = str(path)

    def save(self):
        self.saved_calls += 1
        return True

    def reload(self):
        self.reload_calls += 1

    def confirm_close(self):
        return self.confirm_result

    def build_file_menu(self, path, *, parent=None, widget=None):
        self.menu_calls.append((path, parent, widget))
        return QMenu(parent or self)

    def set_root_path(self, path):
        self.root_paths.append(str(path))

    def path_renamed(self, old, new):
        self.renamed_calls.append((old, new))


def make_doc(root, name):
    path = root / name
    path.write_bytes(b"fake document payload")
    return str(path)


class DocumentRoutingTests(unittest.TestCase):
    """Office/PDF 进「📎 文档」共享编辑器；普通文件照旧走 Monaco 链。"""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        monaco = patch("ui.editor.editor_widget.Monaco", FakeMonaco)
        monaco.start()
        self.addCleanup(monaco.stop)
        self.host = FakeDocumentHost()
        self.panel = EditorPanel(document_editor_factory=lambda: self.host)
        self.panel._disk_timer.stop()
        self.panel.set_project_path(str(self.root))
        self.addCleanup(self.panel.deleteLater)
        self.addCleanup(self.panel._analysis_timer.stop)
        self.opened = []
        self.panel.file_opened.connect(self.opened.append)

    def tab_texts(self):
        tabs = self.panel.tab_widget
        return [tabs.tabText(i) for i in range(tabs.count())]

    def doc_tab_index(self):
        return self.panel._tab_index_of(self.panel._document_host)

    def test_first_document_creates_single_shared_tab_and_routes_open(self):
        self.assertIsNone(self.panel._document_host)  # 惰性：未打开前不建
        docx = make_doc(self.root, "规格.docx")
        xlsx = make_doc(self.root, "数据.xlsx")
        self.panel.open_file(docx)
        self.assertIsNotNone(self.panel._document_host)
        self.assertIs(self.panel._document_host, self.host)
        self.assertEqual(self.tab_texts(), ["📎 文档"])
        self.assertEqual(self.host.opened, [(docx, False)])
        self.assertEqual(self.panel.file_label.text(), docx)
        self.assertEqual(self.opened, [docx])
        self.assertEqual(self.panel.tab_widget.currentWidget(), self.host)
        # 第二个 Office 文档复用同一宿主标签，不另开
        self.panel.open_file(xlsx)
        self.assertEqual(self.tab_texts(), ["📎 文档"])
        self.assertEqual(self.host.opened, [(docx, False), (xlsx, False)])
        self.assertEqual(self.panel.file_label.text(), xlsx)
        # PDF 同一家族：仍进共享宿主
        pdf = make_doc(self.root, "手册.pdf")
        self.panel.open_file(pdf)
        self.assertEqual(self.tab_texts(), ["📎 文档"])
        self.assertEqual(self.host.opened[-1], (pdf, False))

    def test_plain_files_still_use_monaco_path(self):
        source = self.root / "main.py"
        source.write_text("original\n", encoding="utf-8")
        note = self.root / "笔记.md"
        note.write_text("hello\n", encoding="utf-8")
        self.panel.open_file(str(source))
        self.panel.open_file(str(note))
        self.assertIsNone(self.panel._document_host)  # 未被文档触发
        self.assertEqual(self.host.opened, [])
        self.assertEqual(sorted(self.tab_texts()), ["main.py", "笔记.md"])
        self.assertIn(str(source), self.panel._open_files)

    def test_linked_file_router_routes_documents_and_falls_through_for_rest(self):
        docx = make_doc(self.root, "链接目标.xlsx")
        url = QUrl.fromLocalFile(docx)
        result = self.panel._open_linked_file(url)
        self.assertIsNone(result)  # None = 已消费（进共享文档编辑器）
        self.assertEqual(self.host.opened, [(docx, False)])
        md = self.root / "说明.md"
        md.write_text("x", encoding="utf-8")
        self.assertEqual(self.panel._open_linked_file(QUrl.fromLocalFile(str(md))), False)
        self.assertEqual(self.panel._open_linked_file(QUrl("https://example.com")), False)
        self.assertEqual(len(self.host.opened), 1)

    def test_save_routes_to_host_only_when_its_tab_is_current(self):
        docx = make_doc(self.root, "报表.pptx")
        source = self.root / "main.py"
        source.write_text("original\n", encoding="utf-8")
        self.panel.open_file(docx)
        self.panel.open_file(str(source))
        self.assertEqual(self.panel.tab_widget.currentWidget().get_current_file(), str(source))
        self.panel.save_current_file()
        self.assertEqual(self.host.saved_calls, 0)
        self.panel.tab_widget.setCurrentWidget(self.host)
        self.panel.save_current_file()
        self.assertEqual(self.host.saved_calls, 1)

    def test_close_host_tab_detaches_without_destroying_and_reopening_reuses(self):
        docx = make_doc(self.root, "one.docx")
        self.panel.open_file(docx)
        index = self.doc_tab_index()
        self.panel.tab_widget.setCurrentIndex(index)
        self.assertTrue(self.panel._close_tabs([self.host]))
        self.assertEqual(self.doc_tab_index(), -1)   # 标签摘掉
        self.assertIs(self.panel._document_host, self.host)  # 实例保留（摘标签不销毁）
        self.assertNotIn(self.host, [self.panel.tab_widget.widget(i)
                                     for i in range(self.panel.tab_widget.count())])
        other = make_doc(self.root, "two.pdf")
        self.panel.open_file(other)
        self.assertIs(self.panel._document_host, self.host)  # 复用同一实例
        self.assertEqual(self.tab_texts(), ["📎 文档"])
        self.assertEqual(self.host.opened[-1], (other, False))

    def test_confirm_close_consults_host(self):
        docx = make_doc(self.root, "a.docx")
        self.panel.open_file(docx)
        self.host.confirm_result = False
        self.assertFalse(self.panel.confirm_close())
        self.host.confirm_result = True
        self.assertTrue(self.panel.confirm_close())

    def test_label_sync_and_active_file_signal(self):
        docx = make_doc(self.root, "a.docx")
        source = self.root / "main.py"
        source.write_text("x\n", encoding="utf-8")
        self.panel.open_file(docx)
        self.panel.open_file(str(source))
        self.panel.tab_widget.setCurrentWidget(self.host)
        self.host._current_path = docx
        self.panel._sync_file_label()
        self.assertEqual(self.panel.file_label.text(), docx)
        self.host._current_path = ""
        self.panel._sync_file_label()
        self.assertEqual(self.panel.file_label.text(), "📎 文档")
        # 内层活动文件变化 → 外层标签在台前时同步顶部文件标签
        self.host.active_file_changed.emit(docx)
        self.assertEqual(self.panel.file_label.text(), docx)
        # 不在台前时不动
        self.panel.tab_widget.setCurrentWidget(self.panel._open_files[str(source)])
        self.host.active_file_changed.emit("")
        self.assertEqual(self.panel.file_label.text(), str(source))

    def test_host_tab_context_menu_uses_host_menu(self):
        docx = make_doc(self.root, "a.docx")
        self.panel.open_file(docx)
        menu = self.panel._build_tab_context_menu(self.host)
        self.assertEqual(len(self.host.menu_calls), 1)
        path, parent, widget = self.host.menu_calls[0]
        self.assertEqual(path, docx)
        self.assertIs(parent, self.panel)
        self.assertIs(widget, self.host.tab_widget.currentWidget())
        self.assertIsNotNone(menu)
        # 空宿主（未打开文档）→ 占位禁用项
        self.host._current_path = ""
        menu = self.panel._build_tab_context_menu(self.host)
        self.assertFalse(menu.actions()[0].isEnabled())

    def test_tab_path_reload_and_project_root_propagation(self):
        docx = make_doc(self.root, "a.docx")
        self.panel.open_file(docx)
        self.assertEqual(self.panel._tab_path(self.host), docx)
        self.panel._reload_tab(self.host)
        self.assertEqual(self.host.reload_calls, 1)
        # set_root_path 两次：建宿主时一次 + 项目路径更新一次（同值透传）
        self.panel.set_project_path(str(self.root))
        self.assertEqual(self.host.root_paths, [str(self.root)] * 2)
        self.panel._on_file_renamed("old", "new")
        self.assertEqual(self.host.renamed_calls, [("old", "new")])


class DisplayTrioTests(unittest.TestCase):
    """EditorPanel 复用工作产出页显示三件套（铺满/纵向全屏/悬浮按钮）。"""

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        monaco = patch("ui.editor.editor_widget.Monaco", FakeMonaco)
        monaco.start()
        self.addCleanup(monaco.stop)
        self.panel = EditorPanel(document_editor_factory=FakeDocumentHost)
        self.panel._disk_timer.stop()
        self.panel.set_project_path(str(self.root))
        self.addCleanup(self.panel.deleteLater)
        self.addCleanup(self.panel._analysis_timer.stop)
        self.addCleanup(self.panel.shutdown_display)

    def open_source(self):
        path = self.root / "main.py"
        path.write_text("original\n", encoding="utf-8")
        self.panel.open_file(str(path))
        self.panel._analysis_timer.stop()
        return self.panel._open_files[str(path)]

    def build_window(self):
        """把面板放进真实主窗口（导航 Dock + 视图栈），模拟项目 Tab 的深嵌套。"""
        window = QMainWindow()
        window.resize(1360, 900)
        window.menuBar().addMenu("文件")  # 空菜单栏在 offscreen 会自动隐藏
        window.statusBar().showMessage("就绪")
        placeholder = QWidget()
        placeholder.setFixedSize(0, 0)
        window.setCentralWidget(placeholder)
        nav = QDockWidget("导航", window)
        nav.setObjectName("navigationDock")  # restoreState 按名匹配 Dock
        nav.setWidget(QLabel("代码"))
        window.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea, nav)
        center = QDockWidget("主视图", window)
        center.setObjectName("editorDock")
        center.setTitleBarWidget(QWidget())
        stack = QStackedWidget()
        stack.addWidget(self.panel)
        stack.addWidget(QWidget())
        center.setWidget(stack)
        window.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, center)
        window.show()
        window.resizeDocks([nav], [150], Qt.Orientation.Horizontal)
        QTest.qWait(20)
        self.addCleanup(window.close)
        self.nav = nav
        self.window = window
        self.stack = stack
        return window

    def test_panel_builds_shared_trio(self):
        self.assertIsInstance(self.panel.vertical_reader, VerticalReader)
        self.assertIsInstance(self.panel.display, ProductsDisplay)
        self.assertIsInstance(self.panel.display_controls, DisplayControls)
        self.assertIs(self.panel.vertical_reader.panel, self.panel)
        self.assertIs(self.panel.display.panel, self.panel)
        self.assertIs(self.panel.display_controls.panel, self.panel)
        # 悬浮按钮与工作产出页同一组图标按钮（fill/vertical 各一颗）
        controls = self.panel.display_controls
        self.assertTrue(controls.fill_button.isCheckable())
        self.assertTrue(controls.vertical_button.isCheckable())
        self.assertTrue(controls.isHidden())

    def test_display_target_is_current_tab_and_falls_back_to_tabs(self):
        self.assertIs(self.panel._display_target(), self.panel.tab_widget)
        editor = self.open_source()
        self.assertIs(self.panel._display_target(), editor)
        host_doc = make_doc(self.root, "a.docx")
        self.panel.open_file(host_doc)
        self.assertIs(self.panel._display_target(), self.panel._document_host)

    def test_toggle_vertical_hides_chrome_and_restores_exact_baseline(self):
        window = self.build_window()
        editor = self.open_source()
        action = QPushButton("⚙️ AI 配置")
        self.panel.session_actions_layout.insertWidget(0, action)
        ghost = QPushButton("隐藏的")
        self.panel.session_actions_layout.insertWidget(1, ghost)
        ghost.hide()  # 进纵向前就是隐藏的：还原后必须保持隐藏
        QTest.qWait(20)  # 让布局跑一帧：新插的按钮先真正可见，基线才记得住
        self.assertTrue(action.isVisible())
        self.panel.outline_tree.show()  # 进纵向前可见：还原后回到可见
        margins = self.panel._content_layout.contentsMargins()
        self.panel._main_splitter.setSizes([180, 620])
        columns = self.panel._main_splitter.sizes()
        self.panel._toggle_vertical(True)
        self.assertTrue(self.panel.vertical_reader.active)
        self.assertTrue(self.panel._toolbar.isHidden())
        self.assertTrue(self.panel.outline_tree.isHidden())
        self.assertTrue(action.isHidden())
        self.assertTrue(window.menuBar().isHidden())
        self.assertTrue(window.statusBar().isHidden())
        for layout in (self.panel._content_layout, self.panel._editor_area_layout,
                       self.panel.session_actions_layout):
            self.assertEqual(layout.contentsMargins().top(), 0)
            self.assertEqual(layout.contentsMargins().bottom(), 0)
        # 编辑视图的刻意差异：文件标签栏保留（工作区仍要切文件）
        self.assertFalse(self.panel.tab_widget.tabBar().isHidden())
        self.panel._toggle_vertical(False)
        self.assertFalse(self.panel.vertical_reader.active)
        self.assertTrue(self.panel._toolbar.isVisible())
        self.assertTrue(self.panel.outline_tree.isVisible())
        self.assertTrue(action.isVisible())
        self.assertTrue(ghost.isHidden())  # 原本隐藏的不被翻出来
        self.assertTrue(window.menuBar().isVisible())
        self.assertTrue(window.statusBar().isVisible())
        self.assertEqual(self.panel._content_layout.contentsMargins(), margins)
        self.assertEqual(self.panel._main_splitter.sizes(), columns)

    def test_fill_expands_docks_and_ancestor_hide_restores_via_hide_to_parent(self):
        self.build_window()
        self.open_source()
        QTest.qWait(20)
        nav_width = self.nav.width()
        panel_width = self.panel.width()
        self.panel.display.set_fill(True)
        QTest.qWait(20)
        self.assertTrue(self.panel.display.active)
        self.assertTrue(self.nav.isHidden())
        self.assertGreater(self.panel.width(), panel_width + 100)
        # 深嵌套：切走视图栈 → 面板只收到 HideToParent，也要退出铺满
        self.stack.setCurrentIndex(1)
        QTest.qWait(30)
        self.assertFalse(self.panel.display.active)
        self.assertTrue(self.nav.isVisible())
        self.assertEqual(self.nav.width(), nav_width)
        # 切回来：铺满偏好保留，自动重新生效
        self.stack.setCurrentIndex(0)
        QTest.qWait(30)
        self.assertTrue(self.panel.display.active)
        self.assertTrue(self.nav.isHidden())

    def test_vertical_exits_when_ancestor_hides_and_controls_poll_follows_visibility(self):
        window = self.build_window()
        self.open_source()
        QTest.qWait(20)
        controls = self.panel.display_controls
        self.assertTrue(controls.poll_timer.isActive())  # ShowToParent 启动轮询
        self.panel._toggle_vertical(True)
        self.assertTrue(self.panel.vertical_reader.active)
        self.stack.setCurrentIndex(1)  # HideToParent
        QTest.qWait(30)
        self.assertFalse(self.panel.vertical_reader.active)
        # 面板此刻在隐藏的栈页后面：isHidden() 是显式隐藏标志、与祖先无关
        self.assertFalse(self.panel._toolbar.isHidden())
        self.assertFalse(controls.poll_timer.isActive())
        self.assertTrue(controls.isHidden())
        self.stack.setCurrentIndex(0)
        QTest.qWait(30)
        self.assertTrue(controls.poll_timer.isActive())
        self.assertTrue(self.panel._toolbar.isVisible())

    def test_control_buttons_drive_fill_and_vertical(self):
        self.build_window()
        self.open_source()
        QTest.qWait(20)
        controls = self.panel.display_controls
        controls.fill_button.click()
        QTest.qWait(20)
        self.assertTrue(self.panel.display.fill)
        self.assertTrue(self.panel.display.active)
        controls.fill_button.click()
        QTest.qWait(20)
        self.assertFalse(self.panel.display.fill)
        self.assertFalse(self.panel.display.active)
        controls.vertical_button.click()
        self.assertTrue(self.panel.vertical_reader.active)
        controls.vertical_button.click()
        self.assertFalse(self.panel.vertical_reader.active)

    def test_shutdown_display_restores_every_layer(self):
        window = self.build_window()
        self.open_source()
        QTest.qWait(20)
        self.panel.display.set_fill(True)
        QTest.qWait(20)
        self.panel._toggle_vertical(True)
        self.panel.shutdown_display()
        self.assertFalse(self.panel.display.active)
        self.assertFalse(self.panel.vertical_reader.active)
        self.assertTrue(self.nav.isVisible())
        self.assertTrue(self.panel._toolbar.isVisible())
        self.assertFalse(self.panel.display_controls.poll_timer.isActive())
        self.assertTrue(self.panel.display_controls.isHidden())
        # 幂等：重复收尾安全
        self.panel.shutdown_display()

    def test_shutdown_display_tolerates_new_shells(self):
        # __new__ 验证壳（无 __init__ 属性）不炸——对齐仓库既有守卫习惯
        EditorPanel.__new__(EditorPanel).shutdown_display()


if __name__ == "__main__":
    unittest.main(argv=[os.path.basename(__file__)])
