"""Native, project-scoped profiler controls. Device operations only follow clicks."""
from __future__ import annotations

from ui.i18n import tr
import json
from pathlib import Path
import threading
import uuid

from PyQt6.QtCore import QObject, Qt, QUrl, QSignalBlocker, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QPainter, QColor
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.described_item_delegate import configure_described_list
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                            QLineEdit, QSpinBox, QSplitter, QListWidget,
                            QListWidgetItem, QPlainTextEdit, QTabWidget, QTableWidget,
                            QTableWidgetItem, QFileDialog, QProgressBar, QHeaderView,
                            QGroupBox, QGridLayout, QSizePolicy)

from core.profiling import ProfilerService, CaptureOptions
from core.profiling.capture import CaptureControl
from .profiler_target_picker import ProfilerTargetPicker
from .profiler_analysis_view import ProfilerAnalysisView
from .profiler_ai_panel import ProfilerAIWidget
from ui.widgets.scroll_wrap import wrap_scroll


class _WorkerEvents(QObject):
    completed = pyqtSignal(str, str, object, str)
    progress = pyqtSignal(str, object)
    discovered = pyqtSignal(object, object)


_MODE_LABELS = {'system': '系统 Trace', 'frames': '帧 Trace', 'native_cpu': 'Native CPU', 'memory': '内存趋势',
                'cpu_usage': 'CPU 趋势', 'io': 'I/O 趋势', 'heap_snapshot': '堆快照', 'native_heap': 'Native 分配', 'race_log': '诊断日志'}
# 采集阶段 → 展示文案（事件协议见 core/profiling/capture.py 的 phase 事件）
_PHASE_LABELS = {'probing': '准备设备', 'starting': '启动采集', 'recording': '采集中', 'pulling': '拉取记录', 'analyzing': '分析中'}
_FAILED_LABELS = {'capture': '采集失败', 'import': '导入失败', 'analyze': '分析失败', 'compare': '比较失败'}
# 记录列表顶部「采集中」实时占位条目的 id 标记（不对应任何真实记录）
_LIVE_ID = '__live__'


