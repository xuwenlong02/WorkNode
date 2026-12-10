"""预览里的图片粘贴 / 拖入（宿主侧）。

页面（``ui/markdown_assets/image_paste.js``）只判断「这是一次图片粘贴」并记下插入点；文件怎么存、
路径怎么写都在这里：读系统剪贴板（粘贴）或页面交来的文件内容（拖入），按 Typora 的规则落盘
（``core/markdown/image_assets.py``），再把 ``![alt](路径)`` 交回页面插到插入点。
设计与 Typora 的对应关系见 ``docs/research/typora-markdown/research.md`` §6。
"""
import base64
import html as _html
import json
import logging
import os
import re
from datetime import datetime
from urllib.parse import urlsplit

from PyQt6.QtCore import QObject, QUrl, pyqtSlot
from PyQt6.QtGui import QImage

from core.markdown import image_assets

_DATA_URL = re.compile(r'^data:image/[a-z0-9.+-]+;base64,', re.I)
_ANY_DATA_URL = re.compile(r'^data:[^;,]*;base64,', re.I)
_IMG_TAG = re.compile(r'<img\b[^>]*>', re.I | re.S)


def _attr(tag: str, name: str) -> str:
    match = re.search(r'\b' + name + r'\s*=\s*(?:"([^"]*)"|\'([^\']*)\'|([^\s>]+))', tag, re.I)
    return (next(group for group in match.groups() if group is not None) if match else '').strip()


def _tag(src: str, alt: str) -> str:
    return '<img src="%s" alt="%s" draggable="false">' % (_html.escape(src, quote=True), _html.escape(alt, quote=True))


def _html_text(source: str) -> str:
    """HTML 里肉眼可见的文字（去掉注释和标签）。只有图、没有别的文字的 HTML 才按图片处理。"""
    source = re.sub(r'<!--.*?-->', '', source, flags=re.S)
    return _html.unescape(re.sub(r'<[^>]*>', '', source)).strip()


def _decode(data_url: str) -> bytes:
    """data URL → 字节；内容不是合法的 base64 就抛错（宁可提示，也不落一个坏文件）。"""
    match = _ANY_DATA_URL.match(data_url)
    if not match:
        raise ValueError('图片数据读不出来')
    return base64.b64decode(data_url[match.end():], validate=True)


def image_item(path, document_path) -> dict:
    """已落盘的图片 → 页面要插入的一条（Markdown 源码 + 就地显示用的 HTML，两者路径同源）。"""
    src = image_assets.document_link(document_path, path)
    alt = image_assets.alt_text(path)
    return {'md': image_assets.markdown_image(alt, src), 'html': _tag(src, alt)}


def remote_item(src: str, alt: str = '') -> dict:
    """网络图片：地址原样引用，不下载（Typora 默认）。alt 没给就取地址里的文件名去扩展名。"""
    if not alt:
        alt = os.path.splitext(os.path.basename(urlsplit(src).path))[0]
    return {'md': f'![{alt}]({src})', 'html': _tag(src, alt)}


def link_item(path, document_path) -> dict:
    """不是图片的本地文件：插成指向它的链接（Typora 的 insertFileLink）。"""
    name = os.path.basename(str(path))
    src = image_assets.document_link(document_path, path)
    return {'md': image_assets.markdown_link(name, src),
            'html': '<a href="%s">%s</a>' % (_html.escape(src, quote=True), _html.escape(name))}


def _store_bitmap(image: QImage, folder, now) -> dict | None:
    if image.isNull():
        return None
    target = image_assets.unique_path(os.path.join(folder, image_assets.pasted_image_name(now)))
    os.makedirs(folder, exist_ok=True)
    return target if image.save(str(target), 'PNG') else None


