"""Bounded remote file operations with machine-readable names and POSIX quoting."""
import hashlib
import posixpath
import re
import stat as stat_mode
import tempfile
import uuid
from pathlib import Path
from .file_navigation import APPLICATION_BASES, SANDBOX_DIRECTORIES, application_children, navigation_children, navigation_only
from .file_entry import DeviceFile
from .sandbox_files import SandboxFileService
from .media_files import is_media_path, list_media, copy_media
from .media_import import PHOTO_IMPORT_ROOT, is_photo_import_path, import_photo
from .upload_progress import push_with_progress


def remote_path(path):
    if not isinstance(path, str) or not path.startswith('/') or '\x00' in path or len(path) > 4096:
        raise ValueError('设备路径必须为绝对路径，且不超过 4096 字符')
    return '/' + posixpath.normpath(path).lstrip('/')


_LIST = r'''
dir=$1; limit=$2
[ -d "$dir" ] || { echo '目录不存在或不可访问' >&2; exit 1; }
[ -r "$dir" ] && [ -x "$dir" ] || { echo '没有权限浏览该目录' >&2; exit 1; }
count=0
more=0
command -v od >/dev/null 2>&1 || { echo '设备缺少文件名编码工具 od' >&2; exit 1; }
command -v stat >/dev/null 2>&1 || { echo '设备缺少文件属性工具 stat' >&2; exit 1; }
set --
for f in "${dir%/}"/* "${dir%/}"/.[!.]* "${dir%/}"/..?*; do
  [ -e "$f" ] || [ -L "$f" ] || continue
  if [ "$count" -ge "$limit" ]; then more=1; break; fi
  set -- "$@" "$f"
  count=$((count+1))
done
{
  printf 'WNFILES2\000%s\000%s\000' "$count" "$more"
  if [ "$count" -gt 0 ]; then
    printf '%s\000' "$@"
    stat -c '%f %s %Y %A' "$@" 2>/dev/null
    result=$?
  else
    result=0
  fi
  printf '\000%s\000' "$result"
} | od -An -v -tx1
'''


