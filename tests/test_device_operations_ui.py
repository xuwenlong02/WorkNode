"""Cancellation of finite device-page jobs does not leak into another page."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from contextlib import nullcontext
import unittest
from unittest.mock import Mock, patch
from PyQt6.QtWidgets import QApplication
from ui.components.device_operations import DeviceOperations


class DeviceOperationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_cancelled_project_result_is_ignored_and_shutdown_waits_for_callback(self):
        service = Mock()
        service.operation.side_effect = lambda owner: nullcontext()
        owner = ['project-A']
        operations = DeviceOperations(service,lambda:owner[0])
        self.addCleanup(operations.deleteLater)
        jobs = []
        def schedule(fn,success,failure):
            jobs.append((fn,success,failure))
            return object()
        received = Mock()
        with patch('ui.components.device_operations.run_cpu',schedule):
            operations.submit(lambda:'stale',received)
        scope = operations._requests[0]['scope']
        operations.close_owner('project-A')
        service.cancel_owner.assert_called_once_with(scope)
        self.assertNotEqual(scope,'project-A')
        self.assertFalse(operations.shutdown())
        with self.assertRaisesRegex(RuntimeError,'取消'):
            jobs[0][0]()
        jobs[0][1]('stale')
        received.assert_not_called()
        self.assertTrue(operations.shutdown())

    def test_errors_reach_page_without_retaining_job(self):
        service = Mock()
        service.operation.side_effect = lambda owner: nullcontext()
        operations = DeviceOperations(service,lambda:'project')
        self.addCleanup(operations.deleteLater)
        jobs = []
        def schedule(fn,success,failure):
            jobs.append((fn,success,failure))
            return object()
        failure = Mock()
        with patch('ui.components.device_operations.run_cpu',schedule):
            operations.submit(lambda:None,Mock(),failure)
        jobs[0][2]('offline')
        failure.assert_called_once_with('offline')
        self.assertEqual(operations._requests,[])


if __name__ == '__main__':
    unittest.main()
