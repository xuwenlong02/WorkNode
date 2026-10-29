"""Real read-only MCP handlers with installed-SDK fixtures and controlled official transports."""
import asyncio
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch, AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.mcp.harmony_docs.discovery import discover_sources
from core.ai_module.mcp.harmony_docs.service import HarmonyDocs
from core.ai_module.mcp.harmony_docs.official import (OfficialCatalog, validate_url, readable_text,
                                                     fetch_document, _OfficialRedirects, MAX_BYTES)
from core.ai_module.mcp.harmony_docs.server import build_harmony_docs_server, install_harmony_docs

INDEX = 'https://raw.githubusercontent.com/openharmony/docs/master/zh-cn/application-dev/reference/Readme-CN.md'
TOC = 'https://raw.githubusercontent.com/openharmony/docs/master/zh-cn/application-dev/reference/apis-network-kit/Readme-CN.md'
DOC = 'https://raw.githubusercontent.com/openharmony/docs/master/zh-cn/application-dev/reference/apis-network-kit/js-apis-http.md'


class SdkTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='harmony docs paths ')
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.ets = self.base / 'sdk/default/openharmony/ets'
        self.api = self.ets / 'api'
        self.api.mkdir(parents=True)
        (self.ets / 'oh-uni-package.json').write_text(json.dumps(dict(version='6.0.0.43', apiVersion=20, platformVersion='6.0')), encoding='utf-8')
        self.file = self.api / '@ohos.net.http.d.ts'
        self.file.write_text('/** HTTP data request\n * @since 6\n */\ndeclare namespace http {\n  function createHttp(): HttpRequest;\n}\n', encoding='utf-8')
        self.service = HarmonyDocs(roots=[self.base / 'sdk'])

    def test_discover_version_and_sdk_uri_search_read(self):
        sources = self.service.list_sources()['sdk']
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0]['api_version'], '20')
        self.assertEqual(sources[0]['version'], '6.0.0.43')
        result = self.service.search('createHttp')['sdk']
        hit = result['matches'][0]
        self.assertEqual(hit['line'], 5)
        self.assertEqual(hit['path'], 'api/@ohos.net.http.d.ts')
        read = self.service.read(hit['uri'], 4, 2)
        self.assertEqual(read['sha256'], hit['sha256'])
        self.assertEqual(read['lines'][1]['line'], 5)
        self.assertIn('function createHttp', read['lines'][1]['text'])
        self.assertTrue(read['truncated'])
        self.assertEqual(read['next_start_line'], 6)

    def test_unknown_version_folder_is_not_a_sdk(self):
        root = self.base / 'not sdk/ets/api'
        root.mkdir(parents=True)
        (root / 'secret.d.ts').write_text('secret', encoding='utf-8')
        self.assertEqual(discover_sources(roots=[root.parent]), [])

    def test_sdk_search_updates_changed_content_and_rejects_bad_id(self):
        self.service.search('createHttp')
        self.file.write_text('declare function changed(): void;', encoding='utf-8')
        self.assertEqual(self.service.search('createHttp')['sdk']['matches'], [])
        self.assertEqual(len(self.service.search('changed')['sdk']['matches']), 1)
        with self.assertRaises(ValueError):
            self.service.search('http', sdk_id='not-an-installed-sdk')

    def test_exact_declaration_ranks_before_example_mention(self):
        (self.api / '@ohos.aaa.d.ts').write_text('/** example: http.createHttp() */', encoding='utf-8')
        hits = self.service.search('createHttp')['sdk']['matches']
        self.assertEqual(hits[0]['path'], 'api/@ohos.net.http.d.ts')
        self.assertEqual(hits[0]['line'], 5)

    def test_sdk_read_rejects_traversal_absolute_other_suffix_and_bad_paging(self):
        sid = self.service.list_sources()['sdk'][0]['source_id']
        for path in ('../oh-uni-package.json', 'api/%2e%2e/%2e%2e/secret.d.ts', '/etc/passwd', 'api/secret.txt', 'api/../../outside.d.ts'):
            with self.subTest(path=path), self.assertRaises((ValueError, OSError)):
                self.service.read('harmony-sdk://' + sid + '/' + path)
        for start, count in ((0, 2), (1, 161), (True, 10), (999, 1)):
            with self.assertRaises(ValueError):
                self.service.read('harmony-sdk://' + sid + '/api/@ohos.net.http.d.ts', start, count)

    def test_symlink_cannot_read_outside_sdk(self):
        outside = self.base / 'outside.d.ts'
        outside.write_text('DO NOT READ', encoding='utf-8')
        link = self.api / 'link.d.ts'
        try:
            link.symlink_to(outside)
        except OSError:
            self.skipTest('symlink privilege unavailable')
        sid = self.service.list_sources()['sdk'][0]['source_id']
        with self.assertRaises(ValueError):
            self.service.read('harmony-sdk://' + sid + '/api/link.d.ts')

    def test_no_sdk_no_fabricated_results(self):
        service = HarmonyDocs(roots=[])
        with patch('core.ai_module.mcp.harmony_docs.discovery.discover_sources', return_value=[]):
            service.sources = {}
            self.assertEqual(service.search('http')['sdk']['matches'], [])

    def test_result_bounds_and_source_filter(self):
        self.file.write_text('declare function large(' + 'x' * 50000 + '): void;\n', encoding='utf-8')
        hit = self.service.search('large')['sdk']['matches'][0]
        read = self.service.read(hit['uri'])
        self.assertTrue(read['truncated'])
        self.assertLessEqual(len(read['lines'][0]['text']), 4000)
        for query in ('', ' ', ';()', 'x' * 201):
            with self.assertRaises(ValueError):
                self.service.search(query)
        with self.assertRaises(ValueError):
            self.service.search('http', source='internet')


