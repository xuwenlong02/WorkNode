"""Prompt to promotional film, sharing the work-products AI runner and Qt player."""
import json
import os
from pathlib import Path
from threading import Event

from PyQt6 import sip
from PyQt6.QtCore import Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QImage, QImageReader
from ui.widgets.qt import (QApplication, QFileDialog, QFormLayout, QHBoxLayout, QLabel,
    QLineEdit, QListWidget, QListWidgetItem, QPlainTextEdit, QProgressBar, QPushButton,
    QSpinBox, QSplitter, QTabWidget, QVBoxLayout, QWidget)
from ui.widgets.combo_box import ChoiceBox
from ui.i18n import tr
from core import video_jobs as jobs
from core.ai_module import ai_config
from core.ai_module.providers import SPECS, available_providers
from core.promo import story
from core.promo.render import render
from ui.components.video_player import VideoPlayer, export_movie
from ui.widgets.markdown_preview import MarkdownPreview
from ui.work_products.ai_requests import ensure_ai_output, prune_ai_outputs, run_document_ai
from ui.work_products.ai_runner import ProductsAIRunner
from utils.async_worker import run_cpu


class PromoPage(QWidget):
    log_signal = pyqtSignal(str)
    status_changed = pyqtSignal(str)
    _progress = pyqtSignal(object, int)

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self._ai_runner = ProductsAIRunner(main_window, self)
        self._project_dir = ''
        self._active = self._selected_job = None
        self._cancelled = Event()
        self._images = []
        self._ai_outputs = {}
        self.ai_output = None
        self._progress.connect(self._update_progress)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        split = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(split, 1)
        left = QWidget()
        left.setMinimumWidth(330)
        controls = QVBoxLayout(left)
        form = QFormLayout()
        self.provider = ChoiceBox()
        form.addRow(tr('分镜方式'), self.provider)
        self.brand = QLineEdit()
        self.brand.setMaxLength(32)
        self.brand.setPlaceholderText(tr('选填，默认由 AI 提取'))
        form.addRow(tr('品牌名称'), self.brand)
        controls.addLayout(form)
        self.prompt = QPlainTextEdit()
        self.prompt.setMinimumHeight(100)
        self.prompt.setMaximumHeight(210)
        controls.addWidget(self.prompt, 2)
        self.provider.currentIndexChanged.connect(self._mode_changed)
        assets = QHBoxLayout()
        for title, action in [('添加图片…', self._add_files), ('粘贴截图', self._paste), ('清空图片', self._clear_images)]:
            button = QPushButton(tr(title))
            button.clicked.connect(action)
            assets.addWidget(button)
        controls.addLayout(assets)
        self.image_count = QLabel()
        self.image_count.setWordWrap(True)
        controls.addWidget(self.image_count)
        self._clear_images()
        settings = QFormLayout()
        self.duration = QSpinBox()
        self.duration.setRange(10, 120)
        self.duration.setValue(30)
        self.duration.setSuffix(' s')
        self.duration.setToolTip(tr('口播超时会自动延长镜头，保留完整旁白。'))
        settings.addRow(tr('目标时长'), self.duration)
        self.orientation = ChoiceBox()
        self.orientation.addItems([tr('横屏 · 16:9'), tr('竖屏 · 9:16')])
        settings.addRow(tr('画面比例'), self.orientation)
        self.voice = ChoiceBox()
        if os.name == 'nt':
            self.voice.addItem(tr('中文旁白与配乐'), 'system')
        self.voice.addItem(tr('仅配乐'), 'music')
        self.voice.addItem(tr('静音'), 'mute')
        settings.addRow(tr('声音'), self.voice)
        controls.addLayout(settings)
        actions = QHBoxLayout()
        self.generate_button = QPushButton(tr('生成宣传视频'))
        self.generate_button.setObjectName('primary')
        self.generate_button.clicked.connect(self.generate)
        actions.addWidget(self.generate_button, 1)
        self.stop_button = QPushButton(tr('停止制作'))
        self.stop_button.clicked.connect(self._stop)
        actions.addWidget(self.stop_button)
        controls.addLayout(actions)
        self.progress = QProgressBar()
        controls.addWidget(self.progress)
        controls.addWidget(QLabel(tr('本项目的宣传视频')))
        self.job_list = QListWidget()
        self.job_list.setMinimumHeight(78)
        self.job_list.currentItemChanged.connect(self._load_job)
        controls.addWidget(self.job_list, 1)
        split.addWidget(left)
        self.tabs = QTabWidget()
        player_page = QWidget()
        player_layout = QVBoxLayout(player_page)
        self.video_player = VideoPlayer()
        self.video_player.status_changed.connect(self._report)
        player_layout.addWidget(self.video_player, 1)
        row = QHBoxLayout()
        row.addStretch()
        self.export_button = QPushButton(tr('导出成片…'))
        self.export_button.clicked.connect(self._export)
        row.addWidget(self.export_button)
        self.folder_button = QPushButton(tr('打开制作目录'))
        self.folder_button.clicked.connect(self._folder)
        row.addWidget(self.folder_button)
        player_layout.addLayout(row)
        self.tabs.addTab(player_page, tr('视频播放'))
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.tabs.addTab(self.details, tr('分镜与制作记录'))
        split.addWidget(self.tabs)
        split.setSizes([370, 790])
        split.setStretchFactor(1, 1)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self._sync()

    def _mode_changed(self):
        self.prompt.setPlaceholderText(
            tr('每行一个镜头，例如「一键生成周报｜从笔记提取本周进展，发送到邮箱。」')
            if self.provider.currentData() == 'local' else
            tr('描述产品、受众和想展示的结果。例如，为 WorkNode 做一支短片，演示从本周笔记生成周报，再发送到公司邮箱。'))

    def _report(self, message):
        self.status.setText(message)
        self.status_changed.emit(message)
        self.log_signal.emit(message + '\n')

    _report_ai_status = _report

    def _ai_output_file(self):
        return story.jobs_dir(self._project_dir) / 'ai-output.md'

    def _ensure_ai_output(self):
        return ensure_ai_output(self, MarkdownPreview)

    def set_project(self, project_dir, project_name=''):
        project = str(Path(project_dir).resolve()) if project_dir else ''
        if project == self._project_dir:
            return
        self._project_dir = project
        self._selected_job = None
        self.prompt.clear()
        self.brand.clear()
        self.status.clear()
        self._clear_images()
        previous = self.provider.currentData()
        self.provider.clear()
        cfg = ai_config.load_config(project) if project else None
        for name in available_providers(cfg):
            self.provider.addItem('AI · ' + SPECS[name].label, name)
        self.provider.addItem(tr('本地文案直出（离线）'), 'local')
        self.provider.setCurrentIndex(max(0, self.provider.findData(previous)))
        if self.ai_output is not None:
            self.tabs.removeTab(self.tabs.indexOf(self.ai_output))
            self.ai_output = None
        prune_ai_outputs(self)
        self.tabs.setCurrentIndex(0)
        self.refresh_files()

    def _add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, tr('添加图片…'), self._project_dir,
                                                'Images (*.png *.jpg *.jpeg *.webp)')
        for path in files:
            reader = QImageReader(path)
            reader.setAutoTransform(True)
            if max(reader.size().width(), reader.size().height()) > 1920:
                reader.setScaledSize(reader.size().scaled(1920, 1920, Qt.AspectRatioMode.KeepAspectRatio))
            if not self._add_image(reader.read()):
                break

    def _paste(self):
        self._add_image(QApplication.clipboard().image())

    def _add_image(self, image: QImage):
        if image.isNull() or len(self._images) >= story.MAX_IMAGES:
            self._report(tr('请使用有效图片，最多 8 张。'))
            return False
        if max(image.width(), image.height()) > 1920:
            image = image.scaled(1920, 1920, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self._images.append(image)
        self.image_count.setText(f'{len(self._images)} / {story.MAX_IMAGES}  ·  ' + tr('按添加顺序展示，图片仅在本机合成'))
        return True

    def _clear_images(self):
        self._images.clear()
        self.image_count.setText(tr('可选，添加实际操作截图或产品图'))

    def _sync(self):
        busy = self._active is not None
        current = busy and self._active.parent == story.jobs_dir(self._project_dir)
        self.generate_button.setEnabled(bool(self._project_dir) and not busy)
        self.stop_button.setEnabled(current and not self._cancelled.is_set())
        self.progress.setVisible(current)
        if busy and not current:
            self.status.setText(tr('另一项目正在制作宣传视频。'))
        self.folder_button.setEnabled(self._selected_job is not None)
        self.export_button.setEnabled(bool(self._selected_job and (self._selected_job / story.MOVIE).is_file()))

    def _stop(self):
        if self._active and self._active.parent == story.jobs_dir(self._project_dir):
            self._cancelled.set()
            self._report(tr('正在停止制作…'))
            self._ai_runner.stop()
            self._sync()

    def generate(self):
        if self._active:
            return
        prompt = self.prompt.toPlainText().strip()
        provider = self.provider.currentData()
        project = self._project_dir
        directory = None
        try:
            directory = story.create(project, prompt, seconds=self.duration.value(),
                landscape=self.orientation.currentIndex() == 0, voice=self.voice.currentData(),
                provider=provider, images=self._images, brand=self.brand.text().strip())
            self._active = directory
            self._cancelled = Event()
            self.progress.setValue(0)
            record = jobs.save_job(directory, status='running')
            self.refresh_files(keep=directory)
            self.tabs.setCurrentWidget(self.details)
            images = tuple(self._images)
            if provider == 'local':
                self._start_render(directory, record, story.direct_copy(prompt, record['feature']), images)
                return
            self._report(tr('正在编写分镜…'))
            results = []

            def finished(code, error=''):
                if self._active != directory:
                    return
                if self._cancelled.is_set() or code or error:
                    self._finish(directory, error or tr('AI 未返回有效分镜'))
                    return
                try:
                    plan = story.parse(results[-1] if results else '', record['feature'])
                    self._start_render(directory, record, plan, images)
                except (ValueError, OSError) as exc:
                    self._finish(directory, str(exc))

            def usage(value):
                try:
                    jobs.append_usage(directory, value)
                except OSError as error:
                    self.log_signal.emit(str(error))

            started = run_document_ai(self, story.brief(record), tr('宣传视频'), 'default',
                dict(provider=provider, spec_review_enabled=False), finished, on_usage=usage,
                on_result=results.append, max_turns=3, readonly_task=True, fresh_session=True)
            if not started:
                self._finish(directory, tr('AI 未启动，请检查项目 AI 配置。'))
        except (OSError, ValueError, RuntimeError) as error:
            if directory is None:
                self._report(tr(str(error)))
            else:
                self._finish(directory, str(error))

    def _start_render(self, directory, record, plan, images):
        story.assign_images(plan, len(images))
        self._story_pending = True
        cancelled = self._cancelled
        if self._project_dir == record['project']:
            self._report(tr('正在合成画面和声音…'))
        def work():
            for i, image in enumerate(images):
                if not image.save(str(directory / f'image-{i}.png')):
                    raise OSError(tr('图片保存失败'))
            return render(directory, plan, record, cancelled, lambda n: self._progress.emit(directory, n))
        self._worker = run_cpu(work, lambda duration: self._finish(directory, '', duration),
                               lambda message: self._finish(directory, message))

    def _update_progress(self, directory, percent):
        if self._active == directory:
            self.progress.setValue(percent)
            if self._selected_job == directory and self._story_pending:
                self._story_pending = False
                if self.tabs.currentWidget() == self.ai_output:
                    self.tabs.setCurrentWidget(self.details)
                self._load_job(self.job_list.currentItem())

    def _finish(self, directory, error='', duration=None):
        if sip.isdeleted(self) or self._active != directory:
            return
        status = 'completed' if duration is not None else ('stopped' if self._cancelled.is_set() else 'failed')
        if status == 'stopped':
            error = ''
        self._active = None
        try:
            error = tr(error)
            jobs.save_job(directory, status=status, error=error, duration=duration)
            if directory.parent == story.jobs_dir(self._project_dir):
                self.refresh_files()
                if self._selected_job == directory and status == 'completed':
                    self.tabs.setCurrentIndex(0)
                self._report(tr(jobs.STATUS_LABELS[status]) + (' · ' + error if error else ''))
            else:
                self.status.clear()
        except (ValueError, OSError) as exc:
            self._report(str(exc))
        self._sync()

    def refresh_files(self, keep=None):
        keep = keep or self._selected_job
        self.job_list.blockSignals(True)
        self.job_list.clear()
        selected = None
        for path, record in jobs.list_jobs(story.jobs_dir(self._project_dir) if self._project_dir else None):
            status = jobs.STATUS_LABELS.get(record['status'], record['status'])
            if record['status'] in ('queued', 'running') and record.get('app_session') != jobs.PROCESS_SESSION:
                status = '上次制作未确认结束'
            title = record['content'].split('\n')[0].split('｜')[0][:32] or record['feature']
            item = QListWidgetItem(f"{tr(status)} · {title}")
            item.setToolTip(record['created_at'] + '\n' + record['content'][:300])
            item.setData(Qt.ItemDataRole.UserRole, str(path))
            self.job_list.addItem(item)
            if keep == path:
                selected = item
        self.job_list.blockSignals(False)
        self.job_list.setCurrentItem(selected or self.job_list.item(0))
        if not self.job_list.count():
            self._load_job(None)

    def _load_job(self, current, previous=None):
        directory = self._selected_job = Path(current.data(Qt.ItemDataRole.UserRole)) if current else None
        self.details.clear()
        self.video_player.set_source(directory / story.MOVIE if directory else None,
            message=tr('生成后可在这里预览成片。') if not directory else tr('请查看分镜与制作记录。'))
        self._sync()
        if not directory:
            return
        if (directory / story.MOVIE).is_file() and self.video_player.surface.image.isNull():
            self.video_player.surface.image = QImage(str(directory/'cover.jpg'))
            self.video_player.surface.update()
        try:
            record = json.loads((directory/'request.json').read_text(encoding='utf8'))
            lines = [record['created_at'], tr(jobs.STATUS_LABELS.get(record['status'], record['status'])),
                     record['content'], record.get('error', '')]
            if record.get('duration'):
                lines.append(f"{record['duration']:.1f} s · MP4")
            usage = jobs.read_usage(directory)
            if usage:
                lines.append(f"{jobs.usage_summary(usage)['total_tokens']:,} tokens")
            if (directory/'story.json').is_file():
                scenes = json.loads((directory/'story.json').read_text(encoding='utf8'))['scenes']
                lines.extend(f"{i:02}  {s['title']}\n{s['line']}" for i, s in enumerate(scenes, 1))
            self.details.setPlainText('\n\n'.join(x for x in lines if x))
        except (OSError, ValueError, TypeError, KeyError) as error:
            self._report(str(error))

    def _folder(self):
        if self._selected_job:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self._selected_job)))

    def _export(self):
        if self._selected_job:
            export_movie(self, self._selected_job / story.MOVIE, Path(self._project_dir) / (tr('宣传视频')+'.mp4'),
                         tr('导出成片…'), self._report)
