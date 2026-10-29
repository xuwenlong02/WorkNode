"""Reviewable setup dialogs and transactional project configuration, no MCP launch."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6.QtCore import QCoreApplication, Qt, QTimer
from PyQt6.QtWidgets import QApplication, QDialog, QMessageBox
from core.ai_module import ai_config
from core.mcp_setup.sources import parse_setup_input
from core.mcp_setup.npm import resolve_npm_install
from ui.ai_config_dialog import AIConfigDialog
from ui.components.mcp_setup_dialog import McpSetupDialog
from ui.components.mcp_servers import McpServersPanel, server_description


class McpSetupUITests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='worknode-mcp-global-ui-')
        self.addCleanup(folder.cleanup)
        patcher = patch('core.ai_module.mcp_catalog.catalog_path', return_value=Path(folder.name)/'mcp.yaml')
        patcher.start()
        self.addCleanup(patcher.stop)
    @classmethod
    def setUpClass(cls):
        if QApplication.instance() is None:
            QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
        cls.app = QApplication.instance() or QApplication(['mcp-setup-test'])

    def dialog(self, **kwargs):
        dialog = McpSetupDialog(**kwargs)
        self.addCleanup(dialog.deleteLater)
        return dialog

    def test_paste_review_modify_and_add_does_not_execute_command(self):
        with patch('subprocess.Popen') as launch:
            dialog = self.dialog()
            dialog.source.setPlainText('npx -y context-mode')
            dialog.inspect()
            self.assertEqual(dialog.name.text(),'context-mode')
            self.assertEqual(dialog.target.text(),'npx')
            self.assertEqual(dialog.args.rows(),[['-y'],['context-mode']])
            dialog.name.setText('context-helper')
            dialog.accept()
            self.assertEqual(dialog.result(),QDialog.DialogCode.Accepted)
            self.assertEqual(dialog.entries[0]['name'],'context-helper')
            launch.assert_not_called()

    def test_global_install_review_copies_install_command_but_only_saves_selected_startup(self):
        discovery = resolve_npm_install('npm install -g @scope/package@next',
            lambda *_:dict(name='@scope/package',bin={'mcp-server':'server.js','helper':'helper.js'}))
        dialog = self.dialog(npm_resolver=lambda _:discovery)
        with patch('utils.async_worker.run_cpu') as worker, patch('subprocess.Popen') as launch:
            dialog.source.setPlainText('npm install -g @scope/package@next')
            dialog.inspect()
            fn, on_result, _ = worker.call_args.args
            on_result(fn())
            self.assertEqual(dialog.target.text(),'mcp-server')
            self.assertFalse(dialog.install_hint.isHidden())
            dialog.install_hint.copy_button.click()
            self.assertEqual(self.app.clipboard().text(),'npm install -g @scope/package@next')
            self.assertEqual(dialog.choices.item(1).checkState(),Qt.CheckState.Unchecked)
            dialog.choices.item(0).setCheckState(Qt.CheckState.Unchecked)
            dialog.choices.item(1).setCheckState(Qt.CheckState.Checked)
            dialog.choices.setCurrentRow(1)
            dialog.args.set_rows([['--stdio']])
            dialog.accept()
            self.assertEqual(dialog.entries,[dict(name='package',type='stdio',command='helper',args=['--stdio'])])
            launch.assert_not_called()

    def test_global_install_late_result_does_not_replace_new_input_and_failure_can_be_retried(self):
        discovery = dict(candidates=[dict(entry=parse_setup_input('actual-server')[0],install_command='npm install -g demo')])
        dialog = self.dialog(npm_resolver=lambda _:discovery)
        with patch('utils.async_worker.run_cpu') as worker:
            dialog.source.setPlainText('npm install -g demo')
            dialog.inspect()
            fn, on_result, _ = worker.call_args.args
            dialog.source.setPlainText('https://example.test/mcp')
            dialog.inspect()
            on_result(fn())
            self.assertEqual(dialog.kind.currentData(),'http')
            self.assertTrue(dialog.install_hint.isHidden())
            dialog.source.setPlainText('npm install -g demo')
            dialog.inspect()
            worker.call_args.args[2]('无法读取 npm 包信息')
            self.assertTrue(dialog.inspect_button.isEnabled())
            self.assertIn('无法读取',dialog.notice.text())
            self.assertFalse(dialog.add_button.isEnabled())

    def test_remote_authentication_and_edit_noop_preserve_exact_parameter_values(self):
        entries = [dict(name='local',type='stdio',command='python',args=['a b.py','','a\nb'],env={'VALUE':' a;b=c\nx '}),
                   dict(name='remote',type='http',url='https://example.test/mcp',headers={'Authorization':'Bearer value'})]
        for entry in entries:
            with self.subTest(entry=entry):
                dialog = self.dialog(entry=entry)
                dialog.accept()
                self.assertEqual(dialog.entries,[entry])
        self.assertNotIn('secret',server_description(dict(type='http',url='https://user:secret@example.test/mcp?token=secret')))

    def test_multi_server_checkboxes_and_duplicate_conflict_retain_the_form(self):
        dialog = self.dialog(existing=parse_setup_input('npx -y one'))
        dialog.source.setPlainText('{"mcpServers":{"one":{"command":"npx"},"two":{"command":"python"}}}')
        dialog.inspect()
        dialog.accept()
        self.assertEqual(dialog.result(),QDialog.DialogCode.Rejected)
        self.assertIn('同名',dialog.notice.text())
        dialog.choices.item(0).setCheckState(Qt.CheckState.Unchecked)
        dialog.choices.setCurrentRow(1)
        dialog.name.setText('renamed-two')
        dialog.accept()
        self.assertEqual([entry['name'] for entry in dialog.entries],['renamed-two'])

    def test_changing_source_invalidates_previous_recipe_and_late_network_reply(self):
        dialog = self.dialog()
        dialog.source.setPlainText('npx -y first')
        dialog.inspect()
        generation = dialog._generation
        dialog.source.setPlainText('new input not yet recognized')
        self.assertFalse(dialog.add_button.isEnabled())
        self.assertTrue(dialog.review.isHidden())
        dialog._discovered((generation,dict(candidates=[dict(entry=parse_setup_input('npx -y old')[0])],url='https://github.com/a/b')))
        self.assertFalse(dialog._candidates)
        generation = dialog._generation
        dialog.manual()
        dialog._discovered((generation,dict(candidates=[dict(entry=parse_setup_input('npx -y old')[0])],url='https://github.com/a/b')))
        self.assertEqual(dialog.name.text(),'my-mcp')

    def test_github_recipes_are_optional_and_alternatives_do_not_create_duplicates(self):
        dialog = self.dialog()
        candidates = [dict(entry=parse_setup_input('npx -y context-mode')[0],source='README',runtime='Node.js >=22.5.0'),
                      dict(entry=dict(name='context-mode',command='context-mode',type='stdio'),source='README')]
        dialog.set_candidates(candidates)
        self.assertEqual(dialog.choices.item(0).checkState(),Qt.CheckState.Checked)
        self.assertEqual(dialog.choices.item(1).checkState(),Qt.CheckState.Unchecked)
        dialog.accept()
        self.assertEqual(len(dialog.entries),1)

    def test_cancelled_or_invalid_dialog_never_mutates_the_service_list(self):
        panel = McpServersPanel()
        self.addCleanup(panel.deleteLater)
        original = parse_setup_input('npx -y existing')
        panel.set_servers(original)
        dialog = self.dialog(existing=original)
        dialog.source.setPlainText('npx -y added')
        dialog.inspect()
        panel._dialog_factory = lambda *args,**kwargs:dialog
        QTimer.singleShot(0,dialog.reject)
        panel.add()
        self.assertEqual(panel.servers(),original)
        panel.search.setText('absent')
        self.assertEqual(panel.servers(),original)
        self.assertFalse(panel.buttons['MCP测试'].isEnabled())

    def test_accepted_setup_enters_draft_and_save_discard_are_owned_by_ai_config(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(AIConfigDialog,'_start_ping_timer'), \
                patch.object(AIConfigDialog,'_refresh_archify_status'),patch('ui.components.ai_model_catalog.run_cpu'):
            host = AIConfigDialog(folder,initial_page='MCP')
            self.addCleanup(host.deleteLater)
            setup = self.dialog()
            setup.source.setPlainText('npx -y future-mcp')
            setup.inspect()
            host.mcp_servers_panel._dialog_factory = lambda *args,**kwargs:setup
            QTimer.singleShot(0,setup.accept)
            with patch('subprocess.Popen') as launch:
                host.mcp_servers_panel.add()
                self.assertTrue(host._dirty)
                self.assertFalse(Path(ai_config.project_config_path(folder)).exists())
                self.assertTrue(host._save_changes())
                launch.assert_not_called()
            self.assertEqual(ai_config.load_config(folder).mcp_servers[0]['name'],'future-mcp')
            with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):
                host.mcp_servers_panel.remove()
            self.assertTrue(host._dirty)
            host._changes.discard()
            self.assertEqual(host.mcp_servers_panel.servers()[0]['name'],'future-mcp')
            self.assertFalse(host._dirty)
            QDialog.done(host,QDialog.DialogCode.Rejected)

    def test_global_connection_is_unchecked_in_other_projects_and_project_selection_round_trips(self):
        from core.ai_module.mcp_catalog import edit_catalog, load_catalog
        entries = parse_setup_input('npx -y context-mode')
        with edit_catalog(entries, []):
            pass
        with tempfile.TemporaryDirectory() as first, tempfile.TemporaryDirectory() as second, \
                patch.object(AIConfigDialog,'_start_ping_timer'), patch.object(AIConfigDialog,'_refresh_archify_status'), \
                patch('ui.components.ai_model_catalog.run_cpu'):
            dialog = AIConfigDialog(first, initial_page='MCP')
            self.addCleanup(dialog.deleteLater)
            self.assertEqual(dialog.mcp_servers_panel.list.item(0).checkState(), Qt.CheckState.Unchecked)
            dialog.mcp_servers_panel.list.item(0).setCheckState(Qt.CheckState.Checked)
            self.assertTrue(dialog._changes.refresh())
            self.assertTrue(dialog._save_changes())
            self.assertEqual(ai_config.load_config(first).mcp_servers, entries)
            other = AIConfigDialog(second, initial_page='MCP')
            self.addCleanup(other.deleteLater)
            self.assertEqual(other.mcp_servers_panel.servers(), entries)
            self.assertEqual(other._mcp_collect(), [])
            self.assertEqual(other.mcp_servers_panel.list.item(0).checkState(), Qt.CheckState.Unchecked)
            self.assertEqual(load_catalog(), entries)

    def test_editing_an_unchecked_global_entry_is_dirty_and_discard_restores_it(self):
        from core.ai_module.mcp_catalog import edit_catalog, load_catalog
        entries = parse_setup_input('npx -y context-mode')
        with edit_catalog(entries, []):
            pass
        with tempfile.TemporaryDirectory() as folder, patch.object(AIConfigDialog,'_start_ping_timer'), \
                patch.object(AIConfigDialog,'_refresh_archify_status'),patch('ui.components.ai_model_catalog.run_cpu'):
            dialog = AIConfigDialog(folder, initial_page='MCP')
            self.addCleanup(dialog.deleteLater)
            dialog.mcp_servers_panel.set_servers([dict(entries[0], command='edited-command')], enabled=[], notify=True)
            self.assertEqual(dialog._mcp_collect(), [])
            self.assertTrue(dialog._changes.refresh())
            dialog._changes.discard()
            self.assertEqual(dialog.mcp_servers_panel.servers(), entries)
            self.assertEqual(load_catalog(), entries)
            self.assertFalse(dialog._changes.refresh())


if __name__ == '__main__':
    unittest.main()
