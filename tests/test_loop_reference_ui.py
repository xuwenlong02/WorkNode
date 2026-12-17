"""Real settings and host scheduling for named loop calls, without AI services."""
import json
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QCoreApplication, QEvent, Qt
from PyQt6.QtWidgets import QApplication, QDialog, QPlainTextEdit, QWidget
from ui.loop_controller import LoopController
from ui.components.plugin_edit_dialog import PluginEditDialog
from ui.components.plugin_dialogs import create_plugin_insert_dialog
from ui.components.plugin_insert_dialog import build_fence
from ui.widgets.combo_box import ChoiceBox
from core.ai_module.ai_config import AIProjectConfig, save_config
from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.editing import plugin_source
from core.md_plugins.loop import find_loops
from core.md_plugins.loop_reference import new_reference
from core.md_plugins.params import parse_info_rest
from core.md_plugins.workflow_library import append_library
from core.project.predefined_tasks import project_definition_document
from core.project.workflow_source import new_source


class Pump:
    def __init__(self):
        self.pending = []
    def later(self, delay, callback):
        self.pending.append(callback)
    def drain(self):
        for _ in range(500):
            if not self.pending:
                return
            self.pending.pop(0)()
        raise AssertionError('scheduler failed to settle')


class LoopReferenceUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        # The modal event loop normally disposes of fields removed on a plugin switch.
        self.addCleanup(QCoreApplication.sendPostedEvents, None, QEvent.Type.DeferredDelete)

    def test_insert_picker_filters_by_kind_and_previews_the_selected_batch(self):
        class Preview(QWidget):
            def set_document_provider(self, provider):
                self.provider = provider

            def set_markdown(self, raw):
                self.html = render_markdown(raw, PluginContext(document=self.provider() if self.provider else raw))

        lookup = append_library(new_source('flowchart', '仓库检测提交'), [new_source('loop', '批量验证')])
        dialog = create_plugin_insert_dialog(plugin_name='loopref', definition_provider=lambda: lookup,
                                             preview_factory=Preview)
        self.addCleanup(dialog.deleteLater)
        picker = dialog._field_widget('name')
        self.assertIsInstance(picker, ChoiceBox)
        self.assertFalse(picker.isEditable())
        self.assertEqual(picker.count(), 2)
        self.assertFalse(dialog.insert_btn.isEnabled())
        picker.setCurrentIndex(picker.findData('批量验证'))
        self.assertTrue(dialog.insert_btn.isEnabled())
        picker.setCurrentIndex(picker.findData('仓库检测提交'))
        self.assertFalse(dialog.insert_btn.isEnabled())
        items = dialog._field_widget('items')
        self.assertTrue(items.bulk.isChecked())
        items.text.setPlainText('repo-a\nrepo-b')
        self.assertTrue(dialog.insert_btn.isEnabled())
        dialog._toggle_preview_mode()
        self.assertEqual(dialog._render_page.html.count('class="loop-item-heading"'), 2)
        raw = dialog.preview_edit.toPlainText()
        dialog.template_list.setCurrentRow(dialog._row_of('flowref'))
        single = dialog._field_widget('name')
        self.assertIsInstance(single, ChoiceBox)
        self.assertEqual(single.count(), 1)
        self.assertEqual(single.currentData(), '仓库检测提交')
        self.assertIn('data-flow-name="仓库检测提交"', dialog._render_page.html)
        dialog.template_list.setCurrentRow(dialog._row_of('loopref'))
        dialog.insert_btn.click()
        self.assertEqual(dialog.result_fence()[0], raw)
        args, _ = parse_info_rest(plugin_source(raw)['args'])
        self.assertEqual((args['name'], args['items']), ('仓库检测提交', ['repo-a', 'repo-b']))

    def test_note_provider_and_settings_reuse_the_same_workflow_choices(self):
        parent = QWidget()
        self.addCleanup(parent.deleteLater)
        parent.definition_document = lambda: append_library(new_source('flowchart', '笔记中的流程'), [new_source('loop', '验证')])
        dialog = create_plugin_insert_dialog(parent, plugin_name='flowref')
        self.addCleanup(dialog.close)
        dialog.insert_btn.click()
        self.assertEqual(dialog.result_fence()[0], build_fence('flowref', {'name': '笔记中的流程'})[0])
        saved = []
        edit = PluginEditDialog(new_reference('验证', site='old'), saved.append, parent)
        self.addCleanup(edit.close)
        picker = edit.inputs['name']
        self.assertEqual(picker.currentData(), '验证')
        picker.setCurrentIndex(picker.findData('笔记中的流程'))
        edit.save()
        self.assertFalse(saved)
        self.assertIn('处理列表', edit.error.text())
        edit.inputs['items'].text.setPlainText('a\nb')
        edit.save()
        args, _ = parse_info_rest(plugin_source(saved[0])['args'])
        self.assertEqual(args, dict(name='笔记中的流程', id='old', items=['a', 'b']))

    def test_empty_picker_does_not_accept_free_text_or_lose_a_missing_saved_name(self):
        for kind in ('flowref', 'loopref'):
            with self.subTest(reference=kind):
                dialog = create_plugin_insert_dialog(plugin_name=kind, definition_provider=lambda: '')
                self.addCleanup(dialog.deleteLater)
                picker = dialog._field_widget('name')
                self.assertFalse(picker.isEnabled())
                self.assertFalse(picker.isEditable())
                self.assertTrue(picker.placeholderText())
                self.assertFalse(dialog.insert_btn.isEnabled())
                raw, _ = build_fence(kind, {'name': '旧名称'})
                edit = PluginEditDialog(raw, Mock(), definition_provider=lambda: new_source('flowchart', '新名称'))
                self.addCleanup(edit.deleteLater)
                self.assertEqual(edit.inputs['name'].currentData(), '旧名称')
                self.assertEqual(edit.updated_source(), raw)

    def test_insert_and_settings_forms_edit_only_call_parameters_and_private_target(self):
        template = new_source('loop', '批量验证')
        raw, _ = build_fence('loopref', dict(name='批量验证', items='repo-a\nrepo-b', concurrency='2', prompt='只修改必要文件'))
        self.assertIn('loopref', raw)
        self.assertNotIn('## 执行', raw)
        params, _ = parse_info_rest(plugin_source(raw)['args'])
        self.assertTrue(params['id'])
        self.assertEqual(params['items'], ['repo-a', 'repo-b'])
        saved = []
        dialog = PluginEditDialog(raw, saved.append)
        self.addCleanup(dialog.close)
        self.assertEqual(dialog.inputs['items'].toPlainText(), 'repo-a\nrepo-b')
        self.assertEqual(dialog.updated_source(), raw)
        dialog.inputs['items'].setPlainText('repo-c\nrepo-d\nrepo-e')
        dialog.inputs['concurrency'].setText('0')
        dialog.save()
        self.assertEqual(saved, [])
        self.assertIn('正整数', dialog.error.text())
        dialog.inputs['concurrency'].setText('3')
        dialog.body_edit.setPlainText('另外验证回归')
        dialog.save()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        resolved = find_loops(append_library(saved[0], [template]))[0]
        self.assertEqual(resolved.items, ('repo-c', 'repo-d', 'repo-e'))
        self.assertEqual(resolved.concurrency, 3)
        self.assertTrue(resolved.prompt.endswith('另外验证回归'))
        # Clearing optional overrides restores inheritance, preserving the id.
        inherit = PluginEditDialog(saved[0], Mock())
        self.addCleanup(inherit.close)
        inherit.inputs['items'].clear()
        inherit.inputs['concurrency'].clear()
        reverted = find_loops(append_library(inherit.updated_source(), [template]))[0]
        self.assertEqual(reverted.items, ('待处理对象',))
        self.assertEqual(reverted.instance_id, resolved.instance_id)

    def panel(self, directory, source):
        panel = QWidget()
        self.addCleanup(panel.deleteLater)
        panel._project = SimpleNamespace(local_path=directory, session_id='mainline', name='测试', url='')
        panel._workspace = SimpleNamespace(key='workspace')
        panel._main_window = object()
        panel.editor = SimpleNamespace(document_text=lambda: source[0])
        panel._build_system_prompt = lambda *a, **k: 'project constraints'
        panel.ai_assistant = SimpleNamespace(add_run=Mock(), remove_run=Mock())
        panel.ai_output_signal = SimpleNamespace(emit=Mock())
        return panel

    def test_two_calls_execute_with_isolated_context_sessions_and_persisted_history(self):
        template = new_source('loop', '批量验证')
        with tempfile.TemporaryDirectory() as directory:
            save_config(directory, AIProjectConfig(predefined_tasks=template))
            source = ['# 第一项\nfirst-shared\n' + new_reference('批量验证', site='first') +
                      '\n# 第二项\nsecond-shared\n' + new_reference('批量验证', site='second')]
            panel = self.panel(directory, source)
            calls = []
            def dispatch(*args, **kwargs):
                calls.append((args, kwargs))
                kwargs['session_sink'](kwargs['session_resume_id'] or 'session-' + str(len(calls)))
                return 'run-' + str(len(calls))
            panel._dispatch_ai_run = dispatch
            controller = LoopController(panel)
            specs = find_loops(source[0], project_definition_document(source[0], directory))
            pump = Pump()
            with patch('ui.loop_runner.QTimer.singleShot', pump.later), patch.object(controller, 'show_status'):
                for spec in specs:
                    controller.action(spec.key, 'run', execution=('', 'acceptEdits', {}))
                pump.drain()
                self.assertEqual(len(calls), 2)
                self.assertIn('first-shared', calls[0][0][0])
                self.assertNotIn('second-shared', calls[0][0][0])
                self.assertIn('second-shared', calls[1][0][0])
                self.assertNotIn('first-shared', calls[1][0][0])
                self.assertNotEqual(calls[0][1]['analysis_owner'], calls[1][1]['analysis_owner'])
                self.assertEqual([call[1]['session_resume_id'] for call in calls], ['', ''])
                completed = 0
                while completed < len(calls):
                    call = calls[completed][1]
                    result = dict(status='completed', summary='verified', remaining=[],
                                  checks=[dict(requirement='任务', status='passed', evidence='test passed')])
                    call['on_result']('完成\n```loop_result\n' + json.dumps(result) + '\n```')
                    call['on_finished'](0, '')
                    completed += 1
                    pump.drain()
                self.assertFalse(controller.active)
                self.assertEqual(len(calls), 6)
            records = list((Path(directory) / '.worknode/loop_runs').glob('*/*.json'))
            self.assertEqual(len(records), 2)
            snapshots = [json.loads(path.read_text(encoding='utf-8')) for path in records]
            self.assertEqual(len({v['definition']['instance_id'] for v in snapshots}), 2)
            self.assertTrue(all(v['rows'][0]['status'] == 'ai_done' for v in snapshots))
            self.assertEqual(panel._project.session_id, 'mainline')
            self.assertNotIn('## 执行', source[0])

    def test_confirmation_identity_changes_if_shared_template_changes(self):
        from ui.plugin_ai_request import loop_request_identity
        with tempfile.TemporaryDirectory() as directory:
            template = new_source('loop', '批量验证')
            save_config(directory, AIProjectConfig(predefined_tasks=template))
            source = [new_reference('批量验证')]
            panel = self.panel(directory, source)
            key = find_loops(source[0], project_definition_document(source[0], directory))[0].key
            first = loop_request_identity(panel, key)
            self.assertIsNotNone(first)
            changed = template.replace('的问题与约束。', '的新验收要求。')
            save_config(directory, AIProjectConfig(predefined_tasks=changed))
            self.assertIsNone(loop_request_identity(panel, key))

    def test_inline_concurrency_control_persists_only_the_call_override(self):
        with tempfile.TemporaryDirectory() as directory:
            template = new_source('loop', '批量验证')
            save_config(directory, AIProjectConfig(predefined_tasks=template))
            raw, _ = build_fence('loopref', dict(name='批量验证', items='repo-a\nrepo-b', id='call'))
            source = [raw]
            panel = self.panel(directory, source)
            edit = QPlainTextEdit(raw)
            self.addCleanup(edit.deleteLater)
            page = SimpleNamespace(runJavaScript=Mock())
            panel.editor = SimpleNamespace(
                document_text=edit.toPlainText, detail_edit=edit, save=Mock(return_value=True),
                detail_preview=SimpleNamespace(_sync_incremental_markdown=Mock(), web=SimpleNamespace(page=lambda: page)))
            controller = LoopController(panel)
            key = find_loops(raw, project_definition_document(raw, directory))[0].key
            controller.set_concurrency(Path(directory).resolve(), key, 10)
            spec = find_loops(edit.toPlainText(), project_definition_document(edit.toPlainText(), directory))[0]
            self.assertEqual(spec.concurrency, 10)
            self.assertIn('loopref', edit.toPlainText())
            self.assertNotIn('## 执行', edit.toPlainText())
            from core.ai_module.ai_config import load_config
            self.assertEqual(load_config(directory).predefined_tasks, template)
            panel.editor.save.assert_called_once()

    def test_changed_template_cannot_start_a_second_version_of_the_same_active_call(self):
        with tempfile.TemporaryDirectory() as directory:
            template = new_source('loop', '批量验证')
            save_config(directory, AIProjectConfig(predefined_tasks=template))
            source = [new_reference('批量验证')]
            panel = self.panel(directory, source)
            panel._dispatch_ai_run = Mock()
            old = find_loops(source[0], project_definition_document(source[0], directory))[0]
            controller = LoopController(panel)
            controller.runs[(str(Path(directory).resolve()), old.key)] = dict(spec=old, runner=SimpleNamespace(active=True))
            save_config(directory, AIProjectConfig(predefined_tasks=template.replace('的问题与约束。', '的新验收要求。')))
            new = find_loops(source[0], project_definition_document(source[0], directory))[0]
            with patch('ui.loop_controller.QMessageBox.warning') as warning:
                controller.action(new.key, 'run', execution=('', 'acceptEdits', {}))
            panel._dispatch_ai_run.assert_not_called()
            self.assertIn('旧版本仍在运行', warning.call_args.args[2])


if __name__ == '__main__':
    unittest.main()