class OfficialTests(unittest.TestCase):
    @staticmethod
    def fake_fetch(url):
        if url == INDEX:
            return url, '# API\n- [Network Kit](apis-network-kit/Readme-CN.md)', 'text/plain'
        if url == TOC:
            return url, '# Network\n- [@ohos.net.http 数据请求](js-apis-http.md)', 'text/plain'
        if url == DOC:
            return url, '# HTTP\n## createHttp\nAPI version 6\n', 'text/plain'
        return url, '# Guide', 'text/plain'

    def test_official_toc_search_returns_real_resolved_document_then_paginated_read(self):
        service = HarmonyDocs(roots=[], fetcher=self.fake_fetch)
        found = service.search('http', source='official')['official']['matches']
        self.assertEqual(found[0]['uri'], DOC)
        read = service.read(found[0]['uri'], 2, 2)
        self.assertEqual(read['version'], 'master')
        self.assertEqual([line['line'] for line in read['lines']], [2, 3])
        self.assertIn('createHttp', read['lines'][0]['text'])

    def test_official_allowlist_cannot_redirect_to_credentials_ip_other_repos_or_file(self):
        bad = ['http://developer.huawei.com/consumer/cn/doc/a', 'https://127.0.0.1/a',
               'https://developer.huawei.com.evil.invalid/consumer/cn/doc/a',
               'https://user:password@developer.huawei.com/consumer/cn/doc/a',
               'file:///etc/passwd', 'https://raw.githubusercontent.com/other/docs/master/zh-cn/application-dev/x.md',
               DOC + '?token=secret', DOC.replace('js-apis-http.md', '%2e%2e/secret.md'),
               'https://developer.huawei.com:9999/consumer/cn/doc/a']
        for url in bad:
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_url(url)
        self.assertEqual(validate_url(DOC + '#section'), DOC)
        with self.assertRaises(ValueError):
            _OfficialRedirects().redirect_request(None, None, 302, '', {}, 'http://localhost/a')

    def test_huawei_spa_is_error_instead_of_fabricated_body(self):
        with self.assertRaisesRegex(ValueError, '正文'):
            readable_text('<html><div id="app"></div><script>anything()</script></html>', 'text/html')
        with self.assertRaisesRegex(ValueError, '正文'):
            readable_text('<nav>' + ('navigation ' * 100) + '</nav>', 'text/html')
        article = readable_text('<nav>IGNORE</nav><article><p>' + 'Actual documentation ' * 30 + '</p></article>', 'text/html')
        self.assertNotIn('IGNORE', article)
        self.assertIn('Actual documentation', article)

    def test_offline_all_preserves_local_result_and_records_official_failure(self):
        def offline(url):
            raise OSError('offline')
        service = HarmonyDocs(roots=[], fetcher=offline)
        service.sources = {}
        result = service.search('http', 'all')
        self.assertEqual(result['sdk']['matches'], [])
        self.assertIn('offline', result['official']['error'])
        with self.assertRaisesRegex(ValueError, 'offline'):
            service.search('http', 'official')

    def test_http_oversize_mime_and_redirect_checks(self):
        from email.message import Message
        class Response(io.BytesIO):
            def geturl(self): return DOC
        response = Response(b'x')
        response.headers = Message()
        response.headers['Content-Type'] = 'text/plain'
        response.headers['Content-Length'] = str(MAX_BYTES + 1)
        with patch('core.ai_module.mcp.harmony_docs.official.build_opener', return_value=SimpleNamespace(open=lambda *a, **kw: response)):
            with self.assertRaisesRegex(ValueError, '2 MiB'):
                fetch_document(DOC)


class GatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_lazy_description_validation_deny_and_execution(self):
        from mcp.types import ListToolsRequest, CallToolRequest, CallToolRequestParams
        from core.ai_module.lazy_mcp import configure_lazy_servers
        service = SimpleNamespace(search=lambda **args: dict(evidence='actual', args=args),
                                  list_sources=lambda: dict(sdk=[]), read=lambda **args: dict(lines=[]))
        server = build_harmony_docs_server(service=service)
        instance = server['instance']
        async def call(name, arguments):
            return (await instance.request_handlers[CallToolRequest](CallToolRequest(method='tools/call', params=CallToolRequestParams(name=name, arguments=arguments)))).root
        listed = await instance.request_handlers[ListToolsRequest](ListToolsRequest(method='tools/list'))
        self.assertEqual([tool.name for tool in listed.root.tools], ['describe', 'call'])
        first = await call('call', dict(name='search', arguments=dict(query='http')))
        self.assertTrue(first.isError)
        result = await call('call', dict(name='search', arguments=dict(query='http')))
        self.assertFalse(result.isError)
        self.assertIn('actual', result.model_dump_json())
        malformed = await call('call', dict(name='search', arguments=dict(query='http', limit=99)))
        self.assertTrue(malformed.isError)
        options = SimpleNamespace(mcp_servers={'harmony_docs': server}, allowed_tools=[],
                                  disallowed_tools=['mcp__harmony_docs__search'], setting_sources=[])
        configure_lazy_servers(options)
        self.assertEqual(options.allowed_tools, ['mcp__harmony_docs__describe', 'mcp__harmony_docs__call'])
        denied = await call('call', dict(name='search', arguments=dict(query='http')))
        self.assertTrue(denied.isError)

    def test_config_switch_transmission_and_install_has_no_index_or_network_side_effects(self):
        from core.ai_module.config import ClaudeConfig
        from core.ai_module.ai_config import from_dict, build_ai_config_extra, to_dict
        cfg = from_dict(dict(enable_harmony_docs=False))
        self.assertFalse(to_dict(cfg)['enable_harmony_docs'])
        self.assertFalse(build_ai_config_extra(cfg)['enable_harmony_docs'])
        options = SimpleNamespace(mcp_servers={'harmony_docs': {}, 'other': {}},
                                  allowed_tools=['Read', 'mcp__harmony_docs__search'])
        self.assertFalse(install_harmony_docs(options, ClaudeConfig(enable_harmony_docs=False)))
        self.assertEqual(options.mcp_servers, {'other': {}})
        self.assertEqual(options.allowed_tools, ['Read'])
        with patch('core.ai_module.mcp.harmony_docs.discovery.discover_sources', side_effect=AssertionError('eager scan')), \
             patch('core.ai_module.mcp.harmony_docs.official.fetch_document', side_effect=AssertionError('eager network')):
            self.assertTrue(install_harmony_docs(options, ClaudeConfig(enable_harmony_docs=True)))
        self.assertIn('harmony_docs', options.mcp_servers)

    async def test_normal_sdk_path_mounts_only_when_enabled_and_preserves_deny(self):
        from claude_agent_sdk import ClaudeAgentOptions
        from core.ai_module.client import ClaudeAIClient
        from core.ai_module.config import ClaudeConfig
        for enabled in (False, True):
            with self.subTest(enabled=enabled), tempfile.TemporaryDirectory() as directory:
                config = ClaudeConfig(cwd=directory, enable_harmony_docs=enabled, enable_actions=False,
                                      enable_hypium=False, enable_user_tool=False, enable_ask_user=False, enable_history=False,
                                      disallowed_tools=['mcp__harmony_docs__read'], setting_sources=[])
                options = ClaudeAgentOptions(cwd=directory, setting_sources=[], allowed_tools=[],
                                             disallowed_tools=config.disallowed_tools, mcp_servers={})
                client = ClaudeAIClient()
                captured = []
                async def query(prompt, opts, *args, **kwargs):
                    captured.append(opts)
                with patch('core.ai_module.claude.client.build_options', return_value=options), \
                     patch('core.ai_module.claude.client.check_session_exists', AsyncMock(return_value=(False, None))), \
                     patch.object(client, '_run_query', query):
                    await client._run_with_sdk('read docs', config, lambda *args: None, lambda *args: None)
                self.assertEqual(len(captured), 1)
                self.assertEqual('harmony_docs' in captured[0].mcp_servers, enabled)
                self.assertIn('mcp__harmony_docs__read', captured[0].disallowed_tools)

    async def test_resume_conflict_fallback_keeps_docs_server_and_explicit_deny(self):
        from core.ai_module.client import ClaudeAIClient
        from core.ai_module.config import ClaudeConfig
        with tempfile.TemporaryDirectory() as directory:
            config = ClaudeConfig(cwd=directory, resume=True, session_id='dummy-test-session', setting_sources=[],
                                  enable_harmony_docs=True, disallowed_tools=['mcp__harmony_docs__read'])
            client = ClaudeAIClient()
            captured = []
            async def query(prompt, opts, *args, **kwargs):
                captured.append(opts)
            with patch.object(client, '_run_query', query), \
                 patch('core.ai_module.options_builder.apply_auth_env'), \
                 patch('core.ai_module.options_builder.apply_session_store'):
                await client._handle_run_error(RuntimeError('Session ID is already in use'), 'docs', config, None,
                                               lambda *args: None, lambda *args: None, None)
            self.assertEqual(len(captured), 1)
            self.assertIn('harmony_docs', captured[0].mcp_servers)
            self.assertIn('mcp__harmony_docs__read', captured[0].disallowed_tools)
            self.assertIn('mcp__harmony_docs__describe', captured[0].allowed_tools)


if __name__ == '__main__':
    unittest.main()
