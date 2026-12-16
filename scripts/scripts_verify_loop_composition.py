"""Execution-body composition uses real parsing and scheduling, without AI calls."""
from scripts_verify_loop_plugin import *
from core.md_plugins.loop import execution_plan
from core.md_plugins.loop_state import NOTE_CHANGED, plan_fingerprint

CHART = '''```flowchart {name: 检查}
[] A: 检查 {{item}}
[] B: 汇总
A --> B
```'''


class CompositionTests(unittest.TestCase):
    def test_preview_groups_each_item_with_native_content_and_header_actions(self):
        from core.md_plugins.loop_preview import render_progress
        for execution, native in [('```tasklist\n- [] 检查\n正文\n```', 'task-list-block'),
                                  (CHART, 'flow'), ('检查 {{item}}', 'repo-a')]:
            spec = self.spec(execution)
            plan = execution_plan(spec, CHART)
            html = render_progress(spec, plan)
            self.assertEqual(html.count('class="loop-item"'), 2)
            self.assertIn('data-loop-repository="1"', html)
            self.assertIn('data-loop-action="retry:1"', html)
            self.assertNotIn('display:none', html)
            self.assertNotIn('容器元素（点击查看任务）', html)
            self.assertNotIn('修改任务状态', html)
            self.assertIn(native, html)
            # The graph stays visible and only the magnifier opens conclusions.
            self.assertIn('data-loop-document', html)
            self.assertNotIn('data-loop-node-state', html)
            self.assertEqual(html.count('data-loop-action="result:'), 2)
            self.assertNotIn('data-loop-results', html)

    def test_execution_feedback_and_unexpected_host_error(self):
        from PyQt6.QtQml import QJSEngine
        source = (Path(__file__).resolve().parents[1]/'ui/widgets/markdown_preview.py').read_text(encoding='utf-8')
        js = source[source.index('        function onLoopActionClick'):source.index('        function wbLoopSelect')]
        engine = QJSEngine()
        setup = '''var label={textContent:''};
        var block={dataset:{loopPreview:'key'},isConnected:true,querySelector:function(){return label;}};
        var document={querySelectorAll:function(){return [block];}};
        var btn={getAttribute:function(n){return n==='data-loop-key'?'key':'run';},closest:function(){return block;}};
        var bridge=null; var timeout; function setTimeout(fn){timeout=fn;}
        '''
        self.assertFalse(engine.evaluate(setup+js).isError())
        engine.evaluate('onLoopActionClick(btn)')
        self.assertIn('尚未就绪', engine.evaluate('label.textContent').toString())
        engine.evaluate("bridge={onLoopAction:function(k,a){wbLoopFeedback(k,'已启动');}};onLoopActionClick(btn);timeout();")
        self.assertEqual(engine.evaluate('label.textContent').toString(), '已启动')
        engine.evaluate('bridge={onLoopAction:function(){}};onLoopActionClick(btn);timeout();')
        self.assertIn('尚未响应', engine.evaluate('label.textContent').toString())
        # 图里的状态下拉框（带 data-instance-edit="loop"）：改成这一项的序号 + ~节点名 + 状态，交给循环的宿主；
        # 先把下拉框拨回原样，等宿主写盘后就地刷新
        engine.evaluate('''var sent=[];
        bridge={onLoopAction:function(k,a){sent.push([k,a]);}};
        var sel={value:'blocked',dataset:{savedState:'pending'},
            getAttribute:function(n){
                if(n==='data-instance-edit')return 'loop';
                if(n==='data-node-id')return '更新 代码';
                if(n==='data-loop-key')return this.dataset.loopKey;      // 浏览器里 dataset.* 写的就是同名属性
                if(n==='data-loop-action')return this.dataset.loopAction;
                return null;},
            closest:function(s){return s==='[data-loop-row]'?{dataset:{loopRow:'1'}}:s==='[data-loop-preview]'?block:null;}};
        onLoopNodeStatus(sel);''')
        self.assertEqual(engine.evaluate('JSON.stringify(sent)').toString(), '[["key","edit:1:~%E6%9B%B4%E6%96%B0%20%E4%BB%A3%E7%A0%81:blocked"]]')
        self.assertEqual(engine.evaluate('sel.value').toString(), 'pending')
        engine.evaluate('sent=[];onLoopNodeStatus({value:"x",dataset:{},getAttribute:function(){return null;},closest:function(){return null;}});')
        self.assertEqual(engine.evaluate('sent.length').toInt(), 0)   # 不在循环块里（如悬浮浮层里的副本）：不动
        panel=QWidget()
        panel.editor=SimpleNamespace()
        controller=LoopController(panel)
        with patch.object(controller, '_action', side_effect=RuntimeError('startup failed')), patch.object(controller,'feedback') as feedback, patch('ui.loop_controller.QMessageBox.warning') as warning:
            controller.action('a'*24, 'run')
            self.assertIn('startup failed', feedback.call_args.args[1])
            warning.assert_called_once()
        panel.close()

    def test_live_preview_bridge_payload(self):
        from PyQt6.QtQml import QJSEngine
        with tempfile.TemporaryDirectory() as root:
            panel = QWidget()
            panel._project = SimpleNamespace(local_path=root)
            scripts = []
            page = SimpleNamespace(runJavaScript=scripts.append)
            panel.editor = SimpleNamespace(detail_preview=SimpleNamespace(web=SimpleNamespace(page=lambda: page)))
            controller = LoopController(panel)
            spec = self.spec('完成检查')
            plan = execution_plan(spec, '')
            row = dict(item=spec.items[0], index=1, status='running', step=0, in_flight=True, results=[])
            controller.runs[(str(Path(root).resolve()), spec.key)] = dict(spec=spec, plan=plan, runner=SimpleNamespace(rows=[row], active=True))
            controller.action(spec.key, 'refresh')
            self.assertIn('running', scripts[0])
            self.assertIn('wbLoopProgress', scripts[1])
            engine = QJSEngine()
            source = (Path(__file__).resolve().parents[1]/'ui/widgets/markdown_preview.py').read_text(encoding='utf-8')
            js = source[source.index('        function wbLoopRunState'):source.index('        function onFlowRunClick')]
            setup = "var document={querySelectorAll:function(){return [];}}; function setInterval(){};"
            result = engine.evaluate(setup + js + '\n' + ';\n'.join(scripts))
            self.assertFalse(result.isError(), result.toString())
            panel.close()

    def test_inline_graph_checkpoint_and_old_outer_target(self):
        from core.md_plugins.loop import render_loop
        from core.md_plugins.plugin import PluginContext
        chinese = CHART.replace('[] B:', '[] B：')
        content = body(execution='```flowref {name: 检查}\n工作目录: {{item}}\n```')
        args = {'name': '组合', 'executor': 'flowchart', 'target': '旧名称'}
        spec = parse_loop(content, args)
        plan = execution_plan(spec, chinese)
        self.assertEqual(len(plan['steps']), 2)
        with tempfile.TemporaryDirectory() as root:
            ctx = PluginContext(document=chinese, args=args, project_path=root)
            html = render_loop(content, ctx)
            self.assertIn('<svg', html)
            self.assertIn('data-loop-row="1"', html)
            self.assertIn('0/2', html)
            folder = Path(root)/'.worknode/loop_runs'/spec.key
            folder.mkdir(parents=True)
            rows = [dict(item=item, index=i+1, status='ai_done', step=2,
                         session_id='sid', results=[dict(node=n, result='结论 <safe>') for n, _ in plan['steps']])
                    for i, item in enumerate(spec.ordered_items)]
            (folder/'run.json').write_text(json.dumps(dict(version=2, fingerprint=plan_fingerprint(spec, plan),
                definition=spec.__dict__, plan=plan, rows=rows)), encoding='utf-8')
            html = render_loop(content, ctx)
            self.assertIn('2/2', html)
            self.assertNotIn('结论 &lt;safe&gt;', html)
            ctx.document = chinese.replace('汇总', '新步骤内容')
            html = render_loop(content, ctx)
            # 引用的流程改了：旧进度不套用，但修改前的结论留在各项里当参考（关联不断）
            self.assertIn(NOTE_CHANGED, html)
            self.assertIn('0/2', html)
            self.assertNotIn('结论 &lt;safe&gt;', html)
            self.assertNotIn('<span data-loop-status>已完成</span>', html)

    def spec(self, execution):
        return parse_loop(body(execution=execution), {'name': '组合'})

    def test_references_prose_and_repeat(self):
        spec = self.spec('### 准备\n下载仓库\n```flowref {name: 检查}\n工作目录: {{item}}\n```\n'
                         '### 技能\n按需读取 code-review 技能并执行\n```flowref {name: 检查}\n再次检查\n```')
        plan = execution_plan(spec, CHART)
        self.assertEqual([n for n, _ in plan['steps']], ['1. 准备', '2. A', '2. B', '3. 技能', '4. A', '4. B'])
        self.assertIn('工作目录: {{item}}', plan['steps'][2][1])
        self.assertIn(('2. B', '3. 技能'), plan['edges'])
        self.assertNotEqual(plan_fingerprint(spec, plan), plan_fingerprint(spec, execution_plan(spec, CHART.replace('汇总', '新汇总'))))
        calls, pump = [], Pump()
        def launch(row, node, prompt, result, finish):
            calls.append((row['item'], node, prompt))
            result(accepted('done'))
            finish(0)
            return 'run'
        runner = LoopRunner(spec, plan['steps'], launch=launch, changed=lambda: None, finished=lambda: None, cancel=lambda _: None)
        with patch('ui.loop_runner.QTimer.singleShot', pump.later):
            runner.start()
            pump.drain()
        self.assertEqual(len(calls), 12)
        self.assertIn('工作目录: repo-a', calls[1][2])
        self.assertTrue(all(r['step'] == 6 for r in runner.rows))

    def test_inline_code_and_missing_reference(self):
        plan = execution_plan(self.spec('### 示例\n```python\n### 不是任务\n```\n' + CHART), '')
        self.assertEqual(len(plan['steps']), 3)
        with self.assertRaises(ValueError):
            execution_plan(self.spec('```flowref {name: 不存在}\n```'), CHART)

    def test_all_leaves_join_next_roots(self):
        parallel = CHART.replace('A --> B\n', '')
        plan = execution_plan(self.spec('```flowref {name: 检查}\n```\n```flowref {name: 检查}\n```'), parallel)
        self.assertEqual(set(plan['edges']), {('1. A', '2. A'), ('1. A', '2. B'), ('1. B', '2. A'), ('1. B', '2. B')})


if __name__ == '__main__':
    unittest.main()
