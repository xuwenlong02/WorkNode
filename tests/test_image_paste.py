"""图片粘贴 / 拖入：落盘规则（对齐 Typora）+ 剪贴板 → 插入内容 + 宿主控制器接线。

    python -m unittest tests.test_image_paste          （须在 PowerShell 里跑：位图用例要 QImage）
"""
import base64
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import QObject, pyqtSignal
from core.markdown import image_assets
from ui import preview_image_paste


class FakeMime:
    """与 QMimeData 同名同义的只读假件。"""

    def __init__(self, urls=(), text='', html='', image=None):
        self._urls, self._text, self._html, self._image = list(urls), text, html, image

    def hasUrls(self):
        return bool(self._urls)

    def urls(self):
        from PyQt6.QtCore import QUrl
        return [QUrl.fromLocalFile(str(path)) for path in self._urls]

    def hasHtml(self):
        return bool(self._html)

    def html(self):
        return self._html

    def text(self):
        return self._text

    def hasImage(self):
        return self._image is not None

    def imageData(self):
        return self._image


def ensure_app():
    """QImage / QUrl 需要一个应用对象（离屏）；后面还要导入带 WebEngine 的预览模块，先开共享上下文。"""
    from PyQt6.QtCore import Qt, QCoreApplication
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    from PyQt6.QtWidgets import QApplication
    return QApplication.instance() or QApplication(sys.argv)


class ImageAssetsTests(unittest.TestCase):
    def test_folder_rule_follows_typora_default(self):
        self.assertEqual(image_assets.image_folder('E:/proj/docs/首页改版.md'), Path('E:/proj/docs/首页改版.assets'))
        self.assertEqual(image_assets.image_folder('E:/proj/schedule.md', './${filename}.assets'),
                         Path('E:/proj/schedule.assets'))
        self.assertEqual(image_assets.image_folder('E:/proj/a.md', ''), Path('E:/proj'))
        self.assertEqual(image_assets.image_folder('E:/proj/a.md', 'assets'), Path('E:/proj/assets'))
        self.assertEqual(image_assets.image_folder('E:/proj/a.md', 'D:/图片/${filename}'), Path('D:/图片/a'))

    def test_pasted_name_is_timestamp_like_typora(self):
        from datetime import datetime
        self.assertEqual(image_assets.pasted_image_name(datetime(2026, 12, 7, 15, 30, 12, 123456)),
                         'image-20261207153012123.png')
        self.assertRegex(image_assets.pasted_image_name(), r'^image-\d{17}\.png$')

    def test_unique_path_renames_on_collision(self):
        with tempfile.TemporaryDirectory() as folder:
            target = Path(folder) / '截图.png'
            self.assertEqual(image_assets.unique_path(target), target)
            target.write_bytes(b'x')
            other = image_assets.unique_path(target)
            self.assertEqual(other.parent, target.parent)
            self.assertRegex(other.name, r'^截图-\d+-\d+\.png$')
            self.assertNotEqual(other, target)

    def test_safe_name_alt_and_image_detection(self):
        self.assertEqual(image_assets.safe_name('..\\..\\evil:x.png'), 'evil_x.png')
        self.assertEqual(image_assets.safe_name(''), 'image')
        self.assertEqual(image_assets.alt_text('E:/a/.image-2026.png'), 'image-2026')
        self.assertTrue(image_assets.is_image_path('A.PNG'))
        self.assertFalse(image_assets.is_image_path('A.txt'))

    def test_document_link_and_markdown_escaping(self):
        self.assertEqual(image_assets.document_link('E:/proj/docs/a.md', Path('E:/proj/docs/a.assets/x y(1).png')),
                         'a.assets/x%20y%281%29.png')
        self.assertEqual(image_assets.document_link('E:/proj/a.md', Path('F:/other/x.png')), 'F:/other/x.png')
        self.assertEqual(image_assets.markdown_image('x y', 'a%20b.png'), '![x y](a%20b.png)')
        self.assertEqual(image_assets.markdown_link('说明', 'docs/说明.md'), '[说明](docs/说明.md)')


class CollectTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = ensure_app()

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.doc = self.root / 'docs' / '首页改版.md'
        self.doc.parent.mkdir(parents=True)
        self.doc.write_text('# 标题\n', encoding='utf-8')
        stamp = patch.object(image_assets, 'pasted_image_name',
                             lambda now=None, suffix='.png': 'image-20261207153012123' + suffix)
        stamp.start()
        self.addCleanup(stamp.stop)

    def assets(self):
        return self.root / 'docs' / '首页改版.assets'

    def test_bitmap_is_saved_as_png_and_referenced_relative(self):
        from PyQt6.QtGui import QColor, QImage
        image = QImage(4, 3, QImage.Format.Format_RGB32)
        image.fill(QColor(0x336699))
        items, note = preview_image_paste.collect(FakeMime(image=image), self.doc)
        self.assertEqual(note, '')
        saved = self.assets() / 'image-20261207153012123.png'
        self.assertTrue(saved.is_file())
        self.assertEqual(items, [{
            'md': '![image-20261207153012123](首页改版.assets/image-20261207153012123.png)',
            'html': '<img src="首页改版.assets/image-20261207153012123.png" alt="image-20261207153012123" draggable="false">',
        }])

    def test_local_image_file_keeps_its_name_and_is_copied(self):
        source = self.root / '截图 1.png'
        source.write_bytes(b'png-bytes')
        items, _ = preview_image_paste.collect(FakeMime(urls=[source]), self.doc)
        self.assertEqual((self.assets() / '截图 1.png').read_bytes(), b'png-bytes')
        self.assertEqual(items[0]['md'], '![截图 1](首页改版.assets/截图%201.png)')
        (self.assets() / '截图 1.png').write_bytes(b'first')
        items, _ = preview_image_paste.collect(FakeMime(urls=[source]), self.doc)
        self.assertRegex(items[0]['md'], r'^!\[截图 1-\d+-\d+\]\(首页改版\.assets/截图%201-\d+-\d+\.png\)$')

    def test_image_already_in_assets_folder_is_not_copied_again(self):
        self.assets().mkdir()
        inside = self.assets() / '已有.png'
        inside.write_bytes(b'x')
        items, _ = preview_image_paste.collect(FakeMime(urls=[inside]), self.doc)
        self.assertEqual([p.name for p in self.assets().iterdir()], ['已有.png'])
        self.assertEqual(items[0]['md'], '![已有](首页改版.assets/已有.png)')

    def test_non_image_file_becomes_a_link(self):
        source = self.doc.parent / '说明.pdf'
        source.write_bytes(b'%PDF')
        items, _ = preview_image_paste.collect(FakeMime(urls=[source]), self.doc)
        self.assertEqual(items[0]['md'], '[说明.pdf](说明.pdf)')
        self.assertFalse(self.assets().exists())

    def test_html_image_from_web_is_referenced_by_url_without_download(self):
        items, note = preview_image_paste.collect(FakeMime(html='<img src="https://example.test/pic.png" alt="logo">'), self.doc)
        self.assertEqual(note, '')
        self.assertEqual(items[0]['md'], '![logo](https://example.test/pic.png)')
        self.assertFalse(self.assets().exists())

    def test_html_data_image_is_saved(self):
        html = '<img alt="clip" src="data:image/png;base64,' + base64.b64encode(b'pngdata').decode() + '">'
        items, _ = preview_image_paste.collect(FakeMime(html=html), self.doc)
        self.assertEqual((self.assets() / 'image-20261207153012123.png').read_bytes(), b'pngdata')

    def test_html_with_text_is_left_to_the_default_text_paste(self):
        # 图文混排的网页内容按普通粘贴走（只把图挑出来会丢掉文字）
        items, note = preview_image_paste.collect(
            FakeMime(text='见下图', html='<p>见下图</p><img src="https://example.test/a.png">'), self.doc)
        self.assertEqual((items, note), ([], '剪贴板里没有可插入的图片'))

    def test_text_comes_last_like_typora(self):
        # Typora 的顺序：HTML → 文件 → 位图 → 纯文字。剪贴板同时带着字和图时，图优先。
        from PyQt6.QtGui import QColor, QImage
        image = QImage(4, 3, QImage.Format.Format_RGB32)
        image.fill(QColor(0x336699))
        items, note = preview_image_paste.collect(FakeMime(text='截图工具顺带放进来的说明', image=image), self.doc)
        self.assertEqual((len(items), note), (1, ''))
        self.assertTrue(items[0]['md'].startswith('![image-20261207153012123](首页改版.assets/'))
        # 网页图片连带地址一起复制：按 HTML 里的地址引用（Typora 默认不下载），不取位图
        items, _ = preview_image_paste.collect(
            FakeMime(text='https://example.test/a.png', html='<img src="https://example.test/a.png">', image=image), self.doc)
        self.assertEqual(items, [{'md': '![a](https://example.test/a.png)',
                                  'html': '<img src="https://example.test/a.png" alt="a" draggable="false">'},])
        self.assertEqual([p.name for p in self.assets().iterdir()], ['image-20261207153012123.png'])

    def test_a_dropped_web_image_is_referenced_by_url(self):
        items, note = preview_image_paste.collect_dropped(json.dumps([{'url': 'https://example.test/pics/封面.png'}]), self.doc)
        self.assertEqual((items, note), ([{
            'md': '![封面](https://example.test/pics/封面.png)',
            'html': '<img src="https://example.test/pics/封面.png" alt="封面" draggable="false">'},], ''))

    def test_dropped_files_are_saved_under_safe_names(self):
        items, note = preview_image_paste.collect_dropped(json.dumps([
            dict(name='a.png', type='image/png', data='data:image/png;base64,cG5n'),
            dict(name='../escape.png', type='image/png', data='data:image/png;base64,eA=='),
            dict(name='broken.png', type='image/png', data=''),
        ]), self.doc)
        self.assertEqual(note, '')
        self.assertEqual(sorted(p.name for p in self.assets().iterdir()), ['a.png', 'escape.png'])
        self.assertEqual([item['md'] for item in items],
                         ['![a](首页改版.assets/a.png)', '![escape](首页改版.assets/escape.png)'])

    def test_dropped_file_over_limit_is_refused(self):
        big = base64.b64encode(b'\0' * (image_assets.MAX_FILE_BYTES + 1)).decode()
        with self.assertRaisesRegex(ValueError, '30 MB'):
            preview_image_paste.collect_dropped(json.dumps([dict(name='big.png', data='data:image/png;base64,' + big)]), self.doc)

    def test_nothing_dropped(self):
        self.assertEqual(preview_image_paste.collect_dropped('[]', self.doc), ([], '没有文件'))


