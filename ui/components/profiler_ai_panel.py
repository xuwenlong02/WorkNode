"""Explicit, cancellable AI analysis with a native Markdown report viewer."""
from __future__ import annotations

from ui.i18n import tr
import copy
import json
from pathlib import Path
import threading
import uuid

from PyQt6.QtCore import QObject, Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                            QPlainTextEdit, QTextBrowser, QFileDialog, QDialog)

from core.profiling.ai_report import (MAX_REPORT_BYTES, analysis_config, analysis_prompt,
                                     atomic_text, build_evidence, load_report, save_report)
from core.profiling.store import ArtifactStore


class _Events(QObject):
    prepared = pyqtSignal(str, object, object, str)
    output = pyqtSignal(str, str, str)
    error = pyqtSignal(str, str)
    finished = pyqtSignal(str, int, str)


class _ReportBrowser(QTextBrowser):
    def loadResource(self, resource_type, url):
        # Imported AI Markdown must not read local images or fetch remote resources.
        return None


class ProfilerAIWidget(QWidget):
    """AI starts only through analyze(); switches invalidate all previous callbacks.

    ``submit(fn)`` is injectable for SDK-free tests and queues preparation work.
    ``runner`` and ``stopper`` have the existing run_claude / stop_claude contracts.
    """
    report_saved = pyqtSignal(str)

    def __init__(self, parent=None, *, runner=None, stopper=None, config_loader=None,
                 submit=None):
        super().__init__(parent)
        self.workspace = ''
        self.record = None
        self._runner = runner
        self._stopper = stopper
        self._config_loader = config_loader
        self._submit = submit or self._background
        self._closed = False
        self._run = None
        self._markdown = ''
        self._evidence = None
        self._saved_report = False
        self._events = _Events(self)
        self._events.prepared.connect(self._prepared)
        self._events.output.connect(self._output)
        self._events.error.connect(self._error)
        self._events.finished.connect(self._finished)
        self._render_timer = QTimer(self)
        self._render_timer.setSingleShot(True)
        self._render_timer.setInterval(120)
        self._render_timer.timeout.connect(self._render)
        self._build_ui()
        self._update_buttons()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        note = QLabel(tr('AI 分析当前记录的摘要、诊断与时间线，沿用项目 AI 配置；点击后才发送证据。'
                      '二进制 Trace 不发送，缺少堆或竞争检测数据时会明确说明。'))
        note.setWordWrap(True)
        layout.addWidget(note)
        self.question = QPlainTextEdit()
        self.question.setPlaceholderText(tr('希望重点分析的问题（可选），如：频繁页面切换后的内存增长'))
        self.question.setMaximumHeight(80)
        layout.addWidget(self.question)
        row = QHBoxLayout()
        self.analyze_button = QPushButton(tr('AI 分析'))
        self.analyze_button.clicked.connect(self.analyze)
        self.stop_button = QPushButton(tr('停止'))
        self.stop_button.clicked.connect(self.cancel)
        self.evidence_button = QPushButton(tr('查看证据'))
        self.evidence_button.clicked.connect(self.show_evidence)
        self.open_button = QPushButton(tr('打开报告'))
        self.open_button.clicked.connect(self.open_report)
        self.export_button = QPushButton(tr('导出 Markdown'))
        self.export_button.clicked.connect(self.export_report)
        for button in (self.analyze_button, self.stop_button, self.evidence_button,
                       self.open_button, self.export_button):
            row.addWidget(button)
        row.addStretch(1)
        layout.addLayout(row)
        self.status = QLabel(tr('选择记录后可运行 AI 分析'))
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.viewer = _ReportBrowser()
        self.viewer.setOpenLinks(False)
        self.viewer.setOpenExternalLinks(False)
        self.viewer.anchorClicked.connect(self._open_link)
        layout.addWidget(self.viewer, 1)

    @staticmethod
    def _background(function):
        threading.Thread(target=function, daemon=True, name='profiler-ai').start()

    def _emit(self, name, *args):
        if not self._closed:
            try:
                getattr(self._events, name).emit(*args)
            except RuntimeError:
                pass  # Native widget was deleted while the SDK was finishing.

    def _update_buttons(self):
        ready = bool(self.workspace and self.record and not self._closed)
        self.analyze_button.setEnabled(ready and self._run is None)
        self.stop_button.setEnabled(self._run is not None)
        self.question.setEnabled(self._run is None)
        self.export_button.setEnabled(bool(self._markdown) and self._run is None)
        self.open_button.setEnabled(self._saved_report and self._run is None)
        self.evidence_button.setEnabled(self._evidence is not None)

    def set_record(self, workspace, record):
        workspace = str(Path(workspace).resolve()) if workspace else ''
        new_id = record.get('id', '') if isinstance(record, dict) else ''
        old_id = self.record.get('id', '') if self.record else ''
        if workspace == self.workspace and new_id == old_id:
            # Refresh updated local diagnostics without disrupting an active AI run.
            self.record = copy.deepcopy(record) if record else None
            return
        self.cancel()
        self.workspace = workspace
        self.record = copy.deepcopy(record) if record else None
        self._markdown, self._evidence = '', None
        self._saved_report = False
        self.viewer.clear()
        self.status.setText(tr('点击 AI 分析，仅发送当前记录的有界证据') if new_id else tr('选择记录后可运行 AI 分析'))
        if workspace and new_id:
            try:
                self._markdown, self._evidence, warning = load_report(workspace, new_id)
                if self._markdown:
                    self._saved_report = True
                    self._render()
                    self.status.setText(warning or '已载入此记录保存的 AI 报告与匹配的证据')
            except (ValueError, OSError, RuntimeError) as exc:
                self.status.setText('保存的 AI 报告无法载入：' + str(exc))
        self._update_buttons()

    def analyze(self):
        if self._closed or self._run is not None or not self.workspace or not self.record:
            return
        workspace, record = self.workspace, copy.deepcopy(self.record)
        token = uuid.uuid4().hex
        client_key = f'profiler:{workspace}:{record.get("id", "")}:{token}'
        cancel = threading.Event()
        self._run = dict(token=token, client_key=client_key, workspace=workspace,
                         record_id=record.get('id', ''), cancel=cancel,
                         question=self.question.toPlainText(), started=False,
                         assistant=[], result='', errors=[])
        self._markdown = ''
        self._evidence = None
        self._saved_report = False
        self.viewer.clear()
        self.status.setText(tr('正在核实原始哈希并准备 AI 证据…'))
        self._update_buttons()

        def prepare():
            try:
                evidence = build_evidence(workspace, record, cancel)
                if cancel.is_set():
                    return
                loader = self._config_loader
                if loader is None:
                    from core.ai_module.ai_config import load_config
                    loader = load_config
                config = analysis_config(loader(workspace), ArtifactStore(workspace).directory(record['id']))
                self._emit('prepared', token, evidence, config, '')
            except Exception as exc:
                self._emit('prepared', token, None, None, str(exc))
        try:
            self._submit(prepare)
        except Exception as exc:
            self._prepared(token, None, None, str(exc))

    def _active(self, token):
        return bool(not self._closed and self._run and self._run['token'] == token)

    def _prepared(self, token, evidence, config, error):
        if not self._active(token):
            return
        if error:
            self._finished(token, 1, error)
            return
        self._evidence = evidence
        self._run['started'] = True
        self.status.setText(tr('AI 正在分析；报告中的 E 行号可在“查看证据”中核对'))
        self._update_buttons()
        try:
            runner = self._runner
            if runner is None:
                from core.ai_module import run_claude
                runner = run_claude
            runner(user_prompt=analysis_prompt(evidence, self._run['question']), config=config,
                   client_key=self._run['client_key'],
                   on_output=lambda text, subtype='': self._emit('output', token, str(text), str(subtype)),
                   on_error=lambda text: self._emit('error', token, str(text)),
                   on_finished=lambda code, error='': self._emit('finished', token, int(code), str(error or '')))
        except Exception as exc:
            self._finished(token, 1, str(exc))

    def _output(self, token, text, subtype):
        if not self._active(token) or subtype not in ('assistant', 'success'):
            return
        run = self._run
        if subtype == 'success':
            run['result'] = text
        else:
            run['assistant'].append(text)
        candidate = run['result'] or '\n\n'.join(run['assistant'])
        if len(candidate.encode('utf8')) > MAX_REPORT_BYTES:
            self.cancel()
            self.status.setText(tr('AI 输出超过 256 KiB 上限，已停止；已有内容保留在界面。'))
            return
        self._markdown = candidate
        if not self._render_timer.isActive():
            self._render_timer.start()

    def _error(self, token, text):
        if self._active(token) and text:
            self._run['errors'] = (self._run['errors'] + [text[:4000]])[-10:]
            self.status.setText(text[:4000])

    def _render(self):
        self.viewer.setMarkdown(self._markdown)

    def _finished(self, token, code, error):
        if not self._active(token):
            return
        run, self._run = self._run, None
        self._release_client(run)
        self._render_timer.stop()
        self._render()
        if code or not self._markdown.strip():
            message = error or '\n'.join(run['errors']) or f'退出码 {code}，未返回报告'
            self.status.setText('AI 分析未完成：' + message[:4000])
        else:
            try:
                path = save_report(run['workspace'], run['record_id'], self._markdown, self._evidence)
                self._saved_report = True
                self.status.setText(tr('分析完成，Markdown 与证据已保存到此记录目录'))
                self.report_saved.emit(str(path))
            except Exception as exc:
                self.status.setText('报告已显示，但保存失败：' + str(exc))
        self._update_buttons()

    def cancel(self):
        run, self._run = self._run, None
        self._render_timer.stop()
        if run is None:
            return
        run['cancel'].set()
        if run['started']:
            key = run['client_key']
            stopper = self._stopper

            def stop():
                try:
                    if stopper is None:
                        from core.ai_module import remove_client
                        remove_client(key)
                    else:
                        stopper(key)
                except Exception:
                    pass
            # stop_claude may join an SDK thread, so never run it on the GUI thread.
            self._background(stop)
        self._render()
        self.status.setText(tr('已停止 AI 分析，迟到的输出不会写入记录'))
        self._update_buttons()

    def _release_client(self, run):
        if self._runner is not None or not run['started']:
            return
        key = run['client_key']

        def release():
            try:
                from core.ai_module import remove_client
                remove_client(key)
            except Exception:
                pass
        self._background(release)

    def close_workspace(self, workspace):
        if workspace and str(Path(workspace).resolve()) == self.workspace:
            self.set_record('', None)

    def shutdown(self):
        self.cancel()
        self._closed = True
        self._update_buttons()

    def show_evidence(self):
        if self._evidence is None:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('AI 分析证据 · E 行号'))
        dialog.resize(900, 650)
        layout = QVBoxLayout(dialog)
        view = QPlainTextEdit()
        view.setReadOnly(True)
        text = json.dumps(self._evidence, ensure_ascii=False, indent=2, allow_nan=False)
        view.setPlainText('\n'.join(f'E{index:05d} | {line}'
                                    for index, line in enumerate(text.splitlines(), 1)))
        layout.addWidget(view)
        dialog.exec()

    def _report_path(self):
        if self.workspace and self.record:
            return ArtifactStore(self.workspace).file(self.record['id'], 'ai-report.md')
        return None

    def open_report(self):
        try:
            path = self._report_path()
            if self._saved_report and path and path.is_file():
                QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
            else:
                self.status.setText(tr('尚未保存报告，可点击“导出 Markdown”保存界面上的内容'))
        except (ValueError, OSError, RuntimeError) as exc:
            self.status.setText(str(exc))

    def export_report(self):
        if not self._markdown:
            return
        path, _ = QFileDialog.getSaveFileName(self, tr('导出 AI 性能分析'),
                                             str(Path(self.workspace) / 'profiler-ai-report.md'),
                                             'Markdown (*.md)')
        if path:
            try:
                atomic_text(path, self._markdown)
                self.status.setText('报告已导出：' + path)
            except OSError as exc:
                self.status.setText('导出失败：' + str(exc))

    @staticmethod
    def _open_link(url):
        if url.scheme() in ('https', 'http'):
            QDesktopServices.openUrl(url)
