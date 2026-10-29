"""Bounded SDK discovery and local, explicit tool-path overrides (no drive scan)."""
import json
import os
from pathlib import Path
import shutil
import threading
import re

from core.execution.environment import build_environment


def system_environment():
    """Refresh registry-backed Windows variables, including nested %VAR% values."""
    values = build_environment()
    if os.name == 'nt':
        lookup = {key.upper(): str(value) for key, value in values.items()}
        for _ in range(12):
            expanded = {key: re.sub(r'%([^%]+)%', lambda m: lookup.get(m[1].upper(), m[0]), value)
                        for key, value in lookup.items()}
            if expanded == lookup:
                break
            lookup = expanded
        return lookup
    return values


def deveco_homes(env=None):
    env = system_environment() if env is None else env
    roots = [Path(env[k]) for k in ('DEVECO_HOME', 'DEVECO_STUDIO_HOME', 'HOS_CLT_PATH') if env.get(k)]
    if env.get('DEVECO_SDK_HOME'):
        roots.append(Path(env['DEVECO_SDK_HOME']).parent)
    if os.name == 'nt':
        import winreg
        for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
            for view in (winreg.KEY_WOW64_64KEY, winreg.KEY_WOW64_32KEY):
                try:
                    with winreg.OpenKey(hive, r'SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall',
                                        0, winreg.KEY_READ | view) as key:
                        for index in range(winreg.QueryInfoKey(key)[0]):
                            try:
                                with winreg.OpenKey(key, winreg.EnumKey(key, index)) as entry:
                                    if 'DevEco Studio' in winreg.QueryValueEx(entry, 'DisplayName')[0]:
                                        roots.append(Path(winreg.QueryValueEx(entry, 'InstallLocation')[0]))
                            except OSError:
                                pass
                except OSError:
                    pass
    roots += [Path(env.get('PROGRAMFILES', env.get('ProgramFiles', 'C:/Program Files'))) / 'Huawei/DevEco Studio',
              Path('D:/ProgramData/DevEco Studio')]
    return list(dict.fromkeys(p.resolve() for p in roots if p.is_dir()))


def sdk_roots(env=None):
    env = system_environment() if env is None else env
    roots = [Path(env[k]) for k in ('DEVECO_SDK_HOME', 'HARMONY_SDK_HOME', 'OHOS_SDK_HOME') if env.get(k)]
    roots += [p / 'sdk' for p in deveco_homes(env)]
    return list(dict.fromkeys(p.resolve() for p in roots if p.is_dir()))


