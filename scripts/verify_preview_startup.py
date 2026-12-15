"""Native verification of hidden large histories and a slow external image."""
import base64
import json
import os
from pathlib import Path
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu --disable-gpu-compositing --no-sandbox')
from PyQt6.QtCore import QCoreApplication, Qt, QTimer
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtWidgets import QApplication, QStackedWidget
from ui.widgets.markdown_preview import MarkdownPreview

requested, release = threading.Event(), threading.Event()


class ImageHandler(BaseHTTPRequestHandler):
    def log_message(self, *_args): pass
    def do_GET(self):
        requested.set()
        release.wait(8)
        image = base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Wl2nWQAAAAASUVORK5CYII=')
        self.send_response(200)
        self.send_header('Content-Type', 'image/png')
        self.send_header('Content-Length', str(len(image)))
        self.end_headers()
        try:
            self.wfile.write(image)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass


class Preview(MarkdownPreview):
    def __init__(self):
        self.parses, self.recoveries = 0, []
        super().__init__()

    def _render_now(self):
        self.parses += 1
        super()._render_now()

    def _recover_render(self, reason):
        self.recoveries.append(reason)
        super()._recover_render(reason)


app = QApplication(['preview-startup-verification'])
server = ThreadingHTTPServer(('127.0.0.1', 0), ImageHandler)
server.daemon_threads = True
thread = threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.05}, daemon=True)
thread.start()
start = time.perf_counter()
stack = QStackedWidget()
stack.resize(1000, 700)
visible = Preview()
visible._LOAD_WATCHDOG_MS = 1000
stack.addWidget(visible)
visible.set_markdown(f'# Current preview\n\n![Slow remote image](http://127.0.0.1:{server.server_port}/image.png)\n')
hidden = []
for size in (33, 2464, 1308826, 2883, 65117, 35918, 55955, 10551, 8930013):
    preview = Preview()
    stack.addWidget(preview)
    preview.set_markdown('x' * size)
    hidden.append(preview)
stack.show()
construction_ms = round((time.perf_counter() - start) * 1000)
loop_start = time.perf_counter()
result = 1


def finish(ok, message):
    global result
    result = 0 if ok else 1
    print(message, flush=True)
    release.set()
    stack.close()
    app.quit()


def check():
    heartbeat_ms = round((time.perf_counter() - loop_start) * 1000)
    metrics = dict(construction_ms=construction_ms, heartbeat_ms=heartbeat_ms,
                   hidden_parses=[view.parses for view in hidden], visible_parses=visible.parses,
                   visible_ready=visible._page_ready, recoveries=visible.recoveries,
                   remote_image_requested=requested.is_set())
    target = ROOT / '.worknode/validation/preview-startup'
    target.mkdir(parents=True, exist_ok=True)
    (target / 'metrics.json').write_text(json.dumps(metrics, indent=2), encoding='utf-8')
    try:
        assert not any(metrics['hidden_parses']), metrics
        assert hidden[-1]._buffer == 'x' * 8930013
        assert visible.parses == 1 and visible._page_ready, metrics
        assert not visible.recoveries, metrics
        assert requested.is_set() and not release.is_set(), metrics
        print('STARTUP: ' + json.dumps(metrics), flush=True)
        hidden[0].append_markdown('\nLatest retained output\n')
        hidden[0]._append_html('<div>Retained tool card</div>')
        assert hidden[0].parses == 0
        release.set()
        stack.setCurrentWidget(hidden[0])
        QTimer.singleShot(200, check_shown)
    except Exception as error:
        finish(False, repr(error))


def check_shown(attempt=0):
    view = hidden[0]
    if not view._page_ready:
        if attempt < 30:
            QTimer.singleShot(100, lambda: check_shown(attempt + 1))
        else:
            finish(False, 'Shown preview did not become ready')
        return
    def checked(ok):
        if ok and view.parses == 1 and not view.recoveries and not any(item.parses for item in hidden[1:]):
            finish(True, 'OK: hidden histories deferred; shown output and tool cards replayed once; no timeout reload for a slow image.')
        else:
            finish(False, 'Deferred output/card replay did not match the retained model')
    view.web.page().runJavaScript("document.body.textContent.includes('Latest retained output') && document.body.textContent.includes('Retained tool card')", checked)


QTimer.singleShot(2500, check)
QTimer.singleShot(10000, lambda: finish(False, 'Native preview check timed out'))
app.exec()
release.set()
server.shutdown()
server.server_close()
thread.join(1)
from utils.qt_shutdown import dispose_windows
dispose_windows(app)
raise SystemExit(result)
