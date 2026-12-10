"""「用量统计」里的输出速度（token/s）：假 SDK 驱动真 `_run_query`，不打真网关。

输出速度 = 去重后的输出 token ÷ 等模型的时间。计时从「模型不在生成」的最后一处起算
（CLI 就绪 / 工具结果到达），所以工具执行的这段时间不算在分母里。
"""
import asyncio
import tempfile
import unittest
from unittest.mock import patch

from claude_agent_sdk import AssistantMessage, ClaudeAgentOptions, ResultMessage, SystemMessage, TextBlock, ToolUseBlock, UserMessage

from core.ai_module.claude import client as client_module
from core.ai_module.claude.client import ClaudeAIClient


def result(text):
    return ResultMessage(subtype='success', duration_ms=1, duration_api_ms=1, is_error=False, num_turns=2,
                         session_id='sess-1', result=text, usage={'input_tokens': 7, 'output_tokens': 150})


class OutputSpeedTests(unittest.IsolatedAsyncioTestCase):
    async def run_query(self, items):
        class SDK:
            def __init__(self, options=None, **_unused):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, *_):
                pass

            async def query(self, text):
                pass

            def receive_messages(self):
                async def messages():
                    for kind, payload in items:
                        if kind == 'sleep':
                            await asyncio.sleep(payload)
                        else:
                            yield payload
                return messages()

            def __getattr__(self, name):
                if name.startswith('_'):
                    raise AttributeError(name)      # 私有属性探测（cli_pid 找 _transport）：正常缺席
                raise AssertionError('unexpected SDK call: ' + name)

        usage = []
        with tempfile.TemporaryDirectory() as root, \
             patch.object(client_module, 'ClaudeSDKClient', SDK), \
             patch('core.ai_module.claude.project_memory.configure_project_memory'):
            options = ClaudeAgentOptions(cwd=root)
            await asyncio.wait_for(ClaudeAIClient._run_query.__wrapped__(
                ClaudeAIClient(), 'task', options, lambda text, kind='': None, lambda _text: None,
                usage.append, lambda _sid: None), 20)
        return usage

    async def test_summary_carries_output_speed_and_leaves_tool_time_out(self):
        tool_call = AssistantMessage(model='glm-5.4', message_id='one',
                                     content=[ToolUseBlock(id='t1', name='Read', input={})],
                                     usage={'output_tokens': 100, 'cache_read_input_tokens': 400000})
        reply = AssistantMessage(model='glm-5.4', message_id='two', content=[TextBlock(text='ok')],
                                 usage={'output_tokens': 50, 'cache_read_input_tokens': 401000})
        tool_result = UserMessage(content=[{'type': 'tool_result', 'tool_use_id': 't1', 'content': 'file text'}])
        usage, = await self.run_query([
            ('msg', SystemMessage(subtype='init', data={'session_id': 'sess-1'})),
            ('sleep', 0.06), ('msg', tool_call),          # 等模型 0.06 秒
            ('sleep', 0.5), ('msg', tool_result),         # 工具执行 0.5 秒：不算
            ('sleep', 0.06), ('msg', reply),              # 等模型 0.06 秒
            ('msg', result('done')),
        ])
        seconds = usage['model_seconds']
        self.assertEqual((usage['model_requests'], usage['tool_calls'], usage['output_tokens']), (2, 1, 150))
        self.assertGreaterEqual(seconds, 0.12, '两次等模型的时间都记上了')
        self.assertLess(seconds, 0.5, '工具执行的那 0.5 秒不算在等模型里')
        self.assertEqual(usage['output_tps'], round(150 / seconds, 1))
        self.assertEqual((usage['first_request_tokens'], usage['last_request_tokens']), (400000, 401000))

    async def test_a_run_without_model_replies_reports_no_speed(self):
        usage, = await self.run_query([
            ('msg', SystemMessage(subtype='init', data={'session_id': 'sess-1'})),
            ('sleep', 0.05),
            ('msg', result('done')),
        ])
        self.assertEqual(usage['output_tokens'], 150, 'ResultMessage 的用量照报')
        self.assertNotIn('output_tps', usage, '没有模型回复可计时：不报速度，宁缺勿错')
        self.assertNotIn('model_seconds', usage)


if __name__ == '__main__':
    unittest.main()
