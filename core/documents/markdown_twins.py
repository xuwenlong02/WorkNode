"""非 Markdown 产物的「Markdown 孪生文件」：Word / PPT / Excel / PDF 首次转成同名 .md。

产物目录里从现在起只有 Markdown 文档会被自动维护；Word / PPT / Excel / PDF 原件不再改动，
但每一份旁边都要有一份同名（同主干名、``.md``）的 Markdown——内容相同，之后在它上面继续改。
这个模块只负责**第一次生成**：已有的孪生文件是人工或 AI 维护的成果，任何时候都不覆盖
（:func:`missing_twins` 先筛出缺的，写入时又要求「目标必须不存在」）。

转换只求内容一样：标题、列表层级、表格、备注都留下，字体 / 颜色 / 动画这类排版不追求；
Word 的图片原样搬到 ``<主干名>.assets/``，PPT 里的图片只留一行说明。一份文档转不了不影响
同目录的其它文档。纯逻辑：零 Qt、零网络、零模型调用，第三方库在用到时才导入。
"""
from dataclasses import dataclass
import datetime
import os
from pathlib import Path
import re

from .importing import read_import
from .working_copy import SaveConflict, atomic_write, read_revision

#: 需要 Markdown 孪生文件的文档后缀（旧版 Office 只收 Word 的 .doc）
TWIN_SUFFIXES = ('.docx', '.doc', '.pptx', '.xlsx', '.pdf')
#: 单份原文件的大小上限（与 :data:`core.documents.importing.MAX_FILE_BYTES` 同一个数）
MAX_SOURCE_BYTES = 30 * 1024 * 1024
#: Excel 每张工作表最多转换的行数 / 列数，超出的丢掉并在表后注明
MAX_SHEET_ROWS, MAX_SHEET_COLUMNS = 500, 30
#: Office 打开文档时放在旁边的锁文件（``~$报告.docx``）不是文档
LOCK_FILE_PREFIX = '~$'

EMPTY_BODY = '（原文件没有可提取的文字内容）'
SHEET_TRUNCATED = '> （表格过长，已截断，完整内容见原文件）'
PDF_PAGE_BLANK = '（本页没有可提取的文字）'
#: 末尾最多附几条转换提示
MAX_HINTS = 5


@dataclass(frozen=True)
class TwinsResult:
    """一次 :func:`create_twins` 的结果。``created`` 是这次写出的孪生文件；
    ``failed`` 是 (原文件, 原因)，原因直接可以拿给读者看。"""
    created: tuple[Path, ...]
    failed: tuple[tuple[Path, str], ...]


# ---------------------------------------------------------------- 找出缺孪生文件的文档


def is_twin_source(path) -> bool:
    """路径是否属于需要 Markdown 孪生文件的文档（按后缀，大小写不敏感）。"""
    return Path(path).suffix.lower() in TWIN_SUFFIXES


def twin_path(path) -> Path:
    """文档的孪生文件路径：同目录、同主干名、``.md``。"""
    return Path(path).with_suffix('.md')


def missing_twins(folder) -> list[Path]:
    """``folder`` 这一层里还没有孪生文件的文档，按文件名排序。

    只看这一层（子文件夹里的文档各管各的）；跳过链接和 Office 锁文件。孪生文件按文件名
    不分大小写找（``报告.MD`` 也算已有），换到区分大小写的文件系统上行为一致。
    目录不存在、为空或读不了都当作没有。
    """
    if not folder:
        return []
    try:
        with os.scandir(folder) as scan:
            entries = list(scan)
    except OSError:
        return []
    present = {entry.name.casefold() for entry in entries}
    missing = []
    for entry in entries:
        if (is_twin_source(entry.name) and not entry.name.startswith(LOCK_FILE_PREFIX)
                and not entry.is_symlink() and entry.is_file()
                and twin_path(entry.name).name.casefold() not in present):
            missing.append(Path(entry.path))
    return sorted(missing, key=lambda path: (path.name.casefold(), path.name))


# ---------------------------------------------------------------- 转换入口


def document_to_markdown(path) -> tuple[str, dict[str, bytes]]:
    """一份文档 → 孪生文件应有的全文：标题、来源说明、正文。

    返回 ``(markdown, assets)``：``markdown`` 就是要写进孪生文件的完整文本（Word 的图片链接
    已指向 ``<主干名>.assets/``）；``assets`` 是要落到那个目录里的图片（文件名 → 字节，
    目前只有 Word 会产出）。原文件只读不写。
    """
    path = Path(path)
    if not is_twin_source(path):
        raise ValueError('不支持转换的文档类型：' + path.name)
    if path.stat().st_size > MAX_SOURCE_BYTES:
        raise ValueError(f'超过 {MAX_SOURCE_BYTES // (1024 * 1024)} MB')
    body, assets = _CONVERTERS[path.suffix.lower()](path)
    return _header(path) + (body if body.strip() else EMPTY_BODY + '\n'), assets


