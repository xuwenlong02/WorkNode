"""Build WorkNode as an online NSIS installer or a self-contained Windows MSIX."""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import distributions
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from tools.packaging.payload import split_requirements, stage, unshipped_dependencies
from tools.packaging.tooling import tool

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT/'tools/packaging'


def run(argv, **kwargs):
    print('> '+subprocess.list2cmdline([str(value) for value in argv]), flush=True)
    subprocess.run([str(value) for value in argv], check=True, **kwargs)


def constraints():
    versions = {}
    for package in distributions():
        name = package.metadata.get('Name', '')
        if re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*', name):
            versions[name.lower().replace('_','-')] = package.version
    return '\n'.join(name+'=='+value for name,value in sorted(versions.items()))+'\n'


def compile_locks(uv, release, cache, fresh=False):
    requirement = 'requirements-mirror.txt' if release.get('app') == 'mirror' else 'requirements.txt'
    base, knowledge = split_requirements((ROOT/requirement).read_text(encoding='utf-8'))
    pinned = constraints()
    identity = json.dumps([base,knowledge,pinned,release['python'],release['index_url'],release['uv']],sort_keys=True)
    directory = cache/'locks'/hashlib.sha256(identity.encode()).hexdigest()[:24]
    directory.mkdir(parents=True, exist_ok=True)
    (directory/'runtime.in').write_text(base,encoding='utf-8')
    (directory/'knowledge.in').write_text(knowledge,encoding='utf-8')
    (directory/'tested-versions.txt').write_text(pinned,encoding='utf-8')
    for profile in ('runtime','knowledge'):
        lock = directory/(profile+'.lock')
        if lock.is_file() and not fresh:
            continue
        argv = [uv,'--no-config','pip','compile',directory/(profile+'.in'),
                '--constraint',directory/'tested-versions.txt','--python-version',release['python'],
                '--python-platform','x86_64-pc-windows-msvc','--generate-hashes','--only-binary',':all:',
                '--no-emit-index-url','--index-url',release['index_url'],'--output-file',lock]
        if profile == 'knowledge':
            argv += ['--constraint',directory/'runtime.lock']
        # uv prints the lock itself by default; the file is the reviewable output.
        run(argv, stdout=subprocess.DEVNULL)
    return directory


def mobile_version():
    # Match the versionName used by scripts/build_mobile.ps1. The suffix is
    # Android's versionCode, not the Microsoft Store's reserved revision.
    pubspec = (ROOT/'mobile/pubspec.yaml').read_text(encoding='utf-8-sig')
    match = re.search(r'(?m)^version:\s*(\d+\.\d+\.\d+)\+\d+\s*$', pubspec)
    if not match:
        raise ValueError('mobile/pubspec.yaml 缺少版本号和构建号，例如 0.4.1+9')
    return match.group(1)


def release_settings(args):
    release = json.loads((SOURCE/'release.json').read_text(encoding='utf-8'))
    app = getattr(args, 'app', 'worknode')
    msix = getattr(args, 'format', 'exe') == 'msix'
    if getattr(args, 'store', False):
        if not msix or app != 'worknode':
            raise ValueError('--store 仅用于 WorkNode 主程序的 MSIX 商店提交包')
    else:
        release.pop('store', None)
    product = 'WorkNodeMirror' if app == 'mirror' else 'WorkNode'
    release.update(app=app, product=product, entry_point='mirror_main.py' if app == 'mirror' else 'main.py')
    release['version'] = args.version or mobile_version()
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?', release['version']):
        raise ValueError('版本号需要采用 1.2.3 或 1.2.3.4 格式')
    if args.index_url:
        if not args.index_url.startswith('https://'):
            raise ValueError('依赖下载地址必须使用 HTTPS')
        release['index_url'] = args.index_url
    if msix:
        from tools.packaging.msix import package_version
        release['version'] = package_version(release['version'], store='store' in release)
        release['format'] = 'msix'
    return release


def prepare_payload(args, cache, directory):
    if sys.platform != 'win32':
        raise ValueError('安装包目前支持在 Windows x64 上构建。')
    release = release_settings(args)
    product, app = release['product'], release['app']
    msix = release.get('format') == 'msix'
    payload = directory/'payload'
    print('收集发布资源（排除配置、会话、证书、个人技能库和开发依赖）...',flush=True)
    files = stage(ROOT,payload/'app',app)
    installer = payload/'installer'
    installer.mkdir(parents=True)
    (installer/'product.txt').write_text(product, encoding='utf-8')
    for name in ('launch.py','check_runtime.py','install-runtime.ps1'):
        if msix and name.endswith('.ps1'):
            continue
        # Windows PowerShell 5.1 needs a BOM for non-ASCII source text.
        text = (SOURCE/name).read_text(encoding='utf-8')
        (installer/name).write_text(text,encoding='utf-8-sig' if name.endswith('.ps1') else 'utf-8')
    uv = tool(release['uv'],cache/'downloads','uv','uv.exe')
    lock_dir = compile_locks(uv,release,cache,args.refresh_locks)
    release['locks'] = {}
    for profile in (('runtime',) if msix else ('runtime','knowledge')):
        target = installer/(profile+'.lock')
        shutil.copyfile(lock_dir/target.name,target)
        if msix:
            # uv puts the build machine's absolute paths in its generated header.
            lines = target.read_text(encoding='utf-8').splitlines()
            target.write_text('\n'.join(line for line in lines if not line.startswith('#'))+'\n',encoding='utf-8')
        release['locks'][profile] = hashlib.sha256(target.read_bytes()).hexdigest()
    if app == 'mirror':
        # 独立投屏只带一部分源码：入口能走到的每个模块都得在包里，否则装得上、起不来
        # （2026-12-05 真机：config/settings.py 顶层 import 了 core.ai_module，装完一启动就 ModuleNotFoundError）
        runtime_lock = re.findall(r'^([A-Za-z0-9][A-Za-z0-9_.-]*)==', (installer/'runtime.lock').read_text(encoding='utf-8'), re.M)
        gaps = unshipped_dependencies(ROOT, 'mirror_main', [row['path'] for row in files], runtime_lock)
        if gaps:
            raise ValueError('独立投屏启动会用到的模块不在安装包里。补 tools/packaging/payload.py 的 mirror 清单'
                             '或 requirements-mirror.txt，或者去掉这条依赖：\n'+'\n'.join(gaps))
    release['files'] = files
    release['release_id'] = hashlib.sha256(json.dumps(release,sort_keys=True).encode()).hexdigest()
    (installer/'release.json').write_text(json.dumps(release,ensure_ascii=False,indent=2),encoding='utf-8')
    (installer/'release-id.txt').write_text(release['release_id'],encoding='utf-8')
    compile_launcher(payload, product)
    return release, uv


