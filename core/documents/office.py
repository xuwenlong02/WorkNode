"""Headless Office conversion shared by imports and template generation."""
import os
import shutil
import subprocess
import tempfile
from pathlib import Path


def convert_office(path, extension):
    path = Path(path).resolve(strict=True)
    office = shutil.which('soffice') or shutil.which('libreoffice')
    if not office:
        office = next((str(folder/'soffice.exe') for folder in (
            Path('C:/Program Files/LibreOffice/program'), Path('C:/Program Files (x86)/LibreOffice/program'))
            if (folder/'soffice.exe').is_file()), None)
    if not office:
        raise ValueError('此格式需要 LibreOffice 转换，请安装 LibreOffice，或先另存为 .'+extension+'。')
    with tempfile.TemporaryDirectory(prefix='worknode-office-') as folder:
        target = Path(folder)
        result = subprocess.run([office, '-env:UserInstallation='+(target/'profile').as_uri(),
            '--headless', '--convert-to', extension, '--outdir', str(target), str(path)],
            capture_output=True, timeout=90, check=False,
            **({'creationflags': subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}))
        converted = target/(path.stem+'.'+extension)
        if result.returncode or not converted.is_file():
            raise ValueError('Office 转换失败，请先另存为 .'+extension+' 后重试。')
        return converted.read_bytes()
