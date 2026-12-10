"""工作产出文档的写作与配图规范：默认文件、项目覆盖、缓存与兜底（零 Qt、零模型）。"""
import os
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from core.documents import doc_style
from core.documents.doc_style import (
    BUILTIN, LIMITS, SECTIONS, defaults_path, load_doc_style, looks_like_tightening, prompt_sections,
)


class DefaultFileTests(unittest.TestCase):
    def test_shipped_file_has_the_three_sections_and_the_limits_it_quotes(self):
        self.assertTrue(defaults_path().is_file(), '默认规则文件随软件发布')
        style = load_doc_style()
        self.assertEqual(set(style), set(SECTIONS))
        for name in SECTIONS:
            self.assertGreater(len(style[name]), 40, name)
            self.assertNotEqual(style[name], BUILTIN[name], f'{name} 应来自默认文件而不是内置兜底')
        self.assertIn('### 先想清楚再动笔', style['writing'])
        self.assertIn('### 修改既有文档', style['editing'])
        # 文字里的上限说法与 LIMITS 是同一份数值（体检按 LIMITS 数，说法对不上会互相打架）
        for limit in (LIMITS['diagram_nodes'], LIMITS['diagram_edges'], LIMITS['diagram_label_chars'],
                      LIMITS['sequence_participants'], LIMITS['sequence_messages'], LIMITS['states']):
            self.assertIn(str(limit), style['writing'])
        self.assertIn(str(LIMITS['diagram_nodes']), style['tighten'])

    def test_prompt_section_is_marked_down_and_editing_rules_only_when_editing(self):
        (section,) = prompt_sections()
        self.assertTrue(section.startswith('## 写作与配图规范'))
        self.assertIn('### 先想清楚再动笔', section)
        self.assertNotIn('### 修改既有文档', section, '生成新文档时不追加修改类要求')
        self.assertNotIn('精简这份文档', section)
        (section,) = prompt_sections(editing=True)
        self.assertLess(section.index('### 不重复'), section.index('### 修改既有文档'))
        self.assertNotIn('精简这份文档', section)
        (section,) = prompt_sections(editing=True, tightening=True)
        self.assertLess(section.index('### 修改既有文档'), section.index('精简这份文档'))


class OverrideAndFallbackTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory(prefix='wb-doc-style-')
        self.addCleanup(self.folder.cleanup)
        self.project = os.path.join(self.folder.name, 'project')
        os.makedirs(os.path.join(self.project, '.worknode'))

    def write(self, relative, text, *, delay=False):
        path = os.path.join(self.folder.name, relative)
        if delay:  # 文件系统的时间戳有精度限制：确保修改时间与上一次不同
            time.sleep(0.05)
        Path(path).write_text(text, encoding='utf-8')
        return path

    def test_project_file_replaces_whole_sections_and_empty_means_do_not_inject(self):
        self.write('project/.worknode/doc_style.yaml', 'writing: "只写结论。"\nediting: ""\n')
        (section,) = prompt_sections(self.project, editing=True)
        self.assertEqual(section, '## 写作与配图规范（本次写入的内容都要照此执行）\n\n只写结论。',
                         '项目段整段替换；项目把 editing 留空 = 不追加，不能被默认文本顶回来')
        self.assertEqual(prompt_sections(), ['## 写作与配图规范（本次写入的内容都要照此执行）\n\n'
                                             + load_doc_style()['writing']], '别的项目不受影响')

    def test_every_section_can_be_switched_off(self):
        self.write('project/.worknode/doc_style.yaml', 'writing: ""\nediting: ""\ntighten: ""\n')
        self.assertEqual(prompt_sections(self.project, editing=True, tightening=True), [])

    def test_broken_project_file_is_ignored(self):
        self.write('project/.worknode/doc_style.yaml', 'writing: [不是, 字符串]\n- 也是坏的 yaml\n')
        self.assertEqual(prompt_sections(self.project), prompt_sections())

    def test_missing_or_broken_default_file_falls_back_to_the_builtin_text(self):
        missing = Path(self.folder.name) / 'absent' / 'doc_style.yaml'
        with patch.object(doc_style, 'DEFAULTS_FILE', missing):
            style = load_doc_style()
        self.assertEqual(style, BUILTIN)
        broken = self.write('broken.yaml', 'writing: "没有闭合的引号\n  - 结构也乱了\n')
        with patch.object(doc_style, 'DEFAULTS_FILE', broken):
            style = load_doc_style()
        self.assertEqual(style, BUILTIN, '默认文件损坏也不能让文档任务发不出去')

    def test_edits_take_effect_without_a_restart(self):
        custom = self.write('custom.yaml', 'writing: "第一版"\n')
        with patch.object(doc_style, 'DEFAULTS_FILE', custom):
            self.assertEqual(load_doc_style()['writing'], '第一版')
            self.write('custom.yaml', 'writing: "第二版，改了内容"\n', delay=True)
            self.assertEqual(load_doc_style()['writing'], '第二版，改了内容')


class TighteningIntentTests(unittest.TestCase):
    def test_requests_that_ask_for_a_diet_are_recognised_and_others_are_not(self):
        for text in ('这份文档太啰嗦了，精简一下', '帮我给报告瘦身', '去重，删掉重复的段落', '内容太冗余', '太罗嗦'):
            with self.subTest(text=text):
                self.assertTrue(looks_like_tightening(text))
        for text in ('把第二章的接口名改成 X', '补一节兼容性说明', '', None):
            with self.subTest(text=text):
                self.assertFalse(looks_like_tightening(text))


if __name__ == '__main__':
    unittest.main()