def compile_launcher(payload, product):
    compiler = Path(os.environ.get('WINDIR','C:/Windows'))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    if not compiler.is_file():
        raise ValueError('未发现 Windows .NET Framework 4.x C# 编译器：'+str(compiler))
    run([compiler,'/nologo','/target:winexe','/platform:x64','/reference:System.Windows.Forms.dll',
         '/codepage:65001',
         '/win32icon:'+str(payload/'app/assets/icon.ico'),'/out:'+str(payload/(product+'.exe')),SOURCE/'Launcher.cs'])


def exe_filename(product, version):
    return f'{product}-Setup-{version}-windows-x64.exe'


def default_exe_report(product):
    return ROOT/'dist'/(exe_filename(product, mobile_version()) + '.json')


def build_exe(args, directory, cache, release):
    product, app = release['product'], release['app']
    payload = directory/'payload'
    nsis = Path(args.makensis).resolve() if args.makensis else tool(release['nsis'],cache/'downloads','nsis','makensis.exe')
    name = exe_filename(product, release['version'])
    temporary = directory/name
    nsis_script = directory/'installer.nsi'
    nsis_script.write_text((SOURCE/'installer.nsi').read_text(encoding='utf-8'),encoding='utf-8-sig')
    # Pass defines as native argv; never interpolate untrusted paths into shell code.
    defines = ['/DAPP_ID='+product, '/DAPP_NAME='+product, '/DAPP_EXE='+product+'.exe']
    if app == 'mirror':
        defines.append('/DMIRROR_ONLY')
    run([nsis,'/V2',*defines,'/DVERSION='+release['version'],'/DSTAGE='+str(payload),'/DOUTPUT='+str(temporary),nsis_script])
    return temporary


def build(args):
    cache = ROOT/'.worknode/packaging'
    cache.mkdir(parents=True,exist_ok=True)
    msix = getattr(args, 'format', 'exe') == 'msix'
    workspace = Path(os.environ['LOCALAPPDATA'])/'WorkNodeBuild/msix' if msix else cache
    workspace.mkdir(parents=True,exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='release-',dir=workspace))
    release, uv = prepare_payload(args, cache, directory)
    output = Path(args.output_dir).resolve()
    output.mkdir(parents=True,exist_ok=True)
    if msix:
        from tools.packaging.msix import build_msix
        temporary = build_msix(directory, release, uv, args.signing_thumbprint)
        if 'store' not in release:
            shutil.copyfile(temporary.with_suffix('.cer'), output/temporary.with_suffix('.cer').name)
    else:
        temporary = build_exe(args, directory, cache, release)
    target = output/temporary.name
    shutil.copyfile(temporary,target)
    with target.open('rb') as package:
        digest = hashlib.file_digest(package, 'sha256').hexdigest()
    report = dict(installer=str(target),sha256=digest,
                  bytes=target.stat().st_size,files=len(release['files']),release_id=release['release_id'],
                  python=release['python'],version=release['version'],stage=str(directory/'payload'),
                  created_at=datetime.now(timezone.utc).isoformat())
    (output/(target.name+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('\n安装包已生成：'+str(target),flush=True)
    print('大小：'+str(round(report['bytes']/1024/1024,2))+' MB；SHA256：'+report['sha256'],flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--format', choices=('exe', 'msix'), default='exe')
    parser.add_argument('--store', action='store_true', help='使用合作伙伴中心的产品标识和商店版本号，仅用于主程序 MSIX')
    parser.add_argument('--signing-thumbprint', help='MSIX 签名证书指纹（当前用户个人证书库），默认使用本地测试证书')
    parser.add_argument('--app', choices=('worknode', 'mirror'), default='worknode', help='主程序或独立设备投屏')
    parser.add_argument('--version',help='覆盖默认发布版本，默认跟随 mobile/pubspec.yaml 的 Android 版本名')
    parser.add_argument('--output-dir',default=str(ROOT/'dist'))
    parser.add_argument('--index-url',help='安装时使用的 HTTPS PyPI 镜像')
    parser.add_argument('--makensis',help='可选：使用已有 NSIS 编译器')
    parser.add_argument('--refresh-locks',action='store_true',help='重新解析依赖，默认复用本次环境的已锁定结果')
    args = parser.parse_args()
    try:
        build(args)
    except (OSError,ValueError,subprocess.CalledProcessError) as exc:
        print('打包失败：'+str(exc),file=sys.stderr)
        return 1
    return 0
