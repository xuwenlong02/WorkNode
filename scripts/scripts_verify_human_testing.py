"""Batch execution, human evidence and replay regressions. No real device calls."""
import asyncio
import ast
import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from threading import Event, RLock
import unittest
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PIL import Image
from core.ai_module.mcp.hypium_tool import batch, server
from core.bridge.ask_user import AskUserBridge
from core.ai_module.mcp.user_tool import make_confirm_payload
from core.testing.test_evidence import replay_prompt
from core.ai_module import pending_questions as pq
from ui.widgets.markdown_preview import MarkdownPreview
from ui.pending_questions_window import PendingQuestionsWindow


class FakeManager:
    available = True
    device_sn = None
    def __init__(self):
        self.lock = RLock()
        self.calls = []
        self.closed = False
    def connect(self, device_sn):
        self.calls.append(('connect', device_sn))
        self.device_sn = device_sn
        return self
    def capture_screen(self, path, in_pc):
        self.calls.append(('capture', path))
        Image.new('RGB', (1260, 2720), 'white').save(path)
    def shell(self, cmd, timeout):
        self.calls.append(('shell', cmd))
    def pull_file(self, remote, path, timeout):
        self.capture_screen(path, True)
    def close(self):
        self.closed = True


def case(actions=('ok', 'ok')):
    return {'title': '测试 <scenario>', 'preconditions': '已登录', 'final_check': '最终结果正确',
            'steps': [{'description': f'执行步骤 {i}', 'check': f'检查点 {i}',
                       'action': action, 'args': {}} for i, action in enumerate(actions, 1)]}


