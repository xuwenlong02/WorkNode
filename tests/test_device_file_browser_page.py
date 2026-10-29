"""Standalone file navigation and project-owned workers; no devices or WebEngine."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from contextlib import nullcontext
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtWidgets import QApplication
from core.devices import DeviceRef
from core.devices.files import DeviceFiles
from ui.device_manager import DeviceManagerPanel
from ui.components.device_file_browser_page import DeviceFileBrowserPage
from ui.components.device_file_locations import DeviceFileLocations
from tests.test_device_file_tree import entry, MemorySettings


class DeviceFileBrowserPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.jobs = []
        def schedule(function, success, failed):
            self.jobs.append((function, success, failed))
            return object()
        worker = patch('ui.components.device_file_browser_page.run_cpu', schedule)
        worker.start()
        self.addCleanup(worker.stop)
        self.service = Mock()
        self.service.operation.side_effect = lambda _owner: nullcontext()
        self.service.discovery_errors = {}
        self.device = DeviceRef('harmony', 'files-test', '测试设备')
        self.service.discover.return_value = [self.device]
        self.page = DeviceFileBrowserPage(service=self.service)
        self.page.set_workspace('project-A')
        self.addCleanup(self.page.deleteLater)
        self.addCleanup(self.page.shutdown)
        browser = self.page.file_browser
        browser.locations = DeviceFileLocations(MemorySettings())
        browser.files = Mock(spec=DeviceFiles)
        self.base = '/data/local/tmp'
        self.folder = self.base + '/folder'
        data = {self.base: [entry(self.folder, 'directory'), entry(self.base + '/note.txt')],
                self.folder: [entry(self.folder + '/child.txt')]}
        browser.files.list.side_effect = lambda _device, path, **_: dict(path=path, entries=data[path], truncated=False)

    def complete(self, index=0):
        function, success, failed = self.jobs.pop(index)
        try:
            value = function()
        except Exception as exc:
            failed(str(exc))
        else:
            success(value)

    def load(self):
        self.page.on_show()
        self.complete()
        self.complete()

    def test_page_construction_is_lazy_and_browser_uses_the_full_width(self):
        self.service.discover.assert_not_called()
        self.assertEqual(self.jobs, [])
        self.page.resize(1440, 900)
        self.page.show()
        self.page.layout().activate()
        self.assertIs(self.page.file_browser.parent(), self.page)
        self.assertEqual(self.page.file_browser.geometry().width(), self.page.layout().contentsRect().width())
        self.assertGreater(self.page.file_browser.tree.width(), 1350)
        self.assertGreater(self.page.file_browser.tree.columnWidth(0), 900)
        self.page.hide()

    def test_file_card_is_independent_of_mirroring_and_returns_to_home(self):
        manager = Mock()
        manager.sessions.return_value = []
        root = DeviceManagerPanel(service=self.service, manager=manager)
        self.addCleanup(root.deleteLater)
        self.addCleanup(root.shutdown)
        self.assertIn('files', root.cards)
        self.assertEqual(root.pages, {})
        root.set_workspace('project-A')
        page = root.open_files()
        self.assertEqual(page.workspace, 'project-A')
        self.assertEqual(set(root.pages), {'files'})
        manager.subscribe.assert_not_called()
        self.assertTrue(root.header.isAncestorOf(page.devices))
        self.assertFalse(root.back_button.isHidden())
        root.return_home()
        self.assertTrue(page.device_selector.isHidden())
        self.assertTrue(root.back_button.isHidden())
        self.assertIs(root.open_files(), page)
        self.assertEqual(len(self.jobs), 1)
        root.shutdown()
        self.complete()

    def test_discovery_and_lazy_expansion_in_the_full_width_browser(self):
        self.page.on_show()
        self.assertEqual(len(self.jobs), 1)
        self.assertFalse(self.page.refresh_button.isEnabled())
        self.complete()
        browser = self.page.file_browser
        browser.files.list.assert_not_called()
        self.complete()
        self.assertEqual(browser.files.list.call_count, 1)
        browser.tree.nodes[self.folder].setExpanded(True)
        self.assertEqual(len(self.jobs), 1)
        self.complete()
        self.assertIn(self.folder + '/child.txt', browser.tree.nodes)
        self.assertIs(browser.parent(), self.page)
        self.page.on_leave()
        self.page.on_show()
        self.assertEqual(self.jobs, [])

    def test_old_device_listing_does_not_update_new_device(self):
        self.page.on_show()
        self.complete()
        other = DeviceRef('android', 'second', 'Android')
        self.page.devices.addItem(other.name, other)
        self.page.devices.setCurrentIndex(1)
        self.assertEqual(self.page.file_browser.device, other)
        self.complete(0)
        self.assertNotIn(self.folder, self.page.file_browser.tree.nodes)

    def test_stale_download_callback_disposes_temp_after_project_switch(self):
        self.page.devices.addItem(self.device.name, self.device)
        temporary = Mock()
        callback = Mock()
        self.page.file_browser._run(lambda: dict(temporary=temporary), callback)
        self.page.set_workspace('project-B')
        self.complete()
        temporary.cleanup.assert_called_once()
        callback.assert_not_called()

    def test_shutdown_waits_for_workers_and_disposes_late_temp_result(self):
        self.page.devices.addItem(self.device.name, self.device)
        temporary, callback = Mock(), Mock()
        self.page.file_browser._run(lambda: dict(temporary=temporary), callback)
        function, success, _failed = self.jobs.pop()
        value = function()
        self.assertFalse(self.page.shutdown())
        self.service.cancel_owner.assert_called_once()
        self.assertTrue(self.service.cancel_owner.call_args.args[0].startswith('device-files:'))
        success(value)
        temporary.cleanup.assert_called_once()
        callback.assert_not_called()
        self.assertTrue(self.page.shutdown())

    def test_close_project_only_cancels_its_file_jobs(self):
        first, second = Mock(), Mock()
        self.page._submit(first, Mock())
        a = next(iter(self.page._jobs.values()))
        self.page.set_workspace('project-B')
        self.page._submit(second, Mock())
        b = list(self.page._jobs.values())[1]
        self.page.close_workspace('project-A')
        self.assertTrue(a['cancelled'].is_set())
        self.assertFalse(b['cancelled'].is_set())
        self.service.cancel_owner.assert_called_once_with(a['owner'])
        self.complete()
        first.assert_not_called()
        self.complete()
        second.assert_called_once()

    def test_offline_refresh_disables_file_actions_for_same_serial(self):
        self.load()
        self.assertTrue(self.page.file_browser.upload_button.isEnabled())
        self.service.discover.return_value = [DeviceRef('harmony', self.device.serial, state='offline')]
        self.page.refresh_devices()
        self.complete()
        self.assertFalse(self.page.file_browser.upload_button.isEnabled())
        self.assertFalse(self.page.file_browser.sync_button.isEnabled())

    def test_failed_discovery_can_be_retried(self):
        self.service.discover.side_effect = RuntimeError('disconnected')
        self.page.on_show()
        self.complete()
        self.assertTrue(self.page.refresh_button.isEnabled())
        self.assertIn('disconnected', self.page.status.text())
        self.assertEqual(self.page._jobs, {})

    def test_background_poll_marks_missing_device_offline_and_reloads_after_reconnect(self):
        self.load()
        self.assertTrue(self.page.presence.timer.isActive())
        self.service.discover.return_value = []
        self.page.presence.timer.timeout.emit()
        self.complete()
        self.assertEqual(self.page.current_device().key, self.device.key)
        self.assertEqual(self.page.current_device().state, 'offline')
        self.assertIn('离线', self.page.devices.currentText())
        self.assertFalse(self.page.file_browser.upload_button.isEnabled())
        self.assertFalse(self.page.file_browser.sync_button.isEnabled())
        self.assertEqual(self.page.file_browser.tree.nodes, {})
        self.service.discover.return_value = [self.device]
        self.page.presence.timer.timeout.emit()
        self.complete()
        self.complete()
        self.assertEqual(self.page.current_device().state, 'device')
        self.assertTrue(self.page.file_browser.upload_button.isEnabled())
        self.assertIn(self.folder, self.page.file_browser.tree.nodes)
        self.page.on_leave()
        self.assertFalse(self.page.presence.timer.isActive())


if __name__ == '__main__':
    unittest.main()
