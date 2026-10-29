"""Specification approval gates, cancellation, drafts, UI and offline providers."""
import asyncio
import json
import os
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from types import MethodType
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtWidgets import QApplication

QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from core.ai_module import AIConfig, remove_client, run_ai
from core.ai_module.chatgpt.client import ChatGPTAIClient
from core.ai_module.claude.client import ClaudeAIClient
from core.ai_module.opencode.client import OpenCodeAIClient
from core.ai_module.specification import (
    SpecificationCancelled,
    execution_config,
    parse_specification,
    planning_config,
    review_contract,
)
from core.bridge.ask_user import resolve_any
from core.bridge.specification import SpecificationBridge
from ui.components.specification_card import SpecificationCard
from ui.floating_ai_window import FloatingAIWindow

RAW = json.dumps({'items': [
    {'requirement': '增加文件打开入口', 'acceptance': '选择文件后展示内容'},
    {'requirement': '显示根目录文档', 'acceptance': '列表不含子目录文件'},
    {'requirement': '标记生成文档', 'acceptance': '生成文件有独立标记'},
]}, ensure_ascii=False)
ITEMS = parse_specification(RAW)


def accepted(items):
    return {'items': [{'id': item['id'], 'action': 'accept'} for item in items]}


class SpecificationContractTests(unittest.TestCase):
    def test_invalid_or_verbose_specs_never_reach_development(self):
        for text in ('done', '{}', '{"items":[]}', '{"items":[{}]}',
                     json.dumps({'items': [{'requirement': 'x' * 161, 'acceptance': 'ok'}]})):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_specification(text)
        self.assertEqual(parse_specification('```json\n' + RAW + '\n```'), ITEMS)

    def test_manual_review_requires_every_item_and_rejects_unknown_ids(self):
        for answer in ({}, {'items': [{'id': 'other', 'action': 'accept'}]},
                       {'items': [{'id': 'S01', 'action': 'accept'}] * 2}):
            with self.subTest(answer=answer), self.assertRaises(ValueError):
                review_contract(ITEMS, answer)

    def test_timeout_keeps_rejections_and_replacements_and_defaults_only_pending(self):
        answer = {'items': [{'id': 'S01', 'action': 'reject'},
                            {'id': 'S02', 'action': 'replace', 'replacement': '只列 TXT，点击可查看'}],
                  'requirements': '不要改变配色'}
        contract = review_contract(ITEMS, answer, automatic=True)
        self.assertIn('用户替代要求：只列 TXT', contract)
        self.assertNotIn('列表不含子目录文件', contract)
        self.assertIn('明确排除（不得执行）：\n- 增加文件打开入口', contract)
        self.assertIn('S03 标记生成文档', contract)
        self.assertIn('不要改变配色', contract)

    def test_all_rejected_or_cancelled_does_not_authorize_execution(self):
        for answer in ({'spec_cancelled': True},
                       {'items': [{'id': item['id'], 'action': 'reject'} for item in ITEMS]}):
            with self.subTest(answer=answer), self.assertRaises(SpecificationCancelled):
                review_contract(ITEMS, answer, automatic=True)

    def test_unfinished_replacement_is_excluded_on_timeout(self):
        contract = review_contract(ITEMS, {'items': [{'id': 'S01', 'action': 'replace'}]}, automatic=True)
        self.assertIn('明确排除（不得执行）：\n- 增加文件打开入口', contract)
        self.assertNotIn('S01 增加文件打开入口', contract)

    def test_planning_is_readonly_isolated_and_cannot_publish_host_tools(self):
        original = AIConfig(session_id='original', resume=True, init=True, compact=True,
                            enable_actions=True, mcp_servers=[{'name': 'private'}], skills=['skill'])
        for provider in ('claude', 'chatgpt', 'opencode'):
            with self.subTest(provider=provider):
                config = planning_config(replace(original, provider=provider))
                self.assertIsNone(config.session_id)
                self.assertFalse(config.resume or config.init or config.compact)
                self.assertFalse(config.enable_actions or config.enable_ask_user or config.enable_hypium)
                self.assertFalse(config.mcp_servers or config.enable_session_store)
                self.assertEqual(config.permission_mode, 'plan')
                if provider == 'chatgpt':
                    from core.ai_module.chatgpt.options import thread_options
                    self.assertEqual(thread_options(config)['sandbox'], 'read-only')
                elif provider == 'opencode':
                    from core.ai_module.opencode.options import permission_rules
                    rules = permission_rules(config)
                    self.assertEqual((rules['edit'], rules['bash'], rules['task']), ('deny',) * 3)
                else:
                    from core.ai_module.claude.options_builder import build_base_opts
                    self.assertEqual(build_base_opts(config)['tools'], ['Read', 'Glob', 'Grep', 'LS'])
                    self.assertIn('Write', config.disallowed_tools)
                    self.assertNotIn('Write', config.allowed_tools)
        self.assertTrue(original.resume)
        self.assertEqual(original.skills, ['skill'])

    def test_planning_consumes_existing_limits_instead_of_resetting_budget(self):
        config = AIConfig(max_turns=4, max_budget_usd=1)
        remaining = execution_config(config, [{'num_turns': 1, 'cost_usd': .25}])
        self.assertEqual((remaining.max_turns, remaining.max_budget_usd), (3, .75))
        self.assertEqual((config.max_turns, config.max_budget_usd), (4, 1))
        for usage in ([{'num_turns': 4, 'cost_usd': .1}], [{'num_turns': 1, 'cost_usd': 1}], [{}]):
            with self.subTest(usage=usage), self.assertRaises(RuntimeError):
                execution_config(config, usage)


