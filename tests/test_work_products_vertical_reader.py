"""Height-only reading preserves widths, viewers and the exact visibility baseline."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import Qt,QPoint,QRect
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QDockWidget,QLabel,QMainWindow,QStackedWidget,QToolBar,QWidget

from ui.work_products.panel import PAGE_DEFS, WorkProductsPanel
from core.project.product_document_sources import save_directory_selection
from tests.test_work_products_files import FakePreview, synchronous_document_scan
from tests.test_products_features_ui import FakeCanvas, FakeFileHost
from ui.work_products.template_page import TemplateFilesPage
from ui.work_products.code_map_page import CodeMapPage


class VerticalReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['vertical-reader-tests'])

    def setUp(self):
        if self.app.platformName() == 'offscreen':
            # The offscreen plugin defaults to 800x800; model a desktop that fits
            # this multi-dock fixture. Native Windows verification uses real screens.
            monitor = SimpleNamespace(availableGeometry=lambda: QRect(0, 0, 2560, 1440))
            mock = patch('ui.work_products.display_controls.QApplication.screenAt', return_value=monitor)
            mock.start()
            self.addCleanup(mock.stop)
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)
        mock = patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan)
        mock.start()
        self.addCleanup(mock.stop)
        (self.project/'README.md').write_text('# 开发设计\n正文\n',encoding='utf-8')
        save_directory_selection(str(self.project), [str(self.project)])
        for name in ('ui.work_products.doc_page.MarkdownPreview','ui.work_products.artifacts_page.MarkdownPreview',
                     'ui.pr_review_panel.MarkdownPreview'):
            mock = patch(name,FakePreview)
            mock.start()
            self.addCleanup(mock.stop)
        for name in ('ui.work_products.doc_page.run_cpu','ui.work_products.pr_loader.PrLoader.start'):
            mock = patch(name,return_value=None)
            mock.start()
            self.addCleanup(mock.stop)
        self.host = QMainWindow()
        self.host.resize(1360,900)
        self.toolbar = QToolBar('导航工具栏',self.host)
        self.toolbar.setObjectName('navigationToolbar')
        self.toolbar.addAction('工作产出')
        self.host.addToolBar(self.toolbar)
        self.host.menuBar().addMenu('文件')
        self.host.statusBar().showMessage('就绪')
        placeholder = QWidget()
        placeholder.setFixedSize(0,0)
        self.host.setCentralWidget(placeholder)
        nav = QDockWidget('导航',self.host)
        nav.setObjectName('navigationDock')
        nav.setWidget(QLabel('工作产出'))
        self.host.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea,nav)
        self.nav = nav
        center = QDockWidget('主视图',self.host)
        center.setObjectName('productsDock')
        center.setTitleBarWidget(QWidget())
        self.panel = WorkProductsPanel(self.host)
        self.panel.display.set_fill(False)  # Height-only mode preserves the original dock layout.
        self.workspace = QStackedWidget()
        self.workspace.addWidget(self.panel)
        self.workspace.addWidget(QWidget())
        center.setWidget(self.workspace)
        self.host.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea,center)
        self.host.show()
        self.host.resizeDocks([nav],[150],Qt.Orientation.Horizontal)
        self.panel.project_combo.addItem('示例项目',str(self.project))
        self.panel.project_combo.setCurrentIndex(0)
        self.panel._enter_page('design')
        self.page = self.panel._pages['design']
        self.page.file_list.setCurrentRow(0)
        QTest.qWait(25)
        self.addCleanup(self.host.close)
        self.addCleanup(self.panel.restore_file_view)

    def geometry(self,page=None):
        page = page or self.page
        return (page.splitter.sizes(),page.preview.mapTo(self.host,page.preview.rect().topLeft()).x(),
                page.preview.width(),self.nav.width())

    def enter(self):
        self.reveal()
        QTest.mouseClick(self.panel.display_controls.vertical_button,Qt.MouseButton.LeftButton)
        QTest.qWait(25)

    def reveal(self):
        controls = self.panel.display_controls
        self.host.activateWindow()
        QTest.qWait(5)
        with patch('ui.work_products.display_controls.QCursor.pos', return_value=controls.hotspot().center()):
            controls._poll()

    def test_expand_uses_height_only_and_restore_keeps_open_file_and_original_chrome(self):
        widths = self.geometry()
        size = self.host.size()
        height = self.page.preview.height()
        text = self.page.preview.text
        path = self.page._current_file
        self.enter()
        self.assertTrue(self.panel.vertical_reader.active)
        self.reveal()
        restore = self.panel.display_controls.vertical_button
        self.assertTrue(self.host.rect().contains(QRect(self.host.mapFromGlobal(restore.mapToGlobal(QPoint())),restore.size())))
        self.assertEqual(self.geometry(),widths)
        self.assertEqual(self.host.size(),size)
        self.assertGreater(self.page.preview.height(),height+100)
        self.assertLess(self.page.preview.mapTo(self.host,self.page.preview.rect().topLeft()).y(),10)
        for widget in (self.host.menuBar(),self.host.statusBar(),self.toolbar,self.panel.project_header,self.page.header,self.page.directory_picker,self.page.tabs.tabBar()):
            self.assertTrue(widget.isHidden())
        QTest.mouseClick(restore,Qt.MouseButton.LeftButton)
        QTest.qWait(25)
        self.assertFalse(self.panel.vertical_reader.active)
        self.assertEqual(self.geometry(),widths)
        self.assertEqual(self.page.preview.height(),height)
        self.assertEqual(self.page.preview.text,text)
        self.assertEqual(self.page._current_file,path)
        self.assertTrue(self.host.menuBar().isVisible())
        self.assertTrue(self.host.statusBar().isVisible())
        self.assertTrue(self.toolbar.isVisible())
        self.assertTrue(self.page.directory_picker.isVisible())

    def test_escape_and_repeated_round_trips_do_not_reveal_previously_hidden_status(self):
        self.host.statusBar().hide()
        widths = self.geometry()
        margins = self.page.layout().contentsMargins()
        for _ in range(3):
            self.enter()
            self.page.file_list.setFocus()
            QTest.keyClick(self.page.file_list,Qt.Key.Key_Escape)
            QTest.qWait(25)
            self.assertFalse(self.panel.vertical_reader.active)
            self.assertTrue(self.host.statusBar().isHidden())
            self.assertEqual(self.geometry(),widths)
            self.assertEqual(self.page.layout().contentsMargins(),margins)

    def test_navigation_and_project_switch_restore_before_changing_context(self):
        self.enter()
        self.panel._show_cards()
        self.assertFalse(self.panel.vertical_reader.active)
        self.assertTrue(self.host.menuBar().isVisible())
        self.panel._enter_page('design')
        self.enter()
        self.panel.project_combo.addItem('未选择项目','')
        self.panel.project_combo.setCurrentIndex(1)
        self.assertFalse(self.panel.vertical_reader.active)
        self.assertEqual(self.page._current_file,'')

    def test_artifact_tabs_hide_corner_button_and_restore_without_horizontal_resize(self):
        self.panel._enter_page('artifacts')
        artifacts = self.panel._pages['artifacts']
        QTest.qWait(20)
        widths = self.geometry(artifacts.doc_page)
        self.reveal()
        QTest.mouseClick(self.panel.display_controls.vertical_button,Qt.MouseButton.LeftButton)
        QTest.qWait(25)
        self.assertFalse(hasattr(artifacts, 'btn_vertical'))
        self.assertFalse(artifacts.btn_ai.isVisible())
        self.assertTrue(artifacts.tabs.tabBar().isHidden())
        self.assertEqual(self.geometry(artifacts.doc_page),widths)
        self.panel.restore_file_view()
        QTest.qWait(25)
        self.assertFalse(self.panel.display_controls.vertical_button.isChecked())
        self.assertTrue(artifacts.btn_ai.isVisible())
        self.assertFalse(hasattr(artifacts.doc_page, 'btn_vertical'))
        self.assertEqual(self.geometry(artifacts.doc_page),widths)

    def test_leaving_work_products_restores_bars_without_rebuilding_the_viewer(self):
        preview = self.page.preview
        self.enter()
        self.workspace.setCurrentIndex(1)
        QTest.qWait(20)
        self.assertFalse(self.panel.vertical_reader.active)
        self.assertTrue(self.host.menuBar().isVisible())
        self.assertIs(self.page.preview,preview)

    def test_linked_file_tab_keeps_its_viewer_instance_and_selection(self):
        linked = QWidget()
        index = self.page.tabs.addTab(linked,'设备截图.png')
        self.page.tabs.setCurrentIndex(index)
        self.enter()
        self.assertIs(self.page.tabs.currentWidget(),linked)
        self.assertFalse(hasattr(self.page, 'btn_vertical'))
        self.panel.restore_file_view()
        self.assertIs(self.page.tabs.currentWidget(),linked)
        self.assertEqual(self.page.tabs.currentIndex(),index)

    def test_fill_uses_available_dock_width_and_original_restores_columns_and_intent_guard(self):
        self.host._dock_vis_guard = False
        toggles = []
        self.nav.toggleViewAction().toggled.connect(lambda _checked: toggles.append(self.host._dock_vis_guard))
        geometry = self.geometry()
        width = self.panel.width()
        size = self.host.size()
        self.reveal()
        QTest.mouseClick(self.panel.display_controls.fill_button,Qt.MouseButton.LeftButton)
        QTest.qWait(30)
        self.assertTrue(self.nav.isHidden())
        self.assertGreater(self.panel.width(), width + 100)
        self.assertEqual(self.host.size(), size)
        self.reveal()
        QTest.mouseClick(self.panel.display_controls.fill_button,Qt.MouseButton.LeftButton)
        QTest.qWait(30)
        self.assertTrue(self.nav.isVisible())
        self.assertEqual(self.geometry(), geometry)
        self.assertTrue(toggles and all(toggles))
        self.assertFalse(self.host._dock_vis_guard)

    def test_home_cards_fill_the_right_edge_and_original_keeps_their_original_width(self):
        self.panel._show_cards()
        self.host.resize(1800, 900)
        self.panel.display.set_fill(True)
        QTest.qWait(30)
        self.assertGreater(self.panel.cards[0].width(), 260)
        last = self.panel.cards_grid.itemAtPosition(0, 2).widget()
        right = self.panel.cards_page.width() - self.panel.cards_page.layout().contentsMargins().right()
        self.assertLessEqual(abs(last.geometry().right() + 1 - right), 2)
        self.panel.display.set_fill(False)
        QTest.qWait(30)
        self.assertEqual([card.width() for card in self.panel.cards], [260] * len(PAGE_DEFS))

    def test_public_vertical_control_works_on_home_templates_and_map_without_recreating_views(self):
        self.panel._show_cards()
        self.panel.display_controls.vertical_button.click()
        self.assertTrue(self.panel.vertical_reader.active)
        self.assertIs(self.panel.vertical_reader.target, self.panel.stack)
        self.panel.display_controls.vertical_button.click()
        with patch('ui.work_products.template_page.TemplateFilesPage',
                   side_effect=lambda **kwargs: TemplateFilesPage(**kwargs, editor_factory=FakeFileHost)):
            self.panel._enter_page('templates')
        template = self.panel._pages['templates']
        editor = template.editor
        editor.draft = 'keep this draft'
        widths = template.splitter.sizes()
        self.panel.display_controls.vertical_button.click()
        QTest.qWait(20)
        self.reveal()
        self.assertTrue(self.panel.display_controls.isVisible())
        self.assertTrue(template.status.isHidden())
        self.assertTrue(template.tabs.tabBar().isHidden())
        self.assertEqual(template.splitter.sizes(), widths)
        self.panel.restore_file_view()
        self.assertIs(template.editor, editor)
        self.assertEqual(editor.draft, 'keep this draft')
        with patch('ui.work_products.code_map_page.CodeMapPage',
                   side_effect=lambda **kwargs: CodeMapPage(**kwargs, canvas_factory=FakeCanvas)), \
                patch('ui.work_products.code_map_page.run_cpu', return_value=None):
            self.panel._enter_page('code_map')
        page = self.panel._pages['code_map']
        canvas = page.canvas
        page._focus = 'retained-region'
        self.panel.display_controls.vertical_button.click()
        self.assertTrue(page.header.isHidden())
        self.assertTrue(page.scope.isHidden())
        self.assertTrue(page.breadcrumbs.isHidden())
        self.panel.restore_file_view()
        self.assertIs(page.canvas, canvas)
        self.assertEqual(page._focus, 'retained-region')
        self.assertTrue(page.header.isVisible())

    def test_horizontal_restore_preserves_vertical_mode_and_restores_only_docks(self):
        self.panel.display.set_fill(True)
        QTest.qWait(20)
        self.panel.display_controls.vertical_button.click()
        self.assertTrue(self.host.menuBar().isHidden())
        self.assertTrue(self.nav.isHidden())
        self.reveal()
        QTest.mouseClick(self.panel.display_controls.fill_button,Qt.MouseButton.LeftButton)
        QTest.qWait(20)
        self.assertTrue(self.panel.vertical_reader.active)
        self.assertTrue(self.panel.display_controls.vertical_button.isChecked())
        self.assertTrue(self.host.menuBar().isHidden())
        self.assertTrue(self.toolbar.isHidden())
        self.assertTrue(self.nav.isVisible())

    def test_fill_and_vertical_are_independent_in_either_order(self):
        controls = self.panel.display_controls
        for first in ('fill', 'vertical'):
            with self.subTest(first=first):
                self.panel.restore_file_view()
                self.panel.display.set_fill(False)
                buttons = {'fill': controls.fill_button, 'vertical': controls.vertical_button}
                second = 'vertical' if first == 'fill' else 'fill'
                buttons[first].click()
                QTest.qWait(10)
                buttons[second].click()
                QTest.qWait(10)
                self.assertTrue(self.panel.display.fill)
                self.assertTrue(self.panel.vertical_reader.active)
                self.assertTrue(self.nav.isHidden())
                self.assertTrue(self.toolbar.isHidden())
                buttons[first].click()
                QTest.qWait(10)
                self.assertEqual(self.panel.display.fill, first != 'fill')
                self.assertEqual(self.panel.vertical_reader.active, first != 'vertical')
                self.assertEqual(self.toolbar.isHidden(), first != 'vertical')
                buttons[second].click()
                QTest.qWait(10)
                self.assertFalse(self.panel.display.fill)
                self.assertFalse(self.panel.vertical_reader.active)
                self.assertTrue(self.toolbar.isVisible())

    def test_leaving_fill_restores_other_docks_and_coming_back_reapplies_the_selected_mode(self):
        original = self.nav.width()
        self.panel.display.set_fill(True)
        QTest.qWait(20)
        self.assertTrue(self.nav.isHidden())
        self.workspace.setCurrentIndex(1)
        QTest.qWait(20)
        self.assertFalse(self.panel.display.active)
        self.assertTrue(self.nav.isVisible())
        self.assertEqual(self.nav.width(), original)
        self.workspace.setCurrentIndex(0)
        QTest.qWait(20)
        self.assertTrue(self.panel.display.active)
        self.assertTrue(self.nav.isHidden())

    def test_icons_have_no_layout_row_and_hide_only_after_pointer_leaves(self):
        controls = self.panel.display_controls
        controls.poll_timer.stop()
        controls.dismiss()
        controls.hide_timer.setInterval(60)
        self.assertEqual(controls.HIDE_DELAY_MS, 15_000)
        self.assertEqual(self.panel.scroll.mapTo(self.panel, QPoint()).y(), 0)
        self.assertFalse(hasattr(self.panel, 'display_mode'))
        self.assertTrue(controls.isHidden())
        hotspot = controls.hotspot()
        self.assertTrue(QRect(self.page.preview.mapToGlobal(QPoint()), self.page.preview.size()).contains(hotspot))
        focus = self.page.file_list
        focus.setFocus()
        self.reveal()
        self.assertTrue(controls.isVisible())
        self.assertIs(self.app.focusWidget(), focus)
        self.assertFalse(controls.hide_timer.isActive())
        QTest.qWait(80)
        self.assertTrue(controls.isVisible())  # Hovering never starts the countdown.
        with patch('ui.work_products.display_controls.QCursor.pos', return_value=hotspot.topLeft() - QPoint(50, 50)):
            controls._poll()
            self.assertTrue(controls.hide_timer.isActive())
            QTest.qWait(25)
            self.reveal()
            self.assertFalse(controls.hide_timer.isActive())
            QTest.qWait(80)
            self.assertTrue(controls.isVisible())
            controls._poll()
            QTest.qWait(90)
            self.assertTrue(controls.isHidden())
        for button in (controls.fill_button, controls.vertical_button):
            self.assertEqual(button.text(), '')
            self.assertFalse(button.icon().isNull())
            self.assertTrue(button.accessibleName())
            self.assertGreater(button.grab().toImage().pixelColor(1, 1).alpha(), 0)
        self.assertTrue(controls.testAttribute(Qt.WidgetAttribute.WA_TranslucentBackground))
        self.assertTrue(controls.windowFlags() & Qt.WindowType.WindowDoesNotAcceptFocus)

    def test_overlay_follows_editor_and_disappears_on_page_leave_or_deactivation(self):
        controls = self.panel.display_controls
        controls.poll_timer.stop()
        self.reveal()
        first = controls.pos()
        self.host.resize(1680, 960)
        QTest.qWait(25)
        self.reveal()
        self.assertNotEqual(controls.pos(), first)
        self.assertTrue(controls.isVisible())
        with patch.object(self.host, 'isActiveWindow', return_value=False), \
                patch.object(controls, 'isActiveWindow', return_value=False):
            controls._poll()
        self.assertTrue(controls.isHidden())
        self.reveal()
        self.workspace.setCurrentIndex(1)
        self.assertTrue(controls.isHidden())
        self.assertFalse(controls.poll_timer.isActive())
        self.assertFalse(controls.hide_timer.isActive())

    def test_overlay_stays_within_visible_screen_when_fullscreen_content_extends_below_it(self):
        controls = self.panel.display_controls
        bounds = controls._bounds()
        screen = QRect(bounds.left(), bounds.top(), bounds.width(), bounds.height() - 80)
        monitor = SimpleNamespace(availableGeometry=lambda: screen)
        with patch('ui.work_products.display_controls.QApplication.screenAt', return_value=monitor):
            self.assertTrue(screen.contains(controls.hotspot()))
            self.assertTrue(screen.contains(QRect(controls.pos(), controls.size())))


if __name__=='__main__':
    unittest.main()
