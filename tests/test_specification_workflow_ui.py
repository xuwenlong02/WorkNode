"""Qt interactions for import, common documents, stale completions and scoped AI runs."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

from pathlib import Path
import json
import re
import tempfile
import time
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QObject,Qt,pyqtSignal
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QTextBrowser

from ui.components.specification_workspace import SpecificationWorkspace
from ui.specification_controller import SpecificationController
from core.specifications.execution import task_states
from core.project.product_documents import list_product_documents
from tests.test_specification_workflow import SPEC,PLAN,TASKS,make_docx,receipt


class Preview(QTextBrowser):
    def set_project_path(self,path):
        self.project_path = path
    def set_document_path(self,path):
        self.document_path = path
    def set_markdown(self,text,**_):
        self.markdown = text
        self.setMarkdown(text)


class Runner(QObject):
    state_changed = pyqtSignal(bool)
    def __init__(self):
        super().__init__()
        self.is_running = False
        self.cancelled = False
        self.calls = []
    def run(self,**kwargs):
        if self.is_running:
            return False
        self.cancelled = False
        self.is_running = True
        self.calls.append(kwargs)
        self.state_changed.emit(True)
        return True
    def complete(self,result='',error='',code=0):
        call = self.calls[-1]
        if result and not self.cancelled:
            call['on_result'](result)
        self.is_running = False
        self.state_changed.emit(False)
        call['on_finished'](code,error)
    def stop(self):
        self.cancelled = True


class SpecificationWorkflowUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['specification-workflow-tests'])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.view = SpecificationWorkspace(self.folder.name,preview_factory=Preview)
        self.addCleanup(self.view.deleteLater)
        self.runner = Runner()
        with patch('ui.components.ai_model_catalog.run_cpu',return_value=object()):
            self.controller = SpecificationController(self.view,runner=self.runner,step_binding='step-one')
        self.controller.create('共享连接')
        self.feature = self.controller.feature
        self.store = self.controller.store
        self.view.show()
        QTest.qWait(15)

    def prepare(self):
        for kind,text in (('requirements',SPEC),('design',PLAN),('tasks',TASKS)):
            self.store.save(self.feature,kind,text,generated=True)
            if kind in ('requirements','design'):
                self.store.approve(self.feature,kind)
        self.controller.reload()

    def test_import_button_accepts_markdown_and_actual_word_and_opens_converted_source(self):
        md = Path(self.folder.name)/'reference.md'
        md.write_text('# Markdown 需求\n正文',encoding='utf-8')
        word = Path(self.folder.name)/'reference.docx'
        make_docx(word)
        with patch('ui.components.specification_workspace.QFileDialog.getOpenFileNames',return_value=([str(md),str(word)],'')):
            QTest.mouseClick(self.view.import_button,Qt.MouseButton.LeftButton)
        deadline = time.monotonic()+5
        while self.controller._worker is not None and time.monotonic()<deadline:
            QTest.qWait(20)
        self.assertIsNone(self.controller._worker)
        self.assertEqual(self.view.sources.count(),2)
        self.controller.source(self.view.sources.item(1).data(Qt.ItemDataRole.UserRole))
        self.assertIn('外部需求',self.view.preview.markdown)
        self.assertTrue(self.view.editor.isReadOnly())
        self.assertFalse(self.view.save_button.isEnabled())

    def test_generation_uses_existing_assistant_and_readonly_host_write(self):
        def confirm(title,callback):
            callback('各项目共享定义，独立选择','acceptEdits',{'provider':'chatgpt'})
        with patch.object(self.controller.assistant,'request_execution',side_effect=confirm):
            QTest.mouseClick(self.view.generate_button,Qt.MouseButton.LeftButton)
        call = self.runner.calls[-1]
        self.assertTrue(call['readonly_task'])
        self.assertFalse(call['spec_review_enabled'])
        self.assertFalse(self.view.generate_button.isEnabled())
        self.runner.complete(SPEC)
        self.assertEqual(self.store.read(self.feature,'requirements')[0],SPEC)
        self.assertFalse(self.store.approved(self.feature,'requirements'))
        QTest.mouseClick(self.view.approve_button,Qt.MouseButton.LeftButton)
        self.assertTrue(self.store.approved(self.feature,'requirements'))

    def test_save_edits_current_document_and_old_generation_does_not_replace_newer_copy(self):
        self.prepare()
        self.view.tabs.setCurrentWidget(self.view.editor)
        self.view.editor.setPlainText(SPEC.replace('独立启用','独立选择'))
        QTest.mouseClick(self.view.save_button,Qt.MouseButton.LeftButton)
        self.assertIn('独立选择',self.store.read(self.feature,'requirements')[0])
        self.assertFalse(self.view.dirty)
        self.controller._run_document(self.feature,'requirements','更新','acceptEdits',{'provider':'chatgpt'})
        self.store.save(self.feature,'requirements',SPEC.replace('全局可见','全局共享'))
        self.runner.complete(SPEC)
        self.assertIn('全局共享',self.store.read(self.feature,'requirements')[0])
        self.assertIn('未覆盖',self.view.status.text())

    def test_scoped_execution_passes_bound_contract_and_stop_keeps_tasks_incomplete(self):
        self.prepare()
        self.view.tasks.item(0).setCheckState(Qt.CheckState.Checked)
        def confirm(title,callback):
            callback('只处理所选任务','acceptEdits',{'provider':'chatgpt','spec_review_enabled':True})
        with patch.object(self.controller.assistant,'request_execution',side_effect=confirm):
            QTest.mouseClick(self.view.develop_button,Qt.MouseButton.LeftButton)
        call = self.runner.calls[-1]
        self.assertEqual(call['specification_context']['task_ids'],['T001'])
        self.assertEqual([row['id'] for row in call['specification_context']['items']],['FR-001'])
        self.assertTrue(call['spec_review_enabled'])
        QTest.mouseClick(self.view.stop_button,Qt.MouseButton.LeftButton)
        self.runner.complete()
        self.assertEqual(self.store.runs(self.feature)[-1]['state'],'incomplete')

    def test_feature_switches_do_not_carry_task_selection_or_documents_across_features(self):
        self.prepare()
        self.view.tasks.item(0).setCheckState(Qt.CheckState.Checked)
        other = self.store.create('另一功能')
        self.controller.reload(other,'requirements')
        self.assertEqual(self.view.tasks.count(),0)
        self.assertEqual(self.view.editor.toPlainText(),'')
        self.controller.reload(self.feature,'design')
        self.assertEqual(self.view.editor.toPlainText(),PLAN)
        self.assertEqual(self.view.selected_tasks(),[])

    def test_full_ui_flow_keeps_one_document_set_and_distinguishes_report_from_acceptance(self):
        def confirm(title,callback):
            callback('按导入资料处理','acceptEdits',{'provider':'chatgpt','spec_review_enabled':True})
        with patch.object(self.controller.assistant,'request_execution',side_effect=confirm):
            for kind,body in (('requirements',SPEC),('design',PLAN),('tasks',TASKS)):
                self.controller.select(self.feature,kind)
                QTest.mouseClick(self.view.generate_button,Qt.MouseButton.LeftButton)
                self.runner.complete(body)
                if kind in ('requirements','design'):
                    QTest.mouseClick(self.view.approve_button,Qt.MouseButton.LeftButton)
            self.view._check_tasks(Qt.CheckState.Checked)
            QTest.mouseClick(self.view.develop_button,Qt.MouseButton.LeftButton)
            call = self.runner.calls[-1]
            token = json.loads(re.search(r'<!-- WB_SPEC_RESULT\s+(.*?)-->',call['prompt'],re.S)[1])['run_token']
            self.runner.complete(receipt(call['specification_context'],token,status='implemented'))
            self.assertEqual(task_states(self.store,self.feature)['T001'],'AI 已实现')
            QTest.mouseClick(self.view.verify_button,Qt.MouseButton.LeftButton)
            call = self.runner.calls[-1]
            token = json.loads(re.search(r'<!-- WB_SPEC_RESULT\s+(.*?)-->',call['prompt'],re.S)[1])['run_token']
            self.runner.complete(receipt(call['specification_context'],token))
            self.assertEqual(task_states(self.store,self.feature)['T001'],'AI 报告通过')
            with patch('ui.specification_controller.QInputDialog.getMultiLineText',return_value=('已核对实际功能，验收通过',True)):
                QTest.mouseClick(self.view.accept_button,Qt.MouseButton.LeftButton)
            self.assertEqual(task_states(self.store,self.feature)['T001'],'已验收')
            self.controller.select(self.feature,'artifacts')
            QTest.mouseClick(self.view.generate_button,Qt.MouseButton.LeftButton)
            self.runner.complete('# 交付说明\n\nFR-001、FR-002 已由用户验收。\n')
            paths = {item.path for item in list_product_documents(self.folder.name,'artifacts', directories=[str(self.store.directory(self.feature))])}
            self.assertIn(str(self.store.path(self.feature,'artifacts')),paths)
            self.assertIn(str(self.store.path(self.feature,'verification')),paths)


if __name__=='__main__':
    unittest.main()
