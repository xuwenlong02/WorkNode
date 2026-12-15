"""Real SDK + mocked HTTP: no GitCode credentials or remote writes required."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from gitcode_api import AsyncGitCode
from jsonschema import validate

from core.ai_module.config import AIConfig
from core.ai_module.extensions import manifests, tool_servers
from core.ai_module.toolkit import tool_backend
from models.data_models import AppSettings

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / 'externals/mcp/gitcode'
sys.path.insert(0, str(PACKAGE))
from worknode_gitcode.tools import GitCodeTools, SPECS, WRITE_TOOLS, credentials  # noqa: E402

SHA = 'abc01234' * 5
TOKEN = 'fake-test-token-never-use-remotely'
CONTEXT = {'owner': 'example-org', 'repo': 'demo'}


def config(**kwargs):
    return AIConfig(cwd=str(ROOT), env_vars=[{'key': 'GITCODE_ACCESS_TOKEN', 'value': TOKEN}],
                    extensions={'gitcode': {'enabled': True, 'tools': {'enabled': True}}}, **kwargs)


def body(result):
    return json.loads(result['content'][0]['text'])


class GitCodeSDKTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.requests, self.clients = [], []
        self.reply = lambda request: httpx.Response(200, json={'ok': True})

        def handle(request):
            self.requests.append(request)
            self.assertEqual(request.url.host, 'api.gitcode.com')
            self.assertEqual(request.headers['Authorization'], 'Bearer ' + TOKEN)
            return self.reply(request)

        def factory(**kwargs):
            http = httpx.AsyncClient(transport=httpx.MockTransport(handle))
            self.clients.append(http)
            return AsyncGitCode(http_client=http, **kwargs)

        self.sdk_patch = patch('worknode_gitcode.tools.AsyncGitCode', side_effect=factory)
        self.sdk_patch.start()
        self.addCleanup(self.sdk_patch.stop)
        settings_patch = patch('config.settings.load_settings', return_value=AppSettings())
        settings_patch.start()
        self.addCleanup(settings_patch.stop)
        self.service = GitCodeTools(config(), {})

    async def asyncTearDown(self):
        self.assertTrue(all(client.is_closed for client in self.clients))

    async def call(self, name, **kwargs):
        arguments = {**CONTEXT, **kwargs}
        validate(arguments, SPECS[name][3])
        return await self.service.call(name, arguments)

    async def test_create_pr_uses_real_sdk_post_and_maps_fork_options(self):
        self.reply = lambda _: httpx.Response(201, json={'number': 42, 'html_url': 'https://gitcode.com/example/pr/42'})
        result = await self.call('pr_create', title='修复问题', head='contributor:feature/登录', base='main',
                                 body='说明\n\n验证通过', draft=True, labels=['feature', 'review'],
                                 fork_path='contributor/demo', prune_source_branch=False)
        self.assertFalse(result['is_error'])
        self.assertEqual(body(result)['number'], 42)
        request, = self.requests
        self.assertEqual((request.method, request.url.path), ('POST', '/api/v5/repos/example-org/demo/pulls'))
        payload = json.loads(request.content)
        self.assertEqual(payload['head'], 'contributor:feature/登录')
        self.assertEqual(payload['base'], 'main')
        self.assertTrue(payload['draft'])
        self.assertEqual(payload['labels'], 'feature,review')
        self.assertEqual(payload['fork_path'], 'contributor/demo')
        self.assertFalse(payload['prune_source_branch'])

    async def test_merge_and_merge_status_use_put_and_get(self):
        result = await self.call('pr_merge_status', number=42)
        self.assertFalse(result['is_error'])
        self.assertEqual(self.requests[-1].method, 'GET')
        self.assertEqual(self.requests[-1].url.path, '/api/v5/repos/example-org/demo/pulls/42/merge')
        self.reply = lambda _: httpx.Response(200, json={'merged': True, 'sha': SHA})
        result = await self.call('pr_merge', number=42, squash=True, merge_commit_message='发布准备')
        self.assertEqual(body(result)['sha'], SHA)
        self.assertEqual(self.requests[-1].method, 'PUT')
        self.assertEqual(json.loads(self.requests[-1].content), {'squash': True, 'merge_commit_message': '发布准备'})

    async def test_tag_is_pinned_to_branch_commit_and_reports_source(self):
        self.reply = lambda request: httpx.Response(200 if request.method == 'GET' else 201, json=(
            {'name': 'release/一月', 'commit': {'sha': SHA}} if request.method == 'GET'
            else {'name': 'v1.2.0', 'commit': {'sha': SHA}}))
        result = await self.call('tag_create', branch='release/一月', tag_name='v1.2.0',
                                 tag_message='一月发布', expected_sha=SHA.upper())
        self.assertFalse(result['is_error'])
        self.assertEqual(body(result)['source_sha'], SHA)
        self.assertEqual(body(result)['source_branch'], 'release/一月')
        self.assertEqual([r.method for r in self.requests], ['GET', 'POST'])
        self.assertIn(b'release%2F', self.requests[0].url.raw_path)
        self.assertEqual(json.loads(self.requests[1].content),
                         {'refs': SHA, 'tag_name': 'v1.2.0', 'tag_message': '一月发布'})

    async def test_tag_rejects_changed_or_missing_branch_sha_before_posting(self):
        for commit, expected in (({'sha': SHA}, 'f' * 40), ({}, None)):
            with self.subTest(commit=commit):
                self.requests.clear()
                self.reply = lambda _: httpx.Response(200, json={'commit': commit})
                args = {'expected_sha': expected} if expected else {}
                result = await self.call('tag_create', branch='main', tag_name='v1.2.0', **args)
                self.assertTrue(result['is_error'])
                self.assertEqual([r.method for r in self.requests], ['GET'])

    async def test_protected_merge_and_existing_tag_report_server_errors_without_retry(self):
        for status in (401, 403, 404, 409, 422, 429):
            with self.subTest(status=status):
                self.requests.clear()
                self.reply = lambda _: httpx.Response(status, json={'message': 'cannot merge ' + TOKEN})
                result = await self.call('pr_merge', number=42)
                self.assertTrue(result['is_error'])
                self.assertIn(str(status), result['content'][0]['text'])
                self.assertNotIn(TOKEN, result['content'][0]['text'])
                self.assertEqual(len(self.requests), 1)

    async def test_writes_blocked_in_readonly_modes_without_network_or_credentials(self):
        for mode in ('plan', 'rejectAll', 'dontAsk', 'bypassPermissions'):
            self.service = GitCodeTools(config(permission_mode=mode), {'tools': {'read_only': mode == 'bypassPermissions'}})
            for name in WRITE_TOOLS:
                result = await self.service.call(name, CONTEXT)
                self.assertTrue(result['is_error'])
                self.assertIn('只读', body(result)['error'])
        self.assertEqual(self.requests, [])
        self.assertEqual(self.clients, [])

    async def test_readonly_queries_have_bounded_pagination(self):
        self.service = GitCodeTools(config(permission_mode='plan'), {})
        self.reply = lambda _: httpx.Response(200, json=[{'name': 'main'}])
        result = await self.call('branches_list')
        self.assertEqual(body(result)[0]['name'], 'main')
        self.assertEqual(dict(self.requests[0].url.params), {'page': '1', 'per_page': '20'})

    async def test_lists_preserve_array_shape_for_empty_single_and_multiple_results(self):
        for count in (0, 1, 2):
            for name in ('branches_list', 'pr_list', 'tags_list'):
                with self.subTest(count=count, name=name):
                    rows = [{'name': str(i)} for i in range(count)]
                    self.reply = lambda _: httpx.Response(200, json=rows)
                    result = await self.call(name)
                    self.assertEqual(body(result), rows)

    async def test_timeout_does_not_retry_and_warns_of_uncertain_remote_result(self):
        def timeout(request):
            raise httpx.ReadTimeout('timeout ' + TOKEN, request=request)
        self.reply = timeout
        result = await self.call('pr_merge', number=42)
        self.assertTrue(result['is_error'])
        self.assertIn('先查询', body(result)['error'])
        self.assertNotIn(TOKEN, result['content'][0]['text'])
        self.assertEqual(len(self.requests), 1)

    async def test_cancel_propagates_and_closes_client(self):
        import asyncio
        with patch.object(self.service, 'perform', side_effect=asyncio.CancelledError):
            with self.assertRaises(asyncio.CancelledError):
                await self.call('pr_get', number=42)

    async def test_all_queries_dispatch_and_success_payload_is_redacted(self):
        queries = [('repo_info', {}, '/'), ('branch_get', {'branch': 'main'}, '/branches/main'),
                   ('compare', {'base': 'main', 'head': 'feature'}, '/compare/main...feature'),
                   ('pr_list', {'state': 'open', 'page': 2, 'per_page': 10}, '/pulls'),
                   ('pr_get', {'number': 42}, '/pulls/42'), ('tags_list', {}, '/tags')]
        for name, args, suffix in queries:
            with self.subTest(name=name):
                self.reply = lambda _: httpx.Response(200, json=(
                    [{'name': TOKEN}] if name in ('pr_list', 'tags_list') else {'name': TOKEN}))
                result = await self.call(name, **args)
                self.assertFalse(result['is_error'])
                self.assertNotIn(TOKEN, result['content'][0]['text'])
                self.assertEqual(self.requests[-1].method, 'GET')
                self.assertTrue(self.requests[-1].url.path.rstrip('/').endswith(suffix.rstrip('/')))


class CredentialsTests(unittest.TestCase):
    @patch.dict(os.environ, {}, clear=True)
    def test_saved_token_and_both_env_aliases_with_project_priority(self):
        saved = AppSettings(gitcode_token='saved-token', env_vars=[])
        cfg = AIConfig()
        with patch('config.settings.load_settings', return_value=saved):
            self.assertEqual(credentials(cfg)[0], 'saved-token')
            os.environ['GITCODE_ACCESS_TOKEN'] = 'process-token'
            self.assertEqual(credentials(cfg)[0], 'process-token')
            cfg.env_vars = [{'key': 'GITCODE_TOKEN', 'value': 'project-token'}]
            token, secrets = credentials(cfg)
            self.assertEqual(token, 'project-token')
            self.assertEqual(set(secrets), {'saved-token', 'process-token', 'project-token'})

    @patch.dict(os.environ, {}, clear=True)
    def test_missing_token_returns_actionable_error_without_opening_sdk(self):
        import asyncio
        with patch('config.settings.load_settings', return_value=AppSettings()), \
             patch('worknode_gitcode.tools.AsyncGitCode') as sdk:
            result = asyncio.run(GitCodeTools(AIConfig(), {}).call('repo_info', CONTEXT))
            self.assertTrue(result['is_error'])
            self.assertIn('未配置 GitCode Token', body(result)['error'])
            sdk.assert_not_called()


class DiscoveryTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_manifest_lazy_catalog_execution_validation_and_unload(self):
        with tempfile.TemporaryDirectory() as folder:
            copied = Path(folder) / 'gitcode'
            shutil.copytree(PACKAGE, copied, ignore=shutil.ignore_patterns('__pycache__'))
            with patch('core.ai_module.extensions.package_directory', return_value=Path(folder)):
                self.assertIn('gitcode', manifests())
                cfg = config()
                with tool_backend('host'):
                    server = tool_servers(cfg)['gitcode']['instance']
                entry = {tool.name: tool.handler for tool in server.tools}
                self.assertEqual(set(entry), {'describe', 'call'})
                self.assertEqual(set(body(await entry['describe']({}))['tools']), set(SPECS))
                definition = body(await entry['describe']({'name': 'pr_create'}))
                self.assertEqual(set(definition['inputSchema']['required']), {'owner', 'repo', 'title', 'head', 'base'})
                # Missing required arguments and arbitrary extra fields must fail before SDK dispatch.
                with patch.object(GitCodeTools, 'call', return_value={'content': [{'type': 'text', 'text': '{}'}]}) as invoke:
                    result = await entry['call']({'name': 'pr_create', 'arguments': CONTEXT})
                    self.assertTrue(result['is_error'])
                    invoke.assert_not_called()
                    args = {**CONTEXT, 'title': 'review', 'head': 'feature', 'base': 'main'}
                    await entry['call']({'name': 'pr_create', 'arguments': args})
                    invoke.assert_awaited_once_with('pr_create', args)
                cfg.extensions['gitcode']['enabled'] = False
                self.assertEqual(tool_servers(cfg), {})
                (copied / '.disabled').touch()
                self.assertNotIn('gitcode', manifests())
                shutil.rmtree(copied)
                self.assertNotIn('gitcode', manifests())


if __name__ == '__main__':
    unittest.main()
