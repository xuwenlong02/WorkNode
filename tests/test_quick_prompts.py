"""AI 协助弹窗的固定提示词（「提示词」菜单）：选一条，附加到输入内容后面。

纯 QtWidgets 离屏验证，不发送任何 AI 请求。
"""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import unittest

from PyQt6.QtWidgets import QApplication, QMenu, QPushButton

from ui.quick_prompts import ADD_ON, DOCUMENT, QUICK_PROMPTS, SCENE, QuickPrompt, prompt_groups
from ui.floating_ai_window import AIComposer


def by_key(key):
    return next(prompt for prompt in QUICK_PROMPTS if prompt.key == key)


class QuickPromptDataTests(unittest.TestCase):
    def test_keys_are_unique_and_every_prompt_is_short_and_self_contained(self):
        keys = [prompt.key for prompt in QUICK_PROMPTS]
        self.assertEqual(len(keys), len(set(keys)))
        for prompt in QUICK_PROMPTS:
            with self.subTest(key=prompt.key):
                self.assertTrue(prompt.label and '\n' not in prompt.label)
                self.assertGreaterEqual(len(prompt.text), 10)
                self.assertLessEqual(len(prompt.text), 120, '一条简短的语句')
                self.assertIn(prompt.group, (SCENE, ADD_ON, DOCUMENT))
                self.assertNotIn('上述', prompt.text, '附加在末尾时「上述」指向不清')
        # 菜单行图标名必须是应用线性图标表里有的（写错会静默退回中性圆点）
        from ui.components import menu_icons
        self.assertTrue(all(prompt.icon in menu_icons._SHAPES for prompt in QUICK_PROMPTS))
        self.assertNotEqual({prompt.icon for prompt in QUICK_PROMPTS}, {"item"}, '各场景有自己的图标')

    def test_the_three_requested_scenarios_say_what_each_case_needs(self):
        review = by_key('review').text
        # 评审修改：先评估意见，不一定要照着改，但不采纳必须给理由
        for word in ('评估', '不采纳', '理由'):
            self.assertIn(word, review)
        solve = by_key('solve').text
        for word in ('任务内容', '修改代码或文档'):
            self.assertIn(word, solve)
        resume = by_key('resume').text
        # 中断续做：先核对断点，不重复、不把没验证的当成完成
        for word in ('中断', '核对', '断点', '不要重复'):
            self.assertIn(word, resume)

    def test_other_common_scenes_and_add_ons_are_covered(self):
        self.assertEqual([prompt.key for prompt in QUICK_PROMPTS if prompt.group == SCENE],
                         ['review', 'solve', 'resume', 'fix', 'analyze', 'plan', 'explain', 'notes'])
        self.assertEqual([prompt.key for prompt in QUICK_PROMPTS if prompt.group == ADD_ON],
                         ['verify', 'minimal', 'docs', 'risk'])
        self.assertEqual([prompt.key for prompt in QUICK_PROMPTS if prompt.group == DOCUMENT],
                         ['tighten', 'one-diagram', 'outline'])
        self.assertEqual(prompt_groups(QUICK_PROMPTS), (SCENE, ADD_ON, DOCUMENT))
        # 「精简文档」要触发提示词里的精简清单（core.documents.doc_style.looks_like_tightening 认这个词）
        from core.documents.doc_style import looks_like_tightening
        self.assertTrue(looks_like_tightening(by_key('tighten').text))
        self.assertTrue(all(not looks_like_tightening(prompt.text) for prompt in QUICK_PROMPTS
                            if prompt.key != 'tighten'))
        self.assertEqual(prompt_groups(QUICK_PROMPTS[:1]), (SCENE,))


class QuickPromptMenuTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def composer(self, **kwargs):
        widget = AIComposer(**kwargs)
        self.addCleanup(widget.deleteLater)
        return widget

    def actions(self, widget, group=None):
        """菜单里的提示词动作（跳过分组标题与分隔线）；group 只取某一组。

        分组标题是带文字的分隔线（``addSection``），``isSeparator()`` 也为真，要先认标题。
        """
        found, current = [], None
        for action in widget._prompt_menu.actions():
            if action.text() in (SCENE, ADD_ON, DOCUMENT):
                current = action.text()
                continue
            if action.isSeparator():
                continue
            if group is None or current == group:
                found.append(action)
        return found

    def test_button_sits_in_the_action_row_and_lists_every_prompt_with_its_text(self):
        widget = self.composer()
        button = widget.prompt_btn
        self.assertIsInstance(button, QPushButton)
        self.assertEqual(button.objectName(), 'quietAction')
        self.assertIs(button.menu(), widget._prompt_menu)
        self.assertTrue(widget._prompt_menu.toolTipsVisible())
        listed = [action.data() for action in self.actions(widget)]
        self.assertEqual(listed, [prompt.key for prompt in QUICK_PROMPTS])
        self.assertEqual([action.text() for action in self.actions(widget)],
                         [prompt.label for prompt in QUICK_PROMPTS])
        self.assertEqual([action.toolTip() for action in self.actions(widget)],
                         [prompt.text for prompt in QUICK_PROMPTS], '悬停能看到全文')
        self.assertEqual([action.property('menuIconKind') for action in self.actions(widget)],
                         [prompt.icon for prompt in QUICK_PROMPTS], '各条指定自己的菜单图标')
        # 分组之间有分隔线：场景在前，附加要求其次，文档最后
        self.assertEqual([action.data() for action in self.actions(widget, SCENE)],
                         ['review', 'solve', 'resume', 'fix', 'analyze', 'plan', 'explain', 'notes'])
        self.assertEqual([action.data() for action in self.actions(widget, ADD_ON)],
                         ['verify', 'minimal', 'docs', 'risk'])
        self.assertEqual([action.data() for action in self.actions(widget, DOCUMENT)],
                         ['tighten', 'one-diagram', 'outline'])
        self.assertFalse(hasattr(widget, 'default_btn'), '旧的「示例提示」（会覆盖输入）已由菜单取代')

    def test_clicking_appends_after_what_is_already_typed_and_prompts_stack(self):
        widget = self.composer()
        widget.set_text('帮我看看登录偶发失败的问题')
        self.actions(widget)[0].trigger()  # 处理检视/评审意见
        self.assertEqual(widget.get_text(), '帮我看看登录偶发失败的问题\n\n' + by_key('review').text)
        self.actions(widget, ADD_ON)[1].trigger()  # 只做最小改动
        self.assertEqual(widget.get_text(),
                         '帮我看看登录偶发失败的问题\n\n' + by_key('review').text + '\n\n' + by_key('minimal').text)
        # 点「发送」时带着附加的提示词，而不是只发原来那句
        expected = widget.get_text()
        sent = []
        widget.execute_requested.connect(sent.append)
        widget._on_execute()
        self.assertEqual(sent, [expected])

    def test_same_prompt_is_not_appended_twice(self):
        widget = self.composer()
        review = by_key('review').text
        widget.append_prompt(review)
        once = widget.get_text()
        self.actions(widget)[0].trigger()
        self.assertEqual(widget.get_text(), once)

    def test_empty_input_and_trailing_newlines(self):
        widget = self.composer()
        widget.append_prompt(by_key('resume').text)
        self.assertEqual(widget.get_text(), by_key('resume').text, '输入框为空时直接写入')
        # 结尾换行不足或已有空行，都补成恰好一个空行
        for typed in ('继续', '继续\n', '继续\n\n'):
            with self.subTest(typed=typed):
                widget.set_text(typed)
                widget.append_prompt(by_key('verify').text)
                self.assertEqual(widget.get_text(), '继续\n\n' + by_key('verify').text)

    def test_a_page_can_replace_the_list_with_its_own_prompts(self):
        widget = self.composer()
        own = (QuickPrompt('example', '示例提问', '比较两个动画库的功能和接入方式。'),)
        widget.set_quick_prompts(own)
        listed = [action.data() for action in self.actions(widget)]
        self.assertEqual(listed, ['example'])
        self.assertFalse(any(action.isSeparator() or action.text() in (SCENE, ADD_ON, DOCUMENT)
                             for action in widget._prompt_menu.actions()), '只有一组时不显示分组标题')
        self.actions(widget)[0].trigger()
        self.assertEqual(widget.get_text(), '比较两个动画库的功能和接入方式。')
        self.assertIsInstance(widget._prompt_menu, QMenu)
        widget.set_quick_prompts()
        self.assertEqual([action.data() for action in self.actions(widget)],
                         [prompt.key for prompt in QUICK_PROMPTS], '缺省回到通用清单')

    def test_floating_window_stays_within_550px_and_the_button_is_as_wide_as_the_old_one(self):
        from PyQt6.QtWidgets import QScrollArea
        from ui.floating_ai_window import FloatingAIWindow
        window = FloatingAIWindow()
        window.resize(550, 460)
        window.show()
        QApplication.processEvents()
        try:
            area = window.findChild(QScrollArea)
            self.assertEqual(area.horizontalScrollBar().maximum(), 0, '悬浮窗在 550px 宽不应出现横向滚动')
            # 旧的「示例提示」是 4 个字的纯文字按钮：换成带下拉箭头的「提示词」后同宽，
            # 底部一行（以及整窗内容）的最小宽度不因这次改动变化
            old = QPushButton('示例提示', window.main_widget)
            old.setObjectName('quietAction')
            old.ensurePolished()
            self.assertEqual(window.prompt_btn.sizeHint().width(), old.sizeHint().width())
            old.setParent(None)
        finally:
            # 收尾卫生（offscreen 半透明顶层窗）：断言后显式 close+hide+del
            window.close()
            window.hide()
            del window


if __name__ == '__main__':
    unittest.main()
