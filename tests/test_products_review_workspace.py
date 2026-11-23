"""All product pages share review UI, AI feedback, manual acceptance and project isolation."""
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QDialog
from core.documents.reviews import DocumentReviewStore
from core.md_plugins.task_status import STATUS_PENDING, STATUS_AI_DONE, STATUS_DONE, STATUS_BLOCKED
from tests import test_work_products_vertical_reader as reader_fixture
from tests.test_products_features_ui import FakeCanvas, FakeFileHost
from ui.work_products.template_page import TemplateFilesPage
from ui.work_products.code_map_page import CodeMapPage
from ui.work_products.review_workspace import ReviewIssueDialog
from ui.work_products.ai_runner import ProductsAIRunner


class ReviewWorkspaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reader_fixture.VerticalReaderTests.setUpClass()
        cls.app = reader_fixture.VerticalReaderTests.app

    def setUp(self):
        fixture = reader_fixture.VerticalReaderTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.fixture, self.panel, self.project = fixture, fixture.panel, fixture.project
        self.workspace = self.panel.review_workspace
        self.store = DocumentReviewStore(self.project)
        self.document = self.project/'README.md'

    def add(self, body='check protocol', document=None):
        note = self.store.add_file(document or self.document, body, '第 2 页')
        self.workspace.refresh()
        return note

    def feedback(self, note, status=STATUS_AI_DONE, document=None):
        return json.dumps(dict(review_results=[dict(document=str(document or self.document), id=note['id'],
                                                   status=status, conclusion='修正并核对实际结果')]))

    def dispatch(self):
        self.panel.btn_review.setChecked(True)
        page = self.panel._current_viewer()
        page = getattr(page, 'doc_page', page)
        page.ai_assistant.request_execution = Mock()
        self.panel._start_review_task()
        callback = page.ai_assistant.request_execution.call_args.args[1]
        dispatch = patch.object(self.panel.ai_runner, 'run', return_value=True)
        self.run = dispatch.start()
        self.addCleanup(dispatch.stop)
        callback('按评审修正', 'acceptEdits', {'provider': 'chatgpt'})
        return self.run.call_args.kwargs

    def test_one_mode_is_available_on_home_and_every_feature_page(self):
        self.panel.btn_review.setChecked(True)
        self.panel._show_cards()
        self.assertTrue(self.workspace.isVisible())
        for kind in ('requirements', 'design', 'artifacts', 'templates', 'code_map'):
            with self.subTest(kind=kind), \
                    patch('ui.work_products.template_page.TemplateFilesPage',
                          side_effect=lambda **kw: TemplateFilesPage(**kw, editor_factory=FakeFileHost)), \
                    patch('ui.work_products.code_map_page.CodeMapPage',
                          side_effect=lambda **kw: CodeMapPage(**kw, canvas_factory=FakeCanvas)), \
                    patch('ui.work_products.code_map_page.run_cpu', return_value=None):
                self.panel._enter_page(kind)
                self.assertTrue(self.panel.btn_review.isChecked())
                self.assertTrue(self.workspace.isVisible())
                page = self.panel._pages[kind]
                if hasattr(page, 'doc_page'):
                    page = page.doc_page
                if hasattr(page, 'review'):
                    self.assertTrue(page.review.mode.isChecked())
                    self.assertTrue(page.review.bar.isHidden())
                if kind == 'code_map':
                    self.assertIs(page._ai_runner, self.panel.ai_runner)
        self.panel.btn_review.setChecked(False)
        self.assertTrue(self.workspace.isHidden())

    def test_inline_status_and_conclusion_are_shared_with_the_project_list(self):
        self.panel.btn_review.setChecked(True)
        page = self.panel._current_viewer()
        review = page.review
        review.handle_action(json.dumps(dict(action='add', token=review.view.token, request='1',
                                             start=1, end=1, body='inline problem')))
        self.assertEqual(self.workspace.tree.topLevelItem(0).childCount(), 1)
        note = review.comments[0]
        self.workspace.set_status(str(self.document), note['id'], STATUS_DONE)
        self.assertEqual(review.comments[0]['status'], STATUS_DONE)
        review.handle_action(json.dumps(dict(action='status', token=review.view.token, request='2',
                                             id=note['id'], status=STATUS_PENDING)))
        self.assertIn('未解决', self.workspace.tree.topLevelItem(0).child(0).text(0))

    def test_ai_result_is_backfilled_and_human_acceptance_controls_resubmission(self):
        note = self.add()
        closed = self.add('do not send completed issue')
        self.store.set_status(self.document, closed['id'], STATUS_DONE)
        sent = self.dispatch()
        self.assertNotIn(closed['body'], sent['prompt'])
        self.assertTrue(sent['fresh_session'])
        sent['on_result'](self.feedback(note))
        sent['on_finished'](0, '')
        self.assertEqual(self.store.load(self.document).comments[0]['status'], STATUS_AI_DONE)
        self.workspace.tree.setCurrentItem(self.workspace.tree.topLevelItem(0).child(0))
        self.assertIn('修正并核对', self.workspace.details.toPlainText())
        self.assertFalse(self.workspace.analyze.isEnabled())
        self.workspace.set_status(str(self.document), note['id'], STATUS_PENDING)
        self.assertTrue(self.workspace.analyze.isEnabled())
        self.workspace.set_status(str(self.document), note['id'], STATUS_DONE)
        self.assertFalse(self.workspace.analyze.isEnabled())

    def test_ai_failure_missing_feedback_and_stop_preserve_pending_status(self):
        note = self.add()
        sent = self.dispatch()
        sent['on_finished'](0, '')
        self.assertEqual(self.store.load(self.document).comments[0]['status'], STATUS_PENDING)
        self.assertIn('回填未完成', self.panel.status_label.text())
        sent['on_result'](self.feedback(note))
        self.panel.ai_runner._cancelled = True
        sent['on_finished'](0, '')
        self.assertEqual(self.store.load(self.document).comments[0]['status'], STATUS_PENDING)
        self.panel.ai_runner._cancelled = False
        sent['on_finished'](1, 'failed')
        self.assertEqual(self.store.load(self.document).comments[0]['conclusion'], '')

    def test_project_change_keeps_feedback_bound_to_the_original_file(self):
        note = self.add()
        sent = self.dispatch()
        other = self.project/'other-project'
        other.mkdir()
        self.panel.project_combo.addItem('other', str(other))
        self.panel.project_combo.setCurrentIndex(self.panel.project_combo.count()-1)
        sent['on_result'](self.feedback(note))
        sent['on_finished'](0, '')
        self.assertEqual(self.store.load(self.document).comments[0]['status'], STATUS_AI_DONE)
        self.assertEqual(self.workspace.project, str(other))
        self.assertEqual(self.workspace.tree.topLevelItemCount(), 0)

    def test_office_issue_dialog_records_location_and_manual_block_reason(self):
        document = self.project/'report.pptx'
        document.write_bytes(b'file for review')
        self.workspace.set_current_file(str(document))
        dialog = ReviewIssueDialog(str(self.project), str(document))
        self.addCleanup(dialog.close)
        dialog.location.setText('幻灯片 3')
        dialog.body.setPlainText('数据与说明不一致')
        with patch('ui.work_products.review_workspace.ReviewIssueDialog', return_value=dialog), \
                patch.object(dialog, 'exec', return_value=QDialog.DialogCode.Accepted):
            self.workspace.add_issue()
        note = self.store.load(document).comments[0]
        self.assertEqual(note['anchor']['label'], '幻灯片 3')
        with patch('ui.work_products.review_workspace.QInputDialog.getMultiLineText', return_value=('需要核实数据来源', True)):
            self.workspace.set_status(str(document), note['id'], STATUS_BLOCKED)
        self.assertEqual(self.store.load(document).comments[0]['conclusion'], '需要核实数据来源')

    def test_queued_review_reloads_statuses_and_skips_issues_accepted_while_waiting(self):
        note = self.add()
        sent = self.dispatch()
        self.store.set_status(self.document, note['id'], STATUS_DONE)
        with self.assertRaisesRegex(ValueError, '没有未解决'):
            sent['prepare_request']()
        self.assertEqual(self.store.load(self.document).comments[0]['status'], STATUS_DONE)


class ReviewRunnerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reader_fixture.VerticalReaderTests.setUpClass()
        cls.app = reader_fixture.VerticalReaderTests.app

    def test_fresh_review_does_not_resume_or_replace_an_older_assistant_session(self):
        host = SimpleNamespace(run_ai=Mock(return_value='run-id'))
        runner = ProductsAIRunner(host)
        args = dict(prompt='request', cwd='.', run_label='same task', output_widget=None)
        self.assertTrue(runner.run(**args))
        host.run_ai.call_args.kwargs['on_session_id']('older-session')
        host.run_ai.call_args.kwargs['on_finished'](0, '')
        self.assertTrue(runner.run(**args, fresh_session=True))
        sent = host.run_ai.call_args.kwargs
        self.assertIsNone(sent['session_id'])
        self.assertFalse(sent['resume'])
        sent['on_session_id']('fresh-review-session')
        sent['on_finished'](0, '')
        runner.run(**args)
        sent = host.run_ai.call_args.kwargs
        self.assertEqual(sent['session_id'], 'older-session')
        sent['on_finished'](0, '')

    def test_empty_queued_review_does_not_block_following_requests(self):
        host = SimpleNamespace(run_ai=Mock(return_value='run-id'))
        runner = ProductsAIRunner(host)
        args = dict(prompt='request', cwd='.', run_label='task', output_widget=None)
        runner.run(**args)
        first = host.run_ai.call_args.kwargs
        finished = Mock()
        def no_work():
            raise ValueError('no unresolved reviews')
        runner.run(**args, prepare_request=no_work, on_finished=finished)
        runner.run(**args)
        first['on_finished'](0, '')
        QTest.qWait(25)
        finished.assert_called_once_with(1, 'no unresolved reviews')
        self.assertEqual(host.run_ai.call_count, 2)
        host.run_ai.call_args.kwargs['on_finished'](0, '')
