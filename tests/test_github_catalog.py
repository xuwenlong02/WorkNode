"""Daily ranking provenance, API failures and resumable documentation collection."""
import base64
import json
import tempfile
import threading
import unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import Mock, patch

import requests

from core.integrations.github_api import GitHubAPI, GitHubError, RepositoryReadme
from core.integrations.github_trending import (
    GitHubDailyTrends,
    TrendingRepository,
    parse_trending,
)
from core.repositories.github_catalog import CatalogSnapshot, GitHubCatalog
from core.repositories.readme_sections import extract_sections


def article(name, daily, total=50000, language='Python'):
    return f'''<article class="Box-row"><h2><a href="/{name}"><span>{name}</span></a></h2>
    <p>Useful <a href="https://example.com">project</a> &amp; tools.</p>
    <span itemprop="programmingLanguage">{language}</span>
    <a href="/{name}/stargazers"><svg><path></path></svg>{total:,}</a>
    <span><svg></svg>{daily:,} stars today</span></article>'''


def response(data=None, status=200, html=''):
    value = Mock(status_code=status, headers={}, content=html.encode())
    value.json.return_value = data
    if status >= 400:
        value.raise_for_status.side_effect = requests.HTTPError()
    return value


class DailyTrendsTests(unittest.TestCase):
    def test_daily_count_is_not_total_or_trending_order(self):
        repos = parse_trending(article('o/old', 1, 900000) + article('o/new', 1500, 3000))
        self.assertEqual([(r.full_name, r.daily_stars, r.stars) for r in repos],
                         [('o/old', 1, 900000), ('o/new', 1500, 3000)])
        self.assertEqual(repos[0].description, 'Useful project & tools.')

    def test_union_deduplicates_and_sorts_by_daily_stars_to_fifty(self):
        session = Mock()
        first = ''.join(article(f'o/repo{i}', i + 1) for i in range(40))
        second = article('o/repo0', 1000) + ''.join(article(f'o/repo{i}', i + 1) for i in range(40, 65))
        session.get.side_effect = [response(html=first), response(html=second)]
        repos, count, warning = GitHubDailyTrends(session, ('', 'python')).fetch(threading.Event())
        self.assertEqual(count, 65)
        self.assertEqual(len(repos), 50)
        self.assertEqual(repos[0].full_name, 'o/repo0')
        self.assertEqual(repos[1].daily_stars, 65)
        self.assertEqual(warning, '')
        self.assertNotIn('Authorization', session.get.call_args.kwargs['headers'])
        self.assertEqual(session.get.call_args.kwargs['params'], {'since': 'daily'})

    def test_missing_daily_gains_not_replaced_by_total_stars(self):
        html = article('o/repo', 2).replace('2 stars today', '2 stars this week')
        self.assertEqual(parse_trending(html), [])
        session = Mock()
        session.get.side_effect = [requests.Timeout(), response(html=article('o/real', 5))]
        repos, count, warning = GitHubDailyTrends(session, ('', 'python')).fetch(threading.Event())
        self.assertEqual(len(repos), 1)
        self.assertEqual(count, 1)
        self.assertIn('部分日榜获取失败', warning)
        self.assertIn('仅获取到 1', warning)

    def test_network_outage_stops_after_three_pages_and_cancellation_fetches_nothing(self):
        session = Mock()
        session.get.side_effect = requests.Timeout()
        with self.assertRaises(GitHubError):
            GitHubDailyTrends(session).fetch(threading.Event())
        self.assertEqual(session.get.call_count, 3)
        cancelled = threading.Event()
        cancelled.set()
        session.reset_mock()
        with self.assertRaises(GitHubError):
            GitHubDailyTrends(session).fetch(cancelled)
        session.get.assert_not_called()


