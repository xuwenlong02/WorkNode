# -*- coding: utf-8 -*-
"""core/skill_external_tools 验证：解析器罐头文本/注册表/argv/检测/运行守卫。

纯 Python 零 Qt；subprocess 与 which 全部打桩，绝不真装真跑。
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from core import skill_external_tools as et

CHECKS = []


def check(label, cond):
    CHECKS.append((label, bool(cond)))


class FakeProc:
    def __init__(self, stdout='', stderr='', returncode=0):
        self.stdout = stdout
        self.stderr = stderr
        self.returncode = returncode


def main():
    # ---------------------------------------------------------------- §1 解析器罐头文本
    found = et.parse_ruff(
        'run.py:12:5: F821 Undefined name \'x\'\n'
        'a.py:1:1: F401 [*] \'os\' imported but unused\n'
        'warn.py:3:9: E501 Line too long\n'
        'junk line\n'
        'no-code.py:1:1: plain message\n')
    check('§1 ruff 三条命中', len(found) == 3)
    check('§1 ruff [*] 剥离', found[1]['message'] == "'os' imported but unused" and found[1]['code'] == 'F401')
    check('§1 ruff 字段', found[0] == {'file': 'run.py', 'line': 12, 'code': 'F821', 'message': "Undefined name 'x'"})

    found = et.parse_mypy(
        'run.py:12: error: Unsupported operand types  [operator]\n'
        'b.py:3: warning: Unused "type: ignore"\n'
        'c.py:7: note: Use --python-version\n'
        'Found 2 errors in 2 files (checked 1 source file)\n')
    check('§1 mypy 三条命中且摘要行不计', len(found) == 3)
    check('§1 mypy 提取 code', found[0]['code'] == 'operator')
    check('§1 mypy 无 code 时 message 完整', found[1]['message'].startswith('Unused') and found[1]['code'] == '')

    found = et.parse_pylint('run.py:12: C0301: Line too long (120/100)\nd.py:9: E1101: no-member\nnoise\n')
    check('§1 pylint 两条命中', len(found) == 2 and found[0]['code'] == 'C0301')

    found = et.parse_shellcheck('run.sh:2:6: warning: Quote to prevent word splitting [SC2086]\n'
                                'x.sh:5:1: error: Couldn\'t parse [SC1073]\nnoise\n')
    check('§1 shellcheck 两条命中', len(found) == 2 and found[0]['code'] == 'SC2086')
    check('§1 空文本安全', all(p('') == [] for p in (et.parse_ruff, et.parse_mypy, et.parse_pylint, et.parse_shellcheck)))

    # ---------------------------------------------------------------- §2 注册表
    check('§2 四个工具齐备', set(et.TOOLS) == {'ruff', 'mypy', 'pylint', 'shellcheck'})
    pip_ok = [k for k, s in et.TOOLS.items() if s.pip_package]
    check('§2 三个可 pip 安装', sorted(pip_ok) == ['mypy', 'pylint', 'ruff'])
    check('§2 shellcheck 仅指引', et.TOOLS['shellcheck'].pip_package == ''
          and 'shellcheck' in et.TOOLS['shellcheck'].install_hint)
    check('§2 全部带解析器与文件参数', all(s.parse and s.file_args for s in et.TOOLS.values()))
    check('§2 python 工具只看 .py', all(s.file_suffixes == ('.py',) for k, s in et.TOOLS.items() if k != 'shellcheck'))

    # ---------------------------------------------------------------- §3 pip 安装命令
    argv = et.pip_install_argv('ruff')
    check('§3 argv 用应用 venv python', argv[0] == sys.executable and argv[1:4] == ['-m', 'pip', 'install'])
    check('§3 argv 带 aliyun 镜像', argv[4] == 'ruff' and argv[5:7] == ['--index-url', et.ALIYUN_MIRROR])

    # ---------------------------------------------------------------- §4 detect_tools（打桩）
    real_which, real_run = et._find_exe, et.subprocess.run
    try:
        et._find_exe = lambda spec: 'C:/fake/ruff.exe' if spec.key == 'ruff' else None
        et.subprocess.run = lambda *a, **k: FakeProc(stdout='ruff 0.4.8\n', stderr='')
        detected = et.detect_tools()
        check('§4 检出版本行', detected['ruff'] == 'ruff 0.4.8')
        check('§4 未安装 → None', detected['mypy'] is None and detected['shellcheck'] is None)

        et.subprocess.run = lambda *a, **k: (_ for _ in ()).throw(et.subprocess.TimeoutExpired('cmd', 1))
        detected = et.detect_tools()
        check('§4 探测超时 → None', detected['ruff'] is None)
    finally:
        et._find_exe, et.subprocess.run = real_which, real_run

    # ---------------------------------------------------------------- §5 pip_install（打桩）
    calls = []

    def fake_run(argv, **kwargs):
        calls.append(argv)
        return FakeProc(stdout='Collecting ruff\n', stderr='', returncode=0)

    try:
        et.subprocess.run = fake_run
        ok, note = et.pip_install('ruff')
        check('§5 安装成功 ok', ok and 'Collecting' in note)
        check('§5 安装走 pip_install_argv', calls[0] == et.pip_install_argv('ruff'))
        et.subprocess.run = lambda argv, **k: FakeProc(stdout='', stderr='network unreachable ' * 200, returncode=1)
        ok2, note2 = et.pip_install('ruff')
        check('§5 失败带输出尾部不裸退出码', not ok2 and len(note2) <= 1500 and 'network' in note2)
        et.subprocess.run = lambda argv, **k: (_ for _ in ()).throw(OSError('boom'))
        ok3, note3 = et.pip_install('ruff')
        check('§5 异常转文本不抛', not ok3 and 'boom' in note3)
    finally:
        et.subprocess.run = real_run

    # ---------------------------------------------------------------- §6 run_tool 守卫（打桩运行）
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp) / 'sample'
        folder.mkdir()
        (folder / 'SKILL.md').write_text('---\nname: sample\n---\n正文', encoding='utf-8')
        (folder / 'run.py').write_text('x = undefined_name\n', encoding='utf-8')
        (folder / 'sub').mkdir()
        (folder / 'sub' / 'deep.py').write_text('y = 1\n', encoding='utf-8')

        # 未安装分支打桩 _find_exe（勿真依赖环境：本机 venv 装了 ruff/mypy/pylint，
        # 脚本契约是「subprocess 与 which 全部打桩，绝不真装真跑」）
        real_find = et._find_exe
        et._find_exe = lambda spec: None
        try:
            findings, note = et.run_tool('ruff', folder)
        finally:
            et._find_exe = real_find
        check('§6 未安装 → 跳过 note（打桩 _find_exe，环境无关）',
              findings == [] and '未安装' in note)
        check('§6 未知工具 note', '未知工具' in et.run_tool('nope', folder)[1])

        captured = []

        def fake_run_files(argv, **kwargs):
            captured.append((argv, kwargs.get('cwd')))
            return FakeProc(stdout=f'{argv[-1]}:12:1: F821 Undefined name\n')

        try:
            et._find_exe = lambda spec: 'C:/fake/ruff.exe'
            et.subprocess.run = fake_run_files
            findings, note = et.run_tool('ruff', folder)
            check('§6 findings 相对路径', {f['file'] for f in findings} == {'run.py', 'sub/deep.py'})
            check('§6 cwd 钉在技能目录', all(str(cwd) == str(folder) for _, cwd in captured))
            check('§6 干净运行 note 空', note == '')

            empty = Path(tmp) / 'empty-skill'
            empty.mkdir()
            (empty / 'SKILL.md').write_text('x', encoding='utf-8')
            findings, note = et.run_tool('ruff', empty)
            check('§6 无附件 → 空发现', findings == [] and note == '')

            # 上限守卫：105 个 .py
            bulk = Path(tmp) / 'bulk'
            bulk.mkdir()
            for i in range(105):
                (bulk / f'f{i:03d}.py').write_text('x = 1\n', encoding='utf-8')
            _, note = et.run_tool('ruff', bulk)
            check('§6 超 100 文件截断 note', '最多检查 100' in note and len(captured) >= 100)

            # 大文件跳过
            big = Path(tmp) / 'big'
            big.mkdir()
            (big / 'huge.py').write_text('x = 1\n' + '# ' * 600_000, encoding='utf-8')
            _, note = et.run_tool('ruff', big)
            check('§6 超 1MB 跳过 note', '超过 1 MB' in note)

            # 超时与运行失败不炸
            et.subprocess.run = lambda argv, **k: (_ for _ in ()).throw(et.subprocess.TimeoutExpired('cmd', 1))
            findings, note = et.run_tool('ruff', folder)
            check('§6 超时转 note', findings == [] and '超时' in note)
        finally:
            et._find_exe, et.subprocess.run = real_which, real_run

    failed = [label for label, ok in CHECKS if not ok]
    for label, ok in CHECKS:
        if not ok:
            print('FAIL', label)
    print(f'scripts_verify_skill_external_tools: {len(CHECKS) - len(failed)}/{len(CHECKS)} 项通过')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
