"""Build a small NSIS installer; download tools locally and lock install-time dependencies."""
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


def build(args):
    if sys.platform != 'win32':
        raise ValueError('安装包目前支持在 Windows x64 上构建。')
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+(?:\.[0-9]+)?',args.version or '0.1.0'):
        raise ValueError('版本号需要采用 1.2.3 或 1.2.3.4 格式')
    release = json.loads((SOURCE/'release.json').read_text(encoding='utf-8'))
    app = getattr(args, 'app', 'worknode')
    product = 'WorkNodeMirror' if app == 'mirror' else 'WorkNode'
    release.update(app=app, product=product, entry_point='mirror_main.py' if app == 'mirror' else 'main.py')
    if args.version:
        release['version'] = args.version
    if args.index_url:
        if not args.index_url.startswith('https://'):
            raise ValueError('依赖下载地址必须使用 HTTPS')
        release['index_url'] = args.index_url
    cache = ROOT/'.worknode/packaging'
    cache.mkdir(parents=True,exist_ok=True)
    directory = Path(tempfile.mkdtemp(prefix='release-',dir=cache))
    payload = directory/'payload'
    print('收集发布资源（排除配置、会话、证书、个人技能库和开发依赖）...',flush=True)
    files = stage(ROOT,payload/'app',app)
    installer = payload/'installer'
    installer.mkdir(parents=True)
    (installer/'product.txt').write_text(product, encoding='utf-8')
    for name in ('install-runtime.ps1','launch.py','check_runtime.py'):
        # Windows PowerShell 5.1 needs a BOM for non-ASCII source text.
        text = (SOURCE/name).read_text(encoding='utf-8')
        (installer/name).write_text(text,encoding='utf-8-sig' if name.endswith('.ps1') else 'utf-8')
    uv = tool(release['uv'],cache/'downloads','uv','uv.exe')
    lock_dir = compile_locks(uv,release,cache,args.refresh_locks)
    release['locks'] = {}
    for profile in ('runtime','knowledge'):
        target = installer/(profile+'.lock')
        shutil.copyfile(lock_dir/target.name,target)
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
    compiler = Path(os.environ.get('WINDIR','C:/Windows'))/'Microsoft.NET/Framework64/v4.0.30319/csc.exe'
    if not compiler.is_file():
        raise ValueError('未发现 Windows .NET Framework 4.x C# 编译器：'+str(compiler))
    run([compiler,'/nologo','/target:winexe','/platform:x64','/reference:System.Windows.Forms.dll',
         '/codepage:65001',
         '/win32icon:'+str(payload/'app/assets/icon.ico'),'/out:'+str(payload/(product+'.exe')),SOURCE/'Launcher.cs'])
    nsis = Path(args.makensis).resolve() if args.makensis else tool(release['nsis'],cache/'downloads','nsis','makensis.exe')
    output = Path(args.output_dir).resolve()
    output.mkdir(parents=True,exist_ok=True)
    name = product+'-Setup-'+release['version']+'-windows-x64.exe'
    temporary = directory/name
    nsis_script = directory/'installer.nsi'
    nsis_script.write_text((SOURCE/'installer.nsi').read_text(encoding='utf-8'),encoding='utf-8-sig')
    # Pass defines as native argv; never interpolate untrusted paths into shell code.
    defines = ['/DAPP_ID='+product, '/DAPP_NAME='+product, '/DAPP_EXE='+product+'.exe']
    if app == 'mirror':
        defines.append('/DMIRROR_ONLY')
    run([nsis,'/V2',*defines,'/DVERSION='+release['version'],'/DSTAGE='+str(payload),'/DOUTPUT='+str(temporary),nsis_script])
    target = output/name
    shutil.copyfile(temporary,target)
    report = dict(installer=str(target),sha256=hashlib.sha256(target.read_bytes()).hexdigest(),
                  bytes=target.stat().st_size,files=len(files),release_id=release['release_id'],
                  python=release['python'],version=release['version'],stage=str(payload),
                  created_at=datetime.now(timezone.utc).isoformat())
    (output/(name+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print('\n安装包已生成：'+str(target),flush=True)
    print('大小：'+str(round(report['bytes']/1024/1024,2))+' MB；SHA256：'+report['sha256'],flush=True)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--app', choices=('worknode', 'mirror'), default='worknode', help='主程序或独立设备投屏')
    parser.add_argument('--version',help='发布版本，如 0.1.0')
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
