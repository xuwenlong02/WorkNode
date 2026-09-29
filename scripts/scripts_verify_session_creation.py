"""Session creation regressions with local transcripts, no model requests."""
import asyncio
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from claude_agent_sdk._internal.sessions import project_key_for_directory
from core.ai_module.config import ClaudeConfig
from core.ai_module.session_fork import prepare_fork
from core.ai_module.session_store import build_session_store
from core.ai_module.session_context import extract_session_conclusions
from ui.start_work import StartWorkPanel
from ui.components.session_manager_dialog import SessionManagerDialog


class SessionCreation(unittest.TestCase):
    def test_store_only_fork_preserves_source_and_history(self):
        async def run(directory):
            store = build_session_store(directory)
            sid = str(uuid.uuid4())
            key = {'project_key': project_key_for_directory(directory), 'session_id': sid}
            user_id, assistant_id = str(uuid.uuid4()), str(uuid.uuid4())
            entries = [
                {'type': 'user', 'uuid': user_id, 'parentUuid': None, 'sessionId': sid,
                 'message': {'role': 'user', 'content': 'Original request'},
                 'timestamp': '2026-09-18T00:00:00Z'},
                {'type': 'assistant', 'uuid': assistant_id, 'parentUuid': user_id, 'sessionId': sid,
                 'message': {'role': 'assistant', 'content': [{'type': 'text', 'text': 'Saved conclusion'}]},
                 'timestamp': '2026-09-18T00:00:01Z'},
            ]
            await store.append(key, entries)
            config = ClaudeConfig(cwd=directory, session_id=sid, resume=True, fork_session=True)
            with patch('core.ai_module.session_fork.fork_session', side_effect=FileNotFoundError):
                forked = await prepare_fork(config)
            self.assertNotEqual(forked.session_id, sid)
            self.assertTrue(forked.resume)
            self.assertFalse(forked.fork_session)
            self.assertEqual(config.session_id, sid)
            self.assertEqual(await store.load(key), entries)
            history = await store.load({**key, 'session_id': forked.session_id})
            messages = [e for e in history if e.get('type') in ('user', 'assistant')]
            self.assertEqual([e['message'] for e in messages], [e['message'] for e in entries])
            self.assertNotEqual(messages[0]['uuid'], user_id)
            self.assertEqual(messages[1]['parentUuid'], messages[0]['uuid'])
            # A store-only session is also usable by the inherit-conclusions button.
            with patch('core.ai_module.session_context.get_session_messages', return_value=[]):
                self.assertIn('Saved conclusion', extract_session_conclusions(sid, directory))
        with tempfile.TemporaryDirectory() as directory:
            asyncio.run(run(directory))

    def test_local_fork_resumes_copy(self):
        config = ClaudeConfig(session_id='source', resume=True, fork_session=True)
        with patch('core.ai_module.session_fork.fork_session', return_value=SimpleNamespace(session_id='copy')):
            forked = asyncio.run(prepare_fork(config))
        self.assertEqual(forked.session_id, 'copy')
        self.assertFalse(forked.fork_session)

    def test_missing_fork_source_does_not_create_empty_session(self):
        with tempfile.TemporaryDirectory() as directory:
            config = ClaudeConfig(cwd=directory, session_id=str(uuid.uuid4()), resume=True, fork_session=True)
            with patch('core.ai_module.session_fork.fork_session', side_effect=FileNotFoundError):
                with self.assertRaises(FileNotFoundError):
                    asyncio.run(prepare_fork(config))

    def test_inherit_uses_selected_or_current_session(self):
        # 继承链路经 SessionHandoffDialog（压缩交接摘要 + 用户核对）：
        # 选中会话优先、无选中回落当前会话；确认后写 inherited_context.md
        # 并 emit inherit_context_ready(源 sid)
        for selected, expected in [('selected', 'selected'), ('', 'current')]:
            emitted = []
            seen = []
            dialog = SimpleNamespace(project_path='project', current_session_id='current',
                _selected_session_id=selected, accept=lambda: None,
                inherit_context_ready=SimpleNamespace(emit=emitted.append))

            class _FakeHandoff:
                def __init__(self, project, sid, parent=None):
                    seen.append((project, sid))

                def exec(self):
                    return 1  # QDialog.DialogCode.Accepted

                def content(self):
                    return 'summary'

            with patch('core.ai_module.session_context.write_inherited_context', return_value=True) as write, \
                 patch('ui.components.session_handoff_dialog.SessionHandoffDialog', _FakeHandoff), \
                 patch('ui.components.session_manager_dialog.QMessageBox.information'):
                SessionManagerDialog._on_inherit_clicked(dialog)
            self.assertEqual(seen, [('project', expected)])
            self.assertEqual(write.call_args.args, ('project', 'summary'))
            self.assertEqual(emitted, [expected])

    def test_latest_session_choice_wins(self):
        panel = SimpleNamespace(_force_new_session=False, _fork_source_session_id='old',
                                ai_output_signal=SimpleNamespace(emit=lambda _: None))
        StartWorkPanel._on_inherit_context_ready(panel, 'source')
        self.assertTrue(panel._force_new_session)
        self.assertIsNone(panel._fork_source_session_id)
        StartWorkPanel.set_fork_source(panel, 'fork-source')
        self.assertFalse(panel._force_new_session)
        self.assertEqual(panel._fork_source_session_id, 'fork-source')


if __name__ == '__main__':
    unittest.main(verbosity=2)
