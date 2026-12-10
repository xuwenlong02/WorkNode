"""Manual confirmations and the view-only checkpoint upgrade; no AI calls."""
import copy
import json
import unittest
from scripts_verify_loop_plugin import body, accepted, parse_loop
from core.md_plugins.loop import execution_plan
from core.md_plugins.loop_state import (
    confirm_progress, restore_rows, plan_fingerprint, require_verified_prefix,
)


def feedback_texts(scripts):
    """页面脚本里 wbLoopFeedback 的提示文字（json 转义还原）。"""
    return [json.loads('[' + script[len('wbLoopFeedback('):-1] + ']')[1]
            for script in scripts if script.startswith('wbLoopFeedback(')]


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

    def test_concurrency_change_does_not_bypass_task_or_execution_changes(self):
        from dataclasses import replace
        for spec in (replace(self.spec,concurrency=2,prompt='changed'),
                     replace(self.spec,concurrency=2,execution=self.spec.execution.replace('inspect','changed'))):
            plan=execution_plan(spec,'')
            with self.assertRaises(ValueError):
                restore_rows(self.data,spec,plan,plan_fingerprint(spec,plan))

    def test_container_changes_keep_each_items_own_progress(self):
        """容器增减 / 重排后进度跟着元素走（2026-12-04 真机：跑完 1 项再加几项，已完成的那项变回未完成）。"""
        from dataclasses import replace
        from pathlib import Path
        from core.md_plugins.loop_state import rows_with_status, history_paths
        done = confirm_progress(self.data, 0, 2, 'verified')
        done['rows'][1].update(step=1, results=[dict(node=self.plan['steps'][0][0], result=accepted('a checked'))])
        reordered = replace(self.spec, concurrency=2, items=tuple(reversed(self.spec.items)))
        plan = execution_plan(reordered, '')
        rows = restore_rows(done, reordered, plan, plan_fingerprint(reordered, plan))
        self.assertEqual([(r['index'], r['item'], r['step']) for r in rows],
                         [(1, self.spec.items[1], 1), (2, self.spec.items[0], 2)])
        self.assertEqual([r['status'] for r in rows], ['pending', 'ai_done'])
        self.assertEqual(rows[1]['results'][0]['result'], done['rows'][0]['results'][0]['result'])
        grown = replace(self.spec, items=self.spec.items + ('repo-c', 'repo-d'), concurrency=3)
        plan = execution_plan(grown, '')
        rows = restore_rows(done, grown, plan, plan_fingerprint(grown, plan))
        self.assertEqual([(r['item'], r['step'], r['status']) for r in rows],
                         [(self.spec.items[0], 2, 'ai_done'), (self.spec.items[1], 1, 'pending'),
                          ('repo-c', 0, 'pending'), ('repo-d', 0, 'pending')])
        self.assertEqual((rows[2]['results'], rows[2]['session_id'], rows[2]['run_id'], rows[2]['in_flight']), ([], '', '', False))
        shrunk = replace(self.spec, items=self.spec.items[1:2])
        plan = execution_plan(shrunk, '')
        self.assertEqual([r['item'] for r in restore_rows(done, shrunk, plan, plan_fingerprint(shrunk, plan))], [self.spec.items[1]])
        # 重复元素：第 k 次出现对第 k 次出现，不会把一个元素的进度套给另一个
        twins = replace(self.spec, items=(self.spec.items[0], self.spec.items[1], self.spec.items[1]))
        plan = execution_plan(twins, '')
        self.assertEqual([r['step'] for r in restore_rows(done, twins, plan, plan_fingerprint(twins, plan))], [2, 1, 0])
        # 提示词或流程同时变了：仍按老规矩拒绝
        changed = replace(self.spec, items=self.spec.items + ('repo-c',), prompt='changed')
        plan = execution_plan(changed, '')
        with self.assertRaisesRegex(ValueError, '已变化'):
            restore_rows(done, changed, plan, plan_fingerprint(changed, plan))
        # 显示用的行：校验后的顺序 + 记录里的状态（执行中 / 失败原因不被归一掉）
        recorded = copy.deepcopy(done)
        recorded['rows'][1].update(status='failed', error='验收缺少证据')
        shown = rows_with_status(recorded, grown, execution_plan(grown, ''), plan_fingerprint(grown, execution_plan(grown, '')))
        self.assertEqual([(r['item'], r['status'], r['step']) for r in shown][:2],
                         [(self.spec.items[0], 'ai_done', 2), (self.spec.items[1], 'failed', 1)])
        self.assertEqual(shown[1]['error'], '验收缺少证据')
        # 历史按循环归属找：换了容器（换了 key）也找得到旧 key 下的记录
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / '.worknode/loop_runs' / self.spec.key
            folder.mkdir(parents=True)
            old = folder / 'old.json'
            old.write_text(json.dumps(done), encoding='utf-8')
            self.assertNotEqual(grown.key, self.spec.key)
            self.assertEqual(history_paths(root, grown), [old])
            from core.md_plugins.loop_preview import render_progress
            html = render_progress(grown, execution_plan(grown, ''), root)
            self.assertIn('<span data-loop-count>2/', html)
            self.assertIn('verified', html)

    def test_definition_change_keeps_earlier_conclusions_as_reference(self):
        """提示词改过：进度不套用（要重新执行），但修改前的结论还留在各项里当参考，记录也还在历史里
        （2026-12-04 用户原话「不管怎么修改，都要保持关联」）。"""
        import tempfile
        from dataclasses import replace
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from scripts_verify_loop_plugin import QWidget, LoopController
        from core.md_plugins.loop_state import (NOTE_CHANGED, NOTE_LOADED, carry_earlier, display_rows,
                                                record_to_extend)
        from core.md_plugins.loop_preview import render_progress
        from core.md_plugins.loop_results import render_conclusions
        done = confirm_progress(self.data, 0, 2, 'verified earlier')
        changed = replace(self.spec, prompt='changed')
        changed_plan = execution_plan(changed, '')
        self.assertNotEqual(changed.key, self.spec.key)
        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / '.worknode/loop_runs' / self.spec.key
            folder.mkdir(parents=True)
            original = folder / 'old.json'
            original.write_text(json.dumps(done), encoding='utf-8')
            # 定义没变：照常套用
            rows, note = display_rows(root, self.spec, self.plan)
            self.assertEqual((note, rows[0]['step'], rows[0].get('earlier')), (NOTE_LOADED, 2, None))
            # 只改了提示词：状态是未开始、节点 0/2，修改前的结论留作参考
            rows, note = display_rows(root, changed, changed_plan)
            self.assertEqual(note, NOTE_CHANGED)
            self.assertEqual([(r['status'], r['step']) for r in rows], [('pending', 0), ('pending', 0)])
            self.assertEqual([r['item'] for r in rows if r.get('earlier')], ['repo-a'])
            self.assertEqual(rows[0]['last_completed_at'], done['rows'][0]['last_completed_at'])
            html = render_conclusions(rows[0])
            self.assertIn('verified earlier', html)
            self.assertIn('提示词或流程改过', html)
            self.assertNotIn('提示词或流程改过', render_conclusions(rows[1]))      # 本来就没有结论的项不出说明
            self.assertNotIn('提示词或流程改过', render_conclusions(done['rows'][0]))  # 正常的结论不带它
            html = render_progress(changed, changed_plan, root)
            self.assertIn(NOTE_CHANGED, html)
            self.assertIn('verified earlier', html)
            self.assertNotIn('<span data-loop-status>已完成</span>', html)
            # 提示词改回去：最近一条对不上时往前找，改之前那条的进度回来
            rows, note = display_rows(root, self.spec, self.plan)
            self.assertEqual((note, rows[0]['step']), (NOTE_LOADED, 2))
            # 改过提示词之后手动改状态：新记录带着参考结论，旧记录原样留在历史里
            fence = ('```loop { name: "manual" }\n'
                     + body(execution=self.spec.execution).replace('保持兼容性', 'changed') + '\n```')
            panel = QWidget()
            panel._project = SimpleNamespace(local_path=root)
            page = SimpleNamespace(runJavaScript=lambda script: None)
            panel.editor = SimpleNamespace(document_text=lambda: fence,
                detail_preview=SimpleNamespace(web=SimpleNamespace(page=lambda: page)))
            controller = LoopController(panel)
            with patch('ui.loop_controller.QMessageBox.warning') as warning:
                controller.set_item_status(Path(root), changed.key, 1, 1, 'blocked')
                warning.assert_not_called()
            records = sorted((Path(root) / '.worknode/loop_runs' / changed.key).glob('*.json'))
            self.assertEqual(len(records), 1)
            saved = json.loads(records[0].read_text(encoding='utf-8'))
            self.assertEqual(saved['resumed_from'], '')                      # 没有能套用的旧记录
            self.assertEqual(saved['rows'][0]['step'], 0)                    # 旧进度不算数
            self.assertEqual(saved['rows'][0]['earlier'][0]['result'], done['rows'][0]['results'][0]['result'])
            self.assertEqual(saved['rows'][1]['node_overrides']['2. B']['status'], 'blocked')
            # 旧记录没被动过
            self.assertEqual(json.loads(original.read_text(encoding='utf-8')), json.loads(json.dumps(done)))
            # 新记录算数（按当前定义写的），参考结论照旧显示
            rows, note = display_rows(root, changed, changed_plan)
            self.assertEqual((note, rows[0]['status'], rows[1]['node_overrides']['2. B']['status']),
                             (NOTE_LOADED, 'pending', 'blocked'))
            self.assertIn('verified earlier', render_conclusions(rows[0]))
            restored = restore_rows(saved, changed, changed_plan, plan_fingerprint(changed, changed_plan))
            self.assertEqual(restored[0]['earlier'], saved['rows'][0]['earlier'])  # 续接时也带着
            # 重新执行全部：新运行各项从参考结论起步
            _, _, rows = record_to_extend([records[0]], changed, changed_plan)
            self.assertEqual(rows[0]['earlier'][0]['node'], self.plan['steps'][0][0])
            self.assertEqual(carry_earlier({}, rows), rows)

    def test_corrupt_and_missing_records_show_fresh_items(self):
        import tempfile
        from pathlib import Path
        from core.md_plugins.loop_state import NOTE_LOADED, NOTE_NOT_RUN, NOTE_UNUSABLE, display_rows
        with tempfile.TemporaryDirectory() as root:
            self.assertEqual(display_rows(root, self.spec, self.plan)[1], NOTE_NOT_RUN)
            folder = Path(root) / '.worknode/loop_runs' / self.spec.key
            folder.mkdir(parents=True)
            (folder / 'bad.json').write_text('{not json', encoding='utf-8')
            self.assertEqual(display_rows(root, self.spec, self.plan)[1], NOTE_UNUSABLE)
            # 死在半路的运行留下的「执行中」：读出来是已停止，等重做的标记留着
            (folder / 'running.json').write_text(json.dumps(dict(self.data, rows=[
                dict(self.data['rows'][0], status='running', in_flight=True, recheck=False),
                self.data['rows'][1]])), encoding='utf-8')
            rows, note = display_rows(root, self.spec, self.plan)
            self.assertEqual((note, rows[0]['status'], rows[0]['recheck'], rows[1]['status']),
                             (NOTE_LOADED, 'cancelled', True, 'cancelled'))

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
            scripts=[]
            page=SimpleNamespace(runJavaScript=scripts.append)
            # 整页重渲被盯住：手动修正后必须走就地刷新（滚动位置和展开状态都不动），不调 _refresh_preview
            fence='```loop { name: "manual" }\n'+body(execution=self.spec.execution)+'\n```'
            panel.editor=SimpleNamespace(document_text=lambda:fence, _refresh_preview=lambda:refreshed.append(True),
                                        detail_preview=SimpleNamespace(web=SimpleNamespace(page=lambda: page)))
            controller=LoopController(panel)
            with patch('ui.loop_controller.QMessageBox.warning') as warning:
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
                button.click()
                warning.assert_not_called()
            self.assertEqual(source.read_text(encoding='utf-8'),original)
            records=list(folder.glob('*.json'))
            self.assertEqual(len(records),2)
            saved=json.loads(next(p for p in records if p!=source).read_text(encoding='utf-8'))
            self.assertEqual(saved['rows'][0]['step'],2)
            self.assertEqual(saved['rows'][1]['step'],0)
            self.assertEqual(refreshed,[])
            self.assertTrue(any('wbLoopProgress' in script for script in scripts), scripts)
            self.assertFalse(controller.active)
            dialog.close();panel.close()

    def test_inline_status_change_refreshes_the_block_in_place(self):
        """预览里的节点状态下拉：写盘后只就地刷新这一块，不整页重渲（整页重渲会跳回顶部）。"""
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        from unittest.mock import patch
        from scripts_verify_loop_plugin import QWidget, LoopController, app
        from core.md_plugins.loop_state import set_node_status, plan_fingerprint
        from core.md_plugins.loop_preview import render_progress
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            fence='```loop { name: "manual" }\n'+body(execution=self.spec.execution)+'\n```'
            self.data.update(name='manual',steps=[n for n,_ in self.old_plan['steps']])
            scripts,refreshed=[],[]
            page=SimpleNamespace(runJavaScript=scripts.append)
            panel=QWidget()
            panel._project=SimpleNamespace(local_path=directory)
            panel.editor=SimpleNamespace(document_text=lambda:fence,_refresh_preview=lambda:refreshed.append(True),
                                        detail_preview=SimpleNamespace(web=SimpleNamespace(page=lambda: page)))
            controller=LoopController(panel)
            with patch('ui.loop_controller.QMessageBox.warning') as warning:
                controller.action(self.spec.key,'edit:0:1:done')      # 没有任何记录：从零建一条
                warning.assert_not_called()
                records=sorted((root/'.worknode/loop_runs'/self.spec.key).glob('*.json'))
                self.assertEqual(len(records),1)
                saved=json.loads(records[0].read_text(encoding='utf-8'))
                self.assertEqual(saved['rows'][0]['step'],0)          # 只确认了第 2 个节点：第 1 个还没做
                self.assertEqual(saved['rows'][0]['node_overrides']['2. B']['status'],'done')
                self.assertEqual(saved['rows'][1]['step'],0)
                self.assertTrue(any('wbLoopProgress' in script for script in scripts), scripts)
                self.assertEqual(refreshed,[])
                self.assertEqual(feedback_texts(scripts)[-1],'状态已保存')
                # 这一项自己的图里改状态：下拉框带的是节点名（~名称，不带 execution.join 加的块序号），不是序号
                scripts.clear()
                controller.action(self.spec.key,'edit:1:~B:done')
                warning.assert_not_called()
                records=sorted((root/'.worknode/loop_runs'/self.spec.key).glob('*.json'))
                self.assertEqual(len(records),2)
                saved=next(json.loads(p.read_text(encoding='utf-8')) for p in records
                          if json.loads(p.read_text(encoding='utf-8'))['resumed_from'])   # 第二条接着第一条写
                self.assertEqual(saved['rows'][1]['node_overrides']['2. B']['status'],'done')
                self.assertEqual(saved['rows'][0]['node_overrides']['2. B']['status'],'done')      # 上一次的修改还在
                controller.action(self.spec.key,'edit:1:~nope:done')
                self.assertIn('节点「nope」在执行计划里找不到', warning.call_args.args[2])
                self.assertEqual(feedback_texts(scripts)[-1],'状态没有保存：节点「nope」在执行计划里找不到，请刷新预览后再改')
                # 运行中：拒绝并说清楚怎么办（以前弹的是「循环启动失败：ValueError: …」，像循环起不来）
                scripts.clear()
                controller.runs[(str(root.resolve()),self.spec.key)]=dict(spec=self.spec,plan=self.plan,
                    runner=SimpleNamespace(active=True),inflight=set(),cancellations=[])
                controller.action(self.spec.key,'edit:0:1:done')
                self.assertEqual(warning.call_args.args[1:],('无法修改状态','循环还在执行，运行期间不能手动改状态。想重跑这一项：点它旁边的 ↻。想手动改：先停止循环，等任务都停下来再改。'))
                self.assertIn('状态没有保存：循环还在执行', feedback_texts(scripts)[-1])
                controller.runs[(str(root.resolve()),self.spec.key)]['runner']=SimpleNamespace(active=False)
                controller.runs[(str(root.resolve()),self.spec.key)]['inflight']={'ticket'}
                controller.action(self.spec.key,'edit:0:1:done')
                self.assertIn('循环正在停止', warning.call_args.args[2])
                self.assertEqual(len(sorted((root/'.worknode/loop_runs'/self.spec.key).glob('*.json'))),2)
            panel.close()

    def test_item_shows_its_own_graph_when_folded(self):
        """折叠时直接显示这一项的流程图（flowchart 怎么显示就怎么显示），不是一排文字下拉；展开后多出
        任务结论。图里的状态下拉框可用，改了交给循环块（2026-12-04 提要求、12-05 纠正：节点片不是用户要的）。"""
        import json as _json
        import tempfile
        from pathlib import Path
        from core.md_plugins.loop_preview import render_progress
        from core.md_plugins.instance_render import render_plan
        from core.md_plugins.plugin import PluginContext
        from core.analysis_owner import owner_key
        chart='```flowchart { name: 每项流程 }\n[] A: 检查 {{item}}\n[] B: 测试\nA --> B\n```'
        spec=parse_loop(body(execution=chart),{'name':'manual'})
        plan=execution_plan(spec,'')
        html=render_progress(spec,plan)
        heading,rest=html.split('</summary>',1)
        self.assertIn('<span class="loop-item-index" data-loop-index="1">1</span><span class="loop-item-name">repo-a</span>',heading)
        self.assertIn('data-analysis-owner="'+owner_key('loop','manual',1,'repo-a').replace('"','&quot;')+'"',html)
        self.assertIn('<svg class="flow-edges"',heading)                     # 图在 summary 里：折叠时直接看得到
        self.assertIn('class="flow-node node-status-pending"',heading)
        self.assertNotIn('data-loop-node-state',html)                       # 不再是文字下拉 / 节点片
        first=rest.split('</details>')[0]
        self.assertNotIn('<svg',first)                                       # 展开后没有第二张图
        self.assertIn('任务结论',first)                                       # 展开后多出来的是结论
        self.assertEqual(html.count('<svg class="flow-edges"'),2)
        # 图里的状态下拉框：可用、带循环标记和当前状态；别的实例（如流水线节点里的图）仍是只读
        self.assertIn('<select class="flow-toggle" data-node-id="A" aria-label="节点状态" onchange="onFlowStatusChange(this)" data-instance-edit="loop" data-saved-state="pending">',html)
        self.assertNotIn('disabled title="实例状态由执行器维护，不修改共享定义"',html)
        self.assertIn('disabled title="实例状态由执行器维护，不修改共享定义"',render_plan(plan,PluginContext(instance_path=('x','1'))))
        # 这一项做完后，它图上的节点就是完成态
        with tempfile.TemporaryDirectory() as root:
            folder=Path(root)/'.worknode/loop_runs'/spec.key
            folder.mkdir(parents=True)
            row=dict(item='repo-a',index=1,status='ai_done',step=2,session_id='',
                     results=[dict(node=n,result=accepted(n)) for n,_ in plan['steps']])
            other=dict(item='repo-b',index=2,status='cancelled',step=0,session_id='',results=[])
            data=_json.loads(_json.dumps(dict(version=2,definition=spec.__dict__,plan=plan,
                fingerprint=plan_fingerprint(spec,plan),rows=[row,other])))     # 盘上的记录：元组读回来是列表
            (folder/'done.json').write_text(_json.dumps(data,ensure_ascii=False),encoding='utf-8')
            shown=render_progress(spec,plan,root)
            self.assertEqual(shown.count('class="flow-node node-status-ai_done"'),2)   # repo-a 的两个节点
            self.assertEqual(shown.count('data-saved-state="ai_done"'),2)


if __name__=='__main__':unittest.main()
