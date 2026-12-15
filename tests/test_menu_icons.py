"""Popup rows render on one grid without mutating shared Qt actions."""
import os
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QAction, QActionGroup, QColor, QKeySequence
from PyQt6.QtWidgets import (QApplication, QLineEdit, QListWidget, QMainWindow, QMenu, QTreeWidget,
                             QTreeWidgetItem, QToolBar)

from ui.widgets.menu_icons import menu_entry, menu_icon
from ui.widgets.popup_menu_style import ICON_LEFT, ICON_SIZE, ROW_HEIGHT
from ui.widgets.theme import apply_theme


class MenuIconTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['menu-icons-test'])

    def setUp(self):
        apply_theme(self.app, 'light', persist=False)

    def window(self):
        window = QMainWindow()
        window.resize(650, 180)
        self.addCleanup(window.close)
        return window

    @staticmethod
    def render(menu):
        menu.ensurePolished()
        menu.resize(menu.sizeHint())
        return menu.grab().toImage()

    def test_real_menubar_keeps_titles_across_theme_switch(self):
        window = self.window()
        titles = ['文件(&F)', '视图(&V)', '工具(&T)', '帮助(&H)']
        menus = [window.menuBar().addMenu(title) for title in titles]
        for menu in menus:
            menu.addAction('打开项目')
        for theme in ('light', 'dark', 'light'):
            apply_theme(self.app, theme, persist=False)
            window.show()
            window.grab()
            self.assertEqual([a.text() for a in window.menuBar().actions()], titles)
            self.assertTrue(all(a.icon().isNull() for a in window.menuBar().actions()))
            window.hide()

    def test_menu_paints_semantic_icons_at_fixed_x_even_for_shared_actions(self):
        window = self.window()
        toolbar = QToolBar(window)
        window.addToolBar(toolbar)
        shared = QAction(menu_icon('refresh'), '📱 手机协作…', window)
        toolbar.addAction(shared)
        original_icon = shared.icon().cacheKey()
        menu = window.menuBar().addMenu('视图(&V)')
        menu.addAction(shared)
        theme_menu = menu.addMenu('主题')
        show = menu.addAction('切换左侧导航栏')
        show.setCheckable(True)
        show.setChecked(True)
        show.setShortcut(QKeySequence('Ctrl+B'))
        menu.addSeparator()
        scan = menu.addAction('扫描项目')
        scan.setEnabled(False)
        painted = []
        for theme in ('light', 'dark'):
            current = apply_theme(self.app, theme, persist=False)
            def glyph(_painter, rect, kind, color):
                painted.append((rect, kind, color.name()))
            with patch('ui.widgets.popup_menu_style.draw_menu_glyph', side_effect=glyph):
                image = self.render(menu)
            self.assertFalse(image.isNull())
            row_actions = [shared, theme_menu.menuAction(), show, scan]
            icons = [(rect, kind, color) for rect, kind, color in painted if rect.width() == ICON_SIZE]
            self.assertEqual([kind for _, kind, _ in icons], ['phone', 'sun', 'sidebar', 'search'])
            self.assertEqual(icons[-1][2], QColor(current.text_muted).name())
            for (rect, _kind, _color), action in zip(icons, row_actions):
                row = menu.actionGeometry(action)
                self.assertEqual(rect.x() - row.x(), ICON_LEFT)
                self.assertEqual(rect.center().y(), row.center().y())
                self.assertGreaterEqual(row.height(), ROW_HEIGHT)
                self.assertEqual(menu.actionAt(row.center()), action)
            self.assertIn('checked', [kind for _, kind, _ in painted])
            self.assertIn('chevron_right', [kind for _, kind, _ in painted])
            painted.clear()
        self.assertEqual(shared.text(), '📱 手机协作…')
        self.assertEqual(shared.icon().cacheKey(), original_icon)
        self.assertTrue(show.isChecked())
        self.assertEqual(show.shortcut(), QKeySequence('Ctrl+B'))
        selected = []
        show.triggered.connect(selected.append)
        show.trigger()
        self.assertEqual(selected, [False])

    def test_radio_state_does_not_replace_light_and_dark_icons(self):
        menu = QMenu()
        group = QActionGroup(menu)
        for text in ('亮色', '暗色'):
            action = menu.addAction(text)
            action.setCheckable(True)
            group.addAction(action)
        menu.actions()[0].setChecked(True)
        with patch('ui.widgets.popup_menu_style.draw_menu_glyph') as glyph:
            self.render(menu)
        self.assertEqual([call.args[2] for call in glyph.call_args_list], ['sun', 'radio_on', 'moon', 'radio_off'])

    def test_action_ids_take_precedence_and_dynamic_labels_are_not_stripped(self):
        menu = QMenu()
        action = menu.addAction('复制插件内容')
        action.setData('copy_content')
        self.assertEqual(menu_entry(action, menu, action.text()), ('copy', action.text()))
        action = menu.addAction('📁 源码资料')
        action.setProperty('menuIconKind', 'folder')
        action.setProperty('menuLiteralLabel', True)
        self.assertEqual(menu_entry(action, menu, action.text()), ('folder', '📁 源码资料'))
        self.assertEqual(menu_entry(None, menu, '✓ 已完成'), ('check', '已完成'))
        self.assertEqual(menu_entry(None, menu, '📱 手机协作…'), ('phone', '手机协作…'))

    def test_standard_edit_context_menu_and_plugin_catalog_use_semantic_icons(self):
        from core.md_plugins.templates import TEMPLATES
        from ui.components.plugin_menu import add_plugin_menu_item

        editor = QLineEdit('text')
        menu = editor.createStandardContextMenu()
        with patch('ui.widgets.popup_menu_style.draw_menu_glyph') as glyph:
            self.render(menu)
        kinds = {call.args[2] for call in glyph.call_args_list}
        self.assertTrue({'undo', 'redo', 'cut', 'copy', 'paste', 'delete', 'select'} <= kinds)
        plugins = QMenu()
        for plugin in TEMPLATES:
            action = add_plugin_menu_item(plugins, plugin)
            self.assertNotEqual(menu_entry(action, plugins, action.text())[0], 'item', plugin.name)

    def test_standard_lists_share_a_medium_row_height_without_resizing_trees(self):
        views = [QListWidget() for _ in range(3)]
        for view, name in zip(views, ('standard', 'graphNavigation', 'pluginList')):
            view.setObjectName(name)
            view.addItems(['第一项', '第二项'])
            view.ensurePolished()
        heights = [view.sizeHintForRow(0) for view in views]
        self.assertEqual(heights, [heights[0]] * len(views))
        self.assertGreaterEqual(heights[0], 26)
        self.assertLessEqual(heights[0], 40)
        tree = QTreeWidget()
        QTreeWidgetItem(tree, ['第一项'])
        tree.ensurePolished()
        self.assertGreaterEqual(tree.sizeHintForRow(0), 26)
        self.assertLessEqual(tree.sizeHintForRow(0), heights[0])


if __name__ == '__main__':
    unittest.main()
