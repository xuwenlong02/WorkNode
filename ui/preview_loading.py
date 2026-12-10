"""Coalesce preview renders and distinguish a usable DOM from pending remote assets."""
from PyQt6 import sip
from PyQt6.QtCore import QObject, QTimer


class PreviewRenderScheduler(QObject):
    PROBE_TIMEOUT_MS = 1500
    def __init__(self, preview):
        super().__init__(preview)
        self.preview = preview
        self.pending = False
        self.timer = QTimer(self)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.flush)
        self.watchdog_timer = QTimer(self)
        self.watchdog_timer.setSingleShot(True)
        self.watchdog_timer.timeout.connect(lambda: self.watchdog(self._watchdog_token))

    def request(self):
        self.pending = True
        self.preview._page_ready = False
        if not self.timer.isActive():
            self.timer.start(0)

    def flush(self):
        if self.pending and self.preview.isVisible():
            self.pending = False
            self.preview._render_now()

    def shown(self):
        if self.pending:
            self.request()

    def cancel(self):
        self.timer.stop()
        self.watchdog_timer.stop()
        self.pending = False

    def arm_watchdog(self, token, milliseconds):
        self._watchdog_token = token
        self.watchdog_timer.start(milliseconds)

    def defer_append(self):
        if self.pending or not self.preview.isVisible():
            self.request()
            return True
        return False

    def watchdog(self, token):
        preview = self.preview
        if sip.isdeleted(preview):
            return
        if token != preview._last_render_token or preview._page_ready:
            return
        if not preview.isVisible() or self.pending:
            self.request()
            return
        answered = [False]

        def current():
            return (not sip.isdeleted(preview) and token == preview._last_render_token
                    and not preview._page_ready and not self.pending)

        def checked(ready):
            answered[0] = True
            if not current():
                return
            if ready:
                # loadFinished can wait for an unreachable external image even
                # after the current document's bridge and content are usable.
                preview._load_count = 0
                preview._on_web_load_finished(True)
            else:
                preview._recover_render('页面加载超时')

        preview.web.page().runJavaScript(
            "Boolean(document.querySelector('meta[name=worknode-render-token][content=\"" + str(token) + "\"]') && "
            "document.getElementById('content-container') && "
            "document.getElementById('task-board-container') && typeof wbAppendTarget === 'function')", checked)

        def unresponsive():
            if not answered[0] and current():
                preview._recover_render('页面加载超时且渲染进程未响应')
        timer = QTimer(self)
        timer.setSingleShot(True)
        timer.timeout.connect(unresponsive)
        timer.timeout.connect(timer.deleteLater)
        timer.start(self.PROBE_TIMEOUT_MS)
