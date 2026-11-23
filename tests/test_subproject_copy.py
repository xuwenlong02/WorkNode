"""Deep task copies keep complete history and independent workflow/session identities."""
import asyncio
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from uuid import uuid4

from core.ai_module import flow_run_store as flows
from core.ai_module.ai_config import AIProjectConfig, load_config, save_config
from core.ai_module.claude.session_store import build_session_store, project_key_for_directory
from core.ai_module.session_providers import record_session_provider, session_provider
from core.analysis_owner import owner_key
from core.project.subproject import create_subproject


CHART = '```flowchart {name: 发布}\ngraph LR\n[] A: 检查\n[] B: 发布\nA --> B\n```'
DOCUMENT = ('# 任务甲\n任务正文\n```flowref {name: 发布}\n```\n'
    '```flow_status {name: 发布}\n- [🤖] A\n- [!] B\n```\n'
    '## 子任务\n```flowref {name: 发布}\n```\n'
    '# 任务乙\n不要复制的任务\n' + CHART + '\n')


class SubprojectCopyTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='worknode-deep-copy-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.parent, self.child = self.root / 'parent', self.root / 'child'
        self.parent.mkdir(); self.child.mkdir()
        save_config(str(self.parent), AIProjectConfig())
        (self.parent / '.worknode/schedule.md').write_text(DOCUMENT, encoding='utf-8')
        initializer = patch('core.project.project_manager._init_claude_session')
        initializer.start(); self.addCleanup(initializer.stop)

    def session(self, directory=None):
        directory = directory or self.parent
        sid, user, assistant = str(uuid4()), str(uuid4()), str(uuid4())
        entries = [dict(type='user', uuid=user, sessionId=sid, parentUuid=None, cwd=str(directory),
            message=dict(role='user', content=[dict(type='text', text='原始用户要求，不得丢失')]),
            timestamp='2026-10-29T00:00:00Z'),
            dict(type='assistant', uuid=assistant, parentUuid=user, sessionId=sid, cwd=str(directory),
                 message=dict(role='assistant', content=[dict(type='text', text='已执行的检查结论'),
                    dict(type='tool_use', id='call-evidence', name='Read', input={'file_path': 'source.txt'})]),
                 timestamp='2026-10-29T00:01:00Z')]
        key = dict(project_key=project_key_for_directory(str(directory)), session_id=sid)
        store = build_session_store(str(directory))
        asyncio.run(store.append(key, entries))
        transcript = Path(store._path_for_key(key))
        agent = transcript.with_suffix('') / 'subagents/agent-one.jsonl'
        agent.parent.mkdir(parents=True)
        agent.write_text(json.dumps(dict(type='assistant', uuid=str(uuid4()), sessionId=sid,
            message={'content': '子代理完整证据'}), ensure_ascii=False) + '\n', encoding='utf-8')
        record_session_provider(str(directory), sid, 'claude')
        for folder in ('results', 'ai_out'):
            output = directory / '.worknode' / folder / (sid + '.md')
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(folder + ' 完整记录', encoding='utf-8')
        return sid, transcript

    def seed_flow(self, sid, *, site='任务甲'):
        from core.md_plugins.flowchart_ai import flow_fence_fingerprint
        fingerprint = flow_fence_fingerprint(DOCUMENT, '发布')
        flows.ensure_run_state(str(self.parent), '发布', '', fingerprint, site, session_title=site)
        flows.save_session_id(str(self.parent), '发布', '', sid, site)
        flows.save_node_conclusion(str(self.parent), '发布', '', 'A', '原节点结论', site)
        return Path(flows.run_folder(str(self.parent), '发布', '', site))

    def test_actual_sdk_fork_copies_history_tools_outputs_and_remaps_removed_heading(self):
        sid, transcript = self.session()
        self.seed_flow(sid)
        other_id, _ = self.session()
        self.seed_flow(other_id, site='任务乙')
        sub_id, _ = self.session()
        self.seed_flow(sub_id, site='子任务')
        owner = owner_key('flow', '发布', '', '任务甲')
        identity = sha256(owner.encode()).hexdigest()
        analysis = self.parent / '.worknode/source-analysis'
        analysis.mkdir()
        (analysis / 'index.json').write_text(json.dumps({owner: identity}), encoding='utf-8')
        (analysis / (identity + '.md')).write_text('📡 会话已建立: ' + sid + '\n完整分析', encoding='utf-8')
        before = {p.relative_to(self.parent): p.read_bytes() for p in (self.parent / '.worknode').rglob('*') if p.is_file()}
        project = create_subproject(self.parent, self.child, DOCUMENT, (0,))
        copied_id = flows.read_session_id(str(self.child), '发布', '', '1. 了解项目')
        self.assertTrue(copied_id)
        self.assertNotEqual(copied_id, sid)
        self.assertEqual(session_provider(str(self.child), copied_id), 'claude')
        copied_store = build_session_store(str(self.child))
        key = dict(project_key=project_key_for_directory(str(self.child)), session_id=copied_id)
        rows = asyncio.run(copied_store.load(key))
        self.assertIn('原始用户要求，不得丢失', json.dumps(rows, ensure_ascii=False))
        self.assertIn('call-evidence', json.dumps(rows))
        self.assertTrue(all(row.get('sessionId') == copied_id for row in rows if 'sessionId' in row))
        self.assertTrue(all(row['cwd'] == str(self.child) for row in rows if 'cwd' in row))
        self.assertTrue(set(row.get('uuid') for row in rows).isdisjoint(
            row.get('uuid') for row in map(json.loads, transcript.read_text(encoding='utf-8').splitlines())))
        copied_path = Path(copied_store._path_for_key(key))
        self.assertIn('子代理完整证据', (copied_path.with_suffix('') / 'subagents/agent-one.jsonl').read_text(encoding='utf-8'))
        for kind in ('results', 'ai_out'):
            self.assertEqual((self.child / '.worknode' / kind / (copied_id + '.md')).read_text(encoding='utf-8'), kind + ' 完整记录')
        self.assertEqual(flows.read_node_conclusion(str(self.child), '发布', '', 'A', '1. 了解项目'), '原节点结论')
        self.assertNotEqual(flows.read_session_id(str(self.child), '发布', '', '子任务'), sub_id)
        self.assertFalse(Path(flows.run_folder(str(self.child), '发布', '', '任务乙')).exists())
        self.assertNotIn(other_id, (self.child / '.worknode/sessions/.providers.json').read_text(encoding='utf-8'))
        child_owner = owner_key('flow', '发布', '', '1. 了解项目')
        copied_index = json.loads((self.child / '.worknode/source-analysis/index.json').read_text(encoding='utf-8'))
        self.assertIn('完整分析', (self.child / '.worknode/source-analysis' / (copied_index[child_owner] + '.md')).read_text(encoding='utf-8'))
        self.assertIn(CHART, load_config(str(self.child)).predefined_tasks)
        from core.project.predefined_tasks import project_definition_document
        from core.md_plugins.flowchart_ai import flow_fence_fingerprint
        self.assertEqual(flow_fence_fingerprint(project_definition_document(
            Path(project.schedule_path).read_text(encoding='utf-8'), str(self.child)), '发布'),
            flow_fence_fingerprint(DOCUMENT, '发布'))
        self.assertNotIn('不要复制的任务', Path(project.schedule_path).read_text(encoding='utf-8'))
        self.assertEqual(flows.read_session_id(str(self.parent), '发布', '', '任务甲'), sid)
        # Only the explicit child link is written to the source project.
        self.assertEqual({p: (self.parent / p).read_bytes() for p in before}, before)
        flows.save_node_conclusion(str(self.child), '发布', '', 'A', '子项目修改', '1. 了解项目')
        copied_path.unlink()
        self.assertEqual(flows.read_node_conclusion(str(self.parent), '发布', '', 'A', '任务甲'), '原节点结论')
        self.assertTrue(transcript.is_file())

    def test_incomplete_session_copy_fails_without_publishing_a_task_plan_or_link(self):
        self.seed_flow(str(uuid4()))  # A real pointer with missing history is not a deep copy.
        with self.assertRaisesRegex(ValueError, '完整历史'):
            create_subproject(self.parent, self.child, DOCUMENT, (0,))
        self.assertFalse((self.child / '.worknode/schedule.md').exists())
        self.assertFalse((self.parent / '.worknode/subprojects.json').exists())

    def test_current_main_conversation_is_deep_copied_and_creation_never_runs_ai_initialization(self):
        from core.ai_module.main_sessions import main_session
        sid, transcript = self.session()
        (self.parent / '.worknode/session_id.txt').write_text(sid, encoding='utf-8')
        with patch('core.project.project_manager._init_claude_session') as initialize:
            project = create_subproject(self.parent, self.child, '# 当前任务\n任务正文\n', (0,))
        initialize.assert_not_called()
        self.assertNotEqual(project.session_id, sid)
        self.assertEqual(main_session(str(self.child), '', 'claude'), project.session_id)
        self.assertEqual((self.parent / '.worknode/session_id.txt').read_text(encoding='utf-8'), sid)
        self.assertTrue(transcript.is_file())

    def test_codex_paginated_main_session_forks_by_id_from_staging_into_final_workspace(self):
        from core.ai_module.local_transcripts import append_message, messages
        trace = self.root / 'codex-copy.jsonl'
        sid = str(uuid4())
        save_config(str(self.parent), AIProjectConfig(service_profiles={'chatgpt': {'env_vars': [
            {'key': 'WORKNODE_CODEX_FIXTURE_TRACE', 'value': str(trace)},
            {'key': 'WORKNODE_CODEX_FIXTURE_MODE', 'value': 'paginated'},
            {'key': 'WORKNODE_CODEX_FIXTURE_SOURCE_CWD', 'value': str(self.parent)}]}}))
        record_session_provider(str(self.parent), sid, 'chatgpt')
        (self.parent / '.worknode/session_id.txt').write_text(sid, encoding='utf-8')
        append_message(str(self.parent), sid, 'user', '父项目原始要求', 'chatgpt')
        fixture = Path(__file__).parent / 'fixtures/codex_app_server.py'
        with patch('core.ai_module.chatgpt.executable.codex_command',
                   return_value=[sys.executable, '-X', 'utf8', str(fixture.resolve())]):
            project = create_subproject(self.parent, self.child, '# 当前任务\n任务正文\n', (0,))
        copied_id = project.session_id
        self.assertNotEqual(copied_id, sid)
        self.assertEqual(session_provider(str(self.child), copied_id), 'chatgpt')
        self.assertEqual(messages(str(self.child), copied_id, 'chatgpt')[0].message['content'][0]['text'], '父项目原始要求')
        self.assertEqual((self.parent / '.worknode/session_id.txt').read_text(encoding='utf-8'), sid)
        self.assertTrue((self.child / '.worknode/session_copies' / sid / 'rollout.jsonl').is_file())
        self.assertFalse(list((self.child / '.worknode').glob('.subproject-*')))
        requests = [json.loads(line) for line in trace.read_text(encoding='utf-8').splitlines()]
        fork = next(row['params'] for row in requests if row.get('method') == 'thread/fork')
        self.assertEqual(fork['threadId'], sid)
        self.assertEqual(fork['cwd'], str(self.child))
        self.assertTrue(fork['excludeTurns'])
        self.assertNotIn('path', fork)
        self.assertNotIn('turn/start', [row.get('method') for row in requests])

    def test_existing_unrelated_target_sessions_are_preserved_when_provider_index_is_merged(self):
        from core.ai_module.local_transcripts import append_message, messages
        sid, _ = self.session()
        self.seed_flow(sid)
        record_session_provider(str(self.child), 'ses_existing', 'opencode')
        append_message(str(self.child), 'ses_existing', 'user', '目标目录原有记录', 'opencode')
        create_subproject(self.parent, self.child, DOCUMENT, (0,))
        self.assertEqual(session_provider(str(self.child), 'ses_existing'), 'opencode')
        self.assertEqual(messages(str(self.child), 'ses_existing', 'opencode')[0].message['content'][0]['text'], '目标目录原有记录')
        copied_id = flows.read_session_id(str(self.child), '发布', '', '1. 了解项目')
        self.assertEqual(session_provider(str(self.child), copied_id), 'claude')

    def test_loop_reference_and_external_graph_definition_remain_resolvable_with_the_same_plan(self):
        from core.md_plugins.loop import find_loops, execution_plan
        from core.md_plugins.loop_state import plan_fingerprint, history_paths
        from core.project.predefined_tasks import project_definition_document
        template = ('````loop {name: 批量发布}\n## 容器\n- repo\n## 提示词\n检查\n## 执行\n'
                    '```flowref {name: 发布}\n```\n````')
        document = ('# 当前任务\n```loopref {name: 批量发布, id: unique}\n```\n'
                    '# 模板库\n' + template + '\n' + CHART)
        spec = find_loops(document)[0]
        plan = execution_plan(spec, document)
        folder = self.parent / '.worknode/loop_runs' / spec.key
        folder.mkdir(parents=True)
        (folder / 'checkpoint.json').write_text(json.dumps(dict(version=2,
            fingerprint=plan_fingerprint(spec, plan), definition=spec.definition, plan=plan, active=False,
            rows=[dict(item='repo', index=1, step=0, results=[], status='pending', session_id='', cwd=str(self.parent))])), encoding='utf-8')
        project = create_subproject(self.parent, self.child, document, (0,))
        child_text = Path(project.schedule_path).read_text(encoding='utf-8')
        lookup = project_definition_document(child_text, str(self.child))
        child_spec = find_loops(child_text, lookup)[0]
        self.assertEqual(child_spec.key, spec.key)
        self.assertEqual(execution_plan(child_spec, lookup), plan)
        self.assertEqual(history_paths(self.child, child_spec)[0].name, 'checkpoint.json')

    def test_task_bound_flow_keeps_task_key_and_embedded_definition_is_not_duplicated(self):
        from core.project.predefined_tasks import project_definition_document
        from core.md_plugins.flowchart_ai import count_flowchart_name
        document = ('# 当前任务\n````tasklist\n- [▶] 任务卡\n@FLOW 发布\n'
                    '```flow_status {name: 发布, task: 任务卡}\n- [🤖] A\n- [!] B\n```\n````\n' + CHART)
        sid, _ = self.session()
        flows.ensure_run_state(str(self.parent), '发布', '任务卡', 'structure')
        flows.save_session_id(str(self.parent), '发布', '任务卡', sid)
        project = create_subproject(self.parent, self.child, document, (0,))
        self.assertNotEqual(flows.read_session_id(str(self.child), '发布', '任务卡'), sid)
        text = Path(project.schedule_path).read_text(encoding='utf-8')
        self.assertEqual(count_flowchart_name(project_definition_document(text, str(self.child)), '发布'), 1)

    def test_running_loop_copies_checkpoint_and_forks_session_without_starting_next_step(self):
        from core.md_plugins.loop import find_loops, execution_plan
        from core.md_plugins.loop_state import plan_fingerprint, history_paths, restore_rows
        loop = ('````loop {name: 循环}\n## 容器\n- repo\n## 提示词\n检查\n## 执行\n'
                '### A\n检查\n### B\n报告\n````\n')
        document = '# 当前任务\n' + loop + '# 不复制\nOther\n'
        spec = find_loops(document)[0]
        plan = execution_plan(spec, document)
        sid, transcript = self.session()
        folder = self.parent / '.worknode/loop_runs' / spec.key
        folder.mkdir(parents=True)
        original = folder / 'checkpoint.json'
        data = dict(version=2, fingerprint=plan_fingerprint(spec, plan), definition=spec.definition,
            plan=plan, active=True, rows=[dict(item='repo', index=1, step=0, results=[], status='running',
                session_id=sid, cwd=str(self.parent), in_flight=True, run_id='live-parent', generation=5)])
        original.write_text(json.dumps(data), encoding='utf-8')
        before = original.read_bytes()
        older = folder / 'older.json'
        older.write_bytes(before)
        os.utime(older, ns=(original.stat().st_atime_ns, original.stat().st_mtime_ns - 1_000_000_000))
        create_subproject(self.parent, self.child, document, (0,))
        checkpoint = history_paths(self.child, spec)[0]
        self.assertEqual(checkpoint.name, 'checkpoint.json')
        copied = json.loads(checkpoint.read_text(encoding='utf-8'))
        row = copied['rows'][0]
        self.assertFalse(copied['active'])
        self.assertEqual(row['status'], 'cancelled')
        self.assertTrue(row['recheck'])
        self.assertEqual(row['run_id'], '')
        self.assertEqual(row['cwd'], str(self.child))
        self.assertNotEqual(row['session_id'], sid)
        self.assertEqual(restore_rows(copied, spec, plan, plan_fingerprint(spec, plan))[0]['step'], 0)
        self.assertEqual(original.read_bytes(), before)
        self.assertTrue(transcript.is_file())


if __name__ == '__main__':
    unittest.main()
