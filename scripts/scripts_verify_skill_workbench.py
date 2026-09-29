"""技能工作台面板离屏回归：检测 → 决策 → 补丁 → 应用/保存 → 测试/停止全链路（FakeAI，零真模型）。

Fake 策略：
- ``run_cpu`` 同步执行（真实线程池语义的同步替身）；``detect_tools`` 打桩防真 subprocess；
- ``ui.skill_test_runner.QTimer`` 打桩为同步泵（``singleShot`` 立即执行），驱动执行器整链；
- FakeAI.run_ai 记录 kwargs 返回 'run-1'，``finish`` 回放 on_result/on_finished。
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import skill_testing as st
from core.skill_authoring import CATEGORIES, Draft, apply_draft
from core.skill_external_tools import ALIYUN_MIRROR, TOOLS, pip_install_argv
from core.skill_issues import load_health, load_latest_review_run
from ui.skill_manager import SkillManagerPanel
from PyQt6.QtWidgets import QApplication, QMessageBox, QWidget

app = QApplication.instance() or QApplication([])


def draft(name='sample', body='检查输入；适用范围明确；失败退出；验证结果。'):
    return Draft(name, f'---\nname: {name}\ndescription: 示例技能\n---\n# 使用\n{body}\n',
                 [dict(id=c, category=c, input='用户输入', expected='可观察结果') for c in CATEGORIES], '修改说明')


def review_json(*items):
    return json.dumps(dict(issues=list(items), note=''), ensure_ascii=False)


def item(severity, anchor, problem, new_text):
    return dict(severity=severity, section='使用', anchor=anchor, problem=problem, evidence='依据',
                suggestions=[dict(label='改写', new_text=new_text)])


def judge_ok():
    return json.dumps(dict(verdict='pass', reason='输出符合预期', evidence='包含验证结果'), ensure_ascii=False)


class FakePreview(QWidget):
    def set_markdown(self, text): self.text = text
    def append_markdown(self, text): self.text = getattr(self, 'text', '') + text


class FakeAI:
    def run_ai(self, **kwargs):
        self.kwargs = kwargs
        return 'run-1'

    def finish(self, text, code=0, error=''):
        self.kwargs['on_result'](text)
        self.kwargs['on_finished'](code, error)


def sync_cpu(work, on_result=None, on_error=None):
    try:
        value = work()
    except Exception as exc:  # noqa: BLE001 — 桩：把异常送 on_error，对齐 run_cpu 行为
        if on_error:
            on_error(str(exc))
        return MagicMock(name='signals')
    if on_result:
        on_result(value)
    return MagicMock(name='signals')


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name) / 'skills'
        self.root.mkdir()
        self.worknode = Path(self.temp.name) / '.worknode'
        self.ai = FakeAI()
        self._cpu = patch('ui.skill_manager.run_cpu', side_effect=sync_cpu)
        self._detect = patch('ui.skill_manager.detect_tools', return_value={})
        self._timer = patch('ui.skill_test_runner.QTimer')
        timer = self._timer.start()
        timer.singleShot.side_effect = lambda ms, fn: fn()
        self._cpu.start()
        self._detect.start()
        self.panel = SkillManagerPanel(main_window=self.ai, preview_factory=FakePreview)
        self.panel._get_skill_dir = lambda: str(self.root)
        self.panel._get_worknode_dir = lambda: str(self.worknode)

    def tearDown(self):
        self.panel.close()
        self._detect.stop()
        self._cpu.stop()
        self._timer.stop()
        self.temp.cleanup()

    def drafts_dir(self):
        return self.worknode / 'skill-drafts'

    def add_draft_entry(self, name='sample'):
        payload = dict(name=name, root=str(self.root.resolve()), original='', expected=None,
                       skill_md=draft(name).skill_md, test_cases=draft(name).cases, report='')
        self.panel._drafts_dir().mkdir(parents=True, exist_ok=True)
        self.panel._write_json(self.panel._drafts_dir() / f'{name}-abc123.json', payload)

    def test_select_entry_and_badge_lifecycle(self):
        target, _ = apply_draft(self.root, draft())
        (target / 'broken.py').write_text('def broken(', encoding='utf-8')
        self.panel._refresh_skills()
        entry = self.panel._current_entry()
        self.assertEqual((entry['kind'], entry['name']), ('skill', 'sample'))
        self.assertIn('检查输入', self.panel.source_view.source_text())
        self.assertEqual(len(self.panel.test_lab.cases()), len(CATEGORIES))
        self.assertTrue(self.panel.skill_list.item(0).text().startswith('⚪'))  # 未检
        # 本地静态检测（无 AI）：broken.py 语法错 → 🔴 + 审查 run 落盘
        self.panel._on_run_detection({'static': True, 'external': False, 'ai': False,
                                      'requirement': ''})
        self.assertTrue(self.panel.skill_list.item(0).text().startswith('🔴'))
        self.assertGreaterEqual(self.panel.issue_board.issues().__len__(), 1)
        self.assertEqual(self.panel.issue_board.issues()[0].severity, 'high')
        self.assertIn('检测完成', self.panel.status_label.text())
        health = load_health(self.worknode, 'sample')
        self.assertGreaterEqual(health['static_errors'], 1)
        payload, _ = load_latest_review_run(self.worknode, 'sample')
        self.assertTrue(payload['issues'])
        index = self.panel.detail_tabs.indexOf(self.panel.issue_board)
        self.assertIn('检测 (', self.panel.detail_tabs.tabText(index))
        self.assertEqual(self.panel.issue_board.run_btn.text(), '▶ 运行检测')  # 运行态已复位

    def test_draft_entry_static_detection_green(self):
        self.add_draft_entry()
        self.panel._refresh_skills()
        self.panel._select_entry('sample', kind='draft')
        self.assertEqual(self.panel._current_entry()['kind'], 'draft')
        self.assertIn('（草稿）', self.panel.skill_heading.text())
        self.panel._on_run_detection({'static': True, 'external': False, 'ai': False,
                                      'requirement': ''})
        # 干净草稿 + 无附件目录 → 无问题 → 🟢
        self.assertEqual(self.panel.issue_board.issues(), [])
        self.assertIn('未发现问题', self.panel.status_label.text())
        self.assertTrue(self.panel.skill_list.item(0).text().startswith('🟢'))

    def test_draft_ai_review_requirement_and_patch_apply(self):
        self.add_draft_entry()
        self.panel._refresh_skills()
        self.panel._select_entry('sample', kind='draft')
        self.panel._on_run_detection({'static': False, 'external': False, 'ai': True,
                                      'requirement': '要覆盖失败场景'})
        self.assertIn('🔍 检测', self.ai.kwargs['run_label'])
        self.assertIn('Write', self.ai.kwargs['disallowed_tools'])
        self.assertIn('要覆盖失败场景', self.ai.kwargs['user_prompt'])
        self.ai.finish(review_json(item('建议', '适用范围明确；失败退出', '建议补失败处理',
                                        '适用范围受限；失败立即退出')))
        board = self.panel.issue_board
        self.assertEqual(len(board.issues()), 1)
        self.assertIsNotNone(board.issues()[0].span)  # 锚点已定位 → 可打补丁
        board.card('ISS-001').set_decision({'action': 'accept', 'suggestion': 0})
        with patch('ui.skill_manager.QMessageBox.information'):
            self.panel._on_apply_decisions()
        self.assertIn('适用范围受限；失败立即退出', self.panel.source_view.source_text())
        data = json.loads((self.drafts_dir() / 'sample-abc123.json').read_text(encoding='utf-8'))
        self.assertIn('适用范围受限', data['skill_md'])
        # 同秒两次落盘（publish + save_state）文件名 uuid 定序不稳，扫全量 run 断 applied
        runs = list((self.worknode / 'skill-reviews' / 'sample').glob('*.json'))
        applied = [a for p in runs
                   for a in (json.loads(p.read_text(encoding='utf-8')).get('applied') or [])]
        self.assertIn('ISS-001', applied)

    def test_skill_ai_review_apply_backup_register(self):
        apply_draft(self.root, draft())
        self.panel._refresh_skills()
        self.panel._on_run_detection({'static': False, 'external': False, 'ai': True,
                                      'requirement': ''})
        self.ai.finish(review_json(
            item('警告', '检查输入；适用范围', '开头要点明输入类型', '先检查输入类型；再判断适用范围'),
            item('建议', '适用范围明确；失败退出', '建议补失败处理', '适用范围受限；失败立即退出')))
        board = self.panel.issue_board
        self.assertEqual(len(board.issues()), 2)
        self.assertEqual((board.issues()[0].issue_id, board.issues()[0].severity),
                         ('ISS-001', 'medium'))  # 警告 排在 建议 前
        board.card('ISS-002').set_decision({'action': 'accept', 'suggestion': 0})
        registry = MagicMock()
        with patch('ui.skill_manager.QMessageBox.information'), \
                patch('core.ai_module.skills.get_skill_registry', return_value=registry):
            self.panel._on_apply_decisions()
        registry.register_file.assert_called_once()
        new_md = (self.root / 'sample' / 'SKILL.md').read_text(encoding='utf-8')
        self.assertIn('适用范围受限；失败立即退出', new_md)
        self.assertIn('检查输入；适用范围', new_md)  # ISS-001 未决不动
        self.assertTrue(list((self.root / '.worknode' / 'skill-backups' / 'sample').glob('*')))
        self.assertIn('适用范围受限', self.panel.source_view.source_text())
        self.assertTrue(self.panel.skill_list.item(0).text().startswith('⚪'))  # sha 已变 → 未检

    def test_stale_anchor_conflict_never_writes(self):
        apply_draft(self.root, draft())
        self.panel._refresh_skills()
        self.panel._on_run_detection({'static': False, 'external': False, 'ai': True,
                                      'requirement': ''})
        self.ai.finish(review_json(item('建议', '这段文字不存在于技能文档里', '某建议', '无所谓')))
        card = self.panel.issue_board.card('ISS-001')
        self.assertFalse(card.is_patchable())
        card.set_decision({'action': 'accept', 'suggestion': 0})
        with patch('ui.skill_manager.QMessageBox.question',
                   return_value=QMessageBox.StandardButton.Yes) as ask, \
                patch('ui.skill_manager.QMessageBox.information') as info:
            self.panel._on_apply_decisions()
        ask.assert_called_once()
        info.assert_called_once()
        self.assertIn('检查输入', (self.root / 'sample' / 'SKILL.md').read_text(encoding='utf-8'))

    def test_save_conflict_rejected_disk_untouched(self):
        apply_draft(self.root, draft())
        self.panel._refresh_skills()
        self.panel.source_view.set_source(draft(body='冲突版本的正文').skill_md)
        with patch('ui.skill_manager.snapshot', return_value={'SKILL.md': 'stale'}), \
                patch('ui.skill_manager.QMessageBox.warning') as warning:
            self.panel._on_save_source()
        warning.assert_called_once()
        self.assertIn('检查输入', (self.root / 'sample' / 'SKILL.md').read_text(encoding='utf-8'))
        self.assertIn('冲突版本的正文', self.panel.source_view.source_text())  # 编辑区内容保留

    def test_install_tool_argv_and_dispatch(self):
        self.assertEqual(pip_install_argv('ruff'),
                         [sys.executable, '-m', 'pip', 'install', 'ruff', '--index-url', ALIYUN_MIRROR])
        self.assertFalse(TOOLS['shellcheck'].pip_package)  # shellcheck 无 pip 包 → 仅指引
        with patch('ui.skill_manager.pip_install', return_value=(True, 'ok')) as install:
            self.panel._on_install_tool('ruff')
        install.assert_called_once_with('ruff')
        self.assertEqual(self.panel.status_label.text(), '✅ ruff 安装完成')
        with patch('ui.skill_manager.QMessageBox.information') as info:
            self.panel._on_install_tool('shellcheck')
        info.assert_called_once()

    def test_cost_gate_then_first_launch_kwargs(self):
        apply_draft(self.root, draft())
        self.panel._refresh_skills()
        cases = self.panel.test_lab.cases()
        with patch('ui.skill_manager.QMessageBox.question',
                   return_value=QMessageBox.StandardButton.No):
            self.panel._on_run_tests()
        self.assertIsNone(self.panel._test_runner)
        self.assertIsNone(self.panel._request_id)
        with patch('ui.skill_manager.QMessageBox.question',
                   return_value=QMessageBox.StandardButton.Yes) as ask:
            self.panel._on_run_tests()
        ask.assert_called_once()
        self.assertIn('次 AI 运行', ask.call_args[0][2])
        runner = self.panel._test_runner
        self.assertIsNotNone(runner)
        kwargs = self.ai.kwargs
        self.assertIn('执行', kwargs['run_label'])
        self.assertEqual(kwargs['cwd'], str(st.sandbox_dir(runner.run_dir, cases[0]['id'])))
        self.assertEqual(kwargs['max_turns'], 8)
        self.assertEqual(kwargs['workspace_key'], '_skill')
        self.assertIn('Bash', kwargs['disallowed_tools'])
        self.assertFalse(kwargs['enable_history'])
        self.assertIs(kwargs['output_widget'], self.panel.skill_ai_output)
        with patch('core.ai_module.client.stop_claude'):
            self.panel._stop_operation()
        self.assertIsNone(self.panel._test_runner)

    def test_full_batch_all_pass_and_health_green(self):
        apply_draft(self.root, draft())
        self.panel._refresh_skills()
        with patch('ui.skill_manager.QMessageBox.question',
                   return_value=QMessageBox.StandardButton.Yes):
            self.panel._on_run_tests()
        runner = self.panel._test_runner
        steps = 0
        while self.panel._test_runner is not None:
            steps += 1
            self.assertLess(steps, 60)
            if '评审' in self.ai.kwargs['run_label']:
                self.ai.finish(judge_ok())
            else:
                self.ai.finish('已按技能处理输入，并给出验证结果。')
        self.assertEqual(steps, 2 * len(CATEGORIES))  # 每用例 执行+评审 两步
        report = st.load_report(runner.run_dir)
        self.assertIsNotNone(report)
        self.assertEqual([c['verdict'] for c in report['cases']], ['pass'] * len(CATEGORIES))
        self.assertFalse(report.get('stopped'))
        self.assertIn('✅', self.panel.status_label.text())
        self.assertIsNone(self.panel._request_id)
        self.assertFalse(self.panel.stop_btn.isVisible())
        health = load_health(self.worknode, 'sample')
        self.assertEqual(health['test_total'], len(CATEGORIES))
        self.assertEqual(health['test_failed'], 0)
        self.assertTrue(self.panel.skill_list.item(0).text().startswith('🟢'))
        self.assertGreaterEqual(len(st.list_reports(self.worknode, 'sample')), 1)

    def test_stop_mid_run_stops_inflight_client_and_finishes(self):
        apply_draft(self.root, draft())
        self.panel._refresh_skills()
        with patch('ui.skill_manager.QMessageBox.question',
                   return_value=QMessageBox.StandardButton.Yes):
            self.panel._on_run_tests()
        run_dir = self.panel._test_runner.run_dir
        run_id = self.panel._run_id
        self.assertTrue(run_id)
        with patch('core.ai_module.client.stop_claude') as stop:
            self.panel._stop_operation()
        from core.ai_module.client import run_client_key
        stop.assert_called_once_with(run_client_key('_skill', run_id))  # notify_stop 前已捕获
        self.assertIsNone(self.panel._test_runner)
        self.assertIsNone(self.panel._request_id)
        self.assertIn('⏹', self.panel.status_label.text())
        report = st.load_report(run_dir)
        self.assertIsNotNone(report)
        self.assertTrue(report.get('stopped'))

    def test_supplement_cases_merge_and_persist(self):
        apply_draft(self.root, draft())
        self.panel._refresh_skills()
        before = len(self.panel.test_lab.cases())
        self.panel._on_supplement_cases()
        self.assertIn('🎲', self.ai.kwargs['run_label'])
        added = [dict(id='extra-1', category=CATEGORIES[0], input='边界输入', expected='正确处理')]
        self.ai.finish('```json\n' + json.dumps(added, ensure_ascii=False) + '\n```')
        cases = self.panel.test_lab.cases()
        self.assertEqual(len(cases), before + 1)
        self.assertIn('extra-1', [c['id'] for c in cases])
        disk = json.loads((self.root / 'sample' / 'skill-tests.json').read_text(encoding='utf-8'))
        self.assertIn('extra-1', [c['id'] for c in disk])

    def test_source_wiring_guards(self):
        src = (Path(__file__).resolve().parents[1] / 'ui' / 'skill_manager.py').read_text(encoding='utf-8')
        for needle in ("workspace_key='_skill'", 'enable_history=False', 'estimate_run_cost',
                       'QMessageBox.question', 'notify_stop', 'run_client_key',
                       'disallowed_tools=list(_AI_DISALLOWED_TOOLS)', '🧪 {case_id} · ',
                       'set_running(True)'):
            self.assertIn(needle, src)
        for gone in ('skill_optimization_dialog', 'skill_conversation'):
            self.assertNotIn(gone, src)


if __name__ == '__main__':
    unittest.main()
