"""Create a signed MSIX with the same launcher and locked packages as the EXE."""
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from xml.sax.saxutils import escape

from tools.packaging.build import SOURCE, run


def package_version(version, *, store=False):
    parts = version.split('.')
    if len(parts) not in (3, 4) or any(not re.fullmatch('[0-9]{1,5}', s) or int(s) > 65535 for s in parts):
        raise ValueError('MSIX 版本需要三或四段数字，每段为 0 到 65535')
    parts = [str(int(s)) for s in parts + ['0'] * (4 - len(parts))]
    if store and parts[3] != '0':
        raise ValueError('商店版本号第四段必须留为 0')
    return '.'.join(parts)


def windows_sdk():
    root = Path(os.environ['ProgramFiles(x86)'])/'Windows Kits/10/bin'
    versions = [p for p in root.glob('10.0.*') if re.fullmatch(r'10\.0\.\d+\.\d+', p.name)]
    for folder in sorted(versions, key=lambda p: tuple(map(int, p.name.split('.'))), reverse=True):
        if all((folder/'x64'/tool).is_file() for tool in ('makeappx.exe', 'signtool.exe')):
            return folder/'x64'
    raise ValueError('需要 Windows SDK x64 的 MakeAppx 和 SignTool')


def bundle_runtime(directory, release, uv):
    cache = directory.parent
    payload = directory/'payload'
    python_id = 'cpython-' + release['python'] + '-windows-x86_64-none'
    env = dict(os.environ, UV_CACHE_DIR=str(cache/'uv-cache'), UV_SYSTEM_CERTS='true',
               PYTHONNOUSERSITE='1', PYTHONDONTWRITEBYTECODE='1', QT_API='pyqt6',
               WORKNODE_DATA_DIR=str(directory/'test-profile'))
    for key in ('PYTHONHOME', 'PYTHONPATH', 'UV_PYTHON_PREFERENCE', 'UV_NO_MANAGED_PYTHON'):
        env.pop(key, None)
    run([uv, '--no-config', 'python', 'install', '--no-bin', '--no-registry',
         '--install-dir', cache/'python', python_id], env=env)
    # A venv would reference the build machine's absolute Python path. The launcher
    # can use the complete relocatable interpreter in the same Scripts directory.
    runtime = payload/'runtime/Scripts'
    # WorkNode uses Qt. The standalone interpreter's optional Tcl/Tk DLLs have
    # incomplete PE certificate tables, which SignTool rejects in an MSIX.
    skip = shutil.ignore_patterns('__pycache__', '*.pyc', 'tcl', 'tkinter', '_tkinter.pyd',
                                  'tcl86t.dll', 'tk86t.dll', 'zlib1.dll')
    shutil.copytree(cache/'python'/python_id, runtime, ignore=skip)
    python = runtime/'python.exe'
    installer = payload/'installer'
    # Stage only the Python libraries. Console wrappers in the prefix's Scripts
    # directory embed absolute build paths and are not WorkNode entry points.
    prefix = directory/'packages'
    run([uv, '--no-config', 'pip', 'install', '--python', python, '--prefix', prefix,
         '--index-url', release['index_url'], '--link-mode', 'copy', '--require-hashes',
         '--only-binary', ':all:', '-r', installer/'runtime.lock', '--quiet'], env=env)
    # MSIX reserves _rels/*.rels. python-docx uses the zipped default.docx
    # at runtime, not the unpacked template sources shipped beside it.
    shutil.copytree(prefix/'Lib/site-packages', runtime/'Lib/site-packages', dirs_exist_ok=True,
                    copy_function=os.link, ignore=shutil.ignore_patterns('default-docx-template'))
    run([uv, '--no-config', 'pip', 'check', '--python', python], env=env)
    run([python, '-I', '-B', '-X', 'utf8', installer/'check_runtime.py'], env=env, cwd=directory)
    (payload/'runtime/runtime.ready').write_text(release['release_id'], encoding='utf-8')


def signing_certificate(destination, thumbprint, store_publisher):
    command = ['powershell.exe', '-NoProfile', '-NonInteractive', '-File', SOURCE/'msix-certificate.ps1',
               '-Destination', destination]
    if thumbprint:
        command.extend(['-Thumbprint', thumbprint])
    if store_publisher:
        command.extend(['-StorePublisher', store_publisher])
    return json.loads(subprocess.check_output(command, encoding='utf-8'))


def write_manifest(payload, release, publisher):
    from PIL import Image
    store = release.get('store')
    if store and publisher != store['publisher']:
        raise ValueError('签名证书主题与合作伙伴中心的 Package/Identity/Publisher 不匹配')
    identity = store['name'] if store else release['product'] + '.Desktop'
    display = store['publisher_display_name'] if store else 'WorkNode'
    assets = payload/'Assets'
    assets.mkdir()
    with Image.open(payload/'app/assets/logo.png') as icon:
        for size in (44, 50, 150):
            icon.resize((size, size), Image.Resampling.LANCZOS).save(assets/f'Logo{size}.png')
    manifest = (SOURCE/'AppxManifest.xml').read_text(encoding='utf-8')
    text = manifest.format(product=release['product'], version=release['version'],
                           identity_name=escape(identity, {'"': '&quot;'}),
                           publisher_display_name=escape(display),
                           publisher=escape(publisher, {'"': '&quot;'}))
    (payload/'AppxManifest.xml').write_text(text, encoding='utf-8')


def build_msix(directory, release, uv, thumbprint):
    sdk = windows_sdk()
    payload = directory/'payload'
    store = release.get('store')
    prefix = release['product'] + ('-Store' if store else '')
    package = directory/(prefix+'-'+release['version']+'-windows-x64.msix')
    certificate = signing_certificate(package.with_suffix('.cer'), thumbprint, store['publisher'] if store else None)
    write_manifest(payload, release, certificate['Subject'])
    bundle_runtime(directory, release, uv)
    log = directory/'makeappx.log'
    with log.open('wb') as output:
        try:
            run([sdk/'makeappx.exe', 'pack', '/d', payload, '/p', package, '/h', 'SHA256', '/o'],
                stdout=output, stderr=subprocess.STDOUT)
        except subprocess.CalledProcessError as exc:
            raise ValueError('MakeAppx 打包失败，请查看 ' + str(log)) from exc
    run([sdk/'signtool.exe', 'sign', '/fd', 'SHA256', '/sha1', certificate['Thumbprint'], package])
    if store:
        print('Microsoft Store 提交包，上传 MSIX 即可。不要将此包用于本地覆盖安装。')
    else:
        print('本地安装包，签名证书：' + certificate['Subject'] + '。提交 Microsoft Store 请使用 --store。')
    return package
