"""Height-only reading preserves widths, viewers and the exact visibility baseline."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import Qt,QPoint,QRect
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QDockWidget,QLabel,QMainWindow,QToolBar,QWidget

from ui.work_products.panel import WorkProductsPanel
from core.project.product_document_sources import save_directory_selection
from tests.test_work_products_files import FakePreview, synchronous_document_scan


class VerticalReaderTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['vertical-reader-tests'])

    def setUp(self):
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
        self.toolbar.addAction('工作产出')
        self.host.addToolBar(self.toolbar)
        self.host.menuBar().addMenu('文件')
        self.host.statusBar().showMessage('就绪')
        placeholder = QWidget()
        placeholder.setFixedSize(0,0)
        self.host.setCentralWidget(placeholder)
        nav = QDockWidget('导航',self.host)
        nav.setWidget(QLabel('工作产出'))
        self.host.addDockWidget(Qt.DockWidgetArea.LeftDockWidgetArea,nav)
        self.nav = nav
        center = QDockWidget('主视图',self.host)
        center.setTitleBarWidget(QWidget())
        self.panel = WorkProductsPanel(self.host)
        center.setWidget(self.panel)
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
        QTest.mouseClick(self.page.btn_vertical,Qt.MouseButton.LeftButton)
        QTest.qWait(25)

    def test_expand_uses_height_only_and_restore_keeps_open_file_and_original_chrome(self):
        widths = self.geometry()
        size = self.host.size()
        height = self.page.preview.height()
        text = self.page.preview.text
        path = self.page._current_file
        self.enter()
        self.assertTrue(self.panel.vertical_reader.active)
        restore = self.panel.vertical_reader.restore_button
        self.assertTrue(self.host.rect().contains(QRect(restore.mapTo(self.host,QPoint()),restore.size())))
        self.assertEqual(self.geometry(),widths)
        self.assertEqual(self.host.size(),size)
        self.assertGreater(self.page.preview.height(),height+100)
        self.assertLess(self.page.preview.mapTo(self.host,self.page.preview.rect().topLeft()).y(),10)
        for widget in (self.host.menuBar(),self.host.statusBar(),self.toolbar,self.panel.project_header,self.page.header,self.page.directory_picker,self.page.tabs.tabBar()):
            self.assertTrue(widget.isHidden())
        QTest.mouseClick(self.panel.vertical_reader.restore_button,Qt.MouseButton.LeftButton)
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
        QTest.mouseClick(artifacts.btn_vertical,Qt.MouseButton.LeftButton)
        QTest.qWait(25)
        self.assertTrue(artifacts.btn_vertical.isHidden())
        self.assertTrue(artifacts.tabs.tabBar().isHidden())
        self.assertEqual(self.geometry(artifacts.doc_page),widths)
        self.panel.restore_file_view()
        QTest.qWait(25)
        self.assertTrue(artifacts.btn_vertical.isVisible())
        self.assertTrue(artifacts.doc_page.btn_vertical.isHidden())
        self.assertEqual(self.geometry(artifacts.doc_page),widths)

    def test_leaving_work_products_restores_bars_without_rebuilding_the_viewer(self):
        preview = self.page.preview
        self.enter()
        self.panel.hide()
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
        self.assertTrue(self.page.btn_vertical.isHidden())
        self.panel.restore_file_view()
        self.assertIs(self.page.tabs.currentWidget(),linked)
        self.assertEqual(self.page.tabs.currentIndex(),index)


if __name__=='__main__':
    unittest.main()
