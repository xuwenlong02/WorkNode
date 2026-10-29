"""Optional review overlay adapter; preview rendering and editing stay independent."""
import json
import uuid

from PyQt6.QtCore import QObject, pyqtSignal
from core.documents.review_mapping import review_source_map


class PreviewReview(QObject):
    requested = pyqtSignal(str)

    def __init__(self, preview):
        super().__init__(preview)
        self.preview = preview
        self.path, self.source, self.comments = '', '', []
        self.enabled = False
        self.token = uuid.uuid4().hex
        bridge = getattr(preview, '_bridge', None)
        if bridge is not None:
            bridge.document_review_requested.connect(self.requested.emit)
        web = getattr(preview, 'web', None)
        if web is not None:
            web.loadFinished.connect(self.push)

    def set_document(self, path, source, comments):
        if (path, source) != (self.path, self.source):
            self.token = uuid.uuid4().hex
        self.path, self.source, self.comments = path, source, comments
        self.push()

    def set_enabled(self, enabled):
        self.enabled = bool(enabled)
        self.push()

    def push(self, *_):
        web = getattr(self.preview, 'web', None)
        if web is None or not getattr(self.preview, '_page_ready', True):
            return
        from ui.markdown_preview import _read_asset
        state = dict(token=self.token, enabled=self.enabled and bool(self.path), comments=self.comments,
                     blocks=review_source_map(self.source, getattr(self.preview, '_edit_sources', [])))
        script = ('if(!window.wbReview){' + _read_asset('document_review.js') + '\n}\n'
                  + 'window.wbReview.setState(' + json.dumps(state, ensure_ascii=True) + ');')
        web.page().runJavaScript(script)

    def feedback(self, request_id, error=''):
        web = getattr(self.preview, 'web', None)
        if web is not None:
            web.page().runJavaScript('window.wbReview && window.wbReview.feedback(' +
                json.dumps(request_id) + ',' + json.dumps(error, ensure_ascii=True) + ');')
