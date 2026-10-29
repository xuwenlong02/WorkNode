"""Verified, cached upstream build tools, without installing them globally."""
import hashlib
from pathlib import Path
import urllib.request
import zipfile


def download(record, cache, filename):
    path = Path(cache)/filename
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == record['sha256']:
        return path
    temporary = path.with_suffix('.download')
    request = urllib.request.Request(record['url'], headers={'User-Agent':'WorkNode-Packager/1'})
    try:
        with urllib.request.urlopen(request, timeout=60) as response, temporary.open('wb') as output:
            while chunk := response.read(1024*1024):
                output.write(chunk)
        if hashlib.sha256(temporary.read_bytes()).hexdigest() != record['sha256']:
            raise ValueError('下载文件校验失败：'+record['url'])
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)
    return path


def extract(archive, directory):
    directory = Path(directory).resolve()
    with zipfile.ZipFile(archive) as package:
        for item in package.infolist():
            target = (directory/item.filename).resolve()
            if not target.is_relative_to(directory):
                raise ValueError('压缩包包含越界路径')
        package.extractall(directory)
    return directory


def tool(record, cache, name, executable):
    archive = download(record, cache, name+'-'+record['version']+'.zip')
    directory = Path(cache)/(name+'-'+record['version'])
    if not directory.is_dir():
        extract(archive, directory)
    matches = sorted(directory.rglob(executable),key=lambda path:len(path.relative_to(directory).parts))
    if not matches or (len(matches)>1 and len(matches[0].parts)==len(matches[1].parts)):
        raise ValueError('工具压缩包内容不完整：'+name)
    return matches[0]
