"""Manual confirmations and the view-only checkpoint upgrade; no AI calls."""
import copy
import json
import unittest
from scripts_verify_loop_plugin import body, accepted, parse_loop
from core.md_plugins.loop import execution_plan
from core.md_plugins.loop_state import (
    confirm_progress, restore_rows, plan_fingerprint, require_verified_prefix,
)


class ManualProgressTests(unittest.TestCase):
    def test_concurrency_change_with_and_without_appended_node(self):
        from dataclasses import replace
        from pathlib import Path
        import tempfile
        from core.md_plugins.loop_state import history_paths
        from core.md_plugins.loop_preview import render_progress
        self.data=confirm_progress(self.data,0,2,'verified')
        self.data=confirm_progress(self.data,1,2,'verified')
        for append in (False,True):
            spec=replace(self.spec,concurrency=2,
                         execution=self.spec.execution+('\n### C\nreport' if append else ''))
            plan=execution_plan(spec,'')
            rows=restore_rows(self.data,spec,plan,plan_fingerprint(spec,plan))
            self.assertEqual([r['step'] for r in rows],[2,2])
            self.assertEqual(rows[0]['status'],'pending' if append else 'ai_done')
            with tempfile.TemporaryDirectory() as root:
                folder=Path(root)/'.worknode/loop_runs'/self.spec.key
                folder.mkdir(parents=True)
                path=folder/'old.json';path.write_text(json.dumps(self.data),encoding='utf-8')
                self.assertEqual(history_paths(root,spec),[path])
                html=render_progress(spec,plan,root)
                self.assertEqual(html.count(f'<span data-loop-count>2/{3 if append else 2}</span>'),2)

    def test_concurrency_change_does_not_bypass_task_or_container_changes(self):
        from dataclasses import replace
        for spec in (replace(self.spec,concurrency=2,prompt='changed'),
                     replace(self.spec,concurrency=2,items=tuple(reversed(self.spec.items))),
                     replace(self.spec,concurrency=2,execution=self.spec.execution.replace('inspect','changed'))):
            plan=execution_plan(spec,'')
            with self.assertRaises(ValueError):
                restore_rows(self.data,spec,plan,plan_fingerprint(spec,plan))

    def test_referenced_flow_append_keeps_old_nodes(self):
        spec=parse_loop(body(execution='```flowref {name: check}\n```'),{'name':'manual'})
        chart='```flowchart {name: check}\n[] A: inspect\n[] B: test\nA --> B\n```'
        old=execution_plan(spec,chart)
        data=dict(self.data,definition=spec.__dict__,plan=old,fingerprint=plan_fingerprint(spec,old))
        data=confirm_progress(data,0,2,'verified')
        chart=chart.replace('A --> B','[] C: report\nA --> B --> C')
        plan=execution_plan(spec,chart)
        rows=restore_rows(data,spec,plan,plan_fingerprint(spec,plan))
        self.assertEqual(rows[0]['step'],2)
        self.assertEqual(rows[0]['status'],'pending')
        self.assertEqual(rows[0]['results'],data['rows'][0]['results'])

    def test_append_preserves_prefix_and_executes_only_new_node(self):
        from scripts_verify_loop_plugin import Pump, LoopRunner
        from unittest.mock import patch
        self.data = confirm_progress(self.data,0,2,'checked')
        self.data = confirm_progress(self.data,1,2,'checked')
        spec = parse_loop(body(execution='### A\ninspect\n### B\ntest\n### C\nreport'), {'name':'manual'})
        plan = execution_plan(spec,'')
        rows = restore_rows(self.data,spec,plan,plan_fingerprint(spec,plan))
        self.assertEqual([r['step'] for r in rows],[2,2])
        self.assertEqual([r['status'] for r in rows],['pending','pending'])
        calls=[]
        def launch(row,node,prompt,result,finish):
            calls.append(node);result(accepted('report complete'));finish(0);return 'run'
        runner=LoopRunner(spec,plan['steps'],rows=rows,launch=launch,changed=lambda:None,finished=lambda:None,cancel=lambda _:None)
        pump=Pump()
        with patch('ui.loop_runner.QTimer.singleShot',pump.later):
            runner.start();pump.drain()
        self.assertEqual(calls,['3. C','3. C'])
        self.assertTrue(all(r['step']==3 and r['session_id']=='sid' for r in runner.rows))
        self.assertEqual(self.data['rows'][0]['step'],2)

    def test_inline_append_finds_history_and_displays_two_of_three(self):
        import tempfile
        from pathlib import Path
        from core.md_plugins.loop_state import history_paths
        from core.md_plugins.loop_preview import render_progress
        self.data=confirm_progress(self.data,0,2,'checked')
        spec=parse_loop(body(execution='### A\ninspect\n### B\ntest\n### C\nreport'),{'name':'manual'})
        plan=execution_plan(spec,'')
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)/'.worknode/loop_runs'/self.spec.key
            folder.mkdir(parents=True)
            path=folder/'old.json';path.write_text(json.dumps(self.data),encoding='utf-8')
            self.assertNotEqual(spec.key,self.spec.key)
            self.assertEqual(history_paths(root,spec),[path])
            html=render_progress(spec,plan,root)
            self.assertIn('<span data-loop-count>2/3</span>',html)
            self.assertIn('<span data-loop-count>0/3</span>',html)

    def test_append_rejects_changed_old_dependencies_executor_and_prompt(self):
        spec=parse_loop(body(execution='### A\ninspect\n### B\ntest\n### C\nreport'),{'name':'manual'})
        plan=execution_plan(spec,'')
        for key,value in [('edges',[('3. C','1. A')]),('executors',{'1. A':{'kind':'local'}}),
                          ('steps',[('1. A','changed'),*plan['steps'][1:]])]:
            changed=dict(plan,**{key:value})
            with self.assertRaises(ValueError):restore_rows(self.data,spec,changed,plan_fingerprint(spec,changed))

    def setUp(self):
        self.spec = parse_loop(body(execution='### A\ninspect\n### B\ntest'), {'name':'manual'})
        self.plan = execution_plan(self.spec, '')
        self.old_plan = {k:v for k,v in self.plan.items() if k in ('steps','edges')}
        self.data = dict(version=2, definition=self.spec.__dict__, plan=self.old_plan,
            fingerprint=plan_fingerprint(self.spec,self.old_plan),
            rows=[dict(item=item,index=i+1,status='cancelled',step=0,results=[],session_id='sid')
                  for i,item in enumerate(self.spec.items)])

    def test_view_only_upgrade_preserves_verified_progress(self):
        row=self.data['rows'][0]
        row.update(step=1,results=[dict(node=self.plan['steps'][0][0],result=accepted('verified'))])
        rows=restore_rows(self.data,self.spec,self.plan,plan_fingerprint(self.spec,self.plan))
        self.assertEqual(rows[0]['step'],1)
        self.assertEqual(rows[0]['session_id'],'sid')
        require_verified_prefix(rows)

    def test_changed_execution_or_tampered_snapshot_not_migrated(self):
        changed=copy.deepcopy(self.plan)
        changed['steps'][0]=(changed['steps'][0][0],'different requirement')
        with self.assertRaises(ValueError):
            restore_rows(self.data,self.spec,changed,plan_fingerprint(self.spec,changed))
        self.data['fingerprint']='tampered'
        with self.assertRaises(ValueError):
            restore_rows(self.data,self.spec,self.plan,plan_fingerprint(self.spec,self.plan))

    def test_manual_confirmation_is_explicit_and_source_untouched(self):
        original=copy.deepcopy(self.data)
        edited=confirm_progress(self.data,0,2,'Checked report.md and git log')
        self.assertEqual(self.data,original)
        self.assertEqual(edited['rows'][1],original['rows'][1])
        rows=restore_rows(json.loads(json.dumps(edited)),self.spec,self.plan,plan_fingerprint(self.spec,self.plan))
        self.assertEqual(rows[0]['status'],'ai_done')
        self.assertTrue(all('manual_confirmation' in r for r in rows[0]['results']))
        self.assertTrue(all('loop_result' not in r['result'] for r in rows[0]['results']))
        require_verified_prefix(rows)
        reset=confirm_progress(edited,0,0,'Need to check again')
        self.assertEqual(reset['rows'][0]['step'],0)
        self.assertEqual(reset['rows'][0]['results'],[])
        self.assertEqual(len(reset['rows'][0]['manual_history'][-1]['previous_results']),2)

    def test_manual_requires_reason_and_valid_prefix(self):
        for index,count,reason in [(0,1,''),(0,3,'checked'),(-1,1,'checked')]:
            with self.assertRaises(ValueError):confirm_progress(self.data,index,count,reason)

    def test_dialog_saves_new_history_without_starting_execution(self):
        from pathlib import Path
        import tempfile
        from types import SimpleNamespace
        from unittest.mock import patch
        from scripts_verify_loop_plugin import QWidget, LoopController, app
        from PyQt6.QtCore import QTimer
        from PyQt6.QtWidgets import QDialog, QComboBox, QPushButton, QPlainTextEdit
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            folder=root/'.worknode/loop_runs'/self.spec.key
            folder.mkdir(parents=True)
            source=folder/'original.json'
            self.data.update(name='manual',steps=[n for n,_ in self.old_plan['steps']])
            original=json.dumps(self.data)
            source.write_text(original,encoding='utf-8')
            panel=QWidget()
            panel._project=SimpleNamespace(local_path=directory)
            refreshed=[]
            panel.editor=SimpleNamespace(_refresh_preview=lambda:refreshed.append(True))
            controller=LoopController(panel)
            controller.show_status(root,self.spec.key)
            dialog=controller.dialogs[-1]
            button=next(b for b in dialog.findChildren(QPushButton) if b.text().startswith('手动修正'))
            def edit():
                form=next(d for d in dialog.findChildren(QDialog) if d.windowTitle().startswith('手动修正：'))
                form.findChild(QComboBox,'loopEditMode').setCurrentIndex(1)
                form.findChild(QComboBox,'loopCompletedPrefix').setCurrentIndex(2)
                form.findChild(QPlainTextEdit).setPlainText('Checked actual report')
                form.findChild(QPushButton).click()
                # Avoid hanging the test if validation ever rejects the form.
                form.reject()
            QTimer.singleShot(0,edit)
            with patch('ui.loop_controller.QMessageBox.warning') as warning:
                button.click()
                warning.assert_not_called()
            self.assertEqual(source.read_text(encoding='utf-8'),original)
            records=list(folder.glob('*.json'))
            self.assertEqual(len(records),2)
            saved=json.loads(next(p for p in records if p!=source).read_text(encoding='utf-8'))
            self.assertEqual(saved['rows'][0]['step'],2)
            self.assertEqual(saved['rows'][1]['step'],0)
            self.assertTrue(refreshed)
            self.assertFalse(controller.active)
            dialog.close();panel.close()


if __name__=='__main__':unittest.main()
