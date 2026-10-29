"""Lesson parameters must reach the commands registered for execution."""
from pathlib import Path
import tempfile
import unittest

from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.params import format_fence_info
from core.md_plugins.lesson import expand_lesson_template, lesson_description, lesson_variables


class LessonExecutionTests(unittest.TestCase):
    def test_template_variables_are_ordered_deduplicated_and_skip_automatic_directory(self):
        content = ('{{lesson_dir}} {package_name} {{project}} {{device-id}} {package_name}\n'
                   'Write-Output "{{project}}"; @{name="demo"}; { x: 1 }; {$value}; {{not a key}}')
        self.assertEqual(lesson_variables(content), ('package_name', 'project', 'device-id'))
        self.assertEqual(lesson_variables('No variables here. {lesson_dir}'), ())

    def test_build_mode_defaults_and_rejects_invalid_values(self):
        source = 'mode={{build_mode}}'
        for supplied, expected in ((None, 'debug'), ('', 'debug'), ('debug', 'debug'), ('release', 'release'), ('RELEASE', 'release')):
            with self.subTest(supplied=supplied):
                result = expand_lesson_template(source, lesson_file='example.md', parameters={'build_mode': supplied})
                self.assertEqual(result, 'mode=' + expected)
        with self.assertRaisesRegex(ValueError, 'debug 或 release'):
            expand_lesson_template(source, lesson_file='example.md', parameters={'build_mode': 'invalid'})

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
                "```powershell\n{{project}}\n{{lesson_dir}}\n{{extra}}\n```", encoding='utf-8'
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
