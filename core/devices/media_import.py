"""Import photos through Harmony's FUSE ingestion root, which assigns asset paths."""
import mimetypes
from pathlib import Path
import posixpath
import re
import time
from .upload_progress import push_with_progress


PHOTO_IMPORT_ROOT = '/mnt/data/100/media_fuse/Photo'
_ASSET_ROOTS = ('/storage/cloud/100/files/Photo', '/storage/media/100/local/files/Photo', PHOTO_IMPORT_ROOT)


def is_photo_import_path(path):
    return path == PHOTO_IMPORT_ROOT or path.startswith(PHOTO_IMPORT_ROOT + '/')


def _asset_paths(service, device, name):
    try:
        output = service.shell(device, ['mediatool', 'query', name, '-p'], timeout=20)
    except RuntimeError as exc:
        prefix, separator, body = str(exc).partition('）：')
        if prefix.startswith('设备端命令失败（') and separator and body.strip() == 'find 0 result':
            return set()
        raise
    lines = output.splitlines()
    header = re.fullmatch(r'find (\d+) result', lines[0].strip()) if lines else None
    if header and int(header[1]) == 0 and len(lines) == 1:
        return set()
    if not header or len(lines) < 2 or lines[1].strip() != 'path' or len(lines) != int(header[1]) + 2 or len(lines) > 1002:
        raise RuntimeError('无法识别相册入库查询结果，请刷新相册后检查')
    paths = set()
    for path in lines[2:]:
        path = path.strip()
        root = next((r for r in _ASSET_ROOTS if path.startswith(r + '/')), None)
        if not root or posixpath.normpath(path) != path or '\x00' in path:
            raise RuntimeError('媒体服务返回无效的相册资产路径')
        paths.add(path)
    return paths


def import_photo(service, device, source, overwrite=False, *, progress=None):
    source = Path(source)
    media_type = mimetypes.guess_type(source.name)[0] or ''
    if not media_type.startswith(('image/', 'video/')):
        raise ValueError('相册导入只支持图片或视频，其他文件请上传到 Docs 或应用沙箱')
    if '\n' in source.name or '\r' in source.name:
        raise ValueError('相册导入暂不支持包含换行的文件名')
    before = _asset_paths(service, device, source.name)
    if len(before) > 1:
        raise ValueError('相册存在多个同名资产，请更换文件名后导入，避免覆盖错误资产')
    if before and not overwrite:
        raise FileExistsError('设备相册已有同名文件：' + source.name)
    # Unlike ordinary directories, this root consumes files into MediaLibrary.
    # Preserve the extension and let it assign the actual path; never rename here.
    push_with_progress(service, device, source, PHOTO_IMPORT_ROOT, progress)
    for attempt in range(6):
        assets = _asset_paths(service, device, source.name)
        if len(assets) > 1:
            raise RuntimeError('文件已发送，但出现多个同名相册资产，请刷新相册确认，避免重复导入')
        if assets and (overwrite or assets - before):
            # query -p exposes a storage/cloud path, not the FUSE alias. The
            # ingestion mount exposes the original display name for stat/recv.
            path = posixpath.join(PHOTO_IMPORT_ROOT, source.name)
            size = service.shell(device, ['stat', '-c', '%s', path])
            if not size.isdecimal() or int(size) != source.stat().st_size:
                raise RuntimeError('文件已发送，但相册资产大小校验失败：' + path)
            return path
        if attempt < 5:
            time.sleep(.2)
    raise RuntimeError('文件已发送，但尚未确认相册入库，请刷新后检查，避免重复导入')
