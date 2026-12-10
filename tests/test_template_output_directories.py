"""Only selected folder levels feed the template file list; generated files go to the project's output folder."""
import json
from pathlib import Path
import tempfile
import unittest

from core.documents.template_outputs import default_output_dir, list_outputs
from core.project.product_document_sources import read_directory_selection, save_directory_selection
from core.project.product_settings import read_product_settings, save_product_settings


class TemplateOutputDirectoriesTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name).resolve()

    def test_generated_files_go_to_the_project_output_folder_unless_the_project_sets_another(self):
        # 2026-12-08 用户原话「生成的文档默认放在项目根目录的 output 目录，除非用户设置了其他目录」
        self.assertEqual(default_output_dir(self.project), self.project / 'output')
        self.assertEqual(read_product_settings(self.project).auto_sync, True, '新项目默认开着自动同步')
        self.assertFalse((self.project / 'output').exists(), '读取设置不替项目建目录')
        saved = save_product_settings(self.project, output_dir='交付文档')
        self.assertEqual((saved.output_dir, saved.auto_sync), (str(self.project / '交付文档'), True))
        self.assertEqual(default_output_dir(self.project), self.project / '交付文档')
        self.assertEqual(json.loads((self.project / '.worknode/product_settings.json').read_text(encoding='utf-8')),
                         {'version': 1, 'output_dir': '交付文档', 'auto_sync': True}, '目录存成相对项目的路径')
        with self.assertRaisesRegex(ValueError, '产出目录不能是项目根目录'):
            save_product_settings(self.project, output_dir='.')
        with self.assertRaisesRegex(ValueError, '.worknode'):
            save_product_settings(self.project, output_dir='.worknode/x')

    def test_broken_settings_fall_back_to_defaults(self):
        (self.project / '.worknode').mkdir()
        (self.project / '.worknode/product_settings.json').write_text('{"output_dir": 3}', encoding='utf-8')
        self.assertEqual(read_product_settings(self.project).output_dir, str(self.project / 'output'))
        self.assertEqual(read_product_settings('').output_dir, '')

    def file(self, relative):
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('example', encoding='utf-8')
        return path.resolve()

    def test_default_only_reads_generate_directory_not_old_locations_or_history(self):
        generated = self.file('.worknode/files/generate/report.md')
        old = self.file('docs/generated/old.md')
        self.file('unselected/report.docx')
        self.file('.worknode/files/generate/nested/child.md')
        history = self.project / '.worknode/template-files/outputs.json'
        history.parent.mkdir(parents=True, exist_ok=True)
        history.write_text(json.dumps([str(old)]), encoding='utf-8')
        self.assertEqual(list_outputs(self.project), [generated])

    def test_multiple_selected_levels_empty_selection_and_project_isolation(self):
        first = self.file('first/report.md')
        second = self.file('second/report.md')
        nested = self.file('first/nested/detail.csv')
        self.file('.worknode/files/generate/not-selected.pptx')
        save_directory_selection(self.project, ['first', 'second', 'first'], scope='templates')
        self.assertEqual(set(list_outputs(self.project)), {first, second})
        save_directory_selection(self.project, ['first/nested'], scope='templates')
        self.assertEqual(list_outputs(self.project), [nested])
        self.assertEqual(read_directory_selection(self.project).directories, (str(self.project.resolve()),))
        other = self.project / 'other-project'
        other.mkdir()
        self.assertEqual(list_outputs(other), [])
        save_directory_selection(self.project, [], scope='templates')
        self.assertEqual(read_directory_selection(self.project, scope='templates').directories, ())
        self.assertEqual(list_outputs(self.project), [])

    def test_document_directory_changes_do_not_replace_template_directory_selection(self):
        generated = self.file('.worknode/files/generate/report.xlsx')
        self.file('documents/design.md')
        save_directory_selection(self.project, ['documents'])
        self.assertEqual(list_outputs(self.project), [generated])
        save_directory_selection(self.project, ['.worknode/files/generate'], scope='templates')
        self.assertEqual(list_outputs(self.project), [generated])
        self.assertEqual(read_directory_selection(self.project).directories,
                         (str((self.project / 'documents').resolve()),))