class DeviceFiles:
    def __init__(self, service, bundle=''):
        self.bundle = bundle
        self.base_service = service
        self.service = SandboxFileService(service, bundle) if bundle else service

    def debug_apps(self, device):
        if device.platform != 'harmony':
            raise ValueError('仅 Harmony 支持此调试应用沙箱')
        output = self.base_service.shell(device, ['bm', 'dump', '-g'])
        if 'unknown option' in output.lower() or '[fail]' in output.lower():
            raise RuntimeError('当前设备不支持查询可调试应用，请升级 HDC / 设备系统后重试')
        return [posixpath.basename(p) for p in application_children('/', output)]

    def stat(self, device, path):
        path = remote_path(path)
        if self._media(device, path):
            if path in ('/storage/media/100/local/files/Photo', '/storage/media/101/local/files/Photo'):
                list_media(self.service, device, path, 1)
                return DeviceFile(posixpath.basename(path), path, 'directory', None, None, read_only=True)
            listing = self.list(device, posixpath.dirname(path), limit=1000)
            entry = next((e for e in listing['entries'] if e.path == path), None)
            if entry is None:
                raise FileNotFoundError('媒体服务未返回该文件：' + path)
            return entry
        script = ('p=$1; kind=file; if [ -L "$p" ]; then kind=link; '
                  'elif [ -d "$p" ]; then kind=directory; elif [ ! -f "$p" ]; then '
                  'echo "文件不存在或不可访问" >&2; exit 1; fi; '
                  'printf "%s\\t" "$kind"; stat -c "%s %Y %A" "$p"')
        try:
            output = self.service.shell(device, ['sh', '-c', script, 'worknode-stat', path])
        except RuntimeError as exc:
            if self.bundle and navigation_children(path, SANDBOX_DIRECTORIES) and self._access_error(exc):
                return DeviceFile(posixpath.basename(path) or '/', path, 'directory', None, None, virtual=True)
            if device.platform == 'harmony' and not self.bundle and navigation_only(path) and self._access_error(exc):
                return DeviceFile(posixpath.basename(path) or '/', path, 'directory', None, None, virtual=True)
            raise
        kind, separator, meta = output.partition('\t')
        values = meta.split()
        if not separator or kind not in ('file', 'directory', 'link') or len(values) != 3:
            raise RuntimeError('无法识别设备文件属性')
        size, modified, permissions = values
        return DeviceFile(posixpath.basename(path) or '/', path, kind,
                          int(size) if size.isdecimal() else None,
                          int(modified) if modified.isdecimal() else None, permissions)

    def list(self, device, path, limit=500):
        path = remote_path(path)
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError('目录列表上限为 1 到 1000')
        if self._media(device, path):
            return list_media(self.service, device, path, limit)
        try:
            output = self.service.shell(device, ['sh', '-c', _LIST, 'worknode-files', path, str(limit)], timeout=25)
        except RuntimeError as exc:
            if self.bundle and navigation_children(path, SANDBOX_DIRECTORIES) and self._access_error(exc):
                paths = navigation_children(path, SANDBOX_DIRECTORIES)
                return dict(path=path, entries=[DeviceFile(posixpath.basename(child), child, 'directory', None, None,
                    virtual=child not in SANDBOX_DIRECTORIES) for child in paths], truncated=False, navigation=True,
                    notice='调试应用沙箱导航；仅访问当前选择的应用。')
            if device.platform == 'harmony' and not self.bundle and navigation_only(path) and self._access_error(exc):
                return self._navigation_listing(device, path, limit)
            raise
        if output.lstrip().startswith('57 4e 46 49 4c 45 53 32'):
            result = self._parse_bulk_listing(path, output, limit, relative=bool(self.bundle))
            if not self.bundle and device.platform == 'harmony' and path == '/storage/media/100/local/files':
                known = {e.path for e in result['entries']}
                photo = path + '/Photo'
                if photo not in known:
                    result['entries'].append(DeviceFile('Photo', photo, 'directory', None, None, read_only=True))
                    result['entries'].sort(key=lambda e: (e.kind != 'directory', e.name.casefold()))
                    if len(result['entries']) > limit:
                        result['entries'] = result['entries'][:limit]
                        result['truncated'] = True
            return result
        # HDC's text shell truncates at NUL in this version. Hex-encode the
        # filename bytes rather than depending on a binary shell transport.
        lines = [line for line in output.splitlines() if line]
        more = lines[-1:] == ['__WORKNODE_MORE__']
        if more:
            lines.pop()
        if len(lines) > limit:
            raise RuntimeError('无法识别设备目录列表')
        entries = []
        for line in lines:
            fields = line.split('\t')
            if len(fields) not in (4, 5) or len(fields[-1]) > 8192:
                raise RuntimeError('无法识别设备目录列表')
            kind, size, modified = fields[:3]
            encoded = fields[-1]
            permissions = fields[3] if len(fields) == 5 else ''
            if permissions and permissions != '?' and not re.fullmatch(r'[bcdlps-][rwxstST-]{9}[+.]?', permissions):
                raise RuntimeError('设备返回无效的文件权限')
            try:
                name = bytes.fromhex(encoded).decode('utf-8')
            except (ValueError, UnicodeDecodeError) as exc:
                raise RuntimeError('设备返回无法识别的 UTF-8 文件名') from exc
            if kind not in ('file', 'directory', 'link') or not name or '/' in name or '\x00' in name or name in ('.', '..'):
                raise RuntimeError('设备返回无效的文件条目')
            entries.append(DeviceFile(name, posixpath.join(path, name), kind,
                                      int(size) if size.isdecimal() else None,
                                      int(modified) if modified.isdecimal() else None,
                                      permissions if permissions != '?' else ''))
        entries.sort(key=lambda entry: (entry.kind != 'directory', entry.name.casefold()))
        return dict(path=path, entries=entries, truncated=more)

    @staticmethod
    def _access_error(error):
        message = str(error)
        return message.startswith('设备端命令失败（') and any(text in message for text in (
            'Permission denied', '没有权限浏览该目录', '目录不存在或不可访问', '文件不存在或不可访问'))

    def _navigation_listing(self, device, path, limit):
        paths = navigation_children(path)
        if path in APPLICATION_BASES:
            paths = application_children(path, self.service.shell(device, ['bm', 'dump', '-a']))
        entries = [DeviceFile(posixpath.basename(child), child, 'directory', None, None,
                              virtual=navigation_only(child), read_only=is_media_path(child)) for child in paths[:limit]]
        return dict(path=path, entries=entries, truncated=len(paths) > limit, navigation=True,
                    notice='该层受系统限制，显示 DevEco 同类导航入口；展开子目录时按实际权限读取。')

    @staticmethod
    def _parse_bulk_listing(path, output, limit, relative=False):
        try:
            if len(output) > 32 * 1024 * 1024:
                raise ValueError('oversized')
            fields = bytes.fromhex(output).split(b'\0')
            count = int(fields[1])
            if fields[0] != b'WNFILES2' or not 0 <= count <= limit or fields[2] not in (b'0', b'1') or len(fields) != count + 6 or fields[-1] != b'':
                raise ValueError('header')
            if fields[-2] != b'0':
                raise RuntimeError('部分文件属性读取失败，目录可能已变化或条目不可访问，请同步重试')
            metadata = fields[-3].decode('ascii').splitlines()
            if len(metadata) != count:
                raise ValueError('metadata count')
            entries, names = [], set()
            for encoded, meta in zip(fields[3:3 + count], metadata):
                full_path = encoded.decode('utf-8')
                if relative and full_path.startswith('./'):
                    full_path = full_path[1:]
                name = posixpath.basename(full_path)
                if posixpath.dirname(full_path) != path or not name or name in ('.', '..') or name in names:
                    raise ValueError('name')
                names.add(name)
                mode, size, modified, permissions = meta.split()
                if not re.fullmatch(r'[bcdlps-][rwxstST-]{9}[+.]?', permissions):
                    raise ValueError('permissions')
                if not re.fullmatch(r'[0-9a-fA-F]{1,8}', mode) or not size.isdecimal():
                    raise ValueError('metadata')
                mode = int(mode, 16)
                kind = 'directory' if stat_mode.S_ISDIR(mode) else 'link' if stat_mode.S_ISLNK(mode) else 'file'
                entries.append(DeviceFile(name, full_path, kind, int(size), int(modified), permissions))
            entries.sort(key=lambda entry: (entry.kind != 'directory', entry.name.casefold()))
            return dict(path=path, entries=entries, truncated=fields[2] == b'1')
        except (ValueError, IndexError, UnicodeDecodeError) as exc:
            raise RuntimeError('无法识别设备目录列表') from exc

    def download(self, device, source, destination):
        source = remote_path(source)
        if self._media(device, source):
            return copy_media(self.service, device, source, lambda temporary: self._download_file(device, temporary, destination))
        return self._download_file(device, source, destination)

    def _download_file(self, device, source, destination):
        destination = Path(destination)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.worknode-download-', dir=destination.parent) as staging:
            temporary = Path(staging) / 'contents.part'
            self.service.pull(device, source, temporary)
            if temporary.is_symlink() or not temporary.is_file():
                raise RuntimeError('设备未传回文件，请确认它是普通文件且当前用户有权限读取')
            temporary.replace(destination)
            return str(destination)

    def upload(self, device, source, directory, overwrite=False, *, progress=None):
        try:
            return self._upload(device, source, directory, overwrite, progress)
        except RuntimeError as exc:
            message = str(exc)
            if message.startswith('设备端命令失败（') and any(text in message for text in (
                    '目标已存在，未覆盖', '名称已存在，未覆盖')):
                raise FileExistsError('设备中已存在同名文件：' + posixpath.join(directory, Path(source).name)) from exc
            raise

    def _upload(self, device, source, directory, overwrite, progress):
        source, directory = Path(source), remote_path(directory)
        self._require_writable(device, directory)
        if not source.is_file():
            raise ValueError('请选择要上传的普通文件')
        if device.platform == 'harmony' and not self.bundle and is_photo_import_path(directory):
            if directory != PHOTO_IMPORT_ROOT:
                raise ValueError('请从相册导入入口上传图片或视频：' + PHOTO_IMPORT_ROOT)
            return import_photo(self.service, device, source, overwrite, progress=progress)
        target = posixpath.join(directory, source.name)
        script = '[ ! -d "$1" ] || { echo "目标是文件夹，不能覆盖" >&2; exit 1; }'
        if not overwrite:
            script += '; [ ! -e "$1" ] && [ ! -L "$1" ] || { echo "目标已存在，未覆盖" >&2; exit 1; }'
        self.service.shell(device, ['sh', '-c', script, 'worknode-upload', target])
        if self.bundle:
            # The debug mount rejects rename even though HDC file-send is allowed.
            # Reserve new names exclusively, then use DevEco's direct -b transfer.
            if not overwrite:
                self.new_file(device, directory, source.name)
            push_with_progress(self.service, device, source, target, progress)
            if self.stat(device, target).size != source.stat().st_size:
                raise RuntimeError('应用沙箱文件传输未完成，可能留下不完整文件：' + target)
            return target
        temporary = posixpath.join(directory, '.worknode-upload-' + uuid.uuid4().hex)
        try:
            push_with_progress(self.service, device, source, temporary, progress)
            self.service.shell(device, ['mv', '-f' if overwrite else '-n', '-T', temporary, target])
            self.service.shell(device, ['sh', '-c', '[ ! -e "$1" ] || { echo "目标已存在，未覆盖" >&2; exit 1; }',
                                        'worknode-upload', temporary])
            return target
        finally:
            self.service.shell(device, ['rm', '-f', temporary], timeout=8)

    def mkdir(self, device, directory, name):
        target = self._new_path(directory, name)
        self._require_writable(device, target)
        self.service.shell(device, ['mkdir', target])
        return target

    @staticmethod
    def _new_path(directory, name):
        directory = remote_path(directory)
        if not isinstance(name, str) or not name.strip() or name in ('.', '..') or '/' in name or '\x00' in name:
            raise ValueError('名称必须为单个非空名称')
        return posixpath.join(directory, name)

    def new_file(self, device, directory, name):
        target = self._new_path(directory, name)
        self._require_writable(device, target)
        # noclobber is also checked by the shell at creation time, not just by UI.
        self.service.shell(device, ['sh', '-c',
            '[ ! -e "$1" ] && [ ! -L "$1" ] || { echo "名称已存在，未覆盖" >&2; exit 1; }; (set -C; : > "$1")',
            'worknode-new-file', target])
        return target

    def download_directory(self, device, source, destination):
        """Stage an ordinary directory tree, then publish it without merging/clobbering."""
        source, destination = remote_path(source), Path(destination)
        if destination.exists() or destination.is_symlink():
            raise FileExistsError('本地目录已存在，请选择其他保存位置：' + str(destination))
        plan, pending, count = [], [(source, (), 0)], 0
        while pending:
            remote, relative, depth = pending.pop()
            if depth > 64:
                raise RuntimeError('目录层级超过 64 层，未保存')
            listing = self.list(device, remote, limit=1000)
            if listing.get('navigation'):
                raise PermissionError('该目录仅提供导航，请选择实际可访问的子目录后保存：' + remote)
            if listing['truncated']:
                raise RuntimeError('目录超过 1000 项，未保存：' + remote)
            names = set()
            plan.append(('directory', remote, relative))
            for entry in listing['entries']:
                count += 1
                if count > 10000:
                    raise RuntimeError('目录包含超过 10000 项，未保存')
                name = local_name(entry.name)
                if name.casefold() in names:
                    raise RuntimeError('本地文件名发生大小写冲突，未保存：' + entry.path)
                names.add(name.casefold())
                child = relative + (name,)
                if entry.kind == 'directory':
                    pending.append((entry.path, child, depth + 1))
                elif entry.kind == 'file':
                    plan.append(('file', entry.path, child))
                else:
                    raise RuntimeError('目录含符号链接，请单独处理，未保存：' + entry.path)
        destination.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix='.worknode-files-', dir=destination.parent) as temporary:
            staged = Path(temporary) / 'contents'
            for kind, remote, relative in plan:
                local = staged.joinpath(*relative)
                if kind == 'directory':
                    local.mkdir(parents=True, exist_ok=True)
                else:
                    self.download(device, remote, local)
            staged.rename(destination)
        return str(destination)

    def save_entries(self, device, entries, directory):
        """Report partial failures; never imply every selected entry succeeded."""
        saved, errors, names = [], [], set()
        for entry in topmost_entries(entries):
            try:
                name = local_name(entry.name)
                if name.casefold() in names:
                    raise ValueError('本地文件名冲突：' + name)
                names.add(name.casefold())
                target = Path(directory) / name
                if entry.kind == 'directory':
                    saved.append(self.download_directory(device, entry.path, target))
                elif entry.kind == 'file':
                    saved.append(self.download(device, entry.path, target))
                else:
                    raise ValueError('符号链接请在设备终端中处理')
            except Exception as exc:
                errors.append(dict(path=entry.path, error=str(exc)))
        return dict(saved=saved, errors=errors)

    def delete(self, device, entry):
        if entry.virtual:
            raise ValueError('导航目录不能删除，请选择实际设备文件或目录')
        if entry.read_only:
            raise ValueError('该文件由只读媒体服务提供，不能删除')
        target = remote_path(entry.path)
        self._require_writable(device, target)
        if target == '/':
            raise ValueError('不能删除设备根目录')
        self.service.shell(device, ['rm', '-rf', '--', target])
        return target

    def _media(self, device, path):
        return device.platform == 'harmony' and not self.bundle and is_media_path(path)

    def _require_writable(self, device, path):
        if self._media(device, path):
            raise ValueError('媒体服务仅提供读取和保存，不能修改设备相册')


def local_name(name):
    """Stable, collision-resistant mapping of POSIX names to portable local names."""
    if not name or name in ('.', '..') or '/' in name or '\x00' in name:
        raise ValueError('无效的设备文件名')
    clean = re.sub(r'[<>:"/\\|?*\x00-\x1f]', '_', name).rstrip('. ') or 'file'
    if clean.split('.')[0].upper() in {'CON', 'PRN', 'AUX', 'NUL', *(f'COM{i}' for i in range(10)), *(f'LPT{i}' for i in range(10))}:
        clean = '_' + clean
    if clean != name or len(clean) > 180:
        digest = hashlib.sha256(name.encode('utf-8')).hexdigest()[:10]
        stem, extension = posixpath.splitext(clean)
        if len(extension) > 32:
            stem, extension = clean, ''
        clean = stem[:160 - len(extension)] + '-' + digest + extension
    return clean


def topmost_entries(entries):
    """Exclude descendants of selected directories from batch save/delete."""
    unique = {remote_path(entry.path): entry for entry in entries}
    directories = [path for path, entry in unique.items() if entry.kind == 'directory']
    return [entry for path, entry in unique.items()
            if not any(path != parent and path.startswith(parent.rstrip('/') + '/') for parent in directories)]
