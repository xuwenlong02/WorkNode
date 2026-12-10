"""The review list on the right (range / content / status, click to jump), its wiring, and the overlay status."""
import logging
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PyQt6.QtCore import QObject, QPoint, Qt, pyqtSignal
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QMessageBox, QWidget

from core.documents.markdown_files import read_markdown_file
from core.documents.reviews import DocumentReviewStore
from core.md_plugins.task_list import status_label, status_mark
from core.md_plugins.task_status import STATUS_ALL, STATUS_AI_DONE, STATUS_DONE
from tests import test_work_products_vertical_reader as reader_fixture
from ui.markdown_review import PreviewReview, overlay_problem
from ui.work_products.doc_page import DocPageWidget
from ui.work_products.document_review import DocumentReviewController
from ui.work_products.review_workspace import ReviewCard, jump_location, range_title


class ReviewListTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        reader_fixture.VerticalReaderTests.setUpClass()
        cls.app = reader_fixture.VerticalReaderTests.app

    def setUp(self):
        fixture = reader_fixture.VerticalReaderTests()
        fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        self.panel, self.project = fixture.panel, fixture.project
        self.workspace = self.panel.review_workspace
        self.store = DocumentReviewStore(self.project)
        self.document = self.project / 'README.md'
        self.document.write_text('# 开发设计\n\n第一段正文。\n\n第二段正文。\n\n第三段正文。\n', encoding='utf-8')
        self.other = self.project / 'other.md'
        self.other.write_text('# 其他\n\n别处的正文。\n', encoding='utf-8')
        self.panel.btn_review.setChecked(True)
        self.page = self.panel._current_viewer()
        self.page._open_file(str(self.document))
        self.workspace.refresh()

    def add(self, start, end, body, document=None):
        document = document or self.document
        note = self.store.add(document, read_markdown_file(str(document)), start, end, body)
        self.workspace.refresh()
        return note

    def test_a_card_shows_range_content_and_status_together(self):
        note = self.add(3, 3, '这里需要补充时序说明')
        card = self.workspace.card(self.document, note['id'])
        self.assertIsInstance(card, ReviewCard)
        self.assertEqual(card.range_label.text(), '第 3 行')
        self.assertEqual(card.body.text(), '这里需要补充时序说明')
        self.assertIn('未解决', card.status.text())
        self.assertIn('原文：第一段正文', card.excerpt.text())
        self.assertEqual(card.conclusion.text(), '')
        self.assertEqual(self.workspace.count.text(), '未解决 1')

    def test_multi_line_range_conclusion_and_status_follow_the_store(self):
        note = self.add(1, 3, '多行范围的意见\n第二行说明')
        self.store.set_status(self.document, note['id'], STATUS_AI_DONE, conclusion='已按时序重写')
        self.workspace.refresh()
        card = self.workspace.card(self.document, note['id'])
        self.assertEqual(card.range_label.text(), '第 1–3 行')
        self.assertEqual(card.body.text(), '多行范围的意见\n第二行说明')
        self.assertEqual(card.conclusion.text(), '处理结论：已按时序重写')
        self.assertIn('AI完成', card.status.text())
        self.assertEqual(self.workspace.count.text(), 'AI完成 1')

    def test_changed_source_keeps_its_saved_lines_and_file_level_reviews_do_not_jump(self):
        note = self.add(3, 3, '这一行以后会被改掉')
        self.document.write_text('# 开发设计\n\n正文已经换掉了。\n', encoding='utf-8')
        slides = self.project / 'slides.pptx'
        slides.write_bytes(b'file for review')
        file_note = self.store.add_file(str(slides), '数据与说明不一致', '幻灯片 3')
        self.workspace.refresh()
        self.assertEqual(self.workspace.card(self.document, note['id']).range_label.text(),
                         '原文已变更 · 待复核（原第 3 行）')
        card = self.workspace.card(slides, file_note['id'])
        self.assertEqual(card.range_label.text(), 'slides.pptx · 文件评审 · 幻灯片 3')
        self.assertEqual(card.body.text(), '数据与说明不一致')
        listed = next(item for _document, item in self.workspace.notes() if item['id'] == note['id'])
        self.assertIsNone(listed['location'])
        self.assertEqual(jump_location(listed), (3, 3), '原文已变更：按保存时的行号尽力定位')
        self.assertIsNone(jump_location(file_note), '文件级评审没有行号，不跳转')
        self.assertIsNone(jump_location({'anchor': {'kind': 'file'}, 'location': None}))
        self.assertEqual(range_title({'anchor': {}, 'location': (4, 4)}), '第 4 行')
        self.assertEqual(range_title({'anchor': {}, 'location': (4, 7)}, 'b.md · '), 'b.md · 第 4–7 行')

    def test_current_document_comes_first_and_other_files_are_labelled(self):
        late = self.add(3, 3, '当前文档靠后的意见')
        early = self.add(1, 1, '当前文档靠前的意见')
        elsewhere = self.add(3, 3, '另一份文档里的意见', document=self.other)
        self.assertEqual([(Path(document).name, note['id']) for document, note in self.workspace.notes()],
                         [('README.md', early['id']), ('README.md', late['id']), ('other.md', elsewhere['id'])])
        self.assertEqual(self.workspace.card(self.other, elsewhere['id']).range_label.text(), 'other.md · 第 3 行')
        self.assertEqual(self.workspace.card(self.document, early['id']).range_label.text(), '第 1 行')

    def test_clicking_a_card_asks_the_document_to_jump(self):
        note = self.add(3, 3, '点我跳转')
        card = self.workspace.card(self.document, note['id'])
        seen = []
        self.workspace.jump_requested.connect(lambda document, note: seen.append((Path(document).name, note['id'])))
        QTest.mouseClick(card.body, Qt.MouseButton.LeftButton, pos=QPoint(4, 4))
        QTest.mouseClick(card.range_label, Qt.MouseButton.LeftButton, pos=QPoint(4, 4))
        self.assertEqual(seen, [('README.md', note['id'])] * 2)

    def test_hub_jumps_in_the_open_document_and_opens_other_markdown_files_first(self):
        note = self.add(3, 3, '当前文档')
        elsewhere = self.add(3, 3, '另一份文档', document=self.other)
        with patch.object(self.page.review, 'locate') as locate:
            self.panel._jump_to_review(str(self.document), note)
            locate.assert_called_once_with(note)
            locate.reset_mock()
            with patch.object(self.page, '_open_file') as opener:
                self.panel._jump_to_review(str(self.other), elsewhere)
                opener.assert_called_once_with(str(self.other))
                locate.assert_called_once_with(elsewhere)
            locate.reset_mock()
            # doc / pdf / ppt / excel：不为跳转打开文件
            office = self.project / 'report.docx'
            office.write_bytes(b'office')
            with patch.object(self.page, '_open_file') as opener:
                self.panel._jump_to_review(str(office), {'anchor': {'kind': 'file', 'label': '第 2 页'}})
                opener.assert_not_called()
                locate.assert_not_called()

    def test_hub_jump_returns_to_the_document_tab(self):
        note = self.add(3, 3, '回到文档标签')
        page = self.panel._current_viewer()
        self.assertIsInstance(page, DocPageWidget)
        page.tabs.addTab(QWidget(), 'AI 输出')
        page.tabs.setCurrentIndex(page.tabs.count() - 1)
        with patch.object(page.review, 'locate'):
            self.panel._jump_to_review(str(self.document), note)
        self.assertIs(page.tabs.currentWidget(), page.preview)

    def test_status_menu_on_the_card_updates_the_store_and_the_open_page(self):
        note = self.add(3, 3, '改状态')
        actions = self.workspace.card(self.document, note['id']).status.menu().actions()
        labels = [action.text() for action in actions if action.isCheckable()]
        self.assertEqual(labels, [status_mark(value) + ' ' + status_label(value) for value in STATUS_ALL])
        actions[2].trigger()
        self.assertEqual(self.store.load(self.document).comments[0]['status'], STATUS_ALL[2])
        self.assertEqual(self.page.review.comments[0]['status'], STATUS_ALL[2])
        self.assertIn(status_label(STATUS_ALL[2]), self.workspace.card(self.document, note['id']).status.text())

    def test_status_button_has_no_leading_space_for_the_default_status(self):
        note = self.add(3, 3, '默认状态')
        status = self.workspace.card(self.document, note['id']).status.text()
        self.assertTrue(status.startswith('未解决'), repr(status))

    def test_hub_shows_why_review_clicks_do_nothing(self):
        # 各文档页自带的评审条在 hub 里是藏着的：评审模式开着却点不了正文时，
        # 原因要出现在用户看得到的地方——右侧评审列表上方
        workspace = self.panel.review_workspace
        self.assertEqual(workspace.problem.text(), '')
        self.assertFalse(workspace.problem.isVisibleTo(workspace))
        tab = QWidget()
        self.page.tabs.addTab(tab, '📎 文件')
        self.page.tabs.setCurrentWidget(tab)
        self.assertIn('现在停在「📎 文件」页', workspace.problem.text())
        self.assertTrue(workspace.problem.isVisibleTo(workspace))
        self.page.tabs.setCurrentWidget(self.page.preview)
        self.assertEqual(workspace.problem.text(), '')
        view = self.page.review.view
        view._has_page, view.status = True, {'stage': 'error', 'error': 'boom'}
        view.status_changed.emit()
        self.assertIn('评审模式还没有在文档上生效：评审脚本出错：boom', workspace.problem.text())
        view.status = {'stage': 'ok', 'mapped': 3}
        view.status_changed.emit()
        self.assertEqual(workspace.problem.text(), '')
        view.status = {'stage': 'ok', 'mapped': 0}
        view.status_changed.emit()
        self.assertIn('评审模式还没有在文档上生效：这份文档没有能定位到源码的段落', workspace.problem.text())
        self.panel.btn_review.setChecked(False)   # 退出评审：不再提示
        self.assertEqual(workspace.problem.text(), '')

    def test_delete_on_the_card_removes_the_review_and_shows_the_empty_hint(self):
        note = self.add(3, 3, '待删除')
        with patch('ui.work_products.review_workspace.QMessageBox.question',
                   return_value=QMessageBox.StandardButton.No):
            self.workspace.card(self.document, note['id']).delete_requested.emit()
        self.assertEqual(len(self.store.load(self.document).comments), 1)
        with patch('ui.work_products.review_workspace.QMessageBox.question',
                   return_value=QMessageBox.StandardButton.Yes):
            self.workspace.card(self.document, note['id']).delete_requested.emit()
        self.assertEqual(self.store.load(self.document).comments, ())
        self.assertEqual(self.workspace.notes(), [])
        self.assertIn('还没有评审意见', self.workspace.list_layout.itemAt(0).widget().text())
        self.assertEqual(self.workspace.count.text(), '暂无评审')


