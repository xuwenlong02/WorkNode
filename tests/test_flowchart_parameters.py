"""Data binding through the real flowchart, pipeline and Loop checkpoint formats."""
from collections import deque
from copy import deepcopy
from dataclasses import replace
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from core.md_plugins.flowchart_edit import (canvas_document, new_flowchart_source, read_chart,
                                           update_canvas_source)
from core.md_plugins.flow_outputs import FlowOutputs, runtime_fields, displayed_outputs
from core.md_plugins.loop import LoopSpec, execution_plan
from core.md_plugins.loop_results import render_conclusions
from core.md_plugins.loop_state import plan_fingerprint, restore_rows
from core.md_plugins.node_parameters import input_text, script_result
from core.project.workflow_policy import executable_workflow
from tests.pipeline_completion_stub import accepted_pipeline_result
from ui.loop_runner import LoopRunner
from ui.pipeline_runner import PipelineRunner, HALTED, DONE
from ui.plugin_command import completion_result


def parameterized(body, inputs=(), outputs=()):
    return '<!-- worknode:params ' + json.dumps(dict(inputs=inputs, outputs=outputs)) + ' -->\n' + body


def reference(name, source, output):
    return dict(name=name, source=source, output=output)


def graph():
    doc = canvas_document(new_flowchart_source())
    tasks = [
        ('查版本', parameterized('分析 {{input.repo}}\n### 版本\n给出结果',
                            [dict(name='repo', value='{{item}}')], ['version', 'count'])),
        ('构建', parameterized('<!-- worknode:node script powershell -->\n~~~text\nWrite-Output $env:WN_tag\n~~~',
                             [reference('tag', '查版本', 'version')], ['path'])),
        ('确认', parameterized('<!-- worknode:node user -->\n核对 {{input.file}} 和 {{input.n}}',
                             [reference('file', '构建', 'path'), reference('n', '查版本', 'count')], ['ok'])),
    ]
    for node, (name, body) in zip(doc['nodes'], tasks):
        node['data'].update(name=name, body=body)
    return doc


def receipt(**outputs):
    return completion_result('checked', 'done', 'required', 'verified', outputs)


