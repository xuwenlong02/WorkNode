"""Only selected folder levels feed the template file list; output defaults are independent."""
import json
from pathlib import Path
import tempfile
import unittest

from core.documents.template_outputs import default_output_dir, list_outputs
from core.project.product_document_sources import read_directory_selection, save_directory_selection


class TemplateOutputDirectoriesTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.project = Path(temporary.name)

    def file(self, relative):
        path = self.project / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text('example', encoding='utf-8')
        return path.resolve()

    def test_default_only_reads_generate_directory_not_old_locations_or_history(self):
        self.assertEqual(default_output_dir(self.project), self.project / '.worknode/files/generate')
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
