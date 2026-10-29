"""Build a standalone bridge against an existing DevEco install, never the IDE UI."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import subprocess
import threading
import time
import uuid
import zipfile

from .models import MirrorError, MirrorOptions, read_packet
from .ownership import uitest_daemons

_COMPILE_LOCK = threading.Lock()
BRIDGE_SOURCE = Path(__file__).resolve().parents[3] / 'tools/device_bridge/HarmonyMirrorBridge.java'


def _bridge_sources():
    """Use one source inventory for dependency hashes, javac and cache checks."""
    sources = tuple(sorted(BRIDGE_SOURCE.parent.glob('*.java')))
    if BRIDGE_SOURCE not in sources:
        raise MirrorError('缺少 HarmonyOS 投屏桥接源码：' + str(BRIDGE_SOURCE))
    return sources


def bridge_paths(service, options: MirrorOptions, *, sources=None):
    sources = _bridge_sources() if sources is None else sources
    home = Path(options.deveco_home or service.tool('deveco_home')).resolve()
    bundled_java = home / ('jbr/bin/java.exe' if os.name == 'nt' else 'jbr/bin/java')
    java = Path(options.java_path or (str(bundled_java) if bundled_java.is_file()
                                    else service.tool('java'))).resolve()
    javac = java.with_name('javac.exe' if os.name == 'nt' else 'javac')
    if not java.is_file() or not javac.is_file():
        raise MirrorError('HarmonyOS 投屏需要包含 javac 的 JBR/JDK（21 或更高）；请配置 Java 路径')
    screen = home / 'plugins/screen-mirroring/lib'
    harmony = home / 'plugins/harmony/lib'
    if not list(screen.glob('hosScrcpy-*.jar')):
        raise MirrorError('此 DevEco 安装未包含 hosScrcpy 投屏组件：' + str(screen))
    # fastjson2 core is shipped in the IDE implementation JAR in this release.
    # These are library containers; no IntelliJ UI entry point is invoked.
    support = [home / 'lib' / x for x in ('intellij.libraries.guava.jar',
               'intellij.libraries.gson.jar', 'intellij.platform.ide.impl.jar')]
    if not harmony.is_dir() or any(not p.is_file() for p in support):
        raise MirrorError('DevEco 投屏依赖不完整，请选择完整 DevEco Studio 安装目录')
    stamp = hashlib.sha256(Path(__file__).read_bytes())
    for source in sources:
        stamp.update(source.name.encode('utf-8') + b'\0' + source.read_bytes() + b'\0')
    for path in [java, javac, *sorted(screen.glob('*.jar')), *sorted(harmony.glob('*.jar')), *support]:
        stat = path.stat()
        stamp.update(f'{path}:{stat.st_size}:{stat.st_mtime_ns}\n'.encode('utf-8'))
    base = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / '.cache'))) / 'WorkNode/device-bridge'
    cache = base / stamp.hexdigest()[:24]
    cache.mkdir(parents=True, exist_ok=True)
    # The vendor library carries stale unshaded gRPC ServiceLoader descriptors,
    # while this DevEco version ships grpc-netty-shaded. In IntelliJ the plugin
    # classloader masks the collision; in a plain JVM it is a fatal Error hidden
    # in the vendor executor. Keep bytecode/native resources unchanged in a local
    # runtime copy, and use the actual providers of grpc-netty-shaded instead.
    original = sorted(screen.glob('hosScrcpy-*.jar'))[-1]
    runtime = cache / 'hosScrcpy-runtime.jar'
    if not runtime.is_file():
        temp = runtime.with_name(runtime.name + '.' + uuid.uuid4().hex + '.tmp')
        try:
            with zipfile.ZipFile(original) as source, zipfile.ZipFile(temp, 'w', zipfile.ZIP_DEFLATED) as target:
                for item in source.infolist():
                    if item.filename.startswith('META-INF/services/io.grpc.'):
                        continue
                    target.writestr(item, source.read(item.filename))
            os.replace(temp, runtime)
        finally:
            temp.unlink(missing_ok=True)
    classpath = os.pathsep.join([str(runtime), str(harmony / '*'), *map(str, support)])
    return java, javac, classpath, cache


def compile_bridge(service, options: MirrorOptions, *, spawn=subprocess.Popen, cancelled=None):
    sources = _bridge_sources()
    java, javac, classpath, cache = bridge_paths(service, options, sources=sources)
    with _COMPILE_LOCK:
        if cancelled and cancelled.is_set():
            raise MirrorError('投屏启动已取消')
        marker = cache / '.compiled'
        # A marker alone cannot prove that all companion classes survived.
        classes = tuple(cache / (source.stem + '.class') for source in sources)
        if not marker.is_file() or not all(path.is_file() for path in classes):
            marker.unlink(missing_ok=True)
            cache.mkdir(parents=True, exist_ok=True)
            process = spawn([str(javac), '-J-Dfile.encoding=UTF-8',
                             '-J-Dstdout.encoding=UTF-8', '-J-Dstderr.encoding=UTF-8', '--release', '21',
                             '-encoding', 'UTF-8', '-cp', classpath, '-d', str(cache),
                             *map(str, sources)],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            deadline = time.monotonic() + 90
            while True:
                try:
                    stdout, stderr = process.communicate(timeout=0.25)
                    break
                except subprocess.TimeoutExpired:
                    if (cancelled and cancelled.is_set()) or time.monotonic() >= deadline:
                        process.kill()
                        process.communicate()
                        raise MirrorError('投屏启动已取消' if cancelled and cancelled.is_set()
                                          else '编译 HarmonyOS 投屏桥接超时')
            if process.returncode:
                detail = (stderr or stdout).decode('utf-8', errors='replace')[-6000:]
                raise MirrorError('编译 HarmonyOS 投屏桥接失败：' + detail)
            if not all(path.is_file() for path in classes):
                raise MirrorError('编译 HarmonyOS 投屏桥接未生成完整类文件，请重试')
            marker.write_text('21\n', encoding='ascii')
    return [str(java), '-Xmx384m', '--enable-native-access=ALL-UNNAMED', '-Djava.awt.headless=true',
            '-Dfile.encoding=UTF-8', '-cp', str(cache) + os.pathsep + classpath, 'HarmonyMirrorBridge']


def probe_harmony(service=None, options=None, timeout=30):
    """Compile and load JNI/classes only. Never enumerate or touch a device."""
    if service is None:
        from ..service import get_device_service
        service = get_device_service()
    opts = MirrorOptions.parse(options)
    command = compile_bridge(service, opts) + ['--probe']
    try:
        result = subprocess.run(command, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.PIPE, timeout=timeout,
                                creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    except subprocess.TimeoutExpired as exc:
        raise MirrorError('HarmonyOS 投屏依赖检查超时') from exc
    from io import BytesIO
    try:
        kind, status = read_packet(BytesIO(result.stdout))
        if kind == 1 and status.get('state') == 'probe_ok':
            return {'ok': True, 'message': status.get('message', ''), 'command': command,
                    'stderr': result.stderr.decode('utf-8', errors='replace')[-6000:]}
        raise MirrorError(status.get('message', '投屏依赖检查失败'))
    except (EOFError, MirrorError) as exc:
        detail = result.stderr.decode('utf-8', errors='replace')[-6000:]
        raise MirrorError(f'HarmonyOS 投屏依赖检查失败：{exc}\n{detail}') from exc


def assert_unoccupied(service, device):
    try:
        output = service.shell(device, ['ps', '-ef'], timeout=12)
    except RuntimeError as exc:
        if isinstance(exc.__cause__, subprocess.TimeoutExpired):
            raise MirrorError('设备 ' + device.serial + ' 的 HDC 命令通道无响应：'
                '检查 uitest 占用超时（12 秒）。设备列表显示已连接不代表命令可用；'
                '请确认设备已解锁、无线调试仍开启且连接端口未变化。'
                '若重新连接后仍超时，可在“HDC 恢复…”中手动重启本机 HDC 服务并重连。') from exc
        raise MirrorError('无法检查设备 uitest 占用：' + str(exc)) from exc
    if not output.strip() or '[Fail]' in output or '[Error]' in output:
        raise MirrorError('无法确认设备 uitest 占用状态，投屏未启动')
    daemons=uitest_daemons(output)
    if daemons:
        owner='；'.join(daemon.description for daemon in daemons[:3])
        raise MirrorError(f'设备 {device.serial} 的 UITest 正被占用：{owner}。'
                          '请等待或先停止对应测试/投屏，再启动 WorkNode 投屏。')
