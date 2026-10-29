"""Read-only MediaLibrary access using the same mediatool route as DevEco."""
from datetime import datetime
import posixpath
import re
import uuid

from .file_entry import DeviceFile

PHOTO_ROOTS = ('/storage/media/100/local/files/Photo', '/storage/media/101/local/files/Photo')


def is_media_path(path):
    return any(path == root or path.startswith(root + '/') for root in PHOTO_ROOTS)


def list_media(service, device, path, limit):
    output = service.shell(device, ['mediatool', 'ls', '-l', path], timeout=30)
    pattern = re.compile(r'([bcdlps-][rwxstST-]{9})\s+\d+\s+\S+\s+\S+\s+(\d+)\s+(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2}(?::\d{2})?)[ \t](.+)')
    entries, names = [], set()
    for line in output.splitlines():
        if not line.strip() or re.fullmatch(r'total\s+\d+', line.strip()):
            continue
        match = pattern.fullmatch(line.rstrip('\r'))
        if not match:
            raise RuntimeError('无法识别媒体目录列表：设备可能不支持 mediatool，或文件名包含换行')
        permissions, size, day, clock, name = match.groups()
        if name in ('.', '..'):
            continue
        if '/' in name or '\x00' in name or name in names:
            raise RuntimeError('媒体服务返回无效文件名')
        names.add(name)
        try:
            modified = int(datetime.strptime(day + ' ' + clock, '%Y-%m-%d %H:%M:%S' if len(clock) > 5 else '%Y-%m-%d %H:%M').timestamp())
        except (ValueError, OverflowError, OSError):
            modified = None
        kind = 'directory' if permissions.startswith('d') else 'link' if permissions.startswith('l') else 'file'
        entries.append(DeviceFile(name, posixpath.join(path, name), kind, int(size), modified, permissions, read_only=True))
    entries.sort(key=lambda entry: (entry.kind != 'directory', entry.name.casefold()))
    return dict(path=path, entries=entries[:limit], truncated=len(entries) > limit, read_only=True,
                notice='通过设备媒体服务读取（只读）。')


def copy_media(service, device, source, download):
    """Materialize only the requested asset, then clean exactly the owned directory."""
    temporary = '/data/local/tmp/worknode-media-' + uuid.uuid4().hex
    service.shell(device, ['mkdir', temporary])
    try:
        # mediatool interprets an extensionless destination as a directory.
        extension = posixpath.splitext(source)[1]
        target = temporary + '/asset' + (extension if 0 < len(extension) <= 32 else '.media')
        service.shell(device, ['mediatool', 'recv', source, target], timeout=120)
        service.shell(device, ['test', '-f', target])
        return download(target)
    finally:
        service.shell(device, ['rm', '-rf', '--', temporary], timeout=8)