class ToolPaths:
    KEYS = ('adb', 'hdc', 'scrcpy', 'java', 'deveco_home', 'trace_processor', 'trace_streamer', 'hiperf')

    def __init__(self, path=None):
        base = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / '.config'))) / 'WorkNode'
        self.path = Path(path) if path else base / 'device-tools.json'
        self._lock = threading.RLock()
        self._values = {}
        self.reload()

    def reload(self):
        with self._lock:
            try:
                value = json.loads(self.path.read_text(encoding='utf-8'))
                self._values = {k: str(v) for k, v in value.items() if k in self.KEYS and isinstance(v, str)}
            except (OSError, ValueError, AttributeError):
                self._values = {}

    def overrides(self):
        with self._lock:
            return dict(self._values)

    def save(self, values):
        values = {k: str(v).strip() for k, v in values.items() if k in self.KEYS and str(v).strip()}
        for key, value in values.items():
            candidate = Path(value).expanduser()
            if not (candidate.is_dir() if key == 'deveco_home' else candidate.is_file()):
                raise ValueError(f'{key} 路径不存在：{value}')
        with self._lock:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            from uuid import uuid4
            temp = self.path.with_name(self.path.name + '.' + uuid4().hex + '.tmp')
            try:
                temp.write_text(json.dumps(values, ensure_ascii=False, indent=2), encoding='utf-8')
                os.replace(temp, self.path)
            finally:
                temp.unlink(missing_ok=True)
            self._values = values

    def resolve(self, key):
        key = {'android': 'adb', 'harmony': 'hdc'}.get(key, key)
        env = system_environment()
        with self._lock:
            explicit = self._values.get(key)
            home = self._values.get('deveco_home')
        homes = deveco_homes(env) + ([Path(home)] if home else [])
        if key == 'deveco_home' and homes:
            return str(homes[0])
        env_key = {'adb': 'WORKNODE_ADB', 'hdc': 'WORKNODE_HDC', 'scrcpy': 'WORKNODE_SCRCPY',
                   'java': 'WORKNODE_JAVA', 'trace_processor': 'WORKNODE_TRACE_PROCESSOR',
                   'trace_streamer': 'WORKNODE_TRACE_STREAMER', 'hiperf': 'WORKNODE_HIPERF'}.get(key)
        if env_key and env.get(env_key):
            candidate = Path(env[env_key]).expanduser()
            if candidate.is_file():
                return str(candidate.resolve())
            raise RuntimeError(f'{env_key} 路径不存在')
        direct = {'adb': ('ADB_PATH',), 'hdc': ('HDC_PATH',), 'scrcpy': ('SCRCPY_PATH',),
                  'trace_processor': ('TRACE_PROCESSOR_PATH',), 'trace_streamer': ('TRACE_STREAMER_PATH',)}
        for variable in direct.get(key, ()):
            if env.get(variable):
                candidate = Path(env[variable].strip('"'))
                if candidate.is_file():
                    return str(candidate.resolve())
        # Use the refreshed PATH, not the environment inherited when WorkNode started.
        found = shutil.which(key, path=env.get('PATH', '')) or (
            shutil.which('trace_processor_shell', path=env.get('PATH', '')) if key == 'trace_processor' else None)
        if found:
            return str(Path(found).resolve())
        suffix = '.exe' if os.name == 'nt' else ''
        candidates = []
        if key == 'hdc':
            for root in sdk_roots(env) + [p / 'sdk' for p in homes]:
                candidates += [root / ('default/openharmony/toolchains/hdc' + suffix),
                               root / ('default/hms/toolchains/hdc' + suffix), root / ('toolchains/hdc' + suffix)]
                candidates += list(root.glob('*/toolchains/hdc' + suffix))
        elif key == 'adb':
            roots = [Path(env[k]) for k in ('ANDROID_HOME', 'ANDROID_SDK_ROOT') if env.get(k)]
            roots += [Path(env.get('LOCALAPPDATA', str(Path.home()))) / 'Android/Sdk']
            candidates = [p / ('platform-tools/adb' + suffix) for p in roots]
        elif key == 'java':
            candidates = [Path(env[k]) / ('bin/java' + suffix) for k in ('JAVA_HOME', 'JDK_HOME') if env.get(k)]
            candidates += [p / ('jbr/bin/java' + suffix) for p in homes]
        elif key == 'trace_streamer':
            candidates = [p / ('tools/profiler/dic_server/trace_streamer' + suffix) for p in homes]
        elif key == 'scrcpy':
            candidates = [Path(env['SCRCPY_HOME']) / ('scrcpy' + suffix)] if env.get('SCRCPY_HOME') else []
            candidates += [Path(__file__).resolve().parents[2] / 'tools/scrcpy' / ('scrcpy' + suffix)]
        elif key == 'trace_processor':
            candidates = [Path(__file__).resolve().parents[2] / 'tools/perfetto' / ('trace_processor_shell' + suffix)]
        elif key == 'hiperf':
            candidates = [p / ('sdk/default/openharmony/toolchains/hiperf' + suffix) for p in homes]
        for candidate in candidates:
            if candidate.is_file():
                return str(candidate.resolve())
        if explicit:
            candidate = Path(explicit).expanduser()
            if candidate.is_dir() if key == 'deveco_home' else candidate.is_file():
                return str(candidate.resolve())
            raise RuntimeError(f'{key} 配置路径已失效：{explicit}')
        raise RuntimeError(f'系统环境变量中未发现 {key}；请检查 PATH / SDK 环境变量，或使用手动覆盖')
