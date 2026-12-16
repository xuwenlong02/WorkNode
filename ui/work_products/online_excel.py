"""Open a shared workbook in a private web view and receive the site's Excel export."""
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from core.documents.excel_import import EXCEL_EXTENSIONS, MAX_WEB_BYTES, read_copied_cells, read_web_export
from ui.i18n import tr
from ui.widgets.buttons import primary_button
from ui.widgets.qt import QApplication, QDialog, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget
from .document_loader import ProductLoader


def shared_url(text):
    """Accept the complete share message copied by Tencent Docs or WPS."""
    match = re.search(r'https?://[^\s<>"“”【】《》，。；、]+', text, re.I)
    if not match:
        return QUrl()
    url = QUrl(match.group().rstrip(')]}）,.!;！'), QUrl.ParsingMode.StrictMode)
    if not url.isValid() or not url.host() or url.userInfo() or '\\' in match.group():
        return QUrl()
    return url


class OnlineExcelDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('在线表格'))
        self.resize(660, 185)
        self.sheets = ()
        self.source_name = ''
        self.web = self.download = self.temp = None
        self.loader = ProductLoader(self)
        self.loader.ready.connect(self._ready)
        self.loader.failed.connect(self._failed)
        self.finished.connect(self._stop)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        row = QHBoxLayout()
        self.link = QLineEdit()
        self.link.setClearButtonEnabled(True)
        self.link.setPlaceholderText(tr('粘贴腾讯文档、金山文档分享链接或 Excel 下载链接'))
        self.link.returnPressed.connect(self.open_link)
        row.addWidget(self.link, 1)
        self.open_button = primary_button(tr('打开链接'))
        self.open_button.clicked.connect(self.open_link)
        row.addWidget(self.open_button)
        self.external = QPushButton(tr('在浏览器中打开'))
        self.external.clicked.connect(self._external)
        row.addWidget(self.external)
        layout.addLayout(row)
        self.hint = QLabel(tr('在网页中选择导出为 Excel，WorkNode 会自动接收工作簿。'))
        self.hint.setTextFormat(Qt.TextFormat.PlainText)
        self.hint.setWordWrap(True)
        layout.addWidget(self.hint)
        self.browser_area = QWidget()
        self.browser_layout = QVBoxLayout(self.browser_area)
        self.browser_layout.setContentsMargins(0, 0, 0, 0)
        self.browser_area.hide()
        layout.addWidget(self.browser_area, 1)
        actions = QHBoxLayout()
        tip = QLabel(tr('也可以在网页中选中单元格，按 Ctrl+C 后粘贴。'))
        tip.setObjectName('mutedText')
        tip.setWordWrap(True)
        actions.addWidget(tip, 1)
        self.paste = QPushButton(tr('粘贴单元格'))
        self.paste.clicked.connect(self.paste_cells)
        actions.addWidget(self.paste)
        cancel = QPushButton(tr('取消'))
        cancel.clicked.connect(self.reject)
        actions.addWidget(cancel)
        layout.addLayout(actions)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.link.setFocus()

    def _url(self):
        url = shared_url(self.link.text())
        if not url.isValid():
            self.hint.setText(tr('请粘贴有效的 HTTP 或 HTTPS 分享链接。'))
        else:
            self.link.setText(url.toEncoded().data().decode('ascii'))
        return url

    def _external(self):
        url = self._url()
        if url.isValid():
            QDesktopServices.openUrl(url)

    def open_link(self):
        url = self._url()
        if not url.isValid():
            return
        if self.web is None:
            self._create_browser()
        self.hint.setText(tr('在网页中选择导出为 Excel，WorkNode 会自动接收工作簿。'))
        self.web.setUrl(url)

    def _create_browser(self):
        from PyQt6.QtWebEngineCore import QWebEngineProfile
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        # The browser area is destroyed before the profile. No WorkNode web channel,
        # cookies from other views or persistent storage are shared with this page.
        self.profile = QWebEngineProfile(self)
        self.profile.downloadRequested.connect(self._receive)
        self.web = QWebEngineView(self.profile, self.browser_area)
        self.browser_layout.addWidget(self.web)
        self.web.page().newWindowRequested.connect(self._popup)
        self.web.urlChanged.connect(self._show_origin)
        self.browser_area.show()
        screen = self.screen().availableGeometry()
        self.resize(min(1200, int(screen.width() * .92)), min(820, int(screen.height() * .9)))
        self.move(screen.center() - self.rect().center())

    def _show_origin(self, url):
        self.setWindowTitle(tr('在线表格') + ' · ' + url.host())

    def _popup(self, request):
        # Keep sign-in and export popups in the same isolated session.
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        if not request.isUserInitiated():
            return
        popup = QDialog(self.browser_area)
        popup.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        popup.resize(800, 620)
        view = QWebEngineView(self.profile, popup)
        QVBoxLayout(popup).addWidget(view)
        view.urlChanged.connect(lambda url: popup.setWindowTitle(url.host()))
        view.page().windowCloseRequested.connect(popup.close)
        request.openIn(view.page())
        popup.show()

    def paste_cells(self):
        clipboard = QApplication.clipboard().mimeData()
        text = clipboard.text() if clipboard else ''
        html = clipboard.html() if clipboard and '\t' not in text else ''
        share_message = ('\t' not in text and ('\n' not in text.strip() or '【腾讯文档】' in text
                         or '[金山文档]' in text) and shared_url(text).isValid())
        if '<table' not in html.lower() and (not text.strip() or share_message):
            self.hint.setText(tr('请先从网页中复制要导入的单元格。'))
            return
        name = tr('复制区域')
        self._busy(True)
        self.loader.start(lambda: read_copied_cells(text, name, html), tr('在线表格'))

    def _busy(self, busy):
        for widget in (self.link, self.open_button, self.external, self.paste, self.browser_area):
            widget.setEnabled(not busy)
        if busy:
            self.hint.setText(tr('正在读取工作簿…'))

    def _receive(self, request):
        name = Path(request.suggestedFileName()).name
        mime = request.mimeType().lower()
        if self.download or not self.open_button.isEnabled() or request.isSavePageDownload():
            request.cancel()
            return
        if not (name.lower().endswith(EXCEL_EXTENSIONS) or mime in (
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                'application/vnd.ms-excel', 'application/vnd.ms-excel.sheet.macroenabled.12',
                'application/octet-stream')):
            request.cancel()
            self.hint.setText(tr('请选择导出 Excel 工作簿（.xlsx、.xlsm 或 .xls）。'))
            return
        if request.totalBytes() > MAX_WEB_BYTES:
            request.cancel()
            self.hint.setText(tr('在线工作簿超过 50 MB，请复制所需区域。'))
            return
        try:
            self.temp = TemporaryDirectory(prefix='worknode-sheet-', ignore_cleanup_errors=True)
        except OSError as exc:
            request.cancel()
            self.hint.setText(str(exc))
            return
        self._busy(True)
        self.download = request
        self.source_name = name if name.lower().endswith(EXCEL_EXTENSIONS) else tr('在线表格')
        request.setDownloadDirectory(self.temp.name)
        request.setDownloadFileName('workbook.xlsx')
        request.receivedBytesChanged.connect(self._progress)
        request.isFinishedChanged.connect(self._finished_download)
        request.accept()

    def _progress(self):
        if self.download and self.download.receivedBytes() > MAX_WEB_BYTES:
            self.download.cancel()

    def _finished_download(self):
        request = self.download
        if not request or not request.isFinished():
            return
        temp, self.temp, self.download = self.temp, None, None
        if request.state() != request.DownloadState.DownloadCompleted:
            temp.cleanup()
            self._busy(False)
            self.hint.setText(tr('在线工作簿超过 50 MB，请复制所需区域。') if request.receivedBytes() > MAX_WEB_BYTES
                              else tr('下载未完成，请检查网络和导出权限后重试。'))
            return

        def read():
            with temp as folder:
                return read_web_export(Path(folder) / 'workbook.xlsx')
        self.loader.start(read, self.source_name)

    def _failed(self, _error):
        self._busy(False)
        self.hint.setText(tr('无法读取表格，请检查导出格式或改用粘贴单元格。'))

    def _ready(self, sheets, name):
        self.sheets, self.source_name = sheets, name
        self.accept()

    def _stop(self):
        self.loader.reset()
        if self.web:
            self.web.stop()
        if self.download:
            self.download.cancel()
        if self.temp:
            self.temp.cleanup()
            self.temp = self.download = None
