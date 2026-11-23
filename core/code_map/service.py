"""Project scope, isolated analyzer runtime, cancellation and snapshot persistence."""
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from config.runtime_paths import state_dir
from core.ai_module.project_context import normalize_context, resolve_path

from .languages import LANGUAGES, UNSUPPORTED

SKIP = {'.git','.worknode','.venv','venv','node_modules','__pycache__','dist','build','target','.idea','.gradle','vendor'}
APP_ROOT = Path(__file__).resolve().parents[2]
RUNTIME = state_dir()/'code-map-runtime'
_INSTALL_LOCK = threading.Lock()


def code_roots(project):
    from core.ai_module.ai_config import load_config
    project = Path(project).resolve()
    context = normalize_context(load_config(str(project)).project_context or {})
    roots = sorted({resolve_path(project, raw) for raw in context.get('code_roots', []) or ['.']}, key=lambda path: (len(path.parts),str(path)))
    minimal = []
    for path in roots:
        if not path.is_dir():
            raise ValueError('代码关注目录不存在：'+str(path))
        if not any(path.is_relative_to(parent) for parent in minimal):
            minimal.append(path)
    return minimal


def discover(project, roots):
    import pathspec
    files, unsupported = {}, []
    for root in roots:
        workspace = Path(project).resolve() if root.is_relative_to(Path(project).resolve()) else root
        ignore = workspace/'.gitignore'
        spec = pathspec.GitIgnoreSpec.from_lines(ignore.read_text(encoding='utf-8', errors='replace').splitlines() if ignore.is_file() else [])
        for directory, dirs, names in os.walk(root, followlinks=False):
            dirs[:] = [name for name in dirs if name not in SKIP and not (Path(directory)/name).is_symlink()
                       and not spec.match_file((Path(directory)/name).relative_to(workspace).as_posix()+'/')]
            for name in names:
                path = Path(directory)/name
                if path.is_symlink() or not path.resolve().is_relative_to(root) or spec.match_file(path.relative_to(workspace).as_posix()):
                    continue
                extension = path.suffix.lower()
                if extension in LANGUAGES:
                    files[str(path)] = {'workspace': str(workspace), 'language': LANGUAGES[extension]}
                elif extension in UNSUPPORTED:
                    unsupported.append(str(path))
                if len(files)>10000:
                    raise ValueError('关注目录超过 10000 个源码文件，请在项目配置中缩小范围。')
    return files, unsupported


def _stop(process):
    if process.poll() is None:
        if os.name=='nt':
            subprocess.run(['taskkill','/PID',str(process.pid),'/T','/F'], capture_output=True, check=False, creationflags=subprocess.CREATE_NO_WINDOW)
        else:
            os.killpg(process.pid, signal.SIGTERM)
        process.wait(timeout=15)


def _run(args, cwd, cancel, timeout, progress=None):
    with tempfile.TemporaryDirectory(prefix='worknode-map-process-') as folder:
        return _run_logged(args,cwd,cancel,timeout,progress,Path(folder)/'process.log')


