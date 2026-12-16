"""任务「💬 追问」= 保存到任务正文的补充要求（2026-11-24 用户纠正语义，勿回退成
「点击直接发起 AI run」）：保存 → 正文引用块 + 置进行中；随下次「勾选任务列表」
的 AI 分析进入提示词；AI 回填结论时追问块清除、状态 ai_done。
"""
import re
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from core.md_plugins.task_list import parse_tasklist_content, STATUS_AI_DONE, STATUS_IN_PROGRESS
from core.md_plugins.tasklist_edit import (
    followup_blockquote, split_task_followup, strip_task_followup_runs,
    write_task_ai_result, write_task_followup,
)
from core.ai_module.task_prompt import render_tasks_for_ai, tasks_for_ai
from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.builtins import build_tasklist_html, build_task_followup_button


def make_entries(content: str):
    return parse_tasklist_content(content)[1]


class FollowupWriteTests(unittest.TestCase):
    def test_write_appends_block_and_flips_in_progress(self):
        text = '```tasklist { name: "T" }\n- [🤖] 任务A: 说明\n  正文行\n```'
        out = write_task_followup(text, '任务A: 说明', '继续验证兼容性\n补第二行')
        self.assertIn('> 💬 追问：继续验证兼容性\n> 补第二行', out)
        tasks = make_entries(out.split('```tasklist { name: "T" }')[1].rsplit('```')[0])
        self.assertEqual(tasks[0].status, STATUS_IN_PROGRESS, '保存追问置进行中（进回执资格）')
        self.assertIn('💬 追问：继续验证兼容性', tasks[0].body)

    def test_write_replaces_existing_followup(self):
        text = ('```tasklist { name: "T" }\n- [ ] 任务A: 说明\n'
                '> 💬 追问：旧追问\n> 旧第二行\n```')
        out = write_task_followup(text, '任务A: 说明', '新追问')
        self.assertNotIn('旧追问', out)
        self.assertNotIn('旧第二行', out)
        self.assertIn('> 💬 追问：新追问', out)

    def test_write_missing_or_duplicate_task_noop(self):
        text = '```tasklist { name: "T" }\n- [ ] 任务A: x\n```'
        self.assertEqual(write_task_followup(text, '不存在', '追问'), text, '未命中原样返回')

    def test_split_and_strip_roundtrip(self):
        block = followup_blockquote('第一行\n第二行')
        body, followup = split_task_followup('正文\n\n' + block + '\n')
        self.assertEqual(followup, '第一行\n第二行')
        self.assertNotIn('追问', body)
        self.assertEqual(split_task_followup('普通正文\n> 用户自己的引用\n')[1], '',
                         '非 💬 追问引用块不受影响')

    def test_ai_result_clears_followup_and_writes_conclusion(self):
        text = '```tasklist { name: "T" }\n- [ ] 任务A: 说明\n> 💬 追问：请补充\n```'
        entries = make_entries(text.split('```tasklist { name: "T" }')[1].rsplit('```')[0])
        out = write_task_ai_result(text, entries[0], '结论：追问已处理')
        self.assertNotIn('💬 追问', out, '回填清除追问块（内容并入结论）')
        self.assertIn('> **🤖 AI 结论**', out)
        self.assertIn('结论：追问已处理', out)
        entries2 = make_entries(out.split('```tasklist { name: "T" }')[1].rsplit('```')[0])
        self.assertEqual(entries2[0].status, STATUS_AI_DONE)


class FollowupRidesTaskListTests(unittest.TestCase):
    def test_followup_reaches_ai_prompt_via_tasks_section(self):
        text = ('```tasklist { name: "T" }\n- [ ] 任务A: 说明\n'
                '> 💬 追问：重点验证暂停恢复\n```')
        rendered = render_tasks_for_ai(tasks_for_ai(text))
        self.assertIn('💬 追问：重点验证暂停恢复', rendered, '追问随任务正文进入提示词')
        self.assertIn('补充要求', rendered, '任务列表头部带追问语义说明')

    def test_receipt_eligibility_includes_followup_task(self):
        from core.ai_module.task_completion import completion_request
        from core.ai_module.task_prompt import render_tasks_for_ai
        text = ('```tasklist { name: "T" }\n- [ ] 任务A: 说明\n'
                '> 💬 追问：重点验证\n```')
        prompt = '前文\n' + render_tasks_for_ai(tasks_for_ai(text))
        receipts, instructions = completion_request(text, prompt)
        self.assertIn('任务A: 说明', str(receipts.values()), '带追问的任务有回执资格')
        self.assertIn('💬 追问', instructions, '回执指令要求回应追问')


class CardButtonTests(unittest.TestCase):
    def test_ai_task_gets_followup_button(self):
        button = build_task_followup_button('任务A')
        self.assertIn('task-followup-btn', button)
        self.assertIn('onTaskFollowupClick', button)
        self.assertNotIn('data-followup', button, '没有已保存的追问就不带预填内容')

    def test_card_renders_followup_as_blockquote(self):
        html = build_tasklist_html(make_entries(
            '- [ ] 任务A: 说明\n> 💬 追问：补充要求\n'))
        self.assertIn('<blockquote class="task-followup-quote">', html, '追问在卡片正文渲染为可见引用块')
        self.assertIn('data-followup="补充要求"', html, '追问全文随按钮带走')


