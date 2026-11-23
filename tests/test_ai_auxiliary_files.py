"""Shared auxiliary-file instructions and real child-process temp isolation."""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from claude_agent_sdk import ClaudeAgentOptions

from core.ai_module.auxiliary_files import (
    ai_work_directory,
    ai_work_environment,
    auxiliary_file_policy,
)
from core.ai_module.chatgpt.options import process_environment as codex_environment
from core.ai_module.chatgpt.options import thread_options
from core.ai_module.claude.options_builder import build_system_prompt_config
from core.ai_module.claude.project_runtime import configure_project_runtime
from core.ai_module.execution_policy import with_execution_policy
from core.ai_module.opencode.options import process_environment as opencode_environment
from core.ai_module.prompting import developer_instructions
from core.ai_module.specification import planning_config
from tests.test_ai_providers import FIXTURE, fixture_config


class AuxiliaryFilesTests(unittest.TestCase):
    @unittest.skipUnless(os.name=='nt','Windows path spellings')
    def test_windows_extended_prefixes_do_not_create_false_storage_escapes(self):
        from core.ai_module.path_utils import resolved_path
        original = Path.resolve
        def extended_children(path,*args,**kwargs):
            result = original(path,*args,**kwargs)
            return Path('\\\\?\\'+str(result)) if '.worknode' in path.parts else result
        with tempfile.TemporaryDirectory() as folder,patch.object(Path,'resolve',extended_children):
            result = ai_work_environment(folder)
            self.assertEqual(Path(result['WORKNODE_AI_WORK_DIR']),Path(folder)/'.worknode/ai_work')
        with patch.object(Path,'resolve',return_value=Path('\\\\?\\UNC\\server\\share\\project')):
            self.assertEqual(resolved_path('unused'),Path('\\\\server\\share\\project'))

    def test_all_providers_receive_project_specific_policy_in_both_sdd_phases(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / 'project with spaces'
            root.mkdir()
            config = fixture_config(str(root), system_prompt='base', system_prompt_append='extra')
            original = replace(config)
            for provider in ('claude', 'chatgpt', 'opencode'):
                current = replace(config, provider=provider)
                for phase in (current, planning_config(current)):
                    with self.subTest(provider=provider, planning=phase.specification_planning):
                        if provider == 'claude':
                            text = build_system_prompt_config(phase)['append']
                        elif provider == 'chatgpt':
                            text = thread_options(phase)['developerInstructions']
                        else:
                            text = developer_instructions(phase)
                        self.assertIn(auxiliary_file_policy(root), text)
                        self.assertIn('一次性脚本', text)
                        self.assertIn('正式测试', text)
                        self.assertIn('子代理', text)
                        self.assertIn('无法创建或写入', text)
                        self.assertEqual(with_execution_policy(text, root), text)
            self.assertEqual(config, original)
            self.assertEqual(list(root.iterdir()), [], 'Constructing instructions must not create files')

    def test_child_processes_use_local_temp_without_changing_host_environment(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder) / 'project with spaces'
            source = Path(folder) / 'fake-claude-config'
            source.mkdir()
            config = fixture_config(str(project))
            config.env_vars = [{'key': key, 'value': str(Path(folder) / 'wrong')}
                               for key in ('WORKNODE_AI_WORK_DIR', 'TMP', 'TEMP', 'TMPDIR')]
            options = ClaudeAgentOptions(cwd=str(project), env={
                'CLAUDE_CONFIG_DIR': str(source), 'TMP': str(Path(folder) / 'wrong')})
            original = dict(os.environ)
            sdk_tmp = configure_project_runtime(options)
            self.assertEqual(Path(sdk_tmp), project / '.worknode/tmp')
            expected = project / '.worknode/ai_work'
            for provider, env in (
                ('claude', {**os.environ, **options.env}),
                ('chatgpt', codex_environment(config)),
                ('opencode', opencode_environment(config, {})),
            ):
                with self.subTest(provider=provider):
                    self.assertEqual(env['WORKNODE_AI_WORK_DIR'], str(expected))
                    for key in ('TMP', 'TEMP', 'TMPDIR'):
                        self.assertEqual(env[key], str(expected / 'tmp'))
                    probe = subprocess.run([sys.executable, '-c',
                        ('import json,tempfile; from pathlib import Path; '
                        'f=tempfile.NamedTemporaryFile(delete=False); '
                        'p=Path(f.name); f.close(); print(json.dumps(str(p))); p.unlink()')],
                        env=env, cwd=project, capture_output=True, text=True, check=True)
                    self.assertEqual(Path(json.loads(probe.stdout)).parent, expected / 'tmp')
            self.assertEqual((expected / '.gitignore').read_text(), '*\n')
            self.assertEqual(dict(os.environ), original)
            self.assertFalse((Path(folder) / 'wrong').exists())

    def test_concurrent_projects_and_runs_keep_distinct_roots_and_existing_ignore(self):
        with tempfile.TemporaryDirectory() as folder:
            projects = [Path(folder) / name for name in ('one', 'two')]
            with ThreadPoolExecutor(max_workers=4) as executor:
                results = list(executor.map(ai_work_environment, projects * 8))
            for index, result in enumerate(results):
                self.assertEqual(Path(result['WORKNODE_AI_WORK_DIR']),
                                 projects[index % 2] / '.worknode/ai_work')
            ignore = ai_work_directory(projects[0]) / '.gitignore'
            ignore.write_text('custom existing rules\n')
            ai_work_environment(projects[0])
            self.assertEqual(ignore.read_text(), 'custom existing rules\n')
            self.assertNotEqual(results[0], results[1])

    def test_storage_failure_does_not_fall_back_or_touch_unrelated_files(self):
        with tempfile.TemporaryDirectory() as folder:
            project = Path(folder)
            (project / '.worknode').mkdir()
            (project / '.worknode/ai_work').write_text('existing user file')
            (project / 'backup.bak').write_text('keep')
            with self.assertRaises(OSError):
                ai_work_environment(project)
            self.assertEqual((project / '.worknode/ai_work').read_text(), 'existing user file')
            self.assertEqual((project / 'backup.bak').read_text(), 'keep')
            self.assertEqual(sorted(p.name for p in project.iterdir()), ['.worknode', 'backup.bak'])

    def test_linked_storage_must_stay_within_project(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            project, outside = root / 'project', root / 'outside'
            (project / '.worknode').mkdir(parents=True)
            outside.mkdir()
            link = project / '.worknode/ai_work'
            try:
                link.symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest('Creating directory symlinks is unavailable')
            with self.assertRaises(ValueError):
                ai_work_environment(project)
            self.assertEqual(list(outside.iterdir()), [])
            link.unlink()
            link.mkdir()
            (link / 'tmp').symlink_to(outside, target_is_directory=True)
            with self.assertRaises(ValueError):
                ai_work_environment(project)
            self.assertEqual(list(outside.iterdir()), [])

    def test_real_codex_fixture_receives_policy_for_start_resume_fork(self):
        from core.ai_module import remove_client, run_ai

        for overrides, method in (({}, 'thread/start'),
                                  ({'resume': True, 'session_id': 'prior'}, 'thread/resume'),
                                  ({'fork_session': True, 'session_id': 'prior'}, 'thread/fork')):
            with self.subTest(method=method), tempfile.TemporaryDirectory() as folder:
                done, errors = threading.Event(), []
                config = fixture_config(folder, **overrides)
                with patch('core.ai_module.chatgpt.client.codex_command',
                           return_value=[sys.executable, '-X', 'utf8', str(FIXTURE)]):
                    try:
                        run_ai('offline only', config, client_key=folder,
                               on_error=errors.append, on_finished=lambda _, finished=done: finished.set())
                        self.assertTrue(done.wait(8), errors)
                    finally:
                        remove_client(folder)
                self.assertEqual(errors, [''])
                messages = [json.loads(line) for line in
                            (Path(folder) / 'rpc.jsonl').read_text(encoding='utf-8').splitlines()]
                request = next(row for row in messages if row.get('method') == method)
                self.assertIn(auxiliary_file_policy(folder), request['params']['developerInstructions'])

    def test_parallel_async_prompt_contexts_do_not_leak_between_projects(self):
        with tempfile.TemporaryDirectory() as folder:
            projects = [Path(folder) / name for name in ('one', 'two')]
            for project in projects:
                project.mkdir()

            async def build(project):
                config = fixture_config(str(project))
                await asyncio.sleep(0)
                return developer_instructions(config)

            async def check():
                return await asyncio.gather(*(build(project) for project in projects))

            texts = asyncio.run(check())
            for index, text in enumerate(texts):
                self.assertIn(auxiliary_file_policy(projects[index]), text)
                self.assertNotIn(auxiliary_file_policy(projects[1 - index]), text)

    def test_tool_free_handoff_summary_uses_the_same_storage_and_instructions(self):
        from claude_agent_sdk import ResultMessage

        from core.ai_module.claude.session_handoff import (
            _generate_handoff_summary_async,
        )

        with tempfile.TemporaryDirectory() as folder:
            config = fixture_config(folder)
            requests = []

            async def query(*, prompt, options):
                requests.append(options)
                yield ResultMessage(subtype='success', duration_ms=0, duration_api_ms=0,
                    is_error=False, num_turns=1, session_id='summary', result='verified summary')

            history = ([{'type': 'user', 'uuid': 'u', 'message': {'content': 'current goal'}}],
                       Path(folder) / 'history.jsonl', False)
            with patch('core.ai_module.claude.session_handoff.read_active_session', return_value=history), \
                    patch('core.ai_module.ai_config.load_config', return_value=config), \
                    patch('claude_agent_sdk.query', query):
                result = asyncio.run(_generate_handoff_summary_async(folder, 'prior'))
            self.assertIn('verified summary', result)
            self.assertEqual(len(requests), 1)
            options = requests[0]
            self.assertIn(auxiliary_file_policy(folder), options.system_prompt)
            self.assertEqual(options.env['WORKNODE_AI_WORK_DIR'], str(ai_work_directory(folder)))
            self.assertEqual(Path(options.env['TMP']), ai_work_directory(folder) / 'tmp')
            self.assertEqual(options.tools, [])


if __name__ == '__main__':
    unittest.main()
