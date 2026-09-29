"""外部静态分析工具的注册表、检测、安装与运行。

ruff/mypy/pylint 经 pip（aliyun 镜像）一键安装进应用 venv；shellcheck 在
Windows 上不随 pip 走，只做检测 + 指引。解析器是纯函数（罐头输出可单测）；
run_tool 逐文件运行、≤100 文件、≤1MB，对齐 skill_authoring 的附件上限。
"""
from dataclasses import dataclass, field
import re
import shutil
import subprocess
import sys

from core.skill_authoring import _walk_attachments

ALIYUN_MIRROR = 'https://mirrors.aliyun.com/pypi/simple/'

MAX_FILES = 100
MAX_BYTES = 1_000_000


# ---------------------------------------------------------------- 解析器（纯函数）

def _finding(file, line, code, message):
    return {'file': file, 'line': int(line or 0), 'code': str(code or ''), 'message': str(message or '')}


def parse_ruff(text):
    """ruff 默认格式：``run.py:12:5: F821 [*] Undefined name 'x'``。"""
    findings = []
    for line in (text or '').splitlines():
        match = re.match(r'^(.+?):(\d+):\d+: ([A-Z]+\d+) (?:\[\*\] )?(.*)$', line.strip())
        if match:
            findings.append(_finding(match[1], match[2], match[3], match[4]))
    return findings


def parse_mypy(text):
    """mypy：``run.py:12: error: Unsupported operand  [operator]``。"""
    findings = []
    for line in (text or '').splitlines():
        match = re.match(r'^(.+?):(\d+): (?:error|warning|note): (.*?)(?:\s+\[([a-z-]+)\])?$', line.strip())
        if match:
            findings.append(_finding(match[1], match[2], match[4] or '', match[3]))
    return findings


def parse_pylint(text):
    """pylint --msg-template：``run.py:12: C0301: Line too long``。"""
    findings = []
    for line in (text or '').splitlines():
        match = re.match(r'^(.+?):(\d+): ([A-Z]\d+): (.*)$', line.strip())
        if match:
            findings.append(_finding(match[1], match[2], match[3], match[4]))
    return findings


def parse_shellcheck(text):
    """shellcheck --format=gcc：``run.sh:2:6: warning: Quote ... [SC2086]``。"""
    findings = []
    for line in (text or '').splitlines():
        match = re.match(r'^(.+?):(\d+):\d+: (?:error|warning|note): (.*?)(?: \[(SC\d+)\])?$', line.strip())
        if match:
            findings.append(_finding(match[1], match[2], match[4] or '', match[3]))
    return findings


# ---------------------------------------------------------------- 注册表

@dataclass
class ToolSpec:
    key: str
    display: str
    which_names: tuple
    file_suffixes: tuple
    version_args: tuple
    file_args: tuple
    parse: object = field(default=None)
    pip_package: str = ''      # 空 = 不能 pip 安装（只有指引）
    install_hint: str = ''


TOOLS = {
    'ruff': ToolSpec('ruff', 'ruff', ('ruff',), ('.py',), ('--version',),
                     ('check', '--no-cache', '--exit-zero'), parse_ruff, 'ruff'),
    'mypy': ToolSpec('mypy', 'mypy', ('mypy',), ('.py',), ('--version',),
                     ('--no-incremental', '--no-error-summary', '--no-pretty'), parse_mypy, 'mypy'),
    'pylint': ToolSpec('pylint', 'pylint', ('pylint',), ('.py',), ('--version',),
                       ('--score=n', "--msg-template={path}:{line}:{msg_id}: {msg}"), parse_pylint, 'pylint'),
    'shellcheck': ToolSpec('shellcheck', 'shellcheck', ('shellcheck',), ('.sh',), ('--version',),
                           ('--format=gcc',), parse_shellcheck, '',
                           'Windows 无官方 pip 包：可用 winget install shellcheck、scoop install shellcheck，'
                           '或从 https://github.com/koalaman/shellcheck/releases 下载后加入 PATH'),
}


def _find_exe(spec):
    for name in spec.which_names:
        exe = shutil.which(name)
        if exe:
            return exe
    return None


def detect_tools():
    """逐工具探测安装与版本，返回 {key: 版本行 | None}；探测失败按未安装处理。"""
    result = {}
    for key, spec in TOOLS.items():
        version = None
        exe = _find_exe(spec)
        if exe:
            try:
                proc = subprocess.run([exe, *spec.version_args], capture_output=True, text=True,
                                      timeout=10, encoding='utf-8', errors='replace')
                lines = [ln.strip() for ln in (proc.stdout or '').splitlines()
                         + (proc.stderr or '').splitlines() if ln.strip()]
                version = lines[0][:60] if lines else ''
            except (OSError, subprocess.SubprocessError):
                version = None
        result[key] = version
    return result


def pip_install_argv(package):
    """一键安装的精确命令行：应用 venv 的 python -m pip + aliyun 镜像。"""
    return [sys.executable, '-m', 'pip', 'install', package, '--index-url', ALIYUN_MIRROR]


def pip_install(package, timeout=600):
    """同步安装，返回 (ok, 输出摘要)；任何异常都转成 (False, 文本)，绝不抛。"""
    try:
        proc = subprocess.run(pip_install_argv(package), capture_output=True, text=True,
                              timeout=timeout, encoding='utf-8', errors='replace')
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f'安装失败：{exc}'
    output = ((proc.stdout or '') + (proc.stderr or '')).strip()
    return proc.returncode == 0, output[-1500:] if output else f'退出码 {proc.returncode}'


def run_tool(key, folder, timeout=60):
    """对技能目录逐文件运行一个外部工具，返回 (findings, note)。

    findings = [{file(相对路径), line, code, message}]，交给
    core.skill_issues.findings_to_issues 映射成 Issue。
    """
    spec = TOOLS.get(key)
    if spec is None:
        return [], f'未知工具：{key}'
    exe = _find_exe(spec)
    if not exe:
        return [], f'{spec.display} 未安装，已跳过'
    findings, notes, count = [], [], 0
    for path in _walk_attachments(folder, suffixes=spec.file_suffixes):
        if count >= MAX_FILES:
            notes.append(f'最多检查 {MAX_FILES} 个文件，其余未检查')
            break
        if path.stat().st_size > MAX_BYTES:
            notes.append(f'文件超过 1 MB，未检查：{path.name}')
            continue
        rel = path.relative_to(folder).as_posix()
        try:
            proc = subprocess.run([exe, *spec.file_args, rel], cwd=str(folder), capture_output=True,
                                  text=True, timeout=timeout, encoding='utf-8', errors='replace')
        except subprocess.TimeoutExpired:
            notes.append(f'{rel} 检查超时，已跳过')
            continue
        except OSError as exc:
            notes.append(f'{rel} 无法运行 {spec.display}：{exc}')
            continue
        findings.extend(spec.parse((proc.stdout or '') + '\n' + (proc.stderr or '')))
        count += 1
    return findings, '\n'.join(notes)
