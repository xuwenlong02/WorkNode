"""Registry extension, nested instance state and command lifecycle (no AI calls)."""

import json
import re
from html import escape
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.md_plugins import PluginContext, render_markdown
from core.md_plugins.plugin import MarkdownPlugin, PLUGINS, register
from core.md_plugins.execution import compile_document, render_plan
from core.md_plugins.loop import parse_loop, execution_plan, find_loops
from core.md_plugins.loop_preview import render_repository
from core.md_plugins.loop_state import plan_fingerprint


def loop(execution):
    return parse_loop(
        "## 容器\n- repo-a\n- repo-b\n## 提示词\n检查当前仓库\n## 执行\n" + execution,
        {"name": "测试"},
    )


class InstanceTests(unittest.TestCase):
    def test_new_plugin_renders_executes_without_loop_changes(self):
        def compile_new(content, ctx):
            return dict(steps=[("check", content)], edges=[])

        plugin = MarkdownPlugin(
            "new-check",
            lambda body, ctx: "<article>" + escape(body) + "</article>",
            compile=compile_new,
        )
        with patch.dict(PLUGINS):
            register(plugin)
            spec = loop("```new-check\n验证 {{item}}\n```")
            plan = execution_plan(spec, "")
            self.assertEqual(plan["steps"], [("1. check", "验证 {{item}}")])
            html = render_repository(
                spec, plan, dict(item="repo-a", index=1, status="ai_done", step=1)
            )
            self.assertIn("<article>验证 repo-a</article>", html)
            self.assertIn("已完成", html)
            from scripts_verify_loop_plugin import LoopRunner, Pump, accepted

            calls = []

            def launch(row, node, prompt, result, finish):
                calls.append(prompt)
                result(accepted("已验证"))
                finish(0)
                return "mock"

            runner = LoopRunner(
                spec,
                plan["steps"],
                launch=launch,
                changed=lambda: None,
                finished=lambda: None,
                cancel=lambda _: None,
            )
            pump = Pump()
            with patch("ui.loop_runner.QTimer.singleShot", pump.later):
                runner.start()
                pump.drain()
            self.assertEqual(len(calls), 2)
            self.assertIn("验证 repo-b", calls[1])
            self.assertTrue(all(r["step"] == 1 for r in runner.rows))

    def test_nested_tasklist_flowref_states_and_template_unchanged(self):
        chart = (
            "```flowchart {name: 检查}\n[✓] A: 检查 {{item}}\n[] B: 报告\nA --> B\n```"
        )
        execution = "````tasklist {name: 子任务}\n- [ ] 发布检测\n```flowref {name: 检查}\n当前仓库 {{item}}\n```\n- [ ] 补充报告\n整理证据\n````"
        spec = loop(execution)
        plan = execution_plan(spec, chart)
        before = json.dumps(plan, ensure_ascii=False)
        done = render_repository(
            spec,
            plan,
            dict(item="repo-a", index=1, status="running", step=1, in_flight=True),
        )
        pending = render_repository(
            spec, plan, dict(item="repo-b", index=2, status="pending", step=0)
        )
        self.assertIn("task-item-title", done)
        self.assertIn("发布检测", done)
        self.assertIn("flow-canvas", done)
        self.assertIn('data-instance-state="done"', done)
        self.assertIn('data-instance-state="running"', done)
        self.assertNotIn('data-instance-state="done"', pending)
        self.assertNotIn("repo-a", pending)
        self.assertEqual(json.dumps(plan, ensure_ascii=False), before)
        self.assertNotEqual(
            re.findall(r'<marker id="([^"]+)', done),
            re.findall(r'<marker id="([^"]+)', pending),
        )
        # 循环里这一项自己的图 / 任务清单：状态下拉框可用，页面按 data-instance-edit="loop" 把修改交给循环块；
        # 别的实例（流水线节点里的图等）没有这个标记，仍是「实例状态由执行器维护」的只读下拉框
        self.assertIn('data-instance-edit="loop" data-saved-state="', done)
        self.assertNotIn('disabled title="实例状态', done)
        self.assertNotIn("onFlowRunClick", done)

    def test_local_and_ai_tasks_remain_distinct(self):
        spec = loop(
            '````tasklist\n- ( ) 本地验证\n```powershell\nWrite-Output "{{item}}"\n```\n- [ ] 分析结果\n整理日志\n````'
        )
        plan = execution_plan(spec, "")
        self.assertEqual(len(plan["steps"]), 2)
        self.assertEqual(len(plan["executors"]), 1)
        name, body = plan["steps"][0]
        self.assertEqual(plan["executors"][name]["kind"], "local")
        self.assertEqual(body, 'Write-Output "{{item}}"')
        self.assertIn("分析结果", plan["steps"][1][1])

    def test_reference_cycle_missing_and_changed_snapshot(self):
        spec = loop("```flowref {name: 检查}\n```")
        chart = (
            "````flowchart {name: 检查}\n[] A: 分析\n```flowref {name: 检查}\n```\n````"
        )
        with self.assertRaisesRegex(ValueError, "循环"):
            execution_plan(spec, chart)
        with self.assertRaisesRegex(ValueError, "唯一匹配"):
            execution_plan(spec, "")
        chart = "```flowchart {name: 检查}\n[] A: 分析\n```"
        self.assertNotEqual(
            plan_fingerprint(spec, execution_plan(spec, chart)),
            plan_fingerprint(spec, execution_plan(spec, chart.replace("分析", "测试"))),
        )

    def test_display_only_and_code_sample_shielding(self):
        with patch.dict(PLUGINS):
            register(
                MarkdownPlugin(
                    "notice", lambda body, ctx: "<aside>" + escape(body) + "</aside>"
                )
            )
            plan = compile_document("```notice\n提示\n```", PluginContext())
            self.assertEqual(plan["steps"], [])
            self.assertIn("<aside>提示</aside>", render_plan(plan, PluginContext()))
            sample = "````python\n```notice\n示例\n```\n````"
            plan = compile_document(sample, PluginContext())
            self.assertEqual(len(plan["steps"]), 1)
            self.assertEqual(plan["steps"][0][1], sample)

    def test_custom_container_discovery_and_context_isolation(self):
        seen = []

        def container(body, ctx):
            seen.append(dict(ctx.args))
            html = render_markdown(body, ctx)
            self.assertEqual(ctx.args, {"name": "outer"})
            return html

        with patch.dict(PLUGINS):
            register(MarkdownPlugin("custom-box", container, container=True))
            register(
                MarkdownPlugin(
                    "child",
                    lambda body, ctx: seen.append(dict(ctx.args)) or "<i>child</i>",
                )
            )
            html = render_markdown(
                "````custom-box {name: outer}\n```child {name: inner}\nx\n```\n````",
                PluginContext(),
            )
            self.assertIn("<i>child</i>", html)
            self.assertEqual(seen, [{"name": "outer"}, {"name": "inner"}])
            raw = "`````custom-box\n````loop {name: test}\n## 容器\n- a\n## 提示词\n检查\n## 执行\n分析\n````\n`````"
            self.assertEqual(len(find_loops(raw)), 1)

    def test_invalid_dependency_graph_and_nested_loop_are_explicit(self):
        with patch.dict(PLUGINS):
            register(
                MarkdownPlugin(
                    "bad",
                    lambda body, ctx: "",
                    compile=lambda body, ctx: dict(
                        steps=[("a", "x")], edges=[("a", "a")]
                    ),
                )
            )
            with self.assertRaisesRegex(ValueError, "循环依赖"):
                compile_document("```bad\nx\n```", PluginContext())
        with self.assertRaisesRegex(ValueError, "再次调度循环"):
            execution_plan(loop("```loop\n内容\n```"), "")

    def test_local_adapter_success_failure_missing_log_and_stop(self):
        from scripts_verify_loop_plugin import app
        from PyQt6.QtCore import QObject, pyqtSignal
        from ui.plugin_command import PluginCommand
        from core.md_plugins.loop_completion import parse_completion

        class FakeRunner(QObject):
            job_finished = pyqtSignal(str, int, str)

            def __init__(self, cwd, parent):
                super().__init__(parent)
                self.cwd = cwd
                self.stopped = False

            def run(self, terminal, command):
                self.command = command
                return "job"

            def stop_current(self):
                self.stopped = True

        for code, path in [(0, "log.txt"), (1, "log.txt"), (0, "")]:
            results = []
            finished = []
            command = PluginCommand(
                "repo-a",
                results.append,
                lambda *a: finished.append(a),
                runner_factory=FakeRunner,
            )
            command.start("powershell", "Write-Output 1")
            command.stop()
            self.assertTrue(command.runner.stopped)
            command.runner.job_finished.emit("job", code, path)
            self.assertEqual(finished[0][0], code)
            if code == 0 and path:
                self.assertEqual(parse_completion(results[0])["status"], "completed")
            else:
                with self.assertRaises(ValueError):
                    parse_completion(results[0])

    def test_host_local_dispatch_has_per_repository_cwd_and_no_ai_call(self):
        from scripts_verify_loop_plugin import (
            QWidget,
            LoopController,
            SimpleNamespace,
            tempfile,
            Pump,
            accepted,
        )

        class FakeCommand:
            calls = []

            def __init__(self, cwd, result, finished, parent):
                self.cwd, self.result, self.finished = cwd, result, finished
                self.calls.append(self)

            def start(self, terminal, command):
                self.terminal, self.command = terminal, command

            def stop(self):
                pass

            def deleteLater(self):
                pass

        with tempfile.TemporaryDirectory() as root:
            for item in ["repo-a", "repo-b"]:
                (Path(root) / item).mkdir()
            source = "````loop {name: 本地, concurrency: 2}\n## 容器\n- repo-a\n- repo-b\n## 提示词\n验证\n## 执行\n```powershell\nWrite-Output {{item}}\n```\n````"
            spec = find_loops(source)[0]
            panel = QWidget()
            panel._project = SimpleNamespace(local_path=root)
            panel._workspace = None
            panel._main_window = object()
            panel.editor = SimpleNamespace(document_text=lambda: source)
            panel._build_system_prompt = lambda *a, **kw: "constraints"
            panel.ai_assistant = SimpleNamespace(
                # add_run 现在带 scope / stop 关键字参数：假件只认登记号
                add_run=lambda *a, **k: None, remove_run=lambda *a, **k: None
            )
            panel.ai_output_signal = SimpleNamespace(emit=lambda _: None)
            panel._dispatch_ai_run = lambda *a, **kw: self.fail("本地命令不应调用 AI")
            controller = LoopController(panel)
            pump = Pump()
            with patch("ui.plugin_command.PluginCommand", FakeCommand), patch(
                "ui.loop_runner.QTimer.singleShot", pump.later
            ), patch.object(controller, "show_status"):
                controller.action(spec.key, "run")
                pump.drain()
                self.assertEqual(
                    {Path(c.cwd).name for c in FakeCommand.calls}, {"repo-a", "repo-b"}
                )
                self.assertEqual(
                    {c.command for c in FakeCommand.calls},
                    {"Write-Output repo-a", "Write-Output repo-b"},
                )
                for call in FakeCommand.calls:
                    call.result(accepted("命令成功"))
                    call.finished(0)
                pump.drain()
                self.assertFalse(controller.active)
                saved = json.loads(
                    next(Path(root).glob(".worknode/loop_runs/*/*.json")).read_text(
                        encoding="utf-8"
                    )
                )
                self.assertTrue(all(row["step"] == 1 for row in saved["rows"]))
            panel.close()


if __name__ == "__main__":
    unittest.main()
