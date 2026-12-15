"""Project graph exploration, coverage evidence and real MCP interface checks."""
from ui.i18n import tr
import json
from pathlib import Path
from time import perf_counter
from datetime import datetime

from PyQt6.QtCore import Qt, QTimer
from ui.widgets.qt import QWidget, QTableWidgetItem, QPushButton, QProgressBar, QDialog
from core.context_mirror.codegraph import GraphStore, configured_server, database_path, source_evidence, node_data
from core.ai_module.mcp.code_analysis.client import run_server
from ui.components.codegraph_layout import GraphWorkspaceLayout
from utils.async_worker import run_cpu

TOOL_LABELS = {
    'index_rebuild': ('重建项目索引', '执行时打开范围对话框：选择一个或多个重点目录，其他代码保留为黑盒。'),
    'symbol_search': ('搜索符号', '按名称、类型或文件范围定位符号。'),
    'symbol_context': ('符号全景', '一次查看声明、文档摘要、源码范围及直接入向 / 出向关系和调用位置。'),
    'code_overview': ('项目定向地图', '从索引缓存查看模块枢纽、文档摘要及入口候选；可限定目录。'),
    'signature_check': ('调用签名检查', '静态核验已索引 Python 调用参数，分别显示不匹配和未核验项。'),
    'symbol_inbound': ('谁引用它', '查看指向选中符号的直接关系。'),
    'symbol_outbound': ('它引用谁', '查看选中符号指向的直接关系。'),
    'symbol_trace': ('多层关系追踪', '按方向、关系类型和跳数探索调用链。'),
    'symbol_unreferenced': ('零引用候选', '查找索引中没有入向引用的符号；不能直接认定为无用代码。'),
    'edge_search': ('筛选关系', '按关系类型、来源和目标查找图谱边。'),
    'graph_stats': ('图谱统计', '节点、关系类型及提取器注册信息。'),
    'graph_query': ('只读图谱查询', '使用 SELECT 核对图谱事实，结果数量受 limit 限制。'),
    'impact_analysis': ('变更影响分析', '按关系类型分组查看上游与下游影响。'),
}


