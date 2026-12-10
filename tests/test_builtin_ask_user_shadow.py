"""CLI 内置的 AskUserQuestion 必须禁掉，宿主网关里的那一个照常可用（零 Qt、零模型）。

真机事故（2026-12-09，flutter_webrtc）：模型读完 ``mcp__worknode__describe: AskUserQuestion`` 后直接
按 ``AskUserQuestion`` 调用，落到 CLI 内置的同名工具上——headless 下它没有提问界面，只弹一张权限卡
（入参就是要问的 JSON），用户点允许后立刻返回「The user did not answer the questions.」。
"""
import asyncio
import inspect
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from claude_agent_sdk import ClaudeAgentOptions

from core.ai_module.claude import client as claude_client
from core.ai_module.claude.builtin_shadow import ASK_USER_BUILTIN, shadowed_builtins
from core.ai_module.claude.mcp import configure_lazy_servers
from core.ai_module.claude.options_builder import build_base_opts, build_options
from core.ai_module.config import ClaudeConfig
from core.ai_module.constants import DEFAULT_ALLOWED_TOOLS

QUESTION = {'questions': [{'question': '请确认本轮执行范围？', 'header': '执行范围', 'multiSelect': False,
                           'options': [{'label': '确认按上述范围执行', 'description': '分析并保留改动'},
                                       {'label': '只做分析不改代码', 'description': '不修改源码'},
                                       {'label': '其它范围', 'description': '提供你要调整的具体范围。'}]}]}


class FakeBridge:
    def __init__(self):
        self.payloads = []

    async def ask(self, payload, blocking=True):
        self.payloads.append(payload)
        return {'answered': True, 'responses': [{'question': payload['questions'][0]['question'], 'answers': ['其它范围']}]}


def text_of(result):
    return json.loads(result['content'][0]['text'])


class ShadowTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        environment = patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)

    def test_the_builtin_tool_is_disabled_by_default(self):
        self.assertIn(ASK_USER_BUILTIN, DEFAULT_ALLOWED_TOOLS, '默认清单照旧给对话框勾选用')
        opts = build_base_opts(ClaudeConfig())
        self.assertNotIn(ASK_USER_BUILTIN, opts['allowed_tools'], '白名单里的裸名只会放行 CLI 内置工具')
        self.assertIn('Read', opts['allowed_tools'])
        self.assertEqual(opts['disallowed_tools'], [ASK_USER_BUILTIN], 'CLI 据此移除内置工具')
        options = build_options(ClaudeConfig(), None, None)
        self.assertEqual(options.disallowed_tools, [ASK_USER_BUILTIN])
        self.assertNotIn(ASK_USER_BUILTIN, options.allowed_tools)

    def test_a_checked_tool_in_the_project_config_is_disabled_too_and_never_duplicated(self):
        opts = build_base_opts(ClaudeConfig(allowed_tools=['Read', ASK_USER_BUILTIN, 'mcp__worknode__call']))
        self.assertEqual(opts['allowed_tools'], ['Read', 'mcp__worknode__call'])
        self.assertEqual(opts['disallowed_tools'], [ASK_USER_BUILTIN])
        twice = build_base_opts(ClaudeConfig(disallowed_tools=['WebSearch']))     # strict 之外自带一条
        self.assertEqual(twice['disallowed_tools'], ['WebSearch', ASK_USER_BUILTIN])
        strict = build_base_opts(ClaudeConfig(strict=True, disallowed_tools=[ASK_USER_BUILTIN]))
        self.assertEqual(strict['disallowed_tools'], [ASK_USER_BUILTIN, 'WebSearch', 'WebFetch'])

    def test_a_user_who_denied_the_tool_keeps_it_denied(self):
        config = ClaudeConfig(disallowed_tools=[ASK_USER_BUILTIN])
        self.assertEqual(shadowed_builtins(config), (), '配置里已经拒了的不算宿主加的')
        opts = build_base_opts(config)
        self.assertEqual(opts['disallowed_tools'].count(ASK_USER_BUILTIN), 1)


class GatewayTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)
        environment = patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)

    def options(self, config):
        """照 client._run_with_sdk 的顺序：构建 options → 注册提问工具 → configure_lazy_servers。

        提问工具用 host 形态建（和 claude 形态一样是 describe / call 网关，只是工具对象可以直接取到）。
        """
        from core.ai_module.ask_user_tool import build_ask_user_mcp_server
        from core.ai_module.toolkit import tool_backend
        options = build_options(config, None, None)
        with tool_backend('host'):
            server = build_ask_user_mcp_server(None)
        options.mcp_servers = {**(options.mcp_servers or {}), 'worknode': server}
        configure_lazy_servers(options, {}, shadowed_builtins(config))
        return options

    def tools(self, options):
        return {tool.name: tool for tool in options.mcp_servers['worknode']['instance'].tools}

    def test_the_gateway_question_tool_still_reaches_the_user(self):
        bridge = FakeBridge()
        options = self.options(ClaudeConfig())
        self.assertNotIn(ASK_USER_BUILTIN, options.allowed_tools)
        self.assertIn('mcp__worknode__describe', options.allowed_tools)
        self.assertIn('mcp__worknode__call', options.allowed_tools)
        tools = self.tools(options)
        with patch('core.ai_module.ask_user_tool.get_bridge', return_value=bridge):
            defined = text_of(asyncio.run(tools['describe'].handler({'name': ASK_USER_BUILTIN})))
            self.assertEqual(defined['name'], ASK_USER_BUILTIN, '定义照常读得到')
            answer = text_of(asyncio.run(tools['call'].handler({'name': ASK_USER_BUILTIN, 'arguments': QUESTION})))
        self.assertEqual(answer, {'answered': True, 'responses': [{'question': '请确认本轮执行范围？', 'answers': ['其它范围']}]})
        self.assertEqual(len(bridge.payloads), 1)

    def test_calling_without_reading_the_definition_does_not_reach_the_user(self):
        fresh = self.tools(self.options(ClaudeConfig()))
        bridge = FakeBridge()
        with patch('core.ai_module.ask_user_tool.get_bridge', return_value=bridge):
            first = text_of(asyncio.run(fresh['call'].handler({'name': ASK_USER_BUILTIN, 'arguments': QUESTION})))
        self.assertEqual(bridge.payloads, [], '没 describe 过就 call：不执行，把定义带回去')
        self.assertTrue(first.get('error', '').startswith('本次未执行'))
        self.assertEqual(first['name'], ASK_USER_BUILTIN)

    def test_denials_the_user_made_still_block_the_gateway_tool(self):
        configured = text_of(asyncio.run(self.tools(self.options(ClaudeConfig(disallowed_tools=[ASK_USER_BUILTIN])))['describe']
                                         .handler({'name': ASK_USER_BUILTIN})))
        self.assertEqual(configured, '工具不存在或被禁止')
        (self.home / 'settings.json').write_text(json.dumps({'permissions': {'deny': [ASK_USER_BUILTIN]}}), encoding='utf-8')
        from_settings = text_of(asyncio.run(self.tools(self.options(ClaudeConfig()))['describe'].handler({'name': ASK_USER_BUILTIN})))
        self.assertEqual(from_settings, '工具不存在或被禁止')

    def test_other_denials_are_untouched(self):
        options = self.options(ClaudeConfig(disallowed_tools=['Bash(npm:*)', 'WebSearch']))
        self.assertEqual(options.disallowed_tools, ['Bash(npm:*)', 'WebSearch', ASK_USER_BUILTIN], 'CLI 看到的：内置工具被禁')
        self.assertEqual(options.mcp_servers['worknode']['instance']._worknode_lazy_policy['denied'],
                         ['Bash(npm:*)', 'WebSearch'], '网关看到的：配置的拒绝原样保留，宿主加的裸名不在其中')

    def test_both_option_builders_in_the_client_tell_the_gateway_which_name_is_shadowed(self):
        source = inspect.getsource(claude_client.ClaudeAIClient)
        self.assertEqual(source.count('configure_lazy_servers(options, config.mcp_prompts, shadowed_builtins(config))'), 2,
                         '主路径与会话降级重建路径都要带上')

    def test_the_prompt_tells_the_model_how_to_call(self):
        from core.ai_module.ai_config import load_mcp_prompt_defaults
        prompt = load_mcp_prompt_defaults()['worknode']['prompt']
        self.assertIn('mcp__worknode__call', prompt)
        self.assertIn('没有可以直接', prompt)
        from ui import start_work
        self.assertIn('mcp__worknode__call', inspect.getsource(start_work))
        self.assertNotIn('mcp__worknode__AskUserQuestion', inspect.getsource(start_work),
                         '这个名字的工具并不存在（提问工具经 describe / call 网关发布）')


if __name__ == '__main__':
    unittest.main()