def create_twins(folder) -> TwinsResult:
    """给 ``folder`` 里每一份缺孪生文件的文档生成孪生文件（不递归、不覆盖已有文件）。

    尽力而为：一份文档转不了只记进 ``failed``，同目录其它文档照常处理。只会在 ``folder``
    里面写文件——孪生文件和它的图片目录都放在文档旁边。
    """
    created, failed, owners = [], [], {}
    for source in missing_twins(folder):
        twin = twin_path(source)
        if twin in owners:
            failed.append((source, f'与「{owners[twin].name}」同名，共用 {twin.name}，未重复转换'))
            continue
        try:
            markdown, assets = document_to_markdown(source)
            _write_assets(twin, assets)
            _write_twin(twin, markdown)
        except SaveConflict:
            failed.append((source, f'孪生文件 {twin.name} 已存在，未覆盖'))
        except Exception as exc:  # 第三方库的异常五花八门，一份文档的问题不能拦住其它文档
            failed.append((source, _failure_reason(exc)))
        else:
            created.append(twin)
            owners[twin] = source
    return TwinsResult(tuple(created), tuple(failed))


def _header(path: Path) -> str:
    """每份孪生文件的开头：文件名作标题，下一行说明它与原文件的关系。"""
    return (f'# {path.stem}\n\n'
            f'> 本文由 `{path.name}` 转换而来，之后以本文件为准维护；原文件不再更新。\n\n')


def _failure_reason(exc: Exception) -> str:
    """给读者看的原因：``read_import`` 和本模块抛的 ValueError 本来就是中文说明，库异常只报类型。"""
    message = str(exc)
    return message if isinstance(exc, ValueError) and message else f'转换失败（{type(exc).__name__}）'


def _write_twin(twin: Path, markdown: str) -> None:
    """原子新建：目标必须不存在（``expected='missing'``），中途冒出来的孪生文件不会被盖掉。"""
    atomic_write(str(twin), markdown.replace('\r\n', '\n').encode('utf-8'), 'missing')


def _write_assets(twin: Path, assets: dict[str, bytes]) -> None:
    """把图片写到孪生文件旁边的 ``<主干名>.assets/``（先于孪生文件写出，链接落下去就是通的）。"""
    if not assets:
        return
    directory = twin.with_name(f'{twin.stem}.assets')
    directory.mkdir(exist_ok=True)
    for name, data in assets.items():
        if not name or Path(name).name != name:
            raise ValueError('图片文件名不合法，未写出：' + name)
        target = directory / name
        atomic_write(str(target), data, read_revision(target)[1])


# ---------------------------------------------------------------- Word


def _word_to_markdown(path: Path) -> tuple[str, dict[str, bytes]]:
    """Word 走现成的 mammoth + markdownify 导入链路（旧版 .doc 由它经 LibreOffice 转换）。"""
    document = read_import(path)
    stem = twin_path(path).stem
    markdown = _rebase_asset_links(_repair_table_rows(document.markdown), stem)
    hints = _reader_warnings(document.warnings)
    if hints:
        markdown = markdown.rstrip('\n') + '\n\n' + ''.join(f'> 转换提示：{hint}\n' for hint in hints)
    return markdown, dict(document.assets)


_ASSET_LINK = re.compile(r'\]\(assets/')
#: Markdown 链接地址里不能原样出现的字符：空白、括号会截断地址，% # ? 会被当成编码 / 片段 / 查询
_LINK_UNSAFE = re.compile(r'[\s()%#?]')


def _rebase_asset_links(markdown: str, stem: str) -> str:
    """``assets/<图片>`` → ``<主干名>.assets/<图片>``：图片目录跟着孪生文件的主干名走。"""
    safe = _LINK_UNSAFE.sub(lambda match: '%%%02X' % ord(match.group()), stem)
    return _ASSET_LINK.sub(lambda _: f']({safe}.assets/', markdown)


_TABLE_SEPARATOR_CELL = re.compile(r'^\s*:?-{2,}:?\s*$')


def _split_cells(line: str) -> list[str]:
    """管道表的一行 → 各格（去掉首尾的边界竖线，已转义的 ``\\|`` 不算分隔）。"""
    parts = re.split(r'(?<!\\)\|', line.strip())
    if parts and parts[0] == '':
        parts = parts[1:]
    if parts and parts[-1] == '':
        parts = parts[:-1]
    return parts


def _is_separator(line: str) -> bool:
    cells = _split_cells(line)
    return bool(cells) and all(_TABLE_SEPARATOR_CELL.match(cell) for cell in cells)


