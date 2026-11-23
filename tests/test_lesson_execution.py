"""Lesson parameters must reach the commands registered for execution."""
from pathlib import Path
import re
import tempfile
import unittest

from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.params import format_fence_info
from core.md_plugins.lesson import expand_lesson_template, lesson_description, lesson_variables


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
            if not (directory / (name + '.md')).is_file():
                self.skipTest('Optional external lesson library is not installed')
            for device in (None, '10.20.199.131:42099'):
                with self.subTest(name=name, device=device):
                    params = {} if device is None else dict(device=device)
                    _, commands = self.render_lesson(directory, name=name, **params)
                    device_commands = [c for c in commands if '$device = @' in c['code']]
                    self.assertEqual(len(device_commands), count,
                                     (name, [c.get('command', '')[:60] for c in commands]))
                    for command in device_commands:
                        self.assertIn('-Device $device', command['code'])
                        self.assertNotIn('{{device}}', command['code'])
                        self.assertIn("$device = @'\n" + (device or '') + "\n'@", command['code'])
                    for command in commands:
                        self.assertNotIn('{{device}}', command['code'])

    def test_both_real_lessons_pass_build_mode_to_every_independent_command(self):
        directory = Path(__file__).resolve().parents[1] / 'externals/lessons'
        for name, count in (('flutter_test', 14), ('deveco-cli-build-sign-install', 7)):
            if not (directory / (name + '.md')).is_file():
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

    def test_deveco_lesson_registers_main_steps_and_cloud_alternatives(self):
        directory = Path(__file__).resolve().parents[1] / "externals/lessons"
        if not (directory / "deveco-cli-build-sign-install.md").is_file():
            self.skipTest("Optional external lesson library is not installed")
        _, commands = self.render_lesson(
            directory, name="deveco-cli-build-sign-install", param="E:/project's files/$sample"
        )
        self.assertEqual(len(commands), 7)
        for command, step in zip(commands, ('Sync', 'Sign', 'Build', 'BuildOhosTest', 'Install')):
            code = command["code"]
            self.assertIn("E:/project's files/$sample", code)
            self.assertIn(str(directory.resolve()), code)
            self.assertIn("$launcher = Join-Path", code)
            self.assertIn("-ProjectDirectory $projectDirectory", code)
            self.assertIn(f"-Step {step}", code)
            self.assertNotIn("{{", code)
            self.assertNotIn(".venv", code)

    def test_legacy_references_register_fresh_executable_buttons_for_each_occurrence(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from ui.markdown_preview import MarkdownPreview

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
            with patch('ui.markdown_preview.load_settings', return_value=SimpleNamespace(lesson_path=root)):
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
        from ui.markdown_preview import MarkdownPreview

        directory = Path(__file__).resolve().parents[1] / 'externals/lessons'
        if not (directory / 'deveco-cli-build-sign-install.md').is_file():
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
                with patch('ui.markdown_preview.load_settings',
                           return_value=SimpleNamespace(lesson_path=str(directory))):
                    html = preview._markdown_to_html(document)
                self.assertEqual(html.count('class="exec-btn '), 7)
                self.assertEqual(len(preview._code_blocks), 7)
                for index, step in enumerate(('Sync', 'Sign', 'Build', 'BuildOhosTest', 'Install')):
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
        source = Path(__file__).resolve().parents[1] / 'externals/lessons/flutter_test.md'
        if not source.is_file():
            self.skipTest('Optional external lesson library is not installed')
        with tempfile.TemporaryDirectory(prefix='rendered flutter lesson ') as root:
            directory = Path(root)
            shutil.copy2(source, directory / source.name)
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
                        ['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', command['code']],
                        cwd=directory, capture_output=True, encoding='utf-8', errors='replace', timeout=30,
                    )
                    self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                    self.assertEqual(json.loads(result.stdout), dict(project=project, step=step, buildMode='release'))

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
            result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', command],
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
            result = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],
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
