"""Bounded CLI discovery from live environment, PATH and selected directories."""
import os
import shutil
import sys
from pathlib import Path


def _candidates(root, name):
    package = 'deveco-code' if name == 'deveco' else 'deveco-cli'
    roots = (root / 'node_modules/@deveco' / package, root / '@deveco' / package,
             root / package, root)
    for base in roots:
        if name == 'devecocli':
            yield base / 'cli.js'
            yield base / 'bin/devecocli.exe'
            yield base / 'devecocli.exe'
        else:
            for relative in ('bin/deveco.exe', 'deveco.exe', 'bin/deveco', 'deveco'):
                yield base / relative


def _shebang(path):
    with path.open('rb') as stream:
        header = stream.readline(256)
    return header if header.startswith(b'#!') else b''


def _usable_entry(path, name):
    if not path.is_file():
        return False
    # npm publishes both a POSIX shell shim and a Node launcher named "deveco".
    # Resolve shims to package entries instead of passing shell syntax to Node.
    return path.name != name or not (header := _shebang(path)) or b'node' in header


def _entry(value, name):
    path = Path(str(value).strip('"')).expanduser().resolve()
    if path.is_dir():
        return next((item for item in _candidates(path, name) if _usable_entry(item, name)), None)
    if (os.name == 'nt' and path.suffix.lower() in ('.ps1', '.cmd', '.bat')) or (
            path.is_file() and path.name == name and not _usable_entry(path, name)):
        roots = [path.parent]
        if path.parent.name == '.bin':
            roots.append(path.parent.parent)
        return next((item for root in roots for item in _candidates(root, name) if _usable_entry(item, name)), None)
    return path if path.is_file() else None


def find_entry(name, configured=None, env=None):
    if env is None:
        from core.devices.tools import system_environment
        env = system_environment()
    if configured:
        entry = _entry(configured, name)
        if entry:
            return entry, '手动选择'
        raise RuntimeError('所选目录未找到 ' + name + ' 入口：' + str(configured))
    variables = ((name.upper() + '_CLI_PATH',)
                 + (('DEVECO_CODE_HOME',) if name == 'deveco' else ('DEVECO_CLI_HOME',)))
    for key in variables:
        if env.get(key):
            entry = _entry(env[key], name)
            if entry:
                return entry, '环境变量 ' + key
    found = shutil.which(name, path=env.get('PATH', ''))
    if found and (entry := _entry(found, name)):
        return entry, '系统 PATH'
    roots = []
    for key in ('NPM_CONFIG_PREFIX', 'npm_config_prefix'):
        if env.get(key):
            roots.append((Path(env[key]), 'npm 全局目录'))
    if env.get('APPDATA'):
        roots.append((Path(env['APPDATA']) / 'npm', 'npm 用户目录'))
    node = shutil.which('node', path=env.get('PATH', ''))
    if node:
        roots.append((Path(node).parent, 'Node.js 安装目录'))
    from core.integrations.agent_tool_host import managed_tools_directory
    roots.append((managed_tools_directory('deveco'), 'WorkNode 受管目录'))
    for root, source in roots:
        if entry := _entry(root, name):
            return entry, source
    raise RuntimeError('未找到 ' + name + '；请安装对应 CLI 并加入 PATH，或选择安装目录。')


def command(name, package=None, configured=None, env=None):
    if env is None:
        from core.devices.tools import system_environment
        env = system_environment()
    path, _ = find_entry(name, configured, env)
    if path.suffix.lower() == '.py':
        return [sys.executable, '-X', 'utf8', str(path)]
    script = path.suffix.lower() in ('.js', '.mjs')
    if path.name == 'deveco':
        script = b'node' in _shebang(path)
    if script:
        node = shutil.which('node', path=env.get('PATH', ''))
        if not node:
            raise RuntimeError('DevEco npm 入口需要 Node.js 22 或更新版本。')
        return [node, str(path)]
    return [str(path)]


def agent_command(configured=None, env=None):
    return command('deveco', configured=configured, env=env)


def tool_command(configured=None, env=None):
    return command('devecocli', configured=configured, env=env)
