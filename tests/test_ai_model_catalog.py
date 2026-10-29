"""Model discovery is read-only, paginated and independent of active AI runs."""
import asyncio
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, Mock, patch

from core.ai_module.config import AIConfig
from core.ai_module.model_catalog import list_model_choices
from tests.test_ai_providers import FIXTURE, fixture_config


class ModelCatalogTests(unittest.TestCase):
    def test_codex_uses_actual_model_identifiers_and_all_visible_pages_without_a_turn(self):
        import json
        with tempfile.TemporaryDirectory() as folder:
            config = fixture_config(folder)
            with patch('core.ai_module.chatgpt.models.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                models = list_model_choices(config)
            self.assertEqual([model.id for model in models], ['codex-one', 'codex-two'])
            self.assertTrue(models[0].is_default)
            trace = [json.loads(row) for row in (Path(folder) / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
            methods = [item.get('method') for item in trace]
            self.assertEqual(methods.count('model/list'), 2)
            self.assertNotIn('thread/start', methods)
            self.assertNotIn('turn/start', methods)

    def test_codex_rejects_catalog_errors_and_repeated_cursors(self):
        for mode in ('models-fail', 'models-repeat-cursor'):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as folder:
                with patch('core.ai_module.chatgpt.models.codex_command', return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                    with self.assertRaises(RuntimeError):
                        list_model_choices(fixture_config(folder, mode))

    def test_claude_initializes_without_tools_mcp_or_inference(self):
        client = Mock()
        client.get_server_info = AsyncMock(return_value={'models': [
            {'value': 'sonnet', 'displayName': 'Gateway Sonnet', 'description': 'Available alias'},
            {'value': 'sonnet', 'displayName': 'Duplicate'}]})
        manager = Mock(__aenter__=AsyncMock(return_value=client), __aexit__=AsyncMock(return_value=False))
        with patch('core.ai_module.claude.models.ClaudeSDKClient', return_value=manager) as factory, \
             patch('core.ai_module.claude.models.apply_auth_env'), patch('core.ai_module.claude.models.apply_ai_env'):
            models = list_model_choices(AIConfig(provider='claude'))
        self.assertEqual([m.id for m in models], ['sonnet'])
        options = factory.call_args.kwargs['options']
        self.assertEqual(options.tools, [])
        self.assertEqual(options.mcp_servers, {})
        self.assertEqual(options.setting_sources, [])
        client.query.assert_not_called()

    def test_catalog_error_does_not_expose_project_keys(self):
        async def fail(config):
            raise ValueError('request rejected: offline-secret-key')
        config = AIConfig(provider='chatgpt', env_vars=[{'key': 'OPENAI_API_KEY', 'value': 'offline-secret-key'}])
        with patch('core.ai_module.chatgpt.models.list_models', fail):
            with self.assertRaisesRegex(RuntimeError, '已隐藏') as error:
                list_model_choices(config)
        self.assertNotIn('offline-secret-key', str(error.exception))

    def test_sdk_catalog_cancellation_becomes_a_recoverable_ui_error(self):
        async def cancelled(config):
            raise asyncio.CancelledError()
        with patch('core.ai_module.chatgpt.models.list_models', cancelled):
            with self.assertRaisesRegex(RuntimeError, '已取消'):
                list_model_choices(AIConfig(provider='chatgpt'))


if __name__ == '__main__':
    unittest.main()
