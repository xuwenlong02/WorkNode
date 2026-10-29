"""Reusable local document import through Mammoth and python-markdownify."""
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
import hashlib
import mimetypes
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit
from zipfile import ZipFile, BadZipFile

MAX_FILE_BYTES = 30 * 1024 * 1024


@dataclass(frozen=True)
class ImportedDocument:
    name: str
    digest: str
    original: bytes
    markdown: str
    assets: dict[str, bytes]
    warnings: tuple[str, ...]


def _legacy_doc(path):
    office = shutil.which('soffice') or shutil.which('libreoffice')
    if office is None:
        for folder in (Path('C:/Program Files/LibreOffice/program'),Path('C:/Program Files (x86)/LibreOffice/program')):
            if (folder/'soffice.exe').is_file():
                office = str(folder/'soffice.exe')
                break
    if not office:
        raise ValueError('旧版 .doc 需要 LibreOffice 转换。请用 Word 另存为 .docx 后导入，或安装 LibreOffice。')
    with tempfile.TemporaryDirectory(prefix='worknode-word-') as folder:
        target = Path(folder)
        # A separate profile avoids attaching to an existing user's office session.
        args = [office,'-env:UserInstallation='+(target/'profile').as_uri(),'--headless',
                '--convert-to','docx','--outdir',str(target),str(path)]
        result = subprocess.run(args,capture_output=True,timeout=60,
            **({'creationflags':subprocess.CREATE_NO_WINDOW} if __import__('os').name=='nt' else {}))
        converted = target/(path.stem+'.docx')
        if result.returncode or not converted.is_file():
            raise ValueError('旧版 Word 转换失败，请另存为 .docx 后重试')
        return converted.read_bytes()


def read_import(path):
    path = Path(path).resolve(strict=True)
    if path.suffix.lower() not in ('.md','.markdown','.docx','.doc'):
        raise ValueError('支持 Markdown（.md、.markdown）和 Word（.docx、.doc）')
    if path.stat().st_size > MAX_FILE_BYTES:
        raise ValueError('单个需求文件不能超过 30 MB')
    original = path.read_bytes()
    digest = hashlib.sha256(original).hexdigest()
    assets, warnings = {}, []
    if path.suffix.lower() in ('.md','.markdown'):
        text = None
        for encoding in ('utf-8-sig','utf-16' if original.startswith((b'\xff\xfe',b'\xfe\xff')) else 'gb18030'):
            try:
                text = original.decode(encoding)
                break
            except UnicodeError:
                continue
        if text is None or '\x00' in text:
            raise ValueError('无法读取 Markdown 编码，请另存为 UTF-8 后重试')
    else:
        import mammoth
        from markdownify import markdownify
        data = _legacy_doc(path) if path.suffix.lower()=='.doc' else original
        try:
            with ZipFile(BytesIO(data)) as archive:
                if sum(info.file_size for info in archive.infolist()) > 150 * 1024 * 1024:
                    raise ValueError('Word 解压后的内容过大，无法导入')
            @mammoth.images.img_element
            def image(element):
                extension = mimetypes.guess_extension(element.content_type) or '.bin'
                name = f'image-{len(assets)+1}{extension}'
                with element.open() as stream:
                    assets[name] = stream.read()
                return {'src':f'assets/{name}'}
            converted = mammoth.convert_to_html(BytesIO(data),convert_image=image,
                external_file_access=False,include_embedded_style_map=False)
            from bs4 import BeautifulSoup
            html = BeautifulSoup(converted.value,'html.parser')
            for link in html.find_all('a',href=True):
                if urlsplit(link['href']).scheme.lower() not in ('','http','https','mailto'):
                    del link['href']
            text = markdownify(str(html),heading_style='ATX',bullets='-',table_infer_header=True,
                               keep_inline_images_in=['td','th','p'])
            warnings.extend(message.message for message in converted.messages)
            if assets:
                warnings.append('图片已保留；图片内文字、流程图及扫描内容未做 OCR，请核对。')
        except (BadZipFile,KeyError) as exc:
            raise ValueError('Word 文件损坏或不是有效的 .docx 文档') from exc
    if not text.strip():
        raise ValueError('文档没有可读取的正文；扫描件或纯图片文件需要先识别文字')
    return ImportedDocument(path.name,digest,original,text.strip()+'\n',assets,tuple(warnings))