class OverlayStatusTests(unittest.TestCase):
    """评审覆盖层把自己的状态回传给宿主：没在页面上生效时说出原因，并重试到生效为止。"""

    SOURCE = '# 标题\n\n正文\n'

    @classmethod
    def setUpClass(cls):
        reader_fixture.VerticalReaderTests.setUpClass()

    def setUp(self):
        # 这些用例全是「没生效」路径：不往仓库的 .worknode/logs/review-overlay.log 里写
        quiet = logging.getLogger('worknode.review-overlay.test')
        if not quiet.handlers:
            quiet.addHandler(logging.NullHandler())
        quiet.propagate = False
        mock = patch('ui.markdown_review._logger', return_value=quiet)
        mock.start()
        self.addCleanup(mock.stop)

    def preview(self):
        class Page(QObject):
            def __init__(self):
                super().__init__()
                self.scripts = []

            def runJavaScript(self, script, callback=None):
                self.scripts.append((script, callback))

        class Web(QObject):
            loadFinished = pyqtSignal(bool)

            def __init__(self):
                super().__init__()
                self.page_object = Page()

            def page(self):
                return self.page_object

        class Preview(QObject):
            page_ready = pyqtSignal()

        preview = Preview()
        preview.web = Web()
        preview._page_initialized, preview._page_ready, preview._edit_sources = True, True, []
        return preview, preview.web.page_object

    def test_status_becomes_a_reason_in_words(self):
        for status, reason in ((None, None), ('x', '文档页面没有响应'),
                               ({'stage': 'not-ready'}, '文档页面还在加载'),
                               ({'stage': 'no-container'}, '当前显示的不是文档页面'),
                               ({'stage': 'no-result'}, '文档页面没有响应'),
                               ({'stage': 'stale-page'}, '文档刚重新渲染，正在重新应用'),
                               ({'stage': 'error', 'error': 'boom'}, '评审脚本出错：boom'),
                               ({'stage': 'ok', 'mapped': 0}, '这份文档没有能定位到源码的段落'),
                               ({'stage': 'ok', 'mapped': 4}, None)):
            with self.subTest(status=status):
                self.assertEqual(overlay_problem(status), reason)

    def test_only_the_latest_sync_counts(self):
        _preview, page = self.preview()
        review = PreviewReview(_preview)
        review.set_document('a.md', self.SOURCE, [])
        review.set_enabled(True)
        self.assertEqual(len(page.scripts), 2)
        page.scripts[0][1]({'stage': 'disabled'})   # 上一轮（评审还关着）的回执迟到了
        self.assertIsNone(review.status)
        page.scripts[1][1]({'stage': 'ok', 'mapped': 2})
        self.assertEqual(review.status, {'stage': 'ok', 'mapped': 2})
        self.assertIsNone(review.problem)

    def test_a_page_that_is_not_ready_is_retried_until_it_is(self):
        _preview, page = self.preview()
        review = PreviewReview(_preview)
        seen = []
        review.status_changed.connect(lambda: seen.append(review.status))
        review.set_document('a.md', self.SOURCE, [])
        review.set_enabled(True)
        page.scripts[-1][1]({'stage': 'stale-page'})
        # 页面加载 / 换页中的瞬时状态每次换文档都会经过：宽限期内不算问题（界面上不该闪警告），重试照常进行
        self.assertIsNone(review.problem)
        self.assertTrue(review._retry_timer.isActive())
        self.assertTrue(review._notice_timer.isActive())
        page.scripts.clear()
        QTest.qWait(320)   # 第一次重试在 200 毫秒后
        self.assertEqual(len(page.scripts), 1)
        page.scripts[-1][1]({'stage': 'ok', 'mapped': 3})
        self.assertIsNone(review.problem)
        self.assertFalse(review._retry_timer.isActive())
        self.assertFalse(review._notice_timer.isActive())
        self.assertEqual(seen, [{'stage': 'stale-page'}, {'stage': 'ok', 'mapped': 3}])   # 宽限期内没补发信号

    def test_a_page_that_stays_unready_is_reported_after_the_grace_period(self):
        _preview, page = self.preview()
        review = PreviewReview(_preview)
        notices = []
        review.status_changed.connect(lambda: notices.append(review.problem))
        review.set_document('a.md', self.SOURCE, [])
        review.set_enabled(True)
        page.scripts[-1][1]({'stage': 'not-ready'})
        self.assertIsNone(review.problem, '刚换文档时不提示')
        QTest.qWait(2300)   # 瞬时状态的宽限期（TRANSIENT_NOTICE_MS）过后
        self.assertEqual(review.problem, '文档页面还在加载')
        self.assertIn('文档页面还在加载', notices)
        page.scripts[-1][1]({'stage': 'ok', 'mapped': 3})
        self.assertIsNone(review.problem)
        # 脚本出错、没有可定位的段落不是瞬时状态：立刻提示
        page.scripts[-1][1]({'stage': 'no-container'})
        self.assertEqual(review.problem, '当前显示的不是文档页面')
        self.assertTrue(review._retry_timer.isActive(), '非瞬时的原因照样重试')
        self.assertFalse(review._notice_timer.isActive())

    def test_script_errors_are_reported_not_swallowed(self):
        _preview, page = self.preview()
        review = PreviewReview(_preview)
        review.set_document('a.md', self.SOURCE, [])
        review.set_enabled(True)
        page.scripts[-1][1]({'stage': 'error', 'error': 'mapBlocks: x is not a function'})
        self.assertEqual(review.problem, '评审脚本出错：mapBlocks: x is not a function')
        page.scripts[-1][1]({'stage': 'ok', 'mapped': 0})
        self.assertEqual(review.problem, '这份文档没有能定位到源码的段落')

    def test_the_page_is_asked_whether_it_is_usable(self):
        # 宿主还认为页面没就绪（外部图片迟迟不回、loadFinished 丢失）时不再干等：
        # 脚本照样发出去，页面没准备好自己回答 not-ready
        _preview, page = self.preview()
        review = PreviewReview(_preview)
        _preview._page_ready = False
        review.set_document('a.md', self.SOURCE, [])
        self.assertEqual(len(page.scripts), 1)
        script = page.scripts[0][0]
        self.assertIn('typeof wbAppendTarget!=="function")return {stage:"not-ready"}', script)
        self.assertIn('window.wbReview.setState(', script)
        self.assertIn('"enabled": false', script)
        _preview._page_initialized = False   # 还没装过文档：没什么可同步
        page.scripts.clear()
        review.push()
        self.assertEqual(page.scripts, [])
        self.assertEqual(review.status, {'stage': 'not-ready'})
        # 新文档的渲染还排着队（预览藏着没轮到）：页面上是别的内容，不去问它
        _preview._page_initialized = True
        _preview._render_scheduler = SimpleNamespace(pending=True)
        review.push()
        self.assertEqual(page.scripts, [])
        self.assertEqual(review.status, {'stage': 'not-ready'})
        _preview._render_scheduler.pending = False
        review.push()
        self.assertEqual(len(page.scripts), 1)

    def test_page_ready_signal_syncs_the_overlay(self):
        preview, page = self.preview()
        review = PreviewReview(preview)
        review.set_document('a.md', self.SOURCE, [])
        review.set_enabled(True)
        page.scripts.clear()
        preview.page_ready.emit()
        self.assertEqual(len(page.scripts), 1)
        self.assertIn('"enabled": true', page.scripts[0][0])