class SpecificationBridgeTests(unittest.IsolatedAsyncioTestCase):
    async def test_timeout_retains_live_draft_and_late_answers_expire(self):
        bridge = SpecificationBridge()
        questions = []
        bridge.configure(lambda qid, payload: questions.append((qid, payload)))
        task = asyncio.create_task(bridge.review({'items': ITEMS}, lambda draft: {**draft, '_automatic': True}, timeout=.03))
        await asyncio.sleep(0)
        question_id = questions[0][0]
        self.assertTrue(bridge.resolve(question_id, {'_spec_draft': True,
            'items': [{'id': 'S01', 'action': 'reject'}]}))
        result = await task
        self.assertTrue(result['_automatic'])
        self.assertEqual(result['items'][0]['action'], 'reject')
        self.assertFalse(bridge.resolve(question_id, accepted(ITEMS)))
        self.assertFalse(bridge._pending)
        self.assertTrue(questions[-1][1]['_closed'])

    async def test_activity_extends_inactivity_deadline(self):
        bridge = SpecificationBridge()
        questions = []
        bridge.configure(lambda qid, payload: questions.append(qid))
        task = asyncio.create_task(bridge.review({'items': ITEMS}, lambda draft: draft, timeout=.25))
        await asyncio.sleep(.1)
        bridge.resolve(questions[0], {'_spec_draft': True, 'requirements': 'updated'})
        await asyncio.sleep(.18)
        self.assertFalse(task.done())
        self.assertEqual((await task)['requirements'], 'updated')

    async def test_stop_cancels_review_and_cleans_future(self):
        bridge = SpecificationBridge()
        bridge.configure(lambda *_: None)
        task = asyncio.create_task(bridge.review({'items': ITEMS}, lambda draft: draft))
        await asyncio.sleep(0)
        bridge.cancel_all()
        with self.assertRaises(asyncio.CancelledError):
            await task
        self.assertFalse(bridge._reviews)

    async def test_missing_ui_fails_without_authorizing_execution(self):
        with self.assertRaises(RuntimeError):
            await SpecificationBridge().review({'items': ITEMS}, lambda draft: draft)