def _run_logged(args,cwd,cancel,timeout,progress,path):
    # Separate handles prevent the reader's seek from moving the child's write cursor.
    with path.open('wb') as writer, path.open('rb') as log:
        env = dict(os.environ, PYTHONUTF8='1', PYTHONIOENCODING='utf-8')
        env['PATH'] = str(Path(args[0]).parent)+os.pathsep+env.get('PATH','')
        process = subprocess.Popen([str(arg) for arg in args], cwd=str(cwd), stdout=writer, stderr=writer,
            env=env,
            **({'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {'start_new_session':True}))
        started, position = time.monotonic(), 0
        try:
            while process.poll() is None:
                if cancel.is_set():
                    raise ValueError('已停止代码地图分析。')
                if time.monotonic()-started>timeout:
                    raise ValueError('分析超时，请缩小关注目录，或检查语言服务运行环境。')
                if progress:
                    log.seek(position)
                    chunk = log.read().decode('utf-8', errors='replace')
                    position = log.tell()
                    for line in chunk.splitlines():
                        if line.startswith('WORKNODE_PROGRESS '):
                            progress(line[len('WORKNODE_PROGRESS '):])
                time.sleep(.2)
            log.seek(max(0,path.stat().st_size-12000))
            tail = log.read().decode('utf-8', errors='replace')
            if process.returncode:
                raise ValueError('语言服务执行失败：'+tail)
            return tail
        finally:
            _stop(process)


def runtime_python():
    return RUNTIME/('Scripts/python.exe' if os.name=='nt' else 'bin/python')


def ensure_runtime(cancel, progress):
    with _INSTALL_LOCK:
        python = runtime_python()
        marker = RUNTIME/'worknode-ready-0.1.1'
        if python.is_file() and marker.is_file():
            return python
        progress('首次准备独立语言分析环境（multilspy 0.1.1），正在下载依赖…')
        if not python.is_file():
            _run([sys.executable,'-m','venv',RUNTIME], APP_ROOT,cancel,180)
        _run([python,'-m','pip','install','--disable-pip-version-check','multilspy==0.1.1'], APP_ROOT,cancel,600)
        marker.write_text('multilspy==0.1.1\n', encoding='utf-8')
        return python


def ensure_ark_runtime(cancel,progress):
    runtime = RUNTIME/'arkts'
    package = runtime/'node_modules'/'arkanalyzer'/'package.json'
    with _INSTALL_LOCK:
        if not shutil.which('node'):
            raise ValueError('ArkTS 分析需要安装 Node.js。')
        if package.is_file() and (package.parent/'lib'/'index.js').is_file() and json.loads(package.read_text(encoding='utf-8')).get('version')=='1.0.95':
            return runtime
        node,npm = shutil.which('node'),shutil.which('npm')
        if not node or not npm:
            raise ValueError('ArkTS 分析需要安装 Node.js / npm。')
        npm_path = Path(npm).resolve()
        npm_cli = npm_path if npm_path.suffix=='.js' else npm_path.parent/'node_modules'/'npm'/'bin'/'npm-cli.js'
        if not npm_cli.is_file():
            raise ValueError('未找到 npm-cli.js，请检查 Node.js/npm 安装。')
        progress('首次准备 ArkTS 独立分析环境：下载 ArkAnalyzer 1.0.95…')
        _run([node,npm_cli,'install','--prefix',runtime,'--no-package-lock','--ignore-scripts',
              '--no-audit','arkanalyzer@1.0.95'],APP_ROOT,cancel,600)
        return runtime


def add_arkts(snapshot,files,folder,cancel,progress):
    workspaces = sorted({info['workspace'] for info in files.values() if info['language']=='arkts'})
    for index,workspace in enumerate(workspaces):
        paths = [file for file,info in files.items() if info['workspace']==workspace and info['language']=='arkts']
        report = {'language': 'arkts','workspace': workspace,'files': len(paths),'indexed_files': 0,'symbols': 0,
                      'failed_queries': 0,'status': 'failed','error': ''}
        snapshot['coverage'].append(report)
        try:
            runtime = ensure_ark_runtime(cancel,progress)
            job,output = Path(folder)/f'arkts-{index}.json',Path(folder)/f'arkts-{index}-result.json'
            context = [file for file,info in files.items() if info['workspace']==workspace and info['language'] in ('arkts','typescript')]
            job.write_text(json.dumps({'runtime': str(runtime),'workspace': workspace,'files': paths,'context': context,'output': str(output)},
                                     ensure_ascii=False),encoding='utf-8')
            progress('ArkAnalyzer：分析 ArkTS 类型、结构体、方法和调用关系…')
            _run([shutil.which('node'),APP_ROOT/'core'/'code_map'/'arkts.cjs',job],folder,cancel,600)
            result = json.loads(output.read_text(encoding='utf-8'))
            snapshot['nodes'].extend(result['nodes'])
            snapshot['edges'].extend(result['edges'])
            snapshot['diagnostics'].extend(result['diagnostics'])
            snapshot['symbols'] += result['symbols']
            snapshot['languages']['arkts'] = snapshot['languages'].get('arkts',0)+result['symbols']
            for key in ('indexed_files','symbols','status'):
                report[key] = result[key]
            report['failed_queries'] = len(result['diagnostics'])
        except (ValueError,OSError) as exc:
            if cancel.is_set():
                raise
            report['error'] = str(exc)[:1000]
            snapshot['diagnostics'].append('ArkTS 分析失败：'+report['error'])


def cache_path(project):
    return Path(project)/'.worknode'/'map'/'snapshot.json'


def fingerprint(files, roots):
    digest = hashlib.sha256(json.dumps([str(root) for root in roots]).encode())
    for file in sorted(files):
        digest.update(file.encode())
        digest.update(Path(file).read_bytes())
    return digest.hexdigest()


def analyze_files(project, files, roots, cancel, progress=lambda text: None):
    """Extract facts only for the requested region, without replacing its AI architecture."""
    project = str(Path(project).resolve())
    unsupported = [path for path, info in files.items() if info['language'] == 'unsupported']
    files = {path: info for path, info in files.items() if info['language'] != 'unsupported'}
    with tempfile.TemporaryDirectory(prefix='worknode-code-map-') as folder:
        job, output = Path(folder)/'job.json', Path(folder)/'result.json'
        job.write_text(json.dumps({'project': project,'roots': [str(root) for root in roots],'files': files,
            'unsupported': unsupported,'output': str(output)},ensure_ascii=False), encoding='utf-8')
        if any(info['language'] != 'arkts' for info in files.values()):
            try:
                python = ensure_runtime(cancel, progress)
                _run([python,'-m','core.code_map.worker',job], APP_ROOT,cancel,1800,progress)
                snapshot = json.loads(output.read_text(encoding='utf-8'))
            except (ValueError, OSError) as error:
                if cancel.is_set():
                    raise
                coverage = []
                for language in sorted({info['language'] for info in files.values()} - {'arkts'}):
                    coverage.append(dict(language=language, files=sum(info['language']==language for info in files.values()),
                                         indexed_files=0, symbols=0, failed_queries=0, status='failed', error=str(error)))
                snapshot = dict(nodes=[], edges=[], coverage=coverage, diagnostics=[str(error)], symbols=0, languages={})
        else:
            snapshot = dict(nodes=[], edges=[], coverage=[], diagnostics=[], symbols=0, languages={})
        add_arkts(snapshot,files,folder,cancel,progress)
    snapshot['unsupported'] = unsupported
    return snapshot


def build_map(project, cancel, progress=lambda text: None):
    """Explicit language-engine verification; the UI builds an AI architecture instead."""
    project = str(Path(project).resolve())
    roots = code_roots(project)
    files, unsupported = discover(project, roots)
    if not files:
        raise ValueError('所选目录没有已接入分析服务的源码文件。')
    before = fingerprint(files, roots)
    snapshot = analyze_files(project, files, roots, cancel, progress)
    snapshot.update(project=project, roots=[str(root) for root in roots], files=len(files), unsupported=unsupported)
    after_files, after_unsupported = discover(project, roots)
    if before!=fingerprint(after_files, roots) or after_unsupported!=unsupported:
        raise ValueError('分析期间源码发生变化，请重新建立地图；本次结果未替换原地图。')
    if not snapshot.get('symbols'):
        raise ValueError('语言服务未成功返回符号：'+'；'.join(snapshot.get('diagnostics', []))[:4000])
    snapshot['fingerprint'] = before
    target = cache_path(project).with_name('lsp-snapshot.json')
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode='w', encoding='utf-8', dir=target.parent, suffix='.tmp', delete=False) as stream:
        temporary = Path(stream.name)
        json.dump(snapshot, stream, ensure_ascii=False)
    try:
        os.replace(temporary, target)
    finally:
        temporary.unlink(missing_ok=True)
    return snapshot


def load_map(project):
    path = cache_path(project)
    if not path.is_file():
        return None
    snapshot = json.loads(path.read_text(encoding='utf-8'))
    if snapshot.get('version') != 3:
        raise ValueError('旧地图不含 AI 架构与固定布局，请重新建立地图。')
    from .architecture import inventory
    current = inventory(project)
    snapshot['stale'] = snapshot.get('fingerprint') != current['fingerprint']
    geometry_path = path.with_name('geometry.json')
    if geometry_path.is_file():
        geometry = json.loads(geometry_path.read_text(encoding='utf-8'))
        if geometry.get('map_id') == snapshot.get('map_id'):
            snapshot['geometry'] = geometry.get('bounds', {})
    return snapshot
