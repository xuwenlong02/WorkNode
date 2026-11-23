"""New feature routes, project switching and AI-template write lifecycle without remote calls."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import QApplication, QDialog, QWidget

from core.documents.file_templates import inspect_template
from core.project.product_document_sources import save_directory_selection
from tests.test_code_map import sample
from ui.work_products.code_map_page import CodeMapPage
from ui.work_products.panel import PAGE_DEFS, WorkProductsPanel
from ui.work_products.template_page import TemplateFilesPage
from tests.test_work_products_files import FakePreview, FakeRunner, synchronous_document_scan


class FakeCanvas(QWidget):
    action = pyqtSignal(str)
    def render(self,payload): self.payload = payload
    def fit(self): pass


class FakeFileHost(QWidget):
    message = pyqtSignal(str)
    saved = pyqtSignal(str)
    active_file_changed = pyqtSignal(str)
    def __init__(self):
        super().__init__()
        from ui.components.local_path_actions import LocalPathActions
        self.file_actions = LocalPathActions(self)
    def open_file(self, path, *, read_only=False): self.path, self.read_only = str(path), read_only
    def clear(self): self.path = ''
    def confirm_close(self): return True
    def dispose(self): pass
    def set_navigation(self, **navigation): pass
    def set_root_path(self, path): pass
    def save_file(self, path): pass
    def can_save(self, path): return False
    def reload_file(self, path): pass
    def preview_file(self, path): pass


def snapshot():
    return dict(sample(),files=2,symbols=3,diagnostics=[],unsupported=[],engine='test LSP')


class ProductFeatureUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.other = self.root/'other'
        self.other.mkdir()

    def test_map_project_change_ignores_old_async_result_and_old_web_actions(self):
        jobs = []
        def queue(work,done,failed): jobs.append((work,done,failed))
        page = CodeMapPage(canvas_factory=FakeCanvas)
        self.addCleanup(page.close)
        with patch('ui.work_products.code_map_page.code_roots',return_value=[self.root]),patch('ui.work_products.code_map_page.run_cpu',side_effect=queue):
            page.set_project(str(self.root))
            page.set_project(str(self.other))
        jobs[0][1](snapshot())
        self.assertIsNone(page._map)
        jobs[1][1](snapshot())
        self.assertIsNotNone(page._map)
        revision = page._revision
        page._action(json.dumps({'action': 'expand','id': 'core','revision': str(revision)}))
        self.assertEqual(page._focus,'core')
        page._action(json.dumps({'action': 'expand','id': 'ui','revision': str(revision)}))
        self.assertEqual(page._focus,'core')
        page.up()
        self.assertEqual(page._focus,'project')

    def test_map_stop_only_targets_current_analysis(self):
        page = CodeMapPage(canvas_factory=FakeCanvas)
        self.addCleanup(page.close)
        with patch('ui.work_products.code_map_page.run_cpu'),patch('ui.work_products.code_map_page.code_roots',return_value=[self.root]):
            page.set_project(str(self.root))
        page._busy = False
        page.ai_assistant.request_execution = lambda _title, callback: callback('', 'plan', {})
        with patch('ui.work_products.code_map_page.run_cpu') as worker:
            page.rebuild()
        self.assertTrue(page.stop_button.isEnabled())
        page.stop_button.click()
        self.assertTrue(page._cancel.is_set())
        self.assertFalse(page.canvas.payload['auto_load'])
        self.assertTrue(worker.called)

    def test_mixed_language_coverage_shows_missing_toolchain_with_usable_map(self):
        page = CodeMapPage(canvas_factory=FakeCanvas)
        self.addCleanup(page.close)
        value = snapshot()
        coverage = [{'language': 'python','files': 2,'indexed_files': 2,'symbols': 3,'status': 'indexed'},
            {'language': 'java','files': 1,'indexed_files': 0,'symbols': 0,'status': 'failed','error': '需要 JDK'}]
        value['diagnostics'] = ['需要 JDK']
        page._loaded(value)
        page._map.loaded_regions['core'] = dict(source_files=['one.py','two.py','three.java'], coverage=coverage)
        page._coverage()
        self.assertEqual(page.coverage.topLevelItemCount(),2)
        failed = next(page.coverage.topLevelItem(index) for index in range(2)
                      if page.coverage.topLevelItem(index).text(0)=='Java')
        self.assertEqual(failed.text(3),'服务失败')
        page._coverage_selected(failed)
        self.assertIn('需要 JDK',page.details.toPlainText())
        self.assertTrue(page.canvas.payload['nodes'])

    def test_sync_assistant_choices_pushes_project_skills_and_temp_picks(self):
        # 2026-11-19 真机反馈：工作产出悬浮窗技能恒为空——同步函数没推技能、
        # 勾选信号也没接。修复后：项目配置技能进候选与默认勾选，临时勾选生效。
        from ui.work_products import ai_requests
        from core.ai_module import ai_config
        cfg = ai_config.default_config()
        cfg.skills = ['auto-testing', 'flutter-fix']
        ai_config.save_config(str(self.root), cfg)
        skills_signal, tools_signal = Mock(), Mock()
        assistant = SimpleNamespace(
            set_model_choices=Mock(), set_model_context=Mock(), set_preset_choices=Mock(),
            set_run_choices=Mock(), skills_applied=skills_signal, tools_applied=tools_signal)
        page = SimpleNamespace(ai_assistant=assistant, _project_dir=str(self.root))
        ai_requests.sync_assistant_choices(page)
        pushed = assistant.set_run_choices.call_args.args
        self.assertEqual(pushed[0], ['auto-testing', 'flutter-fix'], '候选=项目配置技能')
        self.assertEqual(pushed[1], ['auto-testing', 'flutter-fix'], '默认全选')
        self.assertTrue(pushed[2], '工具候选来自目录')
        # 悬浮窗临时勾选 → 存页面临时态并回推
        handler = skills_signal.connect.call_args.args[0]
        handler(['flutter-fix'])
        self.assertEqual(page._temp_skills, ['flutter-fix'])
        repush = assistant.set_run_choices.call_args.args
        self.assertEqual(repush[1], ['flutter-fix'])
        # 绑定只发生一次
        ai_requests.sync_assistant_choices(page)
        self.assertEqual(skills_signal.connect.call_count, 1)

    def test_map_ai_build_uses_readonly_service_options_and_ignores_old_project_completion(self):
        from tests.test_code_map_architecture import architecture_fixture
        from core.code_map.service import cache_path
        (self.root/'core').mkdir()
        (self.root/'app.py').write_text('class View: pass\n', encoding='utf-8')
        (self.root/'core/model.py').write_text('def handle(): pass\n', encoding='utf-8')
        (self.root/'package.json').write_text('{}', encoding='utf-8')
        runner = FakeRunner()
        runner.cancelled = False
        runner.stop = Mock()
        page = CodeMapPage(ai_runner=runner, canvas_factory=FakeCanvas)
        self.addCleanup(page.close)
        page.ai_assistant.request_execution = lambda _title, callback: callback('关注输入到结果的链路', 'acceptEdits',
            dict(provider='codex', model='test-model'))
        with patch('ui.work_products.code_map_page.MarkdownPreview', FakePreview), \
                patch('ui.work_products.code_map_page.run_cpu', side_effect=synchronous_document_scan):
            page.set_project(str(self.root))
            page.rebuild()
            request = runner.request
            self.assertIsNone(page._map)
            self.assertEqual(request['permission_mode'], 'plan')
            self.assertTrue(request['readonly_task'])
            self.assertEqual(request['provider'], 'chatgpt')
            self.assertIn('数据走向', request['prompt'])
            self.assertIs(page.tabs.currentWidget(), page.tabs.widget(0))
            page.tabs.setCurrentWidget(page.ai_output)
            request['on_result'](json.dumps(architecture_fixture(self.root)))
            request['on_finished'](0, '')
            self.assertEqual(page._map.snapshot['version'], 3)
            self.assertEqual(page._map.edges[0]['kind'], '数据流')
            self.assertIs(page.tabs.currentWidget(), page.tabs.widget(0))
            self.assertIn('已采用 AI 结果', page.status.text())
            saved = cache_path(self.root).read_bytes()
            page.rebuild()
            old = runner.request
            page.set_project(str(self.other))
            old['on_result'](json.dumps(architecture_fixture(self.root)))
            old['on_finished'](0, '')
            self.assertIsNone(page._map)
            self.assertEqual(cache_path(self.root).read_bytes(), saved)
            # 2026-11-19 契约（用户拍板「互不影响」）：切项目**不停共享 runner**——
            # 别页/别项目的在跑 AI 不受牵连；本页旧 run 照常收尾，结果由 _generation 丢弃。
            runner.stop.assert_not_called()

    def test_map_rejected_ai_result_is_visible_in_the_empty_map_and_details(self):
        runner = FakeRunner()
        runner.cancelled = False
        page = CodeMapPage(ai_runner=runner, canvas_factory=FakeCanvas)
        self.addCleanup(page.close)
        with patch('ui.work_products.code_map_page.MarkdownPreview', FakePreview), \
                patch('ui.work_products.code_map_page.run_cpu', side_effect=synchronous_document_scan):
            page.set_project(str(self.root))
            page._run_ai('read code', '理解代码', Mock(side_effect=ValueError('无效的证据位置')), Mock())
            runner.request['on_result']('{"nodes": []}')
            runner.request['on_finished'](0, '')
        self.assertIsNone(page._map)
        self.assertFalse(page._busy)
        self.assertIn('AI 结果未采用', page.status.text())
        self.assertIn('无效的证据位置', page.canvas.payload['empty'])
        self.assertIn('AI 输出', page.details.toPlainText())
        self.assertIs(page.info_tabs.currentWidget(), page.details)

    def test_template_generation_uses_original_assistant_and_loads_current_requirements_on_send(self):
        source = self.root/'template.md'
        source.write_text('# 模板\n旧内容',encoding='utf-8')
        runner = FakeRunner()
        runner.cancelled = False
        page = TemplateFilesPage(ai_runner=runner, editor_factory=FakeFileHost)
        self.addCleanup(page.close)
        page.set_project(str(self.root))
        page._loaded(inspect_template(source))
        page._sync()
        page.instructions.setPlainText('生成新报告')
        self.assertTrue(page.generate_button.isEnabled())
        self.assertEqual(page.splitter.count(), 2)
        self.assertTrue(page.editor.read_only)
        output = Path(page.output_path.text())
        self.assertEqual(output.parent, self.root / '.worknode/files/generate')
        self.assertEqual(page.directory_picker.refresh(), (str(output.parent.resolve()),))
        with patch.object(page.ai_assistant, 'request_execution') as request:
            page.generate()
        self.assertFalse(hasattr(runner, 'request'))
        self.assertFalse(output.exists())
        page.instructions.setPlainText('执行时的最新任务要求')
        with patch('ui.work_products.template_page.MarkdownPreview', FakePreview):
            request.call_args.args[1]('补充要求', 'plan', {'provider': 'claude', 'effort': 'high'})
        self.assertIn('执行时的最新任务要求', runner.request['prompt'])
        self.assertIn('补充要求', runner.request['prompt'])
        self.assertEqual(runner.request['provider'], 'claude')
        self.assertEqual(runner.request['permission_mode'], 'plan')
        self.assertTrue(runner.request['readonly_task'])
        self.assertEqual(runner.request['max_turns'], 60,
                         '模板生成必须有轮数上限（真机事故：无上限 run 死循环跑整夜）')
        runner.request['on_result'](json.dumps({'replacements': [{'id': 'document', 'value': '# 新报告\n新内容'}]}))
        with patch('ui.work_products.template_page.run_cpu', side_effect=synchronous_document_scan):
            runner.request['on_finished'](0, '')
        self.assertEqual(output.read_text(encoding='utf-8'), '# 新报告\n新内容')
        self.assertEqual(source.read_text(encoding='utf-8'),'# 模板\n旧内容')
        self.assertEqual(page.file_list.count(), 1)
        self.assertEqual(page.editor.path, str(output))
        self.assertFalse(page.editor.read_only)
        page.set_project(str(self.other))
        self.assertIsNone(page._template)
        self.assertEqual(page.file_list.count(), 0)

    def test_cancel_or_stop_template_task_writes_nothing(self):
        source = self.root/'template.md'
        source.write_text('old',encoding='utf-8')
        runner = FakeRunner()
        runner.cancelled = False
        page = TemplateFilesPage(ai_runner=runner, editor_factory=FakeFileHost)
        self.addCleanup(page.close)
        page.set_project(str(self.root))
        page._loaded(inspect_template(source))
        page.instructions.setPlainText('new')
        with patch.object(page.ai_assistant, 'request_execution') as request:
            page.generate()
        self.assertFalse(Path(page.output_path.text()).exists())
        self.assertFalse(hasattr(runner, 'request'))
        with patch('ui.work_products.template_page.MarkdownPreview', FakePreview):
            request.call_args.args[1]('', 'plan', {'provider': 'chatgpt'})
        runner.request['on_result'](json.dumps({'replacements': [{'id': 'document', 'value': 'new'}]}))
        runner.is_running = True
        runner.stop = Mock(side_effect=lambda: setattr(runner, 'cancelled', True))
        page.shutdown()
        runner.stop.assert_called_once_with()
        runner.request['on_finished'](0, '')
        self.assertFalse(Path(page.output_path.text()).exists())

    def test_template_result_finishes_in_original_project_after_project_switch(self):
        source = self.root / 'template.md'
        source.write_text('original', encoding='utf-8')
        runner = FakeRunner()
        runner.cancelled = False
        page = TemplateFilesPage(ai_runner=runner, editor_factory=FakeFileHost)
        self.addCleanup(page.close)
        page.set_project(str(self.root))
        page._loaded(inspect_template(source))
        page.instructions.setPlainText('Create a report')
        output = Path(page.output_path.text())
        with patch('ui.work_products.template_page.MarkdownPreview', FakePreview):
            page._on_generate_confirmed('', 'plan', {'provider': 'chatgpt'})
        page.set_project(str(self.other))
        runner.request['on_result'](json.dumps({'replacements': [{'id': 'document', 'value': 'created'}]}))
        with patch('ui.work_products.template_page.run_cpu', side_effect=synchronous_document_scan):
            runner.request['on_finished'](0, '')
        self.assertEqual(output.read_text(encoding='utf-8'), 'created')
        self.assertEqual(page.file_list.count(), 0)
        page.set_project(str(self.root))
        self.assertEqual(page.file_list.count(), 1)

    def test_template_list_only_loads_selected_directories_and_does_not_add_output_locations(self):
        source = self.root / 'template.md'
        source.write_text('original', encoding='utf-8')
        selected = self.root / 'selected'
        selected.mkdir()
        listed = selected / 'listed.csv'
        listed.write_text('name,value', encoding='utf-8')
        nested = selected / 'nested'
        nested.mkdir()
        (nested / 'not-selected.md').write_text('nested', encoding='utf-8')
        save_directory_selection(self.root, [str(selected)], scope='templates')
        runner = FakeRunner()
        runner.cancelled = False
        page = TemplateFilesPage(ai_runner=runner, editor_factory=FakeFileHost)
        self.addCleanup(page.close)
        page.set_project(str(self.root))
        self.assertEqual(page.file_list.count(), 1)
        self.assertEqual(page.file_list.item(0).data(256), str(listed))
        page._loaded(inspect_template(source))
        page.instructions.setPlainText('Create a report')
        output = Path(page.output_path.text())
        with patch('ui.work_products.template_page.MarkdownPreview', FakePreview):
            page._on_generate_confirmed('', 'plan', {'provider': 'chatgpt'})
        runner.request['on_result'](json.dumps({'replacements': [{'id': 'document', 'value': 'created'}]}))
        with patch('ui.work_products.template_page.run_cpu', side_effect=synchronous_document_scan):
            runner.request['on_finished'](0, '')
        self.assertTrue(output.is_file())
        self.assertEqual(page.file_list.count(), 1)
        self.assertNotEqual(page.editor.path, str(output))
        self.assertIn('目录未选中', page.status.text())
        save_directory_selection(self.root, [], scope='templates')
        page._directories_changed(str(self.root))
        self.assertEqual(page.file_list.count(), 0)
        self.assertEqual(page.editor.path, '')

    def test_hub_lazily_routes_and_broadcasts_project_to_both_new_features(self):
        with (patch('ui.work_products.panel.load_settings',return_value=SimpleNamespace(workspace_dir='')),
                patch('ui.work_products.panel.project_entries',return_value=[]),
                patch('ui.work_products.code_map_page.CodeMapPage') as map_factory,
                patch('ui.work_products.template_page.TemplateFilesPage') as template_factory):
            map_page,template_page = QWidget(),QWidget()
            map_page.set_project,template_page.set_project = Mock(),Mock()
            map_factory.return_value,template_factory.return_value = map_page,template_page
            panel = WorkProductsPanel()
            self.addCleanup(panel.close)
            self.assertEqual(len(PAGE_DEFS),6)
            map_factory.assert_not_called()
            template_factory.assert_not_called()
            panel.set_workspace(str(self.root))
            panel._enter_page('code_map')
            panel._enter_page('templates')
            map_page.set_project.assert_called_with(str(self.root),self.root.name)
            template_page.set_project.assert_called_with(str(self.root),self.root.name)
            panel.set_workspace(str(self.other))
            map_page.set_project.assert_called_with(str(self.other),self.other.name)
            template_page.set_project.assert_called_with(str(self.other),self.other.name)


if __name__=='__main__':
    unittest.main()
