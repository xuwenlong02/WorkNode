"""网关拒绝（思考模式要求回传推理内容）→ 同一会话自动续跑一次；续跑也不行才报可执行提示。

真机事故（2026-11-30 ohos_webrtc）：一次 $6 的 run 做到最后一步，第 12 个请求被网关以
"API Error: 400 The `reasoning_content` in the thinking mode must be passed back to the API"
拒绝，整轮以失败收场、任务回执没写。把这份会话历史复制出来原样重发立刻通过——偶发，
与会话内容无关。所以宿主识别后不改设置、不换会话，在同一会话里追加一条续跑提示词重开一次；
仍被拒绝就停下来给出可执行的提示，不做第三次。
"""
import asyncio
import tempfile
import unittest
from unittest.mock import patch

from claude_agent_sdk import ClaudeAgentOptions, ResultMessage, SystemMessage

from core.ai_module.config import ClaudeConfig
from core.ai_module.constants import (
    GATEWAY_CONTINUE_PROMPT, is_reasoning_required, reasoning_required_message,
)
from core.ai_module.claude import client as client_module
from core.ai_module.claude.client import ClaudeAIClient, gateway_reject_result
from core.ai_module.utils import format_api_error

REJECT = ('API Error: 400 The `reasoning_content` in the thinking mode must be passed back to the API. '
          '(request_id: 0788dcdc-09f2-4d24-b6ff-718b0df000de) (invalid_request_error)')
NOTICE = '⚠️ 上一轮请求被网关拒绝（思考模式要求回传推理内容），正在同一会话自动续跑一次。'


def init(session_id='sess-1'):
    return SystemMessage(subtype='init', data={'session_id': session_id, 'model': 'glm-5.4'})


def result(text, is_error=False):
    return ResultMessage(subtype='error' if is_error else 'success', duration_ms=1, duration_api_ms=1,
                         is_error=is_error, num_turns=1, session_id='sess-1', result=text,
                         usage={'input_tokens': 7, 'output_tokens': 3})


class SignatureTests(unittest.TestCase):
    def test_only_the_gateway_rejection_matches(self):
        self.assertTrue(is_reasoning_required(REJECT))
        self.assertTrue(gateway_reject_result(result(REJECT, is_error=True)))
        for other in ('', None, 'API Error: 400 Prompt exceeds max length', 'API Error: 500 boom',
                      'Response stalled mid-stream', REJECT.replace('must be passed back', 'was empty')):
            with self.subTest(other=other):
                self.assertFalse(is_reasoning_required(other), other)
        # 非错误结果里出现同样的字样（比如模型在复述这条报错）不算
        self.assertFalse(gateway_reject_result(result(REJECT)))

    def test_advice_says_what_happened_and_what_to_do(self):
        first = reasoning_required_message()
        self.assertIn('思考模式', first)
        self.assertIn('reasoning_content', first)
        self.assertIn('新会话（继承结论）', first)
        self.assertIn('request_id', first)
        retried = reasoning_required_message(retried=True)
        self.assertIn('自动续跑一次，仍被拒绝', retried)
        self.assertNotIn('自动续跑一次，仍被拒绝', first)
        self.assertEqual(format_api_error(REJECT), first)


