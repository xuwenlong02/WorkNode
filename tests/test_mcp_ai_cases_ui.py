"""Offline Qt coverage for generation, typed editing, ownership, and execution."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from copy import deepcopy
import json
import tempfile
import unittest
from unittest.mock import Mock,patch

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QApplication,QComboBox,QLabel,QLineEdit,QCheckBox,QDialog

from core.mcp_testing.store import identity,load_cases
from ui.components.mcp_parameter_form import ParameterForm,BoolSwitch
from ui.components.mcp_test_generator import McpTestGenerator
from tests.test_mcp_testing_ui import Preview,Session,config
from tests.test_mcp_ai_cases import OP,draft,parsed
from ui.mcp_test_dialog import McpTestDialog


class Catalog:
    def __init__(self,owner,view):
        self.view = view
        self.providers = []
    def set_context(self,*args): self.refresh()
    def refresh(self,force=False):
        self.providers.append(self.view.get_run_options()['provider'])


class GeneratedUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def generator(self,run=None,provider='claude'):
        target = Mock(name='unused')
        target.name = 'fixture'
        target.config,target.env,target.prompts = {},{},{}
        generator = McpTestGenerator('unused',config(),target,[OP],provider=provider,
                                     run_factory=run or Mock(),catalog_factory=Catalog)
        self.addCleanup(generator.deleteLater)
        self.addCleanup(generator.reject)
        return generator

    def dialog(self,folder,factory=None):
        dialog = McpTestDialog(folder,config(),preview_factory=Preview,session_factory=Session,generator_factory=factory)
        def close():
            if dialog.session: dialog.session.done.set()
            dialog.done(0)
            dialog.deleteLater()
        self.addCleanup(close)
        dialog.toggle_connection()
        dialog._event((dialog._generation,dict(kind='catalog',operations=[deepcopy(OP)],connection={})))
        return dialog

    def test_widgets_match_types_visible_constraints_and_lossless_false_zero_null(self):
        form = ParameterForm()
        self.addCleanup(form.deleteLater)
        schema = {'type':'object','properties':{'text':{'type':'string','description':'填写名称','minLength':2},
            'amount':{'type':'number','minimum':0},'mode':{'enum':['fast','full']},
            'flag':{'type':'boolean','enum':[True,False]},'nullable':{'anyOf':[{'type':'integer'},{'type':'null'}]},
            'nullable_flag':{'anyOf':[{'type':'boolean','enum':[True,False]},{'type':'null'}]}},'required':['text']}
        args = {'text':'中文','amount':0,'mode':'fast','flag':False,'nullable':None,'nullable_flag':None,'extra':[0,False,None]}
        form.set_parameters(schema,args,{'text':'本用例填写至少两个字符'})
        self.assertIsInstance(form.fields['text'][1],QLineEdit)
        self.assertIsInstance(form.fields['amount'][1],QLineEdit)
        self.assertIsInstance(form.fields['mode'][1],QComboBox)
        self.assertIsInstance(form.fields['flag'][1],BoolSwitch)
        self.assertIsInstance(form.fields['nullable'][1],QLineEdit)
        self.assertEqual(form.arguments(),args)
        form.fields['flag'][1].setChecked(True)
        self.assertIs(form.arguments()['flag'],True)
        help_text = '\n'.join(label.text() for label in form.findChildren(QLabel))
        self.assertIn('最少字符数：2',help_text)
        self.assertIn('本用例填写至少两个字符',help_text)
        self.assertIn('最小值（含）：0',help_text)

    def test_service_models_switch_and_success_text_not_duplicated_or_executed(self):
        run = Mock()
        generator = self.generator(run,'chatgpt')
        self.assertEqual(generator.catalog.providers,['chatgpt'])
        generator.provider.setCurrentIndex(0)
        self.assertEqual(generator.catalog.providers[-1],'claude')
        generator.start()
        call = run.call_args
        self.assertEqual(call.args[1].provider,'claude')
        self.assertFalse(call.args[1].enable_actions)
        self.assertIn('Adds two integers',call.args[0])
        payload = json.dumps({'cases':[draft()]})
        call.kwargs['on_output'](payload,'assistant')
        call.kwargs['on_output'](payload,'success')
        with patch('ui.components.ai_draft_dialog.remove_client'),patch('ui.components.ai_draft_dialog.request_stop_ai'):
            call.kwargs['on_finished'](0)
            self.app.processEvents()
        self.assertEqual(generator.result(),QDialog.DialogCode.Accepted)
        self.assertEqual(len(generator.generated),1)

    def test_failure_retry_and_close_cancel_only_owned_key_ignore_late_callbacks(self):
        run = Mock()
        generator = self.generator(run)
        generator.start()
        first = run.call_args.kwargs
        first['on_output']('not JSON','assistant')
        with patch('ui.components.ai_draft_dialog.remove_client'),patch('ui.components.ai_draft_dialog.request_stop_ai'):
            first['on_finished'](0)
            self.app.processEvents()
        self.assertFalse(generator.generated)
        self.assertIn('JSON',generator.status.text())
        self.assertTrue(generator.generate_button.isEnabled())
        generator.start()
        second = run.call_args.kwargs
        self.assertNotEqual(first['client_key'],second['client_key'])
        first['on_error']('stale')
        self.app.processEvents()
        self.assertNotIn('stale',generator.status.text())
        with patch('ui.components.ai_draft_dialog.remove_client'),patch('ui.components.ai_draft_dialog.request_stop_ai') as stop:
            generator.reject()
            stop.assert_called_once_with(second['client_key'])
        second['on_output'](json.dumps({'cases':[draft()]}),'success')
        second['on_finished'](0)
        self.app.processEvents()
        self.assertFalse(generator.generated)

    def test_append_edit_run_per_case_result_and_save_reopen(self):
        with tempfile.TemporaryDirectory() as folder:
            generated = parsed(draft(),draft(-3,3,'正负抵消'))
            result = Mock(generated=generated)
            result.exec.return_value = QDialog.DialogCode.Accepted
            factory = Mock(return_value=result)
            dialog = self.dialog(folder,factory)
            dialog.editor.form.fields['a'][0].setChecked(True)
            dialog.editor.form.fields['a'][1].setText('10')
            dialog.generate_tests()
            self.assertFalse(dialog.session.commands)  # Drafting never executes MCP.
            self.assertEqual(len(dialog.generated_cases.cards),2)
            self.assertEqual(dialog.editor.case()['arguments'],{'a':10})
            card = dialog.generated_cases.cards[0]
            card.editor.form.fields['a'][1].setText('7')
            card.editor.expect.setPlainText('{"json":[{"pointer":"/structuredContent/sum","equals":10}]}')
            card.expected.setPlainText('返回两数之和 10')
            card.run_button.click()
            command = dialog.session.commands[-1]
            self.assertEqual(len(command['cases']),1)
            self.assertEqual(command['cases'][0][1]['id'],generated[0]['id'])
            self.assertEqual(command['cases'][0][1]['arguments']['a'],7)
            self.assertFalse(card.run_button.isEnabled())
            record = dict(name='add',kind='tool',case_id=generated[0]['id'],case_title=generated[0]['title'],status='通过',message='断言通过')
            dialog._event((dialog._generation,dict(kind='result',record=record)))
            dialog._event((dialog._generation,dict(kind='idle')))
            self.assertIn('通过',card.status.text())
            self.assertNotIn('通过',dialog.generated_cases.cards[1].status.text())
            dialog.save()
            saved = load_cases(folder)[identity('future',OP)]
            self.assertEqual(saved['arguments'],{'a':10})
            self.assertEqual(saved['generated'][0]['arguments']['a'],7)
            self.assertEqual(saved['generated'][0]['expected'],'返回两数之和 10')
            reopened = self.dialog(folder)
            self.assertEqual(len(reopened.generated_cases.cards),2)
            # Re-generation appends, retaining edits to the first two cards.
            result.generated = parsed(draft(0,0,'零值'))
            dialog.generate_tests()
            self.assertEqual(len(dialog.generated_cases.cards),3)
            self.assertEqual(dialog.generated_cases.cards[0].case()['arguments']['a'],7)
            dialog.generated_cases.cards[1].remove_requested.emit(generated[1]['id'])
            dialog.run_generated()
            self.assertEqual(len(dialog.session.commands[-1]['cases']),2)

    def test_checked_scope_and_cancel_keep_existing_cases(self):
        with tempfile.TemporaryDirectory() as folder:
            result = Mock(generated=[])
            result.exec.return_value = QDialog.DialogCode.Rejected
            factory = Mock(return_value=result)
            dialog = self.dialog(folder,factory)
            dialog.generation_scope.setCurrentIndex(1)
            dialog.generate_tests()
            factory.assert_not_called()
            dialog.check_all(True)
            dialog.generate_tests()
            self.assertEqual(factory.call_args.args[3],[OP])
            self.assertFalse(dialog.generated_cases.cards)
            self.assertFalse(dialog.session.commands)
