"""Code-understanding map with semantic zoom and a separately installed LSP analyzer."""
from ui.i18n import tr
import json
import math
from collections import deque
import threading
from pathlib import Path

from PyQt6.QtCore import QObject, Qt, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtGui import QDesktopServices, QPalette
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QTabWidget,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from core.code_map.languages import coverage_rows
from core.code_map.model import CodeMap
from core.code_map.service import cache_path, code_roots, load_map
from core.code_map.architecture import (accept_architecture, accept_region, architecture_prompt,
    prepare_architecture, prepare_region, region_prompt, write_json)
from ui.components.ai_assistant import AIAssistant
from ui.widgets.markdown_preview import MarkdownPreview
from ui.work_products.ai_runner import ProductsAIRunner
from ui.work_products.ai_requests import ensure_ai_output, prune_ai_outputs, run_document_ai, run_file_edit, sync_assistant_choices
from utils.async_worker import run_cpu


class MapBridge(QObject):
    renderRequested = pyqtSignal(str)
    focusRequested = pyqtSignal(str)
    fitRequested = pyqtSignal()
    received = pyqtSignal(str)
    loaded = pyqtSignal()

    @pyqtSlot(str)
    def action(self, payload):
        self.received.emit(payload)

    @pyqtSlot()
    def ready(self):
        self.loaded.emit()


class MapCanvas(QWidget):
    action = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        from PyQt6.QtWebChannel import QWebChannel
        from PyQt6.QtWebEngineCore import QWebEngineSettings
        from PyQt6.QtWebEngineWidgets import QWebEngineView
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        self.web = QWebEngineView(self)
        self.web.setMinimumSize(400,400)
        self.web.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls,False)
        self.bridge = MapBridge(self)
        self.channel = QWebChannel(self.web.page())
        self.channel.registerObject('codeMapBridge',self.bridge)
        self.web.page().setWebChannel(self.channel)
        self.bridge.received.connect(self.action.emit)
        self.bridge.loaded.connect(self._loaded)
        self._ready = False
        self._payload = None
        self._pending_focus = None
        self.web.setUrl(QUrl.fromLocalFile(str(Path(__file__).resolve().parents[1]/'code_map_assets'/'index.html')))
        layout.addWidget(self.web)

    def _loaded(self):
        self._ready = True
        if self._payload:
            self.bridge.renderRequested.emit(self._payload)
        if self._pending_focus is not None:
            key, self._pending_focus = self._pending_focus, None
            self.focus(key)

    def render(self, payload):
        self._payload = json.dumps(payload,ensure_ascii=False)
        if self._ready:
            self.bridge.renderRequested.emit(self._payload)

    def focus(self, key):
        if not self._ready:
            self._pending_focus = key
        elif key == 'project':
            self.bridge.fitRequested.emit()
        else:
            self.bridge.focusRequested.emit(key)

    def fit(self):
        self.focus('project')


