"""Rendered prose stays editable around plugins without changing other blocks."""
import ast
import json
import os
import shutil
import subprocess
import unittest
from html.parser import HTMLParser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from tests.test_plugin_common_menu import HtmlTree

import ui.widgets.markdown_preview as preview_module
from core.markdown.prose import add_prose_gaps, prose_gap_value, prose_spans
from core.markdown.prose_patch import plan_prose_patch
from ui.components.schedule_editor import ScheduleEditor
from ui.markdown_prose_patch import apply_prose_commit


class VisibleMarkup(HTMLParser):
    """Compare normal rendering while ignoring editing wrappers and whitespace."""
    def __init__(self, html):
        super().__init__()
        self.events, self.stack = [], []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        transparent = 'data-wb-prose' in attrs
        if tag not in ('br', 'hr', 'img', 'input', 'meta', 'link'):
            self.stack.append((tag, transparent))
        if not transparent:
            attrs.pop('data-wb-edit', None)
            attrs.pop('data-wb-prose-heading', None)
            attrs.pop('data-wb-prose-source', None)
            self.events.append(('open', tag, sorted(attrs.items())))

    def handle_endtag(self, tag):
        transparent = False
        if self.stack and self.stack[-1][0] == tag:
            _, transparent = self.stack.pop()
        if not transparent:
            self.events.append(('close', tag))

    def handle_data(self, text):
        if text.strip():
            self.events.append(('text', text))


