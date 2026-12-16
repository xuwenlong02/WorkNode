"""Plain spreadsheet values and Markdown pipe tables shared by Office imports."""
import datetime
import re


_CELL_BREAK = re.compile(r'\r\n|[\r\n\v]|_x000B_')


def _cell(text):
    # Escape the original backslashes before adding the pipe escape.
    text = text.replace('\\', '\\\\').replace('|', '\\|').replace('<', '&lt;')
    return _CELL_BREAK.sub('<br>', text)


def pipe_table(rows):
    """Use the first row as the header and pad ragged rows to the widest row."""
    width = max(map(len, rows), default=0)
    if not width:
        return ''
    def line(row):
        cells = [_cell(value) for value in row]
        return '| ' + ' | '.join(cells + [''] * (width - len(cells))) + ' |'
    lines = [line(row) for row in rows]
    lines.insert(1, line(['---'] * width))
    return '\n'.join(lines)


def cell_text(value) -> str:
    """单元值写成读者在 Excel 里看到的平文本：日期不是序列号、布尔是 TRUE / FALSE、空是空串。"""
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'TRUE' if value else 'FALSE'
    if isinstance(value, datetime.datetime):
        return _date_text(value) + ('' if (value.hour, value.minute, value.second) == (0, 0, 0)
                                    else f' {value.hour:02d}:{value.minute:02d}:{value.second:02d}')
    if isinstance(value, datetime.date):
        return _date_text(value)
    if isinstance(value, datetime.time):
        return f'{value.hour:02d}:{value.minute:02d}:{value.second:02d}'
    if isinstance(value, datetime.timedelta):   # ``[h]:mm`` 这类时长格式
        seconds = abs(value.days * 86400 + value.seconds)
        hours, seconds = divmod(seconds, 3600)
        minutes, seconds = divmod(seconds, 60)
        return ('-' if value < datetime.timedelta(0) else '') + f'{hours:02d}:{minutes:02d}:{seconds:02d}'
    if isinstance(value, float) and value.is_integer() and abs(value) < 1e16:
        return str(int(value))   # Excel 里 3.0 显示的就是 3
    return str(value)


def _date_text(value) -> str:
    return f'{value.year:04d}-{value.month:02d}-{value.day:02d}'