class CodeMapPage(QWidget):
    review_file_changed = pyqtSignal(str)
    log_signal = pyqtSignal(str)
    status_changed = pyqtSignal(str)
    progress = pyqtSignal(int, str)

    def __init__(self, main_window=None, ai_runner=None, parent=None, *, canvas_factory=MapCanvas):
        super().__init__(parent)
        self._main_window = main_window
        self._ai_runner = ai_runner or ProductsAIRunner(main_window, self)
        self._project_dir = ''
        self._generation = self._revision = 0
        self._map = None
        self._last_error = ''
        self._focus = 'project'
        self._selected = ''
        self._busy = self._ai_active = False
        self._auto_enabled = True
        self._active_region = ''
        self._pending_regions = deque()
        self._region_errors = {}
        self._cancel = threading.Event()
        self._workers = []
        self._run_options = {}
        self.ai_output = None
        self._ai_outputs = {}
        layout = QVBoxLayout(self)
        self.header = QWidget()
        row = QHBoxLayout(self.header)
        row.setContentsMargins(0, 0, 0, 0)
        self.config_button = QPushButton(tr('项目设置'))
        self.config_button.clicked.connect(self.open_config)
        row.addWidget(self.config_button)
        self.build_button = QPushButton(tr('AI 建立 / 更新架构'))
        self.build_button.clicked.connect(self.rebuild)
        row.addWidget(self.build_button)
        self.file_ai_button = QPushButton(tr('✨ AI 文件任务'))
        self.file_ai_button.setToolTip(tr('直接指定需要修改的一个或多个文件；代码地图分析仍独立执行。'))
        self.file_ai_button.clicked.connect(self.modify_files)
        row.addWidget(self.file_ai_button)
        self.stop_button = QPushButton(tr('停止'))
        self.stop_button.clicked.connect(self.stop)
        row.addWidget(self.stop_button)
        self.back_button = QPushButton(tr('↑ 上一级粒度'))
        self.back_button.clicked.connect(self.up)
        row.addWidget(self.back_button)
        home = QPushButton(tr('架构全景'))
        home.clicked.connect(lambda: self.navigate('project'))
        row.addWidget(home)
        fit = QPushButton(tr('适配视图'))
        row.addWidget(fit)
        self.roads = ChoiceBox()
        for title, value in [('数据流道路', 'flow'), ('调用与依赖', 'dependencies'), ('全部关系', 'all')]:
            self.roads.addItem(title, value)
        self.roads.currentIndexChanged.connect(lambda: self._render())
        row.addWidget(self.roads)
        row.addStretch()
        layout.addWidget(self.header)
        self.scope = QLabel()
        self.scope.setWordWrap(True)
        layout.addWidget(self.scope)
        self.breadcrumbs = QLabel(tr('架构全景'))
        self.breadcrumbs.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.breadcrumbs)
        self.tabs = QTabWidget()
        split = QSplitter()
        self.splitter = split
        self.canvas = canvas_factory()
        self.canvas.action.connect(self._action)
        fit.clicked.connect(self.canvas.fit)
        split.addWidget(self.canvas)
        side = QWidget()
        side.setMinimumWidth(260)
        side_layout = QVBoxLayout(side)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('搜索已理解的模块、文件、类或方法…'))
        self.search.textChanged.connect(self._search)
        side_layout.addWidget(self.search)
        self.results = QListWidget()
        self.results.itemActivated.connect(self._search_selected)
        side_layout.addWidget(self.results, 1)
        self.details = QTextBrowser()
        self.details.setMinimumHeight(150)
        self.info_tabs = QTabWidget()
        self.info_tabs.addTab(self.details, tr('职责 / 数据走向 / 证据'))
        self.coverage = QTreeWidget()
        self.coverage.setHeaderLabels([tr('语言'), tr('已读 / 文件'), tr('符号'), tr('状态')])
        self.coverage.setRootIsDecorated(False)
        self.coverage.header().setSectionResizeMode(3, QHeaderView.ResizeMode.Stretch)
        self.coverage.itemClicked.connect(self._coverage_selected)
        self.info_tabs.addTab(self.coverage, tr('语言服务覆盖'))
        side_layout.addWidget(self.info_tabs, 2)
        self.analyze_button = QPushButton(tr('深入理解选中区域 / 重试'))
        self.analyze_button.clicked.connect(lambda: self._expand(self._selected, retry=True))
        side_layout.addWidget(self.analyze_button)
        self.open_button = QPushButton(tr('查看源码'))
        self.open_button.clicked.connect(self.open_source)
        side_layout.addWidget(self.open_button)
        split.addWidget(side)
        split.setStretchFactor(0, 4)
        split.setStretchFactor(1, 1)
        split.setSizes([900, 300])
        self.tabs.addTab(split, tr('代码地图'))
        layout.addWidget(self.tabs, 1)
        self.granularity = QLabel(tr('粒度：架构 → 子系统 / 模块 → 文件 → 类 / 结构体 → 方法；滚轮放大，拖动平移。'))
        layout.addWidget(self.granularity)
        self.status = QLabel(tr('先由 AI 理解分层架构；放大后按需理解局部，地图位置保持不变。'))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.ai_assistant = AIAssistant(self)
        self.ai_assistant.hide()
        self.ai_assistant.window_opened.connect(lambda: sync_assistant_choices(self))
        self.ai_assistant.run_stop_requested.connect(self.stop)
        self.progress.connect(self._progress)
        self._ai_runner.state_changed.connect(lambda _running: prune_ai_outputs(self))
        self.destroyed.connect(lambda: self._cancel.set())
        self._sync()

    def _ai_output_file(self):
        return cache_path(self._project_dir).with_name('analysis.md')

    def _ensure_ai_output(self):
        return ensure_ai_output(self, MarkdownPreview)

    def _progress(self, generation, text):
        if generation == self._generation:
            self.status.setText(text)

    def _report(self, text):
        self.status.setText(text)
        self.status_changed.emit(text)
        self.log_signal.emit(text + '\n')

    _report_ai_status = _report

    def _sync(self):
        self.build_button.setEnabled(bool(self._project_dir) and not self._busy)
        self.file_ai_button.setEnabled(bool(self._project_dir) and not self._busy)
        self.config_button.setEnabled(bool(self._project_dir and self._main_window) and not self._busy)
        self.stop_button.setEnabled(self._busy)
        self.back_button.setEnabled(self._focus != 'project')
        node = self._map.nodes.get(self._selected, {}) if self._map else {}
        self.open_button.setEnabled(bool(node.get('file')))
        self.analyze_button.setEnabled(bool(node.get('expandable') or (self._map and self._map.children[self._selected])) and not self._busy)

    def stop(self):
        self._cancel.set()
        self._auto_enabled = False
        self._pending_regions.clear()
        if self._ai_active:
            self._ai_runner.stop()
        self._render()

    def set_project(self, project_dir, project_name=''):
        if project_dir == self._project_dir:
            return
        # 切项目只复位本页状态，**不停共享 runner**（2026-11-19 真机事故：切项目
        # 把别页在跑的 AI 全停了——「互不影响」）。本页在飞的分析照常跑完，结果
        # 由 _generation 守卫丢弃；想立刻停用本页的停止按钮。
        self._cancel.set()
        self._auto_enabled = False
        self._pending_regions.clear()
        self._generation += 1
        self._project_dir = project_dir
        self._busy = self._ai_active = False
        self._auto_enabled = True
        self._active_region = ''
        self._region_errors.clear()
        self._map = None
        self._last_error = ''
        self._focus, self._selected = 'project', ''
        self._run_options = {}
        self.search.clear()
        self.results.clear()
        self.details.clear()
        self.coverage.clear()
        if self.ai_output is not None:
            self.tabs.removeTab(self.tabs.indexOf(self.ai_output))
            self.ai_output = None
        prune_ai_outputs(self)
        self.ai_assistant.set_scope(('code-map', project_dir))
        self._render()
        if project_dir:
            self.refresh_files()
        else:
            self.scope.clear()

    def _job(self, work, done, message, *, error_prefix=''):
        self._busy = True
        self._last_error = ''
        self._render()
        self._report(message)
        generation = self._generation
        def success(value):
            if generation == self._generation:
                self._busy = False
                if self._cancel.is_set():
                    self._failed('已停止本次理解，已有地图和缓存保留。')
                else:
                    done(value)
                self._sync()
        def failed(error):
            if generation == self._generation:
                self._failed(error_prefix + str(error))
        self._workers.append(run_cpu(work, success, failed))

    def _failed(self, text):
        self._busy = self._ai_active = False
        self._last_error = text
        hint = '已有地图保持不变。' if self._map else '本次未生成地图。'
        if self.ai_output is not None:
            hint += 'AI 原始结果可在“AI 输出”标签查看。'
        self.details.setPlainText(text + '\n\n' + hint)
        self.info_tabs.setCurrentWidget(self.details)
        if self._active_region:
            self._region_errors[self._active_region] = text
        self._active_region = ''
        self._report(text)
        self._render()
        self._next_region()

    def refresh_files(self):
        if not self._project_dir or self._busy:
            return
        project = self._project_dir
        self._cancel = threading.Event()
        try:
            self.scope.setText(tr('核心目录') + '：' + '；'.join(str(path) for path in code_roots(project)))
        except (OSError, ValueError) as error:
            self._report(str(error))
            return
        self._job(lambda: load_map(project), self._loaded, '正在核对架构、源码和局部缓存…')

    def _loaded(self, snapshot):
        if snapshot is None:
            self._report('尚无 AI 架构地图。点击“AI 建立 / 更新架构”，选择模型并执行；局部将在放大时按需分析。')
            return
        self._map = CodeMap(snapshot)
        self._last_error = ''
        self._region_errors.clear()
        self._active_region = ''
        self._focus = 'project'
        self._run_options = dict(snapshot.get('ai_options', {}))
        self._render()
        self.tabs.setCurrentIndex(0)
        self.details.setPlainText(snapshot.get('summary', '') + '\n\n实线/虚线区分有直接证据的结论与 AI 推断。引用不是数据流；原始语言服务关系可切换查看。')
        self._report(f"已采用 AI 结果并生成地图 · {len(snapshot['nodes']) - 1} 个架构节点 · {len(snapshot['edges'])} 条关系 · {snapshot['files']} 个源码文件"
                     + ('；源码或目录/依赖已变化，请更新架构。' if snapshot.get('stale') else ''))
        self._coverage()

    def rebuild(self):
        if not self._project_dir or self._busy:
            return
        project = self._project_dir
        def confirmed(note, _permission, options):
            if project != self._project_dir or self._busy:
                return
            self._run_options = dict(options)
            self._auto_enabled = True
            self._cancel = threading.Event()
            self._pending_regions.clear()
            self._job(lambda: prepare_architecture(project),
                lambda context: self._run_ai(architecture_prompt(context) + ('\n用户关注点：' + note if note.strip() else ''),
                    'AI 理解代码架构与数据走向', lambda result: accept_architecture(context, result, self._run_options), self._loaded),
                '正在准备源码与依赖清单；不会预先扫描全部符号…')
        self.ai_assistant.request_execution('AI 代码架构理解', confirmed)

    def modify_files(self):
        if not self._project_dir or self._busy:
            return
        project = self._project_dir
        node = self._map.nodes.get(self._selected, {}) if self._map else {}
        files = [node['file']] if node.get('file') else []
        def confirmed(text, permission, options):
            if project == self._project_dir:
                run_file_edit(self, text, permission, options, files=files,
                              on_finished=self.refresh_files)
        self.ai_assistant.request_execution('修改指定文件（可多个）', confirmed)

    def _run_ai(self, prompt, label, accept, done):
        generation, cancel = self._generation, self._cancel
        self._busy = self._ai_active = True
        self._report(label + '…')
        self._render()
        results = []
        def finished(code, error=''):
            if generation != self._generation:
                return
            self._ai_active = False
            if code or error or cancel.is_set() or self._ai_runner.cancelled:
                self._failed(error or 'AI 理解已停止或失败；已有地图保留，可重试。')
                return
            self._job(lambda: accept(results[-1] if results else ''), done, 'AI 已返回结果，正在校验代码证据并保存地图…',
                      error_prefix='AI 结果未采用，地图未更新：')
        options = {**self._run_options, '_assistant_scope': ('code-map', self._project_dir, self._active_region or 'architecture')}
        try:
            started = run_document_ai(self, prompt, label, 'plan', options, finished,
                on_result=results.append, readonly_task=True, activate_output=False,
                max_turns=40)
            if not started:
                self._failed('AI 未启动，请检查项目的 AI 服务与模型配置。')
        except Exception as error:
            self._failed('AI 启动失败：' + str(error))

    def _expand(self, key, retry=False):
        if not self._map or key not in self._map.nodes:
            return
        if retry:
            self._auto_enabled = True
            self._region_errors.pop(key, None)
        if key in self._region_errors:
            return
        self._focus = key
        if not self._map.needs_region(key):
            self._map.expanded.add(key)
            self._render()
            return
        if self._busy:
            if self._active_region and key != self._active_region and key not in self._pending_regions:
                self._pending_regions.append(key)
            return
        self._active_region = key
        self._cancel = threading.Event()
        snapshot, node = self._map.snapshot, dict(self._map.nodes[key])
        generation, cancel = self._generation, self._cancel
        def prepared(value):
            if value['cached']:
                self._region_loaded(value['region'])
            else:
                self._run_ai(region_prompt(snapshot, node, value), '按粒度理解：' + node['label'],
                    lambda text: accept_region(snapshot, node, value, text), self._region_loaded)
        self._render()
        self._job(lambda: prepare_region(snapshot, node, cancel, lambda text: self.progress.emit(generation, text)),
                  prepared, '按需加载 / 理解：' + node['label'])

    def _region_loaded(self, region):
        self._map.merge(region)
        self._active_region = ''
        self._render()
        self._coverage()
        self._report('已加载局部理解：' + self._map.nodes[region['root']]['label'] + '；地图位置保持不变。')
        self._next_region()

    def _next_region(self):
        if not self._busy and not self._cancel.is_set() and self._pending_regions:
            self._expand(self._pending_regions.popleft())

    def _coverage(self):
        self.coverage.clear()
        if self._map:
            for row in coverage_rows(self._map.metrics()):
                item = QTreeWidgetItem([row['label'], f"{row['indexed_files']} / {row['files']}", str(row['symbols']), row['status']])
                item.setData(0, Qt.ItemDataRole.UserRole, row)
                for column in range(4):
                    item.setToolTip(column, row['engine'] + '\n' + row['hint'] + '\n' + '\n'.join(row['messages']))
                self.coverage.addTopLevelItem(item)

    def _coverage_selected(self, item, _column=0):
        row = item.data(0, Qt.ItemDataRole.UserRole)
        self.details.setPlainText(row['label'] + ' · ' + row['status'] + '\n' + row['engine'] + '\n' + row['hint'] + '\n' + '\n'.join(row['messages']))
        self.info_tabs.setCurrentWidget(self.details)

    def _render(self):
        self._revision += 1
        projection = self._map.project(self._focus) if self._map else dict(map_id='', nodes=[], edges=[], breadcrumbs=[], total=0,
            empty=self._last_error or '先由 AI 理解实际代码的分层架构、职责边界和数据走向。')
        palette = self.palette()
        projection.update(revision=str(self._revision), loading=self._active_region, errors=self._region_errors, busy=self._busy,
            auto_load=self._auto_enabled,
            roads=self.roads.currentData(), theme={
                'background': palette.color(QPalette.ColorRole.Base).name(), 'text': palette.color(QPalette.ColorRole.Text).name(),
                'muted': palette.color(QPalette.ColorRole.PlaceholderText).name(), 'panel': palette.color(QPalette.ColorRole.Window).name(),
                'border': palette.color(QPalette.ColorRole.Mid).name()})
        self.canvas.render(projection)
        self.breadcrumbs.setText(' › '.join(item['label'] for item in projection['breadcrumbs']) or '架构全景')
        self._sync()

    def navigate(self, key):
        if self._map and key in self._map.nodes:
            self._focus = key
            self._render()
            if key == 'project':
                self.canvas.fit()
            elif hasattr(self.canvas, 'focus'):
                self.canvas.focus(key)

    def up(self):
        if self._map and self._focus != 'project':
            self.navigate(self._map.nodes[self._focus].get('parent', 'project'))

    def _geometry(self, data):
        if not self._map or data.get('map_id') != self._map.snapshot.get('map_id'):
            return
        bounds = self._map.snapshot.setdefault('geometry', {})
        changed = False
        for key, rect in data.get('bounds', {}).items():
            if key not in self._map.nodes or key in bounds or not isinstance(rect, list) or len(rect) != 4:
                continue
            if not all(isinstance(n, (int, float)) and not isinstance(n, bool) and math.isfinite(n) and abs(n) < 1e8 for n in rect) or min(rect[2:]) <= 0:
                continue
            parent = self._map.nodes[key].get('parent')
            outer = bounds.get(parent)
            x, y, w, h = rect
            if outer and (x < outer[0]-1e-5 or y < outer[1]-1e-5 or x+w > outer[0]+outer[2]+1e-5 or y+h > outer[1]+outer[3]+1e-5):
                continue
            bounds[key] = rect
            changed = True
        if changed:
            try:
                write_json(cache_path(self._project_dir).with_name('geometry.json'), dict(map_id=data['map_id'], bounds=bounds))
            except OSError as error:
                self._report('地图位置缓存写入失败：' + str(error))

    def _action(self, text):
        try:
            data = json.loads(text)
        except (ValueError, TypeError):
            return
        if not isinstance(data, dict):
            return
        if data.get('action') == 'geometry':
            self._geometry(data)
            return
        if data.get('revision') != str(self._revision) or not self._map:
            return
        key = data.get('id')
        if data.get('action') == 'granularity':
            self.granularity.setText('当前粒度：' + str(data.get('label', '架构')) + ' · 放大揭示细节，缩小保留位置；道路为数据走向。')
        elif data.get('action') == 'road':
            self.details.setPlainText(str(data.get('detail', '')))
            self.info_tabs.setCurrentWidget(self.details)
        elif key in self._map.nodes:
            self._selected = key
            if data.get('action') == 'expand':
                self._expand(key, data.get('retry', False))
            elif data.get('action') == 'open':
                self.open_source()
            else:
                self._show_details(key)
            self._sync()

    def _show_details(self, key):
        node = self._map.nodes[key]
        roads = [edge for edge in self._map.edges if edge['src'] == key or edge['dst'] == key]
        lines = [node['label'], '类型：' + node['kind'], '理解状态：' + node.get('confidence', '语言服务事实'), node.get('detail', '')]
        for edge in roads:
            lines.append(f"\n{edge['kind']}：{self._map.nodes.get(edge['src'], {}).get('label', edge['src'])} → {self._map.nodes.get(edge['dst'], {}).get('label', edge['dst'])} · {edge.get('label', '')}\n{edge.get('detail', '')}")
            lines.extend(f"  {item['file']}:{item['line']} · {item['reason']}" for item in edge.get('evidence', []))
        lines.append('\n代码依据：')
        lines.extend(f"{item['file']}:{item['line']} · {item['reason']}" for item in node.get('evidence', []))
        if node.get('file'):
            lines.append(node['file'] + ':' + str(node.get('line', 1)))
        if key in self._region_errors:
            lines.append('\n局部理解未完成：' + self._region_errors[key])
        self.details.setPlainText('\n'.join(lines))
        self.info_tabs.setCurrentWidget(self.details)
        self.review_file_changed.emit(self.review_file())

    def review_file(self):
        node = self._map.nodes.get(self._selected, {}) if self._map else {}
        path = node.get('file')
        if path and Path(path).is_file():
            return str(path)
        from core.code_map.service import cache_path
        path = cache_path(self._project_dir) if self._project_dir else None
        return str(path) if path is not None and path.is_file() else ''

    def _search(self, text):
        self.results.clear()
        for node in self._map.search(text) if self._map else []:
            item = QListWidgetItem(node['label'] + ' · ' + node['kind'])
            item.setData(Qt.ItemDataRole.UserRole, node['id'])
            self.results.addItem(item)

    def _search_selected(self, item):
        key = item.data(Qt.ItemDataRole.UserRole)
        self._selected = key
        self._map.expanded.update(self._map.ancestors(key)[:-1])
        self.navigate(key)
        self._show_details(key)

    def open_source(self):
        node = self._map.nodes.get(self._selected, {}) if self._map else {}
        path = node.get('file')
        if path and Path(path).is_file():
            if self._main_window and hasattr(self._main_window, 'open_project_dir') and Path(path).resolve().is_relative_to(Path(self._project_dir).resolve()):
                self._main_window.open_project_dir(self._project_dir)
                self._main_window.open_editor_file(path)
            else:
                QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def open_config(self):
        if self._main_window and self._project_dir:
            self._main_window.open_project_ai_config(self._project_dir, parent=self, initial_page='项目配置')
            self.refresh_files()
