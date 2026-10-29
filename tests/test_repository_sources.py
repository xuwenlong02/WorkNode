"""Provider identity, real API contracts, ranking and retrieval evidence."""
import base64
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import Mock

import requests

from core.integrations.forge_api import ForgeAPI, GiteeAPI
from core.integrations.github_api import RepositoryReadme
from core.repositories.catalog import CatalogSnapshot
from core.repositories.exploration import RepositoryResearch, evidence_prompt, analysis_options
from core.repositories.models import RepositoryEntry, RepositoryError, parse_repository_url, repository_url
from core.repositories.sources import StarCandidates, create_catalog
from core.ai_module.ai_config import default_config


def response(data=None, status=200):
    return Mock(status_code=status, json=Mock(return_value=data))


class SourceTests(unittest.TestCase):
    def test_identity_validates_origin_and_supports_nested_gitcode_groups(self):
        self.assertEqual(parse_repository_url('https://gitcode.com/a/b/repo.git'), ('gitcode', 'a/b/repo'))
        for url in ('https://evil.test/a/r', 'https://gitee.com@evil.test/a/r',
                    'https://github.com/a/../r', 'https://github.com/a/r/blob/main/readme.md'):
            with self.subTest(url=url), self.assertRaises(ValueError):
                parse_repository_url(url)
        self.assertEqual(repository_url('a/r', 'gitee'), 'https://gitee.com/a/r')

    def test_gitcode_paging_and_readme_use_documented_contents_fallback(self):
        session = Mock()
        api = ForgeAPI('gitcode', token='private-token', session=session)
        session.get.return_value = response([{'full_name': 'a/r', 'stargazers_count': 99}])
        rows = api.search('flutter', page=3, per_page=50)
        self.assertEqual(rows[0].url, 'https://gitcode.com/a/r')
        self.assertIsNone(rows[0].daily_stars)
        self.assertEqual(session.get.call_args.kwargs['params']['per_page'], 20)
        session.get.side_effect = [response(status=404), response({'encoding': 'base64', 'size': 30,
            'content': base64.b64encode('## 用法\n接入'.encode()).decode(), 'html_url': 'https://evil.test/README'})]
        readme = api.readme('a/r')
        self.assertIn('用法', readme.markdown)
        self.assertEqual(readme.url, 'https://gitcode.com/a/r#readme')
        self.assertTrue(session.get.call_args.args[0].endswith('/contents/README.md'))
        self.assertFalse(session.get.call_args.kwargs['allow_redirects'])

    def test_gitee_public_search_uses_star_sort_label_and_canonical_url(self):
        session = Mock()
        session.get.return_value = response({'hits': {'hits': [{'fields': {
            'title': ['显示名 / 项目'], 'url': ['https://gitee.com/owner/repo'],
            'count.star': [123], 'description': ['一个工具'], 'langs': ['C++', 'C']}}]}})
        api = GiteeAPI(token='private-token', session=session)
        rows = api.search('工具', page=2, per_page=20)
        self.assertEqual(rows[0].full_name, 'owner/repo')
        self.assertEqual(rows[0].language, 'C++')
        params = session.get.call_args.kwargs['params']
        self.assertEqual(params['sort_by_f'], 'Star 数')
        self.assertEqual(params['from'], 20)
        self.assertNotIn('access_token', params)

    def test_errors_do_not_leak_token_or_request_url(self):
        session = Mock()
        api = ForgeAPI('gitcode', token='private-token', session=session)
        for status in (401, 403, 429, 503):
            session.get.return_value = response(status=status)
            with self.assertRaises(RepositoryError) as caught:
                api.search('a')
            self.assertTrue(caught.exception.stop)
            self.assertNotIn('private-token', str(caught.exception))
        session.get.side_effect = requests.Timeout('https://host/?access_token=private-token')
        with self.assertRaisesRegex(RepositoryError, '无法连接') as caught:
            api.search('a')
        self.assertNotIn('private-token', str(caught.exception))

    def test_one_forbidden_readme_does_not_stop_other_repositories(self):
        session = Mock()
        session.get.return_value = response(status=403)
        with self.assertRaises(RepositoryError) as caught:
            ForgeAPI('gitee', session=session).readme('owner/repo')
        self.assertFalse(caught.exception.stop)

    def test_ranking_deduplicates_sorts_and_limits_to_fifty(self):
        api = Mock(provider='gitcode')
        def search(query, page, per_page):
            offset = (page - 1) * per_page
            return [RepositoryEntry(f'o/r{i}', None, i, provider='gitcode') for i in range(offset, offset + per_page)]
        api.search.side_effect = search
        repos, count, warning = StarCandidates(api, ('a', 'b')).fetch(threading.Event())
        self.assertEqual(count, 60)
        self.assertEqual(len(repos), 50)
        self.assertEqual([r.stars for r in repos], list(range(59, 9, -1)))
        self.assertFalse(warning)
        self.assertEqual(api.search.call_count, 6)

    def test_cancellation_sends_no_requests(self):
        api = Mock(provider='gitee')
        cancel = threading.Event(); cancel.set()
        with self.assertRaisesRegex(RepositoryError, '已停止'):
            StarCandidates(api).fetch(cancel)
        api.search.assert_not_called()

    def test_cross_provider_caches_and_readme_identity_stay_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            for provider in ('github', 'gitee', 'gitcode'):
                catalog = create_catalog(provider, cache_dir=Path(temp) / provider)
                entry = RepositoryEntry('same/name', 1 if provider == 'github' else None, 99, provider=provider)
                from dataclasses import asdict
                snapshot = CatalogSnapshot((entry,), 1782000000, 1)
                catalog._write('daily-top50.json', {'schema': 1, **asdict(snapshot)})
                self.assertEqual(catalog.cached_snapshot().repos[0].provider, provider)
                self.assertEqual(catalog.cached_snapshot().repos[0].url, repository_url('same/name', provider))


