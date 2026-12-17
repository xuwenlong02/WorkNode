"""Transactional UI boundaries and per-invocation runtime isolation (no browser/AI)."""
from copy import deepcopy
import os
import tempfile
import unittest
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QApplication, QDialog, QWidget
from ui.components.flowchart_editor import FlowchartEditorDialog
from ui.components.flowchart_view_state import FlowchartViewState
from ui.components.flowchart_run_dialog import invocation_document
from core.md_plugins.flowchart_edit import canvas_document
from core.md_plugins.flowchart_ai import build_flow_state_fence, parse_flowchart_fences
from core.ai_module.flow_run_store import save_node_conclusion

SOURCE='```flowchart { name: "检查" }\n[] A: 分析\n[] B: 验证\nA --> B\n```'


class FakeCanvas(QWidget):
    changed=pyqtSignal(dict)
    error=pyqtSignal(str)

    def __init__(self,parent=None):
        super().__init__(parent)
        self.loads=0

    def set_document(self, document, readonly=False):
        self.document = document
        self.loads += 1

    def set_source(self,raw,readonly=False):
        self.document=canvas_document(raw)
        self.loads+=1

    def request_snapshot(self,callback):
        callback(deepcopy(self.document))


class MemorySettings:
    def __init__(self):
        self.values={}
    def value(self,key,default):
        return self.values.get(key,default)
    def setValue(self,key,value):
        self.values[key]=value


class FlowchartEditorUITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app=QApplication.instance() or QApplication([])

    def dialog(self,**kwargs):
        dialog=FlowchartEditorDialog(raw=SOURCE,canvas_factory=FakeCanvas,**kwargs)
        self.addCleanup(dialog.close)
        return dialog

    def test_project_canvas_and_expanded_editor_share_positions_with_feedback(self):
        from core.project.workflow_policy import INITIAL_WORKFLOW
        view = FlowchartViewState(MemorySettings())
        document = canvas_document(INITIAL_WORKFLOW, feedback=True)
        document['nodes'][0]['meta']['position'] = {'x':91,'y':-33}
        view.save(INITIAL_WORKFLOW, document, feedback=True)
        restored = view.restore(canvas_document(INITIAL_WORKFLOW, feedback=True))
        self.assertEqual(restored['nodes'][0]['meta']['position'], {'x':91,'y':-33})
        self.assertEqual(sum(edge['data']['style']=='-.->' for edge in restored['edges']), 1)

    def test_expanding_a_cleared_project_stays_empty_until_explicit_restore(self):
        from ui.components.project_workflow_panel import ProjectWorkflowPanel
        panel = ProjectWorkflowPanel(canvas_factory=FakeCanvas)
        self.addCleanup(panel.close)
        panel.set_draft('')
        def accept_empty(dialog):
            self.assertEqual(dialog.canvas.document['nodes'], [])
            dialog.save()
            return dialog.result()
        with patch.object(FlowchartEditorDialog, 'exec', accept_empty):
            panel._edit_canvas()
        self.assertNotIn('workflow', panel.collect({}))

    def test_save_flushes_latest_browser_draft_before_calling_host(self):
        saved=[]
        dialog=self.dialog(save_callback=saved.append)
        dialog.canvas.document['nodes'][0]['data']['body']='最后一次输入'
        with patch('ui.components.flowchart_view_state.FlowchartViewState.save'):
            dialog.save()
        self.assertEqual(dialog.result(),QDialog.DialogCode.Accepted)
        self.assertIn('最后一次输入',saved[0])

    def test_conflicting_host_save_keeps_dialog_and_draft(self):
        dialog=self.dialog(save_callback=Mock(side_effect=ValueError('源文档已变化')))
        dialog.canvas.document['nodes'][0]['data']['body']='保留草稿'
        dialog.save()
        self.assertEqual(dialog.result(),QDialog.DialogCode.Rejected)
        self.assertIn('源文档已变化',dialog.message.text())
        self.assertEqual(dialog.canvas.document['nodes'][0]['data']['body'],'保留草稿')

    def test_cancel_never_calls_host(self):
        save=Mock()
        dialog=self.dialog(save_callback=save)
        dialog.reject()
        save.assert_not_called()

    def test_new_flow_can_insert_its_reference_without_starting_execution(self):
        dialog=FlowchartEditorDialog(canvas_factory=FakeCanvas,with_reference=True)
        self.addCleanup(dialog.close)
        with patch('ui.components.flowchart_view_state.FlowchartViewState.save'):
            dialog.save()
        result,_=dialog.result_fence()
        self.assertIn('```flowchart {',result)
        self.assertIn('```flowref { name: 新流程 }',result)
        self.assertNotIn('flow_status',result)

    def test_running_definition_is_readonly_and_does_not_call_save_callback(self):
        parent=QWidget()
        self.addCleanup(parent.close)
        parent._last_pipeline_states={('检查','任务'):('running','A')}
        save=Mock()
        dialog=self.dialog(parent=parent,save_callback=save)
        self.assertTrue(dialog.source.isReadOnly())
        self.assertIn('正在执行',dialog.message.text())
        dialog.save()
        save.assert_not_called()

    def test_catalogue_copy_then_paste_updates_unsaved_source_and_preserves_original(self):
        from ui.components.predefined_workflows import PredefinedWorkflowsList
        value=[SOURCE]
        class Editor:
            def __init__(self,parent,*,raw,save_callback):
                self.raw,self.save=raw,save_callback
            def exec(self):
                self.save(self.raw)
        manager=PredefinedWorkflowsList(lambda:value[0],lambda updated:value.__setitem__(0,updated),editor_factory=Editor)
        self.addCleanup(manager.close)
        manager.refresh()
        manager.copy()
        self.assertEqual(value[0], SOURCE)
        manager.paste()
        self.assertTrue(value[0].startswith(SOURCE))
        self.assertIn('name: 检查副本',value[0])
        self.assertEqual(len(parse_flowchart_fences(value[0])),2)

    def test_switching_source_without_edits_preserves_canvas_positions_and_history(self):
        dialog=self.dialog()
        dialog.canvas.document['nodes'][0]['meta']['position']={'x':350,'y':600}
        dialog.tabs.setCurrentIndex(1)
        self.assertEqual(dialog.source.toPlainText(),SOURCE)
        dialog.tabs.setCurrentIndex(0)
        self.assertEqual(dialog.canvas.loads,1)
        self.assertEqual(dialog.canvas.document['nodes'][0]['meta']['position'],{'x':350,'y':600})

    def test_invalid_canvas_does_not_get_discarded_when_switching_source(self):
        save=Mock()
        dialog=self.dialog(save_callback=save)
        dialog.canvas.document['nodes'][0]['data']['name']='B'
        dialog.tabs.setCurrentIndex(1)
        self.assertEqual(dialog.tabs.currentIndex(),0)
        self.assertIn('重复节点',dialog.message.text())
        self.assertEqual(dialog.canvas.document['nodes'][0]['data']['name'],'B')
        dialog.save()
        save.assert_not_called()

    def test_layout_is_cached_separately_and_survives_body_edits(self):
        store=FlowchartViewState(MemorySettings())
        document=canvas_document(SOURCE)
        document['nodes'][0]['meta']['position']={'x':123,'y':456}
        store.save(SOURCE,document)
        changed_source=SOURCE.replace('A: 分析','A: 修改正文')
        restored=store.restore(canvas_document(changed_source))
        self.assertEqual(restored['nodes'][0]['meta']['position'],{'x':123,'y':456})
        self.assertFalse(restored['autoLayout'])
        self.assertEqual(changed_source,SOURCE.replace('A: 分析','A: 修改正文'))

    def test_incomplete_view_cache_falls_back_to_automatic_layout(self):
        store=FlowchartViewState(MemorySettings())
        document=canvas_document(SOURCE)
        cached=canvas_document(SOURCE)
        cached['nodes'][0]['meta']['position']={'x':123,'y':456}
        cached['nodes'][1]['meta']['position']=None
        store.save(SOURCE,cached)
        self.assertEqual(store.restore(document),canvas_document(SOURCE))
        self.assertTrue(document['autoLayout'])

    def test_runtime_reads_exact_task_and_site_without_writing_definition(self):
        chart=parse_flowchart_fences(SOURCE)[0]
        state_a=build_flow_state_fence('检查',chart,'任务甲')
        state_b=build_flow_state_fence('检查',chart,'任务乙')
        from core.md_plugins.flowchart_ai import update_flow_state_entries
        local=update_flow_state_entries(state_a+'\n'+state_b,'检查','任务甲',{'A':'ai_done'},exact=True)
        with tempfile.TemporaryDirectory() as project:
            save_node_conclusion(project,'检查','任务甲','A','甲的结论')
            save_node_conclusion(project,'检查','任务乙','A','乙的结论')
            raw,a=invocation_document(local,SOURCE,project,'检查','任务甲')
            _,b=invocation_document(local,SOURCE,project,'检查','任务乙')
            self.assertEqual(raw,SOURCE)
            self.assertEqual(a['nodes'][0]['data']['status'],'ai_done')
            self.assertEqual(b['nodes'][0]['data']['status'],'pending')
            self.assertEqual(a['nodes'][0]['data']['conclusion'],'甲的结论')
            self.assertEqual(b['nodes'][0]['data']['conclusion'],'乙的结论')


if __name__=='__main__':
    unittest.main()
