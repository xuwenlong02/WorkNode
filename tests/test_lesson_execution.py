"""Lesson parameters must reach the commands registered for execution."""
from pathlib import Path
import os
import re
import tempfile
import unittest

from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.params import format_fence_info
from core.md_plugins.lesson import (
    expand_lesson_template, lesson_description, lesson_entry, lesson_variables, list_lessons,
)


class LessonExecutionTests(unittest.TestCase):
    def test_tagged_shortcuts_use_registered_commands_and_keep_occurrences_separate(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'quick.md').write_text(
                '```powershell { tag: "更新依赖" }\nWrite-Output "{{project}}"\n```\n\n'
                '```powershell\nWrite-Output hidden\n```\n\n'
                '```gitbash { tag: "编译 <&>" }\necho build\n```', encoding='utf-8')
            ctx = PluginContext(project_path='E:/base', lesson_path=root)
            html = render_markdown('```powershell\nWrite-Output unrelated\n```\n\n'
                '```lesson { name: quick, param: "E:/first app" }\n```\n\n'
                '```lesson { name: quick, param: "E:/second app" }\n```', ctx)
            headers = re.findall(r'<span class="lesson-title">.*?</summary>', html, re.S)
            self.assertEqual(len(headers), 2)
            self.assertEqual([re.findall(r'data-command-index="(\d+)"', header) for header in headers],
                             [['1', '3'], ['4', '6']])
            self.assertTrue(all('编译 &lt;&amp;&gt;' in header for header in headers))
            self.assertTrue(all('event.preventDefault()' in header for header in headers))
            self.assertNotIn('<details open', html)
            self.assertEqual(ctx.code_blocks[1]['code'], 'Write-Output "E:/first app"')
            self.assertEqual(ctx.code_blocks[4]['code'], 'Write-Output "E:/second app"')
            self.assertNotEqual(ctx.code_blocks[1]['lesson_owner'], ctx.code_blocks[4]['lesson_owner'])

    def test_nested_lessons_own_their_own_shortcuts(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, 'outer.md').write_text(
                '```powershell { tag: "外层命令" }\nWrite-Output outer\n```\n\n'
                '```lesson { name: inner }\n```', encoding='utf-8')
            Path(root, 'inner.md').write_text('```wsl { tag: "内层命令" }\necho inner\n```', encoding='utf-8')
            html, _ = self.render_lesson(root, name='outer')
            headers = re.findall(r'<span class="lesson-title">.*?</summary>', html, re.S)
            self.assertEqual(len(headers), 2)
            self.assertIn('外层命令', headers[0])
            self.assertNotIn('内层命令', headers[0])
            self.assertIn('内层命令', headers[1])
            self.assertNotIn('外层命令', headers[1])

    def test_invalid_tag_does_not_register_an_executable_command(self):
        for value in ('true', '["a", "b"]', '""'):
            with self.subTest(value=value):
                ctx = PluginContext()
                html = render_markdown('```powershell { tag: '+value+' }\nWrite-Output no\n```', ctx)
                self.assertIn('plugin-syntax-error', html)
                self.assertEqual(ctx.code_blocks, [])
    def test_template_variables_are_ordered_deduplicated_and_skip_automatic_directory(self):
        content = ('{{lesson_dir}} {package_name} {{project}} {{device-id}} {package_name}\n'
                   'Write-Output "{{project}}"; @{name="demo"}; { x: 1 }; {$value}; {{not a key}}')
        self.assertEqual(lesson_variables(content), ('package_name', 'project', 'device-id'))
        self.assertEqual(lesson_variables('No variables here. {lesson_dir}'), ())
        # {{library_dir}}（经验库根目录）和 {{lesson_dir}} 一样由宿主提供，不是用户输入。
        self.assertEqual(lesson_variables('{{library_dir}} {lesson_dir} {{extra}}'), ('extra',))
        # ${NAME}（shell 风格）也是模板变量：交付件类 lesson 的命令正文用它。
        self.assertEqual(lesson_variables('git clone "${PROJECT_DIR}/${PROJECT_NAME}"'),
                         ('PROJECT_DIR', 'PROJECT_NAME'))

    def test_shell_style_variable_substitutes_whole_token_without_dollar_leftover(self):
        # 只匹配 {NAME} 会留下悬空 "$"：替换出的 "$openharmony_tpc_samples\ohos_rive"
        # 在 bash 双引号里又被 shell 当变量展开成空串——路径识别错乱的根源。
        source = 'git clone "${PROJECT_DIR}/${PROJECT_NAME}" "${PROJECT_DIR}/${PROJECT_NAME}_clean"'
        result = expand_lesson_template(
            source, lesson_file='example.md',
            parameters={'PROJECT_DIR': 'openharmony_tpc_samples\\ohos_rive',
                        'PROJECT_NAME': 'ohos_rive'})
        self.assertEqual(result,
                         'git clone "openharmony_tpc_samples/ohos_rive/ohos_rive" '
                         '"openharmony_tpc_samples/ohos_rive/ohos_rive_clean"')
        self.assertNotIn('${', result)

    def test_unknown_shell_style_variable_stays_intact(self):
        # 不是模板变量的 ${NAME}（未提供参数）必须原样保留——那是合法的 shell 语法。
        source = 'echo "${HOME}" "$USER" {not-a-var}'
        self.assertEqual(expand_lesson_template(source, lesson_file='example.md'), source)

    def test_host_supplied_values_keep_native_separators(self):
        # \→/ 归一只作用于用户填写的参数；宿主注入的 project 默认值（含反斜杠的
        # 绝对路径）保持逐字原样。
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            (directory / 'example.md').write_text("```powershell\n{{project}}\n```", encoding='utf-8')
            ctx = PluginContext(project_path=str(directory), lesson_path=str(directory))
            html = render_markdown(f"```{format_fence_info('lesson', dict(name='example'))}\n```", ctx)
            self.assertNotIn('plugin-syntax-error', html)
            self.assertEqual(ctx.code_blocks[0]['code'], str(directory))

    def test_deliverable_lesson_shell_variables_reach_wsl_command(self):
        # 复现用户场景：交付件.md 里 PROJECT_DIR 填 Windows 相对路径（反斜杠），
        # 展开后 wsl 命令里必须是完整 posix 路径、不带悬空 $。
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            (directory / 'deliverable.md').write_text(
                '```wsl\ngit clone "${PROJECT_DIR}/${PROJECT_NAME}" "${PROJECT_DIR}/${PROJECT_NAME}_clean"\n```',
                encoding='utf-8')
            html, commands = self.render_lesson(
                directory, name='deliverable',
                PROJECT_DIR='openharmony_tpc_samples\\ohos_rive', PROJECT_NAME='ohos_rive')
            self.assertIn('onExecClicked', html)
            self.assertEqual(len(commands), 1)
            self.assertEqual(commands[0]['terminal'], 'wsl')
            self.assertEqual(commands[0]['code'],
                             'git clone "openharmony_tpc_samples/ohos_rive/ohos_rive" '
                             '"openharmony_tpc_samples/ohos_rive/ohos_rive_clean"')

    def test_build_mode_defaults_and_rejects_invalid_values(self):
        source = 'mode={{build_mode}}'
        for supplied, expected in ((None, 'debug'), ('', 'debug'), ('debug', 'debug'), ('release', 'release'), ('RELEASE', 'release')):
            with self.subTest(supplied=supplied):
                result = expand_lesson_template(source, lesson_file='example.md', parameters={'build_mode': supplied})
                self.assertEqual(result, 'mode=' + expected)
        with self.assertRaisesRegex(ValueError, 'debug 或 release'):
            expand_lesson_template(source, lesson_file='example.md', parameters={'build_mode': 'invalid'})

    def test_device_variable_defaults_to_empty_and_strips(self):
        # 2026-11-23 多设备支持：device 缺省空串（启动器对空 -Device 不转发，
        # 单设备行为不变），不留 {{device}} 悬空占位
        source = 'dev={{device}}'
        for supplied, expected in ((None, ''), ('', ''), ('  10.20.199.131:42099  ', '10.20.199.131:42099')):
            with self.subTest(supplied=supplied):
                result = expand_lesson_template(source, lesson_file='example.md', parameters={'device': supplied})
                self.assertEqual(result, 'dev=' + expected)

    def test_both_real_lessons_pass_device_to_device_touching_commands(self):
        directory = Path(__file__).resolve().parents[1] / 'externals/lessons'
        # 触设备的围栏（tag 或注释行定位）：deveco = 安装/云端全流程/云端签名；
        # flutter = 云端签名/安装/真机运行/集成测试
        expected = {
            'deveco-cli-build-sign-install': 3,
            'flutter_test': 4,
        }
        for name, count in expected.items():
            if not os.path.isfile(lesson_entry(str(directory), name)):
                self.skipTest('Optional external lesson library is not installed')
            for device in (None, '10.20.199.131:42099'):
                with self.subTest(name=name, device=device):
                    params = {} if device is None else dict(device=device)
                    _, commands = self.render_lesson(directory, name=name, **params)
                    device_commands = [c for c in commands if '$device = @' in c['code']]
                    self.assertEqual(len(device_commands), count,
                                     (name, [c.get('command', '')[:60] for c in commands]))
                    for command in device_commands:
                        # 设备参数按「有值才加进参数表」交给启动器：-Device $device 在留空时
                        # 会丢掉空值，启动器收到没有值的 -Device（2026-12-11 真机）
                        self.assertIn("@('-Device', $device)", command['code'])
                        self.assertIn('@deviceArgs', command['code'])
                        self.assertNotIn('-Device $device', command['code'])
                        self.assertNotIn('{{device}}', command['code'])
                        self.assertIn("$device = @'\n" + (device or '') + "\n'@", command['code'])
                    for command in commands:
                        self.assertNotIn('{{device}}', command['code'])

    def test_both_real_lessons_pass_build_mode_to_every_independent_command(self):
        directory = Path(__file__).resolve().parents[1] / 'externals/lessons'
        for name, count in (('flutter_test', 14), ('deveco-cli-build-sign-install', 8)):
            if not os.path.isfile(lesson_entry(str(directory), name)):
                self.skipTest('Optional external lesson library is not installed')
            for mode in (None, 'debug', 'release'):
                with self.subTest(name=name, mode=mode):
                    params = {} if mode is None else dict(build_mode=mode)
                    _, commands = self.render_lesson(directory, name=name, **params)
                    self.assertEqual(len(commands), count)
                    for command in commands:
                        self.assertIn("$buildMode = @'\n" + (mode or 'debug') + "\n'@", command['code'])
                        self.assertIn('-BuildMode $buildMode', command['code'])
                        self.assertNotIn('{{build_mode}}', command['code'])

    def test_picker_description_prefers_metadata_and_skips_code_and_comments(self):
        self.assertEqual(lesson_description('---\ndescription: >\n  更新依赖，\n  编译和安装。\n---\n# Title\nOther text'),
                         '更新依赖， 编译和安装。')
        self.assertEqual(lesson_description('# 标题\n\n<!-- 隐藏说明 -->\n```powershell\nsecret command\n```\n\n使用 **固定签名** 完成 [构建](guide.md)。\n\n下一段'),
                         '使用 固定签名 完成 构建。')
        self.assertEqual(lesson_description('# 只有标题\n'), '只有标题')
        self.assertEqual(lesson_description(''), '暂无描述')

    def test_front_matter_declares_parameter_defaults_and_choices(self):
        source = ('---\nparameters:\n  mode: { label: 配置模式, choices: [cmake, configure], default: cmake }\n'
                  '  files: { multiline: true }\n---\nmode={{mode}}\n{{lesson_dir}}/x\n{{files}}\n')
        def expand(**parameters):
            return expand_lesson_template(source, lesson_file='example.md', parameters=parameters)
        directory = os.path.dirname(os.path.abspath('example.md'))
        # 未填写：下拉参数回落 default，多行参数回落空清单——不留 {{ }} 悬空占位
        self.assertEqual(expand(), f'mode=cmake\n{directory}/x\n\n')
        self.assertEqual(expand(mode='CONFIGURE', files=['E:\\a so\\1.so', ' b.so ']),
                         f'mode=configure\n{directory}/x\nE:/a so/1.so\nb.so\n')
        with self.assertRaisesRegex(ValueError, '配置模式 mode 必须是 cmake 或 configure'):
            expand(mode='bazel')

    def test_front_matter_is_metadata_not_content_and_a_leading_rule_is_kept(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            (directory / 'meta.md').write_text(
                '---\ndescription: 二进制检测\nparameters: {}\n---\n# 标题\n\n正文 {{x}}\n', encoding='utf-8')
            html, _ = self.render_lesson(directory, name='meta', x='填入')
            self.assertRegex(html, r'<h1[^>]*>标题</h1>')
            self.assertIn('正文 填入', html)
            self.assertNotIn('description:', html)
            self.assertNotIn('parameters:', html)
            # 以「--- 分隔线」开头的正文不是元数据：一个字都不能被剥掉
            (directory / 'rule.md').write_text('---\n不是元数据\n---\n# 标题\n', encoding='utf-8')
            html, _ = self.render_lesson(directory, name='rule')
            self.assertIn('不是元数据', html)

    def test_list_parameter_renders_one_item_per_line_inside_a_command(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / 'multi.md').write_text(
                "```wsl\ncat <<'EOF'\n{{files}}\nEOF\n```\n", encoding='utf-8')
            html, commands = self.render_lesson(root, name='multi', files=['E:\\a b\\1.so', '/tmp/2.so'])
            self.assertEqual(len(commands), 1)
            # 盘符绝对路径落进 wsl 围栏就是 /mnt/<盘>/…；已经是 POSIX 形态的原样
            self.assertEqual(commands[0]['code'], "cat <<'EOF'\n/mnt/e/a b/1.so\n/tmp/2.so\nEOF")
            # 未提供的未声明变量保持占位符原样（既有行为）
            _, commands = self.render_lesson(root, name='multi')
            self.assertIn('{{files}}', commands[0]['code'])

    def test_absolute_windows_paths_reach_each_terminal_in_its_own_form(self):
        # 2026-12-01 真机：交付件经验的 PRODUCT_DIR 填 E:\ziliao\ohos_webrtc_rotation，
        # 只做 \→/ 归一后 wsl 里成了相对路径 E:/ziliao/…，当前目录下凭空多出一个 E:。
        # 参数涉及路径就不能原样替换：落进 wsl 围栏的盘符路径必须是 /mnt/<盘>/…。
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / 'deliverable.md').write_text(
                '产物目录：{PRODUCT_DIR}\n\n'
                '```wsl\nmkdir -p {PRODUCT_DIR}/8小时悟空压测报告\n```\n\n'
                '```gitbash\nmkdir -p {PRODUCT_DIR}/拼写检查报告\n```\n\n'
                '```powershell\njava -jar "{OHOS_OSSAUDIT_TOOL_DIR}/ohos_ossaudittool.jar" '
                '-r "{PRODUCT_DIR}/OAT扫描报告"\n```\n', encoding='utf-8')
            html, commands = self.render_lesson(
                root, name='deliverable', PRODUCT_DIR='E:\\ziliao\\ohos_webrtc_rotation',
                OHOS_OSSAUDIT_TOOL_DIR='D:\\tools\\ossaudit')
            self.assertEqual([command['terminal'] for command in commands], ['wsl', 'gitbash', 'powershell'])
            self.assertEqual(commands[0]['code'], 'mkdir -p /mnt/e/ziliao/ohos_webrtc_rotation/8小时悟空压测报告')
            self.assertEqual(commands[1]['code'], 'mkdir -p E:/ziliao/ohos_webrtc_rotation/拼写检查报告')
            self.assertEqual(commands[2]['code'],
                             'java -jar "D:/tools/ossaudit/ohos_ossaudittool.jar" '
                             '-r "E:/ziliao/ohos_webrtc_rotation/OAT扫描报告"')
            # 围栏之外的正文是给人看的：仍是 Windows 形态（只归一分隔符）
            self.assertIn('产物目录：E:/ziliao/ohos_webrtc_rotation', html)

    def test_real_deliverable_lesson_wsl_commands_use_wsl_paths(self):
        library = Path(__file__).resolve().parents[1] / 'externals/lessons'
        if not Path(lesson_entry(str(library), '交付件')).is_file():
            self.skipTest('Optional external lesson library is not installed')
        _, commands = self.render_lesson(
            library, name='交付件', PRODUCT_DIR='E:\\ziliao\\ohos_webrtc_rotation',
            PROJECT_NAME='demo', CODE_DIR='https://example.com/demo.git', OHOS_OSSAUDIT_TOOL_DIR='D:\\tools')
        wsl = [command['code'] for command in commands if command['terminal'] == 'wsl']
        self.assertTrue(wsl)
        for code in wsl:
            self.assertNotIn('E:', code, code)
        self.assertIn('mkdir -p /mnt/e/ziliao/ohos_webrtc_rotation/8小时悟空压测报告', wsl)

    def test_wsl_conversion_only_rewrites_drive_letter_paths(self):
        for supplied, expected in (
                ('https://example.com/a:b', 'https://example.com/a:b'),  # URL 里的 s: 不是盘符
                ('file:///E:/x/y', 'file:///E:/x/y'),
                ('time 12:30', 'time 12:30'),
                ('sdk\\ohos\\entry', 'sdk/ohos/entry'),                 # 相对路径只归一分隔符
                ('/home/u/bin', '/home/u/bin'),                         # 已是 POSIX 形态
                ('e:/Lower/Case', '/mnt/e/Lower/Case'),                 # 小写盘符也转，其余大小写不变
                ('C:\\', '/mnt/c/'),
                ('--out=F:\\a b;c:\\d', '--out=/mnt/f/a b;/mnt/c/d'),   # 一段值里的多个路径
                ('\\\\srv\\share\\dir', '//srv/share/dir'),             # UNC
        ):
            with self.subTest(supplied=supplied):
                result = expand_lesson_template(
                    '```wsl\necho {value}\n```\n', lesson_file='example.md', parameters={'value': supplied})
                self.assertEqual(result, '```wsl\necho ' + expected + '\n```\n')

    def test_placeholders_handed_to_wslpath_keep_their_windows_form(self):
        # wslpath 把 /mnt/… 开头的输入当相对路径再拼一层：显式交给它的占位符不能先被宿主转换
        with tempfile.TemporaryDirectory() as root:
            library = Path(root) / 'lesson library'
            (library / 'demo').mkdir(parents=True)
            (library / 'demo' / 'demo.md').write_text(
                '```wsl\n'
                'python3 "$(wslpath -a \'{{lesson_dir}}\')/run.py" --home "$(wslpath \'{{base_dir}}\')" '
                '--out {{base_dir}}/out\n'
                '```\n', encoding='utf-8')
            _, commands = self.render_lesson(library, name='demo', base_dir='E:\\a b')
            lesson_dir = str(library / 'demo')  # 宿主提供的绝对 Windows 路径，逐字原样
            self.assertEqual(
                commands[0]['code'],
                f'python3 "$(wslpath -a \'{lesson_dir}\')/run.py" --home "$(wslpath \'E:/a b\')" --out /mnt/e/a b/out')

    def test_host_directories_switch_form_only_inside_wsl_fences(self):
        with tempfile.TemporaryDirectory() as root:
            library = Path(root) / 'lesson library'
            (library / 'demo').mkdir(parents=True)
            (library / 'demo' / 'demo.md').write_text(
                '```powershell\nWrite-Output "{{project}}|{{lesson_dir}}|{{library_dir}}"\n```\n\n'
                '```wsl\nls "{{project}}/ohos" "{{lesson_dir}}/run.sh" "{{library_dir}}/_tools/x.py"\n```\n',
                encoding='utf-8')
            _, commands = self.render_lesson(library, name='demo', param='D:\\work\\sample app')
            # powershell 围栏：宿主目录逐字原样，参数只归一分隔符（既有行为）
            self.assertEqual(commands[0]['code'],
                             f'Write-Output "D:/work/sample app|{library / "demo"}|{library}"')
            # wsl 围栏：参数和宿主目录（lesson_dir / library_dir）都是 WSL 形态
            wsl = commands[1]['code']
            self.assertTrue(wsl.startswith('ls "/mnt/d/work/sample app/ohos" "/mnt/'), wsl)
            self.assertIn('/lesson library/demo/run.sh" "/mnt/', wsl)
            self.assertTrue(wsl.endswith('/lesson library/_tools/x.py"'), wsl)
            self.assertNotIn('\\', wsl)
            self.assertNotIn(':', wsl)

    def test_wsl_fences_nested_in_a_container_convert_paths_too(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / 'tasks.md').write_text(
                '````tasklist { name: "产物" }\n\n'
                '- [ ] 建目录\n\n'
                '  ```wsl\n'
                '  mkdir -p {PRODUCT_DIR}/XTS报告\n'
                '  ```\n\n'
                '- [ ] 交给 wslpath\n\n'
                '  ```wsl\n'
                '  cp x "$(wslpath -a \'{{PRODUCT_DIR}}\')/y"\n'
                '  ```\n\n'
                '````\n\n'
                '````text\n'
                '```wsl\n'
                'mkdir -p {PRODUCT_DIR}/示例\n'
                '```\n'
                '````\n', encoding='utf-8')
            html, commands = self.render_lesson(root, name='tasks', PRODUCT_DIR='E:\\ziliao\\p')
            # 容器里的 wsl 围栏逐层展开，各按各的终端取值（缩进随任务正文保留）
            wsl = [command['code'].strip() for command in commands if command['terminal'] == 'wsl']
            self.assertEqual(wsl, ['mkdir -p /mnt/e/ziliao/p/XTS报告',
                                   'cp x "$(wslpath -a \'E:/ziliao/p\')/y"'])
            # 普通代码块里的示例命令不是可执行围栏：保持通用值，不转换
            self.assertIn('mkdir -p E:/ziliao/p/示例', html)
            self.assertNotIn('mkdir -p /mnt/e/ziliao/p/示例', html)

    def test_wsl_command_builds_folders_at_the_windows_location(self):
        # 端到端：真 compose_argv 走 wsl 的两层 shell，目录要建在 Windows 的产物目录里，
        # 而不是落在 WSL 当前目录下凭空出现的 E: 里。
        import shutil
        import subprocess
        import time
        from ui.preview_exec import compose_argv
        if not shutil.which('wsl.exe'):
            self.skipTest('需要 wsl.exe')
        if subprocess.run(['wsl.exe', '--exec', 'true'], capture_output=True, timeout=120).returncode != 0:
            self.skipTest('WSL 不可用')
        # 经验原文里占位符没加引号：带空格的路径会被 shell 拆开（经验自己的引号习惯，不在此测）
        project = tempfile.mkdtemp(prefix='deliverable_lesson_')
        products = tempfile.mkdtemp(prefix='deliverable_products_')
        try:
            (Path(project) / 'deliverable.md').write_text(
                '```wsl\nmkdir -p {PRODUCT_DIR}/8小时悟空压测报告\n```\n\n'
                '```wsl\nmkdir -p {PRODUCT_DIR}/XTS报告\ntouch {PRODUCT_DIR}/XTS报告/xts.txt\n```\n',
                encoding='utf-8')
            _, commands = self.render_lesson(project, name='deliverable', PRODUCT_DIR=products)
            self.assertEqual(len(commands), 2)
            for command in commands:
                self.assertTrue(command['code'].startswith('mkdir -p /mnt/'), command['code'])
                result = subprocess.run(compose_argv('wsl', command['code'], project),
                                        capture_output=True, timeout=120)
                self.assertEqual(result.returncode, 0, result.stderr.decode('utf-8', 'replace'))
            self.assertEqual(sorted(path.name for path in Path(products).iterdir()),
                             ['8小时悟空压测报告', 'XTS报告'])
            self.assertTrue((Path(products) / 'XTS报告' / 'xts.txt').is_file())
            # 项目目录（WSL 的当前目录）里只有经验文件，没有多出以盘符命名的目录
            self.assertEqual(os.listdir(project), ['deliverable.md'])
        finally:
            for folder in (project, products):
                for _ in range(50):  # WSL 侧进程刚退出时目录仍被占用
                    shutil.rmtree(folder, ignore_errors=True)
                    if not os.path.exists(folder):
                        break
                    time.sleep(0.1)

    def test_broken_front_matter_declaration_is_a_red_error_block(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / 'broken.md').write_text(
                '---\nparameters:\n  mode: { choices: cmake }\n---\n{{mode}}\n', encoding='utf-8')
            for body, message in (('  mode: { choices: cmake }\n', 'mode 的 choices 必须是字符串列表'),
                                  ('  lesson_dir: { label: 目录 }\n', '保留名称'),
                                  ('  mode: { label: x, colour: 红 }\n', '未知字段：colour')):
                with self.subTest(message=message):
                    (Path(root) / 'broken.md').write_text(
                        '---\nparameters:\n' + body + '---\n{{mode}}\n', encoding='utf-8')
                    html = render_markdown('```lesson { name: broken }\n```', PluginContext(lesson_path=root))
                    self.assertIn('plugin-syntax-error', html)
                    self.assertIn(message, html)

    def test_sec_binary_check_lesson_registers_one_wsl_command_for_all_binaries(self):
        directory = Path(__file__).resolve().parents[1] / 'externals/lessons'
        source = Path(lesson_entry(str(directory), 'sec-binary-check'))
        if not source.is_file():
            self.skipTest('Optional external lesson library is not installed')
        # 正文里 {{config_mode}} 先出现（命令行在前、路径清单在后）；表单顺序由 front matter 的声明顺序决定
        self.assertEqual(lesson_variables(source.read_text(encoding='utf-8')),
                         ('config_mode', 'base_dir', 'binaries'))
        html, commands = self.render_lesson(
            directory, name='sec-binary-check', binaries=["E:\\out\\a b.so", "/home/u/b.so"], config_mode='configure')
        self.assertEqual(len(commands), 1)
        self.assertEqual((commands[0]['terminal'], commands[0]['tag']), ('wsl', '开始检测'))
        self.assertEqual(html.count('class="lesson-command"'), 1)
        # 脚本与本经验在同一个文件夹：{{lesson_dir}} 就是 sec-binary-check/，命令里不再拼子目录
        first = 'python3 "$(wslpath -a \'' + str(source.parent) + '\')/sec_binary_check.py"'
        # 一条命令带全部路径：每行一个经标准输入传给脚本，配置模式来自下拉框。
        # 盘符路径落进 wsl 围栏已是 /mnt/<盘>/…；{{lesson_dir}} 显式交给 wslpath，保持 Windows 形态。
        lines = commands[0]['code'].splitlines()
        self.assertEqual(lines[0], first + " --config-mode 'configure' --base-dir '' <<'WB_BINARIES'")
        self.assertEqual(lines[1:], ['/mnt/e/out/a b.so', '/home/u/b.so', 'WB_BINARIES'])
        self.assertNotIn('{{', commands[0]['code'])
        self.assertNotIn('parameters:', html)  # front matter 是声明，不渲染
        # 未填参数：配置模式回落 cmake、公共目录为空，清单为空（由脚本给出「未提供文件」提示）
        _, commands = self.render_lesson(directory, name='sec-binary-check')
        self.assertIn("--config-mode 'cmake' --base-dir '' <<'WB_BINARIES'\n\nWB_BINARIES", commands[0]['code'])
        # 公共目录：目录（带空格的 Windows 路径）只写一次并转成 WSL 形态，文件名各占一行
        _, commands = self.render_lesson(
            directory, name='sec-binary-check', base_dir='E:\\out libs\\arm64-v8a',
            binaries=['libdemo.so', '/abs/other.so'])
        self.assertEqual(commands[0]['code'].splitlines(), [
            first + " --config-mode 'cmake' --base-dir '/mnt/e/out libs/arm64-v8a' <<'WB_BINARIES'",
            'libdemo.so', '/abs/other.so', 'WB_BINARIES'])
        html = render_markdown('```lesson { name: sec-binary-check, config_mode: bazel }\n```',
                               PluginContext(lesson_path=str(directory)))
        self.assertIn('plugin-syntax-error', html)

    def test_sec_binary_check_lesson_runs_in_wsl_and_reports_every_binary(self):
        import importlib.util
        import os
        import shutil
        import subprocess
        import time
        from ui.preview_exec import compose_argv
        library = Path(__file__).resolve().parents[1] / 'externals/lessons'
        fixtures = library / 'sec-binary-check' / 'test_sec_binary_check.py'
        if not fixtures.is_file() or not shutil.which('wsl.exe'):
            self.skipTest('需要 wsl.exe 和 sec-binary-check 经验的配套脚本')
        if subprocess.run(['wsl.exe', '--exec', 'which', 'readelf'], capture_output=True).returncode != 0:
            self.skipTest('WSL 里没有 binutils 的 readelf')
        spec = importlib.util.spec_from_file_location('sec_binary_check_fixtures', fixtures)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        directory = tempfile.mkdtemp(prefix='sbc lesson ')
        try:
            # 界面上输入的路径：带空格的 Windows 路径、相对项目目录的路径
            good = str(Path(directory) / 'lib good.so')
            module.build_elf(good, dynsym=('__stack_chk_fail', '__strcpy_chk'),
                             sections=(('.ohos.randomdata', b'\1'),))
            module.build_elf(str(Path(directory) / 'bad.so'), symtab=('main',))
            _, commands = self.render_lesson(
                library, name='sec-binary-check', binaries=[good, 'bad.so'], config_mode='gn')
            result = subprocess.run(compose_argv('wsl', commands[0]['code'], directory),
                                    capture_output=True, timeout=120)
            output = result.stdout.decode('utf-8', 'replace')
            self.assertEqual(result.returncode, 1, output)  # 存在未通过项
            self.assertIn('配置模式 GN（BUILD.gn）', output)
            self.assertIn('[1/2] ', output)
            self.assertIn('结论：全部通过', output)
            self.assertIn('[2/2] bad.so', output)
            self.assertEqual(output.count('结论：未通过 4 项'), 1)
            self.assertIn('cflags += [ "-fstack-protector-strong" ]', output)  # 修复建议按所选配置模式
            self.assertNotIn('add_compile_options', output)
            # 公共目录：目录（带空格的 Windows 路径）只写一次，文件只写文件名。
            # 经真实 compose_argv 走 wsl 的两层 shell，带空格的目录不能被拆开。
            _, commands = self.render_lesson(
                library, name='sec-binary-check', base_dir=directory, binaries=['lib good.so', 'bad.so'])
            result = subprocess.run(compose_argv('wsl', commands[0]['code'], directory),
                                    capture_output=True, timeout=120)
            output = result.stdout.decode('utf-8', 'replace')
            self.assertEqual(result.returncode, 1, output)
            self.assertIn('公共目录 /mnt/', output)
            self.assertIn('[1/2] lib good.so\n', output)
            self.assertIn('[2/2] bad.so\n', output)
            self.assertEqual(output.count('结论：全部通过'), 1)
            self.assertEqual(output.count('结论：未通过 4 项'), 1)
        finally:
            for _ in range(50):  # WSL 侧进程刚退出时目录仍被占用
                shutil.rmtree(directory, ignore_errors=True)
                if not os.path.exists(directory):
                    break
                time.sleep(0.1)

    def render_lesson(self, directory, name="example", **args):
        ctx = PluginContext(project_path="D:/current project", lesson_path=str(directory))
        fence = format_fence_info("lesson", dict(name=name, **args))
        html = render_markdown(f"```{fence}\n```", ctx)
        self.assertNotIn("plugin-syntax-error", html)
        return html, ctx.code_blocks

    def test_parameter_and_companion_directory_reach_executable_block(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root) / "lesson library"
            directory.mkdir()
            (directory / "example.md").write_text(
                "```powershell\nWrite-Output '{{project}}'\nWrite-Output '{{lesson_dir}}'\n```",
                encoding="utf-8",
            )
            html, commands = self.render_lesson(directory, param="E:/project's files/$sample")
            self.assertIn("onExecClicked", html)
            self.assertEqual(len(commands), 1)
            self.assertEqual(commands[0]["terminal"], "powershell")
            self.assertIn("E:/project's files/$sample", commands[0]["code"])
            self.assertIn(str(directory.resolve()), commands[0]["code"])
            self.assertNotIn("{{", commands[0]["code"])

    def test_default_project_and_legacy_placeholders(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            (directory / "example.md").write_text(
                "```powershell\n{project}\n{lesson_dir}\n```", encoding="utf-8"
            )
            _, commands = self.render_lesson(directory)
            self.assertEqual(commands[0]["code"], f"D:/current project\n{directory.resolve()}")

    def test_expansion_does_not_change_parameter_values(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            (directory / "example.md").write_text(
                "```powershell\n{{project}}\n```", encoding="utf-8"
            )
            _, commands = self.render_lesson(directory, param="E:/{{lesson_dir}}/{project}")
            self.assertEqual(commands[0]["code"], "E:/{{lesson_dir}}/{project}")

    def test_separate_invocations_keep_their_parameters(self):
        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            (directory / "example.md").write_text(
                "```powershell\n{{project}}\n```", encoding="utf-8"
            )
            ctx = PluginContext(lesson_path=root)
            document = "\n\n".join(
                f"```{format_fence_info('lesson', dict(name='example', param=project))}\n```"
                for project in ("E:/first", "E:/second")
            )
            render_markdown(document, ctx)
            self.assertEqual([block["code"] for block in ctx.code_blocks], ["E:/first", "E:/second"])

    def test_each_lesson_lives_in_its_own_folder_and_shared_tools_use_the_library_directory(self):
        with tempfile.TemporaryDirectory() as root:
            library = Path(root)
            (library / 'demo').mkdir()
            (library / 'demo' / 'demo.md').write_text(
                '```powershell\nWrite-Output "{{lesson_dir}}|{{library_dir}}"\n```', encoding='utf-8')
            (library / '_tools').mkdir()  # 没有入口文件的文件夹（公共脚本、材料）不算经验
            (library / 'notes.txt').write_text('not a lesson', encoding='utf-8')
            (library / 'flat.md').write_text('{{lesson_dir}}|{{library_dir}}', encoding='utf-8')
            # {{lesson_dir}} = 本经验的文件夹；{{library_dir}} = 经验库根目录（公共脚本所在）
            _, commands = self.render_lesson(library, name='demo')
            self.assertEqual(commands[0]['code'], f'Write-Output "{library / "demo"}|{library}"')
            # 平铺的旧写法仍然可用：两个目录变量都是库根目录
            html = render_markdown(f"```{format_fence_info('lesson', dict(name='flat'))}\n```",
                                   PluginContext(lesson_path=str(library)))
            self.assertIn(f'{library}|{library}', html)
            self.assertEqual([(name, Path(path).relative_to(library).as_posix())
                              for name, path in list_lessons(str(library))], [('demo', 'demo/demo.md'), ('flat', 'flat.md')])
            # 同名时文件夹里的优先；都找不到时指向推荐位置（错误提示跟着它）
            (library / 'flat').mkdir()
            (library / 'flat' / 'flat.md').write_text('# 文件夹里的', encoding='utf-8')
            self.assertEqual(Path(lesson_entry(str(library), 'flat')), library / 'flat' / 'flat.md')
            self.assertEqual(list_lessons(str(library))[1], ('flat', str(library / 'flat' / 'flat.md')))
            self.assertEqual(lesson_entry(str(library), 'missing'), str(library / 'missing' / 'missing.md'))
            self.assertEqual(lesson_entry(str(Path(root) / 'nowhere'), 'missing'),
                             str(Path(root) / 'nowhere' / 'missing' / 'missing.md'))
            html = render_markdown('```lesson { name: missing }\n```', PluginContext(lesson_path=str(library)))
            self.assertIn('找不到 LESSON 文件', html)
            self.assertIn(str(library / 'missing' / 'missing.md'), html)
            self.assertIn('经验名/经验名.md', html)

    def test_library_directory_is_reserved_for_the_host(self):
        with tempfile.TemporaryDirectory() as root:
            (Path(root) / 'bad.md').write_text(
                '---\nparameters:\n  library_dir: { label: 经验库 }\n---\n{{library_dir}}\n', encoding='utf-8')
            html = render_markdown('```lesson { name: bad }\n```', PluginContext(lesson_path=root))
            self.assertIn('plugin-syntax-error', html)
            self.assertIn('保留名称', html)

    def test_deveco_lesson_registers_main_steps_and_cloud_alternatives(self):
        directory = Path(__file__).resolve().parents[1] / "externals/lessons"
        entry = lesson_entry(str(directory), "deveco-cli-build-sign-install")
        if not os.path.isfile(entry):
            self.skipTest("Optional external lesson library is not installed")
        # 一个经验一个文件夹：经验在自己的同名文件夹里，公共脚本 _tools/ 留在经验库根目录
        self.assertEqual((Path(entry).parent.name, Path(entry).name),
                         ("deveco-cli-build-sign-install", "deveco-cli-build-sign-install.md"))
        _, commands = self.render_lesson(
            directory, name="deveco-cli-build-sign-install", param="E:/project's files/$sample"
        )
        self.assertEqual(len(commands), 8)
        for command, step in zip(commands, ('Sync', 'Sign', 'Build', 'BuildOhosTest', 'Rebuild', 'Install')):
            code = command["code"]
            self.assertIn("E:/project's files/$sample", code)
            self.assertIn(str(directory.resolve()), code)  # {{library_dir}} = 经验库根目录
            # 公共脚本按经验库根目录找，真实经验库里必须存在（否则命令一点就报找不到启动器）
            launcher = re.search(r"\$launcher = Join-Path \$lessonDirectory '([^']+)'", code)
            self.assertIsNotNone(launcher, code)
            self.assertTrue((directory / launcher.group(1)).is_file(), launcher.group(1))
            self.assertIn("-ProjectDirectory $projectDirectory", code)
            self.assertIn(f"-Step {step}", code)
            self.assertNotIn("{{", code)
            self.assertNotIn(".venv", code)
        # 「重新构建」对应 DevEco Studio 的 Rebuild Project（重新安装依赖 + 清理 + 同步 + 完整编译），
        # 走 DevEco lesson 自己的启动器
        self.assertEqual(commands[4].get('tag'), '重新构建')
        self.assertIn("_tools/deveco.ps1", commands[4]["code"])

    def _run_rendered_powershell(self, code, cwd, env):
        """渲染出的 powershell 命令按预览的真实执行路径（compose_argv）跑一次。"""
        import subprocess
        from ui.preview_exec import compose_argv
        return subprocess.run(
            compose_argv('powershell', code, cwd), cwd=cwd, env=env, capture_output=True,
            encoding='utf-8', errors='replace', timeout=60, creationflags=subprocess.CREATE_NO_WINDOW)

    @staticmethod
    def _launcher_environment():
        import sys
        # 真启动器按 PATH 上的 python.exe 找解释器：优先用跑测试的这个
        return dict(os.environ, PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ['PATH'])

    def test_deveco_lesson_device_commands_run_without_a_device_and_forward_a_given_one(self):
        # 2026-12-11 真机：device 留空点「云端全流程」→ deveco.ps1 报 Missing an argument for
        # parameter 'Device'。PowerShell 调外部程序时丢掉空字符串参数，-Device 后面没有值，
        # 启动器在参数绑定处就失败，「留空用默认设备」的逻辑根本没走到。留空时必须整个不传。
        import json
        import shutil
        import subprocess
        import sys
        if os.name != 'nt' or not shutil.which('powershell.exe'):
            self.skipTest('Windows PowerShell required')
        library = Path(__file__).resolve().parents[1] / 'externals/lessons'
        source = library / 'deveco-cli-build-sign-install/deveco-cli-build-sign-install.md'
        launcher = library / '_tools/deveco.ps1'
        if not source.is_file() or not launcher.is_file():
            self.skipTest('Optional external lesson library is not installed')
        # 真启动器缺依赖会给系统 Python 装包：系统 Python 没有 json5/filelock 就跳过，测试不装包
        probe = subprocess.run([sys._base_executable, '-c', 'import json5, filelock'], capture_output=True)
        if probe.returncode:
            self.skipTest('json5/filelock are not installed in system Python')
        with tempfile.TemporaryDirectory(prefix='rendered deveco lesson ') as root:
            directory = Path(root)
            # 与真实经验库同构：启动器原样拷贝，配套脚本换成只回显参数的桩
            (directory / source.parent.name).mkdir()
            shutil.copy2(source, directory / source.parent.name / source.name)
            (directory / '_tools').mkdir()
            shutil.copy2(launcher, directory / '_tools/deveco.ps1')
            (directory / '_tools/deveco.py').write_text(
                'import json,sys\nprint(json.dumps(sys.argv[1:]))\n', encoding='utf-8')
            env = self._launcher_environment()
            for device in (None, '10.20.199.131:42099'):
                params = {} if device is None else dict(device=device)
                _, commands = self.render_lesson(
                    directory, name='deveco-cli-build-sign-install', param="E:/sample app's files", **params)
                self.assertEqual(len(commands), 8)
                # 安装 / 云端全流程 / 云端签名：把设备交给启动器的三条命令
                for index, step in ((5, 'install'), (6, 'all'), (7, 'sign')):
                    with self.subTest(device=device, step=step):
                        self.assertIn('$device = @', commands[index]['code'])
                        result = self._run_rendered_powershell(commands[index]['code'], str(directory), env)
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        args = json.loads(result.stdout)
                        self.assertEqual(args[args.index('--step') + 1], step)
                        if device is None:
                            self.assertNotIn('--device', args)
                        else:
                            self.assertEqual(args[args.index('--device') + 1], device)

    def test_legacy_references_register_fresh_executable_buttons_for_each_occurrence(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from ui.widgets.markdown_preview import MarkdownPreview

        with tempfile.TemporaryDirectory() as root:
            directory = Path(root)
            (directory / 'example.md').write_text(
                "```powershell { tag: \"常用命令\" }\n{{project}}\n{{lesson_dir}}\n{{extra}}\n```", encoding='utf-8'
            )
            preview = SimpleNamespace(
                _LESSON_RE=MarkdownPreview._LESSON_RE, _project_path='D:/current project',
                _lesson_cache={}, _lesson_counter=0, _code_blocks=[],
                _auto_link_urls=lambda content: content, _lookup_document=lambda content: content,
            )
            with patch('ui.widgets.markdown_preview.load_settings', return_value=SimpleNamespace(lesson_path=root)):
                html = MarkdownPreview._expand_lessons(
                    preview,
                    '@LESSON example(project=E:/first,extra=one)\n'
                    '@LESSON example(param=E:/second,extra=two)\n'
                    '@LESSON example(project=E:/first,extra=one)\n',
                )
            self.assertEqual(len(preview._code_blocks), 3)
            self.assertEqual(html.count('class="exec-btn '), 3)
            self.assertEqual(html.count('class="lesson-command"'), 3)
            self.assertIn("onExecClicked(2,", html)
            self.assertEqual([block['code'].splitlines()[0] for block in preview._code_blocks],
                             ['E:/first', 'E:/second', 'E:/first'])
            self.assertEqual([block['code'].splitlines()[-1] for block in preview._code_blocks],
                             ['one', 'two', 'one'])
            self.assertTrue(all(str(directory.resolve()) in b['code'] for b in preview._code_blocks))

    def test_actual_preview_pipeline_renders_main_and_cloud_buttons_for_both_reference_formats(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from ui.widgets.markdown_preview import MarkdownPreview

        directory = Path(__file__).resolve().parents[1] / 'externals/lessons'
        if not os.path.isfile(lesson_entry(str(directory), 'deveco-cli-build-sign-install')):
            self.skipTest('Optional external lesson library is not installed')
        for document in (
            '```lesson { name: "deveco-cli-build-sign-install", param: "E:/sample project" }\n```',
            '@LESSON deveco-cli-build-sign-install(project=E:/sample project,build_mode=release)',
        ):
            with self.subTest(document=document):
                preview = MarkdownPreview.__new__(MarkdownPreview)
                preview._code_blocks = []
                preview._lesson_cache = {}
                preview._lesson_counter = 0
                preview._project_path = 'D:/current project'
                preview._document_provider = None
                preview._inline_edit = False
                preview._action_placeholders = {}
                with patch('ui.widgets.markdown_preview.load_settings',
                           return_value=SimpleNamespace(lesson_path=str(directory))):
                    html = preview._markdown_to_html(document)
                self.assertEqual(html.count('class="exec-btn '), 8)  # 含「重新构建」
                self.assertEqual(len(preview._code_blocks), 8)
                self.assertIn('-Step Rebuild', preview._code_blocks[4]['code'])
                for index, step in enumerate(('Sync', 'Sign', 'Build', 'BuildOhosTest', 'Rebuild', 'Install')):
                    self.assertIn(f'onExecClicked({index},', html)
                    self.assertIn(f'-Step {step}', preview._code_blocks[index]['code'])
                    self.assertIn('E:/sample project', preview._code_blocks[index]['code'])
                    expected_mode = 'release' if document.startswith('@LESSON') else 'debug'
                    self.assertIn("$buildMode = @'\n" + expected_mode + "\n'@", preview._code_blocks[index]['code'])

    def test_flutter_lesson_renders_and_executes_independent_powershell_commands(self):
        import json
        import os
        import shutil
        import subprocess
        if os.name != 'nt' or not shutil.which('powershell.exe'):
            self.skipTest('Windows PowerShell required')
        source = Path(__file__).resolve().parents[1] / 'externals/lessons/flutter_test/flutter_test.md'
        if not source.is_file():
            self.skipTest('Optional external lesson library is not installed')
        with tempfile.TemporaryDirectory(prefix='rendered flutter lesson ') as root:
            directory = Path(root)
            # 与真实经验库同构：经验在自己的文件夹里，公共脚本 _tools/ 在经验库根目录
            (directory / source.parent.name).mkdir()
            shutil.copy2(source, directory / source.parent.name / source.name)
            (directory / '_tools').mkdir()
            (directory / '_tools/flutter.ps1').write_text(
                'param([string]$ProjectDirectory, [string]$Step, [string]$BuildMode, [string]$SigningMode)\n'
                '@{project=$ProjectDirectory;step=$Step;buildMode=$BuildMode} | ConvertTo-Json -Compress\n', encoding='utf-8'
            )
            project = "E:/project's files/$sample/\u4e2d\u6587"
            html, commands = self.render_lesson(directory, name='flutter_test', param=project, build_mode='release')
            steps = ('Pub', 'Sign', 'Sign', 'Build', 'BuildOhosTest', 'Install', 'Environment', 'Analyze', 'Test',
                     'Sync', 'Devices', 'Run', 'Integration', 'Clean')
            self.assertEqual(len(commands), len(steps))
            self.assertEqual(html.count('class="exec-btn '), len(steps))
            for command, step in zip(commands, steps):
                with self.subTest(step=step):
                    self.assertEqual(command['terminal'], 'powershell')
                    self.assertNotIn('{{', command['code'])
                    result = subprocess.run(
                        ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                         '[Console]::OutputEncoding=[Text.Encoding]::UTF8; ' + command['code']],
                        cwd=directory, capture_output=True, encoding='utf-8', errors='replace', timeout=30,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual(json.loads(result.stdout), dict(project=project, step=step, buildMode='release'))

    def test_flutter_lesson_device_commands_run_without_a_device_and_forward_a_given_one(self):
        # 同 deveco：云端签名 / 安装 / 真机运行 / 集成测试四条命令，device 留空时不能传没有值的 -Device
        import json
        import shutil
        if os.name != 'nt' or not shutil.which('powershell.exe'):
            self.skipTest('Windows PowerShell required')
        source = Path(__file__).resolve().parents[1] / 'externals/lessons/flutter_test/flutter_test.md'
        if not source.is_file():
            self.skipTest('Optional external lesson library is not installed')
        with tempfile.TemporaryDirectory(prefix='rendered flutter device lesson ') as root:
            directory = Path(root)
            (directory / source.parent.name).mkdir()
            shutil.copy2(source, directory / source.parent.name / source.name)
            (directory / '_tools').mkdir()
            # 桩启动器：参数面与真 flutter.ps1 一致，只回报绑定到了什么
            (directory / '_tools/flutter.ps1').write_text(
                'param([string]$ProjectDirectory, [Parameter(Mandatory = $true)][string]$Step, '
                '[string]$BuildMode, [string]$Device, [string]$SigningMode)\n'
                "@{step=$Step; device=$Device; bound=$PSBoundParameters.ContainsKey('Device')} "
                "| ConvertTo-Json -Compress\n", encoding='utf-8')
            for device in (None, '10.20.199.131:42099'):
                params = {} if device is None else dict(device=device)
                _, commands = self.render_lesson(directory, name='flutter_test', param='E:/sample app', **params)
                device_commands = [c for c in commands if '$device = @' in c['code']]
                self.assertEqual(len(device_commands), 4)
                for command in device_commands:
                    step = re.search(r'-Step (\w+)', command['code']).group(1)
                    with self.subTest(device=device, step=step):
                        result = self._run_rendered_powershell(command['code'], str(directory), dict(os.environ))
                        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                        data = json.loads(result.stdout)
                        self.assertEqual(data['step'], step)
                        self.assertEqual(data['bound'], device is not None)
                        self.assertEqual(data['device'], device or '')

    def test_relative_project_setting_executes_pub_in_example_auto_not_default_example(self):
        import json
        import os
        import shutil
        import subprocess
        if os.name != 'nt' or not shutil.which('powershell.exe'):
            self.skipTest('Windows PowerShell required')
        library = Path(__file__).resolve().parents[1] / 'externals/lessons'
        launcher = library / '_tools/flutter.ps1'
        if not launcher.is_file():
            self.skipTest('Optional Flutter lesson tools are not installed')
        with tempfile.TemporaryDirectory(prefix='lesson relative project ') as root:
            project = Path(root)
            (project / 'pubspec.yaml').write_text('name: sample_plugin\n', encoding='utf-8')
            for name in ('example', 'example_auto'):
                app = project / name
                (app / 'lib').mkdir(parents=True)
                (app / 'pubspec.yaml').write_text('name: sample_app\n', encoding='utf-8')
                (app / 'lib/main.dart').write_text('void main() {}\n', encoding='utf-8')
            fake = project / 'fake-flutter.ps1'
            fake.write_text("@{cwd=(Get-Location).Path;args=@($args)} | ConvertTo-Json -Compress | "
                            "Add-Content -LiteralPath (Join-Path $PSScriptRoot 'calls.jsonl') -Encoding UTF8\nexit 0\n",
                            encoding='utf-8')
            _, commands = self.render_lesson(library, name='flutter_test', param='example_auto')
            command = commands[0]['code'].replace('-Step Pub', "-Step Pub -FlutterExecutable '" + str(fake).replace("'", "''") + "'")
            result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command',
                                     '[Console]::OutputEncoding=[Text.Encoding]::UTF8; ' + command],
                                    cwd=project, capture_output=True, encoding='utf-8', errors='replace', timeout=20,
                                    creationflags=subprocess.CREATE_NO_WINDOW)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            calls = [json.loads(line) for line in (project / 'calls.jsonl').read_text(encoding='utf-8-sig').splitlines()]
            self.assertEqual(len(calls), 1)
            self.assertEqual(Path(calls[0]['cwd']).resolve(), (project / 'example_auto').resolve())
            self.assertEqual(calls[0]['args'], ['pub', 'get'])

    def test_rendered_flutter_failure_keeps_native_diagnostic_and_exact_exit_code(self):
        import os
        import shutil
        import subprocess
        if os.name!='nt' or not shutil.which('powershell.exe'):
            self.skipTest('Windows PowerShell required')
        library = Path(__file__).resolve().parents[1]/'externals/lessons'
        if not (library/'_tools/flutter.ps1').is_file():
            self.skipTest('Optional Flutter lesson tools are not installed')
        with tempfile.TemporaryDirectory(prefix='flutter diagnostic lesson ') as folder:
            project = Path(folder)
            (project/'pubspec.yaml').write_text('name: sample_app\n',encoding='utf-8')
            (project/'lib').mkdir()
            (project/'lib/main.dart').write_text('void main() {}',encoding='utf-8')
            (project/'ohos').mkdir()
            (project/'ohos/build-profile.json5').write_text('{}',encoding='utf-8')
            fake = project/'fake-flutter.ps1'
            message = "hvigor ERROR: Cannot find module 'flutter-hvigor-plugin'"
            fake.write_text('[Console]::Error.WriteLine("'+message+'")\nexit 9\n',encoding='utf-8-sig')
            _,commands = self.render_lesson(library,name='flutter_test',param=str(project),build_mode='release')
            command = commands[3]['code'].replace('-Step Build',"-Step Build -FlutterExecutable '"+str(fake).replace("'","''")+"'")
            result = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',
                '[Console]::OutputEncoding=[Text.Encoding]::UTF8; ' + command],
                cwd=project,capture_output=True,encoding='utf-8',errors='replace',timeout=20,
                creationflags=subprocess.CREATE_NO_WINDOW)
            output = result.stdout+result.stderr
            self.assertEqual(result.returncode,9,output)
            self.assertIn(message,output)
            self.assertIn('Full log: ',output)
            self.assertNotIn('CategoryInfo',output)
            self.assertNotIn('FullyQualifiedErrorId',output)
            self.assertNotIn('throw ',output)


if __name__ == "__main__":
    unittest.main()