class CardPrefillTests(unittest.TestCase):
    """追问框预填只认按钮上的 data-followup（2026-11-28 用户纠正：不要把父任务的 AI 回复填进追问框）。"""
    SOURCE = (
        '```tasklist { name: "T" }\n'
        '- [▶] 任务A: 说明\n'
        '正文一行\n\n'
        '> 用户自己的引用\n\n'
        '<!-- wb-ai-conclusion:start -->\n'
        '> **🤖 AI 结论**\n'
        '>\n'
        '> 上一轮的结论\n'
        '<!-- wb-ai-conclusion:end -->\n\n'
        '> 💬 追问：一点进展也没有啊\n'
        '> 第二行\n'
        '- [ ] 任务B: 没有追问\n'
        '普通正文\n'
        '```\n'
    )

    @classmethod
    def setUpClass(cls):
        cls.html = render_markdown(cls.SOURCE, PluginContext(project_path='D:/project'))

    def card(self, title):
        for card in re.findall(r'<div class="task-item .*?</details></div>', self.html, re.S):
            if f'data-title="{title}"' in card:
                return card
        self.fail('没有这张任务卡：' + title)

    def test_button_carries_only_the_saved_followup(self):
        card = self.card('任务A: 说明')
        saved = re.findall(r'data-followup="([^"]*)"', card)
        self.assertEqual(saved, ['一点进展也没有啊&#10;第二行'])
        self.assertNotIn('data-followup', self.card('任务B: 没有追问'))

    def test_followup_quote_is_rendered_as_its_own_marked_block(self):
        card = self.card('任务A: 说明')
        self.assertIn('<blockquote class="task-followup-quote">', card)
        # AI 结论仍是独立的引用块；追问不再并进它里面
        conclusion = card.index('<strong>🤖 AI 结论</strong>')
        followup = card.index('task-followup-quote')
        self.assertLess(card.index('</blockquote>', conclusion), followup)

    def test_page_prefills_from_the_data_attribute_only(self):
        import ui.widgets.markdown_preview as module
        source = Path(module.__file__).read_text(encoding='utf-8')
        start = source.index('function onTaskFollowupClick')
        body = source[start:source.index('function onArchifyOpenClick', start)]
        self.assertIn("input.value = btn.getAttribute('data-followup') || '';", body)
        self.assertNotIn('blockquote', body, '页面不再扫正文里的引用块（会拿到 AI 结论）')

    def test_in_place_ai_result_withdraws_the_followup_from_the_card(self):
        import ui.widgets.markdown_preview as module

        class Page:
            def __init__(self):
                self.scripts = []

            def runJavaScript(self, script):
                self.scripts.append(script)

        class Web:
            def __init__(self):
                self._page = Page()

            def page(self):
                return self._page

        preview = module.MarkdownPreview.__new__(module.MarkdownPreview)
        preview._page_ready = True
        preview.update_task_item_status = lambda *args, **kwargs: None
        preview.web = Web()
        preview.update_task_ai_result('任务A: 说明', '新结论', 'updated')
        script = preview.web.page().scripts[-1]
        self.assertIn("querySelectorAll('blockquote.task-followup-quote')", script)
        self.assertIn('q.remove()', script)
        self.assertIn("removeAttribute('data-followup')", script)
        self.assertIn('task-ai-conclusion', script)


class PanelSaveTests(unittest.TestCase):
    def test_save_writes_followup_without_ai_run(self):
        from ui.start_work import StartWorkPanel
        saved = []
        panel = SimpleNamespace()
        panel.__dict__.update(
            _require_project=lambda: True,
            editor=SimpleNamespace(set_task_followup=lambda title, text: saved.append((title, text)) or True),
            ai_output_signal=SimpleNamespace(emit=lambda text: emitted.append(text)),
        )
        emitted = []
        StartWorkPanel._on_task_followup_saved(panel, '任务A: 说明', '  追问内容  ')
        self.assertEqual(saved, [('任务A: 说明', '追问内容')])
        self.assertTrue(any('已记录' in text for text in emitted))
        self.assertTrue(any('任务列表' in text for text in emitted))

    def test_empty_or_failed_save_is_quiet(self):
        from ui.start_work import StartWorkPanel
        emitted = []
        panel = SimpleNamespace()
        panel.__dict__.update(
            _require_project=lambda: True,
            editor=SimpleNamespace(set_task_followup=lambda title, text: False),
            ai_output_signal=SimpleNamespace(emit=lambda text: emitted.append(text)),
        )
        StartWorkPanel._on_task_followup_saved(panel, '任务A', '')
        StartWorkPanel._on_task_followup_saved(panel, '任务A', '   ')
        StartWorkPanel._on_task_followup_saved(panel, '任务A', '有效')  # 写入失败
        self.assertEqual(emitted, [], '空输入与写入失败都不打扰')


if __name__ == '__main__':
    unittest.main(verbosity=2)
