"""Context handoff, streamed metrics, lazy dispatch and real WSL ELF diagnostics."""
import asyncio
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.config import ClaudeConfig
from core.ai_module.context_preflight import prepare_context
from core.ai_module.mcp.code_analysis.native import NativeDiagnostics, build_native_tools
from core.ai_module.run_metrics import RunMetrics
from claude_agent_sdk import AssistantMessage, ToolUseBlock


class PreflightTests(unittest.IsolatedAsyncioTestCase):
    async def test_default_keeps_81180_token_session(self):
        from core.ai_module.ai_config import AIProjectConfig
        from core.context_mirror.snapshot import AIContextSnapshot
        config = ClaudeConfig(cwd='project', session_id='source', resume=True)
        self.assertEqual(config.auto_handoff_tokens, 600000)
        self.assertEqual(AIProjectConfig().auto_handoff_tokens, 600000)
        with patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens': 81180, 'tokens': 80000}), patch('core.ai_module.context_preflight.generate_handoff_summary_async', AsyncMock()) as summary:
            fresh, prompt = await prepare_context(config, 'continue', lambda *_: None)
        self.assertIs(fresh, config)
        self.assertEqual(prompt, 'continue')
        summary.assert_not_awaited()
        snapshot = AIContextSnapshot(resume=True, session_id='source', session_estimated_tokens=81180)
        self.assertNotIn('sess:auto_handoff', [r['key'] for r in snapshot.context_breakdown()])

    async def test_auto_summary_usage_is_reported(self):
        from core.ai_module.session_handoff import generate_handoff_summary_async
        from claude_agent_sdk import ResultMessage
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / '.worknode/sessions/p/source.jsonl'
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'uuid': 'u', 'type': 'user', 'message': {'content': 'old goal'}}))
            async def fake_query(prompt, options):
                self.assertIn('new crash goal', prompt)
                self.assertEqual(options.tools, [])
                yield ResultMessage(subtype='success', duration_ms=1, duration_api_ms=1,
                                    is_error=False, num_turns=1, session_id='summary', result='new goal, verification pending',
                                    usage={'input_tokens': 100, 'output_tokens': 20})
            usage = []
            with patch('claude_agent_sdk.query', fake_query):
                await generate_handoff_summary_async(directory, 'source', 'new crash goal', usage.append)
            self.assertEqual(usage[0]['phase'], 'auto_handoff')
            self.assertEqual(usage[0]['input_tokens'], 100)

    async def test_new_context_preserves_source_and_current_goal(self):
        with tempfile.TemporaryDirectory() as directory:
            config = ClaudeConfig(cwd=directory, session_id='source', resume=True)
            summary = AsyncMock(return_value='目标：修复 crash；约束：保持兼容；验证未完成')
            with patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens': 600000, 'tokens': 590000}), patch('core.ai_module.context_preflight.generate_handoff_summary_async', summary):
                fresh, prompt = await prepare_context(config, '分析 crash.txt', lambda *_: None)
            self.assertTrue(config.resume)
            self.assertEqual(config.session_id, 'source')
            self.assertFalse(fresh.resume)
            self.assertIsNone(fresh.session_id)
            self.assertIn('验证未完成', prompt)
            self.assertTrue(prompt.endswith('分析 crash.txt'))
            self.assertEqual(summary.await_args.args, (directory, 'source', '分析 crash.txt'))
            self.assertIsNone(summary.await_args.kwargs['on_usage'])
            self.assertEqual(len(list(Path(directory).glob('.worknode/handoffs/auto-*.md'))), 1)

    async def test_failure_does_not_mutate_source(self):
        config = ClaudeConfig(cwd='project', session_id='source', resume=True, auto_handoff_tokens=60000)
        with patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens': 100000, 'tokens': 10}), patch('core.ai_module.context_preflight.generate_handoff_summary_async', AsyncMock(side_effect=ValueError('failed'))):
            output = []
            fresh, prompt = await prepare_context(config, 'goal', lambda text, _: output.append(text))
            self.assertIs(fresh, config)
            self.assertEqual(prompt, 'goal')
            self.assertIn('继续执行当前请求', output[-1])
        self.assertEqual(config.session_id, 'source')
        self.assertTrue(config.resume)

    async def test_disabled_fork_and_short_history(self):
        with patch('core.ai_module.context_preflight.generate_handoff_summary_async', AsyncMock()) as summary, patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens': 100, 'tokens': 100}):
            for overrides in ({'auto_handoff_tokens': 0}, {'fork_session': True}, {}, {'compact': True}):
                config = ClaudeConfig(cwd='project', resume=True, session_id='source', **overrides)
                result, prompt = await prepare_context(config, 'goal', lambda *_: None)
                self.assertIs(result, config)
                self.assertEqual(prompt, 'goal')
            summary.assert_not_awaited()


