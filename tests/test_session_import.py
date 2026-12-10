"""只存在于本地的会话，resume 前先回放进项目 SessionStore；CLI 明说找不到时降级新会话。

2026-11-28 真机（ohos_webrtc）：项目初始化会话由裸 CLI 写在全局 ~/.claude/projects，从不经
SDK 镜像；WorkNode 起的 CLI 只认项目配置目录 / store 物化副本，resume 报
"No conversation found with session ID"。事前检查却因为全局那份判「存在」，于是既不降级
也不自愈，每次发送都失败，只能手动换会话。
"""
import asyncio
import json
import os
from pathlib import Path
import tempfile
import unittest
from uuid import uuid4
from unittest.mock import patch

from core.ai_module.claude.client import ClaudeAIClient, _error_text, _is_session_missing
from core.ai_module.claude.options_builder import check_session_exists
from core.ai_module.claude.session_store import (
    build_session_store,
    import_local_session,
    project_key_for_directory,
)
from core.ai_module.config import ClaudeConfig


class _ProcessError(Exception):
    """claude_agent_sdk.ProcessError 的形态：真实原因只在 .stderr，str() 只有壳。"""

    def __init__(self, stderr):
        super().__init__('Command failed with exit code 1 (exit code: 1)\nError output: ' + stderr)
        self.stderr = stderr


class LocalSessionImportTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='worknode-session-import-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.project, home = root / 'proj', root / 'home'
        self.project.mkdir()
        # 全局 ~/.claude/projects 指到临时目录：验证绝不碰用户真实的会话目录
        self.enterContext(patch.dict(os.environ, {'CLAUDE_CONFIG_DIR': str(home)}))
        self.sid = str(uuid4())
        self.native = self._write_init_transcript(home)

    def _write_init_transcript(self, home):
        """项目初始化会话的转录形态（裸 CLI 写出：queue-operation / user / assistant / last-prompt）。"""
        user, reply = str(uuid4()), str(uuid4())
        rows = [
            {'type': 'queue-operation', 'operation': 'enqueue', 'sessionId': self.sid,
             'content': '请初始化项目工作目录', 'timestamp': '2026-11-28T04:17:31.178Z'},
            {'type': 'user', 'uuid': user, 'parentUuid': None, 'sessionId': self.sid,
             'cwd': str(self.project), 'message': {'role': 'user', 'content': '请初始化项目工作目录'},
             'timestamp': '2026-11-28T04:17:31.200Z'},
            {'type': 'assistant', 'uuid': reply, 'parentUuid': user, 'sessionId': self.sid,
             'cwd': str(self.project),
             'message': {'role': 'assistant', 'model': 'glm-5.4',
                         'content': [{'type': 'text', 'text': 'CLAUDE.md 已更新完成。'}]},
             'timestamp': '2026-11-28T04:19:45.802Z'},
            {'type': 'last-prompt', 'lastPrompt': '请初始化项目工作目录', 'leafUuid': reply,
             'sessionId': self.sid},
        ]
        path = home / 'projects' / project_key_for_directory(str(self.project)) / (self.sid + '.jsonl')
        path.parent.mkdir(parents=True)
        path.write_text(''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows), encoding='utf-8')
        return path

    def mirrored(self):
        store = build_session_store(str(self.project))
        path = Path(store._path_for_key(
            {'project_key': project_key_for_directory(str(self.project)), 'session_id': self.sid}))
        return path if path.is_file() else None

    def test_global_only_init_session_is_replayed_into_the_project_store(self):
        self.assertIsNone(self.mirrored(), '初始化会话只在全局目录，store 里没有')
        imported = asyncio.run(import_local_session(str(self.project), self.sid))
        self.assertEqual(Path(imported), self.native)
        rows = [json.loads(line) for line in self.mirrored().read_text(encoding='utf-8').splitlines() if line.strip()]
        self.assertEqual([row['type'] for row in rows],
                         ['queue-operation', 'user', 'assistant', 'last-prompt'], '整份转录按原序回放')
        self.assertTrue(self.native.is_file(), '原转录保留（复制，不是搬走）')

    def test_import_is_a_noop_once_the_store_has_the_session(self):
        asyncio.run(import_local_session(str(self.project), self.sid))
        before = self.mirrored().read_bytes()
        self.assertIsNone(asyncio.run(import_local_session(str(self.project), self.sid)))
        self.assertEqual(self.mirrored().read_bytes(), before, '已有镜像不被追加（追加会打乱消息链顺序）')

    def test_unknown_or_malformed_sessions_import_nothing(self):
        self.assertIsNone(asyncio.run(import_local_session(str(self.project), str(uuid4()))))
        for bad in ('', 'a/b', '..\\x', 'a*b', self.sid + '.jsonl'):
            with self.subTest(session_id=bad):
                self.assertIsNone(asyncio.run(import_local_session(str(self.project), bad)))
        self.assertIsNone(asyncio.run(import_local_session('', self.sid)))
        self.assertFalse((self.project / '.worknode').exists(), '没有可导入的会话时不建任何目录')

    def test_precheck_seeds_the_store_when_only_a_local_copy_exists(self):
        cfg = ClaudeConfig(cwd=str(self.project), resume=True, session_id=self.sid)
        exists, _ = asyncio.run(check_session_exists(cfg, None))
        self.assertTrue(exists)
        self.assertTrue(self.mirrored().is_file(), '判「存在」的同时 store 里已经有了它')
        # 本地那份之后被清理：仍能从 store 判存在（原行为不变）
        self.native.unlink()
        exists, _ = asyncio.run(check_session_exists(cfg, None))
        self.assertTrue(exists)


