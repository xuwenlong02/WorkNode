"""Native fallback for links activated without the document click handler."""
from PyQt6.QtCore import QUrl, qWarning, pyqtSignal
from PyQt6.QtWebEngineCore import QWebEnginePage


_RESIZE_OBSERVER_NOTICES = frozenset((
    'ResizeObserver loop completed with undelivered notifications.',
    'ResizeObserver loop limit exceeded',
))


def console_error_text(message: str, line_number: int, source_id) -> str:
    """JS 控制台错误的一行日志：``js: <message>  (@<来源>:<行号>)``。

    Qt 默认只打印 ``js: <message>``：真机控制台反复出现
    ``js: Uncaught SyntaxError: Unexpected token '.'``，却无从判断是哪段脚本。
    Chromium 把 ``runJavaScript`` 片段的错误也记在页面名下，所以按行号分辨：
    行号很小（几十以内）= 某个 runJavaScript 片段内的行；行号很大 = setHtml 页面
    自带脚本在生成文档里的行（``page(setHtml)``）；文件名 = 临时页面或应用内浏览器
    打开的 HTML。
    """
    source = str(source_id or '')
    if source.startswith('data:'):
        source = 'page(setHtml)'
    elif '/' in source:
        source = source.rsplit('/', 1)[-1]
    return f"js: {message}  (@{source or 'about:blank'}:{line_number})"


class PreviewLinkPage(QWebEnginePage):
    link_activated = pyqtSignal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rejected_link_loads = 0
        self._reported_resize_notices = set()
        self.loadStarted.connect(self._reported_resize_notices.clear)
        self.newWindowRequested.connect(lambda request: self.link_activated.emit(request.requestedUrl()))

    def javaScriptConsoleMessage(self, level, message, line_number, source_id):
        """保留错误来源；同一页面重复的尺寸通知只记录首次。"""
        if level == QWebEnginePage.JavaScriptConsoleMessageLevel.ErrorMessageLevel:
            if message in _RESIZE_OBSERVER_NOTICES:
                if message in self._reported_resize_notices:
                    return
                self._reported_resize_notices.add(message)
            # PyQt's const-char* conversion uses ASCII for str. Pass UTF-8 bytes;
            # escape lone JS UTF-16 surrogates rather than failing inside a Qt callback.
            qWarning(console_error_text(message, line_number, source_id).encode('utf-8', errors='backslashreplace'))
            return
        super().javaScriptConsoleMessage(level, message, line_number, source_id)

    def consume_rejected_link_load(self):
        if not self._rejected_link_loads:
            return False
        self._rejected_link_loads -= 1
        return True

    def acceptNavigationRequest(self, url, navigation_type, is_main_frame):
        if navigation_type == QWebEnginePage.NavigationType.NavigationTypeLinkClicked:
            if is_main_frame:
                self._rejected_link_loads = getattr(self, '_rejected_link_loads', 0) + 1
            if url.scheme().lower() in ('file', 'http', 'https') or url.isRelative():
                self.link_activated.emit(url)
            return False
        return super().acceptNavigationRequest(url, navigation_type, is_main_frame)