class _Preview(QObject):
    """MarkdownPreview 的桩：只带控制器用得到的信号和两个方法（不建 WebEngine）。"""

    image_paste_requested = pyqtSignal(str, str, str)

    def __init__(self, document=''):
        super().__init__()
        self._document_path = document
        self.tool_tip = ''
        self.scripts = []
        self.web = self  # preview.web.page().runJavaScript(...)：桩直接指回自己

    def setToolTip(self, text):
        self.tool_tip = text

    def page(self):
        return self

    def runJavaScript(self, script):
        self.scripts.append(script)


class ControllerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = ensure_app()

    def controller(self, preview, mime):
        # 控制器没有 Qt 父对象（预览自己持引用）：测试里也要留住它，否则连接随对象一起被回收
        self._keep_alive = preview_image_paste.ImagePasteController(
            preview, clipboard=SimpleNamespace(mimeData=lambda: mime))
        return self._keep_alive

    def test_controller_saves_and_hands_the_items_to_the_page(self):
        with tempfile.TemporaryDirectory() as folder:
            doc, source = Path(folder) / 'plan.md', Path(folder) / 'photo.jpg'
            doc.write_text('正文\n', encoding='utf-8')
            source.write_bytes(b'jpg')
            preview = _Preview(str(doc))
            self.controller(preview, FakeMime(urls=[source]))
            preview.image_paste_requested.emit('3', '{"mode": "prose", "offset": 2}', '')
            self.assertEqual(preview.tool_tip, '')
            self.assertEqual(len(preview.scripts), 1)
            script = preview.scripts[0]
            head = 'wbInsertImages("3", "{\\"mode\\": \\"prose\\", \\"offset\\": 2}", '
            self.assertTrue(script.startswith(head), script)
            self.assertEqual(json.loads(script[len(head):-1]), [{
                'md': '![photo](plan.assets/photo.jpg)',
                'html': '<img src="plan.assets/photo.jpg" alt="photo" draggable="false">'}])

    def test_controller_refuses_without_a_document_file(self):
        preview = _Preview('')
        with patch.object(preview_image_paste.ImagePasteController, '_fail') as fail:
            self.controller(preview, FakeMime())
            preview.image_paste_requested.emit('0', '{}', '')
            fail.assert_called_once_with('请先把文档保存成文件，再粘贴图片')
        self.assertEqual(preview.scripts, [])

    def test_controller_explains_when_the_clipboard_has_no_image(self):
        with tempfile.TemporaryDirectory() as folder:
            doc = Path(folder) / 'a.md'
            doc.write_text('x', encoding='utf-8')
            preview = _Preview(str(doc))
            with patch.object(preview_image_paste.ImagePasteController, '_fail') as fail:
                self.controller(preview, FakeMime(text='纯文字'))
                preview.image_paste_requested.emit('0', '{}', '')
                fail.assert_called_once_with('剪贴板里没有可插入的图片')

    def test_a_broken_dropped_file_only_beeps_and_explains(self):
        with tempfile.TemporaryDirectory() as folder:
            doc = Path(folder) / 'a.md'
            doc.write_text('x', encoding='utf-8')
            preview = _Preview(str(doc))
            with patch('PyQt6.QtWidgets.QApplication.beep') as beep:
                self.controller(preview, FakeMime())
                preview.image_paste_requested.emit(
                    '0', '{}', json.dumps([dict(name='a.png', data='data:image/png;base64,!!!')]))
                beep.assert_called_once_with()
            self.assertTrue(preview.tool_tip.startswith('图片未插入：'), preview.tool_tip)
            self.assertEqual(preview.scripts, [])
            self.assertFalse((Path(folder) / 'a.assets').exists())

    def test_fail_shows_the_reason_on_the_preview(self):
        preview = _Preview('E:/x/a.md')
        self.controller(preview, FakeMime())._fail('目录只读')
        self.assertEqual(preview.tool_tip, '图片未插入：目录只读')