class ControllerProblemTests(unittest.TestCase):
    """DocumentReviewController.problem：评审模式开着却没法点正文时的一句话原因。"""

    @classmethod
    def setUpClass(cls):
        reader_fixture.VerticalReaderTests.setUpClass()

    def setUp(self):
        quiet = logging.getLogger('worknode.review-overlay.test')
        if not quiet.handlers:
            quiet.addHandler(logging.NullHandler())
        quiet.propagate = False
        mock = patch('ui.markdown_review._logger', return_value=quiet)
        mock.start()
        self.addCleanup(mock.stop)

    def test_it_names_the_tab_to_review_on_and_the_overlay_failure(self):
        from PyQt6.QtWidgets import QTabWidget

        class Page(QObject):
            def __init__(self):
                super().__init__()
                self.preview = QWidget()
                self.tabs = QTabWidget()
                self.tabs.addTab(self.preview, '📄 文档')

            def _sync_ai_action(self):
                pass

        page = Page()
        review = DocumentReviewController(page)
        review.load('project', 'a.md', '# 标题\n\n正文\n')
        self.assertIsNone(review.problem)
        review.mode.setChecked(True)
        self.assertIsNone(review.problem)
        self.assertNotIn('⚠', review.count.text())
        file_tab = QWidget()
        page.tabs.addTab(file_tab, '📎 文件')
        page.tabs.setCurrentWidget(file_tab)
        self.assertEqual(review.problem, '评审要点「📄 文档」页里的正文；现在停在「📎 文件」页')
        self.assertTrue(review.count.text().startswith('⚠ 评审要点「📄 文档」页'))
        page.tabs.setCurrentWidget(page.preview)
        self.assertIsNone(review.problem)
        review.view._has_page, review.view.status = True, {'stage': 'error', 'error': 'boom'}
        changes = []
        review.status_changed.connect(lambda: changes.append(review.problem))
        review.view.status_changed.emit()
        self.assertEqual(review.problem, '评审模式还没有在文档上生效：评审脚本出错：boom')
        self.assertTrue(review.count.text().startswith('⚠ 评审模式还没有在文档上生效：评审脚本出错：boom'))
        self.assertEqual(changes, ['评审模式还没有在文档上生效：评审脚本出错：boom'])
        review.mode.setChecked(False)
        self.assertIsNone(review.problem)
        self.assertNotIn('⚠', review.count.text())


