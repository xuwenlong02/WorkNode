"""AI 阶段分组：交替/并发/重载/真实路由，以及浏览器中的增量 DOM。"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.output_phases import phase_marker, wrap_output_phases, fenced_output, phase_for_change
from core.ai_module.ai_run_group import build_run_marker, wrap_run_groups
from scripts.scripts_verify_code_changes import (
    _FakeWeb, _FakeChannel, _FakeLinkPage, TestToolDiffSuppression, _files,
)
import ui.preview_link_page as preview_link_page
from PyQt6.QtWidgets import QApplication
import ui.widgets.markdown_preview as mdp


class PhaseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([sys.argv[0]])
        view_patch = patch('ui.components.diagram_web_view.DiagramWebView', _FakeWeb)
        view_patch.start()
        cls.addClassCleanup(view_patch.stop)
        mdp.QWebEngineView, mdp.QWebChannel = _FakeWeb, _FakeChannel
        # 真 PreviewLinkPage 是 QWebEnginePage，offscreen 构造即原生中止
        preview_link_page.PreviewLinkPage = _FakeLinkPage

    def test_run_snapshot_report_stays_before_summary_in_live_and_saved_history(self):
        from core.ai_module.project_context import build_project_context
        from core.ai_module.run_snapshots import RunSnapshots
        from core.ai_module.ai_output import read_session_output
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)/'main.py'
            path.write_text('before\n', encoding='utf-8')
            snapshots = RunSnapshots(build_project_context(folder, {}, ''))
            snapshots.start()
            path.write_text('after\n', encoding='utf-8')
            report = snapshots.finish()
            win, ctx = TestToolDiffSuppression()._make_win()
            preview = mdp.MarkdownPreview()
            ctx.output_target = preview
            run = ctx.begin_run(output_widget=preview, session_id='fixture')
            ctx.ai_out_project_dir = folder
            ctx.ai_output = SimpleNamespace(owns=lambda target: True)
            win._maybe_raise_ai_dock = lambda *_: None
            win._handle_ai_output(ctx, run.run_id, report, 'code_changes')
            win._handle_ai_output(ctx, run.run_id, 'AI 最终总结', 'success')
            self.assertEqual(run.code_changes_report, report)
            self.assertEqual(run.result_parts, ['AI 最终总结'])
            for html in (wrap_output_phases(preview._replay_append_log()),
                         wrap_output_phases(preview._markdown_to_html(read_session_output(folder, 'fixture')))):
                self.assertLess(html.index('本次代码修改'), html.index('AI 最终总结'))
                self.assertIn('<summary class="chg-file-head">', html)
                self.assertIn('color:#1a7f37', html)
                self.assertNotIn('[code_changes]', html)

    def test_alternating_and_parallel(self):
        text = (build_run_marker('run001', 'A', 0) + phase_marker('analysis') + '<p>A1</p>'
                + build_run_marker('run002', 'B', 1) + phase_marker('analysis') + '<p>B1</p>'
                + build_run_marker('run001', 'A', 0) + phase_marker('development') + '<p>A2</p>'
                + phase_marker('analysis') + '<p>A3</p>' + phase_marker('summary') + '<p>A4</p>')
        html = wrap_run_groups(text, body_transform=wrap_output_phases)
        self.assertEqual(html.count('class="ai-phase ai-phase-analysis"'), 3)
        self.assertEqual(html.count('class="ai-phase ai-phase-development"'), 1)
        self.assertNotIn('<h3>开发修改</h3>', html)
        self.assertLess(html.index('A1'), html.index('A2'))
        self.assertLess(html.index('A2'), html.index('A3'))
        self.assertLess(html.index('A3'), html.index('A4'))
        self.assertLess(html.index('A4'), html.index('B1'))
        self.assertNotIn('AI_PHASE:', html)
        self.assertEqual(wrap_output_phases('<p>old history</p>'), '<p>old history</p>')

    def test_literal_tools_and_temporary_script(self):
        raw = '```\n<!-- AI_PHASE:summary -->\n<script>bad()</script>'
        preview = mdp.MarkdownPreview()
        html = preview._markdown_to_html(fenced_output(raw))
        self.assertNotIn('<script>bad()', html)
        self.assertNotIn('class="ai-phase', wrap_output_phases(html))
        self.assertEqual(phase_for_change({'existed_before': False, 'reason': '创建临时诊断脚本排查问题'}), 'analysis')
        self.assertEqual(phase_for_change({'existed_before': True, 'reason': '修复诊断脚本'}), 'development')
        self.assertEqual(phase_for_change({'existed_before': False}), 'development')

    def test_real_routing_and_cards(self):
        win, ctx = TestToolDiffSuppression()._make_win()
        preview = mdp.MarkdownPreview()
        ctx.output_target = preview
        win._code_change_groups = {}
        win._connect_target_answer_signals = lambda target: None
        run = ctx.begin_run(output_widget=preview)
        preview.begin_run_group(run.run_id, '测试', 0)
        win._handle_ai_output(ctx, run.run_id, '定位边界条件', 'assistant')
        for i in (1, 2):
            record = dict(change_id=f'change{i}', file_path='E:/example/a.py',
                          before='old\n', after='new\n', reason_key='same',
                          reason='修复边界条件', existed_before=True, tool='Edit')
            win._handle_code_change(ctx, run.run_id, record['change_id'], json.dumps(record))
            win._handle_ai_output(ctx, run.run_id, '运行验证', 'thinking')
        win._handle_ai_output(ctx, run.run_id, '修复完成，验证通过。', 'success')
        self.assertEqual(run.result_parts, ['修复完成，验证通过。'])
        # 分析之后的同原因修改应出现在新开发段，而不是移回旧段。
        self.assertEqual(len(win._code_change_groups), 2)
        html = wrap_run_groups(preview._replay_append_log(), body_transform=wrap_output_phases)
        self.assertEqual(html.count('class="change-card"'), 2)
        self.assertNotIn('class="change-file" open', html)  # 审阅卡文件行默认收起（类 PR 惯例，展开由用户决定）
        self.assertIn('class="ai-phase ai-phase-summary"', html)
        win._handle_ai_error(ctx, run.run_id, '可见错误')
        self.assertEqual(run.output_phase, 'plain')

    def test_browser_incremental_and_reload(self):
        browser = next((p for p in (
            Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),
            Path('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'),
        ) if p.exists()), None)
        if browser is None:
            self.skipTest('Chrome/Edge unavailable')
        preview = mdp.MarkdownPreview()
        template = preview._html_template
        start = template.index('function wbAppendTarget')
        end = template.index('// 「▶ 执行流程」', start)
        js = template[start:end]
        # 内联高亮脚本本身含 "<style>" 字符串；取模板最后的真实主样式表。
        css = template.rsplit('<style>', 1)[1].split('</style>', 1)[0]
        card = preview._build_change_card_html('demo', 'run001', '修复空输入导致的异常，并补齐边界验证。', _files())
        chunks = [phase_marker('analysis'), '<p>读取源码、检查调用路径并运行诊断命令。</p>',
                  phase_marker('development'), card, phase_marker('analysis'), '<p>运行测试确认行为。</p>',
                  phase_marker('summary'), '<p>已修复空输入问题，相关验证通过。</p>']
        replay = wrap_output_phases(''.join(chunks))
        assertions = '''
        function append(root, html) {
            var temp = document.createElement('div'); temp.innerHTML = html;
            while (temp.firstChild) wbAppendPhaseNode(root, temp.removeChild(temp.firstChild));
        }
        function check(value, message) { if (!value) throw new Error(message); }
        try {
            var root = document.getElementById('live');
            append(root, chunks[0]);
            var activeThought = root.querySelector('details.ai-phase-analysis');
            check(activeThought.open, 'analysis expands while streaming');
            activeThought.open = false;
            append(root, chunks[1]);
            check(!activeThought.open, 'streaming respects manual collapse');
            activeThought.open = true;
            chunks.slice(2).forEach(html => append(root, html));
            check(root.querySelectorAll('.ai-phase').length === 4, 'alternating phases');
            var thought = root.querySelector('details.ai-phase-analysis');
            check(getComputedStyle(thought).color === 'rgb(122, 129, 140)', 'analysis gray styling');
            check(!thought.open, 'finished analysis collapses on phase change');
            thought.open = true;
            check(thought.open, 'analysis can expand');
            check(!root.querySelector('.change-file').open, 'file row collapsed by default');
            check(!root.querySelector('.ai-phase-development > h3'), 'streamed development has no heading');
            check(!document.querySelector('#replay .ai-phase-development > h3'), 'replayed development has no heading');
            var diffCard = root.querySelector('.change-file');
            check(getComputedStyle(diffCard).borderTopStyle === 'solid', 'file row has its own border');
            check(getComputedStyle(diffCard.querySelector('.chg-added')).color === 'rgb(26, 127, 55)', 'added line count is green');
            check(getComputedStyle(diffCard.querySelector('.chg-removed')).color === 'rgb(192, 57, 43)', 'removed line count is red');
            check(!diffCard.querySelector('.chg-reason'), 'reason outside file rows');
            check(getComputedStyle(root.querySelector('.change-card')).borderTopStyle === 'none', 'outer group is not a card');
            var copies = [], answers = [];
            var bridge = {onCopyText:(text,done)=>{copies.push(text);done(true);},
                onChangeAnswered:(id,answer)=>answers.push([id,answer])};
            var copy = diffCard.querySelector('.chg-copy');
            copy.click();
            check(copies[0] === diffCard.querySelector('.chg-diff code').textContent, 'copy exact file diff');
            check(!diffCard.open && diffCard.dataset.state === 'pending' && answers.length === 0, 'copy leaves expansion and review state unchanged');
            diffCard.querySelector('.chg-accept').click();
            check(diffCard.dataset.state === 'answered' && answers.length === 1, 'accept still reaches host');
            copy.click();
            check(copies.length === 2 && getComputedStyle(copy).pointerEvents !== 'none', 'copy available after accepting');
            var head = diffCard.querySelector('.chg-file-head'), actions = diffCard.querySelector('.chg-actions');
            function aligned() {
                var a=actions.getBoundingClientRect(), h=head.getBoundingClientRect();
                var buttons=[...actions.querySelectorAll('button')].map(b=>b.getBoundingClientRect());
                check(Math.abs(buttons[buttons.length-1].right-h.right)<1 && a.left>=h.left, 'last action button aligned at right edge');
                check(buttons.every((b,i)=>i===0 || Math.abs(b.left-buttons[i-1].right-6)<1), 'buttons stay together');
            }
            aligned();
            root.style.width='320px';
            head.querySelector('code').textContent='src/'+'long_directory/'.repeat(8)+'中文.py';
            aligned();
            root.style.width='';
            head.querySelector('code').textContent='src/a.py';
            check(root.querySelector('.ai-phase-summary').textContent.includes('已修复'), 'visible summary');
            var restored = document.getElementById('replay');
            append(restored, '<p>总结补充</p>');
            check(restored.querySelector('.ai-phase-summary').textContent.includes('总结补充'), 'reload continues phase');
            append(restored, '<!-- AI_PHASE:analysis --><p>后续分析</p>');
            check(restored.querySelectorAll('.ai-phase').length === 5, 'reload switches phase');
            var other = document.createElement('div');
            append(other, '<!-- AI_PHASE:analysis --><p>另一个 run</p>');
            check(other.querySelector('details').open, 'parallel analysis expands independently');
            check(!root.textContent.includes('另一个 run'), 'run isolation');
            append(root, '<!-- AI_PHASE:plain --><p id="warning">错误或需要确认</p>');
            check(root.querySelector('#warning').parentNode === root, 'attention outside collapsed phase');
            check(other.querySelector('details').open, 'other run is not collapsed');
            document.title = 'PHASE_TEST_PASS';
        } catch (error) { document.title = 'FAIL: ' + error.message; }
        '''
        page = ('<!doctype html><meta charset="utf-8"><style>'
                + mdp._read_asset('github-markdown.min.css') + mdp._read_asset('markdown_base.css') + css
                + 'body{max-width:960px;margin:24px auto;}#replay{display:none}</style>'
                + '<body class="markdown-body"><div id="live"></div><div id="replay">' + replay + '</div><script>'
                + mdp._read_asset('change_cards.js') + '\n' + js + '\nvar chunks=' + json.dumps(chunks) + ';' + assertions + '</script>')
        artifact = ROOT / '.worknode/ai-output-phases-preview.html'
        artifact.write_text(page, encoding='utf-8')
        with tempfile.TemporaryDirectory() as profile:
            result = subprocess.run([str(browser), '--headless', '--disable-gpu', '--no-first-run',
                '--no-default-browser-check', '--user-data-dir=' + profile, '--dump-dom', artifact.as_uri()],
                capture_output=True, encoding='utf-8', errors='replace', timeout=35,
                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            title = re.search(r'<title>(.*?)</title>', result.stdout)
            self.assertEqual(title.group(1) if title else '', 'PHASE_TEST_PASS', result.stderr[-1000:])


if __name__ == '__main__':
    unittest.main(verbosity=2)