class CodeGraphBrowser(GraphWorkspaceLayout, QWidget):
    def __init__(self, project='', parent=None):
        super().__init__(parent)
        self.project = project
        self._generation = self._detail_generation = 0
        self._busy = False
        self._nodes, self._search_nodes, self._edges, self._stats, self._selected = {}, {}, [], None, None
        self._tool_schemas = {}
        self._diagnostic_rows = []
        self._dependency_rows = []
        self._tool_display_rows = []
        self._last_trace = None
        self._building_parameters = False
        self._help_dialog = None
        self._build_workspace()
        import weakref
        from PyQt6 import sip
        from ui.widgets.theme import on_theme_apply
        reference = weakref.ref(self)
        def repaint_dependencies(theme):
            widget = reference()
            if widget is not None and not sip.isdeleted(widget):
                widget._paint_dependency_rows(theme)
        on_theme_apply(repaint_dependencies)
        self.set_project(project)

    def _initial_load(self):
        if self._ai_enabled and self.project and Path(self._database.text()).is_file() and self._stats is None and not self._busy:
            self._load()

    def set_project(self, project):
        self._generation += 1
        self._set_busy(False)
        self.project = project
        from core.ai_module.ai_config import load_config
        self._ai_enabled = bool(project and load_config(project).enable_code_analysis)
        self._selected = None
        self._nodes, self._search_nodes, self._edges, self._stats = {}, {}, [], None
        self._last_trace = None
        self._issue_buttons['call'].setText(tr('未解析调用'))
        self._issue_buttons['inheritance'].setText(tr('未解析继承'))
        self._project_title.setText(Path(project).name if project else tr('尚未选择项目'))
        self._project_title.setToolTip(project)
        self._symbols.setRowCount(0)
        self._relations.setRowCount(0)
        self._graph.set_graph_data({}, [])
        self._evidence.clear()
        self._source_view.clear()
        self._selection_title.setText(tr('选择符号，核对它的理解'))
        self._selection_meta.clear()
        self._deepen_button.hide()
        self._coverage.clear()
        self._query.clear()
        self._node_type.clear()
        self._node_type.addItem(tr('全部节点类型'), '')
        self._edge_type.clear()
        self._edge_type.addItem(tr('全部关系类型'), '')
        self._database.setText(database_path(project) if project else '')
        self._languages.setRowCount(0)
        self._diagnostics.setRowCount(0)
        self._diagnostic_rows = []
        self._diagnostic_query.clear()
        self._diagnostic_evidence.clear()
        self._gap_source.clear()
        self._gap_detail.setText(tr('选择一条记录，核对原因与源码。'))
        self._gap_count.clear()
        self._dependency_rows = []
        self._dependency_table.setRowCount(0)
        self._dependency_detail.clear()
        self._dependency_summary.setText(tr('重建索引后自动核对重点代码的依赖；已有索引可点击“重新核对资料”。'))
        self._dependency_query.clear()
        self._tool_schemas = {}
        self._tool_result.clear()
        self._tool_summary.clear()
        self._tool_results_table.setRowCount(0)
        self._tool_display_rows = []
        self._understanding.setText(tr('重建索引后展示当前项目的实际解析范围。'))
        self._tool_timing.setText(tr('真实 MCP 调用会分别记录服务启动和接口响应时间。'))
        for metric in self._metrics.values():
            metric.setText('—')
        self._tool_changed()
        state = ('codegraph-mcp 已按项目配置启用。' if self._ai_enabled else
                 'codegraph-mcp 开发阶段，AI 默认关闭；可在“AI 配置 → MCP”手动启用。图谱按钮可手动操作。')
        self._status.setText(state + ('尚无索引，点击“重建索引”开始解析当前项目。'
                            if not project or not Path(self._database.text()).is_file() else '已发现项目索引，可以刷新查看。'))
        if project and self._ai_enabled:
            QTimer.singleShot(0, self._initial_load)

    def _job(self, work, done, message, synchronize=True):
        if not self.project:
            self._status.setText(tr('当前没有项目。'))
            return
        if self._busy:
            self._status.setText(tr('正在处理，请等待当前操作完成。'))
            return
        self._set_busy(True)
        generation = self._generation
        project, database = self.project, self._database.text()
        self._status.setText(message)
        def measured():
            started = perf_counter()
            if synchronize:
                from core.context_mirror.codegraph_incremental import read_current
                result = read_current(project, database, work)
            else:
                result = work()
            return result, (perf_counter() - started) * 1000
        def success(measurement):
            if generation != self._generation:
                return
            self._set_busy(False)
            result, elapsed = measurement
            self._metrics['latency'].setText(f'{elapsed:.1f} ms')
            self._metrics['latency'].setToolTip(message + '；后台操作耗时，不含图形布局与界面绘制')
            done(result)
        def failed(error):
            if generation != self._generation:
                return
            self._set_busy(False)
            self._last_trace = None
            self._status.setText('操作失败：' + str(error))
        self._worker = run_cpu(measured, success, failed)

    def _set_busy(self, busy):
        self._busy = busy
        for button in self.findChildren(QPushButton):
            if button.objectName() != 'graphHelpButton' and button.window() is not self._help_dialog:
                button.setEnabled(not busy)
        self._tool.setEnabled(not busy)
        self._tool_parameters.setEnabled(not busy)
        self._tool_arguments.setReadOnly(busy)

    def _show_help(self):
        from ui.components.codegraph_help_dialog import CodeGraphHelpDialog
        if self._help_dialog is None:
            self._help_dialog = CodeGraphHelpDialog(self)
        self._help_dialog.refresh()
        self._help_dialog.show()
        self._help_dialog.raise_()
        self._help_dialog.activateWindow()

    def _service(self, rebuild=False, scope=None):
        entry = configured_server(self.project) if self.project else None
        if not entry:
            self._status.setText(tr('当前没有项目。'))
            return
        project = self.project
        self._database.setText(database_path(project, entry))
        def done(result):
            self._tool_schemas = result['tools']
            self._tool_changed()
            self._tool_result.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))
            self._tool_timing.setText(f'服务启动与工具发现 {result.get("startup_ms", 0):.1f} ms'
                                      + (f' · 索引执行 {result.get("query_ms", 0):.1f} ms' if rebuild else ''))
            self._status.setText('MCP 握手成功，发现 ' + str(len(result['tools'])) + ' 个工具。'
                                 + ('缺少预期工具：' + ', '.join(result['missing']) if result['missing'] else ''))
            if rebuild:
                self._load()
        arguments = None
        if scope:
            arguments = dict(scope_mode=scope['mode'], blackbox_descriptions=scope['blackbox_descriptions'], dependency_sources=scope.get('dependency_sources', []))
            if scope['mode'] == 'focus':
                arguments['focus_directories'] = scope['focus_directories']
        self._job(lambda: run_server(entry, project, rebuild, arguments=arguments), done,
                  '正在后台重建当前项目索引…' if rebuild else '正在后台进行 MCP 握手及工具 Schema 检查…', synchronize=False)

    def _probe(self):
        self._service()

    def _rebuild(self, extra_focus=None, edit_sources=False):
        if self._busy or not self.project:
            return
        from ui.components.codegraph_scope_dialog import CodeGraphScopeDialog
        dialog = CodeGraphScopeDialog(self.project, self, extra_focus=extra_focus or [])
        if edit_sources:
            dialog.settings_tabs.setCurrentIndex(1)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self._service(True, dialog.value())

    def _deepen_selected(self):
        node = self._nodes.get(self._selected) or {}
        relative = node.get('raw', {}).get('boundary_path')
        if not relative:
            self._status.setText(tr('请先选中一个黑盒模块或黑盒文件。'))
            return
        from core.context_mirror.codegraph_scope import load_scope
        from core.context_mirror.codegraph_dependency_sources import is_artifact
        try:
            scope = load_scope(self.project) or {}
        except (OSError, ValueError):
            self._rebuild(edit_sources=True)
            return
        if is_artifact(self.project, relative, scope):
            self._status.setText(tr('此目录属于已声明产物。请先调整产物范围，再选择需要深入的源码目录。'))
            self._rebuild(edit_sources=True)
            return
        path = (Path(self.project) / relative).resolve()
        if path.is_file():
            path = path.parent
        self._rebuild([path.relative_to(Path(self.project).resolve()).as_posix() or '.'])

    def _store(self):
        return GraphStore(self._database.text())

    def _load(self):
        store = self._store()
        def done(result):
            self._stats = result
            extraction = result.get('extraction') or {}
            if extraction:
                self._coverage.setText(
                    f'本地登记：{extraction.get("source_files", 0)} 文件 / {extraction.get("symbol_count", 0)} 内部符号；'
                    f'未解析调用 {extraction.get("unresolved_calls", 0)}；'
                    f'未解析继承 {extraction.get("unresolved_inheritance", 0)}。'
                    + ('仅有文件级信息：' + ', '.join(extraction['file_level_only_extensions']) + '。'
                       if extraction.get('file_level_only_extensions') else '')
                    + ('索引已达到上限。' if extraction.get('truncated') else '')
                    + (f'语法错误文件 {len(extraction["syntax_error_files"])}。' if extraction.get('syntax_error_files') else ''))
                scope = extraction.get('scope')
                if scope:
                    description = '整个项目' if scope['mode'] == 'full' else '、'.join(scope['focus_directories'])
                    self._coverage.setText('重点范围：' + description
                                           + f' · 深入 {extraction.get("focused_source_files", 0)} 文件'
                                           + f' · 黑盒 {extraction.get("blackbox_source_files", 0)} 文件'
                                           + f' / {extraction.get("blackbox_api_count", 0)} 个公开接口\n' + self._coverage.text())
                else:
                    self._coverage.setText('旧索引尚未记录重点范围，请重建并选择重点目录。\n' + self._coverage.text())
            else:
                self._coverage.setText(tr('当前索引尚未包含本地覆盖明细；重建后可查看语言覆盖与未解析记录。'))
            self._node_type.clear()
            self._node_type.addItem(tr('全部节点类型'), '')
            for kind, count in result['nodes'].items():
                self._node_type.addItem(f'{kind} ({count})', kind)
            self._edge_type.clear()
            self._edge_type.addItem(tr('全部关系类型'), '')
            for kind, count in result['edges'].items():
                self._edge_type.addItem(f'{kind} ({count})', kind)
            self._evidence.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))
            self._show_coverage(result)
            if self._pages.currentIndex() == 2:
                self._load_diagnostics()
            elif self._pages.currentIndex() == 4:
                self._load_dependencies()
            else:
                self._search()
        project = self.project
        self._job(lambda: store.coverage(project), done, '正在读取本地图谱统计与解析覆盖…')

    def _show_coverage(self, result):
        extraction = result.get('extraction') or {}
        self._metrics['nodes'].setText(f'{sum(result["nodes"].values()):,}')
        self._metrics['edges'].setText(f'{sum(result["edges"].values()):,}')
        languages = extraction.get('languages') or {}
        parsed = sum(row['parsed_files'] for row in languages.values())
        total = sum(row.get('focused_files', row['files']) for row in languages.values())
        self._metrics['coverage'].setText(f'{parsed}/{total}' if languages else tr('待重建'))
        self._metrics['coverage'].setToolTip(tr('本地适配器生成语法树的文件数 / 本地重点文件数；黑盒不计入分母，不等于语义完整率，PHP 由上游另行解析'))
        self._languages.setRowCount(len(languages))
        for index, (language, row) in enumerate(sorted(languages.items(), key=lambda item: (-item[1]['parsed_files'], item[0]))):
            for col, value in enumerate([language, row.get('focused_files', row['files']), row.get('blackbox_files', 0), row['parsed_files'], row['symbol_files'], row['symbols'], row['ast_depth']]):
                self._languages.setItem(index, col, QTableWidgetItem(str(value)))
            bar = QProgressBar()
            count = row.get('focused_files', row['files'])
            bar.setRange(0, max(1, count))
            bar.setValue(row['parsed_files'])
            bar.setFormat(f'{row["parsed_files"]} / {count}')
            bar.setToolTip(tr('生成语法树的文件数 / 扫描文件数'))
            self._languages.setCellWidget(index, 3, bar)
        inventory_total = sum(row['files'] for row in languages.values())
        if result['nodes'].get('File', 0) > inventory_total and languages:
            index = self._languages.rowCount()
            self._languages.insertRow(index)
            for col, value in enumerate(['PHP（上游）', result['nodes']['File'] - inventory_total, 0, '上游提取', '未提供', '见 MCP 统计', '未提供']):
                self._languages.setItem(index, col, QTableWidgetItem(str(value)))
        self._languages.resizeColumnsToContents()
        resolved, unresolved = extraction.get('resolved_calls'), extraction.get('unresolved_calls')
        self._issue_buttons['call'].setText(f'调用接口缺口 · {extraction.get("call_interface_gaps", unresolved if unresolved is not None else "—")}')
        self._issue_buttons['inheritance'].setText(f'未解析继承 · {extraction.get("unresolved_inheritance", "—")}')
        knowledge = extraction.get('dependency_knowledge', {})
        self._issue_buttons['dependency'].setText(f'边界依赖 · 缺口 {knowledge.get("gaps", "—")}')
        calls = f'本地调用位置：已定位 {resolved}，静态未定位 {unresolved}，其中 {extraction.get("call_interfaces_covered", 0)} 个已有接口资料依据（不计知识缺口，不生成调用边）。' if resolved is not None else '当前索引缺少细分覆盖记录，请重建以获得实际数据。'
        dependencies = extraction.get('dependencies') or {}
        imports = (f'导入依赖：重点内部 {dependencies.get("project", 0)}，黑盒边界 {dependencies.get("black_box", 0)}，外部或未定位 {dependencies.get("outside_or_unresolved", 0)}。'
                   if dependencies else '')
        freshness = result.get('freshness') or {}
        fresh = (f'内容核对：{len(freshness.get("added", []))} 个新增、{len(freshness.get("changed", []))} 个有变化、{len(freshness.get("missing", []))} 个已不存在。查询前自动更新。'
                 if freshness.get('available') else '索引新鲜度待重建后检查。')
        indexed_at = extraction.get('updated_at', '未提供')
        try:
            indexed_at = datetime.fromisoformat(indexed_at).astimezone().strftime('%Y-%m-%d %H:%M:%S')
        except (ValueError, TypeError):
            pass
        summary = (f'### 当前理解范围\n\n**索引时间：** {indexed_at}\n\n'
                                    + calls + '\n\n' + fresh + '\n\n' + imports + '\n\n'
                                    + (f'接口资料覆盖 {knowledge["covered"]}/{knowledge["total"]}，依赖缺口 {knowledge["gaps"]}。' if knowledge else '')
                                    + '生成 AST 只表示语法已解析；依赖资料覆盖与静态调用定位分别统计。')
        timing = lambda key: f'{extraction[key]:.1f} ms' if key in extraction else '未记录'
        providers = ', '.join(result.get('provenance', {}).get('nodes', {}))
        incremental = extraction.get('incremental') or {}
        update_summary = (f'最近一次更新：重新解析 {incremental.get("parsed_files", 0)} 个重点文件，复用 {incremental.get("reused_files", 0)} 个文件的解析结果；依赖与关系重新核对。\n\n'
                          if incremental else '')
        pipeline = (
            '### 分析过程与性能\n\n项目自有文件扫描 → PHP/Laravel 提取器 / 离线 tree-sitter 语法树 → 符号与静态关系解析 → 项目 SQLite 图谱。\n\n'
            + update_summary +
            f'索引总耗时 {timing("index_total_ms")} · 本地 AST 解析 {timing("parse_ms")} · 符号与关系提取 {timing("extract_ms")} · 黑盒接口分析 {timing("interface_ms")} · 依赖资料核对 {timing("dependency_ms")} · '
            f'AST 最大深度 {extraction.get("ast_max_depth", "未记录")}（语法嵌套层数，与关系跳数不同）。\n\n'
            '依赖：Node.js、better-sqlite3、PHP WASM 解析器、本机各语言 tree-sitter grammar 与提取规则。实际节点来源：' + providers)
        self._understanding.set_document(summary + '\n\n' + pipeline)

    def _load_diagnostics(self):
        store, category, query = self._store(), self._diagnostic_kind.currentData(), self._diagnostic_query.text().strip()
        def done(result):
            self._diagnostic_rows = result['rows']
            self._diagnostics.blockSignals(True)
            self._diagnostics.setRowCount(len(result['rows']))
            for row, item in enumerate(result['rows']):
                state = {'parsed': '已解析', 'file_only': '仅文件', 'syntax_error': '语法错误', 'black_box': '主动黑盒',
                         'empty': '空文件', 'not_parsed': '未解析'}.get(item.get('status'), item.get('status', ''))
                values = [item['file'] + (':' + str(item['line']) if item.get('line') else ''),
                          item.get('target', state), item.get('caller', item.get('symbols', '')), item['reason']]
                for col, value in enumerate(values):
                    cell = QTableWidgetItem(str(value))
                    cell.setToolTip(str(value))
                    self._diagnostics.setItem(row, col, cell)
            self._diagnostics.setCurrentCell(-1, -1)
            self._diagnostics.blockSignals(False)
            self._diagnostics.resizeColumnsToContents()
            for column, width in enumerate((300, 180, 180, 400)):
                self._diagnostics.setColumnWidth(column, min(width, self._diagnostics.columnWidth(column)))
            self._gap_count.setText(
                f'共 {result["total"]} 条，展示 {len(result["rows"])} 条。'
                + ('结果已截断，可输入文件或目标继续筛选。' if result['truncated'] else '')
                + ('选择记录核对源码。' if result['available'] else '当前索引未记录解析明细，请重建索引。'))
            self._status.setText(f'解析记录共 {result["total"]} 条，当前展示 {len(result["rows"])} 条。')
            self._gap_source.clear()
            self._diagnostic_evidence.clear()
            self._gap_detail.setText(tr('选择一条记录，核对原因与源码。'))
            if result['rows']:
                self._diagnostics.setCurrentCell(0, 0)
        self._job(lambda: store.diagnostics(category, query), done, '正在读取解析记录…')

    def _navigate(self, index):
        if index < 0:
            return
        self._pages.setCurrentIndex(index)
        if index == 2 and self._stats and not self._busy:
            self._load_diagnostics()
        elif index == 3 and not self._busy:
            self._tool_changed()
        elif index == 4 and self._stats and not self._busy:
            self._load_dependencies()

    def _diagnostic_filter_changed(self, *_args):
        if self._pages.currentIndex() == 2 and self._stats and not self._busy:
            self._load_diagnostics()

    def _open_gap(self, category):
        if category == 'dependency':
            self._navigation.setCurrentRow(4)
            return
        self._diagnostic_kind.blockSignals(True)
        self._diagnostic_kind.setCurrentIndex(self._diagnostic_kind.findData(category))
        self._diagnostic_kind.blockSignals(False)
        self._diagnostic_query.clear()
        if self._navigation.currentRow() == 2:
            self._diagnostic_filter_changed()
        else:
            self._navigation.setCurrentRow(2)

    def _load_dependencies(self):
        if not self.project or self._busy:
            return
        store = self._store()
        if not store or not Path(self._database.text()).is_file():
            self._dependency_summary.setText(tr('尚无索引，请先重建并选择重点目录。'))
            return
        query, status = self._dependency_query.text().strip(), self._dependency_filter.currentData()
        def done(result):
            self._dependency_rows = [row for row in result['rows'] if not status or row.get('knowledge_status') == status]
            labels = dict(project='项目源码', project_interface='黑盒公开接口', configured_source='已关联依赖来源', skill_document='技能接口说明', skill_query='技能查询已验证', standard='公开标准接口', gap='缺口')
            self._dependency_table.blockSignals(True)
            self._dependency_table.setRowCount(len(self._dependency_rows))
            for index, item in enumerate(self._dependency_rows):
                values = [item['target'], labels.get(item['knowledge_status'], item['knowledge_status']),
                          item['file'] + ':' + str(item['line']), item['reason']]
                for column, value in enumerate(values):
                    cell = QTableWidgetItem(value)
                    cell.setToolTip(value)
                    self._dependency_table.setItem(index, column, cell)
            self._dependency_table.setCurrentCell(-1, -1)
            self._dependency_table.blockSignals(False)
            self._paint_dependency_rows()
            self._dependency_table.resizeColumnsToContents()
            for column, width in enumerate((220, 140, 220, 340)):
                self._dependency_table.setColumnWidth(column, min(width, self._dependency_table.columnWidth(column)))
            report = ((self._stats or {}).get('extraction') or {}).get('dependency_knowledge', {})
            text = (f'接口资料覆盖 {report.get("covered", 0)}/{report.get("total", 0)} · 缺口 {report.get("gaps", 0)} · '
                    f'检查 {report.get("skills_checked", 0)} 个技能 · 读取 {report.get("local_documents_read", 0)} 份技能资料 · HTTP 查询 {report.get("http_queries", 0)} 次 · 当前展示 {len(self._dependency_rows)} 条。')
            if not result['available'] or not report:
                text = '旧索引尚无边界依赖核对记录，请重建索引或点击“重新核对资料”。'
            if result['truncated']:
                text += '列表已截断，请按依赖或使用文件缩小范围。'
            if report.get('notices'):
                text += f'另有 {len(report["notices"])} 条扫描提示，悬停查看。'
            self._dependency_summary.setText(text)
            self._status.setText(f'已读取 {len(self._dependency_rows)} 条边界依赖；缺口项以红色显示。')
            self._dependency_summary.setToolTip('\n'.join(report.get('notices', [])))
            self._dependency_detail.clear()
            if self._dependency_rows:
                self._dependency_table.setCurrentCell(0, 0)
        self._job(lambda: store.diagnostics('boundary_dependency', query, limit=1000), done, '正在读取边界依赖与接口依据…')

    def _paint_dependency_rows(self, theme=None):
        from PyQt6.QtGui import QBrush, QColor
        from ui.widgets.qt import QApplication
        from ui.widgets.theme import THEMES
        theme = theme or THEMES['dark' if QApplication.palette().window().color().lightness() < 128 else 'light']
        for index, item in enumerate(self._dependency_rows):
            for column in range(self._dependency_table.columnCount()):
                cell = self._dependency_table.item(index, column)
                if cell:
                    cell.setForeground(QBrush(QColor(theme.badge_err_text if item['has_gap'] else theme.text)))

    def _dependency_changed(self, row, *_args):
        if 0 <= row < len(self._dependency_rows):
            from core.context_mirror.codegraph_dependencies import evidence_text
            from .codegraph_documents import dependency_markdown
            item = self._dependency_rows[row]
            base = self.project
            proof = next(iter(item.get('evidence', [])), {})
            source = proof.get('source', '')
            if source.startswith(('https://', 'http://')):
                base = source
            elif source:
                path = Path(source)
                base = (path if path.is_absolute() else Path(self.project) / path).parent
            self._dependency_detail.set_document(dependency_markdown(item, self.project), raw=evidence_text(item), base=base)

    def _explore_dependency(self):
        row = self._dependency_table.currentRow()
        if not 0 <= row < len(self._dependency_rows):
            return
        item = self._dependency_rows[row]
        if not item.get('resolved_file'):
            self._status.setText(tr('此依赖未建立项目内实现节点，请在右侧核对来源目录、接口资料或标准接口依据。'))
            return
        self._query.setText(item['resolved_file'])
        self._node_type.setCurrentIndex(0)
        self._navigation.setCurrentRow(1)
        self._search()

    def _recheck_dependencies(self):
        from core.context_mirror.codegraph_dependencies import refresh_evidence
        project, database = self.project, self._database.text()
        def recheck():
            from core.context_mirror.codegraph_incremental import ensure_local_current
            ensure_local_current(project, database)
            return refresh_evidence(project, database)
        def done(_result):
            self._load()
        self._job(recheck, done, '正在核对技能资料与查询结果；代码变化会先自动更新索引…', synchronize=False)

    def _diagnostic_changed(self, row, *_args):
        if not 0 <= row < len(self._diagnostic_rows):
            return
        item = self._diagnostic_rows[row]
        text = json.dumps(item, ensure_ascii=False, indent=2)
        self._gap_detail.setText(item['reason'] + '\n' + item['file']
                                + (':' + str(item['line']) if item.get('line') else ''))
        self._diagnostic_evidence.setPlainText(text)
        self._gap_source.setPlainText('正在读取源码位置…')
        self._detail_generation += 1
        detail, generation, project = self._detail_generation, self._generation, self.project
        def done(evidence):
            if generation == self._generation and detail == self._detail_generation:
                self._gap_source.show_evidence(evidence, base=project)
        evidence_node = dict(item, file=item['file'], line=item.get('line', 1), black_box=item.get('status') == 'black_box')
        self._diagnostic_worker = run_cpu(lambda: source_evidence(project, evidence_node),
                                          done, lambda error: done(dict(status=str(error), source='')))

    def _tool_changed(self, *_args):
        name = self._tool.currentData()
        if not name:
            return
        self._tool_description.setText(TOOL_LABELS.get(name, (name, '服务提供的扩展接口'))[1])
        node = self._nodes.get(self._selected, {})
        qualified = node.get('qualified_name', '')
        kind = self._edge_type.currentData() or ''
        arguments = {
            'index_rebuild': dict(directory=self.project),
            'symbol_search': dict(name=self._query.text().strip(), limit=100,
                                  **({'type': self._node_type.currentData()} if self._node_type.currentData() else {})),
            'symbol_context': dict(qualified_name=qualified, limit=30,
                                   **({'node_id': int(node['id'])} if str(node.get('id', '')).isdigit() else {})),
            'code_overview': dict(limit=20),
            'signature_check': dict(qualified_name=qualified, limit=30,
                                    **({'node_id': int(node['id'])} if str(node.get('id', '')).isdigit() else {})),
            'symbol_inbound': dict(qualified_name=qualified, limit=100),
            'symbol_outbound': dict(qualified_name=qualified, limit=100),
            'symbol_trace': dict(qualified_name=qualified, direction='inbound' if self._direction.currentData() == 'in' else 'outbound', depth=self._depth.value(), limit=100),
            'symbol_unreferenced': dict(exclude_structural=True, limit=100,
                                        **({'node_type': self._node_type.currentData()} if self._node_type.currentData() else {})),
            'edge_search': dict(limit=100, **({'type': kind} if kind else {})),
            'graph_stats': {},
            'graph_query': dict(sql='SELECT type, COUNT(*) AS count FROM nodes GROUP BY type ORDER BY count DESC', limit=100),
            'impact_analysis': dict(qualified_name=qualified, direction='both', depth=self._depth.value(), limit=200),
        }.get(name, {})
        if name in ('symbol_inbound', 'symbol_outbound', 'symbol_trace', 'impact_analysis'):
            arguments['compact'] = True
            if str(node.get('id', '')).isdigit():
                arguments['node_id'] = int(node['id'])
        if kind and name in ('symbol_context', 'symbol_inbound', 'symbol_outbound', 'symbol_trace', 'impact_analysis'):
            arguments['edge_type'] = kind
        self._tool_arguments.setPlainText(json.dumps(arguments, ensure_ascii=False, indent=2))
        schema = self._tool_schemas.get(name)
        self._building_parameters = True
        try:
            self._tool_parameters.set_tool(name, arguments, schema)
        finally:
            self._building_parameters = False
        self._tool_schema.setPlainText(json.dumps(schema, ensure_ascii=False, indent=2) if schema else '点击“检查接口”读取服务实际声明的 Schema。')

    def _parameters_changed(self):
        if not self._building_parameters:
            self._tool_arguments.setPlainText(json.dumps(self._tool_parameters.values(), ensure_ascii=False, indent=2))

    def _run_tool(self):
        if self._busy:
            return
        name = self._tool.currentData()
        if name == 'index_rebuild':
            self._rebuild()
            return
        try:
            arguments = json.loads(self._tool_arguments.toPlainText())
            if not isinstance(arguments, dict):
                raise ValueError('参数必须为 JSON 对象')
            if name in ('symbol_context', 'signature_check', 'symbol_inbound', 'symbol_outbound', 'symbol_trace', 'impact_analysis') and not arguments.get('qualified_name'):
                raise ValueError('请在图谱中选择符号，或填写 qualified_name')
        except (ValueError, TypeError) as error:
            self._status.setText('查询参数有误：' + str(error))
            return
        project, entry = self.project, configured_server(self.project)
        def done(result):
            self._tool_schemas = result['tools']
            self._tool_schema.setPlainText(json.dumps(result['tools'][name], ensure_ascii=False, indent=2))
            self._tool_result.setPlainText(json.dumps(result.get('result'), ensure_ascii=False, indent=2))
            self._show_tool_results(result.get('result'))
            timing = f'接口响应 {result["query_ms"]:.1f} ms · 服务启动与工具发现 {result["startup_ms"]:.1f} ms · 总计 {result["total_ms"]:.1f} ms'
            self._tool_timing.setText(timing + '（单次实际测量，响应含 MCP 通信）')
            self._metrics['latency'].setText(f'{result["query_ms"]:.1f} ms')
            self._metrics['latency'].setToolTip(name + ' 接口执行时间，含 MCP 通信，不含服务启动')
            self._status.setText(name + ' 验证完成。' + timing)
            if name == 'index_rebuild':
                self._load()
        self._job(lambda: run_server(entry, project, tool_name=name, arguments=arguments), done, '正在执行 MCP 接口：' + name + '…', synchronize=False)

    def _search(self):
        store, query, kind = self._store(), self._query.text().strip(), self._node_type.currentData() or ''
        def done(result):
            self._selected = None
            self._nodes = {node['id']: node for node in result['nodes']}
            self._search_nodes = dict(self._nodes)
            self._last_trace = None
            self._edges = []
            self._relations.setRowCount(0)
            self._fill_symbols(result['nodes'])
            self._graph.set_graph_data({}, [])
            self._selection_title.setText(tr('选择符号，查看关系与源码'))
            self._selection_meta.clear()
            self._deepen_button.hide()
            self._source_view.clear()
            self._evidence.clear()
            total = sum(self._stats['nodes'].values()) if self._stats else '未加载统计'
            self._status.setText(f'索引节点总数 {total} · 搜索显示 {len(result["nodes"])} 条'
                                 + ('（结果已截断，请缩小搜索范围）' if result['truncated'] else '')
                                 + '；选择符号后查看关系。')
        self._job(lambda: store.search(query, kind), done, '正在搜索索引…')

    def _show_tool_results(self, value):
        from .codegraph_documents import result_markdown
        title = TOOL_LABELS.get(self._tool.currentData(), ('接口结果', ''))[0]
        self._tool_summary.set_document(result_markdown(title, value), raw=json.dumps(value, ensure_ascii=False, indent=2, default=str), base=self.project)
        rows = []
        def collect(item, path=''):
            if len(rows) >= 500:
                return
            if isinstance(item, list):
                for entry in item:
                    if len(rows) >= 500:
                        break
                    if isinstance(entry, dict):
                        rows.append((path, entry))
                    else:
                        rows.append((path, {'value': entry}))
            elif isinstance(item, dict):
                scalar = {key: val for key, val in item.items() if not isinstance(val, (dict, list))}
                if scalar:
                    source = item.get('source')
                    if item.get('qualified_name') and isinstance(source, dict):
                        scalar.update(file_path=source.get('file'), start_line=source.get('start_line'),
                                      end_line=source.get('end_line'))
                    rows.append((path, scalar))
                groups = item.get('groups')
                if isinstance(groups, list):
                    for group in groups:
                        if not isinstance(group, dict):
                            continue
                        for relation in group.get('relations', []):
                            if len(rows) >= 500:
                                break
                            if isinstance(relation, dict):
                                rows.append(((path + ' / ' if path else '') + str(group.get('file') or '未知文件'),
                                             dict(relation, file_path=group.get('file'))))
                for key, entry in item.items():
                    if key != 'groups' and isinstance(entry, (dict, list)):
                        collect(entry, (path + ' / ' if path else '') + key)
            else:
                rows.append((path, {'value': item}))
        collect(value)
        self._tool_display_rows = [row for _, row in rows]
        columns = list(dict.fromkeys(key for _, row in rows for key in row))
        # Keep long metadata in the protocol inspector; concise fields lead.
        priority = ['name', 'qualified_name', 'type', 'edge_type', 'hop', 'count', 'file_path']
        columns.sort(key=lambda key: priority.index(key) if key in priority else len(priority))
        columns = columns[:12]
        labels = dict(name='名称', qualified_name='限定名', type='类型', edge_type='关系', hop='跳数',
                      count='数量', file_path='源码', extractor='提取器', value='值')
        self._tool_results_table.clear()
        self._tool_results_table.setColumnCount(len(columns) + 1)
        self._tool_results_table.setHorizontalHeaderLabels(['分组'] + [labels.get(key, key) for key in columns])
        self._tool_results_table.setRowCount(len(rows))
        for index, (path, row) in enumerate(rows):
            for column, entry in enumerate([path] + [row.get(key, '') for key in columns]):
                text = json.dumps(entry, ensure_ascii=False) if isinstance(entry, (dict, list)) else str(entry)
                cell = QTableWidgetItem(text[:500])
                cell.setToolTip(text)
                self._tool_results_table.setItem(index, column, cell)
        self._tool_results_table.resizeColumnsToContents()
        for column in range(len(columns) + 1):
            self._tool_results_table.setColumnWidth(column, min(260, self._tool_results_table.columnWidth(column)))

    def _open_tool_node(self, row, *_args):
        if not 0 <= row < len(self._tool_display_rows):
            return
        item = self._tool_display_rows[row]
        if item.get('id') is None or not item.get('qualified_name') or not item.get('type'):
            self._status.setText(tr('这条结果没有符号 ID，可在协议记录中核对完整数据。'))
            return
        node = node_data(item)
        self._nodes[node['id']] = node
        self._navigation.setCurrentRow(1)
        self._inspect_node(node['id'])

    def _fill_symbols(self, nodes):
        self._symbols.blockSignals(True)
        self._symbols.setRowCount(len(nodes))
        for row, node in enumerate(nodes):
            title = node['name'] or node['qualified_name']
            if node['type'] == 'Method' and '::' in node['qualified_name']:
                scope = node['qualified_name'].rsplit('::', 1)[0].rsplit('::', 1)[-1]
                if scope:
                    title = scope.rsplit('\\', 1)[-1] + '.' + title
            values = [title, node['type'],
                      str(node.get('file') or '') + (':' + str(node['line']) if node.get('line') is not None else ''),
                      str(node.get('extractor') or '未提供')]
            for col, value in enumerate(values):
                item = QTableWidgetItem(value)
                item.setData(Qt.ItemDataRole.UserRole, node['id'])
                item.setToolTip(node['qualified_name'] if col == 0 else value)
                self._symbols.setItem(row, col, item)
        self._symbols.resizeColumnsToContents()
        for column, maximum in enumerate((240, 90, 180, 160)):
            self._symbols.setColumnWidth(column, min(maximum, self._symbols.columnWidth(column)))
        self._symbols.setCurrentCell(-1, -1)
        self._symbols.blockSignals(False)

    def _symbol_changed(self, row, *_args):
        item = self._symbols.item(row, 0)
        if item:
            self._inspect_node(item.data(Qt.ItemDataRole.UserRole))

    def _inspect_node(self, node_id):
        node = self._nodes.get(node_id)
        if not node:
            return
        self._selected = node_id
        self._deepen_button.setVisible(bool(node['raw'].get('black_box')))
        self._selection_title.setText(node['name'] or node['qualified_name'])
        file = str(node.get('file') or '未提供源码位置')
        try:
            file = str(Path(file).resolve().relative_to(Path(self.project).resolve()))
        except ValueError:
            pass
        self._selection_meta.setText(('黑盒 · 公开接口分析 / 内部调用未展开' if node['raw'].get('black_box') else node['type']) + '\n' + file
                                     + (':' + str(node['line']) if node.get('line') else '')
                                     + '\n提取器：' + str(node.get('extractor') or '未提供'))
        self._selection_meta.setToolTip(node['qualified_name'])
        self._evidence.setPlainText(json.dumps(node['raw'], ensure_ascii=False, indent=2, default=str))
        self._source_view.setPlainText('正在读取源码位置…')
        self._tool_changed()
        self._detail_generation += 1
        detail_generation = self._detail_generation
        project = self.project
        generation = self._generation
        def done(evidence):
            if (self._selected == node_id and generation == self._generation
                    and detail_generation == self._detail_generation):
                self._source_view.show_evidence(evidence, base=project)
        self._source_worker = run_cpu(lambda: source_evidence(project, node), done,
                                      lambda error: done(dict(status=str(error), source='')))
        signature = (node_id, self._direction.currentData(), self._edge_type.currentData() or '', self._depth.value())
        if self._auto_expand.isChecked() and not self._busy and self._last_trace != signature:
            self._trace()

    def _trace(self):
        if self._busy:
            return
        if self._selected is None:
            self._status.setText(tr('请先选择一个符号。'))
            return
        store, selected = self._store(), self._selected
        direction, kind, depth = self._direction.currentData(), self._edge_type.currentData() or '', self._depth.value()
        self._last_trace = (selected, direction, kind, depth)
        def done(result):
            self._nodes, self._edges = {**self._search_nodes, **result['nodes']}, result['edges']
            graph_nodes = {key: dict(label=node['name'] or node['qualified_name'], kind=node['type'].lower(), meta=node)
                           for key, node in result['nodes'].items()}
            self._graph.set_graph_data(graph_nodes, self._edges)
            self._relations.setRowCount(len(self._edges))
            for row, edge in enumerate(self._edges):
                values = [self._nodes[edge['src']]['qualified_name'], edge['kind'],
                          self._nodes[edge['dst']]['qualified_name'], str(edge.get('extractor') or '未提供')]
                for col, value in enumerate(values):
                    self._relations.setItem(row, col, QTableWidgetItem(value))
            self._relations.resizeColumnsToContents()
            for column, maximum in enumerate((350, 150, 350, 220)):
                self._relations.setColumnWidth(column, min(maximum, self._relations.columnWidth(column)))
            self._status.setText(f'深度 {depth} · 显示 {len(result["nodes"])} 个节点 / {len(self._edges)} 条关系'
                                 + ('（已达到显示上限，不代表完整关系）' if result['truncated'] else '')
                                 + '。点击节点或关系核对原始记录与源码。')
        self._job(lambda: store.neighborhood(selected, direction, kind, depth), done, '正在后台追踪符号关系…')

    def _relation_changed(self, row, *_args):
        if 0 <= row < len(self._edges):
            self._detail_generation += 1
            edge = self._edges[row]
            text = (json.dumps(edge['raw'], ensure_ascii=False, indent=2, default=str)
                    + '\n\n来源：' + self._nodes[edge['src']]['qualified_name']
                    + '\n目标：' + self._nodes[edge['dst']]['qualified_name'])
            self._evidence.setPlainText(text)
            self._selection_title.setText(edge['kind'])
            self._deepen_button.hide()
            self._selection_meta.setText(self._nodes[edge['src']]['name'] + ' → ' + self._nodes[edge['dst']]['name']
                                         + '\n提取器：' + str(edge.get('extractor') or '未提供'))
            raw = edge['raw']
            self._source_view.setPlainText('该关系未记录具体源码位置；可选中端点符号核对定义。')
            if raw.get('file') and raw.get('line'):
                detail_generation, generation, project = self._detail_generation, self._generation, self.project
                def done(evidence):
                    if detail_generation == self._detail_generation and generation == self._generation:
                        self._source_view.show_evidence(evidence, base=project)
                self._source_worker = run_cpu(lambda: source_evidence(project, raw), done,
                                              lambda error: done(dict(status=str(error), source='')))

    def _validate(self):
        def done(result):
            self._evidence.setPlainText(json.dumps(result, ensure_ascii=False, indent=2))
            self._status.setText(('索引一致性通过。' if result['ok'] else '索引一致性检查发现问题。') + result['note'])
        self._job(self._store().validate, done, '正在后台验证数据库及关系端点…')
