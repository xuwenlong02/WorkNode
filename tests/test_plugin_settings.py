"""Settings must preserve source, target one occurrence, and reach execution."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import Mock, patch

import ui.widgets.markdown_preview as preview_module
from PyQt6.QtWidgets import QApplication, QDialog, QLabel, QMenu, QWidget, QTextEdit

from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.editing import plugin_body, plugin_source, update_plugin
from core.md_plugins.nesting import replace_nested
from core.md_plugins.params import parse_info_rest
from core.md_plugins.templates import TEMPLATES
from ui.components.plugin_edit_dialog import PluginEditDialog
from ui.components.schedule_editor import ScheduleEditor
from models.data_models import WorkStep


class PluginSettingsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self, raw, callback=lambda _: None, **kwargs):
        dialog = PluginEditDialog(raw, callback, **kwargs)
        self.addCleanup(dialog.close)
        return dialog

    def test_every_template_prefills_and_saves_without_rewriting_source(self):
        for template in TEMPLATES:
            with self.subTest(plugin=template.name):
                dialog = self.dialog(template.fence)
                self.assertEqual(dialog.updated_source(), template.fence)
                self.assertEqual(dialog.tabs.currentIndex(), 0)

    def test_command_tag_is_saved_and_removed_without_changing_the_command(self):
        from ui.components.plugin_insert_dialog import build_fence
        for terminal in ('powershell', 'gitbash', 'wsl'):
            with self.subTest(terminal=terminal):
                source, _ = build_fence(terminal, {'command': 'echo hello', 'tag': '编译主包'})
                dialog = self.dialog(source)
                self.assertEqual(dialog.inputs['tag'].text(), '编译主包')
                self.assertEqual(dialog.updated_source(), source)
                dialog.inputs['tag'].setText('更新依赖')
                updated = dialog.updated_source()
                self.assertIn('tag: 更新依赖', updated)
                self.assertEqual(plugin_body(updated), 'echo hello')
                dialog.inputs['tag'].clear()
                self.assertNotIn('tag:', dialog.updated_source())

    def test_lesson_project_setting_reaches_rendered_executable_command(self):
        raw = '```lesson { name: flutter_test, param: "E:/old" }\n```'
        dialog = self.dialog(raw)
        self.assertEqual(dialog.inputs['name'].text(), 'flutter_test')
        self.assertEqual(dialog.inputs['param'].text(), 'E:/old')
        path = 'E:/项目/My App, "demo"'
        dialog.inputs['param'].setText(path)
        updated = dialog.updated_source()
        self.assertEqual(parse_info_rest(plugin_source(updated)['args'])[0]['param'], path)
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'flutter_test.md').write_text('```powershell\nWrite-Output "{{project}}"\n```', encoding='utf-8')
            context = PluginContext(lesson_path=root)
            render_markdown(updated, context)
        self.assertEqual(len(context.code_blocks), 1)
        self.assertIn(path, context.code_blocks[0]['code'])

    def test_build_lessons_offer_debug_release_and_mode_survives_save_reopen_and_render(self):
        from ui.widgets.combo_box import ChoiceBox
        from core.md_plugins.lesson import lesson_entry
        library = Path(__file__).resolve().parents[1] / 'externals/lessons'
        for name in ('flutter_test', 'deveco-cli-build-sign-install'):
            with self.subTest(name=name):
                if not os.path.isfile(lesson_entry(str(library), name)):
                    self.skipTest('Optional external lesson library is not installed')
                raw = '```lesson { name: ' + name + ' }\n```'
                dialog = self.dialog(raw, lesson_path=str(library))
                mode = dialog.inputs['build_mode']
                self.assertIsInstance(mode, ChoiceBox)
                self.assertEqual([mode.itemData(i) for i in range(mode.count())], [None, 'debug', 'release'])
                self.assertEqual(mode.currentText(), '默认（debug）')
                self.assertEqual(dialog.updated_source(), raw)
                mode.setCurrentIndex(mode.findData('release'))
                updated = dialog.updated_source()
                reopened = self.dialog(updated, lesson_path=str(library))
                self.assertEqual(reopened.inputs['build_mode'].currentData(), 'release')
                context = PluginContext(lesson_path=str(library))
                render_markdown(updated, context)
                self.assertTrue(context.code_blocks)
                self.assertTrue(all("$buildMode = @'\nrelease\n'@" in block['code'] for block in context.code_blocks))
                reopened.inputs['build_mode'].setCurrentIndex(0)
                self.assertNotIn('build_mode', parse_info_rest(plugin_source(reopened.updated_source())['args'])[0])

    def test_clear_optional_parameter_restores_project_default(self):
        dialog = self.dialog('```lesson { name: example, param: "E:/old" }\n```')
        dialog.inputs['param'].clear()
        self.assertEqual(dialog.updated_source(), '```lesson { name: example }\n```')

    def test_lesson_generates_numbered_parameters_from_template_and_restores_saved_values(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'multiple.md').write_text(
                '```powershell\n{{lesson_dir}}\n{package_name}\n{{project}}\n'
                '{{device_id}}\n{package_name}\n```', encoding='utf-8')
            raw = '```lesson { name: multiple }\n```'
            dialog = self.dialog(raw, lesson_path=root)
            self.assertEqual(list(dialog.inputs), ['name', 'package_name', 'param', 'device_id'])
            for key, number in (('package_name', 1), ('param', 2), ('device_id', 3)):
                label = dialog.findChild(QLabel, 'lessonParameterLabel_' + key)
                self.assertTrue(label.text().startswith(f'参数 {number} · '), label.text())
            self.assertNotIn('lesson_dir', dialog.inputs)
            self.assertEqual(dialog.updated_source(), raw)
            values = {'package_name': '包名, "demo"', 'param': 'example_auto', 'device_id': '123'}
            for key, value in values.items():
                dialog.inputs[key].setText(value)
            updated = dialog.updated_source()
            reopened = self.dialog(updated, lesson_path=root)
            self.assertEqual({key: reopened.inputs[key].text() for key in values}, values)
            ctx = PluginContext(project_path='E:/current', lesson_path=root)
            render_markdown(updated, ctx)
            self.assertEqual(ctx.code_blocks[0]['code'].splitlines(),
                [str(Path(root).resolve()), values['package_name'], 'example_auto', '123', values['package_name']])

    def test_changing_lesson_name_rebuilds_numbering_and_keeps_unsaved_shared_values(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'first.md').write_text('{shared} {{first_only}}', encoding='utf-8')
            Path(root, 'second.md').write_text('{{second_only}} {shared}', encoding='utf-8')
            dialog = self.dialog('```lesson { name: first }\n```', lesson_path=root)
            dialog.inputs['shared'].setText('edited')
            dialog.inputs['first_only'].setText('first value')
            dialog.inputs['name'].setText('second')
            self.assertEqual(list(dialog.inputs), ['name', 'second_only', 'shared'])
            self.assertEqual(dialog.inputs['shared'].text(), 'edited')
            self.assertTrue(dialog.findChild(QLabel, 'lessonParameterLabel_shared').text().startswith('参数 2 · '))
            dialog.inputs['second_only'].setText('second value')
            params = parse_info_rest(plugin_source(dialog.updated_source())['args'])[0]
            self.assertEqual(params, dict(name='second', second_only='second value', shared='edited'))
            dialog.inputs['name'].setText('first')
            self.assertEqual(dialog.inputs['first_only'].text(), 'first value')

    def test_lesson_keeps_existing_typed_extra_parameters_when_template_is_missing_or_changes(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'available.md').write_text('No editable variables. {{lesson_dir}}', encoding='utf-8')
            raw = '```lesson { name: missing, enabled: false, targets: ["one", "two"] }\n```'
            dialog = self.dialog(raw, lesson_path=root)
            self.assertIn('无法读取经验模板', dialog._lesson_notice.text())
            self.assertEqual(dialog.updated_source(), raw)
            dialog.inputs['targets'].setPlainText('three\nfour')
            dialog.inputs['enabled'].setCurrentIndex(dialog.inputs['enabled'].findData(True))
            dialog.inputs['name'].setText('available')
            self.assertNotIn('param', dialog.inputs)
            params = parse_info_rest(plugin_source(dialog.updated_source())['args'])[0]
            self.assertEqual(params, dict(name='available', enabled=True, targets=['three', 'four']))

    def test_lesson_without_editable_variables_has_no_unrelated_project_input(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'static.md').write_text('Only {{lesson_dir}} is automatic.', encoding='utf-8')
            dialog = self.dialog('```lesson { name: static }\n```', lesson_path=root)
            self.assertEqual(list(dialog.inputs), ['name'])
            self.assertIn('没有需要填写', dialog._lesson_notice.text())

    def test_relative_lesson_project_survives_menu_disk_save_rerender_and_reopen(self):
        for lesson in ('@LESSON flutter_test', '```lesson { name: flutter_test }\n```'):
            with self.subTest(lesson=lesson), tempfile.TemporaryDirectory() as root:
                source = '# Build\n\n' + lesson + '\n'
                path = Path(root, 'schedule.md')
                path.write_text(source, encoding='utf-8')
                Path(root, 'flutter_test.md').write_text(
                    '```powershell\n{{project}}\n{{app_directory}}\n{device_id}\n```', encoding='utf-8')
                editor = ScheduleEditor.__new__(ScheduleEditor)
                QWidget.__init__(editor)
                self.addCleanup(editor.close)
                editor.detail_edit = QTextEdit(editor)
                editor.detail_edit.setPlainText(source)
                editor._current_step = WorkStep(title='root', level=0)
                editor._schedule_path = str(path)
                editor._saved_editor_text = source
                editor._pending_preview_edit = None
                view = QWidget(editor)
                editor.detail_preview = view
                view._inline_edit, view._last_render_token = True, 1
                renderer = preview_module.MarkdownPreview.__new__(preview_module.MarkdownPreview)
                renderer._inline_edit = True
                renderer._project_path = root
                renderer._lesson_cache, renderer._action_placeholders = {}, {}
                renderer._lesson_counter = 0
                def render(text, restore_scroll=None):
                    renderer._edit_sources, renderer._code_blocks = [], []
                    renderer._markdown_to_html(text)
                    view._last_render_token += 1
                view.set_markdown = render
                view.editable_source = renderer.editable_source
                view.decode_scroll_restore = lambda value: float(value)
                view.inline_edit_commit_failed = Mock()
                view.edit_block_committed = SimpleNamespace(emit=editor._on_preview_edit_committed)
                view._edit_commit_handler = editor._on_preview_edit_committed
                with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path=root)):
                    render(source)
                    idx = next(i for i, entry in enumerate(renderer._edit_sources) if entry['kind'] == 'plugin')
                    entry = view.editable_source(idx)
                    target = entry.get('plugin_source', entry['raw'])
                    def choose(menu, *_):
                        return next(action for action in menu.actions() if action.text() == '插件设置')
                    def edit(dialog):
                        dialog.inputs['param'].setText('example_auto')
                        dialog.inputs['app_directory'].setText('应用目录')
                        dialog.inputs['device_id'].setText('123')
                        dialog.save()
                        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted, dialog.error.text())
                        return dialog.result()
                    with patch.object(QMenu, 'exec', choose), patch.object(PluginEditDialog, 'exec', edit):
                        preview_module.MarkdownPreview._on_plugin_context(view, str(idx), target, -1, '0', 0)
                self.assertIn('param: example_auto', path.read_text(encoding='utf-8'))
                entry = next(entry for entry in renderer._edit_sources if entry['kind'] == 'plugin')
                reopened = self.dialog(entry.get('plugin_source', entry['raw']))
                self.assertEqual(reopened.inputs['param'].text(), 'example_auto')
                self.assertEqual(reopened.inputs['app_directory'].text(), '应用目录')
                self.assertEqual(reopened.inputs['device_id'].text(), '123')
                self.assertEqual(renderer._code_blocks[0]['code'].strip(), 'example_auto\n应用目录\n123')

    def test_unbound_editor_rejects_settings_save_without_losing_input(self):
        editor = ScheduleEditor.__new__(ScheduleEditor)
        QWidget.__init__(editor)
        self.addCleanup(editor.close)
        editor._current_step, editor._schedule_path = None, ''
        editor._pending_preview_edit = None
        editor.detail_edit = QTextEdit(editor)
        editor.detail_edit.setPlainText('@LESSON flutter_test\n')
        view = QWidget(editor)
        view._edit_commit_handler = editor._on_preview_edit_committed
        view.inline_edit_commit_failed = Mock()
        editor.detail_preview = view
        dialog = self.dialog('```lesson { name: flutter_test }\n```',
            lambda value: preview_module.MarkdownPreview._commit_source_edit(view, '0', value, '0'))
        dialog.inputs['param'].setText('example_auto')
        dialog.save()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
        self.assertEqual(dialog.inputs['param'].text(), 'example_auto')
        self.assertIn('未能保存', dialog.error.text())
        self.assertEqual(editor.detail_edit.toPlainText(), '@LESSON flutter_test\n')
        view.inline_edit_commit_failed.assert_called_once_with('0')

    def test_project_loading_binds_root_editor_before_lesson_can_be_added(self):
        from ui.start_work import StartWorkPanel
        root_step = WorkStep(title='root', level=0)
        project = SimpleNamespace(name='in_app_purchase_utils', session_id='', root_step=root_step)
        panel = SimpleNamespace(editor=SimpleNamespace(), work_tree=Mock(), project_label=Mock(),
            log_signal=Mock(), ai_output_signal=Mock(), _on_step_clicked=Mock())
        with patch('ui.start_work.load_project', return_value=project), \
             patch('ui.start_work.load_settings', return_value=SimpleNamespace(workspace_dir='E:/second')):
            StartWorkPanel._load_initial_project(panel, 'in_app_purchase_utils')
        panel._on_step_clicked.assert_called_once_with(root_step)

    def test_disk_failure_keeps_settings_open_and_retry_persists_parameter(self):
        raw = '```lesson { name: flutter_test }\n```'
        with tempfile.TemporaryDirectory() as root:
            path = Path(root, 'schedule.md')
            path.write_text(raw, encoding='utf-8')
            editor = ScheduleEditor.__new__(ScheduleEditor)
            QWidget.__init__(editor)
            self.addCleanup(editor.close)
            editor.detail_edit = QTextEdit(editor)
            editor.detail_edit.setPlainText(raw)
            editor._current_step = WorkStep(title='root', level=0)
            editor._schedule_path, editor._saved_editor_text = str(path), raw
            editor._pending_preview_edit = None
            view = QWidget(editor)
            editor.detail_preview = view
            view._edit_commit_handler = editor._on_preview_edit_committed
            view.editable_source = lambda _: dict(kind='plugin', raw=raw, nth=0)
            view.inline_edit_commit_failed, view.set_markdown = Mock(), Mock()
            view.decode_scroll_restore = float
            dialog = self.dialog(raw, lambda value:
                preview_module.MarkdownPreview._commit_source_edit(view, '0', value, '0'))
            dialog.inputs['param'].setText('example_auto')
            with patch.object(editor, 'save', side_effect=PermissionError('read only')):
                dialog.save()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
            self.assertEqual(dialog.inputs['param'].text(), 'example_auto')
            self.assertEqual(path.read_text(encoding='utf-8'), raw)
            dialog.save()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
            self.assertIn('param: example_auto', path.read_text(encoding='utf-8'))

    def test_fresh_lesson_settings_save_after_untouched_blank_preview_input(self):
        """Opening a blank insertion field must not block the next plugin save."""
        initial = '# Build [未开始]\n\n'
        lesson = '```lesson { name: example }\n```'
        with tempfile.TemporaryDirectory() as root:
            path = Path(root, 'schedule.md')
            path.write_text(initial, encoding='utf-8')
            editor = ScheduleEditor.__new__(ScheduleEditor)
            QWidget.__init__(editor)
            self.addCleanup(editor.close)
            editor.detail_edit = QTextEdit(editor)
            editor.detail_edit.setPlainText(initial)
            editor._current_step = WorkStep(title='root', level=0)
            editor._schedule_path, editor._saved_editor_text = str(path), initial
            editor._pending_preview_edit = None
            view = QWidget(editor)
            editor.detail_preview = view
            view._edit_commit_handler = editor._on_preview_edit_committed
            view.inline_edit_commit_failed, view.set_markdown = Mock(), Mock()
            view.decode_scroll_restore = float
            gap = dict(kind='prose-gap', raw='\n', offset=len(initial) - 1, end=len(initial), document=initial)
            view.editable_source = lambda _: gap
            editor._on_preview_edit_drafted('0', '', '0')
            self.assertTrue(editor.save_if_modified())
            # Inserting a plugin re-renders and reuses edit indices. The previous
            # empty input must not claim the lesson's source or its new values.
            inserted = initial[:-1] + lesson + '\n'
            editor.detail_edit.setPlainText(inserted)
            view.editable_source = lambda _: dict(kind='plugin', raw=lesson, nth=0)
            dialog = self.dialog(lesson, lambda value:
                preview_module.MarkdownPreview._commit_source_edit(view, '0', value, '0'))
            dialog.inputs['param'].setText('example_auto')
            dialog.save()
            self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted, dialog.error.text())
            self.assertEqual(path.read_text(encoding='utf-8'), inserted.replace('name: example', 'name: example, param: example_auto'))
            self.assertIsNone(editor._pending_preview_edit)

    def test_missing_required_parameter_does_not_close_or_commit(self):
        commits = []
        dialog = self.dialog('```lesson { name: example }\n```', commits.append)
        dialog.inputs['name'].clear()
        dialog.save()
        self.assertFalse(commits)
        self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
        self.assertIn('请填写经验名称', dialog.error.text())

    def test_settings_preserve_crlf_task_states_conclusions_and_nested_contents(self):
        raw = ('  ````tasklist { name: "Old", custom: ["a", "b"] }\r\n'
               '- [✓] Finished\r\n  Body  \r\n```gitbash\r\necho keep\r\n```\r\n'
               '<!-- wb-ai-conclusion:start -->\r\n> Conclusion\r\n'
               '<!-- wb-ai-conclusion:end -->\r\n\r\n  ````  ')
        dialog = self.dialog(raw)
        self.assertEqual(dialog.updated_source(), raw)
        dialog.inputs['name'].setText('New')
        updated = dialog.updated_source()
        self.assertEqual(plugin_source(updated)['body'], plugin_source(raw)['body'])
        self.assertTrue(updated.startswith('  ````tasklist'))
        self.assertTrue(updated.endswith('  ````  '))
        self.assertEqual(parse_info_rest(plugin_source(updated)['args'])[0]['custom'], ['a', 'b'])

    def test_settings_preserve_boolean_and_list_parameter_types(self):
        dialog = self.dialog('```powershell { output: ["a.log", "b.log"], enabled: false }\necho hi\n```')
        self.assertIs(dialog.inputs['enabled'].currentData(), False)
        dialog.inputs['output'].setPlainText('a.log\nE:/new path/b.log')
        updated = dialog.updated_source()
        params = parse_info_rest(plugin_source(updated)['args'])[0]
        self.assertEqual(params['output'], ['a.log', 'E:/new path/b.log'])
        self.assertIs(params['enabled'], False)

    def test_show_title_setting_is_a_boolean(self):
        dialog = self.dialog('```output { path: report.md }\n```')
        widget = dialog.inputs['show_title']
        widget.setCurrentIndex(widget.findData(False))
        self.assertEqual(parse_info_rest(plugin_source(dialog.updated_source())['args'])[0]['show_title'], False)

    def test_lesson_front_matter_declares_multiline_and_dropdown_parameters(self):
        from ui.widgets.combo_box import ChoiceBox
        from PyQt6.QtWidgets import QLineEdit, QPlainTextEdit
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'declared.md').write_text(
                '---\n'
                'description: 检测二进制\n'
                'parameters:\n'
                '  files: { label: 文件, multiline: true, required: true, placeholder: 每行一个文件 }\n'
                '  mode:\n'
                '    label: 配置模式\n'
                '    choices: [cmake, configure]\n'
                '    default: cmake\n'
                '    labels: { configure: configure（autotools） }\n'
                '---\n'
                '# 标题\n'
                '```powershell\n{{mode}}\n{{files}}\n```\n', encoding='utf-8')
            raw = '```lesson { name: declared }\n```'
            dialog = self.dialog(raw, lesson_path=root)
            # 按 front matter 的声明顺序排号：正文里 mode 先出现，表单仍是 files 在前
            self.assertEqual(list(dialog.inputs), ['name', 'files', 'mode'])
            files, mode = dialog.inputs['files'], dialog.inputs['mode']
            self.assertIsInstance(files, QPlainTextEdit)
            self.assertEqual(files.placeholderText(), '每行一个文件')
            self.assertIsInstance(mode, ChoiceBox)
            self.assertEqual([mode.itemData(i) for i in range(mode.count())], [None, 'cmake', 'configure'])
            self.assertEqual([mode.itemText(i) for i in range(mode.count())],
                             ['默认（cmake）', 'cmake', 'configure（autotools）'])
            self.assertEqual(dialog.findChild(QLabel, 'lessonParameterLabel_files').text(), '参数 1 · 文件（必填）')
            self.assertEqual(dialog.findChild(QLabel, 'lessonParameterLabel_mode').text(), '参数 2 · 配置模式')
            dialog.save()  # 必填的多行参数没填：不关窗、不提交
            self.assertEqual(dialog.result(), QDialog.DialogCode.Rejected)
            self.assertIn('请填写文件', dialog.error.text())

            files.setPlainText('E:\\out dir\\a.so\n\n/tmp/b.so\n')
            mode.setCurrentIndex(mode.findData('configure'))
            updated = dialog.updated_source()
            params = parse_info_rest(plugin_source(updated)['args'])[0]
            self.assertEqual(params, dict(name='declared', files=['E:\\out dir\\a.so', '/tmp/b.so'], mode='configure'))
            reopened = self.dialog(updated, lesson_path=root)
            self.assertEqual(reopened.updated_source(), updated)  # 已保存的值回显，不改写源码
            self.assertEqual(reopened.inputs['files'].toPlainText(), 'E:\\out dir\\a.so\n/tmp/b.so')
            self.assertEqual(reopened.inputs['mode'].currentData(), 'configure')
            context = PluginContext(lesson_path=root)
            render_markdown(updated, context)
            self.assertEqual(context.code_blocks[0]['code'].splitlines(),
                             ['configure', 'E:/out dir/a.so', '/tmp/b.so'])

            reopened.inputs['files'].clear()
            reopened.save()
            self.assertEqual(reopened.result(), QDialog.DialogCode.Rejected)
            self.assertIn('请填写文件', reopened.error.text())

    def test_broken_lesson_declaration_keeps_parameters_editable_as_plain_inputs(self):
        from PyQt6.QtWidgets import QLineEdit
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'broken.md').write_text(
                '---\nparameters:\n  mode: { choices: cmake }\n---\n{{mode}}\n', encoding='utf-8')
            dialog = self.dialog('```lesson { name: broken, mode: cmake }\n```', lesson_path=root)
            self.assertIn('经验参数声明无法读取', dialog._lesson_notice.text())
            self.assertIn('mode 的 choices 必须是字符串列表', dialog._lesson_notice.text())
            self.assertIsInstance(dialog.inputs['mode'], QLineEdit)
            self.assertEqual(dialog.inputs['mode'].text(), 'cmake')

    def test_switching_to_a_lesson_with_another_declaration_rebuilds_the_input(self):
        from ui.widgets.combo_box import ChoiceBox
        from PyQt6.QtWidgets import QLineEdit
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'a.md').write_text(
                '---\nparameters:\n  shared: { label: 档位, choices: [p, q] }\n---\n{{shared}}\n', encoding='utf-8')
            Path(root, 'b.md').write_text('{{shared}}\n', encoding='utf-8')
            dialog = self.dialog('```lesson { name: b, shared: p }\n```', lesson_path=root)
            self.assertIsInstance(dialog.inputs['shared'], QLineEdit)
            dialog.inputs['name'].setText('a')
            mode = dialog.inputs['shared']
            self.assertIsInstance(mode, ChoiceBox)
            self.assertEqual([mode.itemData(i) for i in range(mode.count())], [None, 'p', 'q'])
            mode.setCurrentIndex(mode.findData('q'))  # 未保存的输入
            dialog.inputs['name'].setText('b')
            self.assertIsInstance(dialog.inputs['shared'], QLineEdit)
            self.assertEqual(dialog.inputs['shared'].text(), 'q')
            params = lambda: parse_info_rest(plugin_source(dialog.updated_source())['args'])[0]
            self.assertEqual(params(), dict(name='b', shared='q'))
            dialog.inputs['name'].setText('a')
            self.assertIsInstance(dialog.inputs['shared'], ChoiceBox)
            self.assertEqual(dialog.inputs['shared'].currentData(), 'q')
            self.assertEqual(params(), dict(name='a', shared='q'))

    def test_lesson_declaration_matches_the_settings_field_contract(self):
        from dataclasses import fields
        from core.md_plugins.lesson import LessonParameter
        from ui.components.plugin_edit_dialog import ParameterField
        self.assertEqual([spec.name for spec in fields(ParameterField)],
                         list(LessonParameter.__dataclass_fields__)[:len(fields(ParameterField))])

    def test_real_sec_binary_check_lesson_offers_files_first_then_the_mode_dropdown(self):
        from ui.widgets.combo_box import ChoiceBox
        from PyQt6.QtWidgets import QLineEdit, QPlainTextEdit
        from core.md_plugins.lesson import lesson_entry
        library = Path(__file__).resolve().parents[1] / 'externals/lessons'
        if not os.path.isfile(lesson_entry(str(library), 'sec-binary-check')):
            self.skipTest('Optional external lesson library is not installed')
        dialog = self.dialog('```lesson { name: sec-binary-check }\n```', lesson_path=str(library))
        # 表单顺序 = front matter 的声明顺序：文件 → 公共目录 → 配置模式
        self.assertEqual(list(dialog.inputs), ['name', 'binaries', 'base_dir', 'config_mode'])
        self.assertIsInstance(dialog.inputs['binaries'], QPlainTextEdit)
        base = dialog.inputs['base_dir']
        self.assertIsInstance(base, QLineEdit)  # 公共目录：单行、可选
        self.assertTrue(dialog.findChild(QLabel, 'lessonParameterLabel_base_dir').text().endswith('公共目录'))
        saved = lambda: parse_info_rest(plugin_source(dialog.updated_source())['args'])[0]
        dialog.inputs['binaries'].setPlainText('libdemo.so')  # 必填项有值才能生成参数区
        base.setText('E:/out libs/arm64-v8a')
        self.assertEqual(saved(), dict(name='sec-binary-check', binaries=['libdemo.so'],
                                       **{'base_dir': 'E:/out libs/arm64-v8a'}))
        base.clear()  # 可选：没填就不写这个键
        self.assertEqual(saved(), dict(name='sec-binary-check', binaries=['libdemo.so']))
        mode = dialog.inputs['config_mode']
        self.assertIsInstance(mode, ChoiceBox)
        self.assertEqual([mode.itemData(i) for i in range(mode.count())],
                         [None, 'cmake', 'configure', 'gn', 'makefile', 'meson', 'go'])
        self.assertEqual(mode.currentText(), '默认（cmake）')

    def test_aliases_expose_settings_without_changing_the_plugin_name(self):
        for name in ('ps', 'pwsh', 'bash', 'git_bash', 'flowchart_ai'):
            with self.subTest(alias=name):
                raw = f'```{name}\ncontents\n```'
                dialog = self.dialog(raw)
                key = 'direction' if name == 'flowchart_ai' else 'output'
                self.assertIn(key, dialog.inputs)
                self.assertEqual(dialog.updated_source(), raw)

    def test_body_edit_preserves_parameters_and_widens_fence(self):
        raw = '```action { custom: false }\r\nSummary\r\n```'
        dialog = self.dialog(raw, edit_content=True)
        self.assertEqual(dialog.tabs.currentIndex(), 1)
        dialog.body_edit.setPlainText('Summary\n```powershell\necho hi\n```')
        updated = dialog.updated_source()
        self.assertTrue(updated.startswith('````action { custom: false }\r\n'))
        self.assertTrue(updated.endswith('\r\n````'))
        self.assertEqual(plugin_body(updated), dialog.body_edit.toPlainText())

    def test_replacing_second_nested_plugin_preserves_all_other_source_bytes(self):
        child = '```lesson { name: example }\r\n```'
        raw = ('`````loop { name: outer }\r\n## 执行\r\n'
               '````tasklist\r\n- [✓] First\r\n' + child + '\r\n\r\n'
               '- [ ] Second\r\n' + child + '\r\nKeep  \r\n````\r\n`````')
        updated = update_plugin(child, {'name': 'example', 'param': 'E:/changed'})
        result = replace_nested(raw, child, updated, 1)
        at = raw.rfind(child)
        self.assertEqual(result, raw[:at] + updated + raw[at + len(child):])

    def test_loop_rejects_invalid_concurrency_without_losing_input(self):
        raw = TEMPLATES[0].fence
        dialog = self.dialog(raw)
        dialog.inputs['concurrency'].setText('0')
        dialog.save()
        self.assertIn('concurrency 必须为正整数', dialog.error.text())
        self.assertEqual(dialog.inputs['concurrency'].text(), '0')

    def test_flowchart_direction_setting_updates_effective_direction(self):
        from core.md_plugins.flowchart_ai import parse_flowchart_fences
        raw = ('````flowchart { name: test, direction: LR }\n'
               'graph TD\n[✓] build: Build\n```powershell\ngraph BT\n```\n````')
        dialog = self.dialog(raw)
        self.assertEqual(dialog.inputs['direction'].currentData(), 'TD')
        self.assertEqual(dialog.updated_source(), raw)
        dialog.inputs['direction'].setCurrentIndex(dialog.inputs['direction'].findData('RL'))
        updated = dialog.updated_source()
        self.assertEqual(parse_flowchart_fences(updated)[0].direction, 'RL')
        self.assertIn('[✓] build: Build\n```powershell\ngraph BT\n```', updated)
        dialog.inputs['direction'].setCurrentIndex(0)
        updated = dialog.updated_source()
        self.assertNotIn('direction:', updated)
        self.assertEqual(parse_flowchart_fences(updated)[0].direction, 'TD')


class PluginSettingsMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def open_menu(self, raw, choice, interact, *, target=None, occurrence=0, row=-1, during_menu=None):
        view = QWidget()
        self.addCleanup(view.close)
        entry = dict(kind='plugin', raw=raw, nth=0)
        commits = []
        view._inline_edit = True
        view._last_render_token = 1
        view.editable_source = lambda _: entry
        view.edit_block_committed = SimpleNamespace(emit=lambda *args: commits.append(args))
        view._on_task_edit = lambda *args: commits.append(('task_edit', *args))
        dialogs = []
        def choose(menu, *_):
            labels = [action.text() for action in menu.actions()]
            for label in ('插件设置', '修改插件内容', '删除当前插件'):
                self.assertIn(label, labels)
            if during_menu:
                during_menu(view, entry)
            return next(action for action in menu.actions() if action.text() == choice)
        def edit(dialog):
            dialogs.append(dialog)
            interact(dialog, view, entry)
            return dialog.result()
        with patch.object(QMenu, 'exec', choose), patch.object(PluginEditDialog, 'exec', edit), \
             patch.object(preview_module.QMessageBox, 'information') as notice:
            preview_module.MarkdownPreview._on_task_context(view, '0', row, '120', target, occurrence)
        return commits, dialogs, notice

    def test_settings_menu_saves_only_selected_occurrence(self):
        child = '```lesson { name: example }\n```'
        raw = '````tasklist\n- [ ] First\n' + child + '\n- [✓] Second\n' + child + '\n````'
        def edit(dialog, *_):
            dialog.inputs['param'].setText('E:/new project')
            dialog.save()
        commits, dialogs, notice = self.open_menu(raw, '插件设置', edit, target=child, occurrence=1)
        expected = child.replace('name: example', 'name: example, param: "E:/new project"')
        at = raw.rfind(child)
        self.assertEqual(commits, [('0', raw[:at] + expected + raw[at + len(child):], '120')])
        self.assertEqual(dialogs[0].result(), QDialog.DialogCode.Accepted)
        notice.assert_not_called()

    def test_modify_content_opens_body_tab_and_commits(self):
        def edit(dialog, *_):
            self.assertEqual(dialog.tabs.currentIndex(), 1)
            dialog.body_edit.setPlainText('echo changed')
            dialog.save()
        commits, _, _ = self.open_menu('```gitbash\necho old\n```', '修改插件内容', edit)
        self.assertEqual(commits, [('0', '```gitbash\necho changed\n```', '120')])

    def test_cancel_and_unchanged_save_do_not_commit(self):
        for interact in (lambda dialog, *_: dialog.reject(), lambda dialog, *_: dialog.save()):
            with self.subTest(interact=interact):
                commits, _, _ = self.open_menu('```gitbash\necho old\n```', '插件设置', interact)
                self.assertFalse(commits)

    def test_stale_dialog_rejects_save_and_keeps_edited_parameters(self):
        for change in (lambda view, _: setattr(view, '_last_render_token', 2),
                       lambda _, entry: entry.update(raw='changed')):
            def edit(dialog, view, entry):
                dialog.inputs['param'].setText('E:/draft')
                change(view, entry)
                dialog.save()
                self.assertIn('插件已在编辑期间变化', dialog.error.text())
                self.assertEqual(dialog.inputs['param'].text(), 'E:/draft')
            commits, dialogs, _ = self.open_menu('```lesson { name: example }\n```', '插件设置', edit)
            self.assertFalse(commits)
            self.assertEqual(dialogs[0].result(), QDialog.DialogCode.Rejected)

    def test_stale_menu_never_opens_the_settings_dialog(self):
        commits, dialogs, notice = self.open_menu('```gitbash\necho hi\n```', '插件设置', lambda *_: None,
            during_menu=lambda view, _: setattr(view, '_last_render_token', 2))
        self.assertFalse(commits)
        self.assertFalse(dialogs)
        notice.assert_called_once()

    def test_missing_nested_target_is_rejected_before_editing(self):
        commits, dialogs, notice = self.open_menu('```lesson { name: example }\n```', '插件设置', lambda *_: None,
            target='```gitbash\necho hi\n```')
        self.assertFalse(commits)
        self.assertFalse(dialogs)
        notice.assert_called_once()

    def test_task_row_has_an_edit_action_using_the_existing_task_editor(self):
        raw = '```tasklist\n- [ ] First\nBody\n```'
        commits, dialogs, _ = self.open_menu(raw, '修改此任务', lambda *_: None, row=0)
        self.assertEqual(commits, [('task_edit', '0', raw, 0, '120', 0)])
        self.assertFalse(dialogs)


class PluginSourceOwnerTests(unittest.TestCase):
    def test_javascript_context_menu_targets_real_source_and_counts_only_stored_plugins(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js is required for the context-menu event test')
        handler = preview_module._read_asset('preview_context_menu.js')
        script = r'''
const assert = require('node:assert/strict');
let callback, received;
const window = {getSelection: () => ({isCollapsed: true})};
const bridge = {onPluginContext: (...args) => received = args};
const document = {addEventListener: (_, fn) => callback = fn, querySelector: () => null};
function wbScrollAnchor() { return '120'; }
class Element {
  constructor(parent, raw, container, editable = false) {
    this.parentElement = parent; this.children = []; this.dataset = {};
    if (parent) parent.children.push(this);
    if (raw) this.dataset.wbPluginSource = Buffer.from(raw).toString('base64');
    if (container !== undefined) this.dataset.wbPluginContainer = String(container);
    if (editable) this.dataset.wbEdit = '0';
  }
  closest(selector) {
    for (let el = this; el; el = el.parentElement) {
      if (selector === '[data-wb-edit]' && el.dataset.wbEdit !== undefined) return el;
      if (selector === '[data-wb-plugin-source]' && el.dataset.wbPluginSource) return el;
    }
    return null;
  }
  querySelector() { return null; }
  querySelectorAll() { return this.children.flatMap(el => [el, ...el.querySelectorAll()]); }
}
function click(target) {
  received = null;
  callback({target, preventDefault() {}, stopPropagation() {}});
  return received;
}
'''
        script += preview_module._read_asset('prose_selection.js').split('function wbProseSelectionInside',1)[0]
        script += preview_module._read_asset('plugin_actions.js')
        script += handler
        script += r'''
const outer = new Element(null, 'outer tasklist', true, true);
const lesson = new Element(outer, 'lesson reference', false);
const generated = new Element(lesson, 'same command', false);
const first = new Element(outer, 'same command', false);
const second = new Element(outer, 'same command', false);
assert.equal(click(generated)[1], 'lesson reference');
assert.equal(click(generated)[5], 'same command');
assert.equal(click(first)[1], 'same command');
assert.equal(click(first)[4], 0);
assert.equal(click(second)[4], 1);
assert.equal(click(outer)[1], 'outer tasklist');
const readonly = new Element(null, 'readonly lesson', false);
const readonlyCommand = new Element(readonly, 'readonly command', false);
assert.equal(click(readonlyCommand)[0], '');
assert.equal(click(readonlyCommand)[1], 'readonly lesson');
assert.equal(click(readonlyCommand)[5], 'readonly command');
assert.equal(click(new Element(null)), null);
console.log(JSON.stringify({cases: 7}));
'''
        result = subprocess.run([node, '-e', script], capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)['cases'], 7)


if __name__ == '__main__':
    unittest.main()
