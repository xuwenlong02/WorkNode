"""Project definitions persist; references resolve without sharing instance state."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.ai_config import AIProjectConfig, load_config, save_config
from core.project.predefined_tasks import (
    definitions, expand_tasklist_refs, project_definition_document,
    project_dir_for_schedule,
)
from core.md_plugins.flowchart_ai import find_flowchart_by_name, count_flowchart_name

CHART = '```flowchart { name: "review" }\n[]check: Check code\n```'
TASKS = '````tasklist { name: "checks" }\n- () Review\n```flowref { name: "review" }\n```\n- [] Verify\n````'
REF = '```tasklist { ref: "checks" }\n```'


class DefinitionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = self.tmp.name
        self.cfg = AIProjectConfig(predefined_tasks=CHART + '\n\n' + TASKS)
        save_config(self.project, self.cfg)

    def test_config_and_global_lookup(self):
        self.assertEqual(load_config(self.project).predefined_tasks, self.cfg.predefined_tasks)
        for step in ('# First', '# Second'):
            source = step + '\n```flowref { name: "review" }\n```'
            document = project_definition_document(source, self.project)
            self.assertIsNotNone(find_flowchart_by_name(document, 'review'))
            self.assertEqual(count_flowchart_name(document, 'review'), 1)
            self.assertNotIn('flowchart', source)
        self.assertEqual(project_dir_for_schedule(str(Path(self.project) / '.worknode' / 'schedule.md')), self.project)

    def test_independent_persistent_instances(self):
        text = '# First\n' + REF + '\n# Second\n' + REF
        expanded = expand_tasklist_refs(text, self.project)
        self.assertEqual(expanded.count('- () Review'), 2)
        self.assertEqual(expanded.count('- [] Verify'), 2)
        self.assertEqual(expanded.count('```flowref'), 2)
        self.assertNotIn('ref: "checks"', expanded)
        edited = expanded.replace('- () Review', '- (x) Review', 1)
        self.cfg.predefined_tasks = TASKS.replace('Review', 'Changed')
        save_config(self.project, self.cfg)
        self.assertEqual(expand_tasklist_refs(edited, self.project), edited)
        self.assertEqual(edited.count('- () Review'), 1)

    def test_invalid_definitions_and_refs(self):
        for text in (CHART + '\n' + CHART, '```tasklist\n- [] unnamed\n```'):
            with self.assertRaises(ValueError):
                definitions(text)
        for text in (REF.replace('checks', 'missing'), REF.replace('\n```', '\nbody\n```')):
            with self.assertRaises(ValueError):
                expand_tasklist_refs(text, self.project)


if __name__ == '__main__':
    unittest.main()