class FlowParameters(unittest.TestCase):
    def setUp(self):
        self.raw = update_canvas_source(new_flowchart_source(), graph())
        self.spec = LoopSpec('build', 'queue', 2, ('repo-a', 'repo-b'), 'test', 'task', '', self.raw)
        self.plan = execution_plan(self.spec, self.raw)
        self.queue = deque()
        timer = patch('ui.pipeline_runner.QTimer.singleShot', side_effect=lambda _, cb: self.queue.append(cb))
        timer.start()
        self.addCleanup(timer.stop)
        self.calls = []

    def pump(self):
        for _ in range(20):
            if not self.queue:
                return
            self.queue.popleft()()
        self.fail('runner did not settle')

    def test_project_round_trip_and_repeated_nested_flows(self):
        self.assertEqual(self.raw, update_canvas_source(self.raw, canvas_document(self.raw)))
        policy = self.raw.replace('构建 --> 确认', '构建 --> 确认\n确认 -.-> 查版本')
        self.assertEqual(read_chart(executable_workflow(policy)[1]).edges, read_chart(self.raw).edges)
        repeated = replace(self.spec, execution=self.raw + '\n\n' + self.raw)
        plan = execution_plan(repeated, repeated.execution)
        self.assertEqual(len(plan['steps']), 6)
        for number in ('1. ', '2. '):
            self.assertEqual(plan['parameters'][number+'确认']['inputs'][1]['source'], number+'查版本')
        for _, text in plan['steps']:
            self.assertNotIn('worknode:params', text)

    def test_invalid_reference_and_duplicate_or_malformed_names(self):
        for old, new in [('查版本 --> 构建', '查版本 --> 确认'), ('"version", "count"', '"version", "Version"'),
                         ('"version", "count"', '"1bad", "count"'), ('"version", "count"', '"build", "count"'),
                         ('"version", "count"', '"version", null'), ('{{input.repo}}', '{{input.unknown}}')]:
            with self.subTest(change=new), self.assertRaises(ValueError):
                read_chart(self.raw.replace(old, new))
        doc = graph()
        doc['edges'] = [dict(sourceNodeID='node-0', targetNodeID='node-1', data=dict(style='-.->')),
                        doc['edges'][1]]
        with self.assertRaisesRegex(ValueError, '上游'):
            update_canvas_source(new_flowchart_source(), doc, feedback=True)

    def pipeline(self, chart, store=None, completed=None):
        runner = PipelineRunner(chart, compose=lambda plan: plan.execution.body,
            launch=lambda plan, prompt, done: self.calls.append((plan, prompt, done)),
            read_fingerprint=lambda: 'current', write_back=lambda *args: True, output_store=store, node_completed=completed)
        runner.start()
        self.pump()
        return runner

    def test_resume_after_ai_and_script_and_block_stale_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            chart = read_chart(self.raw)
            runner = self.pipeline(chart, FlowOutputs(folder))
            _, prompt, done = self.calls.pop()
            self.assertIn('"outputs"', prompt)
            done(0, '', accepted_pipeline_result(prompt, outputs=dict(version='v1', count=0, extra='private')))
            self.pump()
            script, cmd, done = self.calls.pop()
            self.assertEqual(script.inputs, {'tag': 'v1'})
            self.assertEqual(cmd, 'Write-Output $env:WN_tag')
            done(0, '', receipt(path='demo.bin'))
            runner.notify_stop()
            self.pump()
            self.assertNotIn('private', (Path(folder)/'outputs.json').read_text(encoding='utf8'))
            chart.nodes[0].status, chart.nodes[1].status = 'ai_done', 'done'
            resumed = self.pipeline(chart, FlowOutputs(folder))
            user, message, done = self.calls.pop()
            self.assertIn('核对 demo.bin 和 0', message)
            done(0, '', receipt(ok='yes'))
            self.pump()
            self.assertEqual(resumed.phase, DONE)
            self.assertEqual(resumed.outputs[user.id]['ok'], 'yes')
            chart.nodes[0].body += '\n新的规则'
            stale = self.pipeline(chart, FlowOutputs(folder))
            self.assertEqual(stale.phase, HALTED)
            self.assertFalse(self.calls)

    def test_user_output_reaches_ai_alongside_a_fixed_value(self):
        doc = graph()
        doc['nodes'] = doc['nodes'][:2]
        doc['edges'] = doc['edges'][:1]
        doc['nodes'][0]['data']['body'] = parameterized(
            '<!-- worknode:node user -->\n请选择发布渠道', outputs=['渠道'])
        doc['nodes'][1]['data']['body'] = parameterized(
            '为 {{input.destination}} 写 {{input.language}} 公告',
            [reference('destination', '查版本', '渠道'), dict(name='language', value='中文')], ['公告'])
        runner = self.pipeline(read_chart(update_canvas_source(new_flowchart_source(), doc)))
        self.calls.pop()[2](0, '', receipt(渠道='测试组'))
        self.pump()
        _, prompt, done = self.calls.pop()
        self.assertIn('为 测试组 写 中文 公告', prompt)
        done(0, '', accepted_pipeline_result(prompt, outputs={'公告':'更新完成'}))
        self.pump()
        self.assertEqual(runner.outputs['构建'], {'公告':'更新完成'})

    def test_failed_or_missing_output_cannot_advance(self):
        for outputs in ({'count': 0}, {'count': 0, 'version': None}):
            runner = self.pipeline(read_chart(self.raw))
            _, prompt, done = self.calls.pop()
            done(0, '', accepted_pipeline_result(prompt, outputs=outputs))
            self.pump()
            self.assertEqual(runner.phase, HALTED)
            self.assertIn('version', runner.failures[0][1])
            self.assertFalse(self.calls)

    def loop(self, rows=None):
        def launch(row, node, body, send, finish, **options):
            self.calls.append((row['item'], node, body, options, send, finish))
        runner = LoopRunner(self.spec, self.plan['steps'], launch=launch, rows=rows,
            parameters=self.plan['parameters'], executors=self.plan['executors'],
            cancel=lambda _: None, changed=lambda: None, finished=lambda: None)
        runner.start()
        self.pump()
        return runner

    def test_parallel_rows_resume_in_reverse_completion_order_and_edit(self):
        runner = self.loop()
        self.assertEqual(len(self.calls), 2)
        while self.calls:
            item, node, body, _, send, finish = self.calls.pop()
            self.assertIn('分析 ' + item, body)
            send(receipt(version=item, count=False))
            finish(0)
        snapshot = dict(version=2, rows=runner.rows, definition=self.spec.definition,
                        plan=self.plan, fingerprint=plan_fingerprint(self.spec, self.plan))
        data = json.loads(json.dumps(snapshot))
        runner.stop()
        self.pump()
        rows = restore_rows(data, self.spec, self.plan, data['fingerprint'])
        runner = self.loop(rows)
        self.assertEqual(len(self.calls), 2)
        while self.calls:
            item, node, body, options, send, finish = self.calls.pop()
            self.assertEqual(options, dict(inputs=dict(tag=item)))
            self.assertEqual(body, 'Write-Output $env:WN_tag')
            send(receipt(path=item + '.zip'))
            finish(0)
        self.pump()
        while self.calls:
            item, node, body, _, send, finish = self.calls.pop()
            self.assertIn('核对 ' + item + '.zip 和 false', body)
            self.assertNotIn('loop_result', body)
            send(receipt(ok='yes'))
            finish(0)
        self.pump()
        self.assertEqual([row['status'] for row in runner.rows], ['ai_done']*2)
        rendered = render_conclusions(runner.rows[0])
        for label in ('输入参数', '输出参数', '结论报告', 'repo-a.zip'):
            self.assertIn(label, rendered)
        script = runner.rows[0]['results'][1]
        self.assertEqual(script['inputs'], {'tag':'repo-a'})
        self.assertEqual(script['outputs'], {'path':'repo-a.zip'})
        self.assertEqual(script['report'], 'checked')
        self.assertNotIn('outputs', script['acceptance'])
        data['rows'] = runner.rows
        edited = deepcopy(self.plan)
        edited['parameters']['1. 构建']['inputs'][0]['output'] = 'count'
        rows = restore_rows(data, self.spec, edited, plan_fingerprint(self.spec, edited))
        self.assertEqual([row['step'] for row in rows], [1, 1])

    def test_loop_rejects_incomplete_outputs_without_advancing(self):
        runner = self.loop()
        for _, _, _, _, send, finish in self.calls:
            send(receipt(version='bad'))
            finish(0)
        self.pump()
        for row in runner.rows:
            self.assertEqual(row['status'], 'failed')
            self.assertFalse(row['results'])
            self.assertIn('count', row['error'])

    def test_chinese_names_can_be_mapped_to_portable_script_variables(self):
        raw = self.raw.replace('"version"', '"版本号"').replace('"file"', '"文件路径"').replace('input.file', 'input.文件路径')
        chart = read_chart(raw)
        runner = self.pipeline(chart)
        _, prompt, done = self.calls.pop()
        done(0, '', accepted_pipeline_result(prompt, outputs={'版本号':'v2', 'count':2}))
        self.pump()
        script, _, done = self.calls.pop()
        self.assertEqual(script.inputs, {'tag':'v2'})
        done(0, '', receipt(path='报告.pdf'))
        self.pump()
        self.assertIn('核对 报告.pdf 和 2', self.calls.pop()[1])
        runner.notify_stop()
        with self.assertRaisesRegex(ValueError, '脚本输入名'):
            read_chart(raw.replace('"tag"', '"标签"'))

    def test_wsl_launch_preserves_environment_without_an_extra_shell(self):
        from ui.preview_exec import _default_spawn
        from unittest.mock import Mock
        import sys
        spawn = Mock()
        variables = {'WN_tag': '$(echo quoted)'}
        with patch.dict(sys.modules, {'winpty': Mock(PtyProcess=Mock(spawn=spawn)),
                                     'ui.terminal_widget': Mock(_build_full_environment=lambda: {'WSLENV':'EXISTING'})}):
            _default_spawn(['C:/Windows/System32/wsl.exe', '--cd', 'C:/temp', 'bash', '-c', 'echo "$WN_tag"'],
                           'C:/temp', environment=variables)
        self.assertEqual(spawn.call_args.args[0][3:], ['--exec', 'bash', '-c', 'echo "$WN_tag"'])
        self.assertEqual(spawn.call_args.kwargs['env'], dict(variables, WSLENV='EXISTING:WN_tag'))

    def test_report_and_only_declared_outputs_have_separate_storage_and_views(self):
        from core.md_plugins.flowchart_ai import render_pipeline_for_node
        chart = read_chart(self.raw)
        reports = {}
        with tempfile.TemporaryDirectory() as folder:
            runner = self.pipeline(chart, FlowOutputs(folder), reports.__setitem__)
            _, prompt, done = self.calls.pop()
            done(0, '', accepted_pipeline_result(prompt, '仅供审核的报告', outputs={
                'version':'v2', 'count':0, 'extra':'不可引用'}))
            runner.notify_stop()
            self.assertEqual(reports, {'查版本':'仅供审核的报告'})
            self.assertNotIn('仅供审核的报告', (Path(folder)/'outputs.json').read_text(encoding='utf8'))
            chart.nodes[0].status = 'ai_done'
            values = displayed_outputs(folder, chart)
            self.assertEqual(values, {'查版本': {'version':'v2','count':0}})
            old = '仅供审核的报告\n\n输出参数\n{"version": "v2", "count": 0}'
            fields = runtime_fields(chart.nodes[0], values, old)
            self.assertEqual(fields['conclusion'], reports['查版本'])
            self.assertEqual(runtime_fields(chart.nodes[1], values, '')['inputs'], {'tag':'v2'})
            self.assertNotIn(reports['查版本'], render_pipeline_for_node(
                chart, chart.nodes[0], previous=reports['查版本']))

    def test_only_report_and_unrequested_fields_do_not_become_loop_parameters(self):
        runner = self.loop()
        for _, _, _, _, send, done in self.calls:
            send(completion_result('报告写了 version=v1', 'done', 'checked', 'ok', {'extra':'v1'}))
            done(0)
        self.pump()
        self.assertTrue(all(row['status']=='failed' and not row['results'] for row in runner.rows))
        from core.md_plugins.node_parameters import accepted_node_result
        from core.md_plugins.loop_completion import parse_completion
        answer = receipt(extra='未声明')
        self.assertEqual(accepted_node_result(answer, 'loop_result', parse_completion(answer), []), ('checked', {}))

    def test_declared_loop_inputs_do_not_pull_in_previous_reports(self):
        runner = self.loop()
        node = self.plan['steps'][0][0]
        target = self.plan['steps'][1][0]
        runner.executors = {}
        row = dict(runner.rows[0], results=[dict(node=node, result=completion_result(
            '仅供查看', 'checked', 'ok', 'ok', {'version':'v1', 'count':0}))])
        prompt, inputs = runner._prepare(row, target, '核对 {{input.tag}}', self.plan['parameters'][target])
        self.assertIn('核对 v1', prompt)
        self.assertNotIn('仅供查看', prompt)
        self.assertEqual(inputs, {'tag':'v1'})
        runner.stop()

    def test_output_protocol_and_one_pass_substitution(self):
        self.assertEqual(script_result(['file'], 'log\n{"file":" a b "}\r\n'), ('', {'file': ' a b '}))
        self.assertEqual(script_result(['n', 'yes'], 'log\n{"n":0,"yes":false}'), ('', {'n': 0, 'yes': False}))
        self.assertEqual(script_result([], '{"report":"只写报告"}'), ('只写报告', {}))
        self.assertEqual(script_result(['n'], '{"outputs":{"n":0},"report":"已核对"}'), ('已核对', {'n':0}))
        for text in ('检查完毕', '{"n":null}', '', '{"yes":true}', '{"report":"n=3"}', '{"n":1,"n":2}'):
            with self.assertRaises(ValueError):
                script_result(['n'], text)
        self.assertTrue(input_text('{{input.x}}', {'x': '{{input.y}}', 'y': 'secret'}).startswith('{{input.y}}'))