class _MetricBars(QWidget):
    """Bars encode actual saved values; absent data is an empty view."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.values = []
        self.setMinimumHeight(180)

    def set_values(self, values):
        self.values = values[:8]
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        text_color = self.palette().text().color()
        painter.setPen(text_color)
        if not self.values:
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, '本记录没有可绘制的指标')
            return
        maximum = max((value for _, value, _ in self.values), default=0) or 1
        row_height = max(20, min(30, self.height() // len(self.values)))
        label_width = min(200, self.width() // 3)
        available = max(1, self.width() - label_width - 115)
        for index, (label, value, formatted) in enumerate(self.values):
            y = index * row_height
            painter.setPen(text_color)
            label = painter.fontMetrics().elidedText(str(label), Qt.TextElideMode.ElideRight, label_width - 8)
            painter.drawText(0, y, label_width - 8, row_height, Qt.AlignmentFlag.AlignVCenter, label)
            painter.fillRect(label_width, y + 5, max(1, int(available * value / maximum)), row_height - 10, QColor('#5b7cfa'))
            painter.drawText(label_width + available + 6, y, 106, row_height, Qt.AlignmentFlag.AlignVCenter, formatted)


class ProfilerPanel(QWidget):
    """set_workspace changes the view; active jobs retain their original workspace."""
    location_requested = pyqtSignal(str, int, int)
    def __init__(self, parent=None, device_service=None):
        super().__init__(parent)
        if device_service is None:
            from core.devices.service import get_device_service
            device_service = get_device_service()
        self.devices = device_service
        self.workspace = ''
        self._jobs = {}
        self._selected_id = ''
        self._closed = False
        self._discovering = False
        self._events = _WorkerEvents(self)
        self._events.completed.connect(self._completed)
        self._events.progress.connect(self._progress)
        self._events.discovered.connect(self._discovered)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        self.main_splitter = QSplitter(Qt.Orientation.Horizontal)
        self.main_splitter.setChildrenCollapsible(False)
        self.main_splitter.addWidget(self._build_sidebar())
        self.main_splitter.addWidget(self._build_views())
        self.main_splitter.setStretchFactor(0, 0)
        self.main_splitter.setStretchFactor(1, 1)
        self.main_splitter.setSizes([340, 1060])
        layout.addWidget(self.main_splitter, 1)
        self._update_buttons()

    @staticmethod
    def _control_group(title, layout):
        group = QGroupBox(title)
        content = QVBoxLayout(group)
        content.setContentsMargins(10, 4, 10, 8)
        content.setSpacing(6)
        layout.addWidget(group)
        return content

    @staticmethod
    def _compact_combo(combo):
        combo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def _build_sidebar(self):
        self.sidebar = QWidget()
        self.sidebar.setMinimumWidth(320)
        layout = QVBoxLayout(self.sidebar)
        layout.setContentsMargins(0, 0, 0, 0)
        heading = QLabel(tr('Profiler / 性能分析'))
        heading.setStyleSheet('font-size: 16px; font-weight: 600;')
        layout.addWidget(heading)
        self.sidebar_splitter = QSplitter(Qt.Orientation.Vertical)
        self.sidebar_splitter.setChildrenCollapsible(False)
        capture = QWidget()
        capture.setMinimumHeight(220)
        capture_layout = QVBoxLayout(capture)
        capture_layout.setContentsMargins(0, 0, 0, 0)
        settings = QWidget()
        settings_layout = QVBoxLayout(settings)
        settings_layout.setContentsMargins(0, 0, 4, 0)
        settings_layout.setSpacing(8)
        self._build_project_controls(self._control_group('项目与设备', settings_layout))
        self.target_picker = ProfilerTargetPicker(self.devices, self)
        self.application = self.target_picker.application
        self.pid = self.target_picker.pid
        self._control_group('采集对象', settings_layout).addWidget(self.target_picker)
        self._build_capture_settings(self._control_group('采集设置', settings_layout))
        note = QLabel(tr('支持 Trace、CPU/内存/I/O、Native 分配、Java/ArkTS 堆快照及诊断日志。部分采集需要可调试应用与系统支持；失败原因和原始记录会保留。'))
        note.setWordWrap(True)
        settings_layout.addWidget(note)
        settings_layout.addStretch(1)
        self.settings_scroll = wrap_scroll(settings)
        self.settings_scroll.setMinimumWidth(
            settings.minimumSizeHint().width() + self.settings_scroll.verticalScrollBar().sizeHint().width())
        capture_layout.addWidget(self.settings_scroll, 1)
        self._build_capture_actions(capture_layout)
        self.sidebar_splitter.addWidget(capture)
        self.sidebar_splitter.addWidget(self._build_records())
        self.sidebar_splitter.setStretchFactor(0, 2)
        self.sidebar_splitter.setStretchFactor(1, 1)
        self.sidebar_splitter.setSizes([640, 220])
        layout.addWidget(self.sidebar_splitter, 1)
        return self.sidebar

    def _build_project_controls(self, layout):
        layout.addWidget(QLabel(tr('项目目录')))
        project_row = QHBoxLayout()
        self.project_picker = ChoiceBox()
        self.project_picker.setEditable(True)
        self._compact_combo(self.project_picker)
        self.project_picker.currentTextChanged.connect(self.project_picker.setToolTip)
        self.project_picker.activated.connect(lambda _: self.set_workspace(self.project_picker.currentText()))
        self.project_picker.lineEdit().returnPressed.connect(lambda: self.set_workspace(self.project_picker.currentText()))
        project_row.addWidget(self.project_picker, 1)
        choose = QPushButton(tr('选择目录'))
        choose.clicked.connect(self._choose_workspace)
        project_row.addWidget(choose)
        layout.addLayout(project_row)
        layout.addWidget(QLabel(tr('设备')))
        row = QHBoxLayout()
        self.device_picker = ChoiceBox()
        self._compact_combo(self.device_picker)
        self.device_picker.currentTextChanged.connect(self.device_picker.setToolTip)
        self.device_picker.addItem(tr('点击刷新列出设备'), None)
        self.device_picker.currentIndexChanged.connect(self._device_changed)
        row.addWidget(self.device_picker, 1)
        self.refresh_button = QPushButton(tr('刷新设备'))
        self.refresh_button.clicked.connect(self.refresh_devices)
        row.addWidget(self.refresh_button)
        layout.addLayout(row)

    def _build_capture_settings(self, layout):
        self.mode_picker = ChoiceBox()
        self._compact_combo(self.mode_picker)
        self.mode_picker.addItem(tr('系统 Trace（CPU 调度 / 轨道）'), 'system')
        self.mode_picker.currentIndexChanged.connect(self._mode_changed)
        layout.addWidget(self.mode_picker)
        row = QHBoxLayout()
        self.duration = QSpinBox()
        self.duration.setRange(2, 300)
        self.duration.setValue(10)
        self.duration.setSuffix(' 秒')
        row.addWidget(QLabel(tr('采集时长')))
        row.addWidget(self.duration, 1)
        layout.addLayout(row)
        self.mode_hint = QLabel(tr('系统 Trace：CPU 调度、频率、应用片段。'))
        self.mode_hint.setWordWrap(True)
        layout.addWidget(self.mode_hint)

    def _build_capture_actions(self, layout):
        buttons = QGridLayout()
        self.capture_button = QPushButton(tr('开始采集'))
        self.capture_button.clicked.connect(self.start_capture)
        self.stop_button = QPushButton(tr('停止并分析'))
        self.stop_button.clicked.connect(self.stop_capture)
        self.cancel_button = QPushButton(tr('取消'))
        self.cancel_button.clicked.connect(self.cancel_current)
        buttons.addWidget(self.capture_button, 0, 0, 1, 2)
        buttons.addWidget(self.stop_button, 1, 0)
        buttons.addWidget(self.cancel_button, 1, 1)
        layout.addLayout(buttons)
        self.status = QLabel(tr('选择项目后可导入记录。采集仅在点击开始后运行。'))
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setTextVisible(False)
        self.progress.setMaximumHeight(5)
        self.progress.hide()
        layout.addWidget(self.progress)

    def _build_records(self):
        records = QGroupBox(tr('采集记录'))
        records.setMinimumHeight(180)
        layout = QVBoxLayout(records)
        layout.setContentsMargins(10, 4, 10, 8)
        buttons = QHBoxLayout()
        self.import_button = QPushButton(tr('导入记录'))
        self.import_button.clicked.connect(self.import_trace)
        self.analyze_button = QPushButton(tr('重新分析'))
        self.analyze_button.clicked.connect(self.analyze_selected)
        self.open_button = QPushButton(tr('记录目录'))
        self.open_button.clicked.connect(self.open_directory)
        buttons.addWidget(self.import_button)
        buttons.addWidget(self.analyze_button)
        buttons.addWidget(self.open_button)
        layout.addLayout(buttons)
        self.records = QListWidget()
        configure_described_list(self.records, description_role=Qt.ItemDataRole.AccessibleDescriptionRole)
        self.records.currentItemChanged.connect(self._selection_changed)
        layout.addWidget(self.records, 1)
        return records

    def _build_views(self):
        self.tabs = QTabWidget()
        self.tabs.setUsesScrollButtons(True)
        self.tabs.setElideMode(Qt.TextElideMode.ElideRight)
        overview = QWidget()
        overview_layout = QVBoxLayout(overview)
        self.time_range = QLabel(tr('导入或采集记录后查看实际数据'))
        self.time_range.setWordWrap(True)
        overview_layout.addWidget(self.time_range)
        self.metric_picker = ChoiceBox()
        self._compact_combo(self.metric_picker)
        self.metric_picker.currentIndexChanged.connect(self._choose_metric)
        overview_layout.addWidget(self.metric_picker)
        self.metric_title = QLabel(tr('热点 / CPU 调度'))
        self.metric_title.setWordWrap(True)
        overview_layout.addWidget(self.metric_title)
        self.metric_bars = _MetricBars()
        overview_layout.addWidget(self.metric_bars)
        self.hotspots = QTableWidget()
        self.hotspots.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.hotspots.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.hotspots.cellDoubleClicked.connect(self._locate_hotspot)
        self.hotspots.horizontalHeader().setStretchLastSection(True)
        overview_layout.addWidget(self.hotspots, 1)
        overview_layout.addWidget(QLabel(tr('双击热点行，在 SQL 页定位该记录的明细')))
        self._hotspot_kind = ''
        self.tabs.addTab(overview, tr('概览'))
        self.visual_analysis = ProfilerAnalysisView()
        self.visual_analysis.heap_path_requested.connect(self.find_heap_path)
        self.visual_analysis.compare_requested.connect(self.compare_heap)
        self.visual_analysis.query_requested.connect(self._query_sql)
        self.visual_analysis.location_requested.connect(self.location_requested)
        self.tabs.addTab(self.visual_analysis, tr('可视化分析'))
        self.ai_analysis = ProfilerAIWidget()
        self.tabs.addTab(self.ai_analysis, tr('AI 分析'))
        self.summary = QPlainTextEdit()
        self.summary.setReadOnly(True)
        self.summary.setMaximumBlockCount(4000)
        self.tabs.addTab(self.summary, tr('数据 / 表结构'))
        query_page = QWidget()
        self.query_page = query_page
        query_layout = QVBoxLayout(query_page)
        self.sql = QPlainTextEdit("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
        self.sql.setMaximumHeight(100)
        query_layout.addWidget(self.sql)
        sql_row = QHBoxLayout()
        self.query_button = QPushButton(tr('执行只读 SQL'))
        self.query_button.clicked.connect(self.query_selected)
        sql_row.addWidget(self.query_button)
        sql_row.addWidget(QLabel(tr('最多 200 行 · 2 秒 · 不修改记录')))
        sql_row.addStretch(1)
        query_layout.addLayout(sql_row)
        self.results = QTableWidget()
        self.results.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.results.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Interactive)
        query_layout.addWidget(self.results, 1)
        self.tabs.addTab(query_page, 'SQL')
        self.detail = QPlainTextEdit()
        self.detail.setReadOnly(True)
        self.detail.setMaximumBlockCount(4000)
        self.tabs.addTab(self.detail, tr('来源 / 命令'))
        return self.tabs

    def _safe_emit(self, signal, *args):
        if not self._closed:
            try:
                signal.emit(*args)
            except RuntimeError:
                pass

    def _choose_workspace(self):
        chosen = QFileDialog.getExistingDirectory(self, tr('选择项目目录'), self.workspace)
        if chosen:
            self.set_workspace(chosen)

    def set_workspace(self, path):
        path = str(Path(path).resolve()) if path else ''
        if path and not Path(path).is_dir():
            self.status.setText('项目目录不存在：' + path)
            return
        self.workspace = path
        if path and self.project_picker.findText(path) < 0:
            self.project_picker.addItem(path)
        self.project_picker.setCurrentText(path)
        self._selected_id = ''
        self.results.clear()
        self.results.setRowCount(0)
        self.summary.clear()
        self.detail.clear()
        self._show_overview({})
        self.refresh_records()
        job = self._jobs.get(path)
        self.progress.setVisible(bool(job))
        self.status.setText(job.get('message', '操作进行中') if job else tr('可导入记录或选择设备开始采集'))
        self._update_buttons()

    def refresh_devices(self):
        if self._discovering or self._closed:
            return
        self._discovering = True
        self.refresh_button.setEnabled(False)
        def worker():
            try:
                devices = self.devices.discover()
                errors = dict(getattr(self.devices, 'discovery_errors', {}))
            except Exception as exc:
                devices, errors = [], {'discovery': str(exc)}
            self._safe_emit(self._events.discovered, devices, errors)
        threading.Thread(target=worker, daemon=True, name='profiler-device-discovery').start()

    def _discovered(self, devices, errors):
        self._discovering = False
        self.refresh_button.setEnabled(True)
        previous = self.device_picker.currentData()
        previous_key = previous.key if previous else ''
        self.device_picker.clear()
        self.device_picker.addItem(tr('请选择设备'), None)
        for device in devices:
            self.device_picker.addItem(f'{device.platform} · {device.name or device.serial} · {device.state}', device)
            if device.key == previous_key:
                self.device_picker.setCurrentIndex(self.device_picker.count() - 1)
        self.status.setText('；'.join(errors.values()) if errors else f'发现 {len(devices)} 台设备')
        self._update_buttons()

    def _device_changed(self):
        device = self.device_picker.currentData()
        if hasattr(self, 'mode_picker'):
            previous = self.mode_picker.currentData()
            self.mode_picker.clear()
            modes = [('系统 Trace · CPU 调度 / 频率', 'system'), ('帧 / 渲染 Trace', 'frames'),
                     ('Native CPU · 调用栈采样', 'native_cpu'), ('应用 CPU / 线程趋势', 'cpu_usage'),
                     ('应用内存 · RSS / PSS / 堆', 'memory'), ('应用磁盘 I/O 趋势', 'io'),
                     ('语言堆快照 · ' + ('ArkTS 主线程' if device and device.platform == 'harmony' else 'Java / Kotlin'), 'heap_snapshot'),
                     ('Native 堆分配 · 采样', 'native_heap'), ('诊断日志 · 竞态 / 内存错误', 'race_log')]
            for label, value in modes:
                self.mode_picker.addItem(label, value)
            index = self.mode_picker.findData(previous)
            if index >= 0:
                self.mode_picker.setCurrentIndex(index)
            self.target_picker.set_device(device)
            self._mode_changed()
        if hasattr(self, 'capture_button'):
            self._update_buttons()

    def _mode_changed(self):
        if not hasattr(self, 'mode_hint'):
            return
        mode = self.mode_picker.currentData()
        hints = {
            'system': '系统 Trace：调度、CPU 频率及应用片段；导入后可看时间线和只读 SQL。',
            'frames': '帧 / 渲染 Trace：Android FrameTimeline；Harmony 图形/窗口/ArkUI 片段。仅按实际记录展示，不按固定帧率推断。',
            'native_cpu': '运行中的应用：Android linux.perf / Harmony hiperf 调用栈采样。需要设备权限；未符号化的栈会保留原始地址。',
            'cpu_usage': '应用 CPU、RSS、线程数的逐秒趋势；CPU 单核 100%，无权限的指标留空。',
            'memory': '逐秒读取 RSS/PSS 和可用的堆指标；重复相同场景后比较曲线和两次堆快照排查泄漏。',
            'io': '进程累计磁盘读写量与差分速率；不含网络流量，无 /proc 权限时留空。',
            'heap_snapshot': '单次 Java/Kotlin 或 ArkTS 主线程堆快照，可看类型、Top 对象、GC Root 强引用链及双快照增长。Dart VM 专有堆格式暂不支持，请使用 Flutter DevTools。',
            'native_heap': 'Android heapprofd / Harmony nativehook：4096 字节采样间隔，按分配调用链统计；需要系统插件和可分析应用。采样字节不是完整堆或泄漏结论。',
            'race_log': '读取所选进程的 TSan/ASan/LSan/LeakCanary 日志。应用须预先启用对应检测器；也可直接导入检测报告。普通 Trace 不能检测数据竞争。'}
        self.mode_hint.setText(hints.get(mode, ''))
        self.duration.setEnabled(mode != 'heap_snapshot')

    def _update_buttons(self):
        active = self.workspace in self._jobs
        workspace = bool(self.workspace)
        device = self.device_picker.currentData()
        # 同设备并发拦截：任何项目里已有该设备的采集在飞，就不再放行第二个（否则深处才撞设备占用）
        busy_device = bool(device) and any(job.get('kind') == 'capture' and job.get('device_key') == device.key
                                           for job in self._jobs.values())
        self.capture_button.setEnabled(workspace and bool(device) and not active and not busy_device)
        self.import_button.setEnabled(workspace and not active)
        self.analyze_button.setEnabled(workspace and bool(self._selected_id) and not active)
        self.query_button.setEnabled(workspace and bool(self._selected_id) and not active)
        self.open_button.setEnabled(workspace and bool(self._selected_id))
        job = self._jobs.get(self.workspace, {})
        self.stop_button.setEnabled(bool(active and job.get('kind') == 'capture'))
        self.cancel_button.setEnabled(active)

    def _start(self, kind, operation, device_key=''):
        workspace = self.workspace
        if not workspace:
            self.status.setText(tr('请先选择项目目录'))
            return
        if workspace in self._jobs:
            self.status.setText(tr('该项目已有操作进行中'))
            return
        if device_key and any(job.get('kind') == 'capture' and job.get('device_key') == device_key
                              for job in self._jobs.values()):
            self.status.setText(tr('该设备已有采集进行中（可能在其他项目），请先完成或停止后再开始'))
            return
        control, token = CaptureControl(), uuid.uuid4().hex
        job = dict(control=control, token=token, kind=kind, session_id=self._selected_id, message='正在准备',
                   device_key=device_key, phase='', live_text='',
                   mode=self.mode_picker.currentData() if kind == 'capture' else '',
                   application=self.application.currentText().strip() if kind == 'capture' else '')
        self._jobs[workspace] = job
        self.progress.show()
        self.status.setText(tr('正在准备'))
        self._update_buttons()
        if kind == 'capture':
            job['live_text'] = self._live_text(job)
            self._sync_live_item()
        def emit(event):
            self._safe_emit(self._events.progress, workspace, dict(event, token=token))
        def worker():
            result, error = None, ''
            try:
                service = ProfilerService(workspace, self.devices)
                result = operation(service, control, emit)
            except Exception as exc:
                error = str(exc)
            self._safe_emit(self._events.completed, workspace, token, result, error)
        thread = threading.Thread(target=worker, daemon=False, name='profiler-' + kind + '-' + token[:8])
        job['thread'] = thread
        thread.start()

    def _live_text(self, job):
        phase = _PHASE_LABELS.get(job.get('phase', ''), '正在准备')
        target = job.get('application') or '全系统'
        mode = _MODE_LABELS.get(job.get('mode'), str(job.get('mode') or '记录'))
        return f'{phase} · {mode} · {target}'

    def _sync_live_item(self):
        """记录列表顶部的「● 采集中」实时条目：随 phase 更新文案；无在飞采集时移除。"""
        existing = None
        for row in range(self.records.count()):
            data = self.records.item(row).data(Qt.ItemDataRole.UserRole)
            if isinstance(data, dict) and data.get('id') == _LIVE_ID:
                existing = self.records.item(row)
                break
        job = self._jobs.get(self.workspace)
        if not (job and job.get('kind') == 'capture'):
            if existing:
                self.records.takeItem(self.records.row(existing))
            return
        if existing:
            existing.setText('● ' + job.get('live_text', '正在准备'))
            return
        item = QListWidgetItem('● ' + job.get('live_text', '正在准备'))
        item.setData(Qt.ItemDataRole.UserRole, dict(id=_LIVE_ID))
        self.records.insertItem(0, item)
        self.records.setCurrentItem(item)

    def _progress(self, workspace, event):
        job = self._jobs.get(workspace)
        if not job or job['token'] != event.get('token'):
            return
        job['message'] = str(event.get('message', ''))
        if event.get('phase'):
            job['phase'] = str(event.get('phase'))
        if workspace == self.workspace:
            self.status.setText(job['message'])
            if job.get('kind') == 'capture':
                job['live_text'] = self._live_text(job)
                self._sync_live_item()

    def _completed(self, workspace, token, result, error):
        job = self._jobs.get(workspace)
        if not job or job['token'] != token:
            return
        self._jobs.pop(workspace, None)
        if workspace != self.workspace:
            return
        self.progress.hide()
        if job['kind'] in ('query', 'heap_path') and job.get('session_id') != self._selected_id:
            self.status.setText(tr('上一条记录的查询已完成；当前记录未切换'))
            self._update_buttons()
            return
        if job['kind'] == 'heap_path' and not error:
            self.visual_analysis.show_heap_path(result)
            self.tabs.setCurrentWidget(self.visual_analysis)
            record = ProfilerService(workspace, self.devices).store.read(self._selected_id)
            self.ai_analysis.set_record(workspace, record)
        elif job['kind'] == 'query' and not error:
            self._show_query(result)
        else:
            selected = result.get('id', '') if isinstance(result, dict) else self._selected_id
            self.refresh_records(selected)
            completed_record = result if isinstance(result, dict) else {}
            summary = completed_record.get('summary') or {}
            kind = summary.get('format')
            mode = completed_record.get('mode')
            if not error and (kind in ('process_samples', 'heap_snapshot', 'diagnostic_report') or mode in ('frames', 'native_heap')):
                self.tabs.setCurrentWidget(self.visual_analysis)
                self.visual_analysis.setCurrentIndex(2 if kind == 'heap_snapshot' or mode == 'native_heap'
                                                     else 1 if kind == 'diagnostic_report' else 0)
            if job['kind'] == 'compare' and not error:
                self.tabs.setCurrentWidget(self.visual_analysis)
                self.visual_analysis.setCurrentIndex(2)
                picker = self.visual_analysis.heap_picker
                for index in range(picker.count()):
                    if picker.itemData(index)[0] == 'heap_comparison':
                        picker.setCurrentIndex(index)
                        break
        message = error or (result.get('error') if isinstance(result, dict) else '')
        if message and job['kind'] in _FAILED_LABELS:
            # 失败带阶段上下文，且失败记录已由 refresh_records(selected) 选中；
            # summary 页无 summary 时渲染 record['error']，切过去让完整错误立刻可见。
            stage = _PHASE_LABELS.get(job.get('phase', ''), '')
            label = _FAILED_LABELS[job['kind']]
            self.status.setText(f'{label}（{stage}阶段）：{message}' if stage else f'{label}：{message}')
            if isinstance(result, dict) and result.get('id'):
                self.tabs.setCurrentWidget(self.summary)
        else:
            self.status.setText(message or ('结果达到行数或大小上限，已截断' if job['kind'] == 'query' and result and result.get('truncated') else '操作完成'))
        self._update_buttons()

    def start_capture(self):
        device = self.device_picker.currentData()
        if not device:
            self.status.setText(tr('请选择设备'))
            return
        options = CaptureOptions(self.mode_picker.currentData(), self.duration.value(), self.application.currentText().strip(), self.pid.value())
        try:
            options.validate(device.platform)
        except Exception as exc:
            self.status.setText(str(exc))
            return
        self._start('capture', lambda service, control, emit: service.capture(device, options, control, emit), device.key)

    def stop_capture(self):
        job = self._jobs.get(self.workspace)
        if job and job['kind'] == 'capture':
            job['control'].stop.set()
            self.stop_button.setEnabled(False)
            self.status.setText(tr('已请求停止，正在等待设备写完记录'))

    def cancel_current(self):
        job = self._jobs.get(self.workspace)
        if job:
            job['control'].cancel.set()
            self.status.setText(tr('正在取消并清理本次操作'))

    def import_trace(self, source=None):
        if not isinstance(source, (str, Path)):
            source, _ = QFileDialog.getOpenFileName(self, tr('导入性能记录'), self.workspace,
                '性能 / 堆 / 诊断 (*.perfetto-trace *.pftrace *.pbtrace *.trace *.htrace *.ftrace *.sys *.perfdata *.data *.json *.cpuprofile *.heapsnapshot *.hprof *.log *.txt *.sqlite *.db);;所有文件 (*)')
        if source:
            self._start('import', lambda service, control, emit: service.import_trace(source, control.cancel, emit))

    def analyze_selected(self):
        session_id = self._selected_id
        if session_id:
            self._start('analyze', lambda service, control, emit: service.analyze_record(session_id, control.cancel, emit))

    def query_selected(self):
        session_id, sql = self._selected_id, self.sql.toPlainText()
        if session_id:
            self._start('query', lambda service, control, _: service.query(session_id, sql, control.cancel))

    def _query_sql(self, sql):
        self.sql.setPlainText(sql)
        self.query_selected()

    def find_heap_path(self, object_id):
        session_id = self._selected_id
        if session_id and object_id:
            self._start('heap_path', lambda service, control, _: service.heap_path(session_id, object_id, control.cancel))

    def compare_heap(self, before_id):
        after_id = self._selected_id
        if before_id and after_id:
            self._start('compare', lambda service, control, emit: service.compare_records(before_id, after_id, control.cancel, emit))

    def refresh_records(self, select_id=''):
        self.records.clear()
        self._record_values = []
        if not self.workspace:
            self._update_buttons()
            return
        try:
            values = ProfilerService(self.workspace, self.devices).list_records()
            self._record_values = values
        except Exception as exc:
            self.status.setText(str(exc))
            return
        statuses = {'ready': '已分析', 'needs_analysis': '待分析', 'starting': '启动采集', 'recording': '采集中', 'failed': '失败', 'cancelled': '已取消', 'analyzing': '分析中', 'preparing': '准备中'}
        for record in values:
            label = record.get('source_name') or (_MODE_LABELS.get(record.get('mode'), '记录') + ' · ' + record.get('application', '系统'))
            item = QListWidgetItem(record['created_at'][:19].replace('T', ' '))
            detail = f"{label} · {statuses.get(record['status'], record['status'])}"
            item.setData(Qt.ItemDataRole.AccessibleDescriptionRole, detail)
            item.setToolTip(detail)
            item.setData(Qt.ItemDataRole.UserRole, record)
            self.records.addItem(item)
            if record['id'] == select_id:
                self.records.setCurrentItem(item)
        if self.records.currentItem() is None and self.records.count():
            self.records.setCurrentRow(0)
        self._sync_live_item()
        self._update_buttons()

    def _selection_changed(self, current, _previous):
        record = current.data(Qt.ItemDataRole.UserRole) if current else None
        if isinstance(record, dict) and record.get('id') == _LIVE_ID:
            record = None  # 「● 采集中」实时占位条目不是真实记录
        self._selected_id = record['id'] if record else ''
        self.visual_analysis.set_record(record, getattr(self, '_record_values', []))
        self.ai_analysis.set_record(self.workspace, record)
        self.results.clear()
        self.results.setRowCount(0)
        if record:
            summary = record.get('summary')
            self._show_overview(summary or {})
            self.summary.setPlainText(json.dumps(summary, ensure_ascii=False, indent=2) if summary else record.get('error', '尚无分析结果；原始记录可保留后重新分析。'))
            self.detail.setPlainText(json.dumps({k: v for k, v in record.items() if k != 'summary'}, ensure_ascii=False, indent=2))
        else:
            self._show_overview({})
            live = self._jobs.get(self.workspace)
            if live and live.get('kind') == 'capture':
                self.summary.setPlainText('正在采集，完成后此处显示结果。')
            else:
                self.summary.clear()
            self.detail.clear()
        self._update_buttons()

    def _show_query(self, result):
        columns, rows = result.get('columns', []), result.get('rows', [])
        self.results.setColumnCount(len(columns))
        self.results.setHorizontalHeaderLabels(columns)
        self.results.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            for column, value in enumerate(row):
                self.results.setItem(row_index, column, QTableWidgetItem('NULL' if value is None else str(value)))
        self.tabs.setCurrentWidget(self.query_page)
        self.results.resizeColumnsToContents()
        for column in range(len(columns)):
            self.results.setColumnWidth(column, min(360, self.results.columnWidth(column)))
        if result.get('truncated'):
            self.status.setText(tr('结果达到行数或大小上限，已截断；可在 SQL 中增加筛选条件'))

    def _choose_metric(self):
        self._show_overview(getattr(self, '_overview_summary', {}), self.metric_picker.currentData())

    def _show_overview(self, summary, preferred=''):
        self._overview_summary = summary
        self._schedule_table = 'sched_slice' if summary.get('schedule_table') == 'sched_slice' else 'sched'
        time_range = summary.get('time_range_ns')
        if time_range and all(isinstance(v, (int, float)) for v in time_range):
            start, end = time_range
            self.time_range.setText(f'实际记录范围：{start} → {end} ns · 时长 {(end-start)/1_000_000:.3f} ms')
        else:
            self.time_range.setText(tr('本记录没有统一时间范围；以下仅显示已有采样/切片数据'))
        possible = [('native', 'native_hotspots', 'Native CPU · 采样事件占比（不是整机 CPU 利用率）', 1, 1, '%'),
                    ('profile', 'cpu_sample_hotspots', '语言 CPU · 采样时间', 4, 1000, ' ms'),
                    ('slice', 'longest_slice_groups', '切片累计时长（可能包含嵌套，不代表 CPU 利用率）', 2, 1_000_000, ' ms'),
                    ('thread', 'top_threads', '线程实际运行时长', 2, 1_000_000, ' ms'),
                    ('cpu', 'cpu_running_time', '各 CPU 已记录运行时长', 1, 1_000_000, ' ms')]
        if 'sampled_us' not in summary.get('cpu_sample_hotspots', {}).get('columns', []):
            possible[1] = ('perf', 'cpu_sample_hotspots', 'Native CPU · 栈顶采样次数', 2, 1, ' 次')
        choices = [entry for entry in possible if summary.get(entry[1], {}).get('rows')]
        with QSignalBlocker(self.metric_picker):
            self.metric_picker.clear()
            for entry in choices:
                self.metric_picker.addItem(entry[2], entry[0])
            wanted = self.metric_picker.findData(preferred)
            if wanted >= 0:
                self.metric_picker.setCurrentIndex(wanted)
        selected = self.metric_picker.currentData()
        entry = next((entry for entry in choices if entry[0] == selected), None)
        kind, title, data, value_index, scale, unit = '', '', {}, 0, 1, ''
        if entry:
            kind, key, title, value_index, scale, unit = entry
            data = summary[key]
        self._hotspot_kind = kind
        self.metric_title.setText(title or '本记录没有受支持的热点数据，可查看表结构并查询')
        rows, columns = data.get('rows', []), data.get('columns', [])
        self.hotspots.setColumnCount(len(columns))
        self.hotspots.setHorizontalHeaderLabels(columns)
        self.hotspots.setRowCount(len(rows))
        bars = []
        for index, row in enumerate(rows):
            for column, value in enumerate(row):
                self.hotspots.setItem(index, column, QTableWidgetItem('NULL' if value is None else str(value)))
            value = row[value_index] if len(row) > value_index else None
            if isinstance(value, (int, float)) and value >= 0:
                label = row[1] if kind == 'perf' and len(row) > 1 else row[0]
                bars.append((str(label), value, f'{value/scale:.3f}{unit}'))
        self.metric_bars.set_values(bars)
        self.hotspots.resizeColumnsToContents()
        for column in range(len(columns)):
            self.hotspots.setColumnWidth(column, min(360, self.hotspots.columnWidth(column)))

    def _locate_hotspot(self, row, _column):
        first = self.hotspots.item(row, 0)
        if first is None:
            return
        literal = "'" + first.text().replace("'", "''") + "'"
        if self._hotspot_kind == 'slice':
            sql = f'SELECT ts,dur,name,track_id FROM slice WHERE name={literal} ORDER BY dur DESC LIMIT 200'
        elif self._hotspot_kind == 'native':
            sql = f'SELECT * FROM native_hotspots WHERE symbol={literal} ORDER BY overhead_percent DESC LIMIT 200'
        elif self._hotspot_kind == 'profile':
            sql = f'SELECT * FROM cpu_nodes WHERE function_name={literal} LIMIT 200'
        elif self._hotspot_kind == 'perf' and first.text().isdigit():
            sql = f'SELECT * FROM perf_sample WHERE callsite_id={int(first.text())} LIMIT 200'
        elif self._hotspot_kind == 'thread':
            tid = self.hotspots.item(row, 1).text()
            join_column = 'itid' if self._schedule_table == 'sched_slice' else 'utid'
            sql = f'SELECT s.ts,s.dur,s.cpu,t.name,t.tid FROM {self._schedule_table} s JOIN thread t ON t.{join_column}=s.{join_column} WHERE t.tid={int(tid)} ORDER BY s.ts LIMIT 200'
        elif self._hotspot_kind == 'cpu':
            if not first.text().isdigit():
                return
            sql = f'SELECT * FROM {self._schedule_table} WHERE cpu={int(first.text())} ORDER BY ts LIMIT 200'
        else:
            return
        self.sql.setPlainText(sql)
        self.query_selected()

    def open_directory(self):
        if self.workspace and self._selected_id:
            service = ProfilerService(self.workspace, self.devices)
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(service.store.directory(self._selected_id))))

    def close_workspace(self, path):
        workspace = str(Path(path).resolve())
        self.ai_analysis.close_workspace(path)
        job = self._jobs.get(workspace)
        if job:
            job['control'].cancel.set()
        if workspace == self.workspace:
            self.set_workspace('')

    def shutdown(self):
        self._closed = True
        self.target_picker.shutdown()
        ai_stopped = self.ai_analysis.shutdown()
        for job in self._jobs.values():
            job['control'].cancel.set()
        return ai_stopped is not False and all(not job['thread'].is_alive() for job in self._jobs.values())
