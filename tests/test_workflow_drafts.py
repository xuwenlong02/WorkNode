"""Independent source drafts preserve their surrounding configuration document."""
import unittest

from core.md_plugins.flowchart_edit import new_flowchart_source
from core.project.workflow_drafts import WorkflowSourceDrafts


class WorkflowDraftTests(unittest.TestCase):
    def test_two_renames_can_be_merged_together_without_intermediate_name_collisions(self):
        a, b = new_flowchart_source('A'), new_flowchart_source('B')
        source = '# Keep\n\n' + a + '\n\n' + b + '\n'
        drafts = WorkflowSourceDrafts()
        drafts.stage(a, a.replace('name: A', 'name: B'))
        drafts.stage(b, b.replace('name: B', 'name: A'))
        self.assertEqual(drafts.document(source), '# Keep\n\n' + drafts.value(a) + '\n\n' + drafts.value(b) + '\n')

    def test_crlf_source_is_unchanged_when_qt_displays_lf_and_edits_keep_crlf(self):
        raw = new_flowchart_source('A').replace('\n', '\r\n')
        drafts = WorkflowSourceDrafts()
        drafts.stage(raw, raw.replace('\r\n', '\n'))
        self.assertFalse(drafts.values)
        drafts.stage(raw, raw.replace('\r\n', '\n').replace('检查问题原因', '新要求'))
        result = drafts.document(raw)
        self.assertIn('新要求', result)
        self.assertNotIn('\n', result.replace('\r\n', ''))

    def test_invalid_and_stale_drafts_are_retained_without_overwriting_other_content(self):
        raw = new_flowchart_source('A')
        drafts = WorkflowSourceDrafts()
        for invalid in ('unfinished', raw + '\n\n' + new_flowchart_source('B'), raw.replace('执行任务 --> 验证结果', '执行任务 --> 分析问题')):
            drafts.stage(raw, invalid)
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                drafts.document(raw)
            self.assertEqual(drafts.value(raw), invalid)
        drafts.stage(raw, raw.replace('检查问题原因', '新要求'))
        with self.assertRaises(ValueError):
            drafts.document(new_flowchart_source('Externally changed'))
        self.assertTrue(drafts.values)


if __name__ == '__main__':
    unittest.main()
