"""Load relative Markdown images in real QtWebEngine, using both HTML paths."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ui.widgets.markdown_preview import MarkdownPreview
from PyQt6.QtCore import QEventLoop, QTimer, QEvent
from PyQt6.QtGui import QImage, QColor
from PyQt6.QtWidgets import QApplication


def verify(app, report, force_file):
    preview = MarkdownPreview()
    preview.set_project_path(str(report.parent))
    preview._force_file_render = force_file
    loop = QEventLoop()
    result = []

    def loaded(ok):
        if not ok:
            result.append(False)
            loop.quit()
            return
        preview.web.page().runJavaScript(
            'Array.from(document.images).map(i => ({src:i.src, width:i.naturalWidth, loaded:i.complete}))',
            lambda data: (result.append(data), loop.quit()))

    preview.web.loadFinished.connect(loaded)
    preview.set_markdown(report.read_text(encoding='utf-8-sig'))
    timer = QTimer()
    timer.setSingleShot(True)
    timer.timeout.connect(loop.quit)
    timer.start(15000)
    loop.exec()
    timer.stop()
    try:
        assert result and isinstance(result[0], list) and result[0], result
        assert all(row['loaded'] and row['width'] > 0 for row in result[0]), result
        print('PASS', 'file' if force_file else 'setHtml', report.name, len(result[0]), 'images')
    finally:
        preview.close()
        preview.deleteLater()
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        app.processEvents()


if __name__ == '__main__':
    report = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    app = QApplication([sys.argv[0]])
    with tempfile.TemporaryDirectory() as temporary:
        directory = Path(temporary) / '中文 空格目录'
        directory.mkdir()
        img = QImage(20, 20, QImage.Format.Format_RGB32)
        img.fill(QColor('green'))
        img.save(str(directory / '测试图片.png'))
        sample = directory / '报告.md'
        sample.write_text('![图片](./测试图片.png)\n\n<img src="./测试图片.png">', encoding='utf-8')
        for source in ([sample, report] if report else [sample]):
            for force_file in (False, True):
                verify(app, source, force_file)
