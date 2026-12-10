"""续接会话的临时配置目录用完即删，并清扫 SDK 删不掉的只读残留（不调用模型）。"""
import asyncio
import os
from pathlib import Path
import stat
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from claude_agent_sdk import ClaudeAgentOptions
from claude_agent_sdk._internal import session_resume

from core.ai_module.claude import project_runtime as runtime
from core.ai_module.claude.project_runtime import project_runtime
from core.ai_module.claude import resume_temp
from core.ai_module.claude.resume_temp import (
    SweepResult, discard_resume_dirs, in_use, register, release, remove_tree, sweep_resume_temp,
)

HOUR = 3600


def readonly_pack(root, name='pack-abc.pack'):
    """模拟 CLI 克隆进临时配置目录的插件市场：git 在 Windows 上把 pack 文件设成只读。"""
    path = Path(root, 'plugins', 'marketplaces', 'ponytail', '.git', 'objects', 'pack', name)
    path.parent.mkdir(parents=True)
    path.write_bytes(b'pack' * 16)
    path.chmod(stat.S_IREAD)
    return path


def set_mtime(path, when):
    """把整棵目录的修改时间拨到过去（目录自身与其中每个条目）。"""
    os.utime(path, (when, when))
    for current, names, files in os.walk(path):
        for name in names + files:
            os.utime(os.path.join(current, name), (when, when))


