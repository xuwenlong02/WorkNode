"""The companion API with fake project state. No model calls, no network, no sockets."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from uuid import uuid4

from core.companion import accounts as accounts_module
from core.companion import settings, store
from core.companion.accounts import Accounts
from core.companion.api import CompanionAPI
from core.companion.projects import candidates, progress
from core.companion.relay import RelayConnector


class CompanionTests(unittest.TestCase):
    def setUp(self):
        temp = self.enterContext(TemporaryDirectory())
        self.root = Path(temp).resolve()
        for name in ('shared', 'not-shared'):
            meta = self.root / name / '.worknode'
            meta.mkdir(parents=True)
            (meta / 'schedule.md').write_text('# 第一项 [已完成]\n# 第二项\n', encoding='utf-8')
        self.now = 1_800_000_000.0
        self.file = self.root / 'accounts.json'
        self.api = CompanionAPI([self.root / 'shared'], Accounts(self.file, clock=lambda: self.now))

    def call(self, method, target, payload=None, token=None):
        headers = [] if token is None else [('Authorization', 'Bearer ' + token)]
        body = b'' if payload is None else json.dumps(payload).encode()
        return self.api.handle(method, target, headers, body)

    def apply(self, username='alice', password='password-123', note='我是张三', **extra):
        return self.call('POST', '/v1/account/apply', {'username': username, 'password': password, 'note': note, **extra})

    def login(self, username='alice', password='password-123'):
        return self.call('POST', '/v1/account/login', {'username': username, 'password': password})

    def join(self, username='alice', password='password-123'):
        self.assertEqual(self.apply(username, password)[0], 202)
        self.assertTrue(self.api.accounts.decide(username, True))
        status, payload = self.login(username, password)
        self.assertEqual(status, 200, payload)
        return payload['token']

    def test_application_waits_for_the_desktop(self):
        status, payload = self.apply()
        self.assertEqual((status, payload), (202, {'state': 'pending'}))
        application, = self.api.accounts.pending()
        self.assertEqual((application.username, application.note, application.state), ('alice', '我是张三', 'pending'))
        status, payload = self.login()
        self.assertEqual(status, 403)
        self.assertIn('等电脑确认', payload['error'])
        self.assertEqual(self.apply()[0], 409)
        self.assertEqual(self.call('GET', '/v1/state')[0], 401)
        self.assertEqual(self.call('POST', '/v1/requests', {})[0], 401)
        self.assertEqual(self.api.accounts.approved(), [])
        self.assertFalse(self.api.accounts.decide('nobody', True))

        self.assertTrue(self.api.accounts.decide('alice', True))
        self.assertFalse(self.api.accounts.decide('alice', True))
        token = self.login()[1]['token']
        status, state = self.call('GET', '/v1/state', token=token)
        self.assertEqual(status, 200)
        self.assertEqual((state['protocol'], state['account']), (1, 'alice'))
        self.assertEqual(self.api.accounts.approved()[0].username, 'alice')
        self.assertEqual(self.apply()[0], 409)   # an approved name cannot be applied for again

    def test_rejected_application_can_be_applied_again(self):
        self.apply('bob')
        self.assertTrue(self.api.accounts.decide('bob', False))
        self.assertEqual(self.api.accounts.approved(), [])
        status, payload = self.login('bob')
        self.assertEqual(status, 403)
        self.assertIn('重新申请', payload['error'])
        self.assertEqual(self.apply('bob', password='another-pass-1')[0], 202)
        self.assertTrue(self.api.accounts.decide('bob', True))
        self.assertEqual(self.login('bob', 'another-pass-1')[0], 200)
        self.assertEqual(self.login('bob', 'password-123')[0], 401)   # the first password was replaced

    def test_the_explicit_worknode_project_can_be_shared_without_a_plan_file(self):
        worknode = self.root / 'WorkNode'
        (worknode / '.worknode').mkdir(parents=True)
        (worknode / 'main.py').write_text('', encoding='utf-8')
        (worknode / '.git').mkdir()
        paths = candidates(str(self.root), self_project=worknode)
        self.assertEqual([path.name for path in paths], ['WorkNode', 'not-shared', 'shared'])

        shared = CompanionAPI([worknode], Accounts(self.root / 'worknode-accounts.json'),
                              trusted_paths=(worknode,))
        self.assertEqual(shared.projects.snapshots()[0]['name'], 'WorkNode')
        token = shared.handle('POST', '/v1/account/apply',
                              [], b'{"username":"alice","password":"password-123"}')
        self.assertEqual(token[0], 202)
        self.assertTrue(shared.accounts.decide('alice', True))
        login = shared.handle('POST', '/v1/account/login',
                              [], b'{"username":"alice","password":"password-123"}')
        self.assertEqual(login[0], 200)

    def test_each_account_sees_shared_projects_and_only_its_own_requests(self):
        alice, bob = self.join('alice'), self.join('bob', 'bob-password-1')
        for token in (alice, bob):
            status, state = self.call('GET', '/v1/state', token=token)
            self.assertEqual(status, 200)
            self.assertEqual([p['name'] for p in state['projects']], ['shared'])
            self.assertEqual((state['projects'][0]['done'], state['projects'][0]['total']), (1, 2))
            self.assertNotIn(str(self.root), json.dumps(state))
            self.assertNotIn('sessions', state)
        project = state['projects'][0]['id']
        key = str(uuid4())
        task = {'id': key, 'project_id': project, 'prompt': '检查进度'}
        self.assertEqual(self.call('POST', '/v1/requests', task, token=alice)[1]['state'], 'pending')
        self.assertEqual(self.api.requests.pending(), [(key, project, '检查进度', 'alice')])
        self.assertEqual(self.call('GET', '/v1/state', token=bob)[1]['requests'], [])
        self.assertEqual(self.call('GET', '/v1/state', token=alice)[1]['requests'], [{'id': key, 'project_id': project, 'state': 'pending', 'prompt': '检查进度'}])
        # The same request id under another account is not a retry of alice's request.
        self.assertEqual(self.call('POST', '/v1/requests', task, token=bob)[0], 409)
        self.assertEqual([p.name for p in candidates(str(self.root))], ['not-shared', 'shared'])

    def test_submission_is_idempotent_and_requires_local_approval(self):
        token = self.join()
        key = str(uuid4())
        project_id = self.call('GET', '/v1/state', token=token)[1]['projects'][0]['id']
        task = {'id': key, 'project_id': project_id, 'prompt': '检查进度'}
        self.assertEqual(self.call('POST', '/v1/requests', task)[0], 401)
        self.assertEqual(self.call('POST', '/v1/requests', task, token=token)[1]['state'], 'pending')
        self.assertEqual(self.call('POST', '/v1/requests', task, token=token)[1]['state'], 'pending')
        self.assertEqual(self.call('POST', '/v1/requests', {**task, 'prompt': '另一条任务'}, token=token)[0], 409)
        self.assertEqual(self.call('POST', '/v1/approve', task, token=token)[0], 404)
        self.assertTrue(self.api.requests.transition(key, 'pending', 'running'))
        self.assertFalse(self.api.requests.transition(key, 'pending', 'running'))
        self.assertEqual(self.call('POST', '/v1/requests', task, token=token)[1]['state'], 'running')
        self.api.requests.transition(key, 'running', 'finished')
        self.assertEqual(self.call('GET', '/v1/state', token=token)[1]['requests'], [{'id': key, 'project_id': project_id, 'state': 'finished', 'prompt': '检查进度'}])

    def test_selected_tree_uses_real_content_and_retries_keep_the_approved_snapshot(self):
        token = self.join()
        plan = self.root / 'shared' / '.worknode' / 'schedule.md'
        plan.write_text('# 交付\n父项正文\n## 检查\n只分析登录\n### 测试\n覆盖弱网\n# 其他\n无关内容\n', encoding='utf-8')
        project = self.call('GET', '/v1/state', token=token)[1]['projects'][0]
        self.assertEqual([task['depth'] for task in project['tasks']], [0, 1, 2, 0])
        task_ids = [task['id'] for task in project['tasks'][2:3]]
        task = dict(id=str(uuid4()), project_id=project['id'], prompt='检查这些任务', task_ids=task_ids)
        self.assertEqual(self.call('POST', '/v1/requests', task, token=token)[0], 202)
        pending = self.api.requests.pending()[0][2]
        self.assertIn('交付 / 检查', pending)
        self.assertNotIn('只分析登录', pending)
        self.assertIn('覆盖弱网', pending)
        self.assertNotIn('无关内容', pending)
        plan.write_text('# 新计划\n内容已改变\n', encoding='utf-8')
        # Retrying an accepted submission does not rebuild its context from the changed file.
        self.assertEqual(self.call('POST', '/v1/requests', task, token=token)[0], 202)
        self.assertEqual(self.api.requests.pending()[0][2], pending)
        self.assertEqual(self.call('POST', '/v1/requests', {**task, 'id': str(uuid4())}, token=token)[0], 409)
        for ids in ('not-a-list', [1], [task_ids[0]] * 2, ['x' * 32]):
            self.assertEqual(self.call('POST', '/v1/requests', {**task, 'task_ids': ids}, token=token)[0], 400)

    def test_catalog_and_output_are_available_without_leaking_another_accounts_task(self):
        from core.companion.requests import CONCLUSION_LIMIT, LOG_LIMIT
        from core.md_plugins.templates import TEMPLATES

        alice, bob = self.join(), self.join('bob', 'bob-password-1')
        state = self.call('GET', '/v1/state', token=alice)[1]
        self.assertEqual([p['name'] for p in state['plugins']], [t.name for t in TEMPLATES])
        self.assertEqual(state['plugins'][0]['fence'], TEMPLATES[0].fence)
        key = str(uuid4())
        task = dict(id=key, project_id=state['projects'][0]['id'], prompt='分析')
        self.call('POST', '/v1/requests', task, token=alice)
        route = '/v1/requests/' + key
        self.assertEqual(self.call('GET', route)[0], 401)
        self.assertEqual(self.call('GET', route, token=bob)[0], 404)
        self.api.requests.output(key, 'not started')
        self.api.requests.transition(key, 'pending', 'running')
        self.api.requests.output(key, '开始分析\n', 'thinking')
        self.api.requests.output(key, '工具结果\n', 'tool_result(test)')
        self.assertEqual(self.call('GET', route, token=alice)[1]['logs'], '开始分析\n工具结果\n')
        self.api.requests.output(key, 'x' * LOG_LIMIT + '最后一行')
        # Run tracker can finish before queued UI result callbacks arrive.
        self.api.requests.transition(key, 'running', 'finished')
        self.api.requests.conclude(key, '结论' * CONCLUSION_LIMIT)
        detail = self.call('GET', route, token=alice)[1]
        self.assertTrue(detail['logs'].endswith('最后一行'))
        self.assertEqual(len(detail['logs']), LOG_LIMIT)
        self.assertEqual(len(detail['conclusion']), CONCLUSION_LIMIT)
        self.assertTrue(detail['logs_truncated'] and detail['conclusion_truncated'])
        self.assertNotIn('logs', self.call('GET', '/v1/state', token=alice)[1]['requests'][0])
        plan = self.root / 'shared' / '.worknode' / 'schedule.md'
        plan.unlink()
        self.assertEqual(self.call('GET', route, token=alice)[0], 404)

    def test_project_output_reuses_the_latest_session_logs_and_its_conclusion_journal(self):
        from core.ai_module.ai_output import append_session_output
        from core.session_results import append_result
        from core.companion.requests import LOG_LIMIT

        token = self.join()
        project = self.call('GET', '/v1/state', token=token)[1]['projects'][0]['id']
        route = f'/v1/projects/{project}/output'
        self.assertEqual(self.call('GET', route)[0], 401)
        self.assertEqual(self.call('GET', '/v1/projects/not-shared/output', token=token)[0], 404)
        self.assertEqual(self.call('GET', route, token=token)[1]['logs'], '')
        path = self.root / 'shared'
        append_session_output(str(path), 'desktop-session', '桌面端发起的任务\n' + '日志' * LOG_LIMIT)
        append_result(path, 'desktop-session', 'run-1', task='检查桌面任务', conclusion='检查通过。')
        status, detail = self.call('GET', route, token=token)
        self.assertEqual(status, 200)
        self.assertEqual(len(detail['logs']), LOG_LIMIT)
        self.assertTrue(detail['logs_truncated'])
        self.assertIn('检查通过。', detail['conclusion'])
        self.assertNotIn(str(path), json.dumps(detail))
        # A newer session must not inherit the older session's conclusion.
        append_session_output(str(path), 'another-session', '新会话正在分析\n')
        other = path / '.worknode' / 'ai_out' / 'another-session.md'
        import os
        os.utime(other, (2_000_000_000, 2_000_000_000))
        detail = self.call('GET', route, token=token)[1]
        self.assertEqual(detail['logs'], '新会话正在分析\n')
        self.assertEqual(detail['conclusion'], '')

    def test_client_cannot_supply_paths_tools_or_permission_overrides(self):
        token = self.join()
        task = {'id': str(uuid4()), 'project_id': self.call('GET', '/v1/state', token=token)[1]['projects'][0]['id'], 'prompt': '分析'}
        self.assertEqual(self.call('POST', '/v1/requests', {**task, 'project_id': '../other'}, token=token)[0], 404)
        for extra in ({'cwd': 'elsewhere'}, {'permission_mode': 'default'}, {'prompt': 'a' * 4001}, {'prompt': '   '}):
            self.assertEqual(self.call('POST', '/v1/requests', {**task, **extra}, token=token)[0], 400)
        self.assertEqual(self.api.requests.pending(), [])
        for method, target in (('GET', '/v1/sessions'), ('GET', '/v1/state?all=1'), ('POST', '/v1/account/approve'), ('GET', '/v1/../x'),
                               ('DELETE', '/v1/state'), ('GET', '/'), ('GET', '/v1/')):
            with self.subTest(target=target):
                self.assertEqual(self.call(method, target, token=token)[0], 404)
        for body in (b'', b'[]', b'{', b'\xff'):
            with self.subTest(body=body):
                self.assertEqual(self.api.handle('POST', '/v1/account/login', [], body)[0], 400)
        self.assertEqual(self.api.handle('POST', '/v1/account/login', [], b'x' * 24_577)[0], 400)

    def test_ai_settings_and_catalog_reuse_project_profiles_without_exporting_credentials(self):
        from core.ai_module import ai_config
        from core.ai_module.model_catalog import ModelChoice

        path = self.root / 'shared'
        config = ai_config.default_config()
        config.model = 'claude-project-model'
        config.env_vars = [{'key': 'ANTHROPIC_AUTH_TOKEN', 'value': 'test-only-secret'}]
        config.service_profiles['chatgpt'] = {'model': 'codex-project-model', 'effort': 'high'}
        ai_config.save_config(str(path), config)
        token = self.join()
        project = self.call('GET', '/v1/state', token=token)[1]['projects'][0]['id']
        route = f'/v1/projects/{project}'
        self.assertEqual(self.call('GET', route + '/ai-config')[0], 401)
        status, value = self.call('GET', route + '/ai-config', token=token)
        self.assertEqual(status, 200)
        services = {s['id']: s for s in value['services']}
        self.assertEqual(services['claude']['defaults']['model'], 'claude-project-model')
        self.assertEqual(services['chatgpt']['defaults']['model'], 'codex-project-model')
        self.assertNotIn('test-only-secret', json.dumps(value))
        with patch('core.companion.ai_settings.list_model_choices', return_value=[ModelChoice('codex-choice', '可用模型')]) as catalog:
            status, result = self.call('POST', route + '/models', {'provider': 'chatgpt'}, token=token)
        self.assertEqual((status, result['models'][0]['id']), (200, 'codex-choice'))
        self.assertEqual(catalog.call_args.args[0].provider, 'chatgpt')
        self.assertEqual(catalog.call_args.args[0].model, 'codex-project-model')
        with patch('core.companion.ai_settings.list_model_choices', side_effect=RuntimeError('secret-address')):
            status, result = self.call('POST', route + '/models', {'provider': 'chatgpt'}, token=token)
        self.assertEqual(status, 502)
        self.assertNotIn('secret-address', str(result))

    def test_ai_choices_are_frozen_per_request_and_config_save_requires_desktop_action(self):
        from core.ai_module import ai_config
        from core.companion.ai_settings import save_defaults

        token = self.join()
        path = self.root / 'shared'
        config = ai_config.default_config()
        config.project_spec = '保留项目规格'
        config.env_vars = [{'key': 'EXISTING_SETTING', 'value': 'keep'}]
        ai_config.save_config(str(path), config)
        project = self.call('GET', '/v1/state', token=token)[1]['projects'][0]['id']
        options = {'provider': 'chatgpt', 'model': 'codex-selected', 'effort': 'xhigh', 'enable_code_analysis': True}
        task = dict(id=str(uuid4()), project_id=project, prompt='分析', run_options=options)
        self.assertEqual(self.call('POST', '/v1/requests', task, token=token)[0], 202)
        self.assertEqual(self.call('POST', '/v1/requests', task, token=token)[0], 202)
        self.assertEqual(self.api.requests.detail(task['id'], 'alice')['run_options'], options)
        self.assertEqual(self.call('POST', '/v1/requests', {**task, 'run_options': {**options, 'model': 'changed'}}, token=token)[0], 409)
        request = {**task, 'id': str(uuid4()), 'kind': 'ai_config', 'prompt': '更新项目 AI 配置'}
        self.assertEqual(self.call('POST', '/v1/requests', request, token=token)[0], 202)
        self.assertNotIn('chatgpt', ai_config.load_config(str(path)).service_profiles)
        save_defaults(path, options)  # the desktop-only approval action
        saved = ai_config.load_config(str(path))
        self.assertEqual(saved.model, config.model)
        self.assertEqual(saved.project_spec, config.project_spec)
        self.assertEqual(saved.env_vars, config.env_vars)
        self.assertEqual(saved.service_profiles['chatgpt']['model'], 'codex-selected')
        self.assertTrue(saved.enable_code_analysis)
        for invalid in ({'provider': 'unknown'}, {'provider': 'chatgpt', 'thinking': False},
                        {'provider': 'chatgpt', 'effort': 'max'}, {'provider': 'claude', 'thinking': 1},
                        {'provider': 'claude', 'model': 'has space'}, {'provider': 'claude', 'env_vars': []},
                        {'provider': 'claude', 'permission_mode': 'bypassPermissions'}):
            self.assertEqual(self.call('POST', '/v1/requests', {**task, 'id': str(uuid4()), 'run_options': invalid}, token=token)[0], 400)

    def test_bad_credentials_are_refused_with_a_reason(self):
        for payload, message in (({'username': 'ab', 'password': 'password-123'}, '账号'),
                                 ({'username': 'alice', 'password': 'short'}, '密码'),
                                 ({'username': 'alice', 'password': 'password-123', 'note': 'x' * 81}, '备注'),
                                 ({'username': 'alice', 'password': 'password-123', 'extra': 1}, '账号信息'),
                                 ({'username': 'alice'}, '账号信息')):
            with self.subTest(payload=payload):
                status, answer = self.call('POST', '/v1/account/apply', payload)
                self.assertEqual(status, 400)
                self.assertIn(message, answer['error'])
        self.assertEqual(self.api.accounts.pending(), [])

    def test_repeated_failures_slow_down(self):
        self.join('alice')
        for _ in range(5):
            self.assertEqual(self.login(password='wrong-password')[0], 401)
        status, payload = self.login()
        self.assertEqual(status, 429)
        self.assertIn('分钟后再试', payload['error'])
        self.now += 301
        self.assertEqual(self.login()[0], 200)

        # Independently of any one name, a burst of attempts is cut off for a minute.
        self.now += 301
        for index in range(accounts_module.ATTEMPTS_PER_MINUTE):
            self.assertEqual(self.login(f'ghost{index}', 'whatever-pass')[0], 401)
        status, payload = self.login()
        self.assertEqual(status, 429)
        self.assertIn('一分钟后再试', payload['error'])
        self.assertEqual(self.apply('carol')[0], 429)
        self.now += 61
        self.assertEqual(self.login()[0], 200)

    def test_pending_applications_are_capped(self):
        for index in range(accounts_module.PENDING_LIMIT):
            self.assertEqual(self.apply(f'user{index}')[0], 202)
        self.now += 61
        status, payload = self.apply(f'user{accounts_module.PENDING_LIMIT}')
        self.assertEqual(status, 429)
        self.assertTrue(self.api.accounts.decide('user0', True))
        self.assertEqual(self.apply(f'user{accounts_module.PENDING_LIMIT}')[0], 202)

    def test_accounts_and_sessions_survive_a_restart(self):
        old = self.join('alice')
        self.now += 86400
        restarted = CompanionAPI([self.root / 'shared'], Accounts(self.file, clock=lambda: self.now))
        status, state = restarted.handle('GET', '/v1/state', [('Authorization', 'Bearer ' + old)], b'')
        self.assertEqual((status, state['account']), (200, 'alice'))
        self.assertNotIn('password-123', self.file.read_text(encoding='utf-8'))
        self.assertNotIn(old, self.file.read_text(encoding='utf-8'))
        self.now += 31 * 86400
        self.assertIsNone(restarted.accounts.session(old))
        self.assertEqual(restarted.handle('GET', '/v1/state', [('Authorization', 'Bearer ' + old)], b'')[0], 401)

    def test_logout_and_removal_end_the_sessions(self):
        alice, other = self.join('alice'), self.join('bob', 'bob-password-1')
        self.assertEqual(self.call('POST', '/v1/account/logout', token=alice), (200, {}))
        self.assertEqual(self.call('GET', '/v1/state', token=alice)[0], 401)
        self.assertEqual(self.call('POST', '/v1/account/logout', token=alice), (200, {}))
        self.assertEqual(self.call('GET', '/v1/state', token=other)[0], 200)
        self.assertTrue(self.api.accounts.remove('bob'))
        self.assertFalse(self.api.accounts.remove('bob'))
        self.assertEqual(self.call('GET', '/v1/state', token=other)[0], 401)
        self.assertEqual(self.login('bob', 'bob-password-1')[0], 401)   # gone means gone: apply again

    def test_a_damaged_or_missing_account_file_starts_empty(self):
        self.file.write_text('{not json', encoding='utf-8')
        self.assertEqual(Accounts(self.file).approved(), [])
        self.file.write_text('{"accounts": [], "sessions": null}', encoding='utf-8')
        self.assertEqual(Accounts(self.file).pending(), [])
        self.assertEqual(store.read(self.file.parent / 'missing.json', {'a': 1}), {'a': 1})
        store.write(self.file, {'accounts': {}, 'sessions': {}})
        self.assertEqual(store.read(self.file, {}), {'accounts': {}, 'sessions': {}})


class RelaySettingsTests(unittest.TestCase):
    """The three values the desktop fills in, and the file that remembers them."""

    def setUp(self):
        root = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.object(settings, 'FILE', Path(root) / 'relay.json'))

    def test_address_port_and_key_are_checked_with_actionable_messages(self):
        plain = settings.parse(' Relay.Example.com/ ', 8443, ' ' + 'k' * 43 + ' ')
        self.assertEqual(plain, settings.RelaySettings('Relay.Example.com', 8443, 'k' * 43, True))
        self.assertEqual((plain.service_url, plain.control_url),
                         ('https://Relay.Example.com:8443', 'wss://Relay.Example.com:8443/_relay/agent/control'))
        self.assertEqual(settings.parse('https://1.2.3.4', '8450', 'k' * 16).port, 8450)
        local = settings.parse('http://127.0.0.1', 8787, 'k' * 43)
        self.assertEqual((local.secure, local.data_url), (False, 'ws://127.0.0.1:8787/_relay/agent/data'))
        self.assertEqual(settings.parse('[::1]', 8443, 'k' * 43).service_url, 'https://[::1]:8443')
        for address, port, key, message in (
                ('', 8443, 'k' * 43, '请填写'), ('1.2.3.4:8443', 8443, 'k' * 43, '不要带路径或端口'),
                ('relay.example.com/_relay/', 8443, 'k' * 43, '不要带路径或端口'), ('https://user@relay.example.com', 8443, 'k' * 43, '不要带路径或端口'),
                ('ftp://relay.example.com', 8443, 'k' * 43, 'https://'), ('http://relay.example.com', 8443, 'k' * 43, '必须使用 https'),
                ('relay example.com', 8443, 'k' * 43, '不要带路径或端口'),
                ('relay.example.com', 0, 'k' * 43, '端口'), ('relay.example.com', 65536, 'k' * 43, '端口'),
                ('relay.example.com', 'abc', 'k' * 43, '端口'), ('relay.example.com', True, 'k' * 43, '端口'),
                ('relay.example.com', 8443, 'short', 'key 不正确'), ('relay.example.com', 8443, 'k k k k k k k k k k k', 'key 不正确'),
                ('relay.example.com', 8443, 'k' * 129, 'key 不正确')):
            with self.subTest(address=address, port=port, key=key), self.assertRaises(ValueError) as raised:
                settings.parse(address, port, key)
            self.assertIn(message, str(raised.exception))

    def test_saved_values_round_trip_and_a_damaged_file_is_ignored(self):
        self.assertIsNone(settings.load())
        saved = settings.parse('1.2.3.4', 8443, 'k' * 43)
        settings.save(saved)
        self.assertEqual(settings.load(), saved)
        # Kept in plain text on purpose: it is what the person would otherwise retype after every start.
        self.assertEqual(json.loads(settings.FILE.read_text(encoding='utf-8')),
                         {'address': '1.2.3.4', 'port': 8443, 'key': 'k' * 43, 'secure': True, 'auto_connect': True})
        # A plain loopback relay stays plain after a restart: a saved ws:// address must not come back as wss://.
        plain = settings.parse('http://127.0.0.1', 8787, 'k' * 43)
        settings.save(plain)
        self.assertEqual(settings.load(), plain)
        self.assertEqual(settings.load().control_url, 'ws://127.0.0.1:8787/_relay/agent/control')
        settings.FILE.write_text('{"address": "1.2.3.4", "port": "eight"}', encoding='utf-8')
        self.assertIsNone(settings.load())
        settings.forget()
        settings.forget()
        self.assertFalse(settings.FILE.exists())

    def test_connection_intent_survives_restart_and_keeps_manual_disconnects(self):
        self.assertFalse(settings.should_connect())
        saved = settings.parse('relay.example.com', 8443, 'k' * 43)
        settings.save(saved)
        self.assertTrue(settings.should_connect())
        settings.set_auto_connect(False)
        self.assertFalse(settings.should_connect())
        self.assertEqual(settings.load(), saved)
        settings.save(saved)  # An explicit new connection opts back in.
        self.assertTrue(settings.should_connect())
        data = json.loads(settings.FILE.read_text(encoding='utf-8'))
        del data['auto_connect']  # Existing configured installations resume too.
        settings.FILE.write_text(json.dumps(data), encoding='utf-8')
        self.assertTrue(settings.should_connect())


class LinkNoiseTests(unittest.TestCase):
    def test_callback_errors_of_the_private_loop_stay_at_debug_level(self):
        # websockets tears down a never-connected socket after a failed attempt; the link status already says why.
        with self.assertLogs('core.companion.relay', level='DEBUG') as logs:
            RelayConnector._loop_error(None, {'message': 'Exception in callback Connection.connection_lost()',
                                              'exception': AttributeError('recv_messages')})
        self.assertIn('connection_lost', '\n'.join(logs.output))


class ProjectPickerTests(unittest.TestCase):
    """The second line of each row in the sharing list: how far the plan has got."""

    def test_step_counts_follow_the_plan_file_and_survive_a_missing_or_oversized_plan(self):
        root = self.enterContext(TemporaryDirectory())
        plan = Path(root) / 'demo' / '.worknode' / 'schedule.md'
        plan.parent.mkdir(parents=True)
        plan.write_text('# 一 [已完成]\n# 二\n# 三 [已完成]\n', encoding='utf-8')
        self.assertEqual(progress([plan.parents[1]]), {plan.parents[1]: (2, 3)})
        plan.write_text('# 一 [已完成]\n# 二 [已完成]\n', encoding='utf-8')
        self.assertEqual(progress([plan.parents[1]]), {plan.parents[1]: (2, 2)})
        plan.write_text('# 一\n' + '# 二\n' * 800000, encoding='utf-8')   # about 4.8 MB: past what a plan may have
        self.assertEqual(progress([plan.parents[1]]), {plan.parents[1]: (0, 0)})
        plan.unlink()
        self.assertEqual(progress([plan.parents[1]]), {plan.parents[1]: (0, 0)})


if __name__ == '__main__':
    unittest.main()
