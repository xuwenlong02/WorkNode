"""Exercise real desktop widgets with isolated preferences and plugin roots."""
import json
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import QCoreApplication, QEvent, Qt
from PyQt6.QtWidgets import QApplication, QLabel

from config.settings import load_settings
from core.workbench_plugins import PluginRegistry
from ui import i18n
from ui.ai_config_dialog import AIConfigDialog
from ui.components.nav_sidebar import NAV_ITEMS, NavSidebar
from ui.main_window import MainWindow
from ui.settings_panel import SettingsPanel
from ui.workbench_plugins import PluginRuntime


class DesktopLanguageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.enterContext(patch.dict(os.environ, WORKNODE_DATA_DIR=folder.name))
        self.enterContext(patch('config.settings.SETTINGS_FILE', str(self.root / 'settings.json')))
        self.enterContext(patch.object(SettingsPanel, '_apply_theme'))
        i18n.apply_language(self.app, 'zh-CN')
        self.addCleanup(i18n.apply_language, self.app, 'zh-CN')
        self.addCleanup(QCoreApplication.sendPostedEvents, None, QEvent.Type.DeferredDelete)

    def test_display_language_precedence(self):
        resolve = i18n.resolve_language
        self.assertEqual(resolve('ja', ['de-DE']), 'ja')
        for tag in ('zh_TW', 'zh-Hant', 'zh-Hant-HK', 'zh-MO'):
            self.assertEqual(resolve('system', [tag]), 'zh-TW')
        for tag in ('zh-Hans', 'zh-SG', 'zh-Hans-HK', 'zh-CN'):
            self.assertEqual(resolve('system', [tag]), 'zh-CN')
        self.assertEqual(resolve('system', ['es', 'fr-CA', 'ja']), 'fr')
        self.assertEqual(resolve('unknown', ['ko_KR']), 'ko')
        self.assertEqual(resolve('system', ['es']), 'en')

    def test_catalogs_cover_the_same_keys_and_preserve_placeholders(self):
        fields = re.compile(r'\{\{\w+\}\}|\{\w+\}|%s').findall
        identifiers = re.compile(r'\b(?:[a-zA-Z0-9]+_[a-zA-Z0-9_]+|[a-zA-Z0-9_./-]+\.(?:exe|py|md|js|yaml|json|toml)|https?://\S+)\b').findall
        keys = None
        for code in i18n.LANGUAGES:
            if code == 'zh-CN':
                continue
            path = Path(i18n.__file__).with_name(code + '.json')
            catalog = json.loads(path.read_text(encoding='utf-8'))
            if keys is None:
                keys = catalog.keys()
            self.assertEqual(keys, catalog.keys(), code)
            for key, value in catalog.items():
                self.assertTrue(value.strip(), (code, key))
                self.assertNotIn('⁇', value, (code, key))
                self.assertCountEqual(fields(key), fields(value), (code, key))
                for identifier in identifiers(key):
                    self.assertIn(identifier, value, (code, key))

    def test_preferences_search_and_restart(self):
        (self.root / 'settings.json').write_text('{"theme":"dark"}', encoding='utf-8')
        panel = SettingsPanel()
        self.addCleanup(panel.deleteLater)
        self.assertEqual(panel.language_combo.currentData(), 'system')
        self.assertEqual(panel.language_combo.count(), 8)
        panel.search.setText('MCP')
        self.assertEqual(panel.stack.currentIndex(), 1)
        panel.search.setText('xyz_nonexistent')
        self.assertIs(panel.stack.currentWidget(), panel.empty)
        panel.search.setText('language')
        self.assertEqual(panel.stack.currentIndex(), 0)
        panel.personal_org_edit.setText('工作台')
        panel._insert_env('TEST', '保存')
        for code in i18n.LANGUAGES:
            panel.language_combo.setCurrentIndex(panel.language_combo.findData(code))
            panel.save_button.click()
            self.assertEqual(load_settings().language, code)
            self.assertEqual(i18n.language.code, code)
            self.assertEqual(panel.nav.item(0).text(), i18n.tr('常用设置'))
            self.assertEqual(panel.save_button.text(), i18n.tr('保存设置'))
            self.assertEqual(panel.personal_org_edit.text(), '工作台')
        reopened = SettingsPanel()
        self.addCleanup(reopened.deleteLater)
        self.assertEqual(reopened.language_combo.currentData(), 'de')
        self.assertEqual(reopened.theme_combo.currentData(), 'dark')
        self.assertEqual(reopened.env_table.item(0, 1).text(), '保存')
        reopened.language_combo.setCurrentIndex(0)
        reopened.save_button.click()
        self.assertEqual(load_settings().language, 'system')

    def test_pinned_settings_and_overridden_caption(self):
        nav = NavSidebar()
        self.addCleanup(nav.deleteLater)
        nav.set_items([*NAV_ITEMS[:-1], *((str(i), str(i), '+') for i in range(50)), NAV_ITEMS[-1]])
        nav.resize(175, 320)
        nav.setAttribute(Qt.WidgetAttribute.WA_DontShowOnScreen)
        nav.show()
        nav.menu_list.scrollToBottom()
        self.assertGreater(nav.settings_button.y(), nav.menu_list.geometry().bottom())
        nav.settings_button.click()
        self.assertEqual(nav.menu_list.currentRow(), 53)
        self.assertTrue(nav.settings_button.isChecked())
        nav.toggle()
        label = i18n.bind(QLabel(), '工作台')
        label.setText('我的笔记')
        i18n.apply_language(self.app, 'en')
        self.assertEqual(nav.settings_button.toolTip(), 'Settings')
        self.assertEqual(label.text(), '我的笔记')

    def test_window_switch_preserves_page_and_draft(self):
        registry = PluginRegistry(self.root / 'plugins', self.root / 'mcp', self.root / 'lessons')
        runtime = PluginRuntime(registry=registry)
        self.addCleanup(runtime.deleteLater)
        self.addCleanup(runtime.poll.stop)
        self.addCleanup(runtime.timer.stop)
        with patch('ui.main_window.PluginRuntime', return_value=runtime), \
                patch('ui.main_window.ProjectPickerPage.refresh'), \
                patch('ui.main_window.DesktopToast'), patch.object(MainWindow, '_load_layout'):
            window = MainWindow()
            self.addCleanup(window.deleteLater)
            window.plugin_designer.request.goal.setPlainText('工作台')
            window.nav_sidebar.settings_button.click()
            panel = window.settings_panel
            panel.language_combo.setCurrentIndex(panel.language_combo.findData('en'))
            panel.save_button.click()
            self.assertIs(window.stacked_widget.currentWidget(), panel)
            self.assertEqual(window.menuBar().actions()[0].text(), '&File')
            self.assertEqual(window.menu_list.item(0).text(), 'Workbench')
            self.assertIn('Settings', window._page_actions['settings'].text())
            self.assertNotIn(window._page_actions['settings'], window.toolbar.actions())
            self.assertIn('Home', window.project_tabs.tabText(0))
            self.assertIn('Search', window.project_picker._search.placeholderText())
            window._page_actions['design'].trigger()
            self.assertIs(window.stacked_widget.currentWidget(), window.plugin_designer)
            self.assertEqual(window.plugin_designer.request.goal.toPlainText(), '工作台')
            self.assertEqual(window.plugin_designer.tabs.tabText(0), i18n.tr('需求'))

    def test_ai_page_links_do_not_depend_on_translated_titles(self):
        i18n.apply_language(self.app, 'en')
        with patch.object(AIConfigDialog, '_ping'), patch.object(AIConfigDialog, '_refresh_archify_status'), \
                patch('ui.components.ai_model_catalog.run_cpu'):
            dialog = AIConfigDialog(str(self.root), initial_page='提示词')
            self.addCleanup(dialog.deleteLater)
            self.assertEqual(dialog.nav.currentItem().text(), 'Prompts')
            self.assertIs(dialog.stack.currentWidget(), dialog._pages['提示词'])
            self.assertEqual(dialog._nav_row('预定义任务'), dialog._nav_row('预定义工作流'))
            self.assertEqual(dialog._nav_row('项目规格'), dialog._nav_row('项目配置'))

    def test_translated_run_controls_keep_model_and_permissions(self):
        from ui.floating_ai_window import FloatingAIWindow
        window = FloatingAIWindow()
        self.addCleanup(window.deleteLater)
        window.set_model_choices('fixture-model', [], 'medium')
        options = window.get_run_options()
        mode = window.get_selected_permission_mode()
        for lang in ('en', 'ja', 'de', 'zh-TW', 'fr', 'ko', 'zh-CN'):
            i18n.apply_language(self.app, lang)
            self.assertEqual(window._perm_list.item(0).text(), i18n.tr('标准权限'))
            self.assertEqual(window.get_run_options(), options)
            self.assertEqual(window.get_selected_permission_mode(), mode)

    def test_both_desktop_packages_include_the_catalogs(self):
        from tools.packaging.payload import inventory
        for target in ('worknode', 'mirror'):
            files = inventory(Path(__file__).resolve().parents[1], target)
            for code in i18n.LANGUAGES:
                if code != 'zh-CN':
                    self.assertIn(Path('ui/i18n') / (code + '.json'), files)
