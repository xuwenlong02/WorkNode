"""Review anchors survive unrelated edits and never guess between duplicate text."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.documents.reviews import DocumentReviewStore, locate_anchor, make_anchor, review_comments, build_review_prompt
from core.documents.review_mapping import review_source_map
from core.documents.working_copy import SaveConflict


class DocumentReviewTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.path = self.root / 'README.md'
        self.source = '# 设计\n\n蓝牙协议需要补充。\n\n结束。\n'
        self.path.write_text(self.source, encoding='utf-8')
        self.store = DocumentReviewStore(str(self.root))

    def test_notes_persist_separately_per_file_and_delete_without_touching_document(self):
        note = self.store.add(self.path, self.source, 3, 3, '请明确支持的协议版本')
        self.assertEqual(self.path.read_text('utf-8'), self.source)
        self.assertEqual(DocumentReviewStore(str(self.root)).load(self.path).comments[0], note)
        self.assertEqual(self.store.load(self.root / 'other/README.md').comments, ())
        self.store.delete(self.path, note['id'])
        self.assertEqual(self.store.load(self.path).comments, ())

    def test_location_moves_after_insertion_and_changed_text_remains_unlocated(self):
        anchor = make_anchor(self.source, 3)
        self.assertEqual(locate_anchor('前言\n' + self.source, anchor), (4, 4))
        self.assertIsNone(locate_anchor(self.source.replace('蓝牙协议', '连接协议'), anchor))
        last = make_anchor('last', 1)
        self.assertIsNone(locate_anchor('last changed', last))

    def test_context_distinguishes_duplicates_and_ambiguous_anchors_are_not_reassigned(self):
        source = 'first\nsame\nafter first\n\nsecond\nsame\nafter second\n'
        anchor = make_anchor(source, 6)
        self.assertEqual(locate_anchor('intro\n' + source, anchor), (7, 7))
        anchor = make_anchor('same\n', 1)
        self.assertIsNone(locate_anchor('same\nsame\n', anchor))

    def test_invalid_line_or_blank_note_does_not_create_review_record(self):
        for start, end, body in ((0, 1, 'note'), (3, 2, 'note'), (99, 99, 'note'), (1, 1, '  ')):
            with self.subTest(start=start, body=body), self.assertRaises(ValueError):
                self.store.add(self.path, self.source, start, end, body)
        self.assertFalse(self.store.path(self.path).exists())

    def test_relocating_a_saved_review_preserves_its_identity_body_and_document(self):
        note = self.store.add(self.path, self.source, 1, 1, '旧版意见需要重新定位')
        self.store.move(self.path, self.source, note['id'], 3, 3)
        saved = self.store.load(self.path).comments[0]
        self.assertEqual((saved['id'], saved['body'], saved['created_at']), (note['id'], note['body'], note['created_at']))
        self.assertEqual(saved['anchor']['start'], 3)
        self.assertEqual(saved['anchor']['exact'], '蓝牙协议需要补充。\n')
        self.assertEqual(self.path.read_text('utf-8'), self.source)
        with self.assertRaises(ValueError):
            self.store.move(self.path, self.source, 'missing', 1, 1)

    def test_two_reviewers_do_not_lose_notes_and_failed_save_keeps_existing_record(self):
        one = self.store.add(self.path, self.source, 1, 1, 'one')
        other = DocumentReviewStore(str(self.root))
        two = other.add(self.path, self.source, 3, 3, 'two')
        before = self.store.path(self.path).read_bytes()
        with patch('core.documents.reviews.atomic_write', side_effect=SaveConflict('changed')), self.assertRaises(SaveConflict):
            self.store.delete(self.path, one['id'])
        self.assertEqual(self.store.path(self.path).read_bytes(), before)
        other.delete(self.path, one['id'])
        self.assertEqual([note['id'] for note in self.store.load(self.path).comments], [two['id']])

    def test_corrupt_records_are_reported_without_overwrite(self):
        self.store.root.mkdir(parents=True)
        target = self.store.path(self.path)
        target.write_text('{broken', encoding='utf-8')
        with self.assertRaises(ValueError):
            self.store.add(self.path, self.source, 1, 1, 'new')
        self.assertEqual(target.read_text('utf-8'), '{broken')

    def test_rename_preserves_notes_and_never_overwrites_another_documents_notes(self):
        note = self.store.add(self.path, self.source, 3, 3, 'note')
        renamed = self.root / 'renamed.md'
        self.path.rename(renamed)
        self.store.rename(self.path, renamed)
        self.assertEqual(self.store.load(renamed).comments[0], note)
        self.assertEqual(self.store.load(self.path).comments, ())
        self.store.add(self.path, self.source, 1, 1, 'other')
        with self.assertRaises(ValueError):
            self.store.rename(renamed, self.path)
        self.assertEqual(len(self.store.load(renamed).comments), 1)

    def test_prompt_targets_exact_document_and_keeps_unlocated_notes_explicit(self):
        self.store.add(self.path, self.source, 3, 3, '请补充具体协议')
        changed = self.source.replace('蓝牙协议需要补充。', '已调整正文。')
        notes = review_comments(changed, self.store.load(self.path))
        prompt = build_review_prompt(self.path, changed, notes, '保持简洁')
        self.assertIn(json.dumps(str(self.path), ensure_ascii=False), prompt)
        self.assertIn('位置需重新核对', prompt)
        self.assertIn('请补充具体协议', prompt)
        self.assertIn('只修改这个文件', prompt)
        self.assertIn('保持简洁', prompt)

    def test_directory_rename_migrates_all_recorded_files_including_unopened_documents(self):
        old = self.root / 'old'
        old.mkdir()
        first, second = old / 'a.md', old / 'b.md'
        for path in (first, second):
            path.write_text(self.source, encoding='utf-8')
            self.store.add(path, self.source, 3, 3, path.name)
        new = self.root / 'new'
        old.rename(new)
        self.store.rename_path(old, new)
        for path in (first, second):
            self.assertEqual(self.store.load(new / path.name).comments[0]['body'], path.name)

    def test_mature_parser_maps_table_rows_nested_lists_and_code_to_original_lines(self):
        source = '# Title\n\n| Name | Value |\n| --- | --- |\n| item | 1 |\n\n- one\n- two\n\n```python\nfirst()\nsecond()\n```\n'
        plan = review_source_map(source, [dict(kind='prose', raw=source, offset=0)])['0']['plan']
        self.assertEqual([(p['start'], p['end']) for p in plan if p['tag'] == 'tr'], [(3, 3), (5, 5)])
        self.assertEqual([p['start'] for p in plan if p['tag'] == 'li'], [7, 8])
        self.assertEqual([(p['start'], p['end']) for p in plan if p['tag'] == 'pre'], [(10, 13)])
        self.assertEqual(review_source_map(source, [dict(kind='prose', raw='not present', offset=0)]), {})

    def test_html_and_markdown_inside_details_have_independent_text_and_source_ranges(self):
        source = ('<details open>\n<summary>依据</summary>\n<p>HTML 内容。</p>\n\n'
                  '**折叠**里的 Markdown。\n\n</details>\n\n后面的正文。\n\n相同段落。\n\n相同段落。\n')
        plan = review_source_map(source, [dict(kind='prose', raw=source, offset=0)])['0']['plan']
        paragraphs = [(item['start'], item['end'], item['text']) for item in plan if item['tag'] == 'p']
        self.assertEqual(paragraphs, [(3, 3, 'HTML内容。'), (5, 5, '折叠里的Markdown。'),
                                     (9, 9, '后面的正文。'), (11, 11, '相同段落。'), (13, 13, '相同段落。')])

    def test_visible_identities_ignore_markdown_markup_and_decode_html_entities(self):
        source = '> **重点**：`call()` 与 [链接](https://example.test) &amp; 文本\n\n- 条目 *内容*\n'
        plan = review_source_map(source, [dict(kind='prose', raw=source, offset=0)])['0']['plan']
        self.assertEqual(next(item['text'] for item in plan if item['tag'] == 'blockquote'), '重点：call()与链接&文本')
        self.assertEqual(next(item['text'] for item in plan if item['tag'] == 'li'), '条目内容')

    def test_footnotes_are_not_mistaken_for_reference_links_but_regular_references_still_work(self):
        for definition in ('Source', 'Source text', 'https://example.test'):
            source = 'Reviewed[^sdk] and [regular][ref].\n\n[^sdk]: '+definition+'\n\n[ref]: https://example.test\n'
            plan = review_source_map(source, [dict(kind='prose', raw=source, offset=0)])['0']['plan']
            self.assertEqual([(item['start'], item['text']) for item in plan if item['tag'] == 'p'],
                             [(1, 'Reviewed[^sdk]andregular.'), (3, '[^sdk]:'+definition.replace(' ', ''))])


if __name__ == '__main__':
    unittest.main()
