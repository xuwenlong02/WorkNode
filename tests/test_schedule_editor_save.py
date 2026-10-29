"""Save real schedule fragments with fake widgets; no WebEngine or user files."""
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import Mock

from core.project.schedule_parser import parse_schedule
from models.data_models import WorkStatus
from ui.components.schedule_editor import ScheduleEditor


class ScheduleEditorSaveTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'schedule.md'

    def editor(self, document, path=(1,)):
        self.path.write_text(document, encoding='utf-8', newline='')
        step = parse_schedule(str(self.path))
        for index in path:
            step = step.children[index]
        self.text = ''
        editor = SimpleNamespace(
            _current_step=step, _schedule_path=str(self.path),
            _materialize_pending_preview_edit=lambda: True,
            detail_edit=SimpleNamespace(toPlainText=lambda: self.text),
            log_message=SimpleNamespace(emit=Mock()), saved=SimpleNamespace(emit=Mock()),
        )
        editor._find_heading_range = lambda lines, selected: ScheduleEditor._find_heading_range(
            editor, lines, selected)
        editor._extract_heading_from_raw = lambda raw: ScheduleEditor._extract_heading_from_raw(editor, raw)
        editor.save = lambda: ScheduleEditor.save(editor)
        with self.path.open(encoding='utf-8') as stream:
            lines = stream.readlines()
        start, end = editor._find_heading_range(lines, step)
        self.text = ''.join(lines[start:end]).rstrip('\n')
        editor._saved_editor_text = self.text
        return editor

    def save(self, editor):
        return ScheduleEditor.save_if_modified(editor)

    def test_rename_then_edit_again_keeps_current_step_in_sync(self):
        before = '# 1. 了解项目 [未开始]\n保留第一步\n\n'
        editor = self.editor(before + '# 2. 开始工作 [未开始]\n旧正文\n')
        self.text = '# 2. 编译安装 [未开始]\n第一次编辑\n'
        self.assertTrue(self.save(editor))
        self.assertEqual(editor._current_step.title, '2. 编译安装')
        self.assertEqual(editor._current_step.source_path, (1,))
        self.text += '第二次编辑\n'
        self.assertTrue(self.save(editor))
        self.assertEqual(self.path.read_text('utf-8'), before + self.text)
        self.assertEqual(editor.saved.emit.call_count, 2)

    def test_already_renamed_file_recovers_stale_editor_title_without_losing_draft(self):
        before = '# 1. 了解项目 [未开始]\n保留第一步\n\n'
        editor = self.editor(before + '# 2. 开始工作 [未开始]\n旧正文\n')
        self.path.write_text(before + '# 2. 编译按照 [未开始]\n已保存正文\n', encoding='utf-8')
        self.text = '# 2. 编译按照 [未开始]\n已保存正文\n尚未保存的新内容\n'
        self.assertTrue(self.save(editor))
        self.assertEqual(self.path.read_text('utf-8'), before + self.text)
        self.assertEqual(editor._current_step.title, '2. 编译按照')
        self.assertEqual(editor._saved_editor_text, self.text)

    def test_all_status_suffixes_are_removed_from_identity_but_preserved_on_disk(self):
        for status in WorkStatus:
            with self.subTest(status=status.value):
                editor = self.editor(f'# 原标题 [{status.value}]\n正文\n', (0,))
                self.text = f'# 新标题 [{status.value}]\n修改正文\n'
                self.assertTrue(self.save(editor))
                self.assertEqual(editor._current_step.title, '新标题')
                self.assertEqual(editor._current_step.status, status)
                self.assertIn(f'# 新标题 [{status.value}]\n', self.path.read_text('utf-8'))

    def test_heading_without_status_is_renamed_and_gets_status_on_disk(self):
        editor = self.editor('# 原标题 [未开始]\n正文\n', (0,))
        self.text = '# 新标题\n新正文\n'
        self.assertTrue(self.save(editor))
        self.assertEqual(editor._current_step.title, '新标题')
        self.assertEqual(self.path.read_text('utf-8'), '# 新标题 [未开始]\n新正文\n')

    def test_extraction_skips_fences_and_preserves_unrelated_brackets(self):
        raw = '```text\n# 示例 [未开始]\n```\n## 构建 [Android] [正在进行]\n正文'
        self.assertEqual(ScheduleEditor._extract_heading_from_raw(None, raw), '构建 [Android]')

    def test_duplicate_renamed_titles_keep_the_selected_structural_occurrence(self):
        prefix = '# 阶段 [未开始]\n## 同名 [未开始]\n第一份必须保留\n'
        editor = self.editor(prefix + '## 原标题 [未开始]\n第二份\n', (0, 1))
        self.text = '## 同名 [未开始]\n第二份改名\n'
        self.assertTrue(self.save(editor))
        self.assertEqual(editor._current_step.source_path, (0, 1))
        self.text += '继续修改第二份\n'
        self.assertTrue(self.save(editor))
        self.assertEqual(self.path.read_text('utf-8'), prefix + self.text)

    def test_rename_fallback_does_not_overwrite_matching_title_in_another_step(self):
        original = ('# 阶段甲 [未开始]\n## 原标题 [未开始]\n本步骤\n'
                    '# 阶段乙 [未开始]\n## 新标题 [未开始]\n其他步骤\n')
        editor = self.editor(original, (0, 0))
        changed = original.replace('## 原标题 [未开始]', '## 外部改名 [未开始]')
        self.path.write_text(changed, encoding='utf-8')
        self.text = '## 新标题\n保留在编辑器的草稿\n'
        self.assertFalse(self.save(editor))
        self.assertEqual(self.path.read_text('utf-8'), changed)
        self.assertEqual(editor.detail_edit.toPlainText(), self.text)
        editor.saved.emit.assert_not_called()

    def test_crlf_document_renaming_updates_model_before_next_save(self):
        editor = self.editor('# 原标题 [未开始]\r\n第一行\r\n', (0,))
        self.text = '# 新标题 [未开始]\n第一行\n第二行\n'
        self.assertTrue(self.save(editor))
        self.assertEqual(editor._current_step.title, '新标题')
        self.text += '第三行\n'
        self.assertTrue(self.save(editor))
        self.assertEqual(self.path.read_text('utf-8'), self.text)


if __name__ == '__main__':
    unittest.main()