class ProseInlineEditTests(unittest.TestCase):
    def test_fresh_start_work_panel_opens_and_refreshes_editable_task_bodies(self):
        """Use the real widget constructor so fixtures cannot invent retired fields."""
        import sys
        fixture = Path(__file__).with_name('fixtures') / 'start_work_preview.py'
        result = subprocess.run([sys.executable, '-X', 'utf8', str(fixture)],
            cwd=fixture.parents[2], capture_output=True, text=True, encoding='utf-8',
            env={**os.environ, 'QT_QPA_PLATFORM': 'offscreen', 'QT_OPENGL': 'software',
                 'QTWEBENGINE_CHROMIUM_FLAGS': '--disable-gpu --disable-gpu-compositing'}, timeout=45)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('PASS: real project task preview', result.stdout)

    def test_joined_prose_uses_exact_ranges_and_cannot_cross_plugins(self):
        from core.markdown.prose_join import plan_prose_join
        for eol in ('\n', '\r\n'):
            source = eol.join(['# Title', '', '正文', '', '```text', 'keep', '```', '', '尾文'])
            view, _ = self.render_gaps(source)
            heading = next(i for i, item in enumerate(view._edit_sources) if item['kind'] == 'heading')
            texts = [i for i, item in enumerate(view._edit_sources) if item['kind'] == 'prose']
            joined = plan_prose_join(source, view._edit_sources, texts[0], heading)
            self.assertEqual(joined['raw'], eol.join(['# Title', '', '正文']))
            self.assertEqual(joined['prefix'], '# Title' + eol * 2)
            self.assertEqual(joined['entries'][heading]['kind'], 'retired')
            self.assertIsNone(plan_prose_join(source, view._edit_sources, texts[-1], texts[0]))
            self.assertIsNone(plan_prose_join(source + 'external', view._edit_sources, -1, heading))

    def test_join_cancel_restores_registration_and_commit_stays_local(self):
        from ui.markdown_prose_join import begin_prose_join, finish_prose_join
        source = '# Title\n\n正文\n\n```powershell\nWrite-Output keep\n```\n\n尾文'
        view, calls = self.patch_view(source)
        original = view._edit_sources
        current = next(i for i, item in enumerate(original) if item['kind'] == 'prose')
        previous = next(i for i, item in enumerate(original) if item['kind'] == 'heading')
        plan = json.loads(begin_prose_join(view, str(current), str(previous)))
        self.assertEqual(view.editable_source(current)['raw'], plan['raw'])
        self.assertIsNone(view.editable_source(previous))
        finish_prose_join(view, current, cancelled=True)
        self.assertIs(view._edit_sources, original)
        begin_prose_join(view, str(current), str(previous))
        updated = source.replace('# Title\n\n正文', '# Title正文')
        self.assertTrue(apply_prose_commit(view, updated, {'proseCommit': {'idx': current, 'value': '# Title正文'}}))
        self.assertFalse(view._prose_join_backups)
        self.assertEqual(view._buffer, updated)
        self.assertIn('wbApplyProseCommit', calls[0][0])
        self.assertTrue(any(item['raw'] == '```powershell\nWrite-Output keep\n```' for item in view._edit_sources))

    def test_aborted_second_join_keeps_the_first_join_reversible(self):
        from ui.markdown_prose_join import begin_prose_join, finish_prose_join
        source = '# Title\n\none\n\ntwo'
        original = [{'kind': kind, 'raw': raw, 'offset': source.index(raw), 'nth': 0}
                    for kind, raw in [('heading', '# Title'), ('prose', 'one'), ('prose', 'two')]]
        view = SimpleNamespace(_inline_edit=True, _buffer=source, _edit_sources=original)
        begin_prose_join(view, '2', '1')
        first = view._edit_sources
        begin_prose_join(view, '2', '0')
        finish_prose_join(view, '2', aborted=True)
        self.assertIs(view._edit_sources, first)
        self.assertEqual(view._edit_sources[0]['kind'], 'heading')
        finish_prose_join(view, '2', cancelled=True)
        self.assertIs(view._edit_sources, original)

    def test_join_cancel_retains_blocks_registered_by_an_unrelated_append(self):
        from ui.markdown_prose_join import begin_prose_join, finish_prose_join
        source = '# Title\n\n正文'
        view, _ = self.patch_view(source)
        current = next(i for i, item in enumerate(view._edit_sources) if item['kind'] == 'prose')
        previous = next(i for i, item in enumerate(view._edit_sources) if item['kind'] == 'heading')
        begin_prose_join(view, current, previous)
        view._buffer += '\n\n新增'
        added = {'kind': 'prose', 'raw': '新增', 'offset': len(source) + 2, 'nth': 0}
        view._edit_sources.append(added)
        finish_prose_join(view, current, cancelled=True)
        self.assertEqual(view._buffer, source + '\n\n新增')
        self.assertIs(view._edit_sources[-1], added)
        self.assertEqual(view.editable_source(current)['raw'], '正文')
        self.assertEqual(view.editable_source(previous)['raw'], '# Title')

    def render(self, source, editable=True):
        view = preview_module.MarkdownPreview.__new__(preview_module.MarkdownPreview)
        view._inline_edit = editable
        view._edit_sources = []
        view._code_blocks = []
        view._lesson_cache = {}
        view._action_placeholders = {}
        view._project_path = ''
        with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
            html = view._markdown_to_html(source)
        return view, html

    def render_gaps(self, source):
        view, html = self.render(source)
        view._buffer = source
        html = add_prose_gaps(html, source, view._edit_sources, view._register_prose_gap)
        return view, html

    def patch_view(self, source):
        view, _ = self.render_gaps(source)
        view._register_edit_source('document', source, source, 0)
        view._page_ready, view._needs_render = True, False
        view._append_log = [('md', source)]
        view._last_render_token = 1
        calls = []
        view.web = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=lambda *args: calls.append(args)))
        return view, calls

    def test_prose_patch_rebases_duplicates_gaps_and_document_without_changing_ids(self):
        source = '# Title\r\n\r\n同文\r\n\r\n```text\r\nkeep\r\n```\r\n\r\n同文\r\n'
        view, _ = self.patch_view(source)
        index = next(i for i, entry in enumerate(view._edit_sources) if entry['kind'] == 'prose')
        updated = source.replace('同文', '追加后的同文', 1)
        plan = plan_prose_patch(source, updated, view._edit_sources, {'idx': str(index), 'value': '追加后的同文'})
        self.assertIsNotNone(plan)
        entries = plan[2]
        self.assertEqual(len(entries), len(view._edit_sources))
        for item in entries:
            self.assertEqual(updated[item['offset']:item['offset'] + len(item['raw'])], item['raw'])
            if item['kind'] == 'prose-gap':
                self.assertEqual(item['document'], updated)
                self.assertEqual(updated[item['offset']:item['end']], item['raw'])
        tail = next(item for item in entries if item['kind'] == 'prose' and item['raw'] == '同文')
        self.assertEqual(tail['nth'], 1)
        self.assertEqual(entries[-1]['raw'], updated)

    def test_prose_patch_uses_normal_fragment_renderer_and_preserves_plugin_state(self):
        source = '# Title\n\n前文 **加粗**\n\n```powershell\nWrite-Output keep\n```\n\n尾文'
        view, calls = self.patch_view(source)
        index = next(i for i, entry in enumerate(view._edit_sources) if entry['kind'] == 'prose')
        previous = {name: getattr(view, name) for name in ('_code_blocks', '_lesson_cache', '_action_placeholders')}
        updated = source.replace('前文', '新前文')
        anchor = {'idx': str(index), 'top': 60, 'y': 10,
                  'proseCommit': {'idx': str(index), 'value': '新前文 **加粗**'}}
        with (patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')),
              patch.object(preview_module.MarkdownPreview, '_render') as full_render):
            view.set_markdown(updated, restore_scroll=anchor)
            full_render.assert_not_called()
        self.assertEqual(view._buffer, updated)
        self.assertEqual(view._append_log, [('md', updated)])
        for name, value in previous.items():
            self.assertIs(getattr(view, name), value)
        self.assertEqual(len(calls), 1)
        self.assertIn('wbApplyProseCommit(', calls[0][0])
        self.assertIn('<strong>加粗</strong>', calls[0][0])
        calls[0][1](True)
        self.assertTrue(view._page_ready)
        with patch.object(preview_module.MarkdownPreview, '_render') as render:
            calls[0][1](False)
            render.assert_called_once()
            self.assertEqual(view._restore_scroll_y, anchor)
            render.reset_mock()
            view._last_render_token += 1
            calls[0][1](False)
            render.assert_not_called()

    def test_prose_patch_falls_back_for_stale_changes_definitions_and_structure(self):
        source = '# Title\n\n正文'
        view, calls = self.patch_view(source)
        index = next(i for i, entry in enumerate(view._edit_sources) if entry['kind'] == 'prose')
        for value in ('', '```text\ncode\n```', '<!-- hidden -->', '@LESSON sample',
                      '[ref]: https://example.test', '#### 任务\n- [ ] 新任务'):
            updated = source.replace('正文', value)
            anchor = {'proseCommit': {'idx': str(index), 'value': value}}
            with self.subTest(value=value), patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
                self.assertFalse(apply_prose_commit(view, updated, anchor))
                self.assertEqual(view._buffer, source)
                self.assertEqual(view._edit_sources[index]['raw'], '正文')
        self.assertFalse(apply_prose_commit(view, source + '外部更新', {
            'proseCommit': {'idx': str(index), 'value': '新正文'}}))
        self.assertEqual(calls, [])

    def test_prose_patch_handles_headings_and_rejects_cross_block_definitions(self):
        source = '# Title\n\n正文'
        view, calls = self.patch_view(source)
        index = next(i for i, entry in enumerate(view._edit_sources) if entry['kind'] == 'heading')
        with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
            self.assertTrue(apply_prose_commit(view, source.replace('Title', '新标题'), {
                'proseCommit': {'idx': str(index), 'value': '# 新标题'}}))
        self.assertEqual(len(calls), 1)
        source = '使用 [文档][ref]\n\n```text\nkeep\n```\n\n[ref]: https://example.test'
        view, _ = self.patch_view(source)
        index = next(i for i, entry in enumerate(view._edit_sources) if entry['kind'] == 'prose')
        self.assertIsNone(plan_prose_patch(source, source.replace('使用', '打开'), view._edit_sources,
                                          {'idx': index, 'value': '打开 [文档][ref]'}))

    def test_new_text_and_paragraph_structure_save_locally(self):
        for source in ('', '# Title\n', '# Title\r\n\r\n```text\r\nkeep\r\n```\r\n'):
            view, calls = self.patch_view(source)
            index = next(i for i, item in enumerate(view._edit_sources) if item['kind'] == 'prose-gap')
            entry = view._edit_sources[index]
            value = '新增 **正文**\n第二行'
            updated = source[:entry['offset']] + prose_gap_value(entry, value) + source[entry['end']:]
            with self.subTest(source=source), patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
                self.assertTrue(apply_prose_commit(view, updated, {'proseCommit': {'idx': index, 'value': value}}))
            self.assertEqual(view._edit_sources[index]['kind'], 'prose')
            self.assertEqual(view._edit_sources[index]['raw'], value.replace('\n', '\r\n') if '\r\n' in source else value)
            for item in view._edit_sources:
                self.assertEqual(updated[item['offset']:item['offset'] + len(item['raw'])], item['raw'])
            self.assertIn('"gaps": [', calls[0][0])
            # The new region can be edited a second time using the same ID.
            before = view._edit_sources[index]['raw']
            after = before.replace('新增', '继续新增')
            second = updated[:view._edit_sources[index]['offset']] + after + updated[view._edit_sources[index]['offset'] + len(before):]
            with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
                self.assertTrue(apply_prose_commit(view, second, {'proseCommit': {'idx': index, 'value': after}}))

        view, calls = self.patch_view('# Title\n\n正文')
        index = next(i for i, item in enumerate(view._edit_sources) if item['kind'] == 'heading')
        value = '# Ti\n\n新段落'
        with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
            self.assertTrue(apply_prose_commit(view, value + '\n\n正文', {'proseCommit': {'idx': index, 'value': value}}))
        self.assertEqual(view._edit_sources[index]['kind'], 'prose')
        self.assertIn('<p>新段落</p>', calls[0][0])

    def test_empty_document_and_heading_only_have_an_input_island(self):
        for source in ('', '# Title', '# Title\n\n'):
            with self.subTest(source=source):
                view, html = self.render_gaps(source)
                gaps = [entry for entry in view._edit_sources if entry['kind'] == 'prose-gap']
                self.assertEqual(len(gaps), 1)
                self.assertEqual(gaps[0]['document'], source)
                self.assertEqual(gaps[0]['end'], len(source))
                self.assertIn('data-wb-prose-gap tabindex="0"', html)

    def test_input_islands_surround_plugins_without_entering_their_body(self):
        command = '```powershell\nWrite-Output keep\n```'
        source = '# Title\n\n' + command + '\n\n' + command + '\n'
        view, html = self.render_gaps(source)
        gaps = [entry for entry in view._edit_sources if entry['kind'] == 'prose-gap']
        self.assertEqual(len(gaps), 3)
        for gap in gaps:
            self.assertFalse(gap['raw'].strip())
        def visit(node, plugin=False):
            plugin = plugin or 'data-wb-plugin-source' in node['attrs']
            self.assertFalse(plugin and 'data-wb-prose-gap' in node['attrs'])
            for child in node['children']:
                visit(child, plugin)
        visit(HtmlTree(html).root)
        gap = gaps[1]
        value = prose_gap_value(gap, '新增 **正文**\n第二行')
        result = source[:gap['offset']] + value + source[gap['end']:]
        self.assertEqual(result.count(command), 2)
        self.assertIn('```\n\n新增 **正文**\n第二行\n\n```powershell', result)

    def test_new_prose_keeps_crlf_and_does_not_save_empty_placeholder_text(self):
        source = '# Title\r\n\r\n'
        view, _ = self.render_gaps(source)
        gap = next(entry for entry in view._edit_sources if entry['kind'] == 'prose-gap')
        self.assertEqual(prose_gap_value(gap, '\n\n '), gap['raw'])
        result = source[:gap['offset']] + prose_gap_value(gap, '第一行\n第二行')
        self.assertEqual(result, '# Title\r\n\r\n第一行\r\n第二行\r\n')

    def test_new_prose_island_rebases_when_ai_updates_an_earlier_plugin(self):
        source = '# Title\n\n```tasklist\n- [ ] Task\nBody\n```\n'
        view, _ = self.render_gaps(source)
        view._page_ready = False
        tail = next(i for i, entry in enumerate(view._edit_sources)
                    if entry['kind'] == 'prose-gap' and entry['end'] == len(source))
        updated = source.replace('Body', 'Body\nAdded result')
        view._sync_incremental_markdown(updated)
        gap = view._edit_sources[tail]
        self.assertEqual(gap['document'], updated)
        self.assertEqual(gap['end'], len(updated))
        result = updated[:gap['offset']] + prose_gap_value(gap, '后续正文')
        self.assertIn('Body\nAdded result\n```', result)
        self.assertTrue(result.endswith('\n\n后续正文\n'))

    def test_prose_before_between_and_after_plugins_has_its_own_edit_source(self):
        command = '```powershell\nWrite-Output keep\n```'
        source = '# Title\n\n第一段 **加粗**。\n\n' + command + '\n\n第二段 `内联代码` 和 ```长反引号```。\n\n' + command + '\n\n收尾段落。\n'
        view, html = self.render(source)
        prose = [(index, entry) for index, entry in enumerate(view._edit_sources) if entry['kind'] == 'prose']
        self.assertEqual([entry['raw'] for _, entry in prose], ['第一段 **加粗**。', '第二段 `内联代码` 和 ```长反引号```。', '收尾段落。'])
        for index, entry in prose:
            self.assertIn(f'data-wb-edit="{index}" data-wb-prose', html)
            self.assertNotIn('```powershell', entry['raw'])
        self.assertEqual(sum(entry['kind'] == 'plugin' for entry in view._edit_sources), 2)
        self.assertNotIn('WBPROSE_OPEN', html)

    def test_source_mapping_preserves_crlf_indentation_and_multiline_markdown(self):
        raw = '第一行 `代码`。\r\n第二行含两个尾随空格。  \r\n\r\n> 引用正文\r\n> 第二行'
        source = '# Title\r\n\r\n' + raw + '\r\n\r\n```action\r\nSummary\r\n```'
        view, _ = self.render(source)
        self.assertEqual(next(entry['raw'] for entry in view._edit_sources if entry['kind'] == 'prose'), raw)

    def test_multiline_edit_keeps_visible_line_breaks_after_rendering(self):
        original = '# Title\n\n原来的正文\n'
        view, _ = self.render(original)
        entry = next(entry for entry in view._edit_sources if entry['kind'] == 'prose')
        for eol in ('\n', '\r\n'):
            with self.subTest(eol=repr(eol)):
                draft = eol.join(['第一行', '第二行 **加粗**', '第三行 `代码`'])
                at = ScheduleEditor._find_nth(original, entry['raw'], entry['nth'])
                saved = original[:at] + draft + original[at + len(entry['raw']):]
                rendered, html = self.render(saved)
                self.assertEqual(next(item['raw'] for item in rendered._edit_sources
                                      if item['kind'] == 'prose'), draft)
                self.assertRegex(html, r'第一行<br\s*/?>\s*第二行 <strong>加粗</strong><br\s*/?>\s*第三行 <code>代码</code>')

    def test_draft_preview_and_committed_prose_use_the_same_line_breaks(self):
        view, _ = self.render('原来的正文')
        index = next(i for i, entry in enumerate(view._edit_sources) if entry['kind'] == 'prose')
        calls = []
        view.web = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=calls.append))
        draft = '第一行\n第二行\n第三行'
        with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
            view._on_edit_preview(str(index), draft, 'revision-1')
        args = json.loads('[' + calls[0][len('wbUpdateEditPreview('):-1] + ']')
        _, committed = self.render(draft)
        self.assertEqual(VisibleMarkup(args[2]).events, VisibleMarkup(committed).events)
        self.assertEqual(sum(event[:2] == ('open', 'br') for event in VisibleMarkup(committed).events), 2)

    def test_task_and_plugin_bodies_keep_their_line_breaks(self):
        from core.md_plugins.builtins import md_to_html
        self.assertRegex(md_to_html('第一行\n第二行'), r'第一行<br\s*/?>\s*第二行')
        sources = [
            '# Title\n\n#### 任务列表\n- [ ] 任务\n\n  第一行\n  第二行\n',
            '# Title\n\n```tasklist\n- [ ] 任务\n第一行\n第二行\n```',
        ]
        for source in sources:
            with self.subTest(source=source):
                _, html = self.render(source)
                self.assertRegex(html, r'第一行<br\s*/?>\s*第二行')

    def test_line_breaks_preserve_quotes_lists_and_code_blocks(self):
        source = ('> 引用第一行\n> 引用第二行\n\n'
                  '- 列表第一行\n  列表续行\n\n'
                  '```text\n代码第一行\n代码第二行\n```')
        _, html = self.render(source)
        self.assertRegex(html, r'引用第一行<br\s*/?>\s*引用第二行')
        self.assertRegex(html, r'列表第一行<br\s*/?>\s*列表续行')
        self.assertRegex(html, r'<code[^>]*>代码第一行\n代码第二行\n</code>')

    def test_duplicate_text_in_heading_and_code_cannot_claim_the_paragraph(self):
        source = '# 重复文字\n\n```text\n重复文字\n```\n\n重复文字\n\n```action\nSummary\n```\n\n重复文字'
        view, _ = self.render(source)
        prose = [entry for entry in view._edit_sources if entry['kind'] == 'prose']
        self.assertEqual([entry['nth'] for entry in prose], [2, 3])
        entry = prose[-1]
        at = ScheduleEditor._find_nth(source, entry['raw'], entry['nth'])
        result = source[:at] + '只改最后一段' + source[at + len(entry['raw']):]
        self.assertTrue(result.endswith('只改最后一段'))
        self.assertEqual(result.count('重复文字'), 3)

    def test_fences_task_sections_and_hidden_markers_are_not_prose(self):
        source = ('开头正文\n\n````tasklist\n- [] Task\n```powershell\necho hi\n```\n````\n\n'
                  '#### Tasks\n- [] One\nBody\n<!-- /tasks -->\n\n结尾正文\n\n```python\nunclosed')
        view, _ = self.render(source)
        self.assertEqual([entry['raw'] for entry in view._edit_sources if entry['kind'] == 'prose'], ['开头正文', '结尾正文', 'Body'])
        self.assertEqual(list(prose_spans('<!-- hidden -->\n\n```text\nnot prose')), [])

    def test_task_prose_maps_repeated_text_without_entering_nested_plugin_controls(self):
        source = ('# Title\n\n````tasklist\n- [] 同名任务\n相同 **正文**\n\n'
                  '```action\n相同 **正文**\n```\n\n相同 **正文**\n\n- [] 同名任务\n相同 **正文**\n````')
        view, html = self.render(source)
        prose = [item for item in view._edit_sources if item['kind'] == 'prose']
        self.assertEqual(len(prose), 3)
        self.assertEqual([item['nth'] for item in prose], [0, 2, 3])
        for item in prose:
            self.assertEqual(source[item['offset']:item['offset'] + len(item['raw'])], item['raw'])
        _, readonly = self.render(source, editable=False)
        self.assertEqual(VisibleMarkup(html).events, VisibleMarkup(readonly).events)
        self.assertNotIn('data-wb-prose', readonly)

    def test_task_prose_local_save_updates_parent_source_and_preserves_siblings(self):
        for source in ('#### Tasks\n- [] First\nBody **bold**.\n\n- [] Second\nBody **bold**.',
                       '# Title\n\n````tasklist\n- [] First\nBody **bold**.\n\n```powershell\nWrite-Output keep\n```\n- [] Second\nBody **bold**.\n````'):
            view, calls = self.patch_view(source)
            index = [i for i, item in enumerate(view._edit_sources) if item['kind'] == 'prose'][-1]
            entry = view._edit_sources[index]
            value = entry['raw'].replace('bold', 'boXld')
            updated = source[:entry['offset']] + value + source[entry['offset'] + len(entry['raw']):]
            with self.subTest(source=source), patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
                self.assertTrue(apply_prose_commit(view, updated, {'proseCommit': {'idx': index, 'value': value}}))
            for item in view._edit_sources:
                self.assertEqual(updated[item['offset']:item['offset'] + len(item['raw'])], item['raw'])
            self.assertEqual(updated.count('Body **bold**.'), 1)
            parent = next(item for item in view._edit_sources if item['kind'] in ('plugin', 'task'))
            self.assertIn('boXld', parent['raw'])
            if parent['kind'] == 'plugin':
                self.assertIn('"pluginSources": [[', calls[0][0])

    def test_edit_markers_do_not_change_markdown_rendering(self):
        examples = [
            '# Title\n\n段落 **加粗** `代码`\n换行。\n\n```powershell\necho hi\n```\n\n收尾',
            '# Title\n\n- one\n\n- two\n  continued\n\n> 引用\n> 第二行\n\n```action\nSummary\n```',
            '## Heading\n正文\n\n| A | B |\n|---|---|\n| 一 | 二 |\n\n```python\nprint(1)\n```',
            'See [文档][ref] and https://example.test/\n\n[ref]: https://example.test/doc\n\n```action\nSummary\n```',
            '<section>\n<p>HTML 正文</p>\n</section>\n\n```action\nSummary\n```\n\n正文',
        ]
        for source in examples:
            with self.subTest(source=source):
                _, editable = self.render(source)
                _, readonly = self.render(source, editable=False)
                self.assertEqual(VisibleMarkup(editable).events, VisibleMarkup(readonly).events)

    def test_readonly_preview_does_not_offer_prose_edits(self):
        view, html = self.render('普通文字\n\n```action\nSummary\n```\n\n尾文', editable=False)
        self.assertNotIn('data-wb-edit', html)
        self.assertFalse(view._edit_sources)

    def test_python_edit_entry_injects_only_the_selected_prose(self):
        view, _ = self.render('前文\n\n```action\nSummary\n```\n\n尾文')
        index = next(i for i, entry in enumerate(view._edit_sources) if entry['raw'] == '尾文')
        calls = []
        view.web = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=calls.append))
        view._on_edit_block(str(index))
        self.assertEqual(calls, [f'wbBeginEdit({index}, "尾文")'])

    def test_double_click_leaves_prose_to_native_word_selection(self):
        node = shutil.which('node')
        if not node:
            self.skipTest('Node.js required for event dispatch check')
        source = '前文 **加粗**\n\n```powershell\necho keep\n```\n\n尾文'
        view, html = self.render(source)
        tree = HtmlTree(html)
        edit_script = preview_module._read_asset('inline_edit.js')
        start = edit_script.index("        document.addEventListener('dblclick'")
        handler = edit_script[start:edit_script.index("        window.addEventListener('blur'", start)]
        script = r'''
const assert = require('node:assert/strict');
const fs = require('node:fs');
let callback, edited;
const bridge = {onEditBlock: idx => edited = String(idx)};
const document = {addEventListener: (_, fn) => callback = fn};
class Element {
  constructor(node, parent = null) {
    this.tag = node.tag; this.attrs = node.attrs; this.parentElement = parent;
    this.children = node.children.map(child => new Element(child, this));
  }
  matches(selector) {
    return selector.split(',').some(part => {
      const sel = part.trim();
      if (sel.startsWith('.')) return (this.attrs.class || '').split(' ').includes(sel.slice(1));
      if (sel.startsWith('[')) return sel.slice(1, -1) in this.attrs;
      return sel === this.tag;
    });
  }
  closest(selector) {
    for (let el = this; el; el = el.parentElement) if (el.matches(selector)) return el;
    return null;
  }
  getAttribute(key) { return this.attrs[key]; }
  all() { return this.children.flatMap(el => [el, ...el.all()]); }
}
'''
        script += preview_module._read_asset('prose_selection.js').split('var wbProseSelection', 1)[0]
        script += handler
        script += r'''
const fixture = JSON.parse(fs.readFileSync(0, 'utf8'));
const root = new Element(fixture.tree);
const prose = root.all().filter(el => 'data-wb-prose' in el.attrs);
assert.equal(prose.length, 2);
for (const region of prose) {
  for (const target of [region, ...region.all()]) {
    edited = null;
    callback({target, preventDefault() {}});
    assert.equal(edited, null, 'prose must not reopen the plugin source editor');
  }
}
edited = null;
callback({target: root, preventDefault() {}});
assert.equal(edited, null);
console.log('PASS');
'''
        result = subprocess.run([node, '-e', script], input=json.dumps({'tree': tree.root, 'entries': view._edit_sources}),
                                capture_output=True, text=True, timeout=20, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), 'PASS')

    def test_caret_handoff_survives_the_host_scroll_restore_bridge(self):
        view, _ = self.render('正文')
        calls = []
        view.web = SimpleNamespace(page=lambda: SimpleNamespace(runJavaScript=calls.append))
        focus = {'source': 'c291cmNl', 'gap': False, 'occurrence': 0, 'offset': 2}
        anchor = {'idx': '0', 'top': 120, 'y': 230, 'proseFocus': focus}
        view._restore_scroll_y = view.decode_scroll_restore(json.dumps(anchor))
        view._apply_pending_scroll()
        self.assertIn('wbResumeProseEdit(', calls[-1])
        self.assertEqual(json.loads(calls[-1][len('wbResumeProseEdit('):-1]), focus)
        self.assertIsNone(view._restore_scroll_y)
        view._apply_pending_scroll()
        self.assertEqual(len(calls), 2)


