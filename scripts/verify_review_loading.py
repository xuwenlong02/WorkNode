"""Native WebEngine regression for blank/lazy previews and review state on document changes."""
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu --disable-gpu-compositing --no-sandbox')
from PyQt6.QtCore import QCoreApplication, Qt, QTimer
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtWidgets import QApplication
from ui.preview_link_page import PreviewLinkPage
from ui.widgets.markdown_preview import MarkdownPreview
from ui.markdown_review import PreviewReview

errors = []
def console(_page, level, message, line, source):
    if level == _page.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
        errors.append(dict(message=message, line=line, source=source))
PreviewLinkPage.javaScriptConsoleMessage = console

app = QApplication(['review-loading-verification'])
preview = MarkdownPreview()
preview.enable_inline_edit()
preview.resize(950, 700)
review = PreviewReview(preview)
# This intentionally happens before the first set_markdown, as empty document pages do.
review.set_document('', '', [])
result = 1
state = dict(stage=0, ticks=0)

def finish(ok, error=''):
    global result
    result = 0 if ok else 1
    print(json.dumps(dict(ok=ok, error=error, javascript_errors=errors), ensure_ascii=True), flush=True)
    timer.stop()
    preview.close()
    app.quit()

def ready(expected, done):
    if not preview._page_ready:
        return
    code = ('!!(document.getElementById("content-container") && window.wbReview && '
            'document.querySelector("[data-wb-review-start]") && '
            'document.body.classList.contains("wb-review-mode") && '
            'document.getElementById("content-container").textContent.includes(' + json.dumps(expected) + '))')
    def checked(ok):
        if ok:
            done()
    preview.web.page().runJavaScript(code, checked)

def poll():
    try:
        state['ticks'] += 1
        if errors:
            finish(False, 'Uncaught JavaScript error');return
        if state['ticks'] > 100:
            finish(False, 'Review overlay did not become ready: ' + str(state));return
        if state['stage'] == 0:
            # Allow queued scripts on about:blank to run, then keep the next render lazy.
            state['stage'] = 1
            preview.set_markdown('# First\n\nFirst review target.\n')
            review.set_document('first.md', preview._buffer, [])
            review.set_enabled(True)
            assert preview._render_scheduler.pending and not preview._page_ready
        elif state['stage'] == 1:
            assert preview._render_scheduler.pending
            state['stage'] = 2
            preview.show()
        elif state['stage'] == 2:
            def first_ready():
                state['stage'] = 3
                preview.hide()
                preview.set_markdown('# Old replacement\n\nThis must never be loaded.\n')
                review.set_document('old.md', preview._buffer, [])
                preview.set_markdown('# Latest\n\nLatest review target.\n')
                review.set_document('latest.md', preview._buffer, [])
                review.set_enabled(False)
                review.set_enabled(True)
                preview.show()
            ready('First review target.', first_ready)
        elif state['stage'] == 3:
            def latest_ready():
                state['stage'] = 4
                preview.web.page().runJavaScript("document.querySelector('[data-wb-review-start]').click()",
                    lambda _value: None)
            ready('Latest review target.', latest_ready)
        elif state['stage'] == 4:
            preview.web.page().runJavaScript('!!document.querySelector(".wb-review-form textarea")',
                lambda ok: finish(True) if ok and not errors else None)
    except Exception as error:
        finish(False, repr(error))

timer = QTimer()
timer.timeout.connect(poll)
timer.start(100)
app.exec()
from utils.qt_shutdown import dispose_windows
dispose_windows(app)
raise SystemExit(result)