class HumanTesting(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.manager = FakeManager()
        self.cancelled = Event()
        self.actions = []
        def ok(): self.actions.append('ok')
        def fail():
            self.actions.append('fail')
            raise RuntimeError('operation failed')
        self.ops = {'ok': ok, 'fail': fail}
        self.cards = []
        self.patch = patch.object(batch, 'get_driver_manager', return_value=self.manager)
        self.patch.start()
        self.addCleanup(self.patch.stop)

    def run_cases(self, cases, callback=None):
        return batch.execute_batch(cases, 'REAL-SN', self.temp.name, self.ops, self.cancelled,
                                   callback or (lambda args, record: self.cards.append(make_confirm_payload(args))))

    def test_success_originals_summary_and_persistence(self):
        original = case()
        result = self.run_cases([original, original])
        self.assertEqual(len(self.cards), 2)
        self.assertEqual(original, case())  # execution does not mutate caller's plan
        paths = []
        for c in self.cards:
            evidence = c['questions'][0]['test_case']
            self.assertEqual(evidence['verdict'], 'pending_human')
            for step in evidence['steps']:
                self.assertEqual(step['status'], 'executed')
                paths.append(step['image'])
                with Image.open(step['image']) as img:
                    self.assertEqual(img.size, (1260, 2720))
            record = pq.new_record(c['_question_id'], 'p', 'run', 'session', questions=c['questions'])
            self.assertTrue(pq.add_pending(self.temp.name, record))
            self.assertTrue(pq.mark_answered(self.temp.name, record['id'], {'answers': {'0': 'PASS'}}))
            self.assertEqual(pq.find_pending(self.temp.name, record['id'])['questions'], c['questions'])
        self.assertEqual(len(set(paths)), 4)
        self.assertEqual(result['ai_image_calls'], 0)
        self.assertNotIn('base64', json.dumps(result))
        self.assertNotIn('image', json.dumps(result['cases']))
        self.assertTrue(self.manager.closed)

    def test_failure_stops_case_but_next_case_runs(self):
        result = self.run_cases([case(('ok', 'fail', 'ok')), case(('ok',))])
        steps = self.cards[0]['questions'][0]['test_case']['steps']
        self.assertEqual([s['status'] for s in steps], ['executed', 'failed', 'not_run'])
        self.assertTrue(Path(steps[1]['image']).is_file())
        self.assertEqual(self.actions, ['ok', 'fail', 'ok'])
        self.assertEqual(result['cases'][1]['execution_status'], 'completed')
        self.assertTrue(all('PASS' not in o['label'] for o in self.cards[0]['questions'][0]['options']))

    def test_screenshot_failure_cannot_pass(self):
        # Required verification screenshots still fail the case if capture fails.
        with patch.object(self.manager, 'capture_screen', side_effect=OSError('no space')):
            self.run_cases([case()])
        q = self.cards[0]['questions'][0]
        self.assertEqual(q['test_case']['steps'][0]['status'], 'failed')
        self.assertEqual(q['test_case']['steps'][1]['status'], 'not_run')
        self.assertNotIn('通过（PASS）', [o['label'] for o in q['options']])

    def test_preflight_rejects_whole_batch_without_device_action(self):
        invalid = case(('unknown',))
        with self.assertRaises(ValueError): self.run_cases([case(), invalid])
        invalid = case(); invalid['steps'][0]['args'] = {'invalid': 1}
        with self.assertRaises(TypeError): self.run_cases([invalid])
        self.assertEqual(self.manager.calls, [])

    def test_explicit_device_and_no_wrong_device_reuse(self):
        with self.assertRaises(ValueError):
            batch.execute_batch([case()], '', self.temp.name, self.ops, self.cancelled)
        self.manager.device_sn = 'ANOTHER-SN'
        with self.assertRaises(RuntimeError): self.run_cases([case()])
        self.assertEqual(self.manager.calls, [])

    def test_cancellation_and_card_failure_preserve_evidence(self):
        self.ops['cancel'] = self.cancelled.set
        result = self.run_cases([case(('cancel', 'ok')), case()])
        self.assertTrue(result['cancelled'])
        self.assertEqual(len(result['cases']), 1)
        self.assertEqual(self.cards[0]['questions'][0]['test_case']['steps'][1]['status'], 'not_run')
        self.cancelled.clear()
        def bad(*_): raise RuntimeError('delivery failed')
        result = self.run_cases([case(), case()], bad)
        self.assertEqual(len(result['cases']), 1)
        self.assertIn('confirmation_error', result['cases'][0])
        self.assertTrue(Path(result['cases'][0]['evidence']).exists())

    def test_system_screenshot_and_replay_use_same_steps(self):
        c = case(); c['steps'][0]['screenshot'] = 'system'
        self.run_cases([c])
        stored = self.cards[0]['questions'][0]['test_case']
        prompt = replay_prompt(stored, 'PHONE-123')
        plan = json.loads(prompt[prompt.index('{'):])
        self.assertEqual(plan['steps'][0]['description'], stored['steps'][0]['description'])
        self.assertEqual(plan['steps'][1]['screenshot'], 'app')
        self.assertEqual(plan['steps'][0]['screenshot'], 'system')
        self.assertNotIn('image', prompt)
        self.assertIn('PHONE-123', prompt)
        self.assertTrue(any(c[0] == 'shell' for c in self.manager.calls))

    def test_gallery_original_file_urls_and_escaped_content(self):
        self.run_cases([case()])
        payload = self.cards[0]
        resolved = PendingQuestionsWindow._resolved_images(None, payload, self.temp.name)
        self.assertTrue(all(url.startswith('file:') for url in resolved.values()))
        preview = MarkdownPreview.__new__(MarkdownPreview)
        html = preview._build_ask_user_html(payload['_question_id'], payload['questions'],
                                          pending=True, resolved_images=resolved)
        self.assertIn('test-step-slide" hidden', html)
        self.assertIn('data-src="file:', html)
        self.assertIn('执行步骤 1', html)
        self.assertIn('检查点 2', html)
        self.assertIn('最终检测点', html)
        self.assertIn('立即执行（真机复现）', html)
        self.assertNotIn('<scenario>', html)
        self.assertNotIn('base64,', html)
        # 批量卡片首次打开会从 _append_log 全量回放。HTML 块必须原样回放；
        # 若误走 Markdown 自动链接，src="file:///..." 会被改坏。
        preview._append_log = [('html', html)]
        replayed = preview._replay_append_log()
        self.assertEqual(replayed, html)
        self.assertNotIn('src="[file:', replayed)
        not_run = case(('ok',))
        not_run['steps'][0].update(status='not_run', image='')
        empty_html = preview._build_test_gallery(not_run, {})
        self.assertIn('本步骤未执行，因此没有截图', empty_html)
        self.assertNotIn('截图文件不存在或已移走', empty_html)
        bad = case(); bad['steps'][0]['image'] = 'data:image/jpeg;base64,abc'
        with self.assertRaises(ValueError): make_confirm_payload({'test_case': bad})

    def test_mcp_returns_without_human_answer_and_no_image_tool(self):
        bridge = AskUserBridge()
        bridge.configure(lambda qid, payload: self.cards.append(payload))
        with patch.object(server, 'get_driver_manager', return_value=self.manager), \
             patch.object(server, '_BATCH_OPERATIONS', self.ops), \
             patch.object(server, 'create_sdk_mcp_server', side_effect=lambda **kwargs: kwargs):
            cfg = server.build_hypium_mcp_server(bridge, self.temp.name)
        self.assertNotIn('hypium_view_shot', [t.name for t in cfg['tools']])
        handler = next(t for t in cfg['tools'] if t.name == 'hypium_run_batch').handler
        with patch.object(server, '_BATCH_OPERATIONS', self.ops):
            response = asyncio.run(asyncio.wait_for(handler({'device_sn': 'REAL-SN', 'cases': [case()]}), 3))
        self.assertEqual(len(self.cards), 1)
        self.assertEqual(bridge._pending, {})
        self.assertTrue(all(c['type'] == 'text' for c in response['content']))
        data = json.loads(response['content'][0]['text'])
        self.assertEqual(data['cases'][0]['confirmation_id'], self.cards[0]['_question_id'])

    def test_gallery_javascript_navigation(self):
        if not shutil.which('node'): self.skipTest('Node unavailable')
        tree = ast.parse(Path('ui/widgets/markdown_preview.py').read_text(encoding='utf-8'))
        template = next(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
                        and isinstance(n.value, str) and 'function wbTestStep' in n.value)
        js = re.search(r'function wbTestStep.*?\n        }', template, re.S).group()
        stub = '''
const assert = require('assert');
const images = [0,1,2].map(i => ({dataset:{src:'file:'+i},getAttribute(){return this.src}}));
const slides = images.map(img => ({hidden:false,querySelector(){return img}}));
const position={},select={};
const gallery={dataset:{index:'0'},querySelectorAll(){return slides},
querySelector(s){return s==='select'?select:position}};
const button={closest(){return gallery}};
wbTestStep(button,1); assert.equal(gallery.dataset.index,'1');
assert.equal(images[1].src,'file:1'); assert(slides[0].hidden); assert(!slides[1].hidden);
wbTestStep(button,0,2); assert.equal(select.value,'2');
wbTestStep(button,1); assert.equal(position.textContent,'1 / 3');
wbTestStep(button,-1); assert.equal(gallery.dataset.index,'2');
'''
        subprocess.run(['node'], input=js + stub, text=True, encoding='utf-8', check=True)

    def test_timed_out_queued_tool_does_not_execute_later(self):
        handler = server._make_handler({'name': 'test_action', 'description': 'test',
                                       'schema': {'type': 'object', 'properties': {}}, 'func': self.ops['ok']})
        async def exercise():
            self.manager.lock.acquire()
            try:
                result = await handler.handler({})
                self.assertIn('false', result['content'][0]['text'])
            finally:
                self.manager.lock.release()
        with patch.object(server, 'get_driver_manager', return_value=self.manager), \
             patch.object(server, 'TOOL_TIMEOUT_SEC', 0.03):
            asyncio.run(exercise())
        self.assertEqual(self.actions, [])

    def test_failed_push_is_reported_and_stops_batch(self):
        bridge = AskUserBridge()
        def broken(*_): raise RuntimeError('UI unavailable')
        bridge.configure(broken)
        with patch.object(server, 'get_driver_manager', return_value=self.manager), \
             patch.object(server, '_BATCH_OPERATIONS', self.ops), \
             patch.object(server, 'create_sdk_mcp_server', side_effect=lambda **kw: kw):
            cfg = server.build_hypium_mcp_server(bridge, self.temp.name)
            handler = next(t for t in cfg['tools'] if t.name == 'hypium_run_batch').handler
            response = asyncio.run(handler({'device_sn': 'REAL-SN', 'cases': [case(), case()]}))
        result = json.loads(response['content'][0]['text'])
        self.assertEqual(len(result['cases']), 1)
        self.assertIn('confirmation_error', result['cases'][0])

    def test_replay_dispatch_starts_fresh_without_selected_skills(self):
        from ui.start_work import StartWorkPanel
        self.run_cases([case()])
        card = self.cards[0]
        record = pq.new_record(card['_question_id'], 'project', 'run', 'old-session', questions=card['questions'])
        pq.add_pending(self.temp.name, record)
        dispatched = []
        panel = SimpleNamespace(_project=SimpleNamespace(local_path=self.temp.name),
                                _require_project=lambda: True, _any_run_alive=lambda: False,
                                ai_output_signal=SimpleNamespace(emit=lambda _: None),
                                _analysis_log=lambda owner, text: None,
                                _dispatch_ai_run=lambda *args, **kwargs: dispatched.append((args, kwargs)))
        prompt = replay_prompt(card['questions'][0]['test_case'], 'REAL-SN')
        panel._discover_replay_device = lambda case, owner='': StartWorkPanel._start_replay_on_device(panel, case, ['REAL-SN'], owner)
        StartWorkPanel.handle_pending_repro(panel, record['id'], 'old-session', prompt)
        args, kwargs = dispatched[0]
        self.assertEqual(args[0], prompt)
        self.assertEqual(kwargs['skills_override'], [])
        self.assertIsNotNone(kwargs['session_sink'])
        self.assertFalse(kwargs.get('session_resume_id'))


    def test_setup_without_screenshot_and_replay(self):
        c = case()
        c['steps'][0].update(description='冷启动（准备动作）', screenshot='none')
        result = self.run_cases([c])
        self.assertEqual(result['cases'][0]['screenshots'], 1)
        self.assertEqual(result['cases'][0]['execution_status'], 'completed')
        question = self.cards[0]['questions'][0]
        stored = question['test_case']
        self.assertEqual(stored['steps'][0]['image'], '')
        self.assertEqual(stored['steps'][0]['status'], 'executed')
        self.assertNotEqual(question['options'][0]['label'], '确认失败')
        plan = json.loads(replay_prompt(stored).split('以下内容与确认卡片的步骤内容同源：\n')[1])
        self.assertEqual(plan['steps'][0]['screenshot'], 'none')
        # Cold start is screenshot-worthy when the case actually tests startup.
        self.manager.calls.clear()
        c['steps'][0]['screenshot'] = 'app'
        result = self.run_cases([c])
        self.assertEqual(result['cases'][0]['screenshots'], 2)

    def test_failed_preparation_stops_without_capture(self):
        c = case(('fail', 'ok'))
        c['steps'][0]['screenshot'] = 'none'
        result = self.run_cases([c])
        self.assertEqual(result['cases'][0]['screenshots'], 0)
        self.assertEqual(result['cases'][0]['execution_status'], 'failed')
        self.assertEqual(self.cards[0]['questions'][0]['options'][0]['label'], '确认失败')


if __name__ == '__main__':
    unittest.main(verbosity=2)
