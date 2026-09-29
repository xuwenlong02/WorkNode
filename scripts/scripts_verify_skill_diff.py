"""Review previews must show the exact replacement that acceptance will apply."""
import os
import sys
import json
import unittest
from pathlib import Path
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PyQt6.QtWidgets import QApplication
from core.skill_diff import location, diff_html, comparison_rows, comparison_html
from PyQt6.QtCore import QUrl
from ui.components.skill_diff_view import SkillDiffView
from core.skill_issues import parse_review_issues, apply_patches, new_review_run
from ui.components.skill_issue_board import SkillIssueBoard

app = QApplication.instance() or QApplication([])


class DiffTests(unittest.TestCase):
    source = '# 标题😀\n\n## 检查\n保留这一段原始说明。\n结尾\n'

    def issues(self, **extra):
        item = dict(severity='警告', anchor='保留这一段原始说明。', problem='缺少验证',
                    start_line=999, start_column=999,
                    suggestions=[dict(label='补充', new_text='检查并验证结果。', note='防止遗漏')])
        item.update(extra)
        return parse_review_issues(json.dumps(dict(issues=[item]), ensure_ascii=False), self.source)

    def test_verified_location_ignores_wrong_model_line(self):
        issues, _ = self.issues()
        self.assertEqual(issues[0].line, 4)
        self.assertIn('第 4 行第 1 列', location(self.source, issues[0].span))
        html = diff_html(self.source, issues[0].span, '<script>新内容</script>', 'SKILL.md')
        self.assertIn('-保留这一段原始说明。', html)
        self.assertIn('+&lt;script&gt;新内容&lt;/script&gt;', html)
        self.assertIn('@@', html)
        self.assertNotIn('<script>', html)

    def test_wrong_file_rejected(self):
        issues, note = self.issues(file='references/other.md')
        self.assertFalse(issues)
        self.assertTrue(note)

    def test_source_selection_and_live_edit_match_applied_patch(self):
        issues, _ = self.issues()
        board = SkillIssueBoard()
        board.set_source(self.source, 'E:/skills/example/SKILL.md')
        board.set_issues(issues)
        self.assertTrue(board.source_preview.isHidden())
        card = board._cards[issues[0].issue_id]
        card.source_requested.emit(*issues[0].span)
        self.assertFalse(board.source_preview.isHidden())
        self.assertEqual(board.source_preview.textCursor().selectedText(), issues[0].anchor)
        card._on_modify_clicked()
        card.modify_edit.setPlainText('用户修改的中文内容')
        self.assertIn('+用户修改的中文内容', card.live_diff.toPlainText())
        result, applied, conflicts = apply_patches(self.source, issues, board.decisions())
        self.assertTrue(applied)
        self.assertFalse(conflicts)
        self.assertIn('用户修改的中文内容', result)
        card.set_decision(dict(action='modify', text=''))
        self.assertEqual(card.modify_edit.toPlainText(), '')
        result, _, _ = apply_patches(self.source, issues, board.decisions())
        self.assertNotIn(issues[0].anchor, result)
        board.close()

    def test_long_diff_not_truncated(self):
        old = '\n'.join('old'+str(i) for i in range(30))
        html = diff_html(old, (0, len(old)), 'new', 'SKILL.md')
        self.assertIn('-old29', html)

    def test_aligned_rows_preserve_both_files_and_real_line_numbers(self):
        old = ''.join(f'原文 {i}\n' for i in range(40))
        new = old.replace('原文 8\n', '新增 A\n新增 B\n').replace('原文 28\n', '')
        rows, added, removed = comparison_rows(old, new)
        self.assertEqual((added, removed), (2, 2))
        flat = []
        for row in rows:
            flat.extend(row[2] if row[0] == 'gap' else [row])
        self.assertEqual(''.join(r[2] for r in flat), old)
        self.assertEqual(''.join(r[4] for r in flat), new)
        self.assertEqual([r[1] for r in flat if r[1]], list(range(1, 41)))
        self.assertEqual([r[3] for r in flat if r[3]], list(range(1, 41)))
        self.assertTrue(any(r[1] is None for r in flat))
        self.assertTrue(any(r[3] is None for r in flat))

    def test_expand_between_changes_and_collapse_header(self):
        old = ''.join(f'line {i}\n' for i in range(50))
        new = old.replace('line 10\n', '<script>安全显示</script>\n').replace('line 40\n', '改动\n')
        view = SkillDiffView()
        view.set_comparison(old, (0, len(old)), new, 'SKILL.md')
        table = view.browser.document().rootFrame().childFrames()[0]
        self.assertEqual([w.rawValue() for w in table.format().columnWidthConstraints()],
                         [5, 45, 5, 45])
        self.assertNotIn('line 25', view.toPlainText())
        gaps = [r for r in view._rows if r[0] == 'gap']
        self.assertEqual(len(gaps), 3)
        view._expand(QUrl('gap:' + gaps[1][1]))
        self.assertIn('line 25', view.toPlainText())
        self.assertNotIn('line 0', view.toPlainText())
        self.assertNotIn('<script>', comparison_html(view._rows, view._expanded))
        view.toggle.setChecked(False)
        self.assertTrue(view.browser.isHidden())
        view.toggle.setChecked(True)
        self.assertFalse(view.browser.isHidden())
        view._expand(QUrl('gap:' + gaps[1][1]))
        self.assertNotIn('line 25', view.toPlainText())
        view.close()

    def test_empty_files_and_final_newline_difference(self):
        rows, added, removed = comparison_rows('', '新行')
        self.assertEqual((added, removed), (1, 0))
        self.assertIsNone(rows[0][1])
        rows, added, removed = comparison_rows('相同\n', '相同')
        self.assertEqual((added, removed), (1, 1))
        self.assertIn('文件末尾无换行', comparison_html(rows, set()))

    def test_stale_review_preserves_diff_but_cannot_be_accepted(self):
        issues, _ = self.issues()
        payload = new_review_run('example', self.source, issues=issues)
        self.assertEqual(payload['source_text'], self.source)
        board = SkillIssueBoard()
        board.set_source(payload['source_text'])
        board.set_issues(issues, stale=True)
        card = board._cards[issues[0].issue_id]
        self.assertFalse(card.accept_btn.isEnabled())
        self.assertFalse(card.modify_btn.isEnabled())
        self.assertIn('-保留这一段原始说明。', card._diff('新的说明'))
        board.close()


if __name__ == '__main__':
    unittest.main()
