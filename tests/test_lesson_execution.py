"""Lesson parameters must reach the commands registered for execution."""
from pathlib import Path
import tempfile
import unittest

from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.params import format_fence_info


class LessonExecutionTests(unittest.TestCase):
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

    def test_deveco_lesson_registers_four_independent_steps(self):
        directory = Path(__file__).resolve().parents[1] / "externals/lessons"
        if not (directory / "deveco-cli-build-sign-install.md").is_file():
            self.skipTest("Optional external lesson library is not installed")
        _, commands = self.render_lesson(
            directory, name="deveco-cli-build-sign-install", param="E:/project's files/$sample"
        )
        self.assertEqual(len(commands), 4)
        for command, step in zip(commands, ('Sync', 'Sign', 'Build', 'Install')):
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

    def test_actual_preview_pipeline_renders_four_buttons_for_both_reference_formats(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        from ui.markdown_preview import MarkdownPreview

        directory = Path(__file__).resolve().parents[1] / 'externals/lessons'
        if not (directory / 'deveco-cli-build-sign-install.md').is_file():
            self.skipTest('Optional external lesson library is not installed')
        for document in (
            '```lesson { name: "deveco-cli-build-sign-install", param: "E:/sample project" }\n```',
            '@LESSON deveco-cli-build-sign-install(project=E:/sample project)',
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
                self.assertEqual(html.count('class="exec-btn '), 4)
                self.assertEqual(len(preview._code_blocks), 4)
                for index, step in enumerate(('Sync', 'Sign', 'Build', 'Install')):
                    self.assertIn(f'onExecClicked({index},', html)
                    self.assertIn(f'-Step {step}', preview._code_blocks[index]['code'])
                    self.assertIn('E:/sample project', preview._code_blocks[index]['code'])

    def test_flutter_lesson_renders_and_executes_twelve_independent_powershell_commands(self):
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
                'param([string]$ProjectDirectory, [string]$Step)\n'
                '@{project=$ProjectDirectory;step=$Step} | ConvertTo-Json -Compress\n', encoding='utf-8'
            )
            project = "E:/project's files/$sample/\u4e2d\u6587"
            html, commands = self.render_lesson(directory, name='flutter_test', param=project)
            steps = ('Pub', 'Sign', 'Build', 'Install', 'Environment', 'Analyze', 'Test',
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
                    self.assertEqual(json.loads(result.stdout), dict(project=project, step=step))


if __name__ == "__main__":
    unittest.main()
