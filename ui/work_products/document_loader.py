"""Discover documents off the UI thread; discard results from superseded scans."""
import weakref

from PyQt6 import sip
from PyQt6.QtCore import QObject, pyqtSignal

from core.project.product_documents import list_product_documents
from utils.async_worker import run_cpu


class ProductDocumentsLoader(QObject):
    ready = pyqtSignal(object, str)
    failed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._revision = 0
        self._workers = {}

    def load(self, project_dir, kind, keep='', *, directories=None):
        self._revision += 1
        revision = self._revision
        if not project_dir or directories == ():
            self.ready.emit([], keep)
            return
        owner = weakref.ref(self)
        self._workers[revision] = None

        def complete(value, failed=False):
            loader = owner()
            if loader is None:
                return
            loader._workers.pop(revision, None)
            if sip.isdeleted(loader) or revision != loader._revision:
                return
            if failed:
                loader.failed.emit(str(value))
            else:
                loader.ready.emit(value, keep)

        sources = tuple(directories) if directories is not None else None
        worker = run_cpu(lambda: list_product_documents(project_dir, kind, directories=sources), complete,
                         lambda error: complete(error, failed=True))
        # Also supports a synchronous executor in focused UI tests.
        if revision in self._workers:
            self._workers[revision] = worker
