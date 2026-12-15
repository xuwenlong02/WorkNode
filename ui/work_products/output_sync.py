"""「产出文档同步」的宿主：AI 改了项目代码之后，自动把产出目录下的 Markdown 文档更新到最新。

- 触发：MainWindow 在每条 run 收尾时把它改过的文件交给 :meth:`OutputSyncController.note_run`
  （哪些算「修改代码」在 :func:`core.documents.output_sync.code_changes`：产出目录里的文档、
  ``.worknode`` 下的工作数据不算——同步 run 自己改的就是它们）。
- 节奏：接连结束的多条 run（流水线的各个节点、并发的任务）只触发一次——等一会儿再同步，
  期间又有改动就重新计时；项目里还有 AI 在跑就继续等。
- 边界：同步 run 只能改产出目录下的文件（``write_scope`` + 不给命令类工具），跑在 ``"_products"``
  轻量工作区里——不占项目的主线会话，也不计入「项目还有 AI 在跑」，否则用户这时发消息会被当成
  分支运行、接不上主线会话。
- 记录：每次同步的触发原因和结论追加到 ``<项目>/.worknode/ai_out/products/output-sync.md``，
  「同步记录」窗口读的就是它。
"""
from ui.i18n import tr
import os
from datetime import datetime
from pathlib import Path

from PyQt6.QtCore import QObject, QTimer, Qt, pyqtSignal

from core.documents.markdown_twins import create_twins
from core.documents.output_sync import (
    SYNC_DISALLOWED, SYNC_LABEL, SYNC_MAX_TURNS, SYNC_SYSTEM_PROMPT, SYNC_TOOLS, build_sync_prompt, code_changes,
)
from core.project.product_documents import markdown_outputs
from core.project.product_settings import product_output_dir, read_product_settings, save_product_settings
from utils.async_worker import run_cpu

#: 一条改了代码的 run 结束后，等这么久再同步（给流水线的下一个节点、接连的 run 留出合并窗口）
DELAY_MS = 15_000


def log_path(project_dir) -> Path:
    return Path(project_dir) / '.worknode' / 'ai_out' / 'products' / 'output-sync.md'


def history(project_dir) -> str:
    """这个项目的同步记录（没有就返回空串；读不到也当没有）。"""
    try:
        return log_path(project_dir).read_text(encoding='utf-8')
    except (OSError, UnicodeError):
        return ''


def prepare(project_dir):
    """同步前的准备（在后台线程做）：给其它格式文档补 Markdown，列出产出目录里的 Markdown。"""
    twins = create_twins(product_output_dir(project_dir))
    return twins, markdown_outputs(project_dir)


