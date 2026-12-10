"""Embedded AI reuse, repository retrieval before dispatch, and run isolation."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from PyQt6 import sip
from PyQt6.QtWidgets import QApplication

from core.ai_module.ai_config import default_config
from core.repositories.catalog import CatalogSnapshot
from core.repositories.models import RepositoryEntry
from tests.document_preview_stub import NativeDocumentPreview
from tests.test_repo_management import ManualRunner
from ui.floating_ai_window import AIComposer, FloatingAIWindow
from ui.github_repositories import RepositoryCatalogPage
from ui.repository_explorer import RepositoryExplorerPage


class OutputPreview(NativeDocumentPreview):
    def append_markdown(self, text):
        self.set_markdown(self._buffer + text)


def sample_evidence():
    return {'repositories': [{'full_name': 'owner/animation', 'url': 'https://gitee.com/owner/animation',
        'provider': 'gitee', 'readme': '## Usage\nVerified documentation.'}],
        'warnings': [], 'queries': ['flutter'], 'scope': '测试证据'}


class ExplorerUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def page(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        runner = ManualRunner()
        host = Mock()
        host.run_ai.return_value = 'run-fixture'
        research = Mock()
        research.gather.return_value = sample_evidence()
        page = RepositoryExplorerPage(main_window=host, runner=runner,
            research_factory=lambda _: research, preview_factory=OutputPreview,
            config_loader=lambda _: default_config())
        self.addCleanup(lambda: sip.delete(page))
        self.addCleanup(page.shutdown)
        page._root = lambda: temp.name
        return page, host, research, runner

    def test_embedded_composer_is_same_implementation_and_does_not_close_on_send(self):
        page, host, _, _ = self.page()
        page.show()
        self.assertIsInstance(page.composer, AIComposer)
        self.assertFalse(page.composer.isWindow())
        self.assertTrue(issubclass(FloatingAIWindow, AIComposer))
        self.assertTrue(page.composer.min_btn.isHidden())
        page.composer.set_text('查询 flutter 动画库')
        page.composer._on_execute()
        self.assertTrue(page.composer.isVisible())
        self.assertTrue(page.composer.ai_prompt.isVisible())
        self.assertTrue(page.composer.exec_btn.isEnabled())
        host.run_ai.assert_not_called()

    def test_embedded_composer_offers_only_the_repository_sample_prompt(self):
        page, *_ = self.page()
        # 通用清单（检视、中断续做等）是给编码任务用的；仓库问答只留一条示例提问
        actions = [action for action in page.composer._prompt_menu.actions() if action.data() is not None]
        self.assertEqual([(action.text(), action.data()) for action in actions], [('示例提问', 'example')])
        actions[0].trigger()
        self.assertIn('并引用仓库资料', page.composer.get_text())

    def test_retrieval_finishes_before_dispatch_and_reuses_output_widget(self):
        page, host, research, runner = self.page()
        page.send('查询 flutter 动画库')
        host.run_ai.assert_not_called()
        research.gather.assert_not_called()
        runner.finish()
        research.gather.assert_called_once()
        kwargs = host.run_ai.call_args.kwargs
        self.assertIn('Verified documentation.', kwargs['user_prompt'])
        self.assertIn('https://gitee.com/owner/animation', kwargs['user_prompt'])
        self.assertEqual(kwargs['workspace_key'], '_repositories')
        self.assertTrue(page.output.owns(kwargs['output_widget']))
        kwargs['output_widget'].append_markdown('## 分析过程\n基于仓库资料回答。')
        kwargs['on_session_id']('sid-one')
        kwargs['on_finished'](0, '')
        self.assertIn('基于仓库资料回答', page.output.main_preview()._buffer)
        self.assertTrue(page.composer.exec_btn.isEnabled())
        page.send('它如何接入？')
        runner.finish()
        kwargs = host.run_ai.call_args.kwargs
        self.assertEqual(kwargs['session_id'], 'sid-one')
        self.assertTrue(kwargs['resume'])
        self.assertEqual(research.gather.call_count, 2)

    def test_empty_results_show_reason_and_never_call_model(self):
        page, host, research, runner = self.page()
        research.gather.return_value = {'repositories': [], 'warnings': ['Gitee 网络错误']}
        page.send('问题')
        runner.finish()
        host.run_ai.assert_not_called()
        self.assertIn('Gitee 网络错误', page.output.main_preview()._buffer)
        self.assertEqual(page.composer.get_text(), '问题')

    def test_output_header_append_keeps_the_repository_evidence_step(self):
        page, host, research, runner = self.page()
        page.send('first')
        runner.finish()
        first = host.run_ai.call_args.kwargs
        self.assertTrue(first['on_append']('header follow-up'))
        self.assertEqual(research.gather.call_count, 1)
        first['on_session_id']('same-session')
        with patch('core.ai_module.append_ai_prompt', return_value=True) as append:
            runner.finish()
        host.run_ai.assert_called_once()
        append.assert_called_once()
        self.assertEqual(append.call_args.args[0], '_repositories::run-fixture')
        self.assertIn('header follow-up', append.call_args.args[1])
        self.assertIn('Verified documentation.', append.call_args.args[1])
        self.assertEqual(research.gather.call_count, 2)
        first['on_finished'](0, '')
        self.assertFalse(first['on_append']('stale window'))

    def test_questions_can_queue_during_retrieval_and_continue_same_session_after_each_research(self):
        page, host, research, runner = self.page()
        page.send('first')
        page.send('second')
        self.assertEqual(len(page._pending_questions), 1)
        host.run_ai.assert_not_called()
        runner.finish()
        first = host.run_ai.call_args.kwargs
        first['on_session_id']('session-one')
        first['on_finished'](0, '')
        self.app.processEvents()
        self.assertIsNotNone(page._run)
        runner.finish()  # Discard retrieval belonging to the already completed run.
        runner.finish()
        self.assertEqual(research.gather.call_count, 3)
        second = host.run_ai.call_args.kwargs
        self.assertEqual(second['session_id'], 'session-one')
        self.assertTrue(second['resume'])
        self.assertIn('second', second['user_prompt'])
        page.send('discard after stop')
        page.cancel()
        self.assertFalse(page._pending_questions)
        second['on_finished'](0, '')
        self.app.processEvents()
        self.assertIsNone(page._run)

    def test_cancel_during_retrieval_ignores_late_reply_and_retains_draft(self):
        page, host, _, runner = self.page()
        page.send('问题一')
        cancel = page._run['cancel']
        page.cancel()
        self.assertTrue(cancel.is_set())
        runner.finish()
        host.run_ai.assert_not_called()
        self.assertEqual(page.composer.get_text(), '问题一')
        self.assertTrue(page.composer.exec_btn.isEnabled())

    def test_stop_targets_only_this_page_run_and_late_finish_cannot_reset_new_run(self):
        page, host, _, runner = self.page()
        page.send('问题一'); runner.finish()
        finished = host.run_ai.call_args.kwargs['on_finished']
        with patch('core.ai_module.request_stop_claude') as request_stop, \
                patch('core.ai_module.stop_claude') as stop:
            page.cancel()
            request_stop.assert_called_once_with('_repositories::run-fixture')
            stop.assert_not_called()
            runner.finish()
            stop.assert_called_once_with('_repositories::run-fixture')
        page.send('问题二')
        token = page._run['token']
        finished(0, '')
        self.assertEqual(page._run['token'], token)

    def test_workspace_switch_cancels_old_retrieval_and_clears_session(self):
        page, host, _, runner = self.page()
        page.set_workspace('first')
        page._session_id = 'old-session'
        page.send('旧项目问题')
        page.set_workspace('second')
        runner.finish()
        host.run_ai.assert_not_called()
        self.assertEqual(page._session_id, '')
        self.assertEqual(page.workspace, 'second')

    def test_selected_repository_is_passed_to_research_without_automatic_model_call(self):
        page, host, research, runner = self.page()
        repo = RepositoryEntry('a/r', None, 10, provider='gitcode')
        page.set_repository(repo)
        host.run_ai.assert_not_called()
        self.assertEqual(page.scope.currentData(), 'gitcode')
        self.assertIn(repo.url, page.context_label.text())
        page.send('分析这个仓库'); runner.finish()
        self.assertEqual(research.gather.call_args.kwargs['focus'], repo)

    def test_new_sources_share_filters_documents_and_explorer_navigation(self):
        for provider in ('gitee', 'gitcode'):
            with self.subTest(provider=provider):
                page = RepositoryCatalogPage(provider=provider, service=Mock(),
                    runner=ManualRunner(), preview_factory=NativeDocumentPreview)
                self.addCleanup(lambda page=page: sip.delete(page))
                self.addCleanup(page.shutdown)
                repo = RepositoryEntry('owner/repo', None, 456, 'animation', 'Dart', provider)
                page._catalog_loaded((0, CatalogSnapshot((repo,), 1782000000, 1)))
                self.assertIn('累计 Stars 456', page.repo_meta.text())
                self.assertNotIn('今日', page.repo_meta.text())
                selected = []
                page.explore_requested.connect(selected.append)
                page.explore_btn.click()
                self.assertEqual(selected, [repo])
                page.search.setText('missing')
                self.assertEqual(page.repo_list.count(), 0)
                self.assertFalse(page.explore_btn.isEnabled())


if __name__ == '__main__':
    unittest.main()
