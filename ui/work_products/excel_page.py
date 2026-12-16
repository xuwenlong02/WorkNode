"""Import only the visible worksheet rows into a project Markdown document."""
from pathlib import Path

from PyQt6.QtCore import QSignalBlocker, Qt, pyqtSignal
from ui.i18n import bind, tr
from ui.widgets.buttons import set_primary, primary_button
from ui.widgets.elided_label import ElidedLabel
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QApplication, QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QPlainTextEdit,
    QPushButton, QSpinBox, QStackedWidget, QTabWidget,
    QVBoxLayout, QWidget,
)
from core.documents.excel_import import EXCEL_EXTENSIONS, read_excel
from core.project.product_documents import create_markdown_document, product_output_dir
from .document_loader import ProductLoader
from .excel_table import ColumnFilter, ExcelTableModel, ExcelTableView
from .online_excel import OnlineExcelDialog


class ExcelImportPage(QWidget):
    imported = pyqtSignal(str)
    view_document = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.project_dir = ''
        self.path = ''
        self.source_name = ''
        self.online_dialog = None
        self.sheets = ()
        self.saved = ''
        self.loader = ProductLoader(self)
        self.loader.ready.connect(self._loaded)
        self.loader.failed.connect(self._failed)
        self.model = ExcelTableModel(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        layout.addWidget(self.stack)
        self.stack.addWidget(self._welcome())
        sheet_page = QWidget()
        self.stack.addWidget(sheet_page)
        content = QVBoxLayout(sheet_page)
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(8)
        self._build_tools(content)
        self._build_table(content)
        self._build_export(content)
        self.setAcceptDrops(True)
        self._clear()

    def _welcome(self):
        welcome = QWidget()
        box = QVBoxLayout(welcome)
        box.setSpacing(14)
        box.addStretch()
        self.prompt = QLabel()
        self.prompt.setTextFormat(Qt.TextFormat.PlainText)
        self.prompt.setWordWrap(True)
        self.prompt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        box.addWidget(self.prompt)
        self.browse = bind(primary_button(), '打开 Excel…')
        self.browse.setMinimumWidth(168)
        self.browse.clicked.connect(self.choose_file)
        buttons = QHBoxLayout()
        buttons.addStretch()
        buttons.addWidget(self.browse)
        self.online_button = self._online_button()
        self.online_button.setMinimumWidth(168)
        buttons.addWidget(self.online_button)
        buttons.addStretch()
        box.addLayout(buttons)
        hint = bind(QLabel(), '也可以将 .xlsx、.xlsm 或 .xls 文件拖到这里')
        hint.setObjectName('mutedText')
        box.addWidget(hint, 0, Qt.AlignmentFlag.AlignCenter)
        box.addStretch()
        return welcome

    def _online_button(self):
        button = bind(QPushButton(), '在线表格…')
        button.clicked.connect(self.open_online)
        return button

    def _build_tools(self, layout):
        files = QHBoxLayout()
        self.open_button = bind(QPushButton(), '打开 Excel…')
        self.open_button.clicked.connect(self.choose_file)
        files.addWidget(self.open_button)
        files.addWidget(self._online_button())
        self.filename = ElidedLabel()
        files.addWidget(self.filename, 1)
        files.addWidget(bind(QLabel(), '工作表'))
        self.sheet = ChoiceBox()
        self.sheet.setMinimumWidth(155)
        self.sheet.currentIndexChanged.connect(self._change_sheet)
        files.addWidget(self.sheet)
        files.addWidget(bind(QLabel(), '表头行'))
        self.header = QSpinBox()
        self.header.setMinimumWidth(80)
        self.header.setButtonSymbols(QSpinBox.ButtonSymbols.NoButtons)
        self.header.setKeyboardTracking(False)
        self.header.setSpecialValueText(tr('无表头'))
        self.header.setToolTip(tr('按 Excel 原始行号选择表头，设为 0 可保留全部数据行'))
        self.header.valueChanged.connect(self._reset_table)
        files.addWidget(self.header)
        layout.addLayout(files)

        bar = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        bind(self.search, '搜索所有列…', 'placeholderText')
        self.search.textChanged.connect(self._filter)
        bar.addWidget(self.search, 2)
        hint = bind(QLabel(), '勾选要保留的列，点击列名筛选行')
        hint.setObjectName('mutedText')
        hint.setWordWrap(True)
        bar.addWidget(hint, 2)
        self.reset_button = bind(QPushButton(), '清除筛选')
        self.reset_button.clicked.connect(self.reset_filters)
        bar.addWidget(self.reset_button)
        layout.addLayout(bar)

    def _build_table(self, layout):
        self.tabs = QTabWidget()
        self.table = ExcelTableView(self.model)
        self.table.horizontalHeader().sectionClicked.connect(self.filter_column)
        self.model.headerDataChanged.connect(self._update_result)
        self.tabs.addTab(self.table, tr('表格'))
        self.preview = QPlainTextEdit()
        self.preview.setReadOnly(True)
        self.preview.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        self.tabs.addTab(self.preview, tr('Markdown 预览'))
        self.tabs.currentChanged.connect(self._preview)
        self.body = QStackedWidget()
        self.body.addWidget(self.tabs)
        self.empty = QLabel()
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty.setTextFormat(Qt.TextFormat.PlainText)
        self.empty.setWordWrap(True)
        self.body.addWidget(self.empty)
        layout.addWidget(self.body, 1)

    def _build_export(self, layout):
        info = QHBoxLayout()
        self.count = QLabel()
        info.addWidget(self.count)
        self.message = QLabel()
        self.message.setObjectName('mutedText')
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        info.addWidget(self.message, 1)
        self.view_button = bind(QPushButton(), '查看文档')
        self.view_button.clicked.connect(lambda: self.view_document.emit(self.saved))
        info.addWidget(self.view_button)
        layout.addLayout(info)

        footer = QHBoxLayout()
        footer.addWidget(bind(QLabel(), '文件名'))
        self.title = QLineEdit()
        self.title.setMaxLength(120)
        self.title.textChanged.connect(self._buttons)
        footer.addWidget(self.title, 1)
        footer.addWidget(QLabel('.md'))
        self.copy_button = bind(QPushButton(), '复制 Markdown')
        self.copy_button.clicked.connect(self.copy_markdown)
        footer.addWidget(self.copy_button)
        self.import_button = bind(QPushButton(), '导入到工作产出')
        self.import_button.clicked.connect(self.import_markdown)
        footer.addWidget(self.import_button)
        layout.addLayout(footer)

    def set_project(self, project_dir, _name):
        if project_dir != self.project_dir:
            if self.online_dialog:
                self.online_dialog.reject()
            self.project_dir = project_dir
            self._clear()

    def _clear(self):
        self.loader.reset()
        self.path, self.source_name, self.sheets = '', '', ()
        self.filename.setToolTip('')
        self.filename.set_full_text('')
        self.stack.setCurrentIndex(0)
        with QSignalBlocker(self.sheet):
            self.sheet.clear()
        self.sheet.setEnabled(False)
        self._change_sheet(-1)
        self.prompt.setText(tr('打开本地 Excel 或导入腾讯文档、金山文档，筛选后复制或保存为 Markdown'))

    @staticmethod
    def _dropped_file(event):
        urls = event.mimeData().urls()
        if len(urls) == 1:
            path = urls[0].toLocalFile()
            if path.lower().endswith(EXCEL_EXTENSIONS):
                return path
        return ''

    def dragEnterEvent(self, event):
        if self._dropped_file(event):
            event.acceptProposedAction()

    def dropEvent(self, event):
        if path := self._dropped_file(event):
            self.open_file(path)
            event.acceptProposedAction()

    def choose_file(self):
        patterns = ' '.join('*' + ext for ext in EXCEL_EXTENSIONS)
        path, _ = QFileDialog.getOpenFileName(self, tr('打开 Excel'), self.path or self.project_dir,
                                              f'Excel ({patterns})')
        if path:
            self.open_file(path)

    def open_online(self):
        dialog = self.online_dialog = OnlineExcelDialog(self)
        try:
            if dialog.exec() == QDialog.DialogCode.Accepted:
                self._clear()
                self._show_sheets(dialog.sheets, dialog.source_name)
        finally:
            self.online_dialog = None
            dialog.deleteLater()

    def open_file(self, path):
        self._clear()
        self.prompt.setText(tr('正在读取工作簿…') + '  ' + Path(path).name)
        self.loader.start(lambda: read_excel(path), str(path))

    def _failed(self, error):
        self.prompt.setText(tr('无法读取工作簿，请检查格式或加密状态') + '\n' + error)

    def _loaded(self, sheets, path):
        self.path = path
        self._show_sheets(sheets, Path(path).name)

    def _show_sheets(self, sheets, name):
        self.source_name = name
        self.filename.set_full_text(name)
        self.filename.setToolTip(self.path or name)
        self.stack.setCurrentIndex(1)
        self.sheets = sheets
        self.sheet.setEnabled(bool(sheets))
        with QSignalBlocker(self.sheet):
            self.sheet.addItems([s.name for s in sheets])
            self.sheet.setCurrentIndex(next((i for i, s in enumerate(sheets) if s.rows), 0))
        self._change_sheet(self.sheet.currentIndex())

    def _change_sheet(self, index):
        sheet = self.sheets[index] if index >= 0 else None
        rows = sheet.rows if sheet else ()
        with QSignalBlocker(self.header):
            self.header.setMaximum(rows[-1][0] if rows else 0)
            self.header.setValue(rows[0][0] if len(rows) > 1 else 0)
        self.title.setText(f'{Path(self.source_name).stem}-{sheet.name}' if sheet else '')
        self.tabs.setCurrentIndex(0)
        self._reset_table()

    def _reset_table(self):
        index = self.sheet.currentIndex()
        sheet = self.sheets[index] if index >= 0 else None
        self.model.set_table(sheet, self.header.value())
        self.header.setEnabled(bool(sheet and sheet.rows))
        self.search.setEnabled(bool(self.model.rows))
        self.title.setEnabled(bool(self.model.rows))
        with QSignalBlocker(self.search):
            self.search.clear()
        self.preview.clear()
        self.body.setCurrentWidget(self.tabs if self.model.headers else self.empty)
        self.empty.setText(tr('此工作表没有可见数据'))
        self._update_result()

    def filter_column(self, column):
        values = {row[column] for _, row in self.model.rows}
        dialog = ColumnFilter(self.model.headers[column], values, self.model.filters.get(column), self)
        try:
            if dialog.exec() != QDialog.DialogCode.Accepted:
                return
            selected = dialog.chosen()
            if selected == values:
                self.model.filters.pop(column, None)
            else:
                self.model.filters[column] = selected
            self._filter()
        finally:
            dialog.deleteLater()

    def reset_filters(self):
        self.model.filters.clear()
        with QSignalBlocker(self.search):
            self.search.clear()
        self._filter()

    def _filter(self):
        self.model.apply(self.search.text())
        self._update_result()

    def _update_result(self):
        self.saved = ''
        self.view_button.hide()
        self.count.setText(tr('显示 {shown} / {total} 行 · 已选 {kept} / {cols} 列').format(
            shown=len(self.model.visible), total=len(self.model.rows),
            kept=len(self.model.columns), cols=self.model.columnCount()))
        self.reset_button.setEnabled(bool(self.model.filters or self.search.text()))
        self._buttons()
        if self.model.headers and not self.model.columns:
            self.message.setText(tr('请在表头勾选至少一列'))
        elif self.model.rows and not self.model.visible:
            self.message.setText(tr('没有匹配的行，请调整筛选条件'))
        elif not self.project_dir:
            self.message.setText(tr('选择项目后可导入，也可以直接复制'))
        else:
            self.message.setText(product_output_dir(self.project_dir))
        self._preview()

    def _buttons(self):
        available = bool(self.model.visible and self.model.columns)
        self.copy_button.setEnabled(available)
        enabled = bool(available and self.project_dir and self.title.text().strip())
        self.import_button.setEnabled(enabled)
        set_primary(self.import_button, enabled)

    def _preview(self):
        if self.tabs.currentWidget() is self.preview:
            self.preview.setPlainText(self.model.markdown())

    def copy_markdown(self):
        content = self.model.markdown()
        if content:
            QApplication.clipboard().setText(content)
            self.message.setText(tr('已复制 {n} 行 Markdown').format(n=self.model.rowCount()))

    def import_markdown(self):
        if not self.import_button.isEnabled():
            return
        title = self.title.text().strip()
        if title.lower().endswith('.md'):
            title = title[:-3]
        try:
            self.saved = create_markdown_document(product_output_dir(self.project_dir), title, self.model.markdown())
        except (OSError, ValueError) as error:
            self.message.setText(tr('导入失败') + ' · ' + str(error))
            return
        self.message.setText(tr('已导入 {n} 行').format(n=self.model.rowCount()) + ' · ' + self.saved)
        self.view_button.show()
        self.imported.emit(self.saved)
