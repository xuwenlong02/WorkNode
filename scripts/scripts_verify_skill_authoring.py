"""Offline skill workflow regression: no model calls or generated-code execution."""
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.skill_authoring import (Draft, CATEGORIES, parse_draft, validate_draft, apply_draft,
                                  snapshot, static_report, authoring_prompt, skill_target)
from ui.skill_manager import SkillManagerPanel
from ui.components.skill_authoring_dialog import SkillHelpDialog
from PyQt6.QtWidgets import QApplication, QWidget

app = QApplication.instance() or QApplication([])


def draft(name='sample', body='检查输入；适用范围明确；失败退出；验证结果。'):
    return Draft(name, f'---\nname: {name}\ndescription: 示例技能\n---\n# 使用\n{body}\n',
                 [dict(id=c, category=c, input='用户输入', expected='可观察结果') for c in CATEGORIES], '修改说明')


def reply(d):
    return json.dumps(dict(skill_md=d.skill_md, test_cases=d.cases, report=d.report), ensure_ascii=False)


class CoreTests(unittest.TestCase):
    def test_scan_ignores_backups_and_non_skill_folders(self):
        from core.ai_module.skill_manager import load_skill_list, scan_skills_from_path
        with tempfile.TemporaryDirectory() as root:
            apply_draft(root, draft())
            (Path(root)/'references').mkdir()
            hidden = Path(root)/'.backup'
            hidden.mkdir()
            (hidden/'SKILL.md').write_text(draft().skill_md, encoding='utf-8')
            self.assertEqual([s.name for s in load_skill_list(root, str(Path(root)/'skill_list.json'))], ['sample'])
            self.assertEqual([s.name for s in scan_skills_from_path(root)], ['sample'])

    def test_parse_schema_and_coverage(self):
        d = parse_draft('```json\n'+reply(draft())+'\n```', 'sample')
        self.assertEqual(validate_draft(d), ([], []))
        for value in ('not json', '{}', '{"skill_md":null,"test_cases":[]}'):
            with self.assertRaises(ValueError): parse_draft(value, 'sample')
        d.cases.append(d.cases[0])
        self.assertTrue(validate_draft(d)[0])
        self.assertIn('待执行', authoring_prompt('generate','sample','goal'))

    def test_apply_backup_conflict_and_preserve_attachments(self):
        with tempfile.TemporaryDirectory() as root:
            target, backup = apply_draft(root, draft())
            self.assertIsNone(backup)
            (target/'script.py').write_text('print(1)', encoding='utf-8')
            before = snapshot(target)
            target, backup = apply_draft(root, draft(body='优化输入；适用；失败；验证'), before)
            self.assertEqual((backup/'SKILL.md').read_text(encoding='utf-8'), draft().skill_md)
            self.assertEqual((target/'script.py').read_text(), 'print(1)')
            with self.assertRaises(ValueError): apply_draft(root, draft(), before)
            with self.assertRaises(ValueError): apply_draft(root, draft())

    def test_transaction_failure_rolls_back(self):
        with tempfile.TemporaryDirectory() as root:
            target, _ = apply_draft(root, draft())
            before = snapshot(target)
            original = os.replace
            def fail_second(src, dest):
                if Path(dest).name == 'skill-tests.json': raise OSError('disk full')
                return original(src, dest)
            with patch('core.skill_authoring.os.replace', fail_second), self.assertRaises(OSError):
                apply_draft(root, draft(body='new body'), before)
            self.assertEqual(snapshot(target), before)
            self.assertFalse(list(target.glob('*.tmp')))

    def test_paths_references_and_static_checks(self):
        with tempfile.TemporaryDirectory() as root:
            for name in ('../bad','CON','a/b','C:bad'):
                with self.assertRaises(ValueError): skill_target(root, name)
            d = draft(body='[附件](../secret.txt)')
            self.assertTrue(validate_draft(d, root)[0])
            target, _ = apply_draft(root, draft())
            (target/'broken.py').write_text('def broken(', encoding='utf-8')
            report = static_report('sample', target)
            self.assertIn('broken.py', report)
            self.assertIn('没有运行', report)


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


class PanelTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)/'skills'
        self.root.mkdir()
        self.ai = FakeAI()
        self.cpu_calls = []
        def fake_cpu(work, on_result=None, on_error=None):
            self.cpu_calls.append(work)
            return None
        self._cpu_patcher = patch('ui.skill_manager.run_cpu', side_effect=fake_cpu)
        self._cpu_patcher.start()
        self.panel = SkillManagerPanel(main_window=self.ai, preview_factory=FakePreview)
        self.panel._get_skill_dir = lambda: str(self.root)
        self.panel._get_worknode_dir = lambda: str(Path(self.temp.name)/'.worknode')

    def tearDown(self):
        self.panel.close()
        self._cpu_patcher.stop()
        self.temp.cleanup()

    def drafts_dir(self):
        return Path(self.temp.name)/'.worknode'/'skill-drafts'

    def test_generate_draft_then_apply_and_reopen(self):
        with patch('ui.skill_manager.QMessageBox.information'):
            self.panel._start_generation('sample', '创建通用技能')
        self.assertFalse(self.panel.create_btn.isEnabled())
        self.assertIn('Write', self.ai.kwargs['disallowed_tools'])
        self.assertEqual(self.ai.kwargs['workspace_key'], '_skill')
        self.assertIs(self.ai.kwargs['output_widget'], self.panel.skill_ai_output)
        with patch('ui.skill_manager.QMessageBox.information'):
            self.ai.finish(reply(draft()))
        self.assertFalse((self.root/'sample').exists())
        files = list(self.drafts_dir().glob('*.json'))
        self.assertEqual(len(files), 1)
        payload = json.loads(files[0].read_text(encoding='utf-8'))
        self.assertEqual(payload['name'], 'sample')
        entry = self.panel._current_entry()
        self.assertEqual((entry['kind'], entry['name']), ('draft', 'sample'))
        self.assertIn('检查输入', self.panel.source_view.source_text())
        registry = MagicMock()
        with patch('ui.skill_manager.QMessageBox.information') as info, \
                patch('core.ai_module.skills.get_skill_registry', return_value=registry):
            self.panel.source_view.set_source(draft(body='输入；适用；失败；验证；编辑后的内容').skill_md)
            self.panel._on_apply_draft_entry()
            info.assert_called_once()
        registry.register_file.assert_called_once_with(self.root/'sample'/'SKILL.md', name='sample')
        self.assertIn('编辑后的内容', (self.root/'sample'/'SKILL.md').read_text(encoding='utf-8'))
        self.assertFalse(list(self.drafts_dir().glob('*.json')))
        self.assertEqual((self.panel._current_entry()['kind'], self.panel._current_entry()['name']),
                         ('skill', 'sample'))
        self.assertIn('编辑后的内容', self.panel.source_view.source_text())

    def test_stop_dispatches_only_current_skill_run(self):
        with patch('ui.skill_manager.QMessageBox.information'):
            self.panel._start_generation('sample', 'goal')
        def synchronous_worker(work, *_):
            work()
        with patch('ui.skill_manager.run_cpu', side_effect=synchronous_worker), \
                patch('core.ai_module.client.stop_claude') as stop:
            self.panel._stop_operation()
            from core.ai_module.client import run_client_key
            stop.assert_called_once_with(run_client_key('_skill', 'run-1'))
        self.ai.finish(reply(draft()))
        self.assertFalse((self.root/'sample').exists())
        self.assertTrue(self.panel.create_btn.isEnabled())
        self.assertFalse(self.drafts_dir().exists() and list(self.drafts_dir().glob('*.json')))

    def test_cancel_failure_and_invalid_response_never_apply(self):
        for kind in ('cancel','failure','invalid'):
            with patch('ui.skill_manager.QMessageBox.information'):
                self.panel._start_generation('sample','goal')
            if kind=='cancel': self.panel._cancelled=True
            self.ai.finish('bad json' if kind=='invalid' else reply(draft()), 1 if kind=='failure' else 0)
            self.assertIsNone(self.panel._request_id)
            self.assertTrue(self.panel.create_btn.isEnabled())
            self.assertFalse((self.root/'sample').exists())
        self.assertFalse(self.drafts_dir().exists() and list(self.drafts_dir().glob('*.json')))

    def test_search_selection_and_busy_actions(self):
        apply_draft(self.root, draft('first'))
        apply_draft(self.root, draft('second'))
        self.panel._refresh_skills()
        self.assertEqual(self.panel._current_entry()['name'], 'first')
        self.panel.search.setText('second')
        self.assertEqual(self.panel._current_entry()['name'], 'second')
        self.panel.search.setText('missing')
        self.assertIsNone(self.panel._current_entry())
        self.panel.search.clear()
        self.assertEqual(self.panel._current_entry()['name'], 'first')

    def test_help_loads_new_workflow_labels(self):
        help_dialog = SkillHelpDialog()
        from PyQt6.QtWidgets import QTextBrowser
        text = help_dialog.findChild(QTextBrowser).toPlainText()
        for label in ('技能工作台', '新建技能', '运行检测', '运行测试', 'AI 补充用例', '停止'):
            self.assertIn(label, text)
        help_dialog.close()

    def test_save_skill_source_registers_and_backs_up(self):
        target, _ = apply_draft(self.root, draft())
        self.panel._refresh_skills()
        self.assertEqual(self.panel._current_entry()['name'], 'sample')
        registry = MagicMock()
        with patch('ui.skill_manager.QMessageBox.warning') as warning, \
                patch('core.ai_module.skills.get_skill_registry', return_value=registry):
            self.panel.source_view.set_source(draft(body='手工编辑后的正文').skill_md)
            self.panel._on_save_source()
            warning.assert_not_called()
        registry.register_file.assert_called_once()
        self.assertIn('手工编辑后的正文', (self.root/'sample'/'SKILL.md').read_text(encoding='utf-8'))
        self.assertFalse(self.panel.source_view.is_dirty())
        # 再保存一次旧文本：备份进 <根>/.worknode/skill-backups/<技能>/
        self.panel.source_view.set_source(draft().skill_md)
        with patch('ui.skill_manager.QMessageBox.warning'), \
                patch('core.ai_module.skills.get_skill_registry', return_value=MagicMock()):
            self.panel._on_save_source()
        backups = list((self.root/'.worknode'/'skill-backups'/'sample').glob('*'))
        self.assertTrue(backups)
        # 两次保存 → 两个时间戳备份（文件夹名带 uuid，glob 顺序不保证时间序）；
        # 备份内容 = 各自保存前的盘上状态，第二次保存的备份应含「手工编辑后的正文」
        self.assertTrue(any(
            '手工编辑后的正文' in (b/'SKILL.md').read_text(encoding='utf-8')
            for b in backups))


if __name__=='__main__': unittest.main()
