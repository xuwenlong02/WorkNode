"""Finite device jobs with page ownership and cancellation of late callbacks."""
import threading
import uuid
from PyQt6.QtCore import QObject
from utils.async_worker import run_cpu


class DeviceOperations(QObject):
    def __init__(self, service, owner, parent=None):
        super().__init__(parent)
        self.service, self.owner = service, owner
        self._requests = []
        self._closed = False

    def submit(self, function, success, failure=None):
        if self._closed:
            return
        request = dict(owner=self.owner(), scope='device-page-' + uuid.uuid4().hex,
                       cancelled=threading.Event(), signals=None)
        self._requests.append(request)
        def finish(value, failed=False):
            try:
                if not self._closed and not request['cancelled'].is_set():
                    if failed:
                        if failure:
                            failure(str(value))
                    else:
                        success(value)
            finally:
                if request in self._requests:
                    self._requests.remove(request)
        def execute():
            with self.service.operation(request['scope']):
                if request['cancelled'].is_set():
                    raise RuntimeError('设备操作已取消')
                return function()
        request['signals'] = run_cpu(execute, lambda result: finish(result), lambda error: finish(error, True))

    def close_owner(self, owner):
        for request in self._requests:
            if request['owner'] == str(owner):
                request['cancelled'].set()
                self.service.cancel_owner(request['scope'])

    def shutdown(self):
        self._closed = True
        for request in self._requests:
            request['cancelled'].set()
            self.service.cancel_owner(request['scope'])
        return not self._requests