class MetricsTests(unittest.TestCase):
    def test_next_context_budget_excludes_old_history(self):
        from core.context_mirror.snapshot import AIContextSnapshot
        snapshot = AIContextSnapshot(resume=True, session_id='source', session_estimated_tokens=100000,
                                     session_estimate_details={'last_request_tokens': 105193},
                                     config={'auto_handoff_tokens': 60000})
        rows = snapshot.context_breakdown()
        self.assertFalse(next(r for r in rows if r['key'] == 'sess:full')['included'])
        self.assertEqual(next(r for r in rows if r['key'] == 'sess:auto_handoff')['range_max'], 6000)
        snapshot.fork_session = True
        self.assertNotIn('sess:auto_handoff', [r['key'] for r in snapshot.context_breakdown()])

    def test_stream_fragments_are_not_requests(self):
        metrics = RunMetrics()
        first = AssistantMessage(model='test', message_id='one', content=[ToolUseBlock(id='t1', name='Read', input={})], usage={'input_tokens': 100, 'cache_read_input_tokens': 900})
        metrics.observe(first)
        metrics.observe(first)
        metrics.observe(AssistantMessage(model='test', message_id='two', content=[], usage={'input_tokens': 1200}))
        self.assertEqual(metrics.summary(), {'model_requests': 2, 'tool_calls': 1, 'first_request_tokens': 1000, 'last_request_tokens': 1200})
        metrics.observe(AssistantMessage(model='test', content=[]))
        self.assertNotIn('model_requests', metrics.summary())


