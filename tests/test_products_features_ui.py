"""New feature routes, project switching and AI-template write lifecycle without remote calls."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication, QDialog, QWidget

from core.documents.file_templates import inspect_template
from tests.test_code_map import sample
from ui.work_products.code_map_page import CodeMapPage
from ui.work_products.panel import PAGE_DEFS, WorkProductsPanel
from core.documents.template_tasks import plan_jobs
from core.project.product_settings import product_output_dir
from ui.components.template_generate_dialog import TemplateGenerateDialog
from ui.work_products.artifacts_page import ArtifactsPage
from ui.work_products.doc_page import DocPageWidget
from tests.test_work_products_files import FakePreview, FakeRunner, synchronous_document_scan

synchronous_scan = synchronous_document_scan   # 对话框的后台读取桩与目录扫描桩同一个形状：(work, done, failed)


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


class QueueRunner(FakeRunner):
    """把每一条排进来的请求都记下来（共享运行器会把同会话的任务排队）。"""
    def __init__(self):
        super().__init__()
        self.requests = []
    def run(self, **kwargs):
        self.requests.append(kwargs)
        return True


def snapshot():
    return dict(sample(),files=2,symbols=3,diagnostics=[],unsupported=[],engine='test LSP')


class ProductFeatureUiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.other = self.root/'other'
        self.other.mkdir()

    def file(self, relative, text):
        path = self.root/relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')
        return path

    def doc_page(self, runner):
        """真实文档页（需求页），预览与目录扫描换成假件。"""
        self.enterContext(patch('ui.work_products.doc_page.MarkdownPreview', FakePreview))
        self.enterContext(patch('ui.work_products.document_loader.run_cpu', side_effect=synchronous_scan))
        page = DocPageWidget('requirements', ai_runner=runner, editor_factory=FakeFileHost)
        self.addCleanup(page.shutdown)
        page.set_project(str(self.root), 'project')
        return page

    def artifacts_page(self, runner):
        self.enterContext(patch('ui.work_products.doc_page.run_cpu', return_value=None))
        self.enterContext(patch('ui.work_products.artifacts_page.MarkdownPreview', FakePreview))
        self.enterContext(patch('ui.pr_review_panel.MarkdownPreview', FakePreview))
        self.enterContext(patch('ui.work_products.pr_loader.PrLoader.start', return_value=None))
        page = ArtifactsPage(ai_runner=runner)
        self.addCleanup(page.close)
        page.set_project(str(self.root), 'project')
        return page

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

    def test_dialog_lists_templates_reads_them_and_plans_one_file_per_template(self):
        # 2026-12-08 用户原话「可以一次参考多个模板文件，生成多个文件，生成的文档默认放在项目根目录的
        # output 目录」：勾选多个模板 → 每个模板一个输出文件，都放产出目录
        templates = [self.file('.worknode/files/generate/报告.md', '# 报告\n旧内容'),
                     self.file('.worknode/files/generate/清单.csv', 'name,value\nx,1'),
                     self.file('.worknode/files/generate/说明.txt', '说明')]
        self.file('output/旧产出.md', '# 旧产出')
        dialog = TemplateGenerateDialog(str(self.root), worker=synchronous_scan)
        self.addCleanup(dialog.close)
        self.assertEqual(dialog.file_list.count(), 3, '模板目录当前层的模板文件；产出目录里的文件不算模板')
        self.assertFalse(dialog.generate_button.isEnabled())
        self.assertEqual(dialog.output_path.text(), str(self.root/'output'))
        dialog.file_list.set_checked_paths([str(templates[0]), str(templates[1])])
        self.assertTrue(dialog.generate_button.isEnabled(), '同步读取完成后就能生成')
        self.assertIn('报告-生成-', dialog.summary.text())
        self.assertIn('清单-生成-', dialog.summary.text())
        dialog.instructions.setPlainText('生成新报告')
        dialog.generate_button.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        jobs = dialog.jobs()
        self.assertEqual([Path(job.template.path) for job in jobs], templates[:2])
        self.assertEqual({Path(job.destination).parent for job in jobs}, {self.root/'output'})
        self.assertEqual({Path(job.destination).suffix for job in jobs}, {'.md', '.csv'})
        self.assertEqual(dialog.instruction(), '生成新报告')

    def test_dialog_refuses_unread_templates_and_lets_the_project_pick_another_output_folder(self):
        broken = self.root/'.worknode/files/generate/broken.docx'
        broken.parent.mkdir(parents=True)
        broken.write_bytes(b'not a word document')
        good = self.file('.worknode/files/generate/报告.md', '# 报告')
        dialog = TemplateGenerateDialog(str(self.root), worker=synchronous_scan)
        self.addCleanup(dialog.close)
        dialog.file_list.set_checked_paths([str(broken), str(good)])
        self.assertIn('读取失败', dialog.summary.text())
        self.assertFalse(dialog.generate_button.isEnabled(), '有一个模板读不出来就不能生成')
        dialog.file_list.set_checked_paths([str(good)])
        self.assertTrue(dialog.generate_button.isEnabled())
        changed = []
        dialog.output_dir_changed.connect(changed.append)
        with patch('ui.components.template_generate_dialog.QFileDialog.getExistingDirectory',
                   return_value=str(self.root/'交付文档')):
            dialog._choose_output()
        self.assertEqual(dialog.output_path.text(), str(self.root/'交付文档'))
        self.assertEqual(changed, [str(self.root)])
        self.assertEqual(Path(product_output_dir(self.root)), self.root/'交付文档', '是项目设置：别的页面也跟着变')
        self.assertEqual(Path(plan_jobs([inspect_template(good)], product_output_dir(self.root))[0].destination).parent,
                         self.root/'交付文档')

    def test_page_runs_one_readonly_task_per_template_and_writes_only_valid_results(self):
        # 「按模板生成文件」页已去掉：能力变成各文档页的共用功能（需求 / 设计 / 产物页都有入口）
        runner = QueueRunner()
        page = self.doc_page(runner)
        status = []
        page.status_changed.connect(status.append)
        products = self.artifacts_page(runner)
        for widget in (page, products.doc_page):
            self.assertTrue(widget.btn_templates.isEnabled())
            self.assertIn(str(self.root/'output'), widget.btn_output_dir.toolTip())
        first, second = self.file('模板甲.md', '# 甲'), self.file('模板乙.md', '# 乙')
        jobs = plan_jobs([inspect_template(first), inspect_template(second)], self.root/'output')
        page._run_template_jobs(jobs, '生成新报告', 'plan', {'provider': 'claude'})
        self.assertEqual(len(runner.requests), 2, '每个模板一条 run，按会话键在运行器里排队')
        for request, job, other in zip(runner.requests, jobs, jobs[::-1]):
            self.assertTrue(request['readonly_task'])
            self.assertEqual(request['max_turns'], 60, '模板生成必须有轮数上限（无上限 run 死循环跑过整夜）')
            self.assertEqual((request['permission_mode'], request['provider']), ('plan', 'claude'))
            prompt = request['prepare_request']()['prompt']
            self.assertIn('生成新报告', prompt)
            self.assertIn(json.dumps(job.template.fields, ensure_ascii=False), prompt)
            self.assertIn('同时选中的其它模板', prompt)
            self.assertIn(other.template.path, prompt, '同时选中的其它模板作为参考写进提示词')
        first_request, second_request = runner.requests
        first_request['on_result'](json.dumps({'replacements': [{'id': 'document', 'value': '# 新报告'}]}))
        with patch('ui.work_products.template_runs.run_cpu', side_effect=synchronous_scan):
            first_request['on_finished'](0, '')
            second_request['on_result'](json.dumps({'replacements': [{'id': 'document', 'value': 'never'}]}))
            runner.cancelled = True                      # 第二个任务被用户停止
            second_request['on_finished'](0, '')
        self.assertEqual(Path(jobs[0].destination).read_text(encoding='utf-8'), '# 新报告')
        self.assertFalse(Path(jobs[1].destination).exists())
        self.assertEqual(first.read_text(encoding='utf-8'), '# 甲', '原模板不动')
        self.assertTrue(any('已生成：' + jobs[0].destination in line for line in status))
        self.assertTrue(any('任务已停止' in line for line in status))
        rows = [page.file_list.item(row).data(Qt.ItemDataRole.UserRole) for row in range(page.file_list.count())]
        self.assertIn(jobs[0].destination, rows, '生成的新文件直接出现在文档页清单里')
        page._run_template_jobs(jobs[:1], '   ', 'plan', {})
        self.assertEqual(len(runner.requests), 2, '没有任务要求就不发任务')

    def test_page_entry_opens_the_dialog_then_the_assistant_and_cancel_starts_nothing(self):
        runner = QueueRunner()
        page = self.doc_page(runner)
        template = inspect_template(self.file('模板.md', '# 模板'))
        jobs = plan_jobs([template], self.root/'output')
        dialog = Mock(exec=Mock(return_value=QDialog.DialogCode.Accepted))
        dialog.jobs, dialog.instruction = Mock(return_value=jobs), Mock(return_value='生成新报告')
        with patch('ui.components.template_generate_dialog.TemplateGenerateDialog', return_value=dialog), \
                patch.object(page.ai_assistant, 'request_execution') as request:
            page._on_template_generate()
        dialog.output_dir_changed.connect.assert_called_once_with(page._on_output_dir_changed)
        request.assert_called_once()
        self.assertEqual(request.call_args.args[0], '按模板生成文件 · 1 个')
        self.assertFalse(runner.requests, 'AI 协助窗口没点「发送」之前不发任务')
        request.call_args.args[1]('补充要求', 'plan', {'provider': 'claude'})
        self.assertEqual(len(runner.requests), 1)
        self.assertIn('生成新报告\n补充要求：\n补充要求', runner.requests[0]['prepare_request']()['prompt'])
        dialog.exec = Mock(return_value=QDialog.DialogCode.Rejected)
        with patch('ui.components.template_generate_dialog.TemplateGenerateDialog', return_value=dialog), \
                patch.object(page.ai_assistant, 'request_execution') as request:
            page._on_template_generate()
        request.assert_not_called()

    def test_document_page_imports_filtered_excel_and_opens_the_saved_markdown(self):
        from tests.test_excel_import import sample_book
        from tests.test_work_products_files import dispose_product_widget
        source = sample_book(self.other / '计划.xlsx')
        for module in ('ui.work_products.doc_page', 'ui.work_products.artifacts_page', 'ui.pr_review_panel'):
            self.enterContext(patch(module + '.MarkdownPreview', FakePreview))
        self.enterContext(patch('ui.work_products.doc_page.run_cpu', return_value=None))
        self.enterContext(patch('ui.work_products.pr_loader.PrLoader.start', return_value=None))
        self.enterContext(patch('ui.work_products.document_loader.run_cpu', side_effect=synchronous_scan))
        panel = WorkProductsPanel()
        self.addCleanup(dispose_product_widget, panel)
        panel.project_combo.addItem('project', str(self.root))
        panel.project_combo.setCurrentIndex(0)
        panel._enter_page('requirements')
        with patch('ui.work_products.excel_page.QFileDialog.getOpenFileName', return_value=(str(source), '')):
            panel._pages['requirements'].btn_excel.click()
        page = panel._pages['excel']
        page.header.setValue(2)
        page.search.setText('已归档')
        page.import_button.click()
        page.view_button.click()
        artifacts = panel._pages['artifacts']
        self.assertIs(artifacts.tabs.currentWidget(), artifacts.doc_page)
        self.assertEqual(artifacts.doc_page._current_file, page.saved)
        self.assertEqual(artifacts.doc_page.file_list.count(), 1)
        self.assertEqual(artifacts.doc_page.preview.text, page.model.markdown())
        self.assertIn('已归档', artifacts.doc_page.preview.text)
        self.assertNotIn('已补字幕', artifacts.doc_page.preview.text)
        with patch.object(page, 'open_online') as online:
            artifacts.doc_page.btn_online.click()
            online.assert_called_once_with()
            self.assertIs(panel._current_viewer(), page)

    def test_hub_lazily_routes_and_broadcasts_project_to_its_pages(self):
        with (patch('ui.work_products.panel.load_settings',return_value=SimpleNamespace(workspace_dir='')),
                patch('ui.work_products.panel.project_entries',return_value=[]),
                patch('ui.work_products.code_map_page.CodeMapPage') as map_factory):
            map_page = QWidget()
            map_page.set_project = Mock()
            map_factory.return_value = map_page
            panel = WorkProductsPanel()
            self.addCleanup(panel.close)
            self.assertEqual([kind for kind, *_ in PAGE_DEFS], ['requirements', 'design', 'artifacts', 'code_map', 'animation', 'promo', 'excel'],
                             '「按模板生成文件」页已去掉，变成各文档页的「按模板生成」')
            map_factory.assert_not_called()
            panel.set_workspace(str(self.root))
            panel._enter_page('code_map')
            map_page.set_project.assert_called_with(str(self.root),self.root.name)
            panel.set_workspace(str(self.other))
            map_page.set_project.assert_called_with(str(self.other),self.other.name)
if __name__=='__main__':
    unittest.main()