class SpecificationRuntimeTests(unittest.TestCase):
    def client(self, cls, result=RAW):
        client = cls()
        calls = []

        async def sdk(_self, *, user_prompt, config, emit_output, emit_error, emit_usage=None, **_kwargs):
            calls.append((user_prompt, config))
            planning = config.specification_planning
            emit_output(result if planning else 'implemented', 'success')
            if emit_usage:
                emit_usage({'input_tokens': 10, 'num_turns': 1, 'cost_usd': .01})
            emit_error('')

        client._run_with_sdk = MethodType(sdk, client)
        return client, calls

    def test_all_providers_wait_before_executing_and_finish_once(self):
        for provider, cls in (('claude', ClaudeAIClient), ('chatgpt', ChatGPTAIClient), ('opencode', OpenCodeAIClient)):
            with self.subTest(provider=provider):
                client, calls = self.client(cls)
                ready, done = threading.Event(), threading.Event()
                questions, outputs, usages, exits, errors = [], [], [], [], []

                def question(qid, payload, questions=questions, ready=ready):
                    if not payload.get('_closed'):
                        questions.append(qid)
                        ready.set()

                client.run('implement', AIConfig(provider=provider, spec_review_enabled=True, on_ask_user=question),
                    on_output=lambda text, kind, outputs=outputs: outputs.append((text, kind)), on_usage=usages.append,
                    on_error=errors.append, on_finished=lambda code, exits=exits, done=done: (exits.append(code), done.set()))
                self.assertTrue(ready.wait(3))
                self.assertEqual(len(calls), 1)
                self.assertFalse(any(kind == 'success' for _, kind in outputs))
                self.assertFalse(done.is_set())
                self.assertTrue(resolve_any(questions[0], accepted(ITEMS)))
                self.assertTrue(done.wait(3), errors)
                client._thread.join(2)
                self.assertEqual(exits, [0])
                self.assertEqual(errors, [''])
                self.assertEqual(len(calls), 2)
                self.assertIn('本次执行规格', calls[1][0])
                self.assertIn('本次执行规格', calls[1][1].system_prompt_append)
                self.assertEqual([text for text, kind in outputs if kind == 'success'], ['implemented'])
                self.assertEqual([row.get('phase') for row in usages], ['specification', None])

    def test_opt_out_skips_planning_and_questions(self):
        client, calls = self.client(ChatGPTAIClient)
        done = threading.Event()
        client.run('implement', AIConfig(), on_finished=lambda _: done.set())
        self.assertTrue(done.wait(3))
        client._thread.join(2)
        self.assertEqual(len(calls), 1)

    def test_two_reviews_remain_independent_when_one_is_cancelled(self):
        first, first_calls = self.client(ChatGPTAIClient)
        second, second_calls = self.client(OpenCodeAIClient)
        first_ready, first_done, second_done = threading.Event(), threading.Event(), threading.Event()

        def hold(_qid, payload):
            if not payload.get('_closed'):
                first_ready.set()

        def accept(qid, payload):
            if not payload.get('_closed'):
                resolve_any(qid, accepted(payload['items']))

        first.run('first', AIConfig(spec_review_enabled=True, on_ask_user=hold),
                  on_finished=lambda _: first_done.set())
        self.assertTrue(first_ready.wait(3))
        second.run('second', AIConfig(spec_review_enabled=True, on_ask_user=accept),
                   on_finished=lambda _: second_done.set())
        self.assertTrue(second_done.wait(3))
        self.assertFalse(first_done.is_set())
        first.stop()
        self.assertTrue(first_done.wait(3))
        first._thread.join(2)
        second._thread.join(2)
        self.assertEqual(len(first_calls), 1)
        self.assertEqual(len(second_calls), 2)

    def test_cancel_invalid_specs_and_stop_never_start_second_phase(self):
        for mode in ('cancel', 'invalid', 'stop'):
            with self.subTest(mode=mode):
                client, calls = self.client(ChatGPTAIClient, result='not JSON' if mode == 'invalid' else RAW)
                ready, done = threading.Event(), threading.Event()

                def question(qid, payload, ready=ready, mode=mode):
                    if payload.get('_closed'):
                        return
                    ready.set()
                    if mode == 'cancel':
                        resolve_any(qid, {'spec_cancelled': True})

                exits = []
                client.run('implement', AIConfig(spec_review_enabled=True, on_ask_user=question),
                    on_finished=lambda code, exits=exits, done=done: (exits.append(code), done.set()))
                if mode == 'stop':
                    self.assertTrue(ready.wait(3))
                    client.stop()
                self.assertTrue(done.wait(3))
                client._thread.join(2)
                self.assertEqual(len(calls), 1)
                self.assertEqual(exits, [1])

    def test_real_codex_subprocess_runs_readonly_plan_before_native_execution(self):
        import sys

        from tests.test_ai_providers import FIXTURE, fixture_config
        with tempfile.TemporaryDirectory() as folder:
            questions, outputs, errors = [], [], []
            done = threading.Event()

            def question(qid, payload):
                if not payload.get('_closed'):
                    questions.append(payload)
                    resolve_any(qid, accepted(payload['items']))

            config = replace(fixture_config(folder, 'specification'), spec_review_enabled=True, on_ask_user=question)
            with patch('core.ai_module.chatgpt.client.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                try:
                    run_ai('open files', config, client_key=folder, on_error=errors.append,
                        on_output=lambda text, kind: outputs.append((text, kind)), on_finished=lambda _: done.set())
                    self.assertTrue(done.wait(8), errors)
                finally:
                    remove_client(folder)
            trace = [json.loads(line) for line in (Path(folder) / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            threads = [row['params'] for row in trace if row.get('method') == 'thread/start']
            self.assertEqual(len(threads), 2)
            self.assertEqual(threads[0]['sandbox'], 'read-only')
            self.assertFalse(threads[0].get('dynamicTools'))
            self.assertEqual(len(questions), 1)
            self.assertEqual(errors, [''])
            self.assertEqual([text for text, kind in outputs if kind == 'success'], ['你好 Codex'])

    @unittest.skipUnless(os.environ.get('WORKNODE_OPENCODE_INTEGRATION') == '1', 'native CLI opt-in')
    def test_native_opencode_plan_review_execution_uses_local_fake_model(self):
        from tests.test_opencode_provider import fake_model_api, fixture_config
        with tempfile.TemporaryDirectory() as folder, fake_model_api(planning_reply=RAW) as (url, requests):
            done = threading.Event()
            questions, errors, exits, usages = [], [], [], []

            def question(qid, payload):
                if not payload.get('_closed'):
                    questions.append(payload)
                    resolve_any(qid, accepted(payload['items']))

            config = fixture_config(folder, url, spec_review_enabled=True, on_ask_user=question)
            try:
                run_ai('open files', config, client_key=folder, on_error=errors.append, on_usage=usages.append,
                    on_finished=lambda code: (exits.append(code), done.set()))
                self.assertTrue(done.wait(35), errors)
            finally:
                remove_client(folder)
            self.assertEqual(exits, [0], errors)
            self.assertEqual(len(questions), 1)
            self.assertEqual([row.get('phase') for row in usages], ['specification', None])
            self.assertGreaterEqual(len(requests), 2)


class SpecificationUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_checkbox_defaults_on_and_survives_backend_changes(self):
        window = FloatingAIWindow()
        self.addCleanup(window.deleteLater)
        self.assertTrue(window.get_run_options()['spec_review_enabled'])
        window.spec_review_cb.setChecked(False)
        window._provider_combo.setCurrentIndex(window._provider_combo.findData('opencode'))
        self.assertFalse(window.get_run_options()['spec_review_enabled'])

    def test_products_runner_forwards_the_opt_out(self):
        from types import SimpleNamespace

        from ui.work_products.ai_runner import ProductsAIRunner
        calls = []
        host = SimpleNamespace(run_ai=lambda **kwargs: calls.append(kwargs) or 'run')
        runner = ProductsAIRunner(host)
        runner.run(prompt='write docs', cwd='.', run_label='docs', output_widget=None,
                   spec_review_enabled=False)
        self.assertFalse(calls[0]['spec_review_enabled'])

    def test_single_card_requires_decisions_and_keeps_custom_choices(self):
        card = SpecificationCard('question', {'items': ITEMS})
        answers = []
        card.answered.connect(lambda _qid, answer: answers.append(json.loads(answer)))
        self.assertFalse(card.execute.isEnabled())
        card.rows[0][1].setCurrentIndex(card.rows[0][1].findData('reject'))
        card.rows[1][1].setCurrentIndex(card.rows[1][1].findData('replace'))
        self.assertFalse(card.defaults.isEnabled())
        card.rows[1][2].setPlainText('只展示 TXT')
        card._use_defaults()
        self.assertTrue(card.execute.isEnabled())
        self.assertEqual([row['action'] for row in card.answer()['items']], ['reject', 'replace', 'accept'])
        card.requirements.setPlainText('保留现有配色')
        card._send_draft()
        self.assertTrue(answers[-1]['_spec_draft'])
        card._submit()
        self.assertEqual(answers[-1]['requirements'], '保留现有配色')
        self.assertNotIn('_spec_draft', answers[-1])


if __name__ == '__main__':
    unittest.main()