class GatewayContinueTests(unittest.IsolatedAsyncioTestCase):
    def sdk(self, streams):
        """每次 ClaudeSDKClient(...) 新建一个假客户端，消息流依次取自 streams。"""
        created = []

        class SDK:
            def __init__(self, options=None, **_unused):
                self.queries = []
                self.stream = streams[len(created)]
                created.append(self)

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                pass

            async def query(self, text):
                self.queries.append(text)

            def receive_messages(self):
                async def messages():
                    for item in self.stream:
                        yield item
                return messages()

            def __getattr__(self, name):
                if name.startswith('_'):
                    # 私有属性的探测（BackgroundWait 的 cli_pid 用 getattr(…, None) 找 _transport）：
                    # 正常缺席即可，不算「意外的 SDK 调用」
                    raise AttributeError(name)
                raise AssertionError('unexpected SDK call: ' + name)

        return SDK, created

    async def run_query(self, streams, **options):
        sdk, created = self.sdk(streams)
        with tempfile.TemporaryDirectory() as root, \
             patch.object(client_module, 'ClaudeSDKClient', sdk), \
             patch('core.ai_module.claude.project_memory.configure_project_memory'):
            outputs, errors, usage, session_ids = [], [], [], []
            options = ClaudeAgentOptions(cwd=root, **options)
            await asyncio.wait_for(ClaudeAIClient._run_query.__wrapped__(
                ClaudeAIClient(), 'original task', options,
                lambda text, kind='': outputs.append((kind, text)),
                errors.append, usage.append, session_ids.append), 10)
        return created, options, outputs, errors, usage, session_ids

    async def test_a_new_session_run_continues_in_the_session_it_just_started(self):
        created, options, outputs, errors, usage, session_ids = await self.run_query(
            [[init(), result(REJECT, is_error=True)], [init(), result('done', )]])
        self.assertEqual(len(created), 2, '只续跑一次')
        self.assertEqual([sdk.queries for sdk in created], [['original task'], [GATEWAY_CONTINUE_PROMPT]])
        self.assertEqual((options.resume, options.fork_session), ('sess-1', False))
        self.assertEqual(errors, [''], '被拒绝的那一轮不记成错误，续跑成功就是成功')
        self.assertIn(('system:info', NOTICE + '\n'), outputs)
        self.assertEqual(session_ids, ['sess-1', 'sess-1'], '两次 init 是同一个会话')
        self.assertEqual(len(usage), 2, '被拒绝那一轮的用量照记（ResultMessage 的 usage 是该次查询的累计值）')
        self.assertIn(('success', 'done'), outputs)

    async def test_a_resumed_run_continues_its_own_session_without_forking_again(self):
        created, options, _outputs, errors, _usage, _ids = await self.run_query(
            [[result(REJECT, is_error=True)], [init('sess-9'), result('done')]],
            resume='sess-9', fork_session=True)
        self.assertEqual(len(created), 2)
        self.assertEqual((options.resume, options.fork_session), ('sess-9', False))
        self.assertEqual(errors, [''])

    async def test_a_second_rejection_stops_with_advice_and_no_third_attempt(self):
        created, _options, outputs, errors, _usage, _ids = await self.run_query(
            [[init(), result(REJECT, is_error=True)], [init(), result(REJECT, is_error=True)]])
        self.assertEqual(len(created), 2)
        self.assertEqual(errors, [reasoning_required_message(retried=True), ''])
        self.assertEqual([kind for kind, _text in outputs].count('system:info'), 1, '续跑提示只出一次')

    async def test_without_a_known_session_the_advice_is_shown(self):
        created, _options, outputs, errors, _usage, _ids = await self.run_query([[result(REJECT, is_error=True)]])
        self.assertEqual(len(created), 1)
        self.assertEqual(errors, [reasoning_required_message(), ''])
        self.assertNotIn(('system:info', NOTICE + '\n'), outputs)

    async def test_other_errors_are_reported_unchanged(self):
        created, options, _outputs, errors, _usage, _ids = await self.run_query(
            [[init(), result('API Error: 500 boom', is_error=True)]])
        self.assertEqual(len(created), 1)
        self.assertEqual((options.resume, errors), (None, ['API Error: 500 boom', '']))

    async def test_exception_shaped_rejection_does_not_degrade_the_session(self):
        errors, outputs = [], []
        config = ClaudeConfig(session_id='sess-1', resume=True)
        await ClaudeAIClient._handle_run_error(
            ClaudeAIClient(), RuntimeError(REJECT), 'task', config, True, lambda *_: None, errors.append,
            perm_bridge=None)
        self.assertEqual(errors, [reasoning_required_message()])
        self.assertEqual(outputs, [])


if __name__ == '__main__':
    unittest.main()