def collect(mime, document_path, folder_rule: str = image_assets.DEFAULT_FOLDER_RULE, now: datetime | None = None) -> tuple:
    """系统剪贴板 → 要插入的内容。顺序照 Typora：HTML 里的图 > 本地文件 > 位图（文字排在最后）。

    返回 ``(条目列表, 没有条目时的原因)``；``mime`` 是 QMimeData（验证脚本传同接口的假件）。
    """
    folder = image_assets.image_folder(document_path, folder_rule)
    items = []
    # 「复制图片」的剪贴板是一段只有图的 HTML：网页图片保持地址（Typora 默认不下载），
    # data: 的落盘，本地文件的拷进归档目录。图文混排的 HTML 不在这里接管，页面已经放行给普通粘贴。
    if mime.hasHtml() and not _html_text(mime.html()):
        found = []
        for tag in _IMG_TAG.findall(mime.html()):
            src, alt = _attr(tag, 'src'), _attr(tag, 'alt')
            match = _DATA_URL.match(src)
            if match:
                target = image_assets.store_bytes(folder, image_assets.pasted_image_name(now), _decode(src))
                found.append(image_item(target, document_path))
            elif src.startswith(('http://', 'https://')):
                found.append(remote_item(src, alt))
            elif src.startswith('file:'):
                found.append(image_item(image_assets.copy_into(folder, QUrl(src).toLocalFile()), document_path))
        if found:
            return found, ''
    local = [url.toLocalFile() for url in (mime.urls() if mime.hasUrls() else []) if url.isLocalFile()]
    for path in local:
        if os.path.isdir(path):
            continue
        if image_assets.is_image_path(path):
            items.append(image_item(image_assets.copy_into(folder, path), document_path))
        else:
            items.append(link_item(path, document_path))
    if items:
        return items, ''
    if mime.hasImage():
        target = _store_bitmap(QImage(mime.imageData()), folder, now)
        if target is not None:
            items.append(image_item(target, document_path))
    return items, '' if items else '剪贴板里没有可插入的图片'


def collect_dropped(payload: str, document_path, folder_rule: str = image_assets.DEFAULT_FOLDER_RULE,
                    now: datetime | None = None) -> tuple:
    """页面交来的拖入内容 → 要插入的条目。文件是 ``[{name, type, data}]``（``data`` 是 data URL），
    从别的程序拖来的网络图片是 ``[{url}]``（只有地址）。读不出来的文件跳过。"""
    folder = image_assets.image_folder(document_path, folder_rule)
    items, skipped = [], 0
    for entry in json.loads(payload or '[]'):
        if entry.get('url'):
            items.append(remote_item(str(entry['url']), str(entry.get('name') or '')))
            continue
        name, data = str(entry.get('name') or ''), str(entry.get('data') or '')
        if not data:
            skipped += 1                                    # 页面读不出来的文件（页面已置空）
            continue
        content = _decode(data)
        if len(content) > image_assets.MAX_FILE_BYTES:
            raise ValueError(f'{name or "图片"} 超过 30 MB')
        items.append(image_item(image_assets.store_bytes(folder, name, content), document_path))
    return items, '' if items else ('拖入的内容读不出来' if skipped else '没有文件')


class ImagePasteController(QObject):
    """接页面的粘贴信号：落盘，再让页面把图片插到插入点。挂在开启了就地编辑的 MarkdownPreview 上。"""

    def __init__(self, preview, clipboard=None):
        # 不挂 Qt 父对象：预览自己持着引用（_image_paste），验证脚本里不经 __init__ 的预览桩也能用
        super().__init__()
        self._preview = preview
        self._clipboard = clipboard  # None = 应用剪贴板（验证注入点）
        preview.image_paste_requested.connect(self.handle)

    @pyqtSlot(str, str, str)
    def handle(self, idx: str, bookmark: str, files: str = '') -> None:
        document = getattr(self._preview, '_document_path', '')
        if not document:
            self._fail('请先把文档保存成文件，再粘贴图片')
            return
        try:
            if files:
                items, note = collect_dropped(files, document)
            else:
                clipboard = self._clipboard
                if clipboard is None:
                    from PyQt6.QtWidgets import QApplication
                    clipboard = QApplication.clipboard()
                items, note = collect(clipboard.mimeData(), document)
            if not items:
                self._fail(note)
                return
            page = self._preview.web.page()
            page.runJavaScript('wbInsertImages(%s, %s, %s)' % (
                json.dumps(str(idx)), json.dumps(bookmark), json.dumps(items, ensure_ascii=False)))
        except Exception as error:  # noqa: BLE001  插图失败只提示，不影响正在编辑的内容
            self._fail(str(error))

    def _fail(self, reason: str) -> None:
        logging.getLogger(__name__).warning('image paste skipped: %s', reason)
        from PyQt6.QtWidgets import QApplication
        QApplication.beep()
        self._preview.setToolTip('图片未插入：' + (reason or '未知原因'))
