"""Exercise the product Excel import against real workbooks, with no Excel or AI process."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from openpyxl import Workbook
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialog, QListView
from core.documents.excel_import import read_excel
from core.documents.markdown_tables import pipe_table
from core.project.product_settings import save_product_settings
from tests.test_work_products_files import dispose_product_widget, synchronous_document_scan
from ui.work_products.excel_page import ExcelImportPage
from ui.work_products.excel_table import ColumnFilter


def sample_book(path):
    book = Workbook()
    book.active.title = '空表'
    sheet = book.create_sheet('交付清单')
    sheet.append(['本周交付记录'])
    sheet.append(['编号', '区域', '品类', '进度', '说明', '内部字段', '复核'])
    sheet.append([7, '华东', '图文', .25, '第一版 | 第二版\n逐项核对', '不可见', True])
    sheet.append([8, '华东', '视频', .5, '已补字幕', '不可见', False])
    sheet.append([9, '华南', '图文', .35, '待确认', '不可见', None])
    sheet.append([10, '华东', '图文', .5, '隐藏记录', '不可见', True])
    sheet.append([11, '华东', '图文', 1, '已归档', '不可见', '=A7+1'])
    for row in range(3, 8):
        sheet[f'A{row}'].number_format = '0000'
        sheet[f'D{row}'].number_format = '0%'
    sheet.row_dimensions[6].hidden = True
    sheet.column_dimensions['F'].hidden = True
    book.create_sheet('隐藏数据').sheet_state = 'hidden'
    book.save(path)
    return path


class ExcelImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['excel-test'])

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.file = sample_book(self.root / '跟踪表.xlsx')
        self.original = self.file.read_bytes()
        self.page = ExcelImportPage()
        self.addCleanup(dispose_product_widget, self.page)
        self.page.set_project(str(self.root), '项目')
        self.enterContext(patch('ui.work_products.document_loader.run_cpu', side_effect=synchronous_document_scan))

    def load(self):
        self.page.open_file(str(self.file))
        self.assertEqual(self.page.sheet.currentText(), '交付清单')
        self.page.header.setValue(2)

    def test_table_is_the_only_source_for_preview_clipboard_and_non_overwriting_file(self):
        save_product_settings(self.root, output_dir='产品资料')
        self.load()
        page = self.page
        self.assertEqual(page.sheet.count(), 2)
        self.assertEqual(page.model.headers, ('编号', '区域', '品类', '进度', '说明', '复核'))
        self.assertEqual([r[0] for r in page.model.visible], [3, 4, 5, 7])
        self.assertEqual(page.model.visible[-1][1][-1], '=A7+1')
        def apply(dialog):
            dialog.search.setText('华东' if '区域' in dialog.windowTitle() else '图文')
            dialog.accept()
            return dialog.result()
        with patch.object(ColumnFilter, 'exec', apply):
            page.filter_column(1)
            page.filter_column(2)
        self.assertEqual([r[0] for r in page.model.visible], [3, 7])
        page.search.setText('第一版')
        page.tabs.setCurrentWidget(page.preview)
        expected = ('| 编号 | 区域 | 品类 | 进度 | 说明 | 复核 |\n'
                    '| --- | --- | --- | --- | --- | --- |\n'
                    '| 0007 | 华东 | 图文 | 25% | 第一版 \\| 第二版<br>逐项核对 | TRUE |\n')
        self.assertEqual(page.preview.toPlainText(), expected)
        page.copy_button.click()
        self.assertEqual(self.app.clipboard().text(), expected)
        self.assertFalse((self.root/'产品资料').exists())
        page.title.setText('本周/交付.md')
        page.import_button.click()
        first = self.root/'产品资料/本周-交付.md'
        self.assertEqual(Path(page.saved), first)
        self.assertEqual(first.read_bytes(), expected.encode())
        page.import_button.click()
        self.assertEqual(Path(page.saved), first.with_name('本周-交付-2.md'))
        self.assertEqual(self.file.read_bytes(), self.original)
        page.search.setText('没有此项')
        self.assertFalse(page.import_button.isEnabled())
        self.assertFalse(page.copy_button.isEnabled())
        self.assertEqual(page.preview.toPlainText(), '')
        page.reset_button.click()
        self.assertEqual(page.model.rowCount(), 4)
        self.assertNotIn('隐藏记录', page.model.markdown())
        self.assertNotIn('不可见', page.model.markdown())

    def test_filter_checkboxes_include_blanks_and_cancel_keeps_table(self):
        self.load()
        page = self.page
        dialog = ColumnFilter('复核', {'', 'TRUE', 'FALSE'}, None, page)
        self.addCleanup(dialog.close)
        values = dialog.values
        values.toggle_all(False)
        self.assertTrue(values.setData(values.index(0), Qt.CheckState.Checked.value, Qt.ItemDataRole.CheckStateRole))
        self.assertEqual(dialog.chosen(), {''})
        with patch.object(ColumnFilter, 'exec', return_value=QDialog.DialogCode.Rejected):
            page.filter_column(5)
        self.assertEqual(page.model.rowCount(), 4)
        page.model.filters[5] = dialog.chosen()
        page._filter()
        self.assertEqual(page.model.visible[0][0], 5)

    def test_switching_sheets_and_projects_clears_data_including_stale_reads(self):
        self.load()
        page = self.page
        page.search.setText('图文')
        page.sheet.setCurrentIndex(0)
        self.assertEqual(page.model.rowCount(), 0)
        self.assertFalse(page.copy_button.isEnabled())
        self.assertEqual(page.search.text(), '')
        page.sheet.setCurrentIndex(1)
        page.header.setValue(0)
        self.assertEqual(page.model.headers, ('A', 'B', 'C', 'D', 'E', 'G'))
        self.assertEqual(page.model.rowCount(), 6)
        todo = []
        with patch('ui.work_products.document_loader.run_cpu', side_effect=lambda *args: todo.append(args)):
            page.open_file(str(self.file))
            page.set_project(str(self.root/'other'), '其他')
            work, done, failed = todo[0]
            done(work())
            failed('stale error')
        self.assertEqual(page.sheet.count(), 0)
        self.assertEqual(page.model.markdown(), '')
        self.assertNotIn('stale error', page.prompt.text())

    def test_filter_clicking_label_and_space_toggle_the_same_checkbox(self):
        picker = ColumnFilter('区域', {'华东', '华南'}, None, self.page)
        view = picker.findChild(QListView)
        self.assertTrue(view.uniformItemSizes())
        picker.show()
        view.doItemsLayout()
        rect = view.visualRect(picker.values.index(0))
        QTest.mouseClick(view.viewport(), Qt.MouseButton.LeftButton, pos=rect.center())
        self.assertNotIn('华东', picker.chosen())
        QTest.keyClick(view, Qt.Key.Key_Space)
        self.assertIn('华东', picker.chosen())
        picker.reject()

    def test_filter_measures_multiline_values_after_search(self):
        picker = ColumnFilter('进展', {'A\nB\nC', '完成'}, None, self.page)
        self.addCleanup(picker.reject)
        view = picker.findChild(QListView)
        picker.show()
        for query in ('', 'B', ''):
            picker.search.setText(query)
            view.doItemsLayout()
            first = view.visualRect(picker.values.index(0))
            self.assertGreaterEqual(first.height(), view.sizeHintForRow(0))
            if not query:
                second = view.visualRect(picker.values.index(1))
                self.assertGreater(first.height(), second.height())
                self.assertLess(first.bottom(), second.top())
            self.assertIn('A\nB\nC', picker.chosen())

    def test_header_checks_keep_columns_in_place_and_are_separate_from_filter_clicks(self):
        self.load()
        page = self.page
        page.resize(1080, 570)
        page.show()
        table = page.table
        head = table.horizontalHeader()
        clicks = []
        head.sectionClicked.connect(clicks.append)
        with patch.object(ColumnFilter, 'exec', return_value=QDialog.DialogCode.Rejected) as run:
            QTest.mouseClick(head.viewport(), Qt.MouseButton.LeftButton, pos=head._indicator(1).center())
            self.assertNotIn(1, page.model.columns)
            self.assertEqual(table.check_all.checkState(), Qt.CheckState.PartiallyChecked)
            self.assertEqual(page.model.columnCount(), 6)
            self.assertEqual(page.model.index(0, 1).data(), '华东')
            self.assertNotIn('华东', page.model.markdown())
            run.assert_not_called()
            QTest.mouseClick(head.viewport(), Qt.MouseButton.LeftButton,
                             pos=QPoint(head.sectionViewportPosition(1)+50, head.height()//2))
            self.assertEqual(clicks, [1])
            run.assert_called_once()
            self.assertNotIn(1, page.model.columns)
            table.setCurrentIndex(page.model.index(0, 1))
            QTest.keyClick(table, Qt.Key.Key_Space)
            self.assertEqual(table.check_all.checkState(), Qt.CheckState.Checked)
            self.assertIn('华东', page.model.markdown())

    def test_corner_check_and_column_choice_survive_header_edits_and_reset_on_sheet_change(self):
        self.load()
        page = self.page
        page.table.setFixedWidth(460)
        page.show()
        table = page.table
        head = table.horizontalHeader()
        table.check_all.click()
        self.assertEqual(page.model.columns, set())
        self.assertFalse(page.import_button.isEnabled())
        self.assertFalse(page.copy_button.isEnabled())
        self.assertEqual(page.model.markdown(), '')
        self.assertIn('至少一列', page.message.text())
        head.resizeSection(1, 280)
        table.updateGeometries()
        table.horizontalScrollBar().setValue(table.horizontalScrollBar().maximum())
        self.assertLess(head.sectionViewportPosition(0), 0)
        QTest.mouseClick(head.viewport(), Qt.MouseButton.LeftButton, pos=head._indicator(5).center())
        self.assertEqual(page.model.columns, {5})
        self.assertTrue(page.copy_button.isEnabled())
        self.assertTrue(page.import_button.isEnabled())
        self.assertTrue(page.model.markdown().startswith('| 复核 |'))
        page.header.setValue(0)
        self.assertTrue(page.model.markdown().startswith('| G |'))
        self.assertEqual(page.model.columns, {5})
        table.check_all.click()
        self.assertEqual(page.model.columns, set(range(6)))
        table.check_all.click()
        page.sheet.setCurrentIndex(0)
        self.assertFalse(table.check_all.isEnabled())
        page.sheet.setCurrentIndex(1)
        self.assertEqual(page.model.columns, set(range(6)))

    def test_open_without_project_copy_only_and_failed_open_clears_results(self):
        self.page.set_project('', '')
        self.load()
        self.assertTrue(self.page.copy_button.isEnabled())
        self.assertFalse(self.page.import_button.isEnabled())
        bad = self.root/'broken.xlsx'
        bad.write_bytes(b'broken')
        self.page.open_file(str(bad))
        self.assertFalse(self.page.copy_button.isEnabled())
        self.assertIn('无法读取工作簿', self.page.prompt.text())

    def test_interactive_import_skips_neither_long_nor_wide_data(self):
        book = Workbook()
        sheet = book.active
        sheet.append(['列' + str(i) for i in range(34)])
        for i in range(510):
            sheet.append(['行' + str(i)] + [None]*32 + ['末尾' + str(i)])
        book.save(self.file)
        self.page.open_file(str(self.file))
        self.assertEqual(self.page.model.rowCount(), 510)
        self.page.search.setText('末尾509')
        self.assertIn('末尾509', self.page.model.markdown())
        self.assertEqual(self.page.model.columnCount(), 34)

    def test_sparse_sheet_and_cached_formula_use_excel_values(self):
        from zipfile import ZipFile
        book = Workbook()
        sheet = book.active
        sheet.append(['进度', '编号', '说明'])
        sheet.append(['=1/4', '0001', '待确认'])
        sheet['A2'].number_format = '0.0%'
        sheet['Z100000'].number_format = '0.00'
        original = self.root/'sparse.xlsx'
        book.save(original)
        # Inject a saved formula result just like Excel's calculation engine.
        with ZipFile(original) as src, ZipFile(self.file, 'w') as dst:
            for name in src.namelist():
                data = src.read(name)
                if name == 'xl/worksheets/sheet1.xml':
                    data = data.replace(b'<f>1/4</f><v></v>', b'<f>1/4</f><v>0.25</v>')
                dst.writestr(name, data)
        sheet = read_excel(self.file)[0]
        self.assertEqual(sheet.columns, ('A', 'B', 'C'))
        self.assertEqual(sheet.rows[1], (2, ('25.0%', '0001', '待确认')))
        self.assertEqual(len(sheet.rows), 2)

    def test_file_typed_values_and_escaping(self):
        from tests.test_markdown_twins import make_xlsx
        data = read_excel(make_xlsx(self.root/'types.xlsx'))[0]
        self.assertEqual(data.rows[1][1][2], '2026-12-08 09:30:00')
        self.assertEqual(data.rows[4][1][1], '25:05:00')
        self.assertEqual(pipe_table([['报告'], ['<b>一|二\r\n三']]),
                         '| 报告 |\n| --- |\n| &lt;b>一\\|二<br>三 |')
