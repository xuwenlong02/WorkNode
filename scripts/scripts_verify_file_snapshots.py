"""磁盘快照指纹、版本去重、存在状态和并发写入验证。"""
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.ai_module.file_snapshots import save_snapshot


class SnapshotTests(unittest.TestCase):
    def test_paths_versions_and_bytes(self):
        with tempfile.TemporaryDirectory() as root:
            source = str(Path(root, 'src', 'same.py'))
            text = '中文\r\noriginal\r\n'
            first = save_snapshot(root, source, text, True)
            again = save_snapshot(root, source, text, True)
            changed = save_snapshot(root, source, 'updated', True)
            other = save_snapshot(root, str(Path(root, 'tests', 'same.py')), text, True)
            self.assertEqual(first, again)
            self.assertNotEqual(first['path'], changed['path'])
            self.assertNotEqual(first['path'], other['path'])
            path = Path(first['path'])
            self.assertTrue(path.is_relative_to(Path(root, '.worknode', 'files')))
            self.assertEqual(path.read_bytes(), text.encode('utf-8'))
            self.assertEqual(path.stem, hashlib.sha256(text.encode('utf-8')).hexdigest())
            metadata = json.loads((path.parent / 'source.json').read_text(encoding='utf-8'))
            self.assertEqual(metadata['source_path'], first['source_path'])

    def test_missing_is_not_empty(self):
        with tempfile.TemporaryDirectory() as root:
            source = str(Path(root, 'a.txt'))
            missing = save_snapshot(root, source, '', False)
            empty = save_snapshot(root, source, '', True)
            self.assertIsNone(missing['path'])
            self.assertFalse(missing['exists'])
            self.assertTrue(empty['exists'])
            self.assertEqual(Path(empty['path']).read_bytes(), b'')

    def test_parallel_writers(self):
        with tempfile.TemporaryDirectory() as root:
            source = str(Path(root, 'a.txt'))
            with ThreadPoolExecutor(max_workers=8) as pool:
                refs = list(pool.map(lambda _: save_snapshot(root, source, 'snapshot', True), range(32)))
            self.assertTrue(all(r == refs[0] for r in refs))
            self.assertEqual(Path(refs[0]['path']).read_text(), 'snapshot')
            self.assertFalse(list(Path(root).rglob('.snapshot-*')))


if __name__ == '__main__':
    unittest.main(verbosity=2)
