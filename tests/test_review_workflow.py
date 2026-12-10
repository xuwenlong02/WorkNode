"""Human acceptance, unresolved-only AI payloads, and concurrent review feedback."""
import json
from pathlib import Path
import tempfile
import unittest

from core.documents.file_tasks import build_file_task_prompt
from core.documents.reviews import DocumentReviewStore
from core.documents.review_tasks import pending_reviews, build_review_task_prompt, apply_feedback
from core.md_plugins.task_status import STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_AI_DONE, STATUS_DONE, STATUS_BLOCKED


class ReviewWorkflowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.store = DocumentReviewStore(self.root)
        self.document = self.root/'design.md'
        self.document.write_text('# Design\n\nCheck this paragraph.\n', encoding='utf-8')

    def note(self, body='problem', document=None):
        return self.store.add_file(document or self.document, body, '第 2 页', 'quoted source')

    def response(self, note, status=STATUS_AI_DONE, conclusion='修正配置并验证结果', document=None):
        return dict(document=str(document or self.document), id=note['id'], status=status, conclusion=conclusion)

    def result(self, rows):
        return '实际修改已完成。\n```json\n' + json.dumps(dict(review_results=rows), ensure_ascii=False) + '\n```'

    def test_legacy_notes_default_to_unresolved_and_preserve_source_bytes(self):
        original = self.document.read_bytes()
        note = self.store.add(self.document, self.document.read_text(), 3, 3, 'old note')
        path = self.store.path(self.document)
        value = json.loads(path.read_text())
        for key in ('status', 'conclusion'):
            del value['comments'][0][key]
        path.write_text(json.dumps(value), encoding='utf-8')
        loaded = self.store.load(self.document).comments[0]
        self.assertEqual((loaded['id'], loaded['status'], loaded['conclusion']), (note['id'], STATUS_PENDING, ''))
        self.assertEqual(self.document.read_bytes(), original)

    def test_only_pending_and_in_progress_reach_each_ai_request(self):
        for status in (STATUS_PENDING, STATUS_IN_PROGRESS, STATUS_AI_DONE, STATUS_DONE, STATUS_BLOCKED):
            note = self.note('unique-problem-' + status)
            self.store.set_status(self.document, note['id'], status)
        batch = pending_reviews(self.root)
        prompt = build_review_task_prompt(self.root, batch)
        self.assertIn('unique-problem-pending', prompt)
        self.assertIn('unique-problem-in_progress', prompt)
        for status in (STATUS_AI_DONE, STATUS_DONE, STATUS_BLOCKED):
            self.assertNotIn('unique-problem-' + status, prompt)
        self.assertEqual(sum(map(len, batch.values())), 2)

    def test_ai_conclusion_waits_for_manual_acceptance_or_reopening(self):
        note = self.note()
        batch = pending_reviews(self.root)
        self.assertEqual(apply_feedback(self.root, batch, self.result([self.response(note)])), (1, 0))
        loaded = self.store.load(self.document).comments[0]
        self.assertEqual(loaded['status'], STATUS_AI_DONE)
        self.assertIn('验证', loaded['conclusion'])
        self.assertEqual(pending_reviews(self.root), {})
        self.store.set_status(self.document, note['id'], STATUS_DONE)
        self.assertEqual(pending_reviews(self.root), {})
        self.store.set_status(self.document, note['id'], STATUS_PENDING)
        self.assertIn(str(self.document), pending_reviews(self.root))
        self.assertEqual(self.store.load(self.document).comments[0]['conclusion'], loaded['conclusion'])

    def test_blocked_feedback_records_reason_and_waits_for_human_retry(self):
        note = self.note()
        batch = pending_reviews(self.root)
        apply_feedback(self.root, batch, self.result([self.response(note, STATUS_BLOCKED, '需要补充真实接口规格')]))
        self.assertEqual(self.store.load(self.document).comments[0]['status'], STATUS_BLOCKED)
        self.assertEqual(pending_reviews(self.root), {})
        self.store.set_status(self.document, note['id'], STATUS_PENDING)
        prompt = build_review_task_prompt(self.root, pending_reviews(self.root))
        self.assertIn('需要补充真实接口规格', prompt)

    def test_ai_cannot_accept_or_inject_another_review_and_invalid_results_never_write(self):
        note = self.note()
        batch = pending_reviews(self.root)
        original = self.store.path(self.document).read_bytes()
        rows = [self.response(note, STATUS_DONE), self.response(dict(id='unknown')),
                self.response(note, conclusion=' '), self.response(note, document=self.root/'other.md')]
        for row in rows:
            with self.subTest(row=row), self.assertRaises(ValueError):
                apply_feedback(self.root, batch, self.result([row]))
            self.assertEqual(self.store.path(self.document).read_bytes(), original)

    def test_duplicate_ids_and_multiple_feedback_blocks_are_rejected(self):
        note = self.note()
        batch = pending_reviews(self.root)
        for text in (self.result([self.response(note), self.response(note)]),
                     self.result([self.response(note)]) + self.result([]), 'AI says done without structured feedback'):
            with self.subTest(text=text), self.assertRaises(ValueError):
                apply_feedback(self.root, batch, text)
        self.assertEqual(self.store.load(self.document).comments[0]['status'], STATUS_PENDING)

    def test_manual_changes_and_new_notes_survive_late_ai_completion(self):
        first, second = self.note('first'), self.note('second')
        batch = pending_reviews(self.root)
        self.store.set_status(self.document, first['id'], STATUS_DONE)
        third = self.note('added while running')
        result = apply_feedback(self.root, batch, self.result([self.response(first), self.response(second)]))
        self.assertEqual(result, (1, 1))
        states = {note['id']: note['status'] for note in self.store.load(self.document).comments}
        self.assertEqual(states, {first['id']: STATUS_DONE, second['id']: STATUS_AI_DONE, third['id']: STATUS_PENDING})

    def test_reopened_or_relocated_review_rejects_feedback_from_an_older_attempt(self):
        note = self.note()
        batch = pending_reviews(self.root)
        self.store.set_status(self.document, note['id'], STATUS_DONE)
        self.store.set_status(self.document, note['id'], STATUS_PENDING)
        self.assertEqual(apply_feedback(self.root, batch, self.result([self.response(note)])), (0, 1))
        self.assertEqual(self.store.load(self.document).comments[0]['conclusion'], '')

    def test_all_file_formats_support_location_and_feedback_and_filter_generic_file_tasks(self):
        for extension in ('.docx', '.pptx', '.xlsx', '.csv', '.txt', '.json'):
            with self.subTest(extension=extension):
                path = self.root/('file' + extension)
                path.write_bytes(b'file data')
                note = self.note('review-' + extension, path)
                batch = pending_reviews(self.root, [path])
                self.assertIn('第 2 页', build_review_task_prompt(self.root, batch))
                self.assertIn('review-' + extension, build_file_task_prompt(self.root, 'fix', [path]))
                apply_feedback(self.root, batch, self.result([self.response(note, document=path)]))
                self.assertNotIn('review-' + extension, build_file_task_prompt(self.root, 'fix', [path]))

    def test_status_and_conclusion_follow_file_rename(self):
        note = self.note()
        batch = pending_reviews(self.root)
        apply_feedback(self.root, batch, self.result([self.response(note)]))
        target = self.root/'renamed.md'
        self.document.rename(target)
        self.store.rename(self.document, target)
        self.assertEqual(self.store.load(target).comments[0]['status'], STATUS_AI_DONE)
        self.assertEqual(self.store.documents(), [str(target)])