class NativeTests(unittest.TestCase):
    def test_lazy_native_mcp_contract(self):
        from core.ai_module.mcp.code_analysis.server import build_code_analysis_server
        from mcp.types import CallToolRequest, CallToolRequestParams, ListToolsRequest
        with tempfile.TemporaryDirectory() as directory:
            Path(directory, 'crash.txt').write_text('#00 pc 000012ab /app/a.so(744da0b813d8bc53)')
            server = build_code_analysis_server(directory)['instance']
            async def verify():
                listed = await server.request_handlers[ListToolsRequest](ListToolsRequest(method='tools/list'))
                self.assertEqual([tool.name for tool in listed.root.tools], ['describe', 'call'])
                request = CallToolRequest(method='tools/call', params=CallToolRequestParams(
                    name='call', arguments={'name': 'native_crash_log', 'arguments': {'path': 'crash.txt'}}))
                first = (await server.request_handlers[CallToolRequest](request)).root
                self.assertTrue(first.isError)
                self.assertIn('inputSchema', first.content[0].text)
                second = (await server.request_handlers[CallToolRequest](request)).root
                self.assertFalse(second.isError)
                data = json.loads(second.content[0].text)
                self.assertEqual(data['frames'][0]['binary'], '/app/a.so')
                self.assertEqual(data['frames'][0]['build_id'], '744da0b813d8bc53')
            asyncio.run(verify())

    def test_path_boundaries_and_log_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            service = NativeDiagnostics(directory)
            with self.assertRaises(ValueError):
                service.local_file('../outside.so')
            path = Path(directory) / 'crash.txt'
            path.write_text('Reason: SIGSEGV\n' + '\n'.join(f'#{i:02} pc 0000abcd /app/libtest.so' for i in range(90)), encoding='utf-8')
            result = service.crash_log({'path': 'crash.txt'})
            self.assertEqual(len(result['frames']), 64)
            self.assertTrue(result['truncated'])

    def test_mismatch_blocks_symbolization_and_batch_bounds(self):
        with tempfile.TemporaryDirectory() as directory:
            service = NativeDiagnostics(directory)
            with patch.object(service, 'command', return_value={'text': 'Build ID: aaaaaaaa', 'exit_code': 0}) as command:
                result = service.query('native_symbolize', {'binary': 'x.so', 'expected_build_id': 'bbbbbbbb', 'addresses': ['0x12']})
                self.assertIn('error', result)
                self.assertEqual(command.call_count, 1)
            with patch.object(service, 'inspect', return_value={}):
                with self.assertRaises(ValueError):
                    service.query('native_disassemble', {'binary': 'x.so', 'ranges': [{'start': '0x1', 'end': '0xfffff'}]})

    def test_wsl_argv_preserves_special_characters(self):
        with tempfile.TemporaryDirectory() as directory:
            service = NativeDiagnostics(directory)
            service.profile_path.parent.mkdir(parents=True)
            service.profile_path.write_text(json.dumps({'backend': 'wsl', 'distro': 'Ubuntu Test', 'tools': {'readelf': '/opt/LLVM tools/bin/llvm-readelf'}}))
            binary = '/mnt/e/project with spaces/a $x & b.so'
            with patch.object(service, 'execute', return_value={'exit_code': 0, 'text': ''}) as execute:
                service.command('readelf', binary, ['-h'])
            self.assertEqual(execute.call_args.args[0], ['wsl.exe', '--cd', '/', '-d', 'Ubuntu Test', '--exec', '/opt/LLVM tools/bin/llvm-readelf', '-h', binary])

    @unittest.skipUnless(os.environ.get('WB_WSL_TEST') == '1', 'set WB_WSL_TEST=1 for actual WSL/gcc integration')
    def test_real_wsl_debug_and_stripped_elf(self):
        with tempfile.TemporaryDirectory(prefix='wb native & ') as directory:
            root = Path(directory)
            source = root / 'crash sample.c'
            source.write_text('int crash_target(int x) { return x + 42; }\nint main(void) { return crash_target(0); }\n')
            def wsl_path(path):
                return '/mnt/' + path.drive[0].lower() + path.as_posix()[2:]
            binary = root / 'sample $test &.elf'
            built = subprocess.run(['wsl.exe', '--exec', '/usr/bin/gcc', '-g', '-fno-pie', '-no-pie', '-Wl,--build-id', wsl_path(source), '-o', wsl_path(binary)], capture_output=True, timeout=30)
            self.assertEqual(built.returncode, 0, built.stderr)
            service = NativeDiagnostics(root)
            profile = service.toolchain({'backend': 'wsl'})
            self.assertEqual(profile['missing'], [])
            inspected = service.inspect({'binary': wsl_path(binary)})
            self.assertTrue(inspected['has_debug_info'], inspected)
            self.assertTrue(inspected['has_symtab'])
            self.assertTrue(inspected['build_id'])
            nm = subprocess.run(['wsl.exe', '--exec', '/usr/bin/nm', wsl_path(binary)], capture_output=True, timeout=15)
            address = re.search(rb'([0-9a-f]+) T crash_target', nm.stdout).group(1).decode()
            args = {'binary': wsl_path(binary), 'expected_build_id': inspected['build_id']}
            symbols = service.query('native_symbolize', {**args, 'addresses': ['0x' + address]})
            self.assertFalse(symbols.get('error'), symbols)
            self.assertIn('crash sample.c:1', symbols['symbolization']['text'])
            self.assertIn('crash_target', symbols['symbolization']['text'])
            result = service.query('native_disassemble', {**args, 'ranges': [{'start': '0x' + address, 'end': hex(int(address, 16) + 32)}]})
            self.assertFalse(result.get('error'), result)
            self.assertIn('crash_target', result['regions'][0]['text'])
            stripped = root / 'stripped.elf'
            shutil.copyfile(binary, stripped)
            subprocess.run(['wsl.exe', '--exec', '/usr/bin/strip', '--strip-all', wsl_path(stripped)], check=True, capture_output=True, timeout=15)
            result = service.inspect({'binary': wsl_path(stripped), 'expected_build_id': inspected['build_id']})
            self.assertTrue(result['build_id_matches'])
            self.assertFalse(result['has_debug_info'])
            self.assertFalse(result['has_symtab'])


if __name__ == '__main__':
    unittest.main()
