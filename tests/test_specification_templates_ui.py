"""Real Qt interactions for preview, template editing, selection and version isolation."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')

from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from PyQt6.QtCore import Qt,QTimer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication,QMessageBox

from core.documents.working_copy import read_revision
from core.specifications.presets import PresetCatalog,STAGES,builtin_preset,preset_digest,stage_instructions
from ui.components.specification_templates_dialog import SpecificationTemplatesDialog
from ui.components.specification_workspace import SpecificationWorkspace
from ui.specification_controller import SpecificationController
from tests.test_specification_workflow import SPEC,PLAN,TASKS
from tests.test_specification_workflow_ui import Preview,Runner
from tests.test_specification_templates import custom_preset


class TemplateUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['specification-template-tests'])

    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.catalog = PresetCatalog(Path(self.folder.name)/'shared')
        self.dialog = SpecificationTemplatesDialog(builtin_preset(),catalog=self.catalog)
        self.addCleanup(self.dialog.deleteLater)
        self.dialog.show()
        QTest.qWait(10)

    def select_template(self,key):
        for index in range(self.dialog.list.count()):
            value = self.dialog.list.item(index).data(Qt.ItemDataRole.UserRole)
            if value['id']==key:
                self.dialog.list.setCurrentRow(index)
                return
        self.fail('模板不存在：'+key)

    def test_preview_quickly_shows_traits_flow_outputs_gates_and_actual_rules(self):
        self.assertEqual(self.dialog.list.count(),2)
        self.select_template('standard')
        value = builtin_preset('standard')
        self.assertIn(value['summary'],self.dialog.preview.summary.text())
        self.assertIn(value['suitable'],self.dialog.preview.suitable.text())
        for kind,_ in STAGES:
            QTest.mouseClick(self.dialog.preview.buttons[kind],Qt.MouseButton.LeftButton)
            self.assertEqual(self.dialog.preview.kind,kind)
            self.assertIn(value['stages'][kind]['output'],self.dialog.preview.output.text())
            self.assertEqual(self.dialog.preview.rules.toPlainText(),stage_instructions(value,kind))
            self.assertTrue(self.dialog.preview.outline.toPlainText())
            self.assertTrue(self.dialog.preview.gate.text())
        self.assertFalse(self.dialog._editable)
        self.assertIsNone(self.dialog.selected_preset)  # Browsing never applies it.
        self.dialog.search.setText('场景')
        self.assertFalse(self.dialog.list.currentItem().isHidden())

    def test_clone_edit_preview_and_apply_use_same_six_stage_definition(self):
        QTest.mouseClick(self.dialog.clone_button,Qt.MouseButton.LeftButton)
        self.assertTrue(self.dialog._editable)
        self.dialog.fields['name'].setText('团队定制流程')
        self.dialog.fields['summary'].setText('团队接口与回归检查')
        for index,(kind,_) in enumerate(STAGES):
            self.dialog.stage.setCurrentIndex(index)
            self.dialog.stage_fields['instructions'].setPlainText('团队阶段：'+kind)
            self.dialog.stage_fields['outline'].setPlainText('# 团队结构\n\n## '+kind)
        self.dialog.tabs.setCurrentIndex(0)
        self.dialog.preview.show_stage('verification')
        self.assertIn('团队阶段：verification',self.dialog.preview.rules.toPlainText())
        self.assertIn('verification',self.dialog.preview.outline.toPlainText())
        QTest.mouseClick(self.dialog.apply_button,Qt.MouseButton.LeftButton)
        selected = self.dialog.selected_preset
        self.assertEqual(selected['name'],'团队定制流程')
        self.assertEqual(self.catalog.get(selected['id']),selected)
        for kind,_ in STAGES:
            self.assertIn('团队阶段：'+kind,stage_instructions(selected,kind))

    def test_unsaved_switch_can_cancel_then_save_without_losing_target_selection(self):
        self.dialog.clone()
        custom_id = self.dialog._saved['id']
        self.dialog.fields['name'].setText('保存后切换')
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Cancel):
            self.select_template('standard')
        self.assertEqual(self.dialog._saved['id'],custom_id)
        with patch.object(QMessageBox,'question',return_value=QMessageBox.StandardButton.Save):
            self.select_template('standard')
        self.assertEqual(self.dialog._saved['id'],'standard')
        self.assertEqual(self.dialog.list.currentItem().data(Qt.ItemDataRole.UserRole)['id'],'standard')
        self.assertEqual(self.catalog.get(custom_id)['name'],'保存后切换')

    def test_import_export_and_current_feature_snapshot_preview(self):
        value = custom_preset()
        original = Path(self.folder.name)/'template.json'
        self.catalog.export_file(value,original)
        with patch('ui.components.specification_templates_dialog.QFileDialog.getOpenFileName',return_value=(str(original),'')):
            QTest.mouseClick(self.dialog.import_button,Qt.MouseButton.LeftButton)
        saved = deepcopy(self.dialog._saved)
        self.assertTrue(saved['id'].startswith('custom-'))
        exported = Path(self.folder.name)/'exported.json'
        with patch('ui.components.specification_templates_dialog.QFileDialog.getSaveFileName',return_value=(str(exported),'')):
            QTest.mouseClick(self.dialog.export_button,Qt.MouseButton.LeftButton)
        self.assertEqual(PresetCatalog.read_file(exported),saved)
        newer = deepcopy(saved)
        newer.update(summary='共享库的新版本',version='3')
        self.catalog.save(newer,expected=read_revision(str(self.catalog.root/(saved['id']+'.json')))[1])
        view = SpecificationTemplatesDialog(saved,catalog=self.catalog,can_apply=False)
        self.addCleanup(view.deleteLater)
        self.assertEqual(view._saved,saved)
        self.assertFalse(view._editable)
        self.assertFalse(view.apply_button.isEnabled())
        self.assertEqual(view.preview.summary.text(),saved['summary'])
        self.assertEqual(view.list.count(),4)  # Frozen version, built-ins, catalog update.

    def test_workspace_button_applies_selection_and_feature_switch_updates_label(self):
        view = SpecificationWorkspace(str(Path(self.folder.name)/'project'),preview_factory=Preview)
        self.addCleanup(view.deleteLater)
        runner = Runner()
        with patch('ui.components.ai_model_catalog.run_cpu',return_value=object()):
            controller = SpecificationController(view,runner=runner,catalog=self.catalog)
        controller.create('功能一')
        feature = controller.feature
        view.show()
        def choose():
            active = QApplication.activeModalWidget()
            self.assertIsInstance(active,SpecificationTemplatesDialog)
            active.list.setCurrentRow(1)
            QTest.mouseClick(active.apply_button,Qt.MouseButton.LeftButton)
        QTimer.singleShot(20,choose)
        QTest.mouseClick(view.templates_button,Qt.MouseButton.LeftButton)
        self.assertEqual(controller.store.template(feature)['id'],'standard')
        self.assertIn('标准规格',view.template_label.text())
        for kind,body in (('requirements',SPEC),('design',PLAN),('tasks',TASKS)):
            controller.store.save(feature,kind,body)
            if kind!='tasks':
                controller.store.approve(feature,kind)
        other = controller.store.create('功能二')
        controller.reload(other)
        self.assertIn('Lean',view.template_label.text())
        controller.reload(feature)
        controller.apply_template(builtin_preset())
        self.assertFalse(controller.store.approved(feature,'requirements'))
        self.assertEqual(controller.store.read(feature,'requirements')[0],SPEC)


if __name__=='__main__':
    unittest.main()
