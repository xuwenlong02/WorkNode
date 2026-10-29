"""BOM-aware local text previews must not guess or rewrite document content."""
import codecs
import tempfile
import unittest
from pathlib import Path

from core.documents.text_files import decode_text, read_text_file


class TextFileTests(unittest.TestCase):
    def test_unicode_encodings_strip_bom_preserve_content_and_choose_utf32_before_utf16(self):
        text = '# 中文文档\r\n文本 🙂\r\n'
        encodings = [(b'', 'utf-8'), (codecs.BOM_UTF8, 'utf-8'),
                     (codecs.BOM_UTF16_LE, 'utf-16-le'), (codecs.BOM_UTF16_BE, 'utf-16-be'),
                     (codecs.BOM_UTF32_LE, 'utf-32-le'), (codecs.BOM_UTF32_BE, 'utf-32-be')]
        for bom, encoding in encodings:
            with self.subTest(encoding=encoding, bom=bom):
                self.assertEqual(decode_text(bom + text.encode(encoding)), text)
                self.assertEqual(decode_text(bom), '')

    def test_invalid_bytes_are_reported_instead_of_dropped_or_replaced(self):
        for data in (b'\xff', b'\xff\xfe\x00', b'\xff\xfe\x00\x00\x00', b'\xe4\xb8'):
            with self.subTest(data=data), self.assertRaises(UnicodeError):
                decode_text(data)

    def test_read_only_file_access_preserves_original_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / '中文文档.md'
            text = '# 标题\r\n内容\r\n'
            original = text.encode('utf-16')
            path.write_bytes(original)
            self.assertEqual(read_text_file(path), text)
            self.assertEqual(read_text_file(str(path)), text)
            self.assertEqual(path.read_bytes(), original)


if __name__ == '__main__':
    unittest.main()
