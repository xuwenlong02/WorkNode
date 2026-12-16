"""Discover documents off the UI thread; discard results from superseded scans."""
import weakref

from PyQt6 import sip
from PyQt6.QtCore import QObject, pyqtSignal

from core.project.product_documents import list_product_documents
from utils.async_worker import run_cpu


class ProductLoader(QObject):
    ready = pyqtSignal(object, str)
    failed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._revision = 0
        self._workers = {}

    def reset(self):
        self._revision += 1

    def start(self, work, tag):
        self.reset()
        revision = self._revision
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
                loader.ready.emit(value, tag)

        worker = run_cpu(work, complete, lambda error: complete(error, failed=True))
        # Also supports a synchronous executor in focused UI tests.
        if revision in self._workers:
            self._workers[revision] = worker


class ProductDocumentsLoader(ProductLoader):
    def load(self, project_dir, kind, keep='', *, directories=None):
        if not project_dir or directories == ():
            self.reset()
            self.ready.emit([], keep)
            return
        sources = tuple(directories) if directories is not None else None
        self.start(lambda: list_product_documents(project_dir, kind, directories=sources), keep)