def write_browser_fixture(path):
    """Build offline browser fixtures from the current renderer and edit script."""
    import re
    source = Path(preview_module.__file__).read_text(encoding='utf-8')
    template = next(node.value for node in ast.walk(ast.parse(source))
                    if isinstance(node, ast.Constant) and isinstance(node.value, str)
                    and node.value.startswith('<!DOCTYPE html>') and '@@INLINE_EDIT_JS@@' in node.value)
    context_start = template.index('        function wbScrollAnchor(')
    context_end = template.index('        function onTaskStatusChange(', context_start)
    script = (template[context_start:context_end].replace('@@PREVIEW_CONTEXT_MENU_JS@@', preview_module._read_asset('preview_context_menu.js'))
              + preview_module._read_asset('prose_selection.js')
              + '\n' + preview_module._read_asset('marked.min.js')
              + '\n' + preview_module._read_asset('prose_model.js')
              + '\n' + preview_module._read_asset('prose_boundary.js')
              + '\n' + preview_module._read_asset('prose_input.js')
              + '\n' + preview_module._read_asset('prose_editor.js')
              + '\n' + preview_module._read_asset('document_links.js')
              + '\n' + preview_module._read_asset('plugin_actions.js')
              + '\n' + preview_module._read_asset('inline_edit.js')
              + '\n' + preview_module._read_asset('image_paste.js'))
    css = re.sub(r'@@[A-Z_]+@@', '', '\n'.join(re.findall(r'<style>(.*?)</style>', template, re.DOTALL)))
    css = (preview_module._read_asset('github-markdown.min.css')
           + preview_module._read_asset('highlight-github.min.css')
           + preview_module._read_asset('markdown_base.css') + css
           + preview_module._read_asset('flow_nodes.css')
           + preview_module._read_asset('prose_editor.css') + preview_module._read_asset('plugin_actions.css'))
    bridge = '''window.proseEvents={drafts:[],commits:[],cancels:[],previews:[],contexts:[],pluginContexts:[],links:[],pluginCopies:[],imagePastes:[]};
var bridge={onEditBlockDraft:(...v)=>proseEvents.drafts.push(v),
onProseJoin:(idx,previous,done)=>done(JSON.stringify(window.proseJoinPlans[idx+':'+previous] || null)),
onProseJoinAbort:()=>{},
onLinkActivated:(...v)=>proseEvents.links.push(v),
onEditBlockCommit:(...v)=>proseEvents.commits.push(v),
onEditBlockCancel:(...v)=>proseEvents.cancels.push(v),
onEditPreview:(...v)=>proseEvents.previews.push(v),
onTaskContext:(idx,row,scroll,done)=>{proseEvents.contexts.push([idx,row,scroll]);window.finishContextMenu=done;},
onPluginContext:(...v)=>proseEvents.pluginContexts.push(v),
onPluginCopyContent:(raw,done)=>{proseEvents.pluginCopies.push(raw);done(true);},
onPasteImages:(...v)=>proseEvents.imagePastes.push(v),
onEditBlock:idx=>wbBeginEdit(idx, '```text\\nkeep\\n```')};
'''
    command = '```powershell\nWrite-Output keep\n```'
    examples = {'empty': '', 'heading': '# Title\n',
                    'plugins': '# Title\n\n' + command + '\n\n' + command + '\n',
                    'prosePlugin': '# Title\n\n正文\n\n' + command + '\n\n尾文',
                    'prose': '# Title\n\n原来的 **正文**', 'readonly': '只读正文',
                    'readonlyPlugin': command,
                    'instancePlugin': '````loop { name: "copy", container: "list" }\n## 容器\n- one\n## 提示词\nInspect\n## 执行\n' + command + '\n````',
                    'nestedPlugins': '````tasklist\n- [] First\n' + command + '\n- [] Second\n' + command + '\n````',
                    'rich': '开始 **粗体** 和 `代码`。\n第二行。\n\n保留 *斜体* 与 [链接][ref]。\n\n[ref]: https://example.test/doc',
                    'blocks': '第一段 **保留**。\n\n第二段，点击这里输入。\n\n第三段 `保留`。',
        'blocksSaved': '第一段 **保留**。\n\n第二段新增，点击这里输入。\n\n第三段 `保留`。',
                    'lists': '- 第一项\n- 第二项\n\n> 引用正文\n> 引用续行',
                    'table': '| A | B |\n|---|---|\n| 一 | 二 |', 'code': '```text\nkeep\n```',
                    'html': '正文 <span title="保留">自定义</span>。',
                    'crlf': '首行 **加粗**。\r\n第二行\r\n\r\n后段。',
                    'aligned': '| A | B |\n|:---|---:|\n| 一 | 二 |'}
    examples.update({'htmlBlock': '<section title="保留">\n<p>HTML 正文</p>\n</section>',
                     'details': '# SDK资料\n\n前文 **保留**。\n\n<details>\n<summary><span>展开SDK版本、平台接口及资料依据</span></summary>\n\n## SDK版本\n\n- SDK: 5.0\n- 平台接口: 说明\n\n</details>\n\n末尾 **保留**。',
                     'detailsHtml': '# SDK资料\n\n前文 **保留**。\n\n<details>\n<summary><span>展开SDK版本、平台接口及资料依据</span></summary>\n<p>SDK <strong>5.0</strong></p>\n<details open><summary>平台接口</summary><p>嵌套资料</p></details>\n</details>\n\n末尾 **保留**。',
                     'detailsCode': '# SDK资料\n\n<details>\n<summary><span>展开SDK版本、平台接口及资料依据</span></summary>\n\n```text\nSDK 5.0\n```\n\n</details>',
                     'readonlyDetails': '<details>\n<summary><span>展开SDK版本、平台接口及资料依据</span></summary>\n<p>SDK <strong>5.0</strong></p>\n</details>',
                     'links': '# Links\n\n[本地](./本地%20文档.md#章节) · [上一层](../设计.md) · [绝对](E:/docs/说明.md) · [网页](https://example.test/docs?q=1&x=2) · [锚点](#links)\n\n普通文字 **保留**',
                     'htmlMultiple': '<div title="一">第一段</div>\n<div title="二">第二段</div>',
                     'definitions': '术语\n: 定义正文',
                     'definitionMultiple': '术语\n: 定义正文\n\n术语二\n: 第二个定义\n\n尾段',
                     'taskText': '# Title\n\n````tasklist\n- [] First\nBody **bold**.\n\n```powershell\nWrite-Output keep\n```\n- [] Second\nBody **bold**.\n````',
                     'longText': '\n\n'.join('第' + str(i) + '段 **保留**。' for i in range(2000))})
    helper, fixtures = ProseInlineEditTests(), {}
    for name, markdown in examples.items():
        readonly = name.startswith('readonly')
        view, html = helper.render(markdown, editable=False) if readonly else helper.render_gaps(markdown)
        if not readonly:
            index = view._register_edit_source('document', markdown, markdown, 0)
            html = f'<div data-wb-document data-wb-edit="{index}">{html}</div>'
        from core.markdown.prose_join import plan_prose_join
        joins = {}
        for current in range(len(view._edit_sources)):
            for previous in range(len(view._edit_sources)):
                plan = plan_prose_join(markdown, view._edit_sources, current, previous)
                if plan is not None:
                    joins[f'{current}:{previous}'] = {key: value for key, value in plan.items() if key != 'entries'}
        fixtures[name] = ('<!doctype html><html><head><meta charset="utf-8"><style>' + css +
                          '</style></head><body class="markdown-body"><div id="content-container">' + html +
                          '</div><button id="outside">保存到外部</button><script>window.proseJoinPlans='
                          + json.dumps(joins, ensure_ascii=False) + ';' + bridge + script +
                          '</script></body></html>')
    patches = {}
    for name, source, value, kind in (
            ('newText', '# Title\n', '新增 **正文**\n第二行', 'prose-gap'),
            ('headingSplit', '# Title\n', '# Ti\n\n新tle', 'heading'),
            ('headingJoined', examples['prose'], '# Title原来的 **正文**', 'prose'),
            ('selectionSaved', examples['prosePlugin'], '正新文', 'prose'),
            ('detailsSaved', examples['detailsHtml'], examples['detailsHtml'].split('\n\n', 1)[1].replace('前文', '前新文', 1), 'prose'),
            ('taskText', examples['taskText'], 'Body **boXld**.', 'prose')):
        view, calls = helper.patch_view(source)
        index = next(i for i, item in enumerate(view._edit_sources) if item['kind'] == kind)
        if name == 'taskText':
            index = [i for i, item in enumerate(view._edit_sources) if item['kind'] == kind][-1]
        item = view._edit_sources[index]
        if name == 'headingJoined':
            from ui.markdown_prose_join import begin_prose_join
            previous = next(i for i, row in enumerate(view._edit_sources) if row['kind'] == 'heading')
            begin_prose_join(view, str(index), str(previous))
            item = view._edit_sources[index]
        replacement = prose_gap_value(item, value) if kind == 'prose-gap' else value
        position = item['offset']
        updated = source[:position] + replacement + source[position + len(item['raw']):]
        with patch.object(preview_module, 'load_settings', return_value=SimpleNamespace(lesson_path='')):
            assert apply_prose_commit(view, updated, {'proseCommit': {'idx': index, 'value': value}})
        patches[name] = json.loads(calls[0][0].split('wbApplyProseCommit(', 1)[1][:-1])
    fixtures['_prosePatches'] = patches
    Path(path).write_text(json.dumps(fixtures, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    unittest.main()
