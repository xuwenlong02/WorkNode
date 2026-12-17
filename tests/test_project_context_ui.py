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
        panel = self.dialog.project_panel
        self.assertFalse(hasattr(panel, 'tabs'))
        self.assertEqual(panel.spec_button.text(), '需求规格')
        self.assertEqual(panel.materials_button.text(), '项目资料')
        self.assertEqual({key for key, fields in panel.documents.items() if fields['text'].window() is panel.specs},
                         {'ai_spec', 'acceptance'})
        self.assertEqual({key for key, fields in panel.documents.items() if fields['text'].window() is panel.materials},
                         {'requirements', 'requirements_design', 'development_design'})
        self.assertEqual(panel.directories_button.text(), '核心目录')
        self.assertIs(panel.code_roots.window(), panel.directories)
        self.assertIs(self.dialog.spec_text.window(), panel.specs)
        self.assertIn('自由笔记', self.dialog.project_panel.workflow.summary.text())
        self.assertEqual(self.dialog.project_panel.code_roots.item(0).text(), '.')
        self.assertIn('不限制其他目录的读写权限', self.dialog.project_panel.code_roots.toolTip())
        self.assertFalse(self.dialog._changes.refresh())

    def test_specs_are_independent_of_stage_names_and_cancel_restores_references(self):
        from core.project.workflow_policy import INITIAL_WORKFLOW
        panel = self.dialog.project_panel
        panel.workflow.set_draft(INITIAL_WORKFLOW)
        panel.documents['requirements']['text'].setPlainText('资料草稿')
        def edit():
            panel.documents['ai_spec']['text'].setPlainText('新规格')
            panel.documents['acceptance']['file'].setText('requirements.md')
            return QDialog.DialogCode.Rejected
        with patch.object(panel.specs, 'exec', side_effect=edit):
            panel.spec_button.click()
        self.assertEqual(panel.documents['ai_spec']['text'].toPlainText(), 'Existing AI specification')
        self.assertEqual(panel.documents['acceptance']['file'].text(), '')
        self.assertEqual(panel.documents['requirements']['text'].toPlainText(), '资料草稿')
        self.assertEqual(panel.workflow.collect({})['workflow'], INITIAL_WORKFLOW)

    def test_show_during_webengine_construction_creates_one_canvas(self):
        from PyQt6.QtCore import pyqtSignal
        from PyQt6.QtGui import QShowEvent
        from PyQt6.QtWidgets import QWidget
        from core.project.workflow_policy import INITIAL_WORKFLOW

        class Canvas(QWidget):
            changed = pyqtSignal(dict)
            error = pyqtSignal(str)

            def set_document(self, document):
                self.document = document

        calls = []
        def factory(parent):
            calls.append(parent)
            if len(calls) == 1:
                parent.showEvent(QShowEvent())
            return Canvas(parent)

        flow = self.dialog.project_panel.workflow
        flow._canvas_factory = factory
        flow.showEvent(QShowEvent())
        flow.set_draft(INITIAL_WORKFLOW)
        flow.showEvent(QShowEvent())
        self.assertEqual(calls, [flow])
        self.assertEqual(flow.findChildren(Canvas), [flow.canvas])
        self.assertEqual([n['data']['name'] for n in flow.canvas.document['nodes']],
                         ['需求分析', '开发设计', '测试验证', '交付'])

    def test_apply_replaces_empty_stages_and_clears_only_the_placeholders(self):
        from core.project.workflow_policy import INITIAL_WORKFLOW
        schedule = self.root / '.worknode/schedule.md'
        schedule.write_bytes(b'')
        flow = self.dialog.project_panel.workflow
        flow.set_draft(INITIAL_WORKFLOW)
        self.assertTrue(self.dialog._save_changes())
        self.assertNotIn('我的笔记', schedule.read_text(encoding='utf8'))
        self.assertNotIn('开发流程', schedule.read_text(encoding='utf8'))
        custom = ('```flowchart { name: "校对" }\n'
                  '[] 终审: 核对文本\n[] 初审: 提交意见\n初审 --> 终审\n```')
        flow.set_draft(custom)
        self.assertTrue(self.dialog._save_changes())
        self.assertEqual(schedule.read_text(encoding='utf8'), '# 初审 [未开始]\n\n# 终审 [未开始]\n')
        schedule.write_bytes('# 初审 [已完成]\n保留\n\n# 终审 [未开始]\n'.encode())
        flow.set_draft('')
        self.assertTrue(self.dialog._save_changes())
        self.assertEqual(schedule.read_text(encoding='utf8').strip(), '# 初审 [已完成]\n保留')

    def test_renaming_a_canvas_stage_keeps_status_and_subtasks_on_each_apply(self):
        from core.md_plugins.flowchart_edit import canvas_document
        schedule = self.root / '.worknode/schedule.md'
        original = '# 初稿 [已完成]\r\n正文\r\n## 校对\r\n审阅\r\n'
        schedule.write_bytes(original.encode())
        flow = self.dialog.project_panel.workflow
        flow.set_draft('```flowchart { name: "编辑" }\n[] 初稿: 整理要点\n```')
        self.assertTrue(self.dialog._save_changes())
        for name in ('草稿', '定稿'):
            payload = canvas_document(flow._base, feedback=True)
            payload['nodes'][0]['data']['name'] = name
            flow._changed(payload)
            self.assertTrue(self.dialog._save_changes())
            self.assertEqual(schedule.read_bytes(), original.replace('初稿', name).encode())

    def test_workbench_follows_selected_subtask_when_policy_moves_its_stage(self):
        from unittest.mock import Mock
        from core.project.schedule_parser import parse_schedule
        from ui.start_work import StartWorkPanel
        schedule = self.root / '.worknode/schedule.md'
        schedule.write_bytes('# 甲\n## 核对\n# 乙\n## 核对\n'.encode())
        panel = Mock()
        panel._project.schedule_path = str(schedule)
        panel._project.root_step = parse_schedule(str(schedule))
        panel.editor.current_step = panel._project.root_step.children[0].children[0]
        schedule.write_bytes('# 乙\n## 核对\n# 甲\n## 核对\n'.encode())
        StartWorkPanel._reload_project_schedule(panel)
        self.assertEqual(panel._on_step_clicked.call_args.args[0].source_path, (1, 0))
        panel.editor.current_step = panel._project.root_step.children[1].children[0]
        schedule.write_bytes('# 乙\n## 核对\n'.encode())
        StartWorkPanel._reload_project_schedule(panel)
        self.assertEqual(panel._on_step_clicked.call_args.args[0].source_path, ())

    def test_flowchart_save_preserves_existing_tasks_and_notifies_host(self):
        schedule = self.root / '.worknode/schedule.md'
        original = '# 需求分析 [已完成]\n需求保留\n## 确认接口\n旧内容\n'
        schedule.write_bytes(original.encode())
        flow = self.dialog.project_panel.workflow
        custom = ('```flowchart { name: "我的流程" }\n'
                  '[] 需求分析: 核对依据\n[] 验收: 确认结果\n'
                  '需求分析 --> 验收\n验收 -.-> 需求分析\n```')
        from core.md_plugins.flowchart_edit import canvas_document
        flow.set_draft(custom.replace('确认结果', '草稿'))
        flow._changed(canvas_document(custom, feedback=True))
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

    def test_core_directories_use_existing_product_location_and_discard_safely(self):
        from core.project.product_settings import product_output_dir, read_product_settings, save_product_settings
        from core.project.workflow_policy import working_directory
        panel = self.dialog.project_panel
        save_product_settings(self.root, auto_sync=False)
        panel.output_dir.setText('reports')
        self.assertTrue(self.dialog._changes.refresh())
        self.assertEqual(Path(product_output_dir(self.root)), self.root / 'output')
        self.dialog._changes.discard()
        self.assertEqual(panel.output_dir.text(), '')
        panel.output_dir.setText('requirements.md')
        with patch('ui.ai_config_dialog.QMessageBox.warning'):
            self.assertFalse(self.dialog._save_changes())
        panel.output_dir.setText('reports')
        panel.code_roots.insertItem(0, 'src')
        self.assertTrue(self.dialog._save_changes())
        self.assertEqual(Path(working_directory(self.root)), self.root / 'src')
        self.assertEqual(Path(product_output_dir(self.root)), self.root / 'reports')
        self.assertFalse(read_product_settings(self.root).auto_sync)
        panel.output_dir.clear()
        self.assertTrue(self.dialog._save_changes())
        self.assertEqual(Path(product_output_dir(self.root)), self.root / 'output')

    def test_inline_canvas_rejects_an_invalid_draft_and_discards_stale_events(self):
        from core.project.workflow_policy import INITIAL_WORKFLOW
        from core.md_plugins.flowchart_edit import canvas_document
        flow = self.dialog.project_panel.workflow
        flow.set_draft(INITIAL_WORKFLOW)
        draft = canvas_document(INITIAL_WORKFLOW, feedback=True)
        draft['nodes'][0]['data']['body'] = ''
        flow._changed(draft)
        with self.assertRaisesRegex(ValueError, '没有任务内容'):
            flow.collect({})
        draft['nodes'][0]['data']['body'] = 'Check inputs'
        flow._changed(draft)
        self.assertIn('Check inputs', flow.collect({})['workflow'])
        flow._changed(dict(nodes=[], projectRevision=-1))
        self.assertIn('Check inputs', flow.collect({})['workflow'])

    def test_directory_and_reference_pickers_start_at_project_root(self):
        panel = self.dialog.project_panel
        with patch('ui.components.project_context_panel.QFileDialog.getExistingDirectory',
                   return_value=str(self.root/'src')) as choose:
            panel.choose_directory()
            self.assertEqual(choose.call_args.args[2], str(self.root))
            panel.choose_directory()
        self.assertEqual([panel.code_roots.item(i).text() for i in range(panel.code_roots.count())], ['src', '.'])
        with patch('ui.components.project_context_panel.QFileDialog.getOpenFileName',
                   return_value=(str(self.root/'requirements.md'), '')) as choose:
            panel.choose_file('requirements')
            self.assertEqual(choose.call_args.args[2], str(self.root))
        self.assertEqual(panel.documents['requirements']['file'].text(), 'requirements.md')
        self.assertTrue(self.dialog._changes.refresh())

    def test_shared_project_fields_survive_service_switch_save_and_reload(self):
        from core.ai_module.project_context import build_project_context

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
        instructions = build_project_context(self.root)['text']
        self.assertIn('Saved ai_spec', instructions)
        self.assertIn('Saved acceptance', instructions)
        self.assertIn('Requirement source', instructions)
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
