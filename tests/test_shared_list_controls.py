"""Real Qt interaction checks for the shared list editor and two-line delegates."""
import os
from unittest import TestCase

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor
from PyQt6.QtTest import QTest
from ui.components.plugin_dialogs import create_plugin_insert_dialog
from ui.components.step_ai_view_dialog import StepAIViewDialog
from ui.widgets.described_item_delegate import configure_described_list
from ui.widgets.line_items_editor import LineItemsEditor
from ui.widgets.list_style import configure_navigation_list
from ui.widgets.qt import (QApplication, QDialog, QListWidget, QListWidgetItem, QPushButton,
                           QStyle, QStyleOptionViewItem, QVBoxLayout)
from ui.widgets.theme import apply_theme


class SharedListControlsTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['shared-list-tests'])

    def assert_separate_rows(self, view, minimum):
        first, second = (view.visualItemRect(view.item(i)) for i in range(2))
        self.assertGreaterEqual(first.height(), minimum)
        self.assertGreaterEqual(second.top() - first.bottom() - 1, 4)
        self.assertIsNone(view.itemAt(first.center().x(), first.bottom() + 2))

    def test_task_sections_keep_title_and_token_count_separate_after_refresh(self):
        self.addCleanup(apply_theme, self.app, 'light', persist=False)
        dialog = StepAIViewDialog()
        self.addCleanup(dialog.close)
        dialog.resize(dialog.minimumSize())
        view = dialog.part_list
        dialog.show()
        for theme in ('light', 'dark'):
            apply_theme(self.app, theme, persist=False)
            font = view.font()
            font.setPixelSize(23)
            view.setFont(font)
            dialog.set_step('回归测试', 2, [
                dict(label='① 步骤正文（核心任务）', tokens=12500, text='正文'),
                dict(label='② 任务列表（AI 版）', tokens=0, text='', hint='没有待处理的任务'),
            ])
            self.app.processEvents()
            self.assert_separate_rows(view, max(52, view.fontMetrics().height() * 2))
            self.assertEqual(view.item(0).text(), '① 步骤正文（核心任务）')
            self.assertEqual(view.item(0).data(Qt.ItemDataRole.AccessibleDescriptionRole), '12.5K tok')
            self.assertFalse(view.horizontalScrollBar().isVisible())
            self.assertEqual(dialog.current_text(), '正文')
            QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton,
                             pos=view.visualItemRect(view.item(1)).center())
            self.assertEqual(dialog.current_text(), '没有待处理的任务')
            QTest.keyClick(view, Qt.Key.Key_Up)
            self.assertEqual(dialog.current_text(), '正文')

    def test_theme_spaces_dynamic_rows_and_preserves_custom_layouts(self):
        self.addCleanup(apply_theme, self.app, 'light', persist=False)
        plain, nav, custom, grid = (QListWidget() for _ in range(4))
        configure_navigation_list(nav)
        custom.setSpacing(6)
        grid.setViewMode(QListWidget.ViewMode.IconMode)
        for view in (plain, nav, custom, grid):
            self.addCleanup(view.close)
            view.show()
        for theme in ('light', 'dark', 'light'):
            apply_theme(self.app, theme, persist=False)
            for view in (plain, nav):
                view.clear()
                view.addItems(['第一项', '第二项', '标题\n第二行内容'])
                view.doItemsLayout()
                self.assert_separate_rows(view, view.fontMetrics().height() + 20)
                self.assertGreater(view.sizeHintForRow(2), view.sizeHintForRow(0))
            self.assertGreater(nav.sizeHintForRow(0), plain.sizeHintForRow(0))
            self.assertEqual(custom.spacing(), 6)
            self.assertEqual(grid.spacing(), 0)

    def test_bulk_list_and_individual_edits_share_the_same_text(self):
        editor = LineItemsEditor()
        original = 'repo-a\n\nrepo-b\n'
        editor.setPlainText(original)
        self.assertIs(editor.stack.currentWidget(), editor.text)
        self.assertIs(editor.focusProxy(), editor.text)
        editor.bulk.click()
        self.assertEqual(editor.items.count(), 2)
        editor.bulk.click()
        editor.bulk.click()
        self.assertEqual(editor.toPlainText(), original)
        editor.items.item(1).setText('repo-with-space example')
        editor.entry.setText('repo-c')
        editor.add.click()
        editor._move(2, 0)
        self.assertEqual(editor.toPlainText(), 'repo-c\nrepo-a\nrepo-with-space example')
        editor.remove.click()
        self.assertEqual(editor.toPlainText(), 'repo-a\nrepo-with-space example')
        editor.bulk.click()
        editor.text.setPlainText('one\ntwo\nthree')
        editor.bulk.click()
        self.assertEqual([editor.items.item(i).text() for i in range(3)], ['one', 'two', 'three'])
        editor.clear()
        self.assertFalse(editor.empty.isHidden())
        self.assertFalse(editor.remove.isEnabled())

    def test_enter_adds_an_item_not_saving_the_dialog(self):
        dialog = QDialog()
        self.addCleanup(dialog.close)
        layout = QVBoxLayout(dialog)
        items = LineItemsEditor()
        layout.addWidget(items)
        save = QPushButton('保存')
        save.setDefault(True)
        save.clicked.connect(dialog.accept)
        layout.addWidget(save)
        dialog.show()
        items.bulk.click()
        items.entry.setFocus()
        self.app.processEvents()
        items.entry.setText('repo-a')
        QTest.keyClick(items.entry, Qt.Key.Key_Return)
        self.assertTrue(dialog.isVisible())
        self.assertEqual(items.toPlainText(), 'repo-a')

    def test_add_plugin_sidebar_keeps_rows_separate_and_keyboard_navigation(self):
        dialog = create_plugin_insert_dialog(plugin_name='loopref')
        self.addCleanup(dialog.close)
        view = dialog.template_list
        dialog.show()
        try:
            for name in ('light', 'dark'):
                with self.subTest(theme=name):
                    theme = apply_theme(self.app, name, persist=False)
                    self.app.setActiveWindow(dialog)
                    view.setFocus()
                    self.app.processEvents()
                    self.assertTrue(view.hasFocus())
                    self.assertEqual(view.currentItem().text(), 'loopref')
                    rect = view.visualItemRect(view.currentItem())
                    below = view.visualItemRect(view.item(view.currentRow() + 1))
                    self.assertGreaterEqual(rect.height(), 38)
                    self.assertGreaterEqual(below.top() - rect.bottom() - 1, 4)
                    pixmap = view.viewport().grab()
                    image, dpr = pixmap.toImage(), pixmap.devicePixelRatio()
                    for y in range(rect.top() + 6, rect.bottom() - 5):
                        self.assertEqual(image.pixelColor(round((rect.right() - 20) * dpr), round(y * dpr)),
                                         QColor(theme.badge_info_bg))
            QTest.keyClick(view, Qt.Key.Key_Down)
            self.assertEqual(view.currentItem().text(), 'gitbash')
            self.assertIn('command', dialog.collect_values())
        finally:
            apply_theme(self.app, 'light', persist=False)

    def test_two_line_selection_is_one_tint_and_checkbox_click_hits_the_painted_mark(self):
        view = QListWidget()
        self.addCleanup(view.close)
        view.resize(320, 178)
        role = Qt.ItemDataRole.UserRole + 1
        configure_described_list(view, description_role=role)
        for title in ('A', 'B'):
            item = QListWidgetItem(title)
            item.setCheckState(Qt.CheckState.Unchecked)
            item.setData(role, 'Supporting line')
            view.addItem(item)
        view.setCurrentRow(0)
        view.show()
        try:
            for name in ('light', 'dark'):
                theme = apply_theme(self.app, name, persist=False)
                self.app.processEvents()
                item = view.item(0)
                rect = view.visualItemRect(item)
                pixmap = view.viewport().grab()
                image, dpr = pixmap.toImage(), pixmap.devicePixelRatio()
                for y in (rect.top() + 11, rect.bottom() - 11):
                    self.assertEqual(image.pixelColor(round((rect.right() - 16) * dpr), round(y * dpr)),
                                     QColor(theme.badge_info_bg))
            opt = QStyleOptionViewItem()
            opt.initFrom(view)
            opt.widget = view
            opt.rect = rect
            opt = view.itemDelegate()._title_option(opt, view.indexFromItem(item))
            mark = view.style().subElementRect(QStyle.SubElement.SE_ItemViewItemCheckIndicator, opt, view)
            self.assertTrue(mark.isValid())
            QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=mark.center())
            self.assertEqual(item.checkState(), Qt.CheckState.Checked)
        finally:
            apply_theme(self.app, 'light', persist=False)