class WiringTests(unittest.TestCase):
    def test_template_ships_the_page_script_and_inline_edit_turns_it_on(self):
        from ui.widgets import markdown_preview
        source = Path(markdown_preview.__file__).read_text(encoding='utf-8')
        self.assertIn('@@PROSE_EDITOR_JS@@", _prose_editor_js()', source)
        self.assertIn(markdown_preview._read_asset("image_paste.js"), markdown_preview._prose_editor_js())
        self.assertIn('self._bridge.image_paste_requested.connect(self.image_paste_requested)', source)
        self.assertIn('image_paste: bool = True', source)
        preview = markdown_preview.MarkdownPreview.__new__(markdown_preview.MarkdownPreview)
        self.assertIsNone(preview._image_paste)
        preview.enable_inline_edit(image_paste=False)
        self.assertIsNone(preview._image_paste)
        self.assertTrue(preview._inline_edit)
        preview.enable_inline_edit()
        # 不经 __init__ 的预览桩连不了信号：图片粘贴保持关闭，就地编辑照常开
        self.assertIsNone(preview._image_paste)
        self.assertTrue(preview._inline_edit)
        QObject.__init__(preview)
        preview.enable_inline_edit()
        self.assertIsInstance(preview._image_paste, preview_image_paste.ImagePasteController)
        first = preview._image_paste
        preview.enable_inline_edit()
        self.assertIs(preview._image_paste, first)

    def test_gap_editor_serializes_images_and_links(self):
        script = Path(preview_image_paste.__file__).with_name('markdown_assets') / 'prose_editor.js'
        self.assertIn('blockquote,table,strong,em,del,code,a,img', script.read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main(verbosity=2)
