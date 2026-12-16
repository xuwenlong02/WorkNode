"""Exercise desktop approval without opening WebEngine, the network or a model."""
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import Mock, patch
from uuid import uuid4

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget, QMainWindow

from core.companion import settings as relay_settings
from core.companion.api import CompanionAPI
from core.companion.relay import Link
from ui.mobile_companion import DESCRIPTION, CompanionDialog
from ui.main_window import MainWindow

KEY = 'k' * 43


def rows(listing):
    """Titles of the pickable rows; an empty list shows one placeholder row that cannot be picked."""
    return [listing.item(index).text() for index in range(listing.count()) if listing.item(index).flags()]


def line(listing, index):
    return listing.item(index).data(DESCRIPTION)


class FakeConnector:
    """Stands in for the relay link: records start/stop and reports whatever link it is given."""

    def __init__(self, settings, api):
        self.settings, self.api = settings, api
        self.link = Link('online', '已连接中转')
        self.started = self.stopped = 0

    def start(self):
        self.started += 1

    def stop(self):
        self.stopped += 1
        self.link = Link('stopped', '已断开')


class ApprovalTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['mobile-companion-test'])

    def setUp(self):
        self.directory = self.enterContext(TemporaryDirectory())
        # The dialog's API keeps accounts in the shared state folder by default; keep them in the test folder.
        self.enterContext(patch('core.companion.accounts.ACCOUNTS_FILE', Path(self.directory) / 'accounts.json'))
        # Counting plan steps normally runs on a background thread; here it is called by hand so it can be checked.
        self.enterContext(patch("ui.mobile_companion.run_cpu"))
        self.path = Path(self.directory).resolve() / 'demo'
        (self.path / '.worknode').mkdir(parents=True)
        (self.path / '.worknode' / 'schedule.md').write_text('# 计划\n', encoding='utf-8')
        self.host = QWidget()
        self.panel = SimpleNamespace(_project=SimpleNamespace(local_path=str(self.path)),
                                     _any_run_alive=lambda: False, start_companion_task=Mock(return_value='test-run'))
        self.host._project_dir = lambda _name: str(self.path)
        self.host._active_workspace = lambda: SimpleNamespace(key=str(self.path), panel=self.panel)
        self.host.open_project = Mock()
        self.host.switch_page = Mock()
        self.host.ensure_ai_output_visible = Mock()
        self.made = []

        def connector(settings, api):
            link = FakeConnector(settings, api)
            self.made.append(link)
            return link

        self.connector = connector

    @contextmanager
    def opened(self):
        """A dialog whose relay link is fake; relay values are really parsed but never saved to disk."""
        with patch('ui.mobile_companion.load_settings', return_value=SimpleNamespace(workspace_dir=self.directory)), \
             patch('ui.mobile_companion.APP_ROOT', Path(self.directory)), \
             patch('ui.mobile_companion.relay_settings') as relay, \
             patch('ui.mobile_companion.RelayConnector', self.connector):
            relay.load.return_value = None
            relay.should_connect.return_value = False
            relay.parse.side_effect = relay_settings.parse
            relay.service_url.side_effect = relay_settings.service_url
            relay.load_shared_projects.return_value = set()
            relay.save_shared_projects.side_effect = lambda paths: None
            dialog = CompanionDialog(self.host)
            try:
                yield dialog, relay
            finally:
                dialog.disable()

    def connect(self, dialog, key=KEY):
        dialog.projects.item(0).setCheckState(Qt.CheckState.Checked)
        dialog.address.setText('1.2.3.4')
        dialog.key.setText(key)
        dialog.toggle.click()

    def test_startup_restores_in_background_and_only_manual_disconnect_disables_it(self):
        with patch('ui.mobile_companion.load_settings', return_value=SimpleNamespace(workspace_dir=self.directory)), \
             patch('ui.mobile_companion.APP_ROOT', Path(self.directory)), \
             patch('core.companion.settings.FILE', Path(self.directory) / 'relay.json'), \
             patch('core.companion.settings.SHARED_FILE', Path(self.directory) / 'shared.json'), \
             patch('ui.mobile_companion.RelayConnector', self.connector):
            self.host._mobile_companion = lambda: MainWindow._mobile_companion(self.host)
            try:
                # First startup needs configuration and does not construct a dialog.
                MainWindow._restore_mobile_companion(self.host)
                self.assertNotIn('_companion_dialog', self.host.__dict__)
                dialog = self.host._mobile_companion()
                self.connect(dialog)
                self.assertTrue(relay_settings.should_connect())
                dialog.close()  # Closing only the settings window keeps the live link.
                self.assertEqual(self.made[-1].stopped, 0)
                dialog.disable()  # Normal application shutdown preserves intent.
                self.assertTrue(relay_settings.should_connect())
                del self.host._companion_dialog
                MainWindow._restore_mobile_companion(self.host)
                restored = self.host._companion_dialog
                self.assertIsNotNone(restored._api)
                self.assertFalse(restored.isVisible())
                self.assertEqual(restored.projects.item(0).checkState(), Qt.CheckState.Checked)
                MainWindow._restore_mobile_companion(self.host)
                self.assertEqual(len(self.made), 2)  # Repeated restoration never duplicates a connector.
                restored.toggle.click()
                self.assertFalse(relay_settings.should_connect())
                restored.disable()
                del self.host._companion_dialog
                MainWindow._restore_mobile_companion(self.host)
                self.assertNotIn('_companion_dialog', self.host.__dict__)
                self.assertEqual(len(self.made), 2)
                reconnected = self.host._mobile_companion()
                self.assertIsNone(reconnected._api)
                reconnected.toggle.click()
                self.assertTrue(relay_settings.should_connect())
                self.assertEqual(len(self.made), 3)
            finally:
                for child in self.host.findChildren(CompanionDialog):
                    child.disable()

    def test_first_main_window_show_runs_startup_restoration_once(self):
        class StartupWindow(MainWindow):
            def __init__(self):
                QMainWindow.__init__(self)
                self.menu_list = SimpleNamespace(setCurrentRow=Mock())
                self._restore_startup_project = Mock()
                self._restore_mobile_companion = Mock()

            def closeEvent(self, event):
                event.accept()

        window = StartupWindow()
        try:
            window.show()
            self.app.processEvents()
            window._restore_startup_project.assert_called_once()
            window._restore_mobile_companion.assert_called_once()
            window.hide()
            window.show()
            self.app.processEvents()
            window._restore_mobile_companion.assert_called_once()
        finally:
            window.close()

    def test_lists_use_the_shared_two_line_rows_with_a_placeholder_when_empty(self):
        with self.opened() as (dialog, _relay):
            # Projects: bold name on the first line, how far the plan has got on the second.
            self.assertEqual((rows(dialog.projects), dialog.summary.text()), (['demo'], '已勾选 0 个项目'))
            self.assertEqual(line(dialog.projects, 0), '')
            dialog.projects.item(0).setCheckState(Qt.CheckState.Checked)
            self.assertEqual(dialog.summary.text(), '已勾选 1 个项目')
            for counted, text in (({self.path: (0, 1)}, '0/1 个步骤完成'), ({self.path: (2, 2)}, '2/2 个步骤完成'),
                                  ({}, '暂无计划步骤')):
                dialog._show_progress(counted)
                self.assertEqual(line(dialog.projects, 0), text)
            for listing, title in ((dialog.inbox, '没有待确认的任务'), (dialog.applications, '没有等待同意的申请'),
                                   (dialog.accounts, '还没有同意过账号')):
                dialog._refresh()
                self.assertEqual((rows(listing), listing.item(0).text(), bool(listing.item(0).flags())),
                                 ([], title, False), listing.accessibleName())
                self.assertTrue(listing.item(0).data(DESCRIPTION))   # the placeholder explains itself on the second line

    def test_only_an_explicit_desktop_action_dispatches_and_records_result(self):
        ctx = self.host._active_workspace()
        output_target = SimpleNamespace(_append_log=[('html', '<p>Windows live card</p>')])
        ctx.run = lambda _run_id: SimpleNamespace(target=output_target)
        self.host._active_workspace = lambda: ctx
        with self.opened() as (dialog, relay):
            self.assertEqual((dialog.status.text(), dialog.toggle.text()), ('未连接', '连接'))
            self.connect(dialog)
            link, = self.made
            self.assertEqual((link.started, link.settings.port, link.settings.address), (1, 8443, '1.2.3.4'))
            relay.save.assert_called_once_with(link.settings)
            self.assertIs(dialog._api, link.api)
            self.assertIsInstance(dialog._api, CompanionAPI)
            self.assertEqual(dialog.toggle.text(), '断开')
            self.assertFalse(dialog.key.isEnabled())
            self.assertIn('手机 App 里填：https://1.2.3.4:8443', dialog.status.text())
            api = dialog._api
            project = api.projects.snapshots()[0]['id']
            key = str(uuid4())
            api.requests.submit(key, project, '只检查进度', 'alice')
            dialog._refresh()
            self.assertEqual(dialog.tabs.tabText(0), '手机任务 (1)')
            self.assertEqual((rows(dialog.inbox), line(dialog.inbox, 0)), (['只检查进度'], '提交人 alice · demo'))
            self.assertEqual(dialog.inbox.item(0).toolTip(), '只检查进度')
            self.assertEqual(dialog.inbox.currentRow(), 0)
            self.assertEqual(dialog.prompt.toPlainText(), '只检查进度')
            self.assertTrue(dialog.approve.isEnabled())
            self.panel.start_companion_task.assert_not_called()
            dialog.approve.click()
            self.host.open_project.assert_called_once_with('demo', initialize_ai=False)
            self.panel.start_companion_task.assert_called_once()
            self.assertIs(dialog._documents.output_views[key], output_target)
            self.assertEqual(api.requests.snapshots('alice')[0]['state'], 'running')
            prompt, finished = self.panel.start_companion_task.call_args.args
            self.assertEqual(prompt, '只检查进度')
            callbacks = self.panel.start_companion_task.call_args.kwargs
            callbacks['on_output']('正在检查\n', 'assistant')
            callbacks['on_result']('全部检查通过')
            finished(0, '')
            detail = api.requests.detail(key, 'alice')
            self.assertEqual((detail['logs'], detail['conclusion']), ('正在检查\n', '全部检查通过'))
            dialog._refresh()
            self.assertEqual(api.requests.snapshots('alice')[0]['state'], 'finished')
            self.assertEqual((rows(dialog.inbox), dialog.tabs.tabText(0)), ([], '手机任务'))
            self.assertFalse(dialog.approve.isEnabled())
            # Refusing is the other desktop action; the phone sees its request as rejected.
            api.requests.submit(str(uuid4()), project, '另一个任务', 'alice')
            dialog._refresh()
            dialog.inbox.setCurrentRow(0)
            dialog.reject.click()
            self.assertEqual(api.requests.snapshots('alice')[0]['state'], 'rejected')
            dialog.disable()
            self.assertEqual((link.stopped, dialog.toggle.text(), dialog._api), (1, '连接', None))

    def test_phone_ai_options_are_reviewable_and_forwarded_and_config_saves_do_not_run_ai(self):
        from core.ai_module import ai_config

        options = {'provider': 'chatgpt', 'model': 'phone-model', 'effort': 'high'}
        with self.opened() as (dialog, _relay):
            self.connect(dialog)
            api = dialog._api
            project = api.projects.snapshots()[0]['id']
            key = str(uuid4())
            api.requests.submit(key, project, '分析', 'alice', run_options=options)
            dialog._refresh()
            self.assertIn('phone-model', dialog.prompt.toPlainText())
            dialog.approve.click()
            self.assertEqual(self.panel.start_companion_task.call_args.kwargs['run_options'], options)
            self.panel.start_companion_task.reset_mock()
            key = str(uuid4())
            api.requests.submit(key, project, '更新项目 AI 配置', 'alice', run_options=options, kind='ai_config')
            dialog._refresh()
            self.assertIn('保存项目 AI 配置', dialog.prompt.toPlainText())
            dialog.approve.click()
            self.panel.start_companion_task.assert_not_called()
            self.assertEqual(api.requests.detail(key, 'alice')['state'], 'finished')
            saved = ai_config.load_config(str(self.path))
            self.assertEqual(saved.service_profiles['chatgpt']['model'], 'phone-model')

    def test_start_companion_task_passes_phone_choices_to_the_real_dispatcher(self):
        from ui.start_work import StartWorkPanel

        options = {'provider': 'chatgpt', 'model': 'phone-model', 'effort': 'high'}
        panel = SimpleNamespace(_project=self.panel._project, _any_run_alive=lambda: False,
                                _build_system_prompt=Mock(return_value='system'),
                                _dispatch_ai_run=Mock(return_value='run'), ai_output_signal=Mock())
        self.assertEqual(StartWorkPanel.start_companion_task(panel, '检查', Mock(), run_options=options), 'run')
        self.assertEqual(panel._dispatch_ai_run.call_args.kwargs['run_options_override'], options)
        self.assertEqual(panel._build_system_prompt.call_args.kwargs['run_options'], options)

    def test_a_long_task_shows_its_first_line_and_keeps_the_whole_text(self):
        with self.opened() as (dialog, _relay):
            self.connect(dialog)
            text = '检查登录页在弱网下的表现\n\n只分析，不改文件。\n再看一遍超时提示。'
            dialog._api.requests.submit(str(uuid4()), dialog._api.projects.snapshots()[0]['id'], text, 'zhangsan')
            dialog._refresh()
            self.assertEqual((rows(dialog.inbox), line(dialog.inbox, 0)), (['检查登录页在弱网下的表现'], '提交人 zhangsan · demo'))
            dialog.inbox.setCurrentRow(0)
            self.assertEqual((dialog.prompt.toPlainText(), dialog.inbox.item(0).toolTip()), (text, text))

    def test_project_selection_is_saved_and_accounts_are_visible_before_connection(self):
        with self.opened() as (dialog, relay):
            dialog.projects.item(0).setCheckState(Qt.CheckState.Checked)
            relay.save_shared_projects.assert_called()
            dialog._accounts.apply('alice', 'password-123')
            dialog._refresh()
            self.assertEqual(rows(dialog.applications), ['alice'])
            dialog.disable()
            self.assertEqual(rows(dialog.accounts), [])

    def test_copy_address_has_no_key_and_closing_keeps_the_connection(self):
        with self.opened() as (dialog, _relay):
            # Patch the clipboard: the test must not replace the user's contents.
            with patch('ui.mobile_companion.QApplication.clipboard') as get_clipboard:
                self.connect(dialog)
                self.assertTrue(dialog.phone_address.isReadOnly())
                dialog.copy_address.click()
                get_clipboard.return_value.setText.assert_called_once_with('https://1.2.3.4:8443')
            dialog.show()
            dialog.close_button.click()
            self.assertFalse(dialog.isVisible())
            self.assertEqual(self.made[0].stopped, 0)
            self.assertIsNotNone(dialog._api)

    def test_bad_relay_values_keep_the_dialog_disconnected(self):
        with self.opened() as (dialog, _relay):
            self.connect(dialog, key='too-short')
            self.assertIn('key 不正确', dialog.status.text())
            self.assertEqual((self.made, dialog._api, dialog.toggle.text()), ([], None, '连接'))
            self.connect(dialog)
            link, = self.made
            self.assertEqual(link.settings.service_url, 'https://1.2.3.4:8443')
            dialog.toggle.click()   # 断开
            self.assertEqual((dialog._api, dialog.toggle.text(), link.stopped), (None, '连接', 1))
            dialog.address.setText('relay.example.com/path')
            dialog.toggle.click()
            self.assertEqual((len(self.made), dialog._api), (1, None))
            self.assertIn('服务器地址只填域名或 IP', dialog.status.text())

    def test_a_failed_save_is_reported_instead_of_escaping_the_slot(self):
        # PyQt aborts the process on an exception inside a slot, so a full disk must surface as a message.
        with self.opened() as (dialog, _relay):
            self.connect(dialog)
            dialog._api.accounts.apply('alice', 'password-123')
            dialog._refresh()
            dialog.applications.setCurrentRow(0)
            with patch.object(dialog._api.accounts, 'decide', side_effect=OSError('disk full')), \
                 patch('ui.mobile_companion.QMessageBox.warning', return_value=QMessageBox.StandardButton.Ok) as warning:
                dialog.allow.click()
            warning.assert_called_once()
            self.assertIn('disk full', warning.call_args.args[2])
            self.assertEqual(len(dialog._api.accounts.pending()), 1)

    def test_applications_wait_for_a_click_and_removal_ends_the_account(self):
        with self.opened() as (dialog, _relay):
            self.connect(dialog)
            accounts = dialog._api.accounts
            accounts.apply('alice', 'password-123', '我是张三')
            accounts.apply('bob', 'bob-password-1')
            dialog._refresh()
            self.assertEqual(dialog.tabs.tabText(1), '账号申请 (2)')
            self.assertIn('2 个账号申请', dialog.status.text())
            self.assertEqual(rows(dialog.applications), ['alice', 'bob'])
            self.assertTrue(line(dialog.applications, 0).startswith('申请于 ') and line(dialog.applications, 0).endswith(' · 我是张三'))
            self.assertTrue(line(dialog.applications, 1).startswith('申请于 ') and '·' not in line(dialog.applications, 1))
            self.assertFalse(dialog.allow.isEnabled())
            dialog.applications.setCurrentRow(0)
            dialog.allow.click()
            self.assertEqual([item.username for item in accounts.approved()], ['alice'])
            self.assertIn('已同意 alice', dialog.status.text())
            self.assertEqual((rows(dialog.applications), dialog.tabs.tabText(1)), (['bob'], '账号申请 (1)'))
            dialog.applications.setCurrentRow(0)
            dialog.deny.click()
            self.assertEqual([item.username for item in accounts.approved()], ['alice'])
            self.assertEqual((rows(dialog.applications), dialog.tabs.tabText(1)), ([], '账号申请'))

            dialog.tabs.setCurrentIndex(2)
            dialog.accounts.setCurrentRow(0)
            self.assertEqual((rows(dialog.accounts), line(dialog.accounts, 0)[:4]), (['alice'], '同意于 '))
            with patch('ui.mobile_companion.QMessageBox.question', return_value=QMessageBox.StandardButton.No):
                dialog.remove.click()
            self.assertEqual(len(accounts.approved()), 1)
            with patch('ui.mobile_companion.QMessageBox.question', return_value=QMessageBox.StandardButton.Yes):
                dialog.remove.click()
            self.assertEqual((accounts.approved(), rows(dialog.accounts)), ([], []))
            self.assertIn('已移除账号 alice', dialog.status.text())
            self.assertEqual(dialog.tabs.tabText(2), '已有账号')
            dialog.disable()

    def test_refreshing_keeps_the_selected_row_and_saved_values_prefill_the_form(self):
        with self.opened() as (dialog, relay):
            relay.load.return_value = relay_settings.RelaySettings('relay.example.com', 8450, KEY)
            again = CompanionDialog(self.host)
            self.addCleanup(again.disable)
            self.assertEqual((again.address.text(), again.port.value(), again.key.text()), ('relay.example.com', 8450, KEY))
            relay.load.return_value = relay_settings.RelaySettings('127.0.0.1', 8787, KEY, secure=False)
            local = CompanionDialog(self.host)
            self.addCleanup(local.disable)
            self.assertEqual(local.address.text(), 'http://127.0.0.1')   # a plain loopback relay comes back plain
            self.connect(dialog)
            project = dialog._api.projects.snapshots()[0]['id']
            for prompt in ('第一条', '第二条', '第三条'):
                dialog._api.requests.submit(str(uuid4()), project, prompt, 'alice')
            dialog._refresh()
            dialog.inbox.setCurrentRow(1)
            self.assertEqual(dialog.prompt.toPlainText(), '第二条')
            for _ in range(3):
                dialog._refresh()
            self.assertEqual((dialog.inbox.currentRow(), dialog.prompt.toPlainText()), (1, '第二条'))
            dialog.disable()
            again.disable()
            local.disable()


if __name__ == '__main__':
    import unittest
    unittest.main()
