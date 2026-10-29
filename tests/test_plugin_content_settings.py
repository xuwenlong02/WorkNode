"""Queues/prompts and raw bodies share a lossless, validated dialog transaction."""
import os
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtWidgets import QApplication, QDialog, QMenu
from core.md_plugins.editing import plugin_body
from core.md_plugins.loop import find_loops
from core.md_plugins.loop_reference import new_reference
from core.md_plugins.params import parse_info_rest
from core.md_plugins.editing import plugin_source
from core.md_plugins.templates import TEMPLATES
from core.md_plugins.workflow_library import append_library
from core.project.workflow_source import new_source
from ui.components.plugin_dialogs import create_plugin_edit_dialog
from ui.components.plugin_edit_dialog import PluginEditDialog
from ui.components.plugin_menu import plugin_context_actions
from tests.test_loop_edit import source, spec


class ContentSettingsUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, raw=None, **kwargs):
        dialog = PluginEditDialog(source() if raw is None else raw, **kwargs)
        self.addCleanup(dialog.close)
        return dialog

    def test_loop_settings_expose_queue_and_long_prompt_and_save_without_canvas(self):
        saved = []
        raw = source().replace('\n', '\r\n')
        dialog = self.dialog(raw, save_callback=saved.append)
        controls = dialog.content_settings.inputs
        self.assertIn('栈', dialog.inputs['container'].currentText())
        self.assertEqual(dialog.inputs['container'].currentData(), 'stack')
        self.assertEqual(controls['items'].toPlainText(), 'repo-a\nrepo-b')
        prompt = ('逐项分析 {{item}} 的兼容性并记录验证依据。\n' * 30).strip()
        controls['items'].setPlainText('repo-c\nrepo-d\nrepo-e')
        controls['prompt'].setPlainText(prompt)
        dialog.inputs['concurrency'].setText('3')
        dialog.save()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(len(saved), 1)
        self.assertEqual(spec(saved[0]).items, ('repo-c', 'repo-d', 'repo-e'))
        self.assertEqual(spec(saved[0]).prompt, prompt)
        self.assertEqual(spec(saved[0]).concurrency, 3)
        self.assertEqual(spec(saved[0]).execution, spec(raw).execution)
        self.assertNotIn('\n', saved[0].replace('\r\n', ''))

    def test_settings_body_and_settings_round_trip_keep_all_latest_edits(self):
        dialog = self.dialog(save_callback=Mock())
        dialog.content_settings.inputs['items'].setPlainText('repo-c\nrepo-d')
        dialog.content_settings.inputs['prompt'].setPlainText('第一版目标')
        dialog.tabs.setCurrentIndex(1)
        self.assertIn('- repo-c', dialog.body_edit.toPlainText())
        self.assertIn('第一版目标', dialog.body_edit.toPlainText())
        dialog.body_edit.setPlainText(dialog.body_edit.toPlainText().replace('[] A: 分析', '[] A: 新的节点要求'))
        dialog.tabs.setCurrentIndex(0)
        self.assertEqual(dialog.content_settings.inputs['items'].toPlainText(), 'repo-c\nrepo-d')
        dialog.content_settings.inputs['prompt'].setPlainText('第二版目标')
        updated = dialog.updated_source()
        self.assertIn('新的节点要求', spec(updated).execution)
        self.assertEqual(spec(updated).prompt, '第二版目标')
        dialog.save_callback.assert_not_called()
        dialog.reject()
        dialog.save_callback.assert_not_called()

    def test_invalid_queue_blocks_save_and_source_switch_without_dropping_inputs(self):
        save = Mock()
        dialog = self.dialog(save_callback=save)
        dialog.content_settings.inputs['items'].clear()
        dialog.content_settings.inputs['prompt'].setPlainText('保留这个目标')
        dialog.tabs.setCurrentIndex(1)
        self.assertEqual(dialog.tabs.currentIndex(), 0)
        self.assertIn('至少需要一个元素', dialog.error.text())
        dialog.save()
        save.assert_not_called()
        self.assertEqual(dialog.content_settings.inputs['prompt'].toPlainText(), '保留这个目标')
        dialog.content_settings.inputs['items'].setPlainText('repo-new')
        dialog.save()
        self.assertEqual(spec(save.call_args.args[0]).items, ('repo-new',))

    def test_invalid_raw_body_stays_in_body_mode_with_the_draft_intact(self):
        dialog = self.dialog(save_callback=Mock())
        dialog.tabs.setCurrentIndex(1)
        dialog.body_edit.setPlainText('尚未完成的循环正文')
        dialog.tabs.setCurrentIndex(0)
        self.assertEqual(dialog.tabs.currentIndex(), 1)
        self.assertEqual(dialog.body_edit.toPlainText(), '尚未完成的循环正文')
        dialog.save_callback.assert_not_called()

    def test_invalid_existing_loop_can_still_be_repaired_in_the_raw_body_editor(self):
        saved = []
        dialog = self.dialog('```loop { name: 待修复 }\n未完成的正文\n```', save_callback=saved.append)
        self.assertEqual(dialog.tabs.currentIndex(), 1)
        self.assertIn('正文参数暂时无法读取', dialog.error.text())
        dialog.body_edit.setPlainText(plugin_body(source()))
        dialog.save()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(spec(saved[0]).name, '待修复')
        self.assertEqual(spec(saved[0]).execution, spec(source()).execution)

    def test_prompt_entry_routes_to_form_and_reference_queue_remains_private(self):
        template = new_source('loop', '批量验证')
        raw = new_reference('批量验证', site='本次')
        saved = []
        with patch('ui.components.loop_editor.LoopEditorDialog') as canvas:
            dialog = create_plugin_edit_dialog(raw, saved.append, section='prompt')
        self.addCleanup(dialog.close)
        canvas.assert_not_called()
        self.assertEqual(dialog.tabs.currentIndex(), 0)
        self.assertIn('设置提示词', dialog.windowTitle())
        dialog.inputs['items'].setPlainText('repo-c\nrepo-d')
        dialog.content_settings.inputs['prompt'].setPlainText('本次仅检查接口')
        dialog.save()
        actual = find_loops(append_library(saved[0], [template]))[0]
        self.assertEqual(actual.items, ('repo-c', 'repo-d'))
        self.assertTrue(actual.prompt.endswith('本次仅检查接口'))
        self.assertEqual(parse_info_rest(plugin_source(saved[0])['args'])[0]['id'], '本次')
        self.assertNotIn('repo-c', template)

    def test_all_fences_have_parameters_and_content_entries_and_readonly_stays_readonly(self):
        for template in TEMPLATES:
            for info in (template.name, *template.aliases):
                with self.subTest(info=info):
                    menu = QMenu()
                    actions = plugin_context_actions(menu, info)
                    self.assertTrue({'settings', 'edit'} <= actions.keys())
                    self.assertIn('修改插件内容', [a.text() for a in menu.actions()])
                    if info in ('loop', 'loopref', 'flowref'):
                        self.assertEqual(actions['prompt'].text(), '设置提示词')
                    readonly = plugin_context_actions(QMenu(), info, editable=False)
                    self.assertNotIn('settings', readonly)
                    self.assertNotIn('prompt', readonly)


if __name__ == '__main__':
    unittest.main()
