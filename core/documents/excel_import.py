"""Worksheet snapshots for local files, web exports and copied ranges. No Qt or macros."""
import csv
from contextlib import closing
from dataclasses import dataclass
from io import StringIO
from pathlib import Path
import re
from zipfile import ZipFile

from .markdown_tables import cell_text

EXCEL_EXTENSIONS = ('.xlsx', '.xlsm', '.xls')


@dataclass(frozen=True)
class Sheet:
    name: str
    columns: tuple[str, ...]          # Original Excel letters, even after hidden columns.
    rows: tuple[tuple[int, tuple[str, ...]], ...]  # Original 1-based row numbers.

    def table(self, header):
        """Zero means that all rows are data. Allow a title or notes above the header."""
        labels = next((cells for number, cells in self.rows if number == header), ())
        names = tuple(value or letter for letter, value in zip(self.columns, labels))
        return names or self.columns, [row for row in self.rows if row[0] > header]


def _sheet(name, records, hidden):
    from openpyxl.utils import get_column_letter
    rows = []
    width = 0
    for number, values in records:
        cells = [v for i, v in enumerate(values) if i not in hidden]
        while cells and not cells[-1]:
            cells.pop()
        if cells:
            width = max(width, len(cells))
            rows.append((number, tuple(cells)))
    columns = []
    index = 0
    while len(columns) < width:
        if index not in hidden:
            columns.append(get_column_letter(index + 1))
        index += 1
    return Sheet(name, tuple(columns), tuple((n, cells + ('',) * (width-len(cells))) for n, cells in rows))


def _display(value, fmt):
    if type(value) in (float, int):
        if re.fullmatch(r'0(?:\.0+)?%', fmt):
            places = len(fmt.split('.')[1]) - 1 if '.' in fmt else 0
            return f'{value:.{places}%}'
        if re.fullmatch(r'0{2,}', fmt) and int(value) == value:
            return str(int(value)).zfill(len(fmt))
    return cell_text(value)


def _xml_rows(sheet, cached):
    # Ignore stale Excel dimensions: a format on the last row must not create
    # a million empty cells in every column of the normal-mode worksheet.
    cached.reset_dimensions()

    def display(cell):
        if cell.value is not None:
            return _display(cell.value, cell.number_format)
        if not hasattr(cell, 'coordinate'):  # an omitted cell in a sparse row
            return ''
        source = sheet[cell.coordinate]
        if source.data_type == 'f':
            return str(getattr(source.value, 'text', source.value))
        return ''

    for number, row in enumerate(cached.iter_rows(), 1):
        if row and not getattr(sheet.row_dimensions.get(number), 'hidden', False):
            yield number, map(display, row)


def _xlsx(path):
    from openpyxl import load_workbook
    # Editable-mode metadata exposes Excel's hidden rows/columns. Never save
    # either handle, and stream the second view to avoid a second object tree.
    with closing(load_workbook(path, keep_links=False)) as book, closing(
            load_workbook(path, read_only=True, data_only=True, keep_links=False)) as cache:
        for sheet in book.worksheets:
            if sheet.sheet_state != 'visible':
                continue
            hidden = set()
            for group in sheet.column_dimensions.values():
                if group.hidden:
                    group.reindex()
                    hidden.update(range(group.min - 1, group.max))
            yield _sheet(sheet.title, _xml_rows(sheet, cache[sheet.title]), hidden)


def _xls(path):
    import xlrd
    with xlrd.open_workbook(str(path), on_demand=True, formatting_info=True) as book:
        def text(cell):
            value = cell.value
            if cell.ctype == xlrd.XL_CELL_DATE:
                value = xlrd.xldate_as_datetime(value, book.datemode)
                if cell.value < 1:
                    value = value.time()
            elif cell.ctype == xlrd.XL_CELL_BOOLEAN:
                value = bool(value)
            elif cell.ctype == xlrd.XL_CELL_ERROR:
                value = xlrd.error_text_from_code.get(value, '#ERROR')
            fmt = book.format_map.get(book.xf_list[cell.xf_index].format_key) if cell.xf_index is not None else None
            return _display(value, fmt.format_str if fmt else '')

        for index in range(book.nsheets):
            sheet = book.sheet_by_index(index)
            if sheet.visibility:
                continue
            hidden = {i for i, info in sheet.colinfo_map.items() if info.hidden}
            records = ((i + 1, map(text, sheet.row(i))) for i in range(sheet.nrows)
                       if not getattr(sheet.rowinfo_map.get(i), 'hidden', False))
            yield _sheet(sheet.name, records, hidden)
            book.unload_sheet(index)


def read_excel(path):
    path = Path(path)
    if path.suffix.lower() not in EXCEL_EXTENSIONS:
        raise ValueError('Excel: .xlsx, .xlsm, .xls')
    return tuple((_xls if path.suffix.lower() == '.xls' else _xlsx)(path))


MAX_WEB_BYTES = 50 * 1024 * 1024


def read_web_export(path):
    """Read an untrusted browser download by its content, never by a remote filename."""
    path = Path(path)
    if path.stat().st_size > MAX_WEB_BYTES:
        raise ValueError('Workbook exceeds download limit')
    with path.open('rb') as stream:
        signature = stream.read(8)
    if signature == b'\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1':
        return tuple(_xls(path))
    with ZipFile(path) as archive:
        if 'xl/workbook.xml' not in archive.namelist() or sum(
                entry.file_size for entry in archive.infolist()) > 256 * 1024 * 1024:
            raise ValueError('Invalid or oversized Excel workbook')
    return tuple(_xlsx(path))


def _copied_rows(text, html):
    if '\t' not in text and '<table' in html.lower():
        # Some web editors copy only HTML, or flatten columns into a single text field.
        from bs4 import BeautifulSoup
        table = BeautifulSoup(html, 'html.parser').find('table')
        if table is not None and table.find(['th', 'td']):
            for br in table.find_all('br'):
                br.replace_with('\n')
            for row in table.find_all('tr'):
                yield [cell.get_text() for cell in row.find_all(['th', 'td'], recursive=False)]
            return
    yield from csv.reader(StringIO(text.removeprefix('\ufeff'), newline=''), dialect='excel-tab')


def read_copied_cells(text, name, html=''):
    """Prefer quoted TSV from the clipboard, with a fallback for HTML tables."""
    sheet = _sheet(name, enumerate(_copied_rows(text, html), 1), set())
    if not sheet.rows:
        raise ValueError('Empty range')
    return (sheet,)
