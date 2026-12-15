"""Native card navigation, daily rank filtering, documentation and late-job isolation."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import unittest
from unittest.mock import Mock, patch

from PyQt6 import sip
from PyQt6.QtCore import QEventLoop, QTimer, QUrl
from PyQt6.QtWidgets import QApplication, QWidget

from core.integrations.github_trending import TrendingRepository
from core.repositories.github_catalog import CatalogSnapshot, RepositoryDetail
from tests.document_preview_stub import NativeDocumentPreview
from ui.github_repositories import GitHubRepositoriesPage, RepositoryDocument
from ui.repo_manager import RepoManagerPanel


class ManualRunner:
    def __init__(self):
        self.jobs = []

    def __call__(self, execute, done, failed):
        self.jobs.append((execute, done, failed))
        return object()

    def finish(self):
        execute, done, failed = self.jobs.pop(0)
        try:
            value = execute()
        except Exception as exc:  # noqa: BLE001 - mirror background worker failure delivery
            failed(str(exc))
        else:
            done(value)


class RepoManagementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def page(self):
        runner = ManualRunner()
        service = Mock()
        page = GitHubRepositoriesPage(service=service, runner=runner, preview_factory=NativeDocumentPreview)
        self.addCleanup(lambda: sip.delete(page))
        self.addCleanup(page.shutdown)
        return page, service, runner

    def snapshot(self):
        return CatalogSnapshot((TrendingRepository('owner/rising', 1500, 3000, 'Fast editor', 'Rust'),
                                TrendingRepository('owner/large', 20, 900000, 'Testing tools', 'Python')),
                               1782000000, 177)

    def test_cards_are_lazy_and_feature_pages_persist(self):
        panel = RepoManagerPanel()
        self.addCleanup(lambda: sip.delete(panel))
        self.addCleanup(panel.shutdown)
        self.assertEqual(set(panel.cards), {'development', 'github', 'gitee', 'gitcode', 'explore'})
        self.assertEqual(panel.pages, {})
        self.assertIs(panel.tabs.currentWidget(), panel.home)
        with patch('ui.github_repositories.GitHubRepositoriesPage.on_show') as show, \
                patch('ui.widgets.markdown_preview.MarkdownPreview', NativeDocumentPreview):
            page = panel.open_feature('github')
            self.assertIs(page, panel.pages['github'])
            panel.return_home()
            self.assertIs(panel.open_feature('github'), page)
            self.assertEqual(show.call_count, 2)
        with patch('ui.development_repositories.load_settings', return_value=Mock(organizations=['org'], personal_org='')):
            development = panel.open_feature('development')
            self.assertEqual(development.org_combo.currentText(), 'org')
            development._set_loading(True)
            self.assertFalse(development.fetch_btn.isEnabled())
            development._set_loading(False)
            self.assertTrue(development.fetch_btn.isEnabled())
        received = []
        panel.log_signal.connect(received.append)
        development.log_signal.emit('log')
        self.assertEqual(received, ['log'])

    def test_fetch_is_background_and_duplicate_show_does_not_schedule_twice(self):
        page, service, runner = self.page()
        page.on_show()
        page.on_show()
        page.refresh_btn.click()
        self.assertEqual(len(runner.jobs), 1)
        service.collect.assert_not_called()
        self.assertFalse(page.refresh_btn.isEnabled())
        def collect(cancelled, on_catalog, on_detail, progress, **kwargs):
            on_catalog(self.snapshot())
            on_detail('owner/rising', RepositoryDetail('## Usage\nRun it.\n## Use cases\nBuild editors.',
                'https://github.com/owner/rising/blob/main/README.md', 1782000000))
            return 'ready'
        service.collect.side_effect = collect
        runner.finish()
        self.assertEqual(page.repo_list.count(), 2)
        self.assertTrue(page.refresh_btn.isEnabled())
        self.assertIn('今日新增 +1,500', page.repo_meta.text())
        self.assertIn('Run it.', page.overview.preview._buffer)
        self.assertIn('Build editors.', page.overview.preview._buffer)
        self.assertIn('已获取介绍', page.repo_list.item(0).text())

    def test_real_worker_delivers_catalog_and_documents_to_native_ui(self):
        service = Mock()
        def collect(cancelled, on_catalog, on_detail, progress, **kwargs):
            on_catalog(self.snapshot())
            on_detail('owner/rising', RepositoryDetail('## Usage\nActual worker output.',
                'https://github.com/owner/rising/blob/main/README.md', 1782000000))
            return 'finished'
        service.collect.side_effect = collect
        page = GitHubRepositoriesPage(service=service, preview_factory=NativeDocumentPreview)
        self.addCleanup(lambda: sip.delete(page))
        self.addCleanup(page.shutdown)
        loop = QEventLoop()
        page.log_signal.connect(loop.quit)
        QTimer.singleShot(3000, loop.quit)
        page.load()
        loop.exec()
        self.assertFalse(page._busy)
        self.assertEqual(page.status.text(), 'finished')
        self.assertEqual(page.repo_list.count(), 2)
        self.assertIn('Actual worker output.', page.overview.preview._buffer)

    def test_settings_token_updates_on_retry_and_progress_counts_current_batch(self):
        page, service, _ = self.page()
        page._default_service = True
        with patch('ui.github_repositories.load_settings', return_value=Mock(env_vars=[{'key': 'GITHUB_TOKEN', 'value': 'updated'}])):
            page.load()
        self.assertEqual(service.api.token, 'updated')
        page._catalog_loaded((1, self.snapshot()))
        detail = RepositoryDetail('doc', 'https://github.com/owner/rising#readme', 1)
        page._details['owner/large'] = detail
        page._detail_loaded((1, ('owner/rising', detail)))
        self.assertEqual(page.progress.value(), 1)

    def test_filter_keeps_original_rank_and_no_matches_clear_details(self):
        page, _, _ = self.page()
        page._catalog_loaded((0, self.snapshot()))
        page.search.setText('tools')
        self.assertEqual(page.repo_list.count(), 1)
        self.assertTrue(page.repo_list.item(0).text().startswith('#02'))
        self.assertEqual(page.current_repo().full_name, 'owner/large')
        page.search.clear()
        page.language.setCurrentText('Rust')
        self.assertEqual(page.repo_list.count(), 1)
        page.search.setText('no-such-project')
        self.assertEqual(page.repo_list.count(), 0)
        self.assertFalse(page.open_btn.isEnabled())
        self.assertEqual(page.overview.preview._buffer, '')

    def test_stop_preserves_content_and_old_events_cannot_replace_it(self):
        page, service, runner = self.page()
        page.load()
        page._catalog_loaded((1, self.snapshot()))
        page.stop()
        detail = RepositoryDetail('late', 'https://github.com/owner/rising#readme', 1)
        page._detail_loaded((1, ('owner/rising', detail)))
        self.assertNotIn('owner/rising', page._details)
        self.assertEqual(page.repo_list.count(), 2)
        service.collect.return_value = '获取已停止'
        runner.finish()
        page.load()
        self.assertEqual(page._generation, 2)
        page._catalog_loaded((1, CatalogSnapshot((), 1, 0)))
        self.assertEqual(page.repo_list.count(), 2)
        page.shutdown()
        runner.finish()
        self.assertTrue(page._closed)

    def test_failure_keeps_ranking_and_can_retry(self):
        page, service, runner = self.page()
        page._catalog_loaded((0, self.snapshot()))
        page.load()
        service.collect.side_effect = RuntimeError('Network unavailable')
        runner.finish()
        self.assertEqual(page.repo_list.count(), 2)
        self.assertIn('Network unavailable', page.status.text())
        page.retry_btn.click()
        self.assertEqual(len(runner.jobs), 1)

    def test_detail_source_and_copy_match_selected_repository(self):
        page, _, _ = self.page()
        page._catalog_loaded((0, self.snapshot()))
        page.repo_list.setCurrentRow(1)
        detail = RepositoryDetail('## Features\nUseful.\n## Installation\nInstall.',
            'https://github.com/owner/large/blob/main/README.md', 1782000000)
        page._detail_loaded((0, ('owner/large', detail)))
        self.assertIn('Useful.', page.overview.preview._buffer)
        self.assertIn('Install.', page.overview.preview._buffer)
        self.assertIn('未明确提供', page.overview.preview._buffer)
        page.copy_btn.click()
        self.assertEqual(self.app.clipboard().text(), 'https://github.com/owner/large')
        with patch('ui.github_repositories.QDesktopServices.openUrl') as open_url:
            page.open_btn.click()
            open_url.assert_called_once_with(QUrl('https://github.com/owner/large'))

    def test_external_readme_cannot_load_local_resources_or_open_script_links(self):
        document = RepositoryDocument(preview_factory=NativeDocumentPreview)
        self.addCleanup(lambda: sip.delete(document))
        document.show_markdown('![private](file:///C:/private.png)\n<script>bad</script>',
            'https://github.com/owner/repo/blob/main/README.md')
        html = document.preview.toHtml()
        self.assertNotIn('file:///C:/private.png', html)
        receiver = document.preview._document_link_receiver
        with patch.object(receiver, 'page_factory') as page_factory:
            for href in ('file:///C:/private', 'javascript:bad()', 'data:text/plain,hello'):
                document.preview.activate(QUrl(href))
            page_factory.assert_not_called()
        received = []
        document.preview.link_activated.disconnect()
        document.preview.link_activated.connect(received.append)
        document.preview.activate(QUrl('docs/guide.md'))
        self.assertEqual(received, [QUrl('https://github.com/owner/repo/blob/main/docs/guide.md')])

    def test_details_fill_height_at_desktop_and_narrow_sizes(self):
        page, _, _ = self.page()
        page._catalog_loaded((0, self.snapshot()))
        for width, height in ((1440, 900), (1000, 640)):
            page.resize(width, height)
            page.show()
            self.app.processEvents()
            self.assertGreater(page.documents.height(), height * .55)
            self.assertGreater(page.documents.width(), 300)
            self.assertEqual(page.splitter.height(), page.splitter.widget(1).height())
            self.assertLessEqual(page.minimumSizeHint().width(), width)
        page.hide()

    def test_document_reuses_preview_and_routes_html_links_into_new_tabs(self):
        page, _, _ = self.page()
        source = 'https://github.com/owner/repo/blob/main/README.md'
        text = '<p><a href="docs/guide.md"><kbd>Guide</kbd></a></p>'
        page.readme.show_markdown(text, source)
        preview = page.readme.preview
        self.assertTrue(preview._standard_document)
        before = preview.render_count
        page.readme.show_markdown(text, source)
        self.assertEqual(preview.render_count, before)
        receiver = preview._document_link_receiver
        class LinkedPage(QWidget):
            def __init__(self, target, **kwargs):
                super().__init__(kwargs.get('parent'))
                self.target = target
        receiver.page_factory = LinkedPage
        preview.activate('docs/guide.md')
        self.assertEqual(page.documents.count(), 3)
        self.assertEqual(page.documents.currentWidget().target, QUrl(
            'https://github.com/owner/repo/blob/main/docs/guide.md'))
        self.assertIs(page.documents.widget(1), page.readme)


if __name__ == '__main__':
    unittest.main()