def _repair_table_rows(markdown: str) -> str:
    """markdownify 不转义单元里的竖线：``待验证 | 含竖线`` 会被拆成两格、整行错位。

    分隔行（``| --- | --- |``）是按真实列数生成的，拿它当准：格数多出来的行，把多出来的格
    并回最后一格（竖线转义）。格数正常的行一个字不动。
    """
    lines = markdown.split('\n')
    start = 0
    while start < len(lines):
        if not lines[start].lstrip().startswith('|'):
            start += 1
            continue
        end = start
        while end < len(lines) and lines[end].lstrip().startswith('|'):
            end += 1
        _repair_table(lines, start, end)
        start = end
    return '\n'.join(lines)


def _repair_table(lines: list[str], start: int, end: int) -> None:
    width = next((len(_split_cells(lines[index])) for index in range(start, end)
                  if _is_separator(lines[index])), None)
    if width is None:
        return
    for index in range(start, end):
        cells = _split_cells(lines[index])
        if len(cells) > width:
            lines[index] = '|' + '|'.join(cells[:width - 1] + ['\\|'.join(cells[width - 1:])]) + '|'


_STYLE_WARNING = re.compile(r'^Unrecognised \w+ style: ')


def _reader_warnings(warnings) -> list[str]:
    """挑出读者需要知道的转换提示。样式没认出只影响排版（内容还在），不提；图片读不出来、
    图片里的字没识别这类会丢内容的才写进孪生文件。"""
    hints = []
    for warning in warnings:
        if _STYLE_WARNING.match(warning) or warning in hints:
            continue
        hints.append(warning)
    return hints[:MAX_HINTS]


# ---------------------------------------------------------------- PowerPoint


def _pptx_to_markdown(path: Path) -> tuple[str, dict[str, bytes]]:
    from pptx import Presentation
    presentation = Presentation(path)
    sections = [_slide_section(number, slide) for number, slide in enumerate(presentation.slides, 1)]
    return '\n\n'.join(sections) + '\n', {}


def _slide_section(number: int, slide) -> str:
    """一页幻灯片 = 一个二级标题（页码 + 标题）+ 页面上的内容块 + 备注。"""
    title_shape = slide.shapes.title
    title = _plain(title_shape.text) if title_shape is not None else ''
    heading = f'## 第 {number} 页 · {title}' if title else f'## 第 {number} 页'
    blocks = [block for shape in slide.shapes if not _is_title(shape) for block in _shape_blocks(shape)]
    notes = _notes_block(slide)
    return '\n\n'.join([heading, *blocks, notes] if notes else [heading, *blocks])


def _is_title(shape) -> bool:
    """``slide.shapes.title`` 就是编号 0 的占位符：标题已经进了二级标题，不再当正文列一遍。"""
    return shape.is_placeholder and shape.placeholder_format.idx == 0


def _shape_blocks(shape) -> list[str]:
    """一个形状变成的内容块，按形状在幻灯片上的顺序；组合形状往下找里面的形状。"""
    from pptx.enum.shapes import MSO_SHAPE_TYPE
    try:
        kind = shape.shape_type
    except (NotImplementedError, ValueError):   # python-pptx 还认不出的形状
        kind = None
    if kind == MSO_SHAPE_TYPE.GROUP:
        return [block for child in shape.shapes for block in _shape_blocks(child)]
    if shape.has_table:
        return [_pipe_table([[_cell(cell.text) for cell in row.cells] for row in shape.table.rows])]
    if shape.has_text_frame:
        bullets = _bullets(shape.text_frame)
        return ['\n'.join(bullets)] if bullets else []
    label = _visual_label(shape, kind)
    return [f'> {label}「{shape.name}」未转换，见原文件'] if label else []


#: 没有文字的形状里装着什么（读者要知道这一页原来还有图，细节去原文件看）
_VISUAL_LABELS = {'PICTURE': '图片', 'GRAPHIC_FRAME': '图示', 'MEDIA': '媒体',
                  'EMBEDDED_OLE_OBJECT': '嵌入对象', 'LINKED_OLE_OBJECT': '嵌入对象'}


def _visual_label(shape, kind) -> str:
    if kind is None:
        return ''
    if getattr(shape, 'has_chart', False):
        return '图表'
    if hasattr(type(shape), 'image'):   # 图片占位符填了图也算图片
        return '图片'
    return _VISUAL_LABELS.get(kind.name, '')


#: 段落里的软换行（``<a:br>``）在 python-pptx 的文本里是 ``_x000B_`` 或 ``\v``
_SOFT_BREAK = re.compile(r'_x000B_|[\v\r\n]+')


def _plain(text: str) -> str:
    """软换行压成空格：一个标题 / 一条项目符号不能被拆成两行。"""
    return _SOFT_BREAK.sub(' ', text).strip()