class OutputSyncController(QObject):
    status = pyqtSignal(str, str)         # (项目目录, 状态文字)
    settings_changed = pyqtSignal(str)    # 项目的自动同步开关变了

    def __init__(self, runner_getter, host=None):
        super().__init__(host)
        # 运行器用回调取：工作产出面板把它建好之前这里就可能被构造
        self._runner_getter = runner_getter
        self._host = host
        self._pending: dict[str, list[str]] = {}
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self._run_pending)
        self._workers = []        # run_cpu 的 signals 对象（防 GC 丢回调）
        self._live_project = ''   # 正在同步的项目（输出正流进预览，这时不要用记录覆盖它）
        self._preview = None
        self._window = None

    # ------------------------------------------------------------------ 开关
    def enabled(self, project_dir) -> bool:
        return read_product_settings(project_dir).auto_sync if project_dir else False

    def set_enabled(self, project_dir, enabled: bool) -> None:
        """新项目默认开着；关掉后这条 run 的改动不再触发同步（已经排队的照跑）。"""
        if not project_dir:
            return
        try:
            save_product_settings(project_dir, auto_sync=enabled)
        except (OSError, ValueError) as problem:
            self.status.emit(project_dir, '自动同步设置没有保存：' + str(problem))
            return
        self.settings_changed.emit(project_dir)
        if not enabled:
            self._pending.pop(project_dir, None)

    # ------------------------------------------------------------------ 触发
    def note_run(self, project_dir, changed_files) -> bool:
        """一条 AI run 结束了：它改过项目代码就排一次同步。返回这次有没有排上。"""
        changes = code_changes(project_dir, changed_files)
        if not changes or not self.enabled(project_dir):
            return False
        pending = self._pending.setdefault(project_dir, [])
        pending.extend(path for path in changes if path not in pending)
        self._timer.start(DELAY_MS)
        self.status.emit(project_dir, f'代码有改动（{len(pending)} 个文件），稍后把产出文档同步到最新。')
        return True

    def _project_busy(self, project_dir) -> bool:
        """项目的主工作区里还有 AI 在跑（流水线节点、手点的任务）：等它。"""
        try:
            from core.ai_module.client import is_claude_running
            return is_claude_running(os.path.normcase(os.path.abspath(project_dir)))
        except Exception:
            return False

    def _run_pending(self):
        self._timer.stop()   # 手动触发（或到点）时上一次排的计时作废；需要等就重新计时
        project = next(iter(self._pending), '')
        runner = self._runner_getter() if project else None
        if not project or runner is None:
            self._pending.clear()
            return
        if runner.is_running or self._project_busy(project):
            self._timer.start(DELAY_MS)
            return
        self.start(project, changes=self._pending.pop(project))

    # ------------------------------------------------------------------ 执行
    def start(self, project_dir, *, changes=None) -> bool:
        """同步一个项目的产出文档。``changes`` 为 None = 手动同步（有排队的改动就用它）。"""
        runner = self._runner_getter() if project_dir else None
        if runner is None or not project_dir:
            return False
        if runner.is_running:
            self.status.emit(project_dir, '还有 AI 任务在跑，等它结束后再同步产出文档。')
            return False
        if changes is None:
            changes = self._pending.pop(project_dir, [])
        changes = list(changes)
        self.status.emit(project_dir, '正在整理产出目录（给其它格式文档补 Markdown）…')
        self._workers.append(run_cpu(lambda: prepare(project_dir),
                                     lambda prepared: self._launch(project_dir, changes, prepared),
                                     lambda problem: self.status.emit(project_dir, '产出文档同步没有启动：' + str(problem))))
        self._workers = [worker for worker in self._workers if worker is not None][-20:]
        return True

    def _run_options(self, project_dir) -> dict:
        """AI 参数跟项目配置（模型、思考深度等）；工具只留读写文件，写入口径圈在产出目录。"""
        from core.ai_module import ai_config
        from core.ai_module.runtime_choices import panel_run_options
        kwargs = panel_run_options(ai_config.load_config(project_dir),
                                   {'tools': list(SYNC_TOOLS), 'skills': [], 'permission_explicit': True}, 'acceptEdits')
        kwargs['max_turns'] = SYNC_MAX_TURNS if kwargs.get('provider') == 'claude' else None
        kwargs['disallowed_tools'] = list(dict.fromkeys([*(kwargs.get('disallowed_tools') or []), *SYNC_DISALLOWED]))
        kwargs['system_prompt'] = SYNC_SYSTEM_PROMPT + ('\n\n' + kwargs['system_prompt'] if kwargs.get('system_prompt') else '')
        kwargs['write_scope'] = (product_output_dir(project_dir),)
        return kwargs

    def _launch(self, project_dir, changes, prepared):
        twins, documents = prepared
        if twins.created:
            self.status.emit(project_dir, f'已为 {len(twins.created)} 份其它格式文档补了 Markdown（之后只维护 Markdown）。')
        if twins.failed:
            self._log(project_dir, '这些文档没能转换成 Markdown（原文件未动）：\n'
                      + '\n'.join(f'- {Path(path).name}：{reason}' for path, reason in twins.failed) + '\n\n')
        if not documents:
            self.status.emit(project_dir, '产出目录下没有 Markdown 文档，没有需要同步的内容。')
            return
        runner = self._runner_getter()
        if runner is None:
            return
        try:
            kwargs = self._run_options(project_dir)
            prompt = build_sync_prompt(project_dir, changes)
        except Exception as problem:   # 配置读不出来等：如实说，不排进运行器
            self.status.emit(project_dir, '产出文档同步没有启动：' + str(problem))
            return
        results: list[str] = []
        source = f'{len(changes)} 个文件的改动' if changes else '手动同步'
        self._show_log(project_dir)      # 先放好记录，再置「正在同步」：之后的输出流进同一个预览
        self._live_project = project_dir
        started = runner.run(prompt=prompt, cwd=project_dir, run_label=SYNC_LABEL, output_widget=self._output_preview(),
                             on_result=results.append,
                             on_finished=lambda code, error='': self._finished(project_dir, source, results, code, error),
                             fresh_session=True, assistant=None, assistant_scope=None, **kwargs)
        if not started:
            self._live_project = ''
            self.status.emit(project_dir, '产出文档同步没有启动，请稍后再试。')
        else:
            self.status.emit(project_dir, f'正在把产出文档同步到最新（{source}，{len(documents)} 篇 Markdown）…')

    def _finished(self, project_dir, source, results, code, error):
        self._live_project = ''
        runner = self._runner_getter()
        stopped = bool(runner is not None and runner.cancelled)
        summary = (results[-1] if results else '').strip()
        if code or error or stopped:
            outcome = '未完成：' + (error or ('任务已停止。' if stopped else f'任务失败（code {code}）。'))
        else:
            outcome = summary or '（模型没有给出结论）'
        self._log(project_dir, f'### {datetime.now():%Y-%m-%d %H:%M} {SYNC_LABEL}（{source}）\n\n{outcome}\n\n')
        first = outcome.splitlines()[0] if outcome else ''
        done = not (code or error or stopped)
        self.status.emit(project_dir, '产出文档已同步。' + first if done else '产出文档同步' + first)
        self._show_log(project_dir)
        if self._pending:            # 同步期间又有改动，或别的项目在等
            self._timer.start(DELAY_MS)

    # ------------------------------------------------------------------ 记录
    def _log(self, project_dir, text: str) -> None:
        path = log_path(project_dir)
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'a', encoding='utf-8', newline='\n') as stream:
                stream.write(text)
        except OSError:
            pass   # 记录写不进去不影响同步本身

    def _output_preview(self):
        """同步 run 的输出目标 = 「同步记录」窗口里的渲染页（窗口和页都是第一次用到才建）。

        渲染页必须直接建在窗口里、不能先建在面板上再 hide()：显式藏起来的子控件不会随窗口
        show() 重新显示（真机诊断：窗口一直是空白）。
        """
        if self._window is None:
            from ui.widgets.qt import QDialog, QVBoxLayout
            from ui.widgets.markdown_preview import MarkdownPreview
            self._window = QDialog(self._host)
            self._window.setWindowTitle(tr('产出文档同步记录'))
            self._window.resize(820, 600)
            layout = QVBoxLayout(self._window)
            layout.setContentsMargins(8, 8, 8, 8)
            self._preview = MarkdownPreview(self._window)
            layout.addWidget(self._preview)
        return self._preview

    def _show_log(self, project_dir) -> None:
        """预览里放这个项目的同步记录；这个项目正在同步时输出正流进去，不要盖掉。"""
        if self._preview is None or self._live_project == project_dir:
            return
        if getattr(self._preview, '_sync_project', None) != project_dir:
            self._preview._sync_project = project_dir
            self._preview.set_project_path(project_dir)
        self._preview.set_markdown(history(project_dir) or '*还没有同步记录*')

    def show_output(self, project_dir) -> None:
        """「同步记录」窗口：非模态，关掉只是藏起来（下次直接打开）。"""
        if not project_dir:
            return
        self._output_preview()
        self._show_log(project_dir)
        self._window.show()
        self._window.raise_()
        self._window.activateWindow()

    def shutdown(self) -> None:
        self._timer.stop()
        if self._window is not None:
            self._window.hide()