class MissingSessionDegradeTests(unittest.TestCase):
    """CLI 报 "No conversation found with session ID" → 降级新会话，不看事前检查结果。"""

    def run_error(self, session_id, stderr_lines):
        from core.bridge.permission import PermissionBridge
        calls, errors = [], []
        client = ClaudeAIClient()
        for line in stderr_lines:
            client._on_cli_stderr(line)

        async def fake_run_query(user_prompt, options, emit_output, emit_error, emit_usage=None,
                                 on_session_id=None, max_retries=3):
            calls.append(options)
            emit_output('[fake] new session started', '')

        client._run_query = fake_run_query  # 实例属性遮蔽，绝不真跑 SDK
        cfg = ClaudeConfig(cwd=os.getcwd(), resume=True, session_id=session_id,
                           enable_session_store=False)
        asyncio.run(client._handle_run_error(
            _ProcessError('Check stderr output for details'), 'prompt', cfg, True,
            lambda *args: None, errors.append, perm_bridge=PermissionBridge()))
        return calls, errors

    def test_degrades_even_though_the_precheck_said_the_session_exists(self):
        session_id = str(uuid4())
        calls, errors = self.run_error(session_id, [f'No conversation found with session ID: {session_id}'])
        self.assertEqual(len(calls), 1, '走降级分支（修复前：非 resume 错误，直接报错）')
        self.assertFalse(getattr(calls[0], 'resume', None), '重建的 options 不再 resume')
        self.assertEqual(len(errors), 1)
        self.assertIn('不存在，创建新会话', errors[0], '预告横幅经 error 通道送达')
        self.assertTrue(_is_session_missing(_error_text(_ProcessError(
            'No conversation found with session ID: abc'))))

    def test_unrelated_errors_keep_their_original_report(self):
        calls, errors = self.run_error(str(uuid4()), ['API Error (Request timed out)'])
        self.assertEqual(calls, [], '与 resume 无关的错误不降级')
        self.assertEqual(len(errors), 1)
        self.assertIn('exit code 1', errors[0])
        self.assertIn('Request timed out', errors[0], '用户看到的仍是真实报错')


if __name__ == '__main__':
    unittest.main()