class GitHubAPITests(unittest.TestCase):
    def test_readme_decoding_and_missing_readme(self):
        session = Mock()
        text = '# 功能\n星星示例'
        session.get.return_value = response({'encoding': 'base64', 'size': 50,
            'content': base64.b64encode(text.encode('utf-16')).decode(),
            'html_url': 'https://github.com/o/r/blob/main/README.md'})
        api = GitHubAPI(token='test-secret', session=session)
        self.assertEqual(api.readme('o/r').markdown, text)
        self.assertEqual(session.get.call_args.kwargs['timeout'], (5, 15))
        session.get.return_value = response(status=404)
        self.assertEqual(api.readme('o/r').markdown, '')

    def test_limit_auth_timeout_and_invalid_data_are_actionable(self):
        for status in (401, 403, 429, 503):
            with self.subTest(status=status):
                session = Mock()
                session.get.return_value = response(status=status)
                with self.assertRaises(GitHubError) as caught:
                    GitHubAPI(token='do-not-expose', session=session).readme('o/r')
                self.assertTrue(caught.exception.stop)
                self.assertNotIn('do-not-expose', str(caught.exception))
        session.get.side_effect = requests.Timeout('credential in external exception')
        with self.assertRaisesRegex(GitHubError, '无法连接'):
            GitHubAPI(session=session).readme('o/r')
        session.get.side_effect = None
        session.get.return_value = response([])
        with self.assertRaisesRegex(GitHubError, '无法解析'):
            GitHubAPI(session=session).readme('o/r')

    def test_paths_and_readme_format_validated(self):
        api = GitHubAPI(session=Mock())
        with self.assertRaises(ValueError):
            api.readme('../some/path')
        api.session.get.assert_not_called()
        for data in ({'encoding': 'none', 'content': ''},
                     {'encoding': 'base64', 'content': '%%%%'},
                     {'encoding': 'base64', 'content': '', 'size': 1048577}):
            api.session.get.return_value = response(data)
            with self.assertRaises(GitHubError):
                api.readme('o/r')

    def test_environment_credentials_are_reloaded_without_recreating_client(self):
        session = Mock()
        session.get.return_value = response(status=404)
        api = GitHubAPI(session=session)
        with patch.dict('os.environ', {'GITHUB_TOKEN': 'first'}):
            api.readme('o/r')
            self.assertEqual(session.get.call_args.kwargs['headers']['Authorization'], 'Bearer first')
        with patch.dict('os.environ', {'GITHUB_TOKEN': 'updated'}):
            api.readme('o/r')
            self.assertEqual(session.get.call_args.kwargs['headers']['Authorization'], 'Bearer updated')


class GitHubCatalogTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.now = 1782000000
        self.trends = Mock()
        self.repos = [TrendingRepository('o/a', 500, 1000), TrendingRepository('o/b', 50, 800000)]
        self.trends.fetch.return_value = self.repos, 60, ''
        self.api = Mock()
        self.api.readme.side_effect = lambda name: RepositoryReadme('# Usage\nRun it', f'https://github.com/{name}/blob/main/README.md')
        self.service = GitHubCatalog(self.temporary.name, self.trends, self.api, lambda: self.now)

    def collect(self, cancelled=None, force=False):
        catalogs, details = [], []
        message = self.service.collect(cancelled or threading.Event(), catalogs.append,
            lambda name, detail: details.append((name, detail)), lambda message: None, force=force)
        return catalogs, details, message

    def test_all_details_collected_then_reused_after_restart(self):
        catalogs, details, message = self.collect()
        self.assertEqual(len(details), 2)
        self.assertEqual(catalogs[0].repos[0].daily_stars, 500)
        self.assertIn('2 个仓库', message)
        self.service = GitHubCatalog(self.temporary.name, self.trends, self.api, lambda: self.now)
        self.trends.reset_mock()
        self.api.reset_mock()
        catalogs, details, _ = self.collect()
        self.assertTrue(catalogs[0].cached)
        self.assertEqual(len(details), 2)
        self.trends.fetch.assert_not_called()
        self.api.readme.assert_not_called()

    def test_refresh_updates_daily_ranking_without_redownloading_fresh_readmes(self):
        self.collect()
        self.trends.reset_mock()
        self.api.reset_mock()
        self.collect(force=True)
        self.trends.fetch.assert_called_once()
        self.api.readme.assert_not_called()

    def test_limit_stops_batch_and_resume_only_fetches_unfinished(self):
        self.api.readme.side_effect = [RepositoryReadme('doc', 'https://github.com/o/a/blob/main/README.md'),
                                     GitHubError('rate limit', stop=True)]
        _, details, message = self.collect()
        self.assertIn('rate limit', message)
        self.assertEqual(details[1][1].error, 'rate limit')
        self.api.reset_mock()
        self.api.readme.side_effect = [RepositoryReadme('second', 'https://github.com/o/b/blob/main/README.md')]
        _, details, _ = self.collect()
        self.api.readme.assert_called_once_with('o/b')
        self.assertEqual(details[0][1].markdown, 'doc')

    def test_failed_refresh_preserves_old_snapshot_without_hammering_readme_api(self):
        self.collect()
        self.api.reset_mock()
        self.trends.fetch.side_effect = GitHubError('offline')
        self.now += 86400
        catalogs, details, message = self.collect(force=True)
        self.assertTrue(catalogs[0].cached)
        self.assertIn('上次获取', message)
        self.assertEqual(len(details), 2)
        self.api.readme.assert_not_called()

    def test_cancel_keeps_completed_details_and_does_not_fetch_next_repo(self):
        cancelled = threading.Event()
        details = []
        def got_detail(name, detail):
            details.append(detail)
            cancelled.set()
        message = self.service.collect(cancelled, lambda value: None, got_detail, lambda value: None)
        self.assertEqual(len(details), 1)
        self.assertIn('停止', message)
        self.api.readme.assert_called_once_with('o/a')
        self.assertIsNotNone(self.service.cached_detail('o/a'))
        self.assertIsNone(self.service.cached_detail('o/b'))

    def test_day_rollover_and_corrupt_cache_refetch(self):
        self.collect()
        self.trends.reset_mock()
        self.now += 86400
        self.collect()
        self.trends.fetch.assert_called_once()
        path = Path(self.temporary.name) / 'daily-top50.json'
        path.write_text('{invalid', encoding='utf-8')
        self.assertIsNone(self.service.cached_snapshot())
        snapshot = CatalogSnapshot(tuple(self.repos), self.now, 60)
        data = {'schema': 1, **asdict(snapshot)}
        data['repos'][0]['full_name'] = '../../path'
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertIsNone(self.service.cached_snapshot())


class ReadmeSectionsTests(unittest.TestCase):
    def test_nested_sections_fences_and_bilingual_headings(self):
        text = '''# Project
## 🌟 Features
Search and edit.
### More
Fast.
## Installation
```bash
# Usage in a code comment is not a section
pip install demo
```
## Usage
Run demo.
## 使用场景
开发者本地调试。
'''
        parts = extract_sections(text, 'description')
        self.assertIn('Search and edit.', parts['features'])
        self.assertIn('Fast.', parts['features'])
        self.assertIn('pip install demo', parts['usage'])
        self.assertIn('Run demo.', parts['usage'])
        self.assertEqual(parts['scenarios'], '开发者本地调试。')

    def test_missing_sections_stay_empty_setext_and_html_are_understood(self):
        parts = extract_sections('# Name\nOnly a badge.', 'API description')
        self.assertEqual(parts, {'features': 'API description', 'usage': '', 'scenarios': ''})
        parts = extract_sections('Usage\n-----\nRun this.\n<h2>Use cases</h2>\nTesting.')
        self.assertEqual(parts['usage'], 'Run this.')
        self.assertEqual(parts['scenarios'], 'Testing.')

    def test_truncated_code_fences_are_closed(self):
        parts = extract_sections('## Usage\n```sh\n' + 'long line\n' * 1000)
        self.assertEqual(parts['usage'].count('```'), 2)
        self.assertIn('更多内容', parts['usage'])


if __name__ == '__main__':
    unittest.main()
