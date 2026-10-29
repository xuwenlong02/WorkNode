"""Native fallback for links activated without the document click handler."""
from PyQt6.QtCore import QUrl, pyqtSignal
from PyQt6.QtWebEngineCore import QWebEnginePage


class PreviewLinkPage(QWebEnginePage):
    link_activated = pyqtSignal(QUrl)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rejected_link_loads = 0
        self.newWindowRequested.connect(lambda request: self.link_activated.emit(request.requestedUrl()))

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
