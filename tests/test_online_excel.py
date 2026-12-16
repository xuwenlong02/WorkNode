"""Online sources use the same filtered Markdown preview as local Excel files."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
from PyQt6.QtCore import QMimeData, QObject, Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication, QDialog
from core.documents.excel_import import MAX_WEB_BYTES, read_copied_cells
from tests.test_excel_import import sample_book
from tests.test_work_products_files import dispose_product_widget, synchronous_document_scan
from ui.work_products.excel_page import ExcelImportPage
from ui.work_products.excel_table import ColumnFilter
from ui.work_products.online_excel import OnlineExcelDialog, shared_url


class Download(QObject):
    """Qt download events, without a network or a real account."""
    receivedBytesChanged = pyqtSignal()
    isFinishedChanged = pyqtSignal()

    class DownloadState:
        DownloadCompleted = 2

    def __init__(self, data, name='排期.xlsx', mime='application/octet-stream'):
        super().__init__()
        self.data, self.name, self.mime = data, name, mime
        self.folder = None
        self.status = 0

    def suggestedFileName(self): return self.name
    def mimeType(self): return self.mime
    def isSavePageDownload(self): return False
    def totalBytes(self): return len(self.data)
    def receivedBytes(self): return len(self.data)
    def isFinished(self): return self.status != 0
    def state(self): return self.status
    def setDownloadDirectory(self, directory): self.folder = Path(directory)
    def setDownloadFileName(self, name): self.filename = name

    def cancel(self):
        self.status = 3
        self.isFinishedChanged.emit()

    def accept(self):
        (self.folder/self.filename).write_bytes(self.data)
        self.status = self.DownloadState.DownloadCompleted
        self.isFinishedChanged.emit()


class OnlineImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['online-excel-test'])

    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.enterContext(patch('ui.work_products.document_loader.run_cpu', synchronous_document_scan))
        self.page = ExcelImportPage()
        self.page.set_project(str(self.root), 'project')
        self.addCleanup(dispose_product_widget, self.page)

    def test_extracts_provider_links_without_losing_sheet_or_access_parameters(self):
        for message, expected in (
            ('【腾讯文档】交付计划\nhttps://docs.qq.com/sheet/Abcd?tab=BB08J2&from=copy',
             'https://docs.qq.com/sheet/Abcd?tab=BB08J2&from=copy'),
            ('[金山文档] 预算 https://www.kdocs.cn/l/A-B_d8?token=abc%2Fxyz#sheet=2。',
             'https://www.kdocs.cn/l/A-B_d8?token=abc%2Fxyz#sheet=2'),
        ):
            self.assertEqual(shared_url(message).toEncoded().data().decode(), expected)
        for invalid in ('file:///budget.xlsx', 'javascript:bad()', 'https://', 'https://user:pwd@docs.qq.com/a'):
            self.assertFalse(shared_url(invalid).isValid())

    def test_opening_a_link_twice_preserves_encoded_spaces_and_query(self):
        dialog = OnlineExcelDialog(self.page)
        url = 'https://example.org/工作%20计划.xlsx?key=abc%20xyz%2F123'
        dialog.link.setText(url)
        first = dialog._url()
        self.assertEqual(dialog._url(), first)
        self.assertEqual(first.query(), 'key=abc xyz%2F123')

    def test_download_uses_a_private_file_and_keeps_all_worksheets(self):
        data = sample_book(self.root/'local.xlsx').read_bytes()
        download = Download(data, '../排期.xlsx')
        def run(dialog):
            dialog._receive(download)
            return dialog.result()
        with patch.object(OnlineExcelDialog, 'exec', run):
            self.page.online_button.click()
        self.assertFalse(download.folder.exists())
        self.assertEqual(download.filename, 'workbook.xlsx')
        self.assertEqual(self.page.sheet.count(), 2)
        self.assertEqual(self.page.path, '')
        self.assertEqual(self.page.title.text(), '排期-交付清单')
        self.page.header.setValue(2)
        self.page.search.setText('已归档')
        self.page.import_button.click()
        self.assertEqual(Path(self.page.saved).read_bytes(), self.page.model.markdown().encode())
        self.assertNotIn('隐藏记录', self.page.model.markdown())

    def test_copy_range_preserves_numbers_blanks_quotes_and_multiline_cells(self):
        text = '编号\t城市\t说明\t进度\r\n004\t杭州\t"核对""材料""\n复查"\t25%\r\n005\t上海\t\t95%\r\n'
        self.app.clipboard().setText(text)
        def paste(dialog):
            self.assertIsNone(dialog.web)
            dialog.paste.click()
            return dialog.result()
        with patch.object(OnlineExcelDialog, 'exec', paste):
            self.page.open_online()
        self.assertEqual(self.page.model.visible[1][1], ('005', '上海', '', '95%'))
        self.page.search.setText('杭州')
        self.page.tabs.setCurrentIndex(1)
        self.page.copy_button.click()
        self.page.import_button.click()
        result = self.page.preview.toPlainText()
        self.assertIn('004 | 杭州 | 核对"材料"<br>复查 | 25%', result)
        self.assertNotIn('上海', result)
        self.assertEqual(self.app.clipboard().text(), result)
        self.assertEqual(Path(self.page.saved).read_bytes(), result.encode())
        self.assertEqual(read_copied_cells('城市\n上海\n杭州', '列')[0].columns, ('A',))

    def test_header_checks_on_copied_table_keep_row_filters_and_duplicate_names_independent(self):
        page = self.page
        self.app.clipboard().setText('编号\t区域\t负责人\t内部备注\t负责人\n'
                                     '001\t华东\t甲\t一稿\t李\n002\t华南\t乙\t二稿\t李\n003\t华东\t丙\t三稿\t王')
        def paste(dialog):
            dialog.paste.click()
            return dialog.result()
        with patch.object(OnlineExcelDialog, 'exec', paste):
            page.open_online()

        def filter_east(dialog):
            dialog.search.setText('华东')
            return QDialog.DialogCode.Accepted
        with patch.object(ColumnFilter, 'exec', filter_east):
            page.filter_column(1)
        page.tabs.setCurrentWidget(page.preview)
        page.table.check_all.click()
        page.model.toggle_column(4)
        page.model.toggle_column(0)
        self.assertEqual(page.model.columnCount(), 5)
        self.assertEqual(page.model.columns, {0, 4})
        self.assertIn('2 / 5', page.count.text())
        self.assertEqual(page.model.headerData(4, Qt.Orientation.Horizontal), '负责人')
        self.assertEqual(page.model.index(1, 4).data(), '王')
        self.assertEqual(page.preview.toPlainText(), '| 编号 | 负责人 |\n| --- | --- |\n| 001 | 李 |\n| 003 | 王 |\n')

        def filter_owner(dialog):
            self.assertEqual(dialog.values.items, ['李', '王'])
            dialog.search.setText('李')
            return QDialog.DialogCode.Accepted
        with patch.object(ColumnFilter, 'exec', filter_owner):
            page.filter_column(4)
        expected = '| 编号 | 负责人 |\n| --- | --- |\n| 001 | 李 |\n'
        page.copy_button.click()
        page.import_button.click()
        self.assertEqual(page.preview.toPlainText(), expected)
        self.assertEqual(self.app.clipboard().text(), expected)
        self.assertEqual(Path(page.saved).read_bytes(), expected.encode())
        page.reset_button.click()
        self.assertEqual(page.model.rowCount(), 3)
        self.assertEqual(page.model.columns, {0, 4})
        self.assertNotIn('内部备注', page.preview.toPlainText())

    def test_html_clipboard_preserves_empty_cells_entities_and_line_breaks(self):
        mime = QMimeData()
        mime.setHtml('<table><tr><th>编号</th><th>备注</th><th>负责人</th></tr>'
                     '<tr><td>001</td><td></td><td>甲 &amp; 乙<br>待确认</td></tr></table>')
        self.app.clipboard().setMimeData(mime)
        dialog = OnlineExcelDialog(self.page)
        dialog.paste.click()
        self.assertEqual(dialog.sheets[0].rows[1], (2, ('001', '', '甲 & 乙\n待确认')))

    def test_failed_or_cancelled_online_import_keeps_the_loaded_local_table(self):
        self.page.open_file(str(sample_book(self.root/'old.xlsx')))
        original = self.page.model.markdown()
        bad = Download(b'<html>sign in</html>')
        def run(dialog):
            dialog._receive(bad)
            self.assertTrue(dialog.open_button.isEnabled())
            self.assertFalse(bad.folder.exists())
            self.assertIn('无法读取', dialog.hint.text())
            self.app.clipboard().setText('【腾讯文档】分享\nhttps://docs.qq.com/sheet/ABCD')
            dialog.paste.click()
            self.assertEqual(dialog.sheets, ())
            return QDialog.DialogCode.Rejected
        with patch.object(OnlineExcelDialog, 'exec', run):
            self.page.open_online()
        self.assertEqual(self.page.model.markdown(), original)

    def test_unsupported_and_oversized_downloads_never_reach_disk(self):
        dialog = OnlineExcelDialog(self.page)
        bad = Download(b'not a sheet', 'readme.html', 'text/html')
        large = Download(b'large')
        large.totalBytes = lambda: MAX_WEB_BYTES + 1
        for request in (bad, large):
            dialog._receive(request)
            self.assertEqual(request.status, 3)
            self.assertIsNone(request.folder)
        self.assertIn('50 MB', dialog.hint.text())

    def test_cancel_cleans_pending_download_and_ignores_late_parse_results(self):
        dialog = OnlineExcelDialog(self.page)
        pending = Download(b'')
        pending.accept = lambda: None
        dialog._receive(pending)
        self.assertTrue(pending.folder.exists())
        dialog.reject()
        self.assertFalse(pending.folder.exists())
        self.assertEqual(pending.status, 3)
        jobs = []
        dialog = OnlineExcelDialog(self.page)
        source = Download(sample_book(self.root/'sample.xlsx').read_bytes())
        with patch('ui.work_products.document_loader.run_cpu', side_effect=lambda *args: jobs.append(args)):
            dialog._receive(source)
            dialog.reject()
            work, done, failed = jobs[0]
            done(work())
            failed('late error')
        self.assertEqual(dialog.sheets, ())
        self.assertFalse(source.folder.exists())
