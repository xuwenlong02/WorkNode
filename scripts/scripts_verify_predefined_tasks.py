"""Project workflow definitions persist and only expose named flowcharts."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module.ai_config import AIProjectConfig, load_config, save_config
from core.project.predefined_tasks import (
    definitions, project_definition_document,
    project_dir_for_schedule,
)
from core.md_plugins.flowchart_ai import find_flowchart_by_name, count_flowchart_name

CHART = '```flowchart { name: "review" }\n[]check: Check code\n```'
SECOND = '```flowchart { name: "release" }\n[]prepare: Review changes\n[]publish: Publish release\nprepare --> publish\n```'


class DefinitionsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = self.tmp.name
        self.cfg = AIProjectConfig(predefined_tasks=CHART + '\n\n' + SECOND)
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

    def test_multiple_workflows_are_independent_and_lookup_by_name(self):
        catalog = definitions(self.cfg.predefined_tasks)
        self.assertEqual(set(catalog), {('flowchart', 'review'), ('flowchart', 'release')})
        document = project_definition_document('# Step\n```flowref { name: "release" }\n```', self.project)
        self.assertIsNotNone(find_flowchart_by_name(document, 'review'))
        self.assertIsNotNone(find_flowchart_by_name(document, 'release'))

    def test_invalid_definitions_and_refs(self):
        for text in (CHART + '\n' + CHART,
                     '```tasklist { name: "checks" }\n- [] check\n```',
                     '```shell\necho unsupported\n```'):
            with self.assertRaises(ValueError):
                definitions(text)


if __name__ == '__main__':
    unittest.main()