class RemoveTreeTests(unittest.TestCase):
    def test_removes_read_only_files_and_empty_directories(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder, 'claude-resume-a')
            (root / 'projects' / '-p').mkdir(parents=True)
            (root / 'projects' / '-p' / 's.jsonl').write_text('{}', encoding='utf-8')
            pack = readonly_pack(root)
            self.assertIsNone(remove_tree(root))
            self.assertFalse(root.exists())
            self.assertFalse(pack.exists())

    def test_reports_a_file_in_use_and_succeeds_once_released(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder, 'claude-resume-a')
            root.mkdir()
            target = root / 'log.txt'
            with target.open('w', encoding='utf-8') as held:
                held.write('x')
                held.flush()
                if os.name == 'nt':  # Windows：被占用的文件删不掉，只读位也救不了
                    self.assertIsNotNone(remove_tree(root, retries=1, delay=0))
                    self.assertTrue(target.exists())
            self.assertIsNone(remove_tree(root))
            self.assertFalse(root.exists())

    @unittest.skipUnless(os.name == 'nt', 'Windows MAX_PATH')
    def test_handles_paths_longer_than_max_path(self):
        # ai_work 里的 Flutter 构建树很深；本机没开 LongPathsEnabled 时超过 260 字符的路径
        # 用普通写法连 scandir / unlink 都会报错，统计和删除必须走 \\?\ 扩展写法。
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            root = os.path.abspath(folder)
            qroot = "\\\\?\\" + root  # 建这么深的树本身也只能用扩展写法
            deep = qroot
            for index in range(40):
                deep = os.path.join(deep, f"level_{index:02d}_dir")
            top = os.path.join(root, "level_00_dir")  # 普通写法：整棵树的根
            try:
                os.makedirs(deep)
                with open(os.path.join(deep, "leaf.txt"), "wb") as handle:
                    handle.write(b"x" * 10)
                pack = os.path.join(deep, "pack.pack")
                with open(pack, "wb") as handle:
                    handle.write(b"p" * 16)
                os.chmod(pack, stat.S_IREAD)
                self.assertGreater(len(deep), 260)
                self.assertEqual(resume_temp.tree_stats(top), (26, 2))
                self.assertIsNone(remove_tree(top))
                self.assertFalse(os.path.exists(os.path.join(qroot, "level_00_dir")))
            finally:
                remove_tree(top)  # 临时目录自带的清理走普通写法，删不掉这么深的树

    def test_missing_path_is_not_an_error_and_links_are_not_followed(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            self.assertIsNone(remove_tree(root / 'never-created'))
            outside = root / 'outside'
            outside.mkdir()
            (outside / 'keep.txt').write_text('keep', encoding='utf-8')
            links = root / 'links'
            links.mkdir()
            try:
                (links / 'to-outside').symlink_to(outside, target_is_directory=True)
            except OSError:
                self.skipTest('Creating directory symlinks is unavailable')
            self.assertIsNone(remove_tree(links))
            self.assertFalse(links.exists())
            self.assertEqual((outside / 'keep.txt').read_text(encoding='utf-8'), 'keep')


class SweepTests(unittest.TestCase):
    def test_keeps_live_registered_and_too_young_dirs_and_removes_the_rest(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            old = time.time() - 3 * HOUR
            # ① SDK 清理过、只剩只读 pack 的残留（升级前留下的形态）
            leftover = tmp / 'claude-resume-leftover'
            leftover.mkdir()
            readonly_pack(leftover)
            set_mtime(leftover, old)
            # ② 还在跑：转录目录在，不久前有写入
            live = tmp / 'claude-resume-live'
            (live / 'projects' / '-p').mkdir(parents=True)
            (live / 'projects' / '-p' / 's.jsonl').write_text('{}', encoding='utf-8')
            # ③ 转录目录还在，但两天没有任何变化：那次 run 早已异常退出
            abandoned = tmp / 'claude-resume-abandoned'
            (abandoned / 'projects' / '-p').mkdir(parents=True)
            (abandoned / 'projects' / '-p' / 's.jsonl').write_text('{}', encoding='utf-8')
            set_mtime(abandoned, old - 2 * 24 * HOUR)
            # ④ 别的 run 刚建、还没写入转录
            newborn = tmp / 'claude-resume-newborn'
            newborn.mkdir()
            # ⑤ 本进程登记在用
            tracked = tmp / 'claude-resume-tracked'
            tracked.mkdir()
            set_mtime(tracked, old)
            register(tracked)
            # ⑥ 不是物化目录的条目
            (tmp / 'claude-shell-snapshot-1').mkdir()
            (tmp / 'notes.txt').write_text('keep', encoding='utf-8')

            result = sweep_resume_temp(tmp)
            self.assertEqual((result.removed, result.kept, result.failed), (2, 3, ()))
            self.assertEqual(result.removed_bytes, 64 + 2)  # 只读的 pack + 转录文件
            self.assertFalse(leftover.exists())
            self.assertFalse(abandoned.exists())
            self.assertTrue(live.exists())
            self.assertTrue(newborn.exists())
            self.assertTrue(tracked.exists())
            self.assertTrue((tmp / 'claude-shell-snapshot-1').is_dir())
            self.assertTrue((tmp / 'notes.txt').exists())

            release(tracked)
            result = sweep_resume_temp(tmp)
            self.assertEqual((result.removed, result.kept), (1, 2))
            self.assertFalse(tracked.exists())

    def test_in_use_follows_the_transcript_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder, 'claude-resume-x')
            (path / 'projects').mkdir(parents=True)
            self.assertTrue(in_use(path))
            (path / 'projects' / 's.jsonl').unlink(missing_ok=True)
            set_mtime(path, time.time() - 2 * 24 * HOUR)
            self.assertFalse(in_use(path))
            (path / 'projects').rmdir()
            self.assertFalse(in_use(path))  # 只剩只读文件：随时可以删

    def test_missing_root_and_explicit_keep(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            self.assertEqual(sweep_resume_temp(tmp / 'absent'), SweepResult())
            path = tmp / 'claude-resume-kept'
            path.mkdir()
            set_mtime(path, time.time() - 3 * HOUR)
            self.assertEqual(sweep_resume_temp(tmp, keep=[path]).kept, 1)
            self.assertEqual(sweep_resume_temp(tmp).removed, 1)

    def test_discard_removes_this_run_dirs_then_sweeps(self):
        with tempfile.TemporaryDirectory() as folder:
            tmp = Path(folder)
            mine = tmp / 'claude-resume-mine'
            (mine / 'projects').mkdir(parents=True)
            register(mine)  # 即使转录目录还在、时间很新，本次 run 的目录收尾时直接删
            leftover = tmp / 'claude-resume-old'
            leftover.mkdir()
            readonly_pack(leftover)
            set_mtime(leftover, time.time() - 3 * HOUR)
            result = discard_resume_dirs([mine], tmp)
            self.assertEqual((result.removed, result.failed), (2, ()))
            self.assertEqual(result.removed_bytes, 64)
            self.assertFalse(mine.exists())
            self.assertFalse(leftover.exists())
            self.assertEqual(resume_temp.registered(), ())


class Runner:
    @project_runtime
    async def run(self, user_prompt, options, plant=None):
        materialized = await session_resume.materialize_resume_session(options)
        path = materialized.config_dir
        if plant is not None:
            plant(path)
        try:
            return path
        finally:
            await materialized.cleanup()
            # SDK 自己清完之后还剩什么（此时 WorkNode 的收尾清理尚未执行）
            Runner.left_after_sdk = path.exists()


class Store:
    async def load(self, key):
        return [{'type': 'user', 'message': {'role': 'user', 'content': 'test'}}]


class RunWrapperTests(unittest.TestCase):
    def options(self, root, source):
        return ClaudeAgentOptions(cwd=str(root), env={'CLAUDE_CONFIG_DIR': str(source)},
                                  resume='12345678-1234-4234-8234-123456789012',
                                  session_store=Store())

    @staticmethod
    def fake_config(root):
        """假的用户配置目录：物化只从这里复制认证文件，不碰真实的 ~/.claude。"""
        source = root / 'fake-claude-config'
        source.mkdir()
        (source / '.credentials.json').write_text('{"example":"fake-token"}', encoding='utf-8')
        (source / '.claude.json').write_text('{"example":true}', encoding='utf-8')
        return source

    def test_run_end_removes_materialized_dir_the_sdk_could_not_fully_delete(self):
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(runtime, '_start_cleanup_thread', lambda work: work()):
            root = Path(folder)
            options = self.options(root, self.fake_config(root))
            tmp = root / '.worknode' / 'tmp'
            # 升级前留下的残留：清扫应当顺手删掉
            tmp.mkdir(parents=True)
            leftover = tmp / 'claude-resume-legacy'
            leftover.mkdir()
            readonly_pack(leftover)
            set_mtime(leftover, time.time() - 3 * HOUR)

            def plant(path):
                readonly_pack(path)  # CLI 启动时克隆进来的插件市场

            Runner.left_after_sdk = None
            path = asyncio.run(Runner().run('', options, plant=plant))
            self.assertEqual(path.parent, tmp)
            self.assertEqual(Runner.left_after_sdk, os.name == 'nt',
                             'Windows 上 SDK 的 cleanup 删不掉只读的 pack 文件（其它平台删得掉）')
            self.assertFalse(path.exists(), 'run 结束后本次物化的目录必须被删除')
            self.assertFalse(leftover.exists())
            self.assertEqual(resume_temp.registered(), ())
            self.assertIsNone(runtime._TEMP_ROOT.get())
            self.assertIsNone(runtime._CREATED_RESUME_DIRS.get())

    def test_cancelled_run_still_cleans_up_and_resets_context(self):
        with tempfile.TemporaryDirectory() as folder, \
                patch.object(runtime, '_start_cleanup_thread', lambda work: work()):
            root = Path(folder)
            options = self.options(root, self.fake_config(root))

            class Cancelled:
                @project_runtime
                async def run(self, user_prompt, options):
                    await session_resume.materialize_resume_session(options)
                    raise asyncio.CancelledError()

            with self.assertRaises(asyncio.CancelledError):
                asyncio.run(Cancelled().run('', options))
            remaining = [entry.name for entry in (root / '.worknode' / 'tmp').iterdir()
                         if entry.name.startswith('claude-resume-')]
            self.assertEqual(remaining, [])
            self.assertIsNone(runtime._TEMP_ROOT.get())
            self.assertIsNone(runtime._CREATED_RESUME_DIRS.get())

    def test_cleanup_runs_on_a_daemon_thread_and_never_raises(self):
        started, gate = threading.Event(), threading.Event()
        runtime._start_cleanup_thread(lambda: (started.set(), gate.wait(5)))
        self.assertTrue(started.wait(5))
        workers = [t for t in threading.enumerate() if t.name == 'worknode-resume-temp-cleanup']
        self.assertEqual(len(workers), 1)
        self.assertTrue(workers[0].daemon)
        gate.set()
        workers[0].join(5)

        def boom():
            raise RuntimeError('cleanup failure must stay inside the thread')

        runtime._start_cleanup_thread(boom)  # 调用方看不到任何异常
        runtime._start_cleanup_thread(lambda: None)  # 线程池未被上一个异常拖住


if __name__ == '__main__':
    unittest.main()
