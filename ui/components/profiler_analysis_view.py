"""Evidence tables, timelines, heap comparisons and navigable diagnostic stacks."""
from ui.i18n import tr
import json

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QLabel,
                            QPushButton, QTableWidget, QTableWidgetItem,
                            QLineEdit, QPlainTextEdit, QScrollArea, QSplitter,
                            QTreeWidget, QTreeWidgetItem)

from .profiler_timeline import ProfilerTimeline


def fill_table(table, data):
    columns, rows = data.get('columns', []), data.get('rows', [])
    table.setColumnCount(len(columns))
    table.setHorizontalHeaderLabels(columns)
    table.setRowCount(len(rows))
    for row_no, row in enumerate(rows):
        for col_no, value in enumerate(row):
            item = QTableWidgetItem('NULL' if value is None else str(value))
            item.setToolTip(item.text())
            table.setItem(row_no, col_no, item)
    table.resizeColumnsToContents()
    for i in range(len(columns)):
        table.setColumnWidth(i, min(360, table.columnWidth(i)))


def _table():
    table = QTableWidget()
    table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    table.horizontalHeader().setStretchLastSection(True)
    return table


class ProfilerAnalysisView(QTabWidget):
    heap_path_requested = pyqtSignal(str)
    compare_requested = pyqtSignal(str)
    query_requested = pyqtSignal(str)
    location_requested = pyqtSignal(str, int, int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.record, self._summary, self._findings = None, {}, []
        trends, row, layout = self._page('时间线')
        self.track_picker = ChoiceBox()
        self.track_picker.currentIndexChanged.connect(self._track_changed)
        row.addWidget(self.track_picker, 1)
        reset = QPushButton(tr('重置缩放'))
        reset.clicked.connect(lambda: (self.trend.reset_view(), self.intervals.reset_view()))
        row.addWidget(reset)
        self.trend = ProfilerTimeline()
        self.intervals = ProfilerTimeline()
        self.intervals.event_selected.connect(self._event_selected)
        split = QSplitter(Qt.Orientation.Vertical)
        split.addWidget(self.trend)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.intervals)
        self.interval_scroll = scroll
        split.addWidget(scroll)
        layout.addWidget(split, 1)
        self.timeline_note = QLabel()
        self.timeline_note.setWordWrap(True)
        layout.addWidget(self.timeline_note)
        _, row, layout = self._page('诊断 / 线程 / 帧')
        self.diagnostic_picker = ChoiceBox()
        self.diagnostic_picker.currentIndexChanged.connect(self._diagnostic_changed)
        row.addWidget(self.diagnostic_picker, 1)
        self.diagnostics = _table()
        self.diagnostics.cellClicked.connect(self._finding_selected)
        self.diagnostics.cellDoubleClicked.connect(self._source_selected)
        layout.addWidget(self.diagnostics, 1)
        self.evidence = QPlainTextEdit()
        self.evidence.setReadOnly(True)
        self.evidence.setMaximumBlockCount(2000)
        self.diagnostic_details = QTabWidget()
        self.diagnostic_details.addTab(self.evidence, tr('证据 / 分析边界'))
        self.stack_tree = QTreeWidget()
        self.stack_tree.setHeaderLabels([tr('问题 / 访问线程 / 调用栈'), tr('源码位置')])
        self.stack_tree.setColumnWidth(0, 420)
        self.stack_tree.itemDoubleClicked.connect(self._stack_source_selected)
        self.diagnostic_details.addTab(self.stack_tree, tr('调用栈 / 引用链'))
        layout.addWidget(self.diagnostic_details, 1)
        _, row, layout = self._page('堆 / 泄漏排查')
        self.heap_statistics = QLabel()
        self.heap_statistics.setWordWrap(True)
        self.heap_statistics.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.heap_statistics)
        self.baseline = ChoiceBox()
        row.addWidget(self.baseline, 1)
        self.compare_button = QPushButton(tr('与基线比较'))
        self.compare_button.clicked.connect(lambda: self.compare_requested.emit(self.baseline.currentData() or ''))
        row.addWidget(self.compare_button)
        row = QHBoxLayout()
        self.object_id = QLineEdit()
        self.object_id.setPlaceholderText(tr('对象 ID（双击 Top 对象行填入）'))
        row.addWidget(self.object_id, 1)
        self.root_button = QPushButton(tr('查找到 GC Root 的强引用链'))
        self.root_button.clicked.connect(lambda: self.heap_path_requested.emit(self.object_id.text().strip()))
        row.addWidget(self.root_button)
        layout.addLayout(row)
        self.heap_picker = ChoiceBox()
        self.heap_picker.currentIndexChanged.connect(self._heap_changed)
        layout.addWidget(self.heap_picker)
        self.heap_table = _table()
        self.heap_table.cellDoubleClicked.connect(self._heap_object_selected)
        layout.addWidget(self.heap_table, 1)
        self.heap_note = QLabel()
        self.heap_note.setWordWrap(True)
        self.heap_note.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.heap_note)
        self.set_record(None, [])

    def _page(self, title):
        page = QWidget()
        layout = QVBoxLayout(page)
        row = QHBoxLayout()
        layout.addLayout(row)
        self.addTab(page, title)
        return page, row, layout

    def set_record(self, record, records):
        self.record = record
        self._summary = (record or {}).get('summary') or {}
        self._findings = (self._summary.get('diagnostics') or {}).get('findings', [])
        self.track_picker.clear()
        for track in (self._summary.get('timeline') or {}).get('tracks', []):
            self.track_picker.addItem(f"{track['name']} ({track.get('unit', '')})", track)
        self._track_changed()
        timeline = self._summary.get('timeline') or {}
        self.intervals.set_data(events=timeline.get('events', []))
        self.interval_scroll.setVisible(bool(timeline.get('events')))
        self.trend.setVisible(bool(self.track_picker.count()) or not timeline.get('events'))
        self.timeline_note.setText('滚轮缩放；悬停查看原值；点击片段查询明细。' + timeline.get('event_selection', '') + timeline.get('sampling', ''))
        self.diagnostic_picker.clear()
        finding_table = dict(columns=['严重程度', '类型', '结论 / 候选'],
                             rows=[[f.get('severity'), f.get('kind'), f.get('title')] for f in self._findings])
        self.diagnostic_picker.addItem(tr('问题 / 排查候选'), finding_table)
        for key, label in [('diagnostic_frames', '检测器调用栈 / 引用链'), ('thread_states', '线程状态耗时'),
                           ('blocked_functions', '阻塞函数'), ('heap_frames', 'Native 分配调用栈')]:
            if self._summary.get(key, {}).get('rows'):
                self.diagnostic_picker.addItem(label, self._summary[key])
        for key, data in (self._summary.get('frame_analysis') or {}).items():
            if isinstance(data, dict) and 'rows' in data:
                self.diagnostic_picker.addItem('帧 · ' + key, data)
        self._diagnostic_changed()
        self._show_stacks()
        self.baseline.clear()
        for other in records:
            if other.get('id') != (record or {}).get('id') and 'heap_objects' in {t['name'] for t in (other.get('summary') or {}).get('tables', [])}:
                self.baseline.addItem(str(other.get('created_at', ''))[:19] + ' · ' + other.get('source_name', other.get('mode', 'heap')), other['id'])
        heap = 'heap_objects' in {t['name'] for t in self._summary.get('tables', [])}
        self.compare_button.setEnabled(heap and self.baseline.count() > 0)
        self.root_button.setEnabled(heap)
        self.heap_picker.clear()
        for key, label in [('heap_classes', '类型 / 数量 / 浅大小'), ('heap_largest_objects', 'Top 对象'),
                           ('heap_allocation_sites', 'Native 分配热点（采样估计）'), ('heap_statistics', '堆统计'),
                           ('heap_comparison', '双快照类型增长'), ('heap_growth_candidates', '增长排查候选'),
                           ('heap_reference_path', '已查询的 GC Root 引用链')]:
            data = self._summary.get(key)
            if isinstance(data, dict) and 'columns' in data:
                self.heap_picker.addItem(label, (key, data))
        self._heap_changed()
        self.heap_note.setText('浅大小与增长不等于泄漏或 retained size。' + str(self._summary.get('limitations', '')) +
                               '\n' + '\n'.join(self._summary.get('heap_limitations') or []))
        statistics = self._summary.get('heap_statistics') or {}
        if 'columns' in statistics:
            self.heap_statistics.setText(tr('Native 分配采样统计见下表；结束时未观察到释放不等于泄漏。'))
        else:
            labels = [('objects', '对象'), ('references', '引用'), ('classes', '类型'), ('roots', 'GC Roots'), ('shallow_bytes', '浅大小（字节）')]
            self.heap_statistics.setText(' · '.join(f'{label}: {statistics[key]:,}' for key, label in labels if key in statistics)
                                        or '选择堆快照或 Native 分配记录查看堆统计')
            self.heap_statistics.setToolTip(json.dumps(statistics, ensure_ascii=False, indent=2))

    def _track_changed(self):
        track = self.track_picker.currentData() or {}
        self.trend.set_data(points=track.get('points', []), unit=track.get('unit', ''))

    def _diagnostic_changed(self):
        fill_table(self.diagnostics, self.diagnostic_picker.currentData() or {})
        limits = (self._summary.get('diagnostics') or {}).get('limitations', [])
        self.evidence.setPlainText('\n'.join(limits + (self._summary.get('notes') or [])))
        self.diagnostic_details.setCurrentWidget(self.evidence)

    def _finding_selected(self, row, _col):
        if self.diagnostic_picker.currentIndex() == 0 and row < len(self._findings):
            finding = self._findings[row]
            self.evidence.setPlainText(json.dumps(finding, ensure_ascii=False, indent=2))
            item = self._stack_issues.get(str(finding.get('id')))
            if item is not None:
                self.stack_tree.setCurrentItem(item)
                self.stack_tree.scrollToItem(item)
                self.diagnostic_details.setCurrentWidget(self.stack_tree)

    def _show_stacks(self):
        self.stack_tree.clear()
        self._stack_issues, threads = {}, {}
        data = self._summary.get('diagnostic_frames') or {}
        columns = data.get('columns', [])
        required = ('issue_id', 'thread_id', 'frame_index', 'function', 'file', 'line')
        if not all(key in columns for key in required):
            return
        for row in data.get('rows', []):
            issue, thread, index, function, path, line = [row[columns.index(key)] for key in required]
            issue = str(issue)
            if issue not in self._stack_issues:
                title = next((f.get('title') for f in self._findings if str(f.get('id')) == issue), '诊断报告 ' + issue)
                self._stack_issues[issue] = QTreeWidgetItem(self.stack_tree, [str(title)])
            key = (issue, str(thread))
            if key not in threads:
                threads[key] = QTreeWidgetItem(self._stack_issues[issue], ['引用链' if thread == 'reference_path' else '访问线程 ' + str(thread or '未注明')])
            item = QTreeWidgetItem(threads[key], [f'#{index} {function}', f'{path}:{line}' if path and line else ''])
            item.setData(0, Qt.ItemDataRole.UserRole, (path, line))
        self.stack_tree.expandAll()

    def _stack_source_selected(self, item, _column):
        location = item.data(0, Qt.ItemDataRole.UserRole)
        if location and location[0] and isinstance(location[1], int) and location[1] > 0:
            self.location_requested.emit(str(location[0]), location[1], 1)

    def _source_selected(self, row, _col):
        data = self.diagnostic_picker.currentData() or {}
        columns = data.get('columns', [])
        if 'file' in columns and 'line' in columns:
            values = data['rows'][row]
            path, line = values[columns.index('file')], values[columns.index('line')]
            if path and isinstance(line, int) and line > 0:
                self.location_requested.emit(str(path), line, 1)

    def _heap_changed(self):
        selected = self.heap_picker.currentData()
        fill_table(self.heap_table, selected[1] if selected else {})

    def _heap_object_selected(self, row, _col):
        selected = self.heap_picker.currentData()
        if not selected:
            return
        columns = selected[1].get('columns', [])
        if 'object_id' in columns:
            self.object_id.setText(str(selected[1]['rows'][row][columns.index('object_id')]))
        elif selected[0] == 'heap_allocation_sites' and 'callsite_id' in columns:
            callsite = selected[1]['rows'][row][columns.index('callsite_id')]
            if not isinstance(callsite, int):
                return
            if self._summary.get('heap_source') in ('native_hook', 'native_hook_statistic'):
                self.query_requested.emit(f'''SELECT f.*,d.data AS function_name FROM native_hook_frame f
                    LEFT JOIN data_dict d ON d.id=f.symbol_id WHERE f.callchain_id={callsite} ORDER BY f.depth LIMIT 200''')
            else:
                self.query_requested.emit(f'''WITH RECURSIVE frames(id,parent_id,frame_id,depth) AS (
                    SELECT id,parent_id,frame_id,0 FROM stack_profile_callsite WHERE id={callsite}
                    UNION ALL SELECT p.id,p.parent_id,p.frame_id,f.depth+1 FROM stack_profile_callsite p
                    JOIN frames f ON p.id=f.parent_id WHERE f.depth<127)
                    SELECT f.depth,f.id AS callsite_id,s.* FROM frames f
                    LEFT JOIN stack_profile_frame s ON s.id=f.frame_id ORDER BY f.depth LIMIT 128''')

    def show_heap_path(self, result):
        self.setCurrentIndex(2)
        self.heap_picker.addItem(tr('GC Root 强引用链'), ('path', result))
        self.heap_picker.setCurrentIndex(self.heap_picker.count() - 1)
        self.heap_note.setText(tr('找到引用链。') if result.get('found') else tr('未找到引用链；对象可能不可达或已达到搜索上限。'))
        if result.get('truncated'):
            self.heap_note.setText(self.heap_note.text() + '搜索达到上限，结果不完整。')

    def _event_selected(self, event):
        source = event.get('source')
        if source not in ('slice', 'callstack', 'sched', 'sched_slice'):
            return
        ts = int(event['start_ns'])
        self.query_requested.emit(f'SELECT * FROM {source} WHERE ts={ts} LIMIT 200')
