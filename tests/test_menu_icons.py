"""Native menu bars retain titles while popup actions keep their line icons."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
import unittest
from PyQt6.QtGui import QAction,QKeySequence
from PyQt6.QtWidgets import QApplication,QMainWindow,QMenu,QToolBar
from ui.components.menu_icons import decorate_menu,install_menu_icons,menu_icon
from ui.theme import apply_theme


class MenuIconTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        install_menu_icons(cls.app)

    def window(self):
        window = QMainWindow()
        window.resize(650,180)
        self.addCleanup(window.deleteLater)
        return window

    def test_real_menubar_show_and_theme_switch_keep_all_titles(self):
        window = self.window()
        titles = ['文件(&F)','视图(&V)','工具(&T)','帮助(&H)']
        menus = [window.menuBar().addMenu(title) for title in titles]
        for menu in menus:
            menu.addAction('打开项目')
        for theme in ('light','dark','light'):
            apply_theme(self.app,theme,persist=False)
            window.show()
            window.ensurePolished()
            window.grab()  # Real native painting; no event pumping or WebEngine.
            self.assertEqual([action.text() for action in window.menuBar().actions()],titles)
            self.assertTrue(all(action.icon().isNull() for action in window.menuBar().actions()))
            self.assertTrue(all(not menu.actions()[0].icon().isNull() for menu in menus))
            window.hide()

    def test_popup_submenu_icons_and_action_contract_are_preserved(self):
        window = self.window()
        menu = window.menuBar().addMenu('视图(&V)')
        submenu = menu.addMenu('主题')
        action = submenu.addAction('暗色')
        action.setCheckable(True)
        action.setChecked(True)
        action.setData('project-data')
        action.setShortcut(QKeySequence('Ctrl+D'))
        triggered = []
        action.triggered.connect(triggered.append)
        decorate_menu(menu,normalize=True)
        self.assertTrue(menu.menuAction().icon().isNull())
        self.assertFalse(submenu.menuAction().icon().isNull())
        self.assertFalse(action.icon().isNull())
        self.assertEqual(action.text(),'暗色')
        self.assertEqual(action.data(),'project-data')
        self.assertEqual(action.shortcut(),QKeySequence('Ctrl+D'))
        self.assertTrue(action.isChecked())
        action.trigger()
        self.assertEqual(triggered,[False])

    def test_decorated_popup_moved_to_menubar_removes_only_automatic_icon(self):
        window = self.window()
        parent = QMenu('弹出菜单',window)
        submenu = parent.addMenu('帮助')
        decorate_menu(parent)
        self.assertFalse(submenu.icon().isNull())
        parent.removeAction(submenu.menuAction())
        window.menuBar().addMenu(submenu)
        self.assertTrue(submenu.icon().isNull())
        self.assertEqual(submenu.title(),'帮助')

    def test_toolbar_shared_actions_and_dynamic_menu_titles_keep_presentation(self):
        window = self.window()
        toolbar = QToolBar(window)
        window.addToolBar(toolbar)
        action = QAction(menu_icon('refresh'),'刷新项目',window)
        toolbar.addAction(action)
        key = action.icon().cacheKey()
        menu = window.menuBar().addMenu('工具(&T)')
        menu.addAction(action)
        menu.setTitle('工具与窗口(&T)')
        menu.addAction('新增动态项')
        decorate_menu(menu,normalize=True)
        self.assertTrue(menu.icon().isNull())
        self.assertEqual(menu.title(),'工具与窗口(&T)')
        self.assertEqual(action.icon().cacheKey(),key)
        self.assertEqual(action.text(),'刷新项目')


if __name__=='__main__':
    unittest.main()