class ResearchTests(unittest.TestCase):
    def catalogs(self):
        catalogs = {}
        for provider in ('github', 'gitee', 'gitcode'):
            api = Mock()
            row = RepositoryEntry('owner/repo', None, 100, '功能说明', provider=provider)
            api.search.return_value = [row]
            api.repository.return_value = row
            api.readme.return_value = RepositoryReadme('## Usage\nRun it.', row.url + '#readme')
            catalogs[provider] = Mock(api=api)
        return catalogs

    def test_search_and_readme_are_real_evidence_for_each_source(self):
        catalogs = self.catalogs()
        evidence = RepositoryResearch(catalogs).gather('找 Flutter 动画库', list(catalogs), threading.Event())
        for catalog in catalogs.values():
            catalog.api.search.assert_called_once()
            catalog.api.readme.assert_called_once_with('owner/repo')
        self.assertEqual(len(evidence['repositories']), 3)
        prompt = evidence_prompt('找 Flutter 动画库', evidence)
        self.assertIn('https://gitee.com/owner/repo', prompt)
        self.assertIn('Run it.', prompt)

    def test_url_and_focus_lookup_repository_without_unrelated_search(self):
        catalogs = self.catalogs()
        evidence = RepositoryResearch(catalogs).gather('分析 https://gitcode.com/owner/repo',
            ['gitcode'], threading.Event())
        catalogs['gitcode'].api.repository.assert_called_once_with('owner/repo')
        catalogs['gitcode'].api.search.assert_not_called()
        self.assertEqual(evidence['repositories'][0]['provider'], 'gitcode')

    def test_partial_failure_keeps_other_sources_and_warning(self):
        catalogs = self.catalogs()
        catalogs['gitee'].api.search.side_effect = RepositoryError('网络错误', stop=True)
        evidence = RepositoryResearch(catalogs).gather('flutter', list(catalogs), threading.Event())
        self.assertEqual(len(evidence['repositories']), 2)
        self.assertTrue(any('Gitee' in warning and '网络错误' in warning for warning in evidence['warnings']))

    def test_model_choices_reuse_configuration_without_enabling_writes(self):
        config = default_config()
        options = analysis_options(config, {'provider': 'claude', 'model': 'fixture', 'effort': 'high'})
        self.assertEqual(options['model'], 'fixture')
        self.assertEqual(options['effort'], 'high')
        self.assertFalse(options['enable_actions'])
        self.assertEqual(options['mcp_servers'], [])
        self.assertIn('Bash', options['disallowed_tools'])
        self.assertNotEqual(config.model, 'fixture')
        native = analysis_options(config, {'provider': 'opencode',
            'opencode_options': {'agent': 'plan'}, 'provider_options': {'variant': 'high'}})
        self.assertEqual(native['opencode_options'], {'agent': 'plan'})
        self.assertEqual(native['provider_options'], {'variant': 'high'})


if __name__ == '__main__':
    unittest.main()
