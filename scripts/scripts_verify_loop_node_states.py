"""Independent human node states and read-only Markdown conclusions."""
import copy
import json
import unittest
from unittest.mock import patch
from scripts_verify_loop_plugin import parse_loop, body, accepted, Pump, LoopRunner
from core.md_plugins.loop import execution_plan
from core.md_plugins.loop_state import set_node_status, restore_rows, plan_fingerprint, node_states, completed_count
from core.md_plugins.loop_results import render_conclusions


class NodeStateTests(unittest.TestCase):
    def setUp(self):
        self.spec = parse_loop(body(execution='### A\ncheck\n### B\nreport'),{'name':'manual'})
        self.plan = execution_plan(self.spec,'')
        self.data = dict(version=2,definition=self.spec.__dict__,plan=self.plan,
            fingerprint=plan_fingerprint(self.spec,self.plan), rows=[dict(item=item,index=i+1,
                status='pending',step=0,results=[],session_id='sid') for i,item in enumerate(self.spec.items)])

    def run_rows(self,data):
        rows=restore_rows(json.loads(json.dumps(data)),self.spec,self.plan,self.data['fingerprint'])
        calls=[]
        def launch(row,node,prompt,result,finish):
            calls.append((row['index'],node));result(accepted('verified'));finish(0);return 'run'
        runner=LoopRunner(self.spec,self.plan['steps'],rows=rows,launch=launch,
            changed=lambda:None,finished=lambda:None,cancel=lambda _:None)
        pump=Pump()
        with patch('ui.loop_runner.QTimer.singleShot',pump.later):
            runner.start();pump.drain()
        return calls,runner.rows

    def test_all_tasklist_states_persist_without_touching_other_repository(self):
        expected={'pending':'pending','in_progress':'manual_running','ai_done':'done','done':'confirmed','blocked':'blocked'}
        for status,state in expected.items():
            original=copy.deepcopy(self.data)
            data=set_node_status(self.data,0,1,status,'## 人工处理\n已核对')
            rows=restore_rows(json.loads(json.dumps(data)),self.spec,self.plan,self.data['fingerprint'])
            self.assertEqual(node_states(rows[0],self.plan['steps'])[1],state)
            self.assertEqual(data['rows'][1],original['rows'][1])
            self.assertEqual(self.data,original)

    def test_later_completed_node_is_skipped_when_reached(self):
        data=set_node_status(self.data,0,1,'done','人工完成 B')
        self.assertEqual(data['rows'][0]['step'],0)
        self.assertEqual(completed_count(data['rows'][0],self.plan['steps']),1)
        calls,rows=self.run_rows(data)
        self.assertEqual([n for i,n in calls if i==1],['1. A'])
        self.assertEqual(rows[0]['step'],2)
        self.assertIn('人工完成',rows[0]['results'][1]['result'])

    def test_human_work_and_blocked_nodes_never_auto_execute(self):
        for status in ('in_progress','blocked'):
            calls,rows=self.run_rows(set_node_status(self.data,0,0,status,'由人工处理'))
            self.assertFalse(any(i==1 for i,n in calls))
            self.assertEqual(rows[0]['step'],0)
            self.assertEqual(rows[0]['status'],'cancelled')

    def test_reset_one_node_preserves_other_completed_nodes(self):
        data=set_node_status(self.data,0,0,'done','A done')
        data=set_node_status(data,0,1,'done','B done')
        data=set_node_status(data,0,0,'pending','A needs recheck')
        calls,rows=self.run_rows(data)
        self.assertEqual([n for i,n in calls if i==1],['1. A'])
        self.assertEqual(rows[0]['step'],2)

    def test_markdown_and_untrusted_html_are_read_only(self):
        row=dict(results=[dict(node='A',result='## 标题\n\n- 清单\n\n| 项目 | 结果 |\n| --- | --- |\n| A | pass |\n\n```powershell\nWrite-Output 1\n```\n<script>bridge.run()</script>\n[bad](javascript:alert(1))')])
        html=render_conclusions(row)
        for tag in ('<h2>','<ul>','<table>','<pre>','<code>'):self.assertIn(tag,html)
        self.assertNotIn('<script',html)
        self.assertNotIn('href="javascript:',html)
        self.assertNotIn('onclick=',html)
        self.assertNotIn('exec-btn',html)

    def test_node_editor_creates_history_before_first_ai_run(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from scripts_verify_loop_plugin import app, QWidget, LoopController
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QDialog,QPlainTextEdit,QPushButton,QComboBox,QTextBrowser
        with tempfile.TemporaryDirectory() as root:
            raw='````loop {name: manual}\n'+body(execution='### A\ncheck\n### B\nreport')+'\n````'
            panel=QWidget();panel._project=SimpleNamespace(local_path=root)
            panel.editor=SimpleNamespace(document_text=lambda:raw,_refresh_preview=lambda:None)
            controller=LoopController(panel)
            controller.show_status(Path(root),self.spec.key,(0,0,'done'))
            dialog=controller.dialogs[-1]
            errors=[]
            def save():
                form=next(d for d in dialog.findChildren(QDialog) if d.windowTitle().startswith('手动修正'))
                try:
                    self.assertEqual(form.findChild(QComboBox,'loopEditStatus').currentData(),'done')
                    form.findChild(QPlainTextEdit).setPlainText('## 人工结论\n\n| 检查 | 结果 |\n|---|---|\n| 编译 | pass |')
                    form.findChild(QPushButton).click()
                except Exception as exc:errors.append(exc)
                finally:form.reject()
            QTimer.singleShot(20,save)
            with patch('ui.loop_controller.QMessageBox.warning') as warning:
                app.processEvents()
                warning.assert_not_called()
            self.assertFalse(errors,errors)
            saved=json.loads(next(Path(root).glob('.worknode/loop_runs/*/*.json')).read_text(encoding='utf-8'))
            self.assertEqual(saved['rows'][0]['step'],1)
            self.assertEqual(saved['rows'][1]['step'],0)
            self.assertIn('<table',dialog.findChild(QTextBrowser).toHtml())
            self.assertFalse(controller.active)
            dialog.close();panel.close()


if __name__=='__main__':unittest.main()
