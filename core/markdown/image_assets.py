"""粘贴 / 拖入的图片怎么落盘、怎么写进文档（对齐 Typora，逆向结论见
``docs/research/typora-markdown/research.md`` §6）。纯逻辑，零 Qt。

Typora 的做法（frame.js 静态分析）：

- 归档目录 = 文档所在目录下的 ``<文档名>.assets``（设置项 per-file-assert，默认值），规则里可写 ``${filename}``；
- 剪贴板位图命名 ``image-<年月日时分秒毫秒>.png``，本地文件保留原文件名，撞名加 ``-<毫秒>-<序号>``；
- 写进文档的是相对文档目录的路径（正斜杠），alt = 文件名去扩展名；
- 已经直接放在归档目录里的图片不重复拷贝。
"""
from datetime import datetime
from itertools import count
import os
from pathlib import Path
import re
import shutil
import time

#: Typora 的 IMG_REG：按扩展名认图片
IMAGE_SUFFIXES = ('.png', '.jpg', '.jpeg', '.jfif', '.svg', '.gif', '.bmp', '.webp', '.tiff')
#: 归档目录规则（Typora 默认「复制到 ./${filename}.assets」）；空串 = 与文档同目录
DEFAULT_FOLDER_RULE = './${filename}.assets'
#: 单个文件上限（Typora 同款 30 MB）
MAX_FILE_BYTES = 30 * 1024 * 1024
FILENAME_TOKEN = '${filename}'
_UNSAFE_CHARS = re.compile(r'[\\/:*?"<>|\x00-\x1f]')
_counter = count(1)


def is_image_path(path) -> bool:
    """按扩展名判断是不是图片（与 Typora 的 IMG_REG 同一张表）。"""
    return os.path.splitext(str(path))[1].lower() in IMAGE_SUFFIXES


def image_folder(document_path, rule: str = DEFAULT_FOLDER_RULE) -> Path:
    """图片归档目录：相对路径的规则落在文档所在目录下，绝对路径原样使用。"""
    document = Path(document_path)
    folder = (rule or '').replace(FILENAME_TOKEN, os.path.splitext(document.name)[0])
    if not folder.strip('./'):
        return document.parent
    target = Path(os.path.expanduser(folder))
    if not target.is_absolute():
        target = document.parent / target
    return Path(os.path.normpath(target))


def pasted_image_name(now: datetime | None = None, suffix: str = '.png') -> str:
    """剪贴板位图的文件名：``image-20261207153012123.png``（Typora 的 dateToNumberString，17 位）。"""
    now = now or datetime.now()
    return 'image-' + now.strftime('%Y%m%d%H%M%S') + '%03d' % (now.microsecond // 1000) + suffix


def unique_path(path) -> Path:
    """文件已存在时改名：``原名-<毫秒时间戳>-<序号>.扩展名``（Typora 的 uniqueFilePathOnNode 同款）。"""
    path = Path(path)
    if not path.exists():
        return path
    stamp = int(time.time() * 1000)
    while True:
        candidate = path.with_name(f'{path.stem}-{stamp}-{next(_counter)}{path.suffix}')
        if not candidate.exists():
            return candidate


def safe_name(name) -> str:
    """页面交来的文件名只留文件名部分，并换掉路径分隔符和 Windows 不接受的字符。"""
    name = _UNSAFE_CHARS.sub('_', os.path.basename(str(name or '').replace('\\', '/'))).strip(' .')
    return name or 'image'


def alt_text(path) -> str:
    """图片的 alt = 文件名去扩展名（Typora 的 generateAlt：再去掉开头的点）。"""
    return os.path.splitext(os.path.basename(str(path)))[0].lstrip('.')


def document_link(document_path, target) -> str:
    """写进文档的路径：目标在文档目录之下 → 相对路径；否则绝对路径。一律正斜杠，
    空格和括号写成百分号编码（仓库里相对路径的既有写法，如 ``本地%20文档.md``）。"""
    document, target = Path(document_path), Path(target)
    try:
        relative = os.path.relpath(target, document.parent)
        inside = not relative.startswith('..' + os.sep) and relative != '..' and not os.path.isabs(relative)
    except ValueError:  # 不同盘符
        inside = False
    return escape_link((relative if inside else os.path.abspath(target)).replace(os.sep, '/'))


def escape_link(link: str) -> str:
    """Markdown 链接目标里的空格和括号写成百分号编码。"""
    return link.replace(' ', '%20').replace('(', '%28').replace(')', '%29')


def markdown_image(alt: str, link: str) -> str:
    """``link`` 是已经能直接写进 Markdown 的路径或网址（本地文件用 document_link）。"""
    return f'![{alt}]({link})'


def markdown_link(text: str, link: str) -> str:
    return f'[{text}]({link})'


def store_bytes(folder, name, data: bytes) -> Path:
    """把图片字节写进归档目录（撞名改名），返回实际路径。"""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    target = unique_path(folder / safe_name(name))
    target.write_bytes(data)
    return target


def copy_into(folder, source) -> Path:
    """本地图片拷进归档目录并保留原文件名；它本来就在这个目录里则原样使用。"""
    source, folder = Path(source), Path(folder)
    if source.parent.resolve() == folder.resolve():
        return source
    folder.mkdir(parents=True, exist_ok=True)
    target = unique_path(folder / safe_name(source.name))
    shutil.copy2(source, target)
    return target
