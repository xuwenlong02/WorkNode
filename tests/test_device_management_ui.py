"""Native widgets only: no WebEngine, devices, video agents or model calls."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import sys
from types import SimpleNamespace
from contextlib import nullcontext
from dataclasses import replace
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from PyQt6.QtCore import QPoint, QPointF, Qt
from PyQt6.QtGui import QColor, QImage
from PyQt6.QtTest import QTest
from ui.widgets.combo_box import ChoiceBox
from PyQt6.QtWidgets import QApplication, QLabel, QMessageBox
from core.devices import DeviceRef
from ui.device_manager import DeviceManagerPanel
from ui.components.device_mirror_panel import DeviceMirrorPanel, free_device_uitest
from ui.components.mirror_canvas import MirrorCanvas
from ui.components.screenshot_dialog import ScreenshotDialog
from core.devices.mirroring import Frame
from core.devices.mirroring.models import REASON_UITEST_OCCUPIED, MirrorEvent
from core.devices.mirroring.ownership import list_uitest_daemons

SHARED_DAEMON = 'uitest start-daemon singleness'


class OccupiedPhone:
    """假设备上的 uitest 守护进程：``kill`` 之后消失（``immortal`` 里的杀不掉）。"""

    def __init__(self, *daemons):
        self.daemons = dict(daemons)
        self.immortal = set()
        self.kills = []

    def shell(self, device, args, timeout=20):
        if args[0] == 'ps':
            return ('UID PID PPID C STIME TTY TIME CMD\n' + ''.join(
                f'shell {pid} 1 0 19:24:31 ? 00:00:03 {command}\n'
                for pid, command in self.daemons.items()))
        assert args[0] == 'kill', args
        self.kills.append(tuple(args))
        for pid in args[2:]:
            if pid not in self.immortal:
                self.daemons.pop(pid, None)
        return ''


def hypium_module(session):
    """把 ``hypium_session()`` 会看到的那张表换成给定的会话管理器。"""
    return patch.dict(sys.modules, {'core.ai_module.mcp.hypium_tool.driver_manager':
                                    SimpleNamespace(get_driver_manager=lambda: session)})


class DevicePageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.jobs = []
        def schedule(fn, success, failure=None, **_):
            self.jobs.append((fn, success, failure))
            return object()
        self.worker = patch('ui.components.device_mirror_panel.run_cpu', schedule)
        self.worker.start()
        self.addCleanup(self.worker.stop)
        self.service = Mock()
        self.service.operation.side_effect = lambda owner: nullcontext()
        self.service.paths.overrides.return_value = {}
        self.service.discovery_errors = {}
        self.service.leases.return_value = []
        self.device = DeviceRef('harmony', 'one')
        self.service.discover.return_value = [self.device, DeviceRef('android', 'two', state='unauthorized')]
        self.manager = Mock()
        self.manager.sessions.return_value = ()
        self.panel = DeviceMirrorPanel(service=self.service, manager=self.manager)
        self.addCleanup(self.panel.deleteLater)
        self.addCleanup(self.panel.shutdown)

    def refresh(self):
        self.panel.refresh_devices()
        fn, success, _ = self.jobs.pop(0)
        success(fn())

    def test_refresh_runs_off_thread_and_unauthorized_device_cannot_start(self):
        self.panel.refresh_devices()
        self.service.discover.assert_not_called()
        self.assertFalse(self.panel.refresh_button.isEnabled())
        fn, success, _ = self.jobs.pop(0)
        success(fn())
        self.assertEqual(self.panel.devices.count(), 2)
        self.assertTrue(self.panel.mirror_button.isEnabled())
        self.panel.devices.setCurrentIndex(1)
        self.assertFalse(self.panel.mirror_button.isEnabled())
        self.assertIn('unauthorized', self.panel.details.toPlainText())

    def test_capture_previews_session_image_before_saving_and_cleans_temporary_file(self):
        self.refresh()
        paths = []
        def screenshot(path):
            paths.append(Path(path))
            image = QImage(120, 240, QImage.Format.Format_RGB32)
            image.fill(QColor('green'))
            self.assertTrue(image.save(path, 'PNG'))
        session = Mock(device=self.device)
        session.screenshot.side_effect = screenshot
        self.panel._session = session
        self.panel.capture()
        session.screenshot.assert_not_called()
        fn, success, _ = self.jobs.pop(0)
        result = fn()
        self.assertFalse(paths[0].parent.exists())
        self.panel.devices.setCurrentIndex(1)  # Late results keep their original device.
        success(result)
        dialog, = self.panel.findChildren(ScreenshotDialog)
        self.addCleanup(dialog.close)
        self.assertEqual(dialog.image.size(), result.size())
        self.assertEqual(dialog.image.pixelColor(0, 0), QColor('green'))
        self.assertIn(self.device.serial, dialog.findChildren(QLabel)[0].text())
        self.assertIn('预览窗口', self.panel.status.text())
        self.service.acquire.assert_not_called()
        self.service.screenshot.assert_not_called()

    def test_capture_invalid_device_image_releases_lease_without_opening_preview(self):
        self.refresh()
        paths = []
        def screenshot(device, path):
            paths.append(Path(path))
            Path(path).write_bytes(b'invalid png')
        self.service.screenshot.side_effect = screenshot
        self.panel.capture()
        fn, _, failure = self.jobs.pop(0)
        with self.assertRaisesRegex(ValueError, '有效截图'):
            fn()
        failure('设备未返回有效截图')
        self.service.release.assert_called_once_with(self.service.acquire.return_value)
        self.assertFalse(paths[0].parent.exists())
        self.assertEqual(self.panel.findChildren(ScreenshotDialog), [])
        self.assertIn('有效截图', self.panel.status.text())

    def test_refresh_keeps_device_chosen_while_discovery_runs_and_updates_dropdown_labels(self):
        second = DeviceRef('android', 'second', '测试手机')
        self.service.discover.return_value = [self.device, second]
        self.refresh()
        self.panel.refresh_devices()
        self.panel.devices.setCurrentIndex(1)
        updated = DeviceRef('android', 'second', '测试手机（更新）')
        self.service.discover.return_value = [updated, self.device]
        fn, success, _ = self.jobs.pop(0)
        success(fn())
        self.assertEqual(self.panel.current_device(), updated)
        self.assertEqual(self.panel.devices.currentIndex(), 0)
        self.assertIn('测试手机（更新）', self.panel.devices.currentText())
        self.assertIn('Android · 已连接', self.panel.devices.currentText())
        self.assertEqual(self.panel.devices.itemData(0, Qt.ItemDataRole.ToolTipRole), 'second')
        self.assertEqual(self.panel.terminal.device, updated)

    def test_device_popup_opens_below_harmony_device_and_accepts_second_row_click(self):
        self.panel.show()
        picker = self.panel.devices
        self.addCleanup(picker.hidePopup)
        second = DeviceRef('android', 'two', 'Pixel 8')
        for devices in ([self.device], [self.device, second]):
            self.service.discover.return_value = devices
            self.refresh()
            self.assertIn('HarmonyOS', picker.currentText())
            QTest.mouseClick(picker, Qt.MouseButton.LeftButton,
                             pos=QPoint(picker.width() - 12, picker.height() // 2))
            view = picker.view()
            self.assertTrue(view.isVisible())
            self.assertGreaterEqual(view.window().y(), picker.mapToGlobal(picker.rect().bottomLeft()).y())
            row = view.visualRect(picker.model().index(len(devices) - 1, 0))
            self.assertTrue(view.viewport().rect().contains(row))
            if len(devices) == 1:
                QTest.keyClick(view, Qt.Key.Key_Escape)
        QTest.mouseMove(view.viewport(), row.center())
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=row.center())
        self.assertFalse(view.isVisible())
        self.assertEqual(self.panel.current_device(), second)
        self.assertEqual(self.panel.terminal.device, second)

    def test_disconnect_immediately_marks_offline_and_stale_poll_cannot_restore_connected(self):
        self.device = DeviceRef('harmony', '10.20.199.131:33449')
        self.service.discover.return_value = [self.device]
        self.refresh()
        self.panel.presence.refresh(False)
        stale_fn, stale_ok, _ = self.jobs.pop()
        stale = stale_fn()
        self.panel.disconnect_device()
        self.service.discover.return_value = []
        fn, ok, _ = self.jobs.pop()
        ok(fn())
        self.assertEqual(self.panel.current_device().key, self.device.key)
        self.assertEqual(self.panel.current_device().state, 'offline')
        self.assertIn('离线', self.panel.devices.currentText())
        self.assertIn('设备已断开', self.panel.status.text())
        for button in (self.panel.mirror_button, self.panel.capture_button, self.panel.install_button,
                       self.panel.read_info, self.panel.disconnect_button, self.panel.terminal.toggle):
            self.assertFalse(button.isEnabled())
        stale_ok(stale)
        self.assertEqual(self.panel.current_device().state, 'offline')
        self.assertEqual(len(self.jobs), 1)
        fn, ok, _ = self.jobs.pop()
        ok(fn())
        self.assertEqual(self.panel.current_device().state, 'offline')
        self.service.disconnect.assert_called_once_with(self.device, 'device-manager')

    def test_external_disconnect_stops_only_lost_device_and_clears_its_canvas(self):
        second = DeviceRef('android', 'second')
        self.service.discover.return_value = [self.device, second]
        self.panel.set_workspace('project-A')
        self.refresh()
        first_session = self._ready_session(self.device, 10)
        second_session = self._ready_session(second, 90)
        self.panel._sessions = {self.device.key:first_session, second.key:second_session}
        self.panel._selected()
        self.panel.on_show()
        self.service.discover.return_value = [second]
        self.panel.presence.timer.timeout.emit()
        fn, ok, _ = self.jobs.pop()
        ok(fn())
        self.assertEqual(self.panel.current_device().key, self.device.key)
        self.assertEqual(self.panel.current_device().state, 'offline')
        self.assertTrue(self.panel.canvas.image.isNull())
        self.assertFalse(self.panel.canvas.keyboard_enabled)
        first_session.stop.assert_called_once()
        second_session.stop.assert_not_called()
        self.assertFalse(self.panel.mirror_button.isEnabled())
        self.panel.on_leave()
        self.assertFalse(self.panel.presence.timer.isActive())

    def test_unchanged_poll_does_not_interrupt_input_or_disable_actions(self):
        self.refresh()
        self.panel.status.setText('保留当前任务结果')
        with patch.object(self.panel.interaction, 'bind') as bind, patch.object(self.panel.terminal, 'set_context') as context:
            self.panel.presence.refresh(False)
            self.assertTrue(self.panel.read_info.isEnabled())
            fn, ok, _ = self.jobs.pop()
            ok(fn())
        bind.assert_not_called()
        context.assert_not_called()
        self.assertEqual(self.panel.status.text(), '保留当前任务结果')

    def test_disconnected_android_stops_its_standalone_recording_without_mirror_session(self):
        android = DeviceRef('android', 'recording-device')
        self.service.discover.return_value = [android]
        self.refresh()
        recording = Mock()
        self.panel._recording = recording
        self.panel._record_device_key = android.key
        self.panel._devices_changed([], {}, False)
        recording.stop.assert_called_once()
        self.assertTrue(self.panel._record_stopping)
        self.assertEqual(self.panel.record_button.text(), '正在保存…')
        self.assertFalse(self.panel.record_button.isEnabled())
        self.panel._record_finished('', '设备已断开')
        self.assertEqual(self.panel._record_device_key, '')

    def test_discovery_failure_does_not_falsely_disconnect_and_reconnection_updates_without_starting_mirror(self):
        self.refresh()
        self.service.discover.return_value = []
        self.service.discovery_errors = {'harmony':'HDC timeout'}
        self.panel.presence.refresh(False)
        fn, ok, _ = self.jobs.pop()
        ok(fn())
        self.assertEqual(self.panel.current_device().state, 'device')
        self.assertIn('HDC timeout', self.panel.status.text())
        self.service.discovery_errors = {}
        self.panel.presence.refresh(False)
        fn, ok, _ = self.jobs.pop()
        ok(fn())
        self.assertEqual(self.panel.current_device().state, 'offline')
        self.service.discover.return_value = [self.device]
        self.panel.presence.refresh(False)
        fn, ok, _ = self.jobs.pop()
        ok(fn())
        self.assertEqual(self.panel.current_device().state, 'device')
        self.assertTrue(self.panel.mirror_button.isEnabled())
        self.assertIn('重新连接', self.panel.status.text())
        self.manager.start.assert_not_called()

    def test_mirror_picker_is_in_manager_header_and_hides_on_other_feature_tabs(self):
        root = DeviceManagerPanel(service=self.service, manager=self.manager)
        self.addCleanup(root.deleteLater)
        self.addCleanup(root.shutdown)
        mirror = root.open_mirroring()
        fn, success, _ = self.jobs.pop(0)
        success(fn())
        self.assertIsInstance(mirror.devices, ChoiceBox)
        self.assertTrue(root.header.isAncestorOf(mirror.devices))
        self.assertTrue(root.header.isAncestorOf(mirror.refresh_button))
        self.assertFalse(mirror.controls_panel.isAncestorOf(mirror.devices))
        self.assertFalse(mirror.device_selector.isHidden())
        root.return_home()
        self.assertTrue(mirror.device_selector.isHidden())
        with patch('ui.components.device_compare_page.DeviceComparePage.on_show'):
            comparison = root.open_comparison()
        self.assertTrue(mirror.device_selector.isHidden())
        self.assertEqual(comparison.devices.topLevelItemCount(), 2)
        self.assertIs(root.open_mirroring(), mirror)
        self.assertFalse(mirror.device_selector.isHidden())
        self.assertIs(mirror.current_device(), self.device)
        self.assertEqual(self.jobs, [])

    def test_mirror_callbacks_are_scoped_to_session_and_frames_are_coalesced(self):
        self.refresh()
        session = SimpleNamespace(id='current', device=self.device, mode='embedded', owner='project-A',
                                  state='streaming', latest_frame=None, stop=Mock(), send_input=Mock())
        self.manager.start.return_value = session
        self.panel.set_workspace('project-A')
        self.panel.start_mirror()
        self.assertEqual(self.manager.start.call_args.args[:2], (self.device, 'project-A'))
        frame = SimpleNamespace(width=2, height=1, stride=6, rgb=b'\x00\xff\x00' * 2)
        for i in range(100):
            self.panel._from_mirror(SimpleNamespace(kind='frame', session_id='current', frame=frame))
        self.panel._paint_frame()
        self.assertEqual(self.panel.canvas.image.width(), 2)
        self.panel._mirror_event(SimpleNamespace(kind='state', session_id='old', device_key='harmony:old', state='failed', message='stale'))
        self.assertIs(self.panel._session, session)
        self.panel._mirror_event(SimpleNamespace(kind='state', session_id='current', state='stopped', message='done'))
        self.assertIsNone(self.panel._session)
        self.assertTrue(self.panel.canvas.image.isNull())

    def test_workspace_close_stops_owned_session_and_late_result_is_ignored(self):
        self.panel.set_workspace('A')
        self.panel.close_workspace('A')
        self.assertEqual(self.panel._workspace, '')
        self.panel.refresh_devices()
        fn, success, failure = self.jobs.pop(0)
        self.panel.shutdown()
        with self.assertRaisesRegex(RuntimeError, '取消'):
            fn()
        failure('设备操作已取消')
        self.assertEqual(self.panel.devices.count(), 0)

    def test_canvas_letterbox_coordinates_and_invalid_frame_rejection(self):
        canvas = MirrorCanvas()
        canvas.resize(600, 600)
        canvas.set_frame(SimpleNamespace(width=200, height=100, stride=600, rgb=b'\0' * 60000))
        self.assertIsNone(canvas.device_point(QPointF(300, 100)))
        self.assertEqual(canvas.device_point(QPointF(300, 300)), (100, 50))
        with self.assertRaises(ValueError):
            canvas.set_frame(SimpleNamespace(width=80000, height=1, stride=240000, rgb=b''))
        canvas.deleteLater()

    def test_comparison_is_connected_to_shared_manager_and_project_lifecycle(self):
        root = DeviceManagerPanel(service=self.service, manager=self.manager)
        self.addCleanup(root.deleteLater)
        self.addCleanup(root.shutdown)
        self.assertEqual(root.pages, {})
        root.on_show()
        self.assertFalse(self.jobs)
        root.set_workspace('project-A')
        with patch('ui.components.device_compare_page.DeviceComparePage.on_show'):
            page = root.open_comparison()
        self.assertIs(page.manager, self.manager)
        self.assertEqual(page.owner, 'project-A')
        self.assertIs(root.tabs.currentWidget(), page)
        self.assertFalse(page.isWindow())
        root.return_home()
        self.assertIs(root.tabs.currentWidget(), root.home)
        self.assertFalse(page._closed)
        root.close_workspace('project-A')
        self.assertEqual(page.owner, 'device-manager')
        self.manager.stop_owner.assert_called_once_with('project-A')

    def test_preview_is_left_white_and_feature_controls_are_on_the_right(self):
        self.assertIs(self.panel.splitter.widget(0), self.panel.mirror_group)
        self.assertIs(self.panel.splitter.widget(1), self.panel.controls_panel)
        for button in (self.panel.mirror_button, self.panel.capture_button, self.panel.record_button):
            self.assertTrue(self.panel.controls_panel.isAncestorOf(button))
        self.assertEqual([self.panel.action_tabs.tabText(i) for i in range(self.panel.action_tabs.count())],
                     ['功能', '终端'])
        self.assertEqual(self.panel.action_tabs.currentIndex(), 0)
        self.assertTrue(self.panel.mirror_group.isAncestorOf(self.panel.input_panel))
        self.assertFalse(self.panel.controls_panel.isAncestorOf(self.panel.input_panel))
        self.assertIs(self.panel.input_panel.views.canvas, self.panel.canvas)
        self.assertIs(self.panel.input_panel.views.phone, self.panel.input_panel.phone)
        self.assertEqual(self.panel.canvas.grab().toImage().pixelColor(0, 0).name(), '#ffffff')

    def test_virtual_phone_stays_active_when_switching_sidebar_tabs(self):
        self.panel.on_show()
        self.assertTrue(self.panel.input_panel._active)
        self.panel.action_tabs.setCurrentIndex(1)
        self.assertTrue(self.panel.input_panel._active)
        self.panel.on_leave()
        self.assertFalse(self.panel.input_panel._active)
        self.assertFalse(hasattr(self.panel.input_panel,'timer'))

    def test_virtual_phone_and_sync_controls_are_hidden_until_the_first_frame(self):
        panel = self.panel.input_panel
        self.assertTrue(panel.phone.isHidden())
        self.assertTrue(panel.toolbar.isHidden())
        self.assertTrue(panel.hint.isHidden())
        session = self._ready_session(self.device,0)
        session.inspect_controls = Mock()
        session.latest_frame = None
        panel.bind(session)
        self.assertTrue(panel.phone.isHidden())
        session.latest_frame = Frame(2,1,6,b'\0'*6)
        panel.bind(session)
        self.assertFalse(panel.phone.isHidden())
        self.assertFalse(panel.toolbar.isHidden())
        self.assertTrue(panel.views.paired)
        panel.bind(None)
        self.assertTrue(panel.phone.isHidden())
        self.assertFalse(panel.views.paired)

    def test_hiding_virtual_device_enlarges_and_centers_live_preview(self):
        panel = self.panel.input_panel
        session = self._ready_session(self.device,0)
        session.inspect_controls = Mock()
        session.latest_frame = Frame(360,720,1080,b'\0'*(1080*720))
        self.panel.canvas.set_frame(session.latest_frame)
        panel.bind(session)
        self.panel.resize(1080,800)
        self.panel.show()
        self.addCleanup(self.panel.hide)
        self.app.processEvents()
        before = self.panel.canvas.image_rect()
        panel.phone_button.click()
        self.app.processEvents()
        canvas = self.panel.canvas
        after = canvas.image_rect()
        self.assertTrue(panel.phone.isHidden())
        self.assertFalse(panel.views.paired)
        self.assertFalse(panel.phone_button.isHidden())
        self.assertEqual(panel.phone_button.text(),'显示虚拟设备')
        self.assertEqual(canvas.geometry(),panel.views.rect())
        self.assertGreater(after.width()*after.height(),before.width()*before.height())
        self.assertAlmostEqual(after.center().x(),canvas.width()/2)
        self.assertAlmostEqual(after.center().y(),canvas.height()/2)
        self.assertAlmostEqual(after.width()/after.height(),.5)
        self.assertEqual(canvas.device_point(after.center()),(180,360))
        session.send_input.assert_not_called()
        session.inspect_controls.assert_not_called()

    def test_virtual_device_stays_hidden_across_session_rebind_and_can_be_restored(self):
        panel = self.panel.input_panel
        session = self._ready_session(self.device,0)
        session.inspect_controls = Mock()
        panel.bind(session)
        panel.phone_button.click()
        panel.bind(None)
        self.assertTrue(panel.toolbar.isHidden())
        panel.bind(session)
        self.assertTrue(panel.phone.isHidden())
        self.assertFalse(panel.toolbar.isHidden())
        panel.phone_button.click()
        self.assertFalse(panel.phone.isHidden())
        self.assertTrue(panel.views.paired)
        self.assertFalse(panel.refresh_button.isHidden())
        self.assertEqual(panel.phone_button.text(),'隐藏虚拟设备')

    def test_terminal_context_tracks_selection_without_starting_webengine(self):
        self.refresh()
        self.panel.devices.setCurrentIndex(1)
        self.assertEqual(self.panel.terminal.device.platform,'android')
        self.assertEqual(self.panel.terminal.terminals,{})
        self.assertFalse(self.panel.terminal.toggle.isEnabled())

    def test_shutdown_waits_for_owned_mirroring_process_cleanup(self):
        self.manager.sessions.return_value = (object(),)
        self.assertFalse(self.panel.shutdown())
        self.manager.sessions.return_value = ()
        self.assertTrue(self.panel.shutdown())

    def _ready_session(self, device, value):
        return SimpleNamespace(id=device.key, device=device, owner='project-A', state='streaming',
            mode='embedded', message='ready', latest_frame=Frame(2,1,6,bytes([value])*6),
            stop=Mock(), send_input=Mock())

    def test_wake_unlock_button_runs_the_session_action_and_shows_its_result(self):
        self.service.discover.return_value = [self.device]
        self.panel.set_workspace('project-A')
        self.refresh()
        self.assertFalse(self.panel.wake_button.isEnabled())
        session = self._ready_session(self.device, 10)
        session.wake_unlock = Mock(return_value='屏幕已唤醒并解锁')
        self.manager.sessions.return_value = (session,)
        self.panel.on_show()
        self.assertTrue(self.panel.wake_button.isEnabled())
        from PyQt6.QtWidgets import QGridLayout
        grid = self.panel.home.parentWidget().layout().itemAt(0)
        self.assertIsInstance(grid, QGridLayout)
        self.assertEqual(grid.getItemPosition(grid.indexOf(self.panel.wake_button)), (3, 0, 1, 2))
        self.assertEqual(grid.getItemPosition(grid.indexOf(self.panel.hover_button)), (4, 0, 1, 2))
        self.panel.wake_unlock()
        session.wake_unlock.assert_not_called()   # 设备 I/O 不在界面线程
        self.assertFalse(self.panel.wake_button.isEnabled(), '执行期间不能重复点击')
        self.assertIn('正在唤醒并解锁', self.panel.status.text())
        fn, success, _ = self.jobs.pop(0)
        success(fn())
        session.wake_unlock.assert_called_once_with()
        self.assertIn('屏幕已唤醒并解锁 · ' + self.device.serial, self.panel.status.text())
        self.assertTrue(self.panel.wake_button.isEnabled())
        # 失败原因原样显示在状态栏
        session.wake_unlock.side_effect = ValueError('屏幕没有唤醒，请在手机上按电源键')
        self.panel.wake_unlock()
        fn, _, failure = self.jobs.pop(0)
        with self.assertRaisesRegex(ValueError, '没有唤醒'):
            fn()
        failure('屏幕没有唤醒，请在手机上按电源键')
        self.assertIn('没有唤醒', self.panel.status.text())

    def test_single_device_preview_returns_after_navigation_and_workspace_change(self):
        self.service.discover.return_value = [self.device]
        self.panel.set_workspace('project-A')
        self.refresh()
        session = self._ready_session(self.device,10)
        self.manager.sessions.return_value = (session,)
        self.panel.on_show()
        self.assertIs(self.panel._session,session)
        self.panel.on_leave()
        self.panel.set_workspace('project-B')
        session.latest_frame = Frame(2,1,6,bytes([90])*6)
        self.panel.on_show()
        self.assertEqual(self.panel.devices.count(),1)
        self.assertIs(self.panel._session,session)
        self.assertEqual(self.panel.canvas.image.pixelColor(0,0).red(),90)
        self.assertEqual(self.panel.mirror_button.text(),'停止投屏')
        self.assertTrue(self.panel.canvas.keyboard_enabled)
        self.assertEqual(session.owner,'project-A')
        self.manager.start.assert_not_called()
        session.stop.assert_not_called()
        self.panel.close_workspace('project-B')
        session.stop.assert_not_called()
        self.panel.close_workspace('project-A')
        session.stop.assert_called_once()

    def test_show_restores_devices_from_running_sessions_before_discovery_finishes(self):
        session = self._ready_session(self.device,60)
        self.manager.sessions.return_value = (session,)
        self.panel.on_show()
        self.assertEqual(self.panel.current_device(),self.device)
        self.assertIs(self.panel._session,session)
        self.assertFalse(self.panel.canvas.image.isNull())
        self.assertEqual(self.panel.mirror_button.text(),'停止投屏')
        self.assertEqual(self.panel.devices.count(),1)
        self.manager.start.assert_not_called()

    def test_start_with_an_existing_session_restores_preview_without_creating_a_duplicate(self):
        self.service.discover.return_value = [self.device]
        self.refresh()
        session = self._ready_session(self.device,70)
        self.manager.sessions.return_value = (session,)
        self.manager.start.side_effect = RuntimeError('该设备已有投屏会话')
        self.panel.start_mirror()
        self.assertIs(self.panel._session,session)
        self.assertEqual(self.panel.canvas.image.pixelColor(0,0).red(),70)
        self.assertEqual(self.panel.mirror_button.text(),'停止投屏')
        self.manager.start.assert_not_called()

    def test_return_to_feature_tab_restores_existing_sessions_and_selected_device(self):
        root = DeviceManagerPanel(service=self.service,manager=self.manager)
        self.addCleanup(root.deleteLater)
        self.addCleanup(root.shutdown)
        root.set_workspace('project-A')
        mirror = root.open_mirroring()
        fn,success,_ = self.jobs.pop(0)
        success(fn())
        first = self._ready_session(self.device,10)
        second = self._ready_session(DeviceRef('harmony','second'),90)
        self.manager.sessions.return_value = (first,second)
        root.return_home()
        root.set_workspace('project-B')
        root.open_mirroring()
        self.assertIs(root.tabs.currentWidget(),mirror)
        self.assertEqual(mirror.current_device(),self.device)
        self.assertIs(mirror._session,first)
        self.assertEqual(mirror.devices.count(),3)  # Both sessions plus the discovered Android device.
        index = next(i for i,device in enumerate(mirror.available_devices()) if device.key == second.device.key)
        mirror.devices.setCurrentIndex(index)
        self.assertIs(mirror._session,second)
        self.assertEqual(mirror.canvas.image.pixelColor(0,0).red(),90)
        root.on_leave()
        root.on_show()
        self.assertIs(mirror._session,second)
        self.assertFalse(mirror.device_selector.isHidden())
        first.stop.assert_not_called()
        second.stop.assert_not_called()
        self.manager.start.assert_not_called()

    def test_session_created_by_another_view_during_start_is_attached(self):
        self.service.discover.return_value = [self.device]
        self.refresh()
        session = self._ready_session(self.device,80)
        def started_elsewhere(*args):
            self.manager.sessions.return_value = (session,)
            raise RuntimeError('该设备已有投屏会话')
        self.manager.start.side_effect = started_elsewhere
        self.panel.start_mirror()
        self.assertIs(self.panel._session,session)
        self.assertEqual(self.panel.canvas.image.pixelColor(0,0).red(),80)
        self.assertEqual(self.panel.mirror_button.text(),'停止投屏')
        self.assertNotIn('已有投屏会话',self.panel.status.text())
        self.manager.start.assert_called_once()
        session.stop.assert_not_called()

    def test_manager_session_replaces_stale_cache_and_old_stop_event_cannot_clear_it(self):
        self.service.discover.return_value = [self.device]
        self.refresh()
        old = self._ready_session(self.device,10)
        fresh = self._ready_session(self.device,90)
        old.id,fresh.id = 'previous','replacement'
        self.panel._sessions[self.device.key] = old
        self.manager.sessions.return_value = (fresh,)
        self.panel.on_show()
        self.panel._mirror_event(SimpleNamespace(kind='state',session_id=old.id,
            device_key=self.device.key,state='stopped',message='late stop'))
        self.assertIs(self.panel._session,fresh)
        self.assertEqual(self.panel.canvas.image.pixelColor(0,0).red(),90)
        self.assertEqual(self.panel.mirror_button.text(),'停止投屏')
        fresh.stop.assert_not_called()

    def test_actual_disconnect_still_stops_a_restored_session_owned_by_another_project(self):
        self.service.discover.return_value = [self.device]
        self.refresh()
        session = self._ready_session(self.device,50)
        self.manager.sessions.return_value = (session,)
        self.panel.set_workspace('project-B')
        self.panel.on_show()
        self.panel._devices_changed((),{},False)
        session.stop.assert_called_once()
        self.assertEqual(self.panel.current_device().state,'offline')
        self.assertIsNone(self.panel._session)
        self.assertTrue(self.panel.canvas.image.isNull())
        self.assertFalse(self.panel.canvas.keyboard_enabled)

    def test_stopped_and_failed_sessions_are_not_restored(self):
        stopped = self._ready_session(self.device,10)
        failed = self._ready_session(DeviceRef('harmony','failed'),20)
        stopped.state,failed.state = 'stopped','failed'
        self.manager.sessions.return_value = (stopped,failed)
        self.panel.on_show()
        self.assertIsNone(self.panel._session)
        self.assertEqual(self.panel.devices.count(),0)
        self.assertTrue(self.panel.canvas.image.isNull())

    def test_multiple_sessions_selection_and_stop_are_scoped_to_the_current_device(self):
        second = DeviceRef('android', 'second')
        self.service.discover.return_value = [self.device, second]
        self.panel.set_workspace('project-A')
        self.refresh()
        first_session = self._ready_session(self.device, 10)
        second_session = self._ready_session(second, 90)
        self.manager.start.side_effect = [first_session, second_session]
        self.panel.mirror_button.click()
        self.assertEqual(self.panel.mirror_button.text(), '停止投屏')
        self.panel.devices.setCurrentIndex(1)
        self.assertEqual(self.panel.mirror_button.text(), '启动投屏')
        first_session.stop.assert_not_called()
        self.panel.mirror_button.click()
        self.panel._selected()
        self.assertEqual(self.panel.canvas.image.pixelColor(0,0).red(),90)
        self.assertEqual(len(self.panel._sessions),2)
        self.assertTrue(self.manager.start.call_args.args[2]['android_embedded'])
        self.panel.devices.setCurrentIndex(0)
        self.assertEqual(self.panel.canvas.image.pixelColor(0,0).red(),10)
        self.panel.mirror_button.click()
        first_session.stop.assert_called_once()
        second_session.stop.assert_not_called()

    def test_recording_follows_original_session_when_preview_selection_changes(self):
        from core.devices.mirroring import MirrorEvent
        second = DeviceRef('android','second')
        self.service.discover.return_value = [self.device,second]
        self.panel.set_workspace('project-A')
        self.refresh()
        first_session = self._ready_session(self.device,10)
        second_session = self._ready_session(second,90)
        self.panel._sessions = {self.device.key:first_session,second.key:second_session}
        self.panel._selected()
        recording = Mock()
        self.panel._recording = recording
        self.panel._record_session_id = first_session.id
        self.panel.devices.setCurrentIndex(1)
        self.panel._from_mirror(MirrorEvent('frame',first_session.id,self.device.key,frame=first_session.latest_frame))
        self.panel._from_mirror(MirrorEvent('frame',second_session.id,second.key,frame=second_session.latest_frame))
        self.panel._paint_frame()
        self.assertEqual(self.panel.canvas.image.pixelColor(0,0).red(),90)
        self.assertEqual(recording.update_frame.call_args.args[0].pixelColor(0,0).red(),10)
        self.assertEqual(self.panel.record_button.text(),'停止录屏')
        self.panel.stop_mirror()
        recording.stop.assert_not_called()
        self.panel.record_button.click()
        recording.stop.assert_called_once()
        self.assertEqual(self.panel.record_button.text(),'正在保存…')
        self.assertFalse(self.panel.record_button.isEnabled())
        self.panel._record_finished('capture.mp4','')
        self.assertEqual(self.panel.record_button.text(),'开始录屏…')

    def test_card_home_reuses_independent_feature_tabs_and_back_preserves_sessions(self):
        root = DeviceManagerPanel(service=self.service,manager=self.manager)
        self.addCleanup(root.deleteLater)
        self.addCleanup(root.shutdown)
        with patch.object(DeviceMirrorPanel,'on_show'):
            root.cards['mirroring'].click()
            mirror = root.pages['mirroring']
            root.return_home()
            self.assertIs(root.tabs.currentWidget(),root.home)
            self.assertTrue(root.back_button.isHidden())
            self.manager.shutdown.assert_not_called()
            root.cards['mirroring'].click()
            self.assertIs(root.tabs.currentWidget(),mirror)
        with patch('ui.components.device_compare_page.DeviceComparePage.on_show'):
            comparison = root.open_comparison()
        self.assertIsNot(comparison,mirror)
        self.assertEqual([root.tabs.tabText(i) for i in range(root.tabs.count())],['首页','设备投屏','多设备对比'])
        comparison.router.enabled = True
        root.back_button.click()
        self.assertFalse(comparison.router.enabled)
        self.assertFalse(comparison._closed)

    def test_terminal_close_is_forwarded_to_owned_project(self):
        self.refresh()
        with patch.object(self.panel.terminal,'close_workspace') as close:
            self.panel.close_workspace('project-A')
        close.assert_called_once_with('project-A')

    # ---- 强制释放设备（设备 UITest 被占用，投屏起不来）----

    def answer(self, text):
        """替用户点确认框上的某个按钮（offscreen 下 exec 不会自己返回）；返回被问到的确认框。"""
        boxes=[]
        def press(box):
            boxes.append(box)
            next(button for button in box.buttons() if button.text()==text).click()
            return 0
        patcher=patch.object(QMessageBox,'exec',press)
        patcher.start()
        self.addCleanup(patcher.stop)
        return boxes

    def occupied(self, *daemons, daemon=SHARED_DAEMON):
        """刷新出一台鸿蒙设备，设备上有一个占着 UITest 的进程（PID 24396）。"""
        phone=OccupiedPhone(*daemons) if daemons else OccupiedPhone(('24396',daemon))
        self.service.discover.return_value=[self.device]
        self.service.shell.side_effect=phone.shell
        self.refresh()
        return phone

    def fail_with(self, message, reason=''):
        """当前投屏会话失败，界面上收到这条失败。"""
        session=self._ready_session(self.device,10)
        self.panel._session=session
        self.manager.sessions.return_value=(session,)
        self.panel._from_mirror(MirrorEvent('state',session.id,self.device.key,'failed',message,reason=reason))
        session.state='failed'   # 真会话在发出失败事件之前 state 就已经是 failed

    def test_force_release_is_a_button_for_an_idle_harmony_device(self):
        button=self.panel.uitest_release_button
        self.assertEqual(button.text(),'强制释放设备…')
        grid=self.panel.controls_panel.layout().itemAt(0)
        self.assertEqual(grid.getItemPosition(grid.indexOf(button)),(2,0,1,2))
        self.assertFalse(button.isEnabled(),'还没有设备')
        self.service.discover.return_value=[self.device,DeviceRef('android','two')]
        self.refresh()
        self.assertTrue(button.isEnabled())
        self.panel.devices.setCurrentIndex(1)
        self.assertFalse(button.isEnabled(),'uitest 占用是鸿蒙设备的事')
        self.panel.devices.setCurrentIndex(0)
        session=self._ready_session(self.device,10)
        self.manager.sessions.return_value=(session,)
        self.panel.on_show()
        self.assertFalse(button.isEnabled(),'投屏开着时不许结束投屏自己的进程')

    def test_force_release_lists_asks_then_stops_the_occupants(self):
        phone=self.occupied()
        boxes=self.answer('强制结束')
        self.panel.release_uitest()
        self.assertIn('正在检查设备 UITest 占用',self.panel.status.text())
        self.assertFalse(self.panel.uitest_release_button.isEnabled(),'执行期间不能重复点击')
        fn,success,_=self.jobs.pop(0)
        success(fn())
        box=boxes[0]
        self.assertEqual(box.windowTitle(),'设备 UITest 被占用')
        self.assertIn(self.device.serial,box.text())
        self.assertIn('DevEco 投屏或 Hypium/uitest 会话（PID 24396）',box.informativeText())
        self.assertIn('强制结束这些进程？正在进行的 UI 测试或 DevEco 投屏会被中断',box.informativeText())
        self.assertNotIn('WorkNode 自己上一次投屏',box.informativeText())
        self.assertEqual(sorted(button.text() for button in box.buttons()),['取消','强制结束'])
        self.assertEqual(phone.kills,[],'设备 I/O 不在界面线程：确认之后才去结束')
        self.assertIn('正在结束设备上的 UITest 进程',self.panel.status.text())
        fn,success,_=self.jobs.pop(0)
        success(fn())
        self.assertEqual(phone.kills,[('kill','-9','24396')])
        self.assertIn('已结束 1 个占用 UITest 的进程（DevEco 投屏或 Hypium/uitest 会话（PID 24396））',
                      self.panel.status.text())
        self.assertTrue(self.panel.uitest_release_button.isEnabled())
        self.manager.start.assert_not_called()  # 手动释放不自动起投屏

    def test_the_dialog_points_out_worknode_own_leftovers(self):
        own='uitest start-daemon singleness --extension-name libworknode_cast_00112233445566aa.z.so'
        self.occupied(('24396',SHARED_DAEMON),('24400',own))
        boxes=self.answer('强制结束')
        self.panel.release_uitest()
        fn,success,_=self.jobs.pop(0)
        success(fn())
        text=boxes[0].informativeText()
        self.assertEqual(text.count('• '),2)
        self.assertIn('UITest 扩展 libworknode_cast_00112233445566aa.z.so（PID 24400）',text)
        self.assertIn('是 WorkNode 自己上一次投屏没退干净留下的',text)

    def test_declining_leaves_the_device_alone(self):
        phone=self.occupied()
        boxes=self.answer('取消')
        self.panel.release_uitest(retry=True)
        fn,success,_=self.jobs.pop(0)
        success(fn())
        self.assertEqual(len(boxes),1)
        self.assertEqual(phone.kills,[])
        self.assertEqual(self.jobs,[])
        self.assertTrue(self.panel.uitest_release_button.isEnabled())
        self.manager.start.assert_not_called()

    def test_being_blocked_by_an_occupant_offers_to_release_and_start_again(self):
        phone=self.occupied()
        boxes=self.answer('强制结束并启动投屏')
        message=(f'设备 {self.device.serial} 的 UITest 正被占用：DevEco 投屏或 Hypium/uitest 会话（PID 24396）。'
                 '请等待或先停止对应测试/投屏，再启动 WorkNode 投屏；确认没有测试在跑，可用「强制释放设备」结束它。')
        self.fail_with(message,reason=REASON_UITEST_OCCUPIED)
        self.assertIn(message,self.panel.status.text())
        self.assertEqual(self.panel.mirror_button.text(),'启动投屏')
        fn,success,_=self.jobs.pop(0)
        success(fn())
        self.assertIn('强制结束后启动投屏？',boxes[0].informativeText())
        self.assertEqual(sorted(button.text() for button in boxes[0].buttons()),['取消','强制结束并启动投屏'])
        self.assertEqual(phone.kills,[])
        fn,success,_=self.jobs.pop(0)
        success(fn())
        self.assertEqual(phone.kills,[('kill','-9','24396')])
        self.assertIn('正在启动投屏',self.panel.status.text())
        self.manager.start.assert_called_once()  # 结束后自动重试

    def test_a_blocked_start_reported_by_the_bridge_offers_the_release_too(self):
        self.occupied()
        self.answer('强制结束并启动投屏')
        # 投屏桥接（Java）启动时自己复查到的占用没有结构化原因，只有同一句话
        self.fail_with(f'设备 {self.device.serial} 的 UITest 正被占用：UITest 扩展 perfmonitor_260608.so（PID 31）。'
                       '请等待或先停止对应测试/投屏，再启动 WorkNode 投屏。')
        self.assertEqual(len(self.jobs),1)

    def test_other_failures_do_not_offer_a_release(self):
        self.fail_with('HarmonyOS 投屏桥接提前退出',reason='')
        self.assertEqual(self.jobs,[])

    def test_nothing_to_release_just_starts_the_mirror(self):
        phone=self.occupied()
        phone.daemons.clear()
        boxes=self.answer('强制结束并启动投屏')
        self.panel.release_uitest(retry=True)
        fn,success,_=self.jobs.pop(0)
        success(fn())
        self.assertEqual(boxes,[],'没有占用就不弹确认框')
        self.manager.start.assert_called_once()
        self.panel._session=None
        self.panel.release_uitest()
        fn,success,_=self.jobs.pop(0)
        success(fn())
        self.assertIn('设备上没有占用 UITest 的进程',self.panel.status.text())
        self.assertEqual(self.manager.start.call_count,1)  # 手动释放不自动起投屏

    def test_occupants_that_survive_are_reported_and_the_mirror_is_not_retried(self):
        phone=self.occupied()
        phone.immortal.add('24396')
        self.answer('强制结束并启动投屏')
        self.panel.release_uitest(retry=True)
        fn,success,_=self.jobs.pop(0)
        success(fn())
        fn,success,_=self.jobs.pop(0)
        success(fn())
        self.assertEqual(phone.kills,[('kill','-9','24396')])
        self.assertIn('没能全部结束，设备上还占着：DevEco 投屏或 Hypium/uitest 会话（PID 24396）',
                      self.panel.status.text())
        self.manager.start.assert_not_called()

    def test_an_ai_run_in_this_process_blocks_the_release(self):
        phone=self.occupied()
        self.answer('强制结束')
        with hypium_module(SimpleNamespace(release=lambda:False)):
            self.panel.release_uitest()
            fn,success,_=self.jobs.pop(0)
            success(fn())
            fn,_,failure=self.jobs.pop(0)
            with self.assertRaisesRegex(RuntimeError,'AI 运行正在通过 hypium'):
                fn()
        failure('AI 运行正在通过 hypium 使用这台设备：等它结束或先停止 AI 运行，再强制释放')
        self.assertEqual(phone.kills,[])
        self.assertIn('AI 运行正在通过 hypium',self.panel.status.text())
        self.assertTrue(self.panel.uitest_release_button.isEnabled())

    def test_the_release_makes_this_process_hypium_session_let_go_first(self):
        phone=self.occupied()
        calls=[]
        session=SimpleNamespace(release=lambda:calls.append('release') or True)
        daemons=list_uitest_daemons(self.service,self.device)
        with hypium_module(session):
            result=free_device_uitest(self.service,self.device,daemons)
        self.assertEqual(calls,['release'])
        self.assertTrue(result.ok)
        self.assertEqual(phone.kills,[('kill','-9','24396')])
        self.assertEqual(phone.daemons,{})

    def test_a_process_that_never_loaded_hypium_does_not_import_it_for_the_release(self):
        self.occupied()
        with patch.dict(sys.modules):
            sys.modules.pop('core.ai_module.mcp.hypium_tool.driver_manager',None)
            daemons=list_uitest_daemons(self.service,self.device)
            self.assertTrue(free_device_uitest(self.service,self.device,daemons).ok)
            self.assertNotIn('core.ai_module.mcp.hypium_tool.driver_manager',sys.modules,
                             '独立投屏窗口为一个「有没有连接」的判断把整套 AI 模块拉起来不值当')

    def test_no_second_prompt_right_after_an_automatic_retry(self):
        self.occupied()
        self.answer('强制结束并启动投屏')
        self.fail_with('设备 one 的 UITest 正被占用：占着',reason=REASON_UITEST_OCCUPIED)
        fn,success,_=self.jobs.pop(0)
        success(fn())
        fn,success,_=self.jobs.pop(0)
        success(fn())
        retried=self.panel._session       # 自动重试起的新会话（manager.start 的桩）
        # 占用方立刻又把进程起回来了：重试又被拦，报错照常显示，但不再连着弹第二个确认框
        self.manager.sessions.return_value=()
        self.fail_with('设备 one 的 UITest 正被占用：又占着',reason=REASON_UITEST_OCCUPIED)
        self.assertIn('又占着',self.panel.status.text())
        self.assertEqual(self.jobs,[])
        self.assertIsNot(self.panel._session,retried)
        # 过了这一阵子再被拦，照常询问
        self.panel._uitest_retried_at=0
        self.fail_with('设备 one 的 UITest 正被占用：第三次',reason=REASON_UITEST_OCCUPIED)
        self.assertEqual(len(self.jobs),1)

    def test_release_is_ignored_while_a_device_job_runs_or_the_device_is_offline(self):
        phone=self.occupied()
        self.answer('取消')
        self.panel.release_uitest()
        self.assertFalse(self.panel.uitest_release_button.isEnabled(),'上一项还没做完')
        self.panel.release_uitest()
        self.assertEqual(len(self.jobs),1,'不叠加设备操作')
        fn,success,_=self.jobs.pop(0)
        success(fn())
        self.assertTrue(self.panel.uitest_release_button.isEnabled())
        self.panel._set_devices((replace(self.device,state='offline'),))
        self.assertFalse(self.panel.uitest_release_button.isEnabled())
        self.panel.release_uitest()
        self.assertEqual(self.jobs,[])
        self.assertEqual(phone.kills,[])


if __name__ == '__main__':
    unittest.main()