def _bullets(text_frame) -> list[str]:
    """文本框的段落 = 项目符号列表，段落层级每深一级缩进两个空格（空段落不出行）。"""
    lines = []
    for paragraph in text_frame.paragraphs:
        text = _plain(paragraph.text)
        if text:
            lines.append('  ' * paragraph.level + '- ' + text)
    return lines


def _notes_block(slide) -> str:
    """演讲者备注 = 引用块，首行标「备注：」。"""
    if not slide.has_notes_slide:
        return ''
    lines = [line.strip() for line in slide.notes_slide.notes_text_frame.text.splitlines()]
    lines = [line for line in lines if line]
    if not lines:
        return ''
    return '> 备注：' + lines[0] + ''.join('\n> ' + line for line in lines[1:])


# ---------------------------------------------------------------- 表格（PowerPoint 与 Excel 共用）


def _pipe_table(rows: list[list[str]]) -> str:
    """已经转义好的单元 → 管道表：首行是表头，短行补齐到最宽。"""
    width = max(len(row) for row in rows)
    lines = ['| ' + ' | '.join(row + [''] * (width - len(row))) + ' |' for row in rows]
    lines.insert(1, '| ' + ' | '.join(['---'] * width) + ' |')
    return '\n'.join(lines)


_CELL_BREAK = re.compile(r'\r\n|[\r\n\v]|_x000B_')


def _cell(text: str) -> str:
    """表格单元：竖线转义、换行写成 ``<br>``，一行才不会被拆散 / 错位。"""
    return _CELL_BREAK.sub('<br>', text).replace('|', '\\|')


# ---------------------------------------------------------------- Excel


def _xlsx_to_markdown(path: Path) -> tuple[str, dict[str, bytes]]:
    from openpyxl import load_workbook
    # data_only：公式的单元格要它算好的值，不是公式本身
    workbook = load_workbook(path, read_only=True, data_only=True)
    try:
        sections = [section for section in map(_sheet_section, workbook.worksheets) if section]
    finally:
        workbook.close()
    return '\n\n'.join(sections) + '\n', {}


def _sheet_section(worksheet) -> str:
    """一张工作表 = 一个二级标题（工作表名）+ 管道表；空表不出现。"""
    rows, truncated = _sheet_rows(worksheet)
    if not rows:
        return ''
    section = f'## {worksheet.title}\n\n' + _pipe_table(rows)
    if truncated:
        section += '\n\n' + SHEET_TRUNCATED
    return section


def _sheet_rows(worksheet) -> tuple[list[list[str]], bool]:
    """工作表的表格行（全空行跳过）和「是否截断」。只读模式按行惰性产出，到上限就停。"""
    rows, truncated = [], False
    for row in worksheet.iter_rows(values_only=True):
        if len(row) > MAX_SHEET_COLUMNS and any(cell is not None for cell in row[MAX_SHEET_COLUMNS:]):
            truncated = True
        cells = [_cell(_cell_text(cell)) for cell in row[:MAX_SHEET_COLUMNS]]
        if not any(cells):
            continue
        if len(rows) == MAX_SHEET_ROWS:
            truncated = True
            break
        rows.append(cells)
    return rows, truncated


def _cell_text(value) -> str:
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


# ---------------------------------------------------------------- PDF


def _pdf_to_markdown(path: Path) -> tuple[str, dict[str, bytes]]:
    from pypdf import PdfReader
    from pypdf.errors import FileNotDecryptedError
    reader = PdfReader(path)
    try:
        pages = list(reader.pages)
    except FileNotDecryptedError as exc:
        raise ValueError('PDF 已加密，无法提取文字；请先在原文件里解除密码') from exc
    sections = [_page_section(number, page) for number, page in enumerate(pages, 1)]
    return '\n\n'.join(sections) + '\n', {}


def _page_section(number: int, page) -> str:
    """一页 = 一个二级标题（页码）+ 提取出的文字（围栏代码块，原样保留版面）。"""
    text = (page.extract_text() or '').strip()
    if not text:
        return f'## 第 {number} 页\n\n{PDF_PAGE_BLANK}'
    fence = _fence_for(text)
    return f'## 第 {number} 页\n\n{fence}text\n{text}\n{fence}'


def _fence_for(text: str) -> str:
    """围栏要比正文里最长的一串反引号还长，正文里的 ``` 才不会提前把围栏关掉。"""
    longest = max((len(match.group()) for match in re.finditer(r'`+', text)), default=0)
    return '`' * max(3, longest + 1)


_CONVERTERS = {'.docx': _word_to_markdown, '.doc': _word_to_markdown, '.pptx': _pptx_to_markdown,
               '.xlsx': _xlsx_to_markdown, '.pdf': _pdf_to_markdown}
