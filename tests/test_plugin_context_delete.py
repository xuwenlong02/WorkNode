"""Context deletion must target one plugin and preserve the surrounding task."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

import ui.widgets.markdown_preview as preview_module
from PyQt6.QtWidgets import QApplication, QDialog, QLineEdit, QListWidget, QMenu, QWidget
from core.md_plugins.templates import TEMPLATES
from ui.components.schedule_editor import ScheduleEditor
from ui.components.skills_picker_dialog import SkillsPickerDialog


class PluginContextDeleteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def delete(self, raw, target=None, occurrence=0, during_menu=None, row=-1):
        entry = dict(kind='plugin', raw=raw, nth=0)
        commits = []
        view = SimpleNamespace(
            _inline_edit=True, _last_render_token=1,
            editable_source=lambda _: entry,
            edit_block_committed=SimpleNamespace(emit=lambda *args: commits.append(args)),
        )
        def choose(menu, *_):
            labels = [action.text() for action in menu.actions()]
            self.assertIn('删除当前插件', labels)
            if row >= 0:
                self.assertIn('删除此任务（含正文）', labels)
            if during_menu:
                during_menu(view, entry)
            return next(action for action in menu.actions() if action.text() == '删除当前插件')
        with patch.object(preview_module, 'QMenu', side_effect=lambda _: QMenu()), \
             patch.object(QMenu, 'exec', choose), \
             patch.object(preview_module.QMessageBox, 'information') as notice:
            preview_module.MarkdownPreview._on_task_context(view, '0', row, '120', target, occurrence)
        return commits, notice

    def test_every_plugin_template_has_whole_plugin_deletion(self):
        for template in TEMPLATES:
            with self.subTest(plugin=template.name):
                commits, notice = self.delete(template.fence)
                self.assertEqual(commits, [('0', '', '120')])
                notice.assert_not_called()

    def test_task_row_keeps_delete_task_and_can_delete_the_whole_plugin(self):
        commits, _ = self.delete('```tasklist\n- [ ] One\nbody\n```', row=0)
        self.assertEqual(commits, [('0', '', '120')])

    def test_only_second_identical_nested_plugin_is_deleted_and_crlf_is_preserved(self):
        child = '```powershell\r\nWrite-Output keep\r\n```'
        raw = ('````tasklist\r\n- [ ] First\r\n' + child + '\r\n\r\n'
               '- [ ] Second\r\n' + child + '\r\nKeep the task body.\r\n````')
        commits, notice = self.delete(raw, child, occurrence=1)
        at = raw.rfind(child)
        self.assertEqual(commits, [('0', raw[:at] + raw[at + len(child):], '120')])
        notice.assert_not_called()

    def test_stale_menu_is_rejected_after_switching_tasks(self):
        commits, notice = self.delete('```gitbash\necho hi\n```',
                                      during_menu=lambda view, _: setattr(view, '_last_render_token', 2))
        self.assertFalse(commits)
        notice.assert_called_once()

    def test_source_changed_in_place_while_menu_was_open_is_rejected(self):
        commits, notice = self.delete('```gitbash\necho hi\n```',
                                      during_menu=lambda _, entry: entry.update(raw='changed'))
        self.assertFalse(commits)
        notice.assert_called_once()

    def test_missing_nested_source_is_not_deleted(self):
        commits, notice = self.delete('```lesson { name: example }\n```', '```gitbash\necho hi\n```')
        self.assertFalse(commits)
        notice.assert_called_once()

    def test_readonly_preview_cannot_delete(self):
        with patch.object(preview_module, 'QMenu') as menu:
            preview_module.MarkdownPreview._on_task_context(SimpleNamespace(_inline_edit=False), '0', -1, '0')
        menu.assert_not_called()

    def test_lesson_rows_match_skill_picker_and_insertion_still_works(self):
        import ui.components.schedule_editor as editor_module
        parent = QWidget()
        inserted = []
        parent._insert_at_cursor = inserted.append
        skills = SkillsPickerDialog(None, ['example'], [])
        skill_list = skills.findChild(QListWidget, 'sessionSkillsList')
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'example.md').write_text('# Example', encoding='utf-8')
            def choose(dialog):
                lessons = dialog.findChild(QListWidget, 'lessonPickerList')
                self.assertEqual(lessons.spacing(), skill_list.spacing())
                self.assertGreaterEqual(lessons.sizeHintForRow(0), 52)
                self.assertEqual(lessons.sizeHintForRow(0), skill_list.sizeHintForRow(0))
                self.assertTrue(lessons.uniformItemSizes())
                self.assertGreaterEqual(dialog.width(), skills.minimumWidth())
                self.assertGreater(dialog.maximumWidth(), dialog.minimumWidth())
                dialog.findChild(QLineEdit).setText('project=E:/sample')
                return QDialog.DialogCode.Accepted
            with patch.object(editor_module, 'load_settings', return_value=SimpleNamespace(lesson_path=root)), \
                 patch.object(QDialog, 'exec', choose):
                ScheduleEditor._show_lessons_menu(parent)
        self.assertEqual(inserted, ['@LESSON example(project=E:/sample)\n'])
        parent.close()
        skills.close()

    def test_lesson_picker_lists_folder_lessons_by_folder_name(self):
        import ui.components.schedule_editor as editor_module
        parent = QWidget()
        inserted = []
        parent._insert_at_cursor = inserted.append
        with tempfile.TemporaryDirectory() as root:
            # 一个经验一个文件夹：经验名 = 文件夹名；没有入口文件的文件夹（公共脚本、材料）不算经验
            Path(root, '打包').mkdir()
            Path(root, '打包', '打包.md').write_text('---\ndescription: 交付件打包流程\n---\n', encoding='utf-8')
            Path(root, '_tools').mkdir()
            Path(root, 'keys').mkdir()
            Path(root, 'loose.md').write_text('# 平铺的旧写法\n', encoding='utf-8')
            def choose(dialog):
                lessons = dialog.findChild(QListWidget, 'lessonPickerList')
                self.assertEqual([lessons.item(row).text() for row in range(lessons.count())], ['loose', '打包'])
                self.assertEqual(lessons.item(1).toolTip(), '打包\n交付件打包流程')
                lessons.setCurrentRow(1)
                dialog.findChild(QLineEdit).setText('project=E:/sample')
                return QDialog.DialogCode.Accepted
            with patch.object(editor_module, 'load_settings', return_value=SimpleNamespace(lesson_path=root)), \
                 patch.object(QDialog, 'exec', choose):
                ScheduleEditor._show_lessons_menu(parent)
        self.assertEqual(inserted, ['@LESSON 打包(project=E:/sample)\n'])
        parent.close()

    def test_plugin_menu_accepts_templates_created_before_description_field_was_added(self):
        from ui.components.plugin_menu import add_plugin_menu_item
        menu = QMenu()
        legacy_template = SimpleNamespace(name='example', summary='Existing summary', usage='Existing usage')
        action = add_plugin_menu_item(menu, legacy_template)
        self.assertEqual(action.data(), 'example')
        self.assertEqual(menu.actions()[1].defaultWidget().text(), 'Existing summary')


if __name__ == '__main__':
    unittest.main()
