"""Project configuration widgets and persistence; no AI calls or WebEngine."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtWidgets import QApplication, QDialog

from core.ai_module.ai_config import AIProjectConfig, save_config, load_config
from ui.ai_config_dialog import AIConfigDialog


class ProjectContextUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)
        (self.root/'src').mkdir()
        (self.root/'requirements.md').write_text('Requirement source', encoding='utf-8')
        save_config(str(self.root), AIProjectConfig(project_spec='Existing AI specification'))
        for target in ('ui.ai_config_dialog.AIConfigDialog._ping',
                       'ui.ai_config_dialog.AIConfigDialog._refresh_archify_status',
                       'ui.components.ai_model_catalog.run_cpu'):
            guard = patch(target, return_value=object())
            guard.start()
            self.addCleanup(guard.stop)
        self.dialog = AIConfigDialog(str(self.root), initial_page='项目规格')
        def close():
            self.dialog._changes.ready = False
            self.dialog.done(QDialog.DialogCode.Rejected)
            self.dialog.deleteLater()
        self.addCleanup(close)

    def test_settings_navigation_has_separate_rows_and_a_clear_selection(self):
        from PyQt6.QtGui import QColor
        from ui.widgets.theme import apply_theme

        nav = self.dialog.nav
        try:
            for mode in ('light', 'dark'):
                theme = apply_theme(self.app, mode, persist=False)
                nav.resize(130, 560)
                nav.ensurePolished()
                nav.doItemsLayout()
                row = nav.visualItemRect(nav.currentItem())
                previous = nav.visualItemRect(nav.item(nav.currentRow() - 1))
                self.assertGreaterEqual(row.height(), 38)
                self.assertGreaterEqual(row.top() - previous.bottom() - 1, 2)
                pixmap = nav.viewport().grab()
                dpr = pixmap.devicePixelRatio()
                selected = pixmap.toImage().pixelColor(round((row.right() - 14) * dpr), round(row.center().y() * dpr))
                self.assertEqual(selected, QColor(theme.badge_info_bg))
                self.assertEqual(nav.currentItem().text(), '项目配置')
        finally:
            apply_theme(self.app, 'light', persist=False)
        nav.setCurrentRow(0)
        self.assertEqual(self.dialog.stack.currentIndex(), 0)

    def test_old_spec_is_preserved_on_the_merged_page(self):
        self.assertEqual(self.dialog.nav.currentItem().text(), '项目配置')
        self.assertEqual(self.dialog.spec_text.toPlainText(), 'Existing AI specification')
        self.assertNotIn('项目规格', self.dialog._pages)
        tabs = self.dialog.project_panel.tabs
        self.assertEqual(tabs.count(), 6)
        self.assertEqual(tabs.tabText(5), '开发流程')
        self.assertIn('自由笔记', self.dialog.project_panel.workflow.summary.text())
        self.assertEqual(self.dialog.project_panel.code_roots.item(0).text(), '.')
        self.assertIn('不限制其他目录的读写权限', self.dialog.project_panel.code_roots.toolTip())
        self.assertFalse(self.dialog._changes.refresh())

    def test_flowchart_save_appends_only_missing_stages_and_notifies_host(self):
        schedule = self.root / '.worknode/schedule.md'
        original = '# 需求分析 [已完成]\n需求保留\n## 确认接口\n旧内容\n'
        schedule.write_bytes(original.encode())
        flow = self.dialog.project_panel.workflow
        custom = ('```flowchart { name: "我的流程" }\n'
                  '[] 需求分析: 核对依据\n[] 验收: 确认结果\n'
                  '需求分析 --> 验收\n验收 -.-> 需求分析\n```')
        with patch('ui.components.flowchart_editor.FlowchartEditorDialog') as editor:
            editor.return_value.exec.return_value = QDialog.DialogCode.Accepted
            editor.return_value.result_fence.return_value = (custom, '')
            flow._edit_canvas()
            self.assertTrue(editor.call_args.kwargs['project_policy'])
        self.assertEqual(schedule.read_bytes(), original.encode())
        notifications = []
        self.dialog.project_schedule_changed.connect(lambda: notifications.append(True))
        self.assertTrue(self.dialog._save_changes())
        self.assertEqual(load_config(str(self.root)).project_context['workflow'], custom)
        self.assertEqual(schedule.read_bytes().decode(), original + '\n# 验收 [未开始]\n')
        self.assertTrue(self.dialog._save_changes())
        self.assertEqual(notifications, [True])
        flow.set_draft(custom.replace('-.->', '-->'))
        with patch('ui.ai_config_dialog.QMessageBox.warning') as warn:
            self.assertFalse(self.dialog._save_changes())
        self.assertIn('循环依赖', warn.call_args.args[2])
        self.assertEqual(load_config(str(self.root)).project_context['workflow'], custom)

    def test_directory_and_reference_pickers_start_at_project_root(self):
        panel = self.dialog.project_panel
        with patch('ui.components.project_context_panel.QFileDialog.getExistingDirectory',
                   return_value=str(self.root/'src')) as choose:
            panel.choose_directory()
            self.assertEqual(choose.call_args.args[2], str(self.root))
            panel.choose_directory()
        self.assertEqual([panel.code_roots.item(i).text() for i in range(panel.code_roots.count())], ['.', 'src'])
        with patch('ui.components.project_context_panel.QFileDialog.getOpenFileName',
                   return_value=(str(self.root/'requirements.md'), '')) as choose:
            panel.choose_file('requirements')
            self.assertEqual(choose.call_args.args[2], str(self.root))
        self.assertEqual(panel.documents['requirements']['file'].text(), 'requirements.md')
        self.assertTrue(self.dialog._changes.refresh())

    def test_shared_project_fields_survive_service_switch_save_and_reload(self):
        panel = self.dialog.project_panel
        panel.code_roots.clear()
        panel.code_roots.addItem('src')
        for key, fields in panel.documents.items():
            fields['text'].setPlainText('Saved ' + key)
        panel.documents['requirements']['file'].setText('requirements.md')
        with patch.object(self.dialog, '_confirm_config_changes', return_value=True):
            self.dialog._services.selector.setCurrentIndex(1)
        self.assertEqual(self.dialog.project_panel.documents['acceptance']['text'].toPlainText(), 'Saved acceptance')
        self.assertTrue(self.dialog._save_changes())
        saved = load_config(str(self.root))
        self.assertEqual(saved.project_spec, 'Saved ai_spec')
        self.assertEqual(saved.project_context['code_roots'], ['src'])
        self.assertEqual(saved.project_context['requirements']['file'], 'requirements.md')
        self.assertEqual(saved.project_context['development_design']['text'], 'Saved development_design')
        self.assertFalse(self.dialog._changes.refresh())

    def test_discard_restores_all_project_fields_and_bad_reference_cannot_save(self):
        panel = self.dialog.project_panel
        panel.documents['requirements']['file'].setText('missing.md')
        panel.documents['acceptance']['text'].setPlainText('temporary')
        self.assertTrue(self.dialog._changes.refresh())
        with patch('ui.ai_config_dialog.QMessageBox.warning') as warning:
            self.assertFalse(self.dialog._save_changes())
            self.assertIn('不存在', warning.call_args.args[2])
        self.dialog._changes.discard()
        self.assertEqual(panel.documents['requirements']['file'].text(), '')
        self.assertEqual(panel.documents['acceptance']['text'].toPlainText(), '')
        self.assertEqual(self.dialog.spec_text.toPlainText(), 'Existing AI specification')

    def test_generated_defaults_are_an_editable_draft_and_discard_restores_metadata(self):
        from tests.test_project_defaults import generated
        panel = self.dialog.project_panel
        panel.documents['requirements']['text'].setPlainText('User requirement draft')
        before = load_config(str(self.root))
        with patch('ui.components.project_defaults_dialog.ProjectDefaultsDialog') as factory:
            factory.return_value.exec.return_value = QDialog.DialogCode.Accepted
            factory.return_value.generated = generated()
            panel.generate_button.click()
        self.assertEqual(panel.documents['requirements']['text'].toPlainText(), 'User requirement draft')
        self.assertEqual(panel.documents['development_design']['text'].toPlainText(), generated()['development_design'])
        self.assertEqual(self.dialog.spec_text.toPlainText(), 'Existing AI specification')
        self.assertEqual(load_config(str(self.root)), before)  # Generation does not save the parent form.
        self.assertTrue(self.dialog._changes.refresh())
        self.dialog._changes.discard()
        self.assertEqual(panel.documents['development_design']['text'].toPlainText(), '')
        self.assertEqual(self.dialog._config.project_context_defaults, {})
        with patch('ui.components.project_defaults_dialog.ProjectDefaultsDialog') as factory:
            factory.return_value.exec.return_value = QDialog.DialogCode.Accepted
            factory.return_value.generated = generated()
            panel.generate_button.click()
        self.assertTrue(self.dialog._save_changes())
        self.assertEqual(load_config(str(self.root)).project_context_defaults, generated())

    def test_config_changes_during_scan_do_not_overwrite_the_open_draft(self):
        from tests.test_project_defaults import generated
        def changed():
            save_config(str(self.root), AIProjectConfig(project_spec='External change'))
            return QDialog.DialogCode.Accepted
        with patch('ui.components.project_defaults_dialog.ProjectDefaultsDialog') as factory, \
             patch('ui.ai_config_dialog.QMessageBox.warning') as warning:
            factory.return_value.exec.side_effect = changed
            factory.return_value.generated = generated()
            self.dialog.project_panel.generate_button.click()
        warning.assert_called_once()
        self.assertEqual(self.dialog.spec_text.toPlainText(), 'Existing AI specification')
        self.assertEqual(self.dialog.project_panel.documents['acceptance']['text'].toPlainText(), '')
        self.assertFalse(self.dialog._changes.refresh())
        self.assertEqual(load_config(str(self.root)).project_spec, 'External change')


if __name__ == '__main__':
    unittest.main()
