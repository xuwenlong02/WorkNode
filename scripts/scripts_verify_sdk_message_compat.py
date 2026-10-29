"""Exercise real SDK parsers and receive_messages without starting a CLI/model."""
import asyncio
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient
from claude_agent_sdk._errors import MessageParseError
from claude_agent_sdk._internal import client as sdk_client, message_parser
from core.ai_module.project_runtime import configure_project_runtime
from core.ai_module.sdk_message_compat import install_message_parser_compat

_ORIGINAL = message_parser.parse_message


def assistant(content):
    return {
        'type': 'assistant', 'uuid': 'assistant-fixture', 'session_id': 'session-fixture',
        'parent_tool_use_id': 'parent-fixture',
        'message': {'model': 'fixture', 'id': 'message-fixture', 'content': content,
                    'usage': {'output_tokens': 2}, 'stop_reason': 'tool_use'},
    }


def unsigned():
    return {'type': 'thinking', 'thinking': 'unsigned fixture'}


def result():
    return {'type': 'result', 'subtype': 'success', 'duration_ms': 1,
            'duration_api_ms': 1, 'is_error': False, 'num_turns': 1,
            'session_id': 'session-fixture', 'result': 'finished'}


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.parser_patch = patch.object(message_parser, 'parse_message', _ORIGINAL)
        self.query_patch = patch.object(sdk_client, 'parse_message', _ORIGINAL)
        self.parser_patch.start()
        self.query_patch.start()
        self.addCleanup(self.query_patch.stop)
        self.addCleanup(self.parser_patch.stop)

    def test_original_sdk_reproduces_signature_error(self):
        with self.assertRaisesRegex(MessageParseError, "'signature'"):
            _ORIGINAL(assistant([unsigned(), {'type': 'text', 'text': 'reply'}]))

    def test_mixed_content_and_metadata_survive_without_mutating_raw_message(self):
        install_message_parser_compat()
        payload = assistant([
            unsigned(), {'type': 'text', 'text': 'reply'},
            {'type': 'thinking', 'thinking': 'signed fixture', 'signature': 'fixture-signature'},
            {'type': 'tool_use', 'id': 'tool-fixture', 'name': 'Read', 'input': {'path': 'fixture'}},
        ])
        before = deepcopy(payload)
        with self.assertLogs('ai_module', level='WARNING') as logs:
            parsed = message_parser.parse_message(payload)
        self.assertEqual(payload, before)
        self.assertEqual([type(block).__name__ for block in parsed.content],
                         ['TextBlock', 'ThinkingBlock', 'ToolUseBlock'])
        self.assertEqual(parsed.content[0].text, 'reply')
        self.assertEqual(parsed.content[1].signature, 'fixture-signature')
        self.assertEqual(parsed.content[2].input, {'path': 'fixture'})
        for name, expected in [('uuid', 'assistant-fixture'), ('message_id', 'message-fixture'),
                               ('session_id', 'session-fixture'), ('parent_tool_use_id', 'parent-fixture'),
                               ('usage', {'output_tokens': 2}), ('stop_reason', 'tool_use')]:
            self.assertEqual(getattr(parsed, name), expected)
        self.assertIn('signature', logs.output[0])
        self.assertNotIn('unsigned fixture', logs.output[0])

    def test_signed_thinking_is_untouched(self):
        install_message_parser_compat()
        payload = assistant([{'type': 'thinking', 'thinking': 'fixture', 'signature': 'original'}])
        self.assertEqual(message_parser.parse_message(payload), _ORIGINAL(payload))

    def test_other_malformed_content_still_fails(self):
        install_message_parser_compat()
        for content in ([{'type': 'text'}],
                        [unsigned(), {'type': 'tool_use', 'id': 'fixture', 'name': 'Read'}],
                        [{'type': 'thinking'}]):
            with self.subTest(content=content), self.assertRaises(MessageParseError):
                message_parser.parse_message(assistant(content))

    def test_non_assistant_messages_are_unchanged(self):
        install_message_parser_compat()
        for payload in (result(), {'type': 'system', 'subtype': 'fixture'},
                        {'type': 'user', 'message': {'content': 'fixture'}}):
            with self.subTest(payload=payload):
                self.assertEqual(message_parser.parse_message(payload), _ORIGINAL(payload))

    def test_client_stream_reaches_text_tool_and_result_after_unsigned_only_message(self):
        install_message_parser_compat()
        payloads = [assistant([unsigned()]), assistant([
            unsigned(), {'type': 'text', 'text': 'reply'},
            {'type': 'tool_use', 'id': 'fixture', 'name': 'Read', 'input': {}},
        ]), result()]

        async def raw_messages():
            for payload in payloads:
                yield payload

        async def receive():
            client = ClaudeSDKClient()
            client._query = SimpleNamespace(receive_messages=raw_messages)
            return [message async for message in client.receive_messages()]

        messages = asyncio.run(receive())
        self.assertEqual(len(messages), 3)
        self.assertEqual(messages[0].content, [])
        self.assertEqual(messages[1].content[0].text, 'reply')
        self.assertEqual(messages[1].content[1].name, 'Read')
        self.assertEqual(messages[2].result, 'finished')

    def test_one_shot_query_alias_is_also_adapted(self):
        install_message_parser_compat()
        self.assertIs(sdk_client.parse_message, message_parser.parse_message)
        parsed = sdk_client.parse_message(assistant([unsigned(), {'type': 'text', 'text': 'reply'}]))
        self.assertEqual(parsed.content[0].text, 'reply')

    def test_install_is_idempotent_across_threads(self):
        with ThreadPoolExecutor(max_workers=4) as pool:
            list(pool.map(lambda _: install_message_parser_compat(), range(12)))
        installed = message_parser.parse_message
        self.assertIs(installed.__wrapped__, _ORIGINAL)
        self.assertIs(sdk_client.parse_message, installed)
        install_message_parser_compat()
        self.assertIs(message_parser.parse_message, installed)

    def test_project_runtime_installs_compatibility(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / 'empty-config'
            source.mkdir()
            options = ClaudeAgentOptions(cwd=str(root / 'project'),
                                         env={'CLAUDE_CONFIG_DIR': str(source)})
            configure_project_runtime(options)
            parsed = message_parser.parse_message(assistant([unsigned(), {'type': 'text', 'text': 'reply'}]))
            self.assertEqual(parsed.content[0].text, 'reply')


if __name__ == '__main__':
    unittest.main()
