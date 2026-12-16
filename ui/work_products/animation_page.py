"""Feature explanations: project-owned video jobs, provider usage and native playback."""
from ui.i18n import tr
import json
import os
from pathlib import Path

from PyQt6 import sip
from PyQt6.QtCore import Qt, QTimer, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton, QSpinBox, QSplitter,
    QTabWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget)

from core.handdraw import jobs, runtime
from ui.components.ai_assistant import AIAssistant
from ui.components.video_player import VideoPlayer
from ui.widgets.markdown_preview import MarkdownPreview
from ui.work_products.ai_runner import ProductsAIRunner
from ui.work_products.ai_requests import ensure_ai_output, prune_ai_outputs, run_document_ai, sync_assistant_choices
from utils.async_worker import run_cpu


class AnimationPage(QWidget):
    log_signal = pyqtSignal(str)
    status_changed = pyqtSignal(str)

    def __init__(self, main_window=None, ai_runner=None, parent=None):
        super().__init__(parent)
        self._main_window = main_window
        # Video jobs have their own queue; stopping one never stops a document task.
        self._ai_runner = ai_runner or ProductsAIRunner(main_window, self)
        self._project_dir = ''
        self._selected_job = None
        self._environment_ready = False
        self._workers = []
        self._preparing = False
        self._pending_job = None
        self._usage_rows = None
        self.ai_output = None
        self._ai_outputs = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter, 1)
        left = QWidget()
        left.setMinimumWidth(330)
        controls = QVBoxLayout(left)
        form = QFormLayout()
        self.feature = ChoiceBox()
        self.feature.setEditable(True)
        self.feature.setPlaceholderText(tr('选择项目功能点，或直接填写主题'))
        self.feature.currentIndexChanged.connect(self._feature_changed)
        form.addRow(tr('讲解功能'), self.feature)
        self.duration = QSpinBox()
        self.duration.setRange(10, 600)
        self.duration.setValue(60)
        self.duration.setSuffix(' 秒左右')
        form.addRow(tr('目标时长'), self.duration)
        self.orientation = ChoiceBox()
        self.orientation.addItems(['横屏 · 功能演示', '竖屏 · 短视频'])
        form.addRow(tr('画面比例'), self.orientation)
        self.voice = ChoiceBox()
        self.voice.addItem(tr('系统中文配音（Windows 离线）'), 'system')
        self.voice.addItem(tr('使用已有配音后端 / 现成旁白'), 'configured')
        if os.name != 'nt':
            self.voice.setCurrentIndex(1)
        form.addRow(tr('旁白'), self.voice)
        controls.addLayout(form)
        self.instructions = QPlainTextEdit()
        self.instructions.setPlaceholderText(tr('用几句话说明要讲什么、面向谁，以及希望强调的操作或原理。也可粘贴完整内容。'))
        self.instructions.setMinimumHeight(80)
        self.instructions.setMaximumHeight(150)
        controls.addWidget(self.instructions)
        row = QHBoxLayout()
        reference = QPushButton(tr('添加参考资料…'))
        reference.clicked.connect(self._choose_references)
        row.addWidget(reference)
        self.generate_button = QPushButton(tr('🤖 AI 协助 · 生成动画'))
        self.generate_button.setToolTip(tr('使用本项目 AI 协助的服务、模型和权限配置；发送后自动准备缺少的渲染依赖。'))
        self.generate_button.clicked.connect(self.generate)
        row.addWidget(self.generate_button)
        self.stop_button = QPushButton(tr('停止制作'))
        self.stop_button.setToolTip(tr('有制作任务或等待环境准备的任务时可停止'))
        self.stop_button.clicked.connect(self._stop)
        row.addWidget(self.stop_button)
        controls.addLayout(row)
        self.environment_label = QLabel(tr('首次使用请准备生成环境。'))
        self.environment_label.setWordWrap(True)
        controls.addWidget(self.environment_label)
        row = QHBoxLayout()
        self.setup_button = QPushButton(tr('准备生成环境'))
        self.setup_button.setToolTip(tr('下载固定版本的原库、独立 Python 依赖及 FFmpeg；不改动 WorkNode 的 Python 环境。'))
        self.setup_button.clicked.connect(self.prepare_environment)
        row.addWidget(self.setup_button)
        self.check_button = QPushButton(tr('检查环境'))
        self.check_button.clicked.connect(self.check_environment)
        row.addWidget(self.check_button)
        controls.addLayout(row)
        controls.addWidget(QLabel(tr('本项目的动画讲解')))
        self.job_list = QListWidget()
        self.job_list.setMinimumHeight(75)
        self.job_list.currentItemChanged.connect(self._job_selected)
        controls.addWidget(self.job_list, 1)
        splitter.addWidget(left)

        self.tabs = QTabWidget()
        player_page = QWidget()
        player_layout = QVBoxLayout(player_page)
        self.video_player = VideoPlayer()
        self.video_player.status_changed.connect(self._report)
        player_layout.addWidget(self.video_player, 1)
        row = QHBoxLayout()
        row.addStretch()
        export = QPushButton(tr('导出成片…'))
        export.clicked.connect(self._export)
        row.addWidget(export)
        folder = QPushButton(tr('打开制作目录'))
        folder.clicked.connect(self._open_folder)
        row.addWidget(folder)
        player_layout.addLayout(row)
        self.tabs.addTab(player_page, tr('视频播放'))
        self.request_preview = QPlainTextEdit()
        self.request_preview.setReadOnly(True)
        self.tabs.addTab(self.request_preview, tr('任务与制作记录'))
        usage_page = QWidget()
        usage_layout = QVBoxLayout(usage_page)
        self.usage_table = QTableWidget(0, 8)
        self.usage_table.setHorizontalHeaderLabels([tr('来源'), tr('模型'), tr('阶段'), tr('输入'), tr('输出'), tr('缓存读'), tr('缓存写'), tr('费用 USD')])
        self.usage_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        usage_layout.addWidget(self.usage_table)
        usage_layout.addWidget(QLabel(tr('只统计服务实际返回的用量。部分生图、配音服务不提供 token 或费用，不能视为免费。')))
        self.tabs.addTab(usage_page, tr('Token 消耗明细'))
        splitter.addWidget(self.tabs)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([390, 850])
        self.usage_label = QLabel(tr('本次任务：用量尚未报告'))
        self.project_usage_label = QLabel(tr('本项目动画累计：用量尚未报告'))
        self.usage_note = QLabel(tr('脚本、分镜与生图可能分多次调用；服务上报后更新。未返回的额外生图/配音消耗不包含在已报告总数中。'))
        self.usage_note.setWordWrap(True)
        for widget in (self.usage_label, self.project_usage_label, self.usage_note):
            widget.setWordWrap(True)
            layout.addWidget(widget)
        self.status = QLabel(tr('选择一个功能点或填写讲解内容，然后生成。'))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.ai_assistant = AIAssistant(self)
        self.ai_assistant.hide()
        self.ai_assistant.ai_output_signal.connect(self._report)
        self.ai_assistant.window_opened.connect(lambda: sync_assistant_choices(self))
        self.ai_assistant.run_stop_requested.connect(self._stop)
        self._ai_runner.state_changed.connect(lambda _running: self._sync())
        self.timer = QTimer(self)
        self.timer.setInterval(1500)
        self.timer.timeout.connect(lambda: self._refresh_usage() if self.isVisible() else None)
        self.timer.start()
        self._sync()

    def _report(self, text):
        self.status.setText(text)
        self.status_changed.emit(text)
        self.log_signal.emit(text + '\n')

    _report_ai_status = _report

    def _sync(self):
        self.generate_button.setEnabled(bool(self._project_dir))
        self.stop_button.setEnabled(self._ai_runner.is_running or self._pending_job is not None)
        self.setup_button.setEnabled(not self._preparing)
        self.check_button.setEnabled(not self._preparing)

    def _stop(self):
        self._pending_job = None
        self._ai_runner.stop()
        self._sync()
        self._report('已停止提交和制作；已下载的渲染依赖会保留。')

    def set_project(self, project_dir, project_name=''):
        if project_dir == self._project_dir:
            return
        self._project_dir = project_dir or ''
        self._selected_job = None
        self._pending_job = None
        self.video_player.set_source(message='选择已生成的任务，或打开本地视频进行播放。')
        self.instructions.clear()
        self.feature.blockSignals(True)
        self.feature.clear()
        self.feature.addItem(tr('自定义讲解主题'), '')
        try:
            for title, content in jobs.feature_choices(project_dir):
                self.feature.addItem(title, content)
        except (OSError, ValueError) as error:
            self._report('功能点读取失败：' + str(error))
        self.feature.setCurrentIndex(0)
        self.feature.blockSignals(False)
        self.ai_assistant.set_scope(('handdraw-video', self._project_dir))
        if self.ai_output is not None:
            self.tabs.removeTab(self.tabs.indexOf(self.ai_output))
            self.ai_output = None
        prune_ai_outputs(self)
        self.refresh_files()
        self._sync()

    def _feature_changed(self):
        self.feature.setToolTip(self.feature.currentData() or '也可直接输入要讲解的功能名称')

    def _choose_references(self):
        files, _ = QFileDialog.getOpenFileNames(self, tr('选择讲解参考资料'), self._project_dir)
        if files:
            self.instructions.appendPlainText('\n参考资料（只读）：\n' + '\n'.join(files))

    def _environment_task(self, action, message='正在检查生成环境…'):
        if self._preparing:
            return
        self._preparing = True
        self.environment_label.setText(message)
        self._sync()
        def finished(report):
            if sip.isdeleted(self):
                return
            self._preparing = False
            self._environment_ready = report['ready']
            self.environment_label.setText(report['message'])
            pending = self._pending_job
            if pending:
                if self._environment_ready:
                    self._pending_job = None
                    self._start_job(*pending)
                elif action is runtime.environment_report:
                    self.prepare_environment()
                else:
                    self._pending_job = None
                    self._report('环境准备失败，任务未提交；可重试。' + report['message'])
            self._sync()
        def failed(error):
            finished({'ready': False, 'message': '环境准备失败：' + str(error)})
        self._workers.append(run_cpu(action, finished, failed))

    def prepare_environment(self):
        self._environment_task(runtime.install_runtime, '正在准备独立视频生成环境，首次需下载依赖和 FFmpeg…')

    def check_environment(self):
        self._environment_task(runtime.environment_report)

    def _ai_output_file(self):
        return jobs.jobs_dir(self._project_dir) / 'ai-output.md'

    def _ensure_ai_output(self):
        return ensure_ai_output(self, MarkdownPreview)

    def generate(self):
        project = self._project_dir
        if not project:
            self._report('请先选择项目。')
            return
        feature = self.feature.currentText().strip()
        if self.feature.currentIndex() == 0 and feature == '自定义讲解主题':
            feature = ''
        content = self.instructions.toPlainText().strip()
        if self.feature.currentData():
            content += '\n\n功能点原始说明：\n' + self.feature.currentData()
        options = dict(seconds=self.duration.value(), landscape=self.orientation.currentIndex() == 0,
                       voice=self.voice.currentData())
        def confirmed(extra, permission, model_options):
            if project != self._project_dir:
                return
            if self._pending_job is not None:
                self._report('已有任务等待环境就绪，可先停止制作再提交新的要求。')
                return
            requirements = '\n\n'.join(x for x in (content, extra.strip()) if x)
            if not feature and not requirements:
                self._report('请填写讲解内容，或选择 / 输入一个功能点。')
                return
            request = (project, feature, requirements, options, permission, model_options)
            if self._environment_ready:
                self._start_job(*request)
            else:
                self._pending_job = request
                self._report('正在准备渲染环境，完成后自动提交到本项目 AI；页面可继续操作。')
                if not self._preparing:
                    self.prepare_environment()
                self._sync()
        self.ai_assistant.request_execution('生成手绘动画讲解', confirmed)

    def _start_job(self, project, feature, content, settings, permission, model_options):
        try:
            directory = jobs.create_job(project, feature, content, **settings)
            record = jobs.save_job(directory)
            prompt = runtime.generation_prompt(directory, record)
            (directory / 'generation-prompt.md').write_text(prompt, encoding='utf-8')
        except (OSError, ValueError) as error:
            self._report('无法创建制作任务：' + str(error))
            return
        self.refresh_files(keep=directory)
        def usage(value):
            try:
                jobs.append_usage(directory, value)
            except OSError as error:
                self._report('Token 用量保存失败：' + str(error))
            self._refresh_usage()
        def prepare():
            jobs.save_job(directory, status='running')
            return {'prompt': prompt, 'fresh_session': True}
        def finished(code, error=''):
            status, problem = 'failed', error
            if self._ai_runner.cancelled:
                status, problem = 'stopped', '用户已停止制作'
            elif code == 0 and not error:
                self._workers.append(run_cpu(lambda: runtime.validate_video(directory),
                    lambda _path: finalized('completed', ''), lambda message: finalized('failed', message)))
                return
            finalized(status, problem)
        def finalized(status, problem):
            try:
                jobs.save_job(directory, status=status, error=problem)
            except (OSError, ValueError) as error:
                self.log_signal.emit(f'制作状态保存失败（{directory}）：{error}\n')
                if project == self._project_dir:
                    self._report('制作状态未能保存，请保留制作目录并检查存储空间。')
                return
            if project == self._project_dir:
                self.refresh_files(keep=self._selected_job)
                if self._selected_job == directory:
                    self._load_selected()
                    if status == 'completed':
                        self.tabs.setCurrentIndex(0)
                self._report('动画已生成，可在“视频播放”中直接播放。' if status == 'completed' else '制作未完成：' + (problem or 'AI 未返回有效成片'))
        started = run_document_ai(self, prompt, '动画讲解 · ' + (feature or content[:20]), permission, model_options,
                                  finished, on_usage=usage, fresh_session=True, prepare_request=prepare)
        if not started:
            jobs.save_job(directory, status='failed', error='AI 未启动')
            self.refresh_files(keep=directory)

    def refresh_files(self, keep=None):
        keep = Path(keep) if keep else self._selected_job
        self.job_list.blockSignals(True)
        self.job_list.clear()
        selected = None
        for directory, record in jobs.list_jobs(self._project_dir):
            item = QListWidgetItem(self._job_label(record))
            item.setToolTip(record['created_at'] + '\n' + str(directory))
            item.setData(Qt.ItemDataRole.UserRole, str(directory))
            self.job_list.addItem(item)
            if directory == keep:
                selected = item
        self.job_list.blockSignals(False)
        if selected is not None or self.job_list.count():
            self.job_list.setCurrentItem(selected or self.job_list.item(0))
        else:
            self._selected_job = None
            self.request_preview.clear()
            self.video_player.set_source(message='本项目还没有动画。点击 AI 协助制作，或打开本地视频播放。')
        self._refresh_usage()
        self._sync()

    def _job_selected(self, current, previous):
        self._selected_job = Path(current.data(Qt.ItemDataRole.UserRole)) if current else None
        self._load_selected()

    def _load_selected(self):
        if self._selected_job:
            try:
                record = json.loads((self._selected_job / 'request.json').read_text(encoding='utf-8'))
                details = [f"讲解功能：{record['feature'] or '自定义内容'}",
                           f"制作状态：{jobs.STATUS_LABELS.get(record['status'], record['status'])}",
                           f"创建时间：{record['created_at']}", f"目标时长：约 {record['seconds']} 秒",
                           '\n讲解要求：\n' + record['content']]
                if record.get('error'):
                    details.append('\n未完成原因：\n' + record['error'])
                script = self._selected_job / 'job.json'
                try:
                    manifest = json.loads(script.read_text(encoding='utf-8'))
                    narration = '\n\n'.join(str(beat.get('text', '')) for page in manifest.get('pages', [])
                                              for beat in page.get('beats', []))
                    if narration:
                        details.append('\n当前口播稿：\n' + narration)
                except (OSError, ValueError):
                    pass  # The agent may still be writing the production script.
                details.append('\n制作目录：' + str(self._selected_job))
                self.request_preview.setPlainText('\n'.join(details))
            except (OSError, ValueError, KeyError) as error:
                self._report(str(error))
            path = runtime.video_path(self._selected_job)
            path = path if path.is_file() else None
        else:
            path = None
        self.video_player.set_source(path)
        self._refresh_usage()
        self._sync()

    @staticmethod
    def _job_label(record):
        status = jobs.STATUS_LABELS.get(record['status'], record['status'])
        if record['status'] in ('queued', 'running') and record.get('app_session') != jobs.PROCESS_SESSION:
            status = '上次制作未确认结束'
        return f"{status} · {record['feature'] or record['content'][:30]}"

    @staticmethod
    def _usage_text(label, rows):
        total = jobs.usage_summary(rows)
        if not rows:
            return label + '：用量尚未报告'
        numbers = [f"{name} {total[key]:,}" + ('' if all(key in row for row in rows) else '（部分）')
                   if any(key in row for row in rows) else f'{name} 未报告'
                   for key, name in zip(jobs.TOKEN_FIELDS, ('输入', '输出', '缓存读', '缓存写'))]
        cost = '费用未报告' if total['cost_usd'] is None else f"已报告费用 ${total['cost_usd']:.4f}" + ('' if total['cost_complete'] else '（部分）')
        tokens = (f"已报告合计 {total['total_tokens']:,} tokens" if any(key in row for row in rows for key in jobs.TOKEN_FIELDS)
                  else 'Token 用量尚未报告')
        return f"{label}：" + ' · '.join(numbers) + f" · {tokens} · {cost}"

    def _refresh_usage(self):
        try:
            rows = jobs.read_usage(self._selected_job) if self._selected_job else []
            entries = jobs.list_jobs(self._project_dir)
            all_rows = [usage for directory, _ in entries for usage in jobs.read_usage(directory)]
        except OSError as error:
            self._report('用量记录读取失败：' + str(error))
            return
        self.usage_label.setText(self._usage_text('本次任务', rows))
        self.project_usage_label.setText(self._usage_text('本项目动画累计', all_rows))
        records = {str(directory): record for directory, record in entries}
        for index in range(self.job_list.count()):
            item = self.job_list.item(index)
            record = records.get(item.data(Qt.ItemDataRole.UserRole))
            if record and item.text() != (label := self._job_label(record)):
                item.setText(label)
        if rows == self._usage_rows:
            return
        self._usage_rows = rows
        self.usage_table.setRowCount(len(rows))
        for row, record in enumerate(rows):
            values = [record.get('source', ''), record.get('model', '未报告'), record.get('phase', '制作'),
                      *[str(record[key]) if key in record else '未报告' for key in jobs.TOKEN_FIELDS],
                      f"${record['cost_usd']:.4f}" if isinstance(record.get('cost_usd'), (int, float)) else '未报告']
            for column, value in enumerate(values):
                self.usage_table.setItem(row, column, QTableWidgetItem(value))

    def _open_folder(self):
        if self._selected_job:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._selected_job)))
        else:
            self._report('请先选择一条制作任务，再打开其制作目录。')

    def _export(self):
        if not self._selected_job or not runtime.video_path(self._selected_job).is_file():
            self._report('请先生成并选择一条视频。')
            return
        target, _ = QFileDialog.getSaveFileName(self, tr('导出动画讲解'), str(Path(self._project_dir) / '动画讲解.mp4'), 'MP4 视频 (*.mp4)')
        if target:
            import shutil
            try:
                shutil.copy2(runtime.video_path(self._selected_job), target if target.lower().endswith('.mp4') else target + '.mp4')
                self._report('成片已导出。')
            except OSError as error:
                self._report('导出失败：' + str(error))
