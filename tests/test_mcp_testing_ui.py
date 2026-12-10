"""Native widget tests with an injected preview; never instantiate WebEngine."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from copy import deepcopy
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import Mock,patch
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QWidget,QPushButton,QMessageBox
from core.ai_module.ai_config import AIProjectConfig
from core.mcp_testing.store import identity,load_cases,save_cases
from ui.components.mcp_parameter_form import ParameterEditor
from ui.mcp_test_dialog import McpTestDialog
from ui.ai_config_dialog import AIConfigDialog


def config():
    result = AIProjectConfig(mcp_servers=[dict(name='future',type='stdio',command='never-executed')])
    for field in ('enable_hypium','enable_harmony_docs','enable_user_tool','enable_ask_user','enable_actions','enable_history','enable_code_analysis','enable_agent_memory'):
        setattr(result,field,False)
    return result


OPERATION = dict(name='new_tool',kind='tool',description='A discovered interface',inputSchema={'type':'object',
    'properties':{'query':{'type':'string','minLength':1},'limit':{'type':'integer','default':8},
                  'choice':{'type':'string','enum':['sdk','official']},'options':{'type':'object'}},'required':['query']})


class Preview(QWidget):
    def set_markdown(self,text):
        self.markdown = text


class Session:
    def __init__(self,target,notify):
        self.target,self.notify = target,notify
        self.done = threading.Event()
        self.commands = []
        self.stopped = False
    def start(self): pass
    def submit(self,command): self.commands.append(deepcopy(command))
    def stop(self): self.stopped = True
    def cancel(self): self.cancelled = True


class McpUiTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(prefix='worknode-mcp-test-ui-')
        self.addCleanup(folder.cleanup)
        patcher = patch('core.ai_module.mcp_catalog.catalog_path', return_value=Path(folder.name)/'catalog.yaml')
        patcher.start()
        self.addCleanup(patcher.stop)

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def dialog(self,folder):
        dialog = McpTestDialog(folder,config(),preview_factory=Preview,session_factory=Session)
        def close():
            if dialog.session:
                dialog.session.done.set()
            dialog.done(0)
            dialog.deleteLater()
        self.addCleanup(close)
        dialog.toggle_connection()
        dialog._event((dialog._generation,dict(kind='catalog',operations=[deepcopy(OPERATION)],connection={'protocolVersion':'fixture'})))
        return dialog

    def test_dynamic_fields_json_fallback_required_parameters_and_complex_objects(self):
        editor = ParameterEditor()
        self.addCleanup(editor.deleteLater)
        editor.set_case(OPERATION,{'arguments':{'limit':8,'extra':['kept']}})
        self.assertFalse(editor.form.fields['query'][0].isChecked())
        editor.form.fields['query'][0].setChecked(True)
        editor.form.fields['query'][1].setText('Button')
        self.assertEqual(editor.case()['arguments'],{'limit':8,'query':'Button','extra':['kept']})
        editor.setCurrentIndex(1)
        editor.json.setPlainText('{"query":"中文","options":{"nested":[true,2]},"unknown":null}')
        editor.setCurrentIndex(0)
        self.assertEqual(editor.case()['arguments']['options'],{'nested':[True,2]})
        self.assertIsNone(editor.case()['arguments']['unknown'])
        editor.setCurrentIndex(1)
        editor.json.setPlainText('not JSON')
        editor.setCurrentIndex(0)
        self.assertEqual(editor.currentIndex(),1)
        self.assertEqual(editor.json.toPlainText(),'not JSON')

    def test_discovery_batch_current_report_and_case_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            dialog = self.dialog(folder)
            self.assertEqual(dialog.interfaces.topLevelItemCount(),1)
            self.assertEqual(dialog._selected['name'],'new_tool')
            dialog.editor.form.fields['query'][0].setChecked(True)
            dialog.editor.form.fields['query'][1].setText('TextInput')
            dialog.check_all(True)
            dialog.run()
            self.assertIs(dialog.result_tabs.currentWidget(),dialog.preview)
            command = dialog.session.commands[-1]
            self.assertEqual(command['cases'][0][1]['arguments']['query'],'TextInput')
            self.assertFalse(dialog.editor.isEnabled())
            dialog._event((dialog._generation,dict(kind='result',record=dict(name='new_tool',status='通过',message='fixture'))))
            dialog._event((dialog._generation,dict(kind='idle')))
            dialog.render_report()
            self.assertIn('# MCP 接口测试报告',dialog.preview.markdown)
            self.assertIn('通过',dialog.preview.markdown)
            dialog.save()
            saved = load_cases(folder)[identity('future',OPERATION)]
            self.assertEqual(saved['arguments']['query'],'TextInput')
            self.assertTrue(saved['enabled'])
            dialog.run(contract=True)
            self.assertTrue(dialog.session.commands[-1]['contract'])

    def test_usage_shows_the_same_default_or_unsaved_prompt_without_connecting(self):
        from core.ai_module.ai_config import resolve_mcp_prompt
        with tempfile.TemporaryDirectory() as folder:
            cfg = config()
            cfg.enable_harmony_docs = True
            dialog = McpTestDialog(folder,cfg,selected='harmony_docs',preview_factory=Preview,session_factory=Session)
            self.addCleanup(dialog.deleteLater)
            self.assertIs(dialog.result_tabs.currentWidget(),dialog.usage)
            self.assertIsNone(dialog.session)
            self.assertIn(resolve_mcp_prompt('harmony_docs'),dialog.usage.toPlainText())
            cfg.mcp_prompts = {'harmony_docs':'未保存的使用指引：先核对项目 SDK，再按行读取。'}
            draft = McpTestDialog(folder,cfg,selected='harmony_docs',preview_factory=Preview,session_factory=Session)
            self.addCleanup(draft.deleteLater)
            self.assertIn(cfg.mcp_prompts['harmony_docs'],draft.usage.toPlainText())
            self.assertEqual(draft.target.prompts['harmony_docs'],resolve_mcp_prompt('harmony_docs',cfg))
            self.assertIsNone(draft.session)
            self.assertFalse((Path(folder)/'.worknode/settings.yaml').exists())

    def test_usage_tracks_live_interface_and_service_instructions_without_losing_arguments(self):
        with tempfile.TemporaryDirectory() as folder:
            dialog = self.dialog(folder)
            dialog.editor.form.fields['query'][0].setChecked(True)
            dialog.editor.form.fields['query'][1].setText('keep my input')
            operation = deepcopy(OPERATION)
            operation.update(name='updated',description='完整说明\n'+'详情'*900+'\n末尾说明 <img src="file:///missing.png">',
                             instructions='先读取当前范围，再执行查询。')
            operation['inputSchema']['properties']['query']['description'] = '填写要检索的接口名称。'
            connection = {'instructions':'服务使用步骤：先发现，后调用。'}
            dialog.refresh()
            dialog._event((dialog._generation,dict(kind='catalog',operations=[deepcopy(OPERATION),operation],connection=connection)))
            dialog.interfaces.setCurrentItem(dialog.interfaces.topLevelItem(1))
            text = dialog.usage.toPlainText()
            for expected in (connection['instructions'],operation['instructions'],'末尾说明 <img',
                             'query *','填写要检索的接口名称。','sdk','official'):
                self.assertIn(expected,text)
            self.assertNotIn('<img src=',dialog.usage.toHtml())
            dialog.result_tabs.setCurrentWidget(dialog.preview)
            dialog.result_tabs.setCurrentWidget(dialog.usage)
            dialog.interfaces.setCurrentItem(dialog.interfaces.topLevelItem(0))
            self.assertEqual(dialog.editor.case()['arguments']['query'],'keep my input')
            self.assertEqual([command['kind'] for command in dialog.session.commands],['refresh'])

    def test_late_events_invalid_json_and_cleanup_on_escape(self):
        with tempfile.TemporaryDirectory() as folder:
            dialog = self.dialog(folder)
            dialog.editor.setCurrentIndex(1)
            dialog.editor.json.setPlainText('invalid JSON')
            dialog.run(current=True)
            self.assertFalse(dialog.session.commands)
            dialog._event((dialog._generation-1,dict(kind='result',record={'name':'wrong-device','status':'通过'})))
            self.assertFalse(dialog.records)
            dialog.reject()
            self.assertTrue(dialog.session.stopped)
            self.assertTrue(dialog._closing)
            self.assertTrue(dialog.close_timer.isActive())
            dialog.session.done.set()
            dialog._poll_close()
            self.assertFalse(dialog.close_timer.isActive())

    def test_refresh_new_interface_keeps_cases_and_corrupt_file_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            dialog = self.dialog(folder)
            dialog.editor.form.fields['query'][0].setChecked(True)
            dialog.editor.form.fields['query'][1].setText('kept')
            dialog.refresh()
            self.assertEqual(dialog.session.commands[-1]['kind'],'refresh')
            new = {**deepcopy(OPERATION),'name':'added_later'}
            dialog._event((dialog._generation,dict(kind='catalog',operations=[deepcopy(OPERATION),new],connection={})))
            self.assertEqual(dialog.editor.case()['arguments']['query'],'kept')
            self.assertEqual(dialog.interfaces.topLevelItemCount(),2)
            path = save_cases(folder,{})
            path.write_text('broken',encoding='utf-8')
            broken = McpTestDialog(folder,config(),preview_factory=Preview,session_factory=Session)
            self.addCleanup(broken.deleteLater)
            self.assertFalse(broken.save_button.isEnabled())
            broken.save()
            self.assertEqual(path.read_text(encoding='utf-8'),'broken')

    def test_selected_server_window_contains_only_its_interfaces_and_cases(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = config()
            cfg.mcp_servers.append(dict(name='second',type='stdio',command='never-executed'))
            dialog = McpTestDialog(folder,cfg,selected='future',preview_factory=Preview,session_factory=Session)
            self.addCleanup(dialog.deleteLater)
            self.assertEqual(dialog.servers.count(),1)
            self.assertTrue(dialog.servers.isHidden())
            self.assertEqual(dialog.server_name.text(),'future')
            self.assertIn('future',dialog.windowTitle())
            dialog.toggle_connection()
            dialog._event((dialog._generation,dict(kind='catalog',operations=[deepcopy(OPERATION)],connection={})))
            dialog.editor.setCurrentIndex(1)
            dialog.editor.json.setPlainText('{"query":"old owner"}')
            dialog.session.done.set()
            dialog._event((dialog._generation,dict(kind='closed')))
            dialog.save()
            self.assertEqual(dialog.cases[identity('future',OPERATION)]['arguments'],{'query':'old owner'})
            self.assertNotIn(identity('second',OPERATION),dialog.cases)
            dialog.close()

    def test_ai_config_entry_uses_unsaved_mcp_without_saving_or_mutating_config(self):
        from models.data_models import AppSettings
        with tempfile.TemporaryDirectory() as folder,patch('config.settings.load_settings',return_value=AppSettings()), \
                patch.object(AIConfigDialog,'_start_ping_timer'),patch('core.ai_module.ai_config.get_skill_catalog',return_value=[]):
            factory = Mock(return_value=Mock())
            host = AIConfigDialog(folder,initial_page='MCP',workflow_preview_factory=QWidget,mcp_test_factory=factory)
            self.addCleanup(host.close)
            host._fill_mcp(config().mcp_servers)
            host.perm_deny.setPlainText('mcp__future__forbidden')
            original = deepcopy(host._config)
            host.mcp_servers_panel.buttons['MCP测试'].click()
            self.assertEqual(factory.call_args.args[1].mcp_servers,config().mcp_servers)
            self.assertEqual(factory.call_args.args[1].disallowed_tools,['mcp__future__forbidden'])
            self.assertEqual(factory.call_args.kwargs['selected'],'future')
            self.assertFalse(any(getattr(factory.call_args.args[1],field) for field in host._builtin_mcp_checks))
            self.assertEqual(host._config,original)
            self.assertFalse((Path(folder)/'.worknode/settings.yaml').exists())
            factory.return_value.exec.assert_called_once()

    def test_external_row_button_tracks_rename_and_removal_and_ignores_other_invalid_rows(self):
        from models.data_models import AppSettings
        with tempfile.TemporaryDirectory() as folder,patch('config.settings.load_settings',return_value=AppSettings()), \
                patch.object(AIConfigDialog,'_start_ping_timer'),patch('core.ai_module.ai_config.get_skill_catalog',return_value=[]):
            factory = Mock(return_value=Mock())
            host = AIConfigDialog(folder,initial_page='MCP',workflow_preview_factory=QWidget,mcp_test_factory=factory)
            self.addCleanup(host.close)
            host._fill_mcp([*config().mcp_servers,dict(name='second',type='stdio',command='never-executed')])
            host.mcp_servers_panel.set_servers([dict(name='broken',type='stdio',command='never-executed',args='invalid JSON'),
                                               dict(name='renamed',type='stdio',command='never-executed')],selected='renamed')
            host.mcp_servers_panel.buttons['MCP测试'].click()
            self.assertEqual(factory.call_args.kwargs['selected'],'renamed')
            self.assertEqual([entry['name'] for entry in factory.call_args.args[1].mcp_servers],['renamed'])
            host.mcp_servers_panel.list.setCurrentRow(0)
            with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Yes):
                host._mcp_remove()
            host.mcp_servers_panel.buttons['MCP测试'].click()
            self.assertEqual(factory.call_args.kwargs['selected'],'renamed')
            host.mcp_servers_panel.set_servers([*host._mcp_collect(),dict(name='added',type='stdio',command='never-executed')],selected='added')
            self.assertEqual(host.mcp_servers_panel.buttons['MCP测试'].text(),'MCP测试')
            self.assertNotIn('测试连接',[button.text() for button in host._pages['MCP'].findChildren(QPushButton)])

    def test_each_builtin_has_own_test_without_enabling_or_loading_other_servers(self):
        from models.data_models import AppSettings
        from core.mcp_testing.catalog import configured_targets
        with tempfile.TemporaryDirectory() as folder,patch('config.settings.load_settings',return_value=AppSettings()), \
                patch.object(AIConfigDialog,'_start_ping_timer'),patch('core.ai_module.ai_config.get_skill_catalog',return_value=[]):
            factory = Mock(return_value=Mock())
            host = AIConfigDialog(folder,initial_page='MCP',workflow_preview_factory=QWidget,mcp_test_factory=factory)
            self.addCleanup(host.close)
            host._fill_mcp(config().mcp_servers)
            host.mcp_servers_panel.set_servers([dict(name='broken',type='stdio',command='never-executed',args='invalid JSON')])
            for check in host._builtin_mcp_checks.values():
                check.setChecked(False)
            original = deepcopy(host._config)
            self.assertEqual(len(host._builtin_mcp_test_buttons),8)
            for name,button in host._builtin_mcp_test_buttons.items():
                button.click()
                temporary_config = factory.call_args.args[1]
                self.assertEqual([target.name for target in configured_targets(folder,temporary_config)],[name])
                self.assertEqual(factory.call_args.kwargs['selected'],name)
                self.assertTrue(all(not check.isChecked() for check in host._builtin_mcp_checks.values()))
                self.assertEqual(host._config,original)

    def test_multiple_services_require_explicit_target_and_unrelated_invalid_config_is_ignored(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg = config()
            cfg.mcp_servers.append(dict(name='broken',type='stdio',args='invalid'))
            dialog = McpTestDialog(folder,cfg,selected='future',preview_factory=Preview,session_factory=Session)
            self.addCleanup(dialog.deleteLater)
            self.assertEqual(dialog.target.name,'future')
            with self.assertRaises(ValueError):
                McpTestDialog(folder,config(),selected='missing',preview_factory=Preview,session_factory=Session)
            cfg.mcp_servers[-1] = dict(name='second',type='stdio',command='never-executed')
            with self.assertRaisesRegex(ValueError,'单个窗口只测试一个'):
                McpTestDialog(folder,cfg,preview_factory=Preview,session_factory=Session)


if __name__=='__main__':
    unittest.main()
