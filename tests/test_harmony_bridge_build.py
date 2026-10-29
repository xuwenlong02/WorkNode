"""Bridge build/cache regressions without Java, an IDE or a device."""
import os
from pathlib import Path
import subprocess
import tempfile
import threading
import unittest
from unittest.mock import Mock, patch
import zipfile

from core.devices.mirroring import harmony
from core.devices.mirroring.models import MirrorError, MirrorOptions


class BridgeBuildTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="mirror build's 中文 ")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.sources = self.root / 'sources'
        self.sources.mkdir()
        self.main = self.sources / 'HarmonyMirrorBridge.java'
        self.queue = self.sources / 'MirrorInputQueue.java'
        self.main.write_text('class HarmonyMirrorBridge { MirrorInputQueue input; }', encoding='utf-8')
        self.queue.write_text('class MirrorInputQueue {}', encoding='utf-8')
        self.home = self.root / 'DevEco'
        binary = self.home / 'jbr/bin'
        binary.mkdir(parents=True)
        for name in ('java', 'javac'):
            (binary / (name + ('.exe' if os.name == 'nt' else ''))).write_bytes(b'fixture')
        screen = self.home / 'plugins/screen-mirroring/lib'
        screen.mkdir(parents=True)
        (self.home / 'plugins/harmony/lib').mkdir(parents=True)
        (self.home / 'lib').mkdir()
        with zipfile.ZipFile(screen / 'hosScrcpy-test.jar', 'w') as archive:
            archive.writestr('fixture', b'fixture')
        for name in ('intellij.libraries.guava.jar', 'intellij.libraries.gson.jar',
                     'intellij.platform.ide.impl.jar'):
            (self.home / 'lib' / name).write_bytes(b'fixture')
        self.addCleanup(patch.stopall)
        patch.object(harmony, 'BRIDGE_SOURCE', self.main).start()
        patch.dict(os.environ, {'LOCALAPPDATA': str(self.root / 'cache')}).start()
        self.options = MirrorOptions(deveco_home=str(self.home))
        self.service = Mock()
        self.spawn = Mock(side_effect=self.compiler)

    @staticmethod
    def compiler(argv, **kwargs):
        output = Path(argv[argv.index('-d') + 1])
        for source in (Path(arg) for arg in argv if arg.endswith('.java')):
            (output / (source.stem + '.class')).write_bytes(b'class fixture')
        return Mock(returncode=0, communicate=Mock(return_value=(b'', b'')))

    def compile(self, **kwargs):
        return harmony.compile_bridge(self.service, self.options, spawn=self.spawn, **kwargs)

    def cache(self):
        return harmony.bridge_paths(self.service, self.options)[-1]

    def test_build_includes_all_companions_and_reuses_complete_cache(self):
        companion = self.sources / 'AnotherDependency.java'
        companion.write_text('class AnotherDependency {}', encoding='utf-8')
        command = self.compile()
        argv = self.spawn.call_args.args[0]
        self.assertEqual({Path(arg) for arg in argv if arg.endswith('.java')},
                         {self.main, self.queue, companion})
        self.assertTrue((self.cache() / 'MirrorInputQueue.class').is_file())
        self.assertEqual(command, self.compile())
        self.spawn.assert_called_once()
        self.service.tool.assert_not_called()

    def test_editing_or_adding_companion_invalidates_cache(self):
        self.compile()
        original = self.cache()
        self.queue.write_text('class MirrorInputQueue { int changed; }', encoding='utf-8')
        self.compile()
        changed = self.cache()
        self.assertNotEqual(original, changed)
        (self.sources / 'NewDependency.java').write_text('class NewDependency {}', encoding='utf-8')
        self.compile()
        self.assertNotEqual(changed, self.cache())
        self.assertEqual(self.spawn.call_count, 3)

    def test_missing_companion_class_rebuilds_even_with_success_marker(self):
        self.compile()
        cache = self.cache()
        (cache / 'MirrorInputQueue.class').unlink()
        self.assertTrue((cache / '.compiled').is_file())
        self.compile()
        self.assertEqual(self.spawn.call_count, 2)
        self.assertTrue((cache / 'MirrorInputQueue.class').is_file())

    def test_failed_rebuild_removes_old_marker_and_preserves_diagnostic(self):
        self.compile()
        cache = self.cache()
        (cache / 'MirrorInputQueue.class').unlink()
        detail = '错误：找不到符号 MirrorInputQueue'
        self.spawn.side_effect = None
        self.spawn.return_value = Mock(returncode=1, communicate=Mock(
            return_value=(b'', detail.encode('utf-8'))))
        with self.assertRaisesRegex(MirrorError, detail):
            self.compile()
        self.assertFalse((cache / '.compiled').exists())
        argv = self.spawn.call_args.args[0]
        self.assertIn('-J-Dstderr.encoding=UTF-8', argv)

    def test_success_without_complete_output_is_not_cached(self):
        self.spawn.side_effect = None
        self.spawn.return_value = Mock(returncode=0, communicate=Mock(return_value=(b'', b'')))
        with self.assertRaisesRegex(MirrorError, '未生成完整类文件'):
            self.compile()
        self.assertFalse((self.cache() / '.compiled').exists())

    def test_missing_main_source_reports_path_without_starting_compiler(self):
        self.main.unlink()
        with self.assertRaisesRegex(MirrorError, 'HarmonyMirrorBridge.java'):
            self.compile()
        self.spawn.assert_not_called()

    def test_cancelled_build_does_not_launch_compiler(self):
        cancelled = threading.Event()
        cancelled.set()
        with self.assertRaisesRegex(MirrorError, '已取消'):
            self.compile(cancelled=cancelled)
        self.spawn.assert_not_called()

    def test_timeout_kills_only_compiler_and_does_not_write_marker(self):
        process = Mock(returncode=None)
        process.communicate.side_effect = [subprocess.TimeoutExpired('javac', .25), (b'', b'')]
        self.spawn.side_effect = None
        self.spawn.return_value = process
        with patch.object(harmony.time, 'monotonic', side_effect=[0, 91]):
            with self.assertRaisesRegex(MirrorError, '编译.*超时'):
                self.compile()
        process.kill.assert_called_once()
        self.assertFalse((self.cache() / '.compiled').exists())


if __name__ == '__main__':
    unittest.main()