class LocateTests(unittest.TestCase):
    """PreviewReview.locate: the page's review overlay scrolls to a line range."""

    def preview(self):
        scripts = []
        def run(script, callback=None):
            scripts.append(script)
            if callback is not None:
                callback(None)
        class Page(QObject):
            def runJavaScript(self, script, callback=None):
                run(script, callback)

        class Web(QObject):
            loadFinished = pyqtSignal(bool)

            def page(self):
                return self.page_object

        class Preview(QObject):   # PreviewReview 把预览控件作为 Qt 父对象
            pass

        preview = Preview()
        preview.web = Web()
        preview.web.page_object = Page()
        preview._page_initialized, preview._page_ready, preview._edit_sources = True, True, []
        return preview, scripts

    def test_a_ready_page_jumps_immediately(self):
        preview, scripts = self.preview()
        PreviewReview(preview).locate((12, 14))
        self.assertTrue(scripts[-1].endswith('wbReview.locate([12, 14])'))

    def test_a_loading_page_jumps_after_its_review_state_is_synced(self):
        preview, scripts = self.preview()
        review = PreviewReview(preview)
        review.set_document('a.md', '# 标题\n\n正文\n', [])
        review.set_enabled(True)
        scripts.clear()
        preview._page_ready = False
        review.locate((3, 3))
        self.assertEqual(scripts, [])
        preview._page_ready = True
        review.push()
        self.assertIn('window.wbReview.setState(', scripts[-2])
        self.assertTrue(scripts[-1].endswith('wbReview.locate([3, 3])'))
        review.push()
        self.assertEqual(sum('wbReview.locate(' in script for script in scripts), 1, '跳转只执行一次')


if __name__ == '__main__':
    unittest.main()
