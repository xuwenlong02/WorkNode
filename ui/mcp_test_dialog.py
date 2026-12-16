"""Generic MCP test workbench; parameters are discovered, results render Markdown."""
from ui.i18n import tr
from copy import deepcopy
import json
import html
from pathlib import Path
from PyQt6.QtCore import QObject,Qt,QTimer,pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QApplication,QDialog,QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
    QSplitter,QTreeWidget,QTreeWidgetItem,QLineEdit,QSpinBox,QFileDialog,
    QMessageBox,QPlainTextEdit,QTabWidget,QTextBrowser)

from core.mcp_testing.catalog import configured_targets
from core.mcp_testing.runner import TestSession
from core.mcp_testing.schema import suggested_arguments
from core.mcp_testing.store import identity,load_cases,save_cases
from core.mcp_testing.report import markdown_report
from core.mcp_testing.guidance import usage_html
from ui.components.mcp_parameter_form import ParameterEditor,json_object
from ui.components.mcp_test_cases import TestCasesPanel


def _preview():
    from ui.widgets.markdown_preview import MarkdownPreview
    return MarkdownPreview()


class _Events(QObject):
    arrived = pyqtSignal(object)


class McpTestDialog(QDialog):
    def __init__(self,project,config,parent=None,preview_factory=None,session_factory=TestSession,selected='',
                 ai_config=None,ai_provider='claude',generator_factory=None):
        super().__init__(parent)
        self.project = str(project)
        self._ai_config = deepcopy(ai_config if ai_config is not None else config)
        self._ai_provider = ai_provider
        self._generator_factory = generator_factory
        self._case_results = {}
        if selected:
            config = deepcopy(config)
            config.mcp_servers = [entry for entry in config.mcp_servers if entry.get('name') == selected]
        self.targets = configured_targets(self.project,config)
        if selected:
            self.targets = [target for target in self.targets if target.name == selected]
        if len(self.targets) != 1:
            raise ValueError('请从对应 MCP 后面的“MCP测试”按钮进入，单个窗口只测试一个 MCP')
        self.session_factory = session_factory
        self.session = None
        self.operations = []
        self.records = []
        self.connection = None
        self._generation = 0
        self._busy = False
        self._connected = False
        self._disconnecting = False
        self._closing = False
        self._loading = False
        self._selected = None
        self._selected_server = ''
        self._interaction = None
        self._interactions = []
        self._interaction_windows = []
        self._events = _Events(self)
        self._events.arrived.connect(self._event)
        self.setWindowTitle('MCP测试 · ' + self.targets[0].name)
        available = self.screen().availableGeometry()
        self.resize(min(1400,max(900,available.width()-60)),min(860,max(500,available.height()-80)))
        root = QVBoxLayout(self)
        top = QHBoxLayout()
        top.addWidget(QLabel(tr('MCP 服务')))
        self.servers = ChoiceBox()
        for target in self.targets:
            self.servers.addItem(target.name+(' · 内建' if target.builtin else ' · '+target.config['type']),target)
        self.servers.currentIndexChanged.connect(self._server_changed)
        self._server_index = self.servers.currentIndex()
        # Keep the existing selection model internally; the visible target is fixed.
        self.servers.hide()
        self.server_name = QLabel(self.targets[0].name)
        self.server_name.setTextFormat(Qt.TextFormat.PlainText)
        top.addWidget(self.server_name,1)
        self.connect_button = QPushButton(tr('连接并发现接口'))
        self.connect_button.clicked.connect(self.toggle_connection)
        top.addWidget(self.connect_button)
        self.refresh_button = QPushButton(tr('重新发现'))
        self.refresh_button.clicked.connect(self.refresh)
        top.addWidget(self.refresh_button)
        root.addLayout(top)
        self.status = QLabel(tr('从当前 AI 配置读取服务，无需先保存。发现接口不会自动调用业务工具。'))
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        root.addWidget(self.status)
        storage_hint = QLabel(tr('保存用例会在当前项目 .worknode/mcp-tests/cases.json 保留参数原值；报告隐藏凭证。AI 生成仅创建草稿，接口测试由你点击执行。'))
        storage_hint.setWordWrap(True)
        root.addWidget(storage_hint)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0,0,0,0)
        self.filter = QLineEdit()
        self.filter.setPlaceholderText(tr('筛选接口名称或类型'))
        self.filter.textChanged.connect(self._filter)
        left_layout.addWidget(self.filter)
        self.interfaces = QTreeWidget()
        self.interfaces.setHeaderLabels([tr('接口'),tr('类型')])
        self.interfaces.setRootIsDecorated(False)
        self.interfaces.currentItemChanged.connect(self._select)
        self.interfaces.itemChanged.connect(self._check_changed)
        left_layout.addWidget(self.interfaces,1)
        selection = QHBoxLayout()
        for text,checked in [('全选',True),('全不选',False)]:
            button = QPushButton(text)
            button.clicked.connect(lambda _,checked=checked:self.check_all(checked))
            selection.addWidget(button)
        left_layout.addLayout(selection)
        splitter.addWidget(left)
        middle = QWidget()
        middle_layout = QVBoxLayout(middle)
        middle_layout.setContentsMargins(0,0,0,0)
        self.description = QLabel(tr('选择接口查看参数。* 为必填；勾选参数左侧复选框后才会发送该字段。'))
        self.description.setWordWrap(True)
        self.description.setMaximumHeight(110)
        self.description.setTextFormat(Qt.TextFormat.PlainText)
        middle_layout.addWidget(self.description)
        self.editor = ParameterEditor()
        self.case_tabs = QTabWidget()
        self.case_tabs.addTab(self.editor,tr('手动测试'))
        self.generated_cases = TestCasesPanel()
        self.generated_cases.run_requested.connect(self.run_generated)
        self.generated_cases.run_all_requested.connect(lambda:self.run_generated())
        self.case_tabs.addTab(self.generated_cases,tr('AI 测试用例'))
        generation_row = QHBoxLayout()
        self.generation_scope = ChoiceBox()
        self.generation_scope.addItem(tr('当前接口'),'current')
        self.generation_scope.addItem(tr('勾选接口'),'checked')
        generation_row.addWidget(self.generation_scope)
        self.generate_button = QPushButton(tr('AI生成测试'))
        self.generate_button.setObjectName('generateMcpTests')
        self.generate_button.clicked.connect(self.generate_tests)
        generation_row.addWidget(self.generate_button)
        generation_row.addStretch()
        middle_layout.addLayout(generation_row)
        middle_layout.addWidget(self.case_tabs,1)
        self.interaction_button = QPushButton(tr('服务交互（0）'))
        self.interaction_button.clicked.connect(self.show_interaction)
        self.interaction_button.setToolTip(tr('处理 MCP elicitation 或内建交互回调；不会登记真实待确认卡片'))
        middle_layout.addWidget(self.interaction_button)
        splitter.addWidget(middle)
        self.result_tabs = QTabWidget()
        self.usage = QTextBrowser()
        self.usage.setAccessibleName(tr('MCP 使用说明'))
        self.usage.setOpenLinks(False)
        self.usage.setOpenExternalLinks(False)
        self.result_tabs.addTab(self.usage,tr('使用说明'))
        self.preview = (preview_factory or _preview)()
        from ui.document_links import bind_preview_links
        bind_preview_links(self.preview, self.result_tabs)
        if hasattr(self.preview, 'set_project_path'):
            self.preview.set_project_path(self.project)
        self.result_tabs.addTab(self.preview,tr('测试报告'))
        splitter.addWidget(self.result_tabs)
        splitter.setStretchFactor(2,2)
        splitter.setSizes([210,650,480])
        root.addWidget(splitter,1)
        actions = QHBoxLayout()
        self.definition_button = QPushButton(tr('验证所有定义'))
        self.definition_button.clicked.connect(lambda:self.run(contract=True))
        self.current_button = QPushButton(tr('测试当前接口'))
        self.current_button.clicked.connect(lambda:self.run(current=True))
        self.batch_button = QPushButton(tr('测试勾选接口'))
        self.batch_button.clicked.connect(self.run)
        self.stop_button = QPushButton(tr('停止测试'))
        self.stop_button.clicked.connect(self.cancel)
        self.save_button = QPushButton(tr('保存用例'))
        self.save_button.clicked.connect(self.save)
        self.export_button = QPushButton(tr('导出 Markdown'))
        self.export_button.clicked.connect(self.export)
        for button in (self.definition_button,self.current_button,self.batch_button,self.stop_button,self.save_button,self.export_button):
            actions.addWidget(button)
        actions.addWidget(QLabel(tr('单项超时')))
        self.timeout = QSpinBox()
        self.timeout.setRange(1,600)
        self.timeout.setValue(30)
        self.timeout.setSuffix(' 秒')
        actions.addWidget(self.timeout)
        root.addLayout(actions)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
            button.setDefault(False)
        self.render_timer = QTimer(self)
        self.render_timer.setSingleShot(True)
        self.render_timer.setInterval(200)
        self.render_timer.timeout.connect(self.render_report)
        self.close_timer = QTimer(self)
        self.close_timer.setInterval(100)
        self.close_timer.timeout.connect(self._poll_close)
        try:
            self.cases = load_cases(self.project)
        except (OSError,ValueError) as exc:
            self.cases = {}
            self.status.setText('用例读取失败，请先修复用例文件：'+str(exc))
            self.save_button.setEnabled(False)
        self._cases_load_failed = not self.save_button.isEnabled()
        QApplication.instance().aboutToQuit.connect(self._about_to_quit)
        self._update()
        self.render_usage()
        self.render_report()

    @property
    def target(self):
        return self.servers.currentData()

    def _update(self):
        alive = bool(self.session and not self.session.done.is_set())
        self.connect_button.setText(tr('断开连接') if alive else tr('连接并发现接口'))
        self.connect_button.setEnabled(bool(self.target) and not self._closing and not self._disconnecting)
        self.servers.setEnabled(not alive and not self._closing)
        self.refresh_button.setEnabled(self._connected and not self._busy)
        for button in (self.definition_button,self.current_button,self.batch_button):
            button.setEnabled(self._connected and not self._busy and bool(self.operations))
        self.stop_button.setEnabled(self._busy and self._connected)
        self.editor.setEnabled(not self._busy and self._selected is not None)
        self.generated_cases.setEnabled(not self._busy and self._selected is not None)
        self.generated_cases.set_can_run(self._connected and not self._busy and self._selected is not None)
        self.generate_button.setEnabled(self._connected and not self._busy and self._selected is not None)
        self.generation_scope.setEnabled(self.generate_button.isEnabled())
        self.interfaces.setEnabled(not self._busy)
        self.save_button.setEnabled(not self._busy and not self._cases_load_failed)

    def toggle_connection(self):
        if self.session and not self.session.done.is_set():
            self._commit()
            self.session.stop()
            self._disconnecting = True
            self._connected = False
            self._busy = True
            self.status.setText(tr('正在断开并清理测试连接…'))
            self._update()
            return
        if not self.target or not self._commit():
            return
        self._generation += 1
        generation = self._generation
        self._connected = False
        self._disconnecting = False
        self._busy = True
        self.operations,self.records,self.connection = [],[],None
        self._selected = None
        self._loading = True
        self.interfaces.clear()
        self._loading = False
        self.status.setText(tr('正在进行 MCP 握手与接口发现，最长 60 秒…'))
        def notify(event):
            try:
                self._events.arrived.emit((generation,event))
            except RuntimeError:
                pass
        self.session = self.session_factory(self.target,notify)
        self.destroyed.connect(self.session.stop)
        self.session.start()
        self._update()
        self.render_usage()
        self.render_report()

    def _server_changed(self):
        if hasattr(self,'editor'):
            if not self._commit():
                self.servers.blockSignals(True)
                self.servers.setCurrentIndex(self._server_index)
                self.servers.blockSignals(False)
                return
            self._server_index = self.servers.currentIndex()
            self._selected = None
            self.operations,self.records,self.connection = [],[],None
            self._loading = True
            self.interfaces.clear()
            self._loading = False
            self.render_usage()
            self.render_report()

    def _event(self,item):
        generation,event = item
        if generation!=self._generation or self._closing:
            return
        kind = event['kind']
        if kind=='catalog':
            if self._disconnecting:
                return
            self._connected = True
            self._busy = False
            self.operations = event['operations']
            self.connection = event['connection']
            self._populate()
            self.render_usage()
            self.status.setText(f'已连接 {self.target.name}，发现 {len(self.operations)} 个接口。勾选并运行会真实调用接口。')
        elif kind=='result':
            self.records.append(event['record'])
            if event['record'].get('case_id'):
                self._case_results[event['record']['case_id']] = event['record']
                self.generated_cases.set_result(event['record'])
            self.status.setText(event['record']['name']+'：'+event['record']['status'])
        elif kind=='running':
            self.status.setText('正在测试：'+event['name'])
        elif kind=='idle':
            self._busy = False
        elif kind=='error':
            self._busy = False
            self.status.setText(event['message'])
            self.records.append(dict(name='连接 / 会话',kind='connection',status='失败',message=event['message']))
        elif kind=='closed':
            self._disconnecting = False
            self._connected = False
            self._busy = False
            self._interactions.clear()
            self.interaction_button.setText(tr('服务交互（0）'))
            for dialog in tuple(self._interaction_windows):
                dialog.reject()
        elif kind=='interaction':
            self._interactions.append(event)
            self.interaction_button.setText(f'服务交互（{len(self._interactions)}）')
            self.status.setText(tr('服务请求交互，请点击“服务交互”填写答复。测试窗口接收内建回调，不登记真实待确认卡片。'))
        self._update()
        self.render_timer.start()

    def _populate(self):
        # Discovery may replace definitions, but must preserve current drafts first.
        if not self._commit():
            return
        self._selected = None
        self._loading = True
        self.interfaces.clear()
        for operation in self.operations:
            key = identity(self.target.name,operation)
            self.cases.setdefault(key,dict(arguments=suggested_arguments(operation['inputSchema']),expect={},enabled=False))
            item = QTreeWidgetItem([operation['name'],operation['kind']])
            item.setData(0,Qt.ItemDataRole.UserRole,operation)
            item.setCheckState(0,Qt.CheckState.Checked if self.cases[key].get('enabled') else Qt.CheckState.Unchecked)
            item.setToolTip(0,'<qt>'+html.escape(str(operation.get('description',''))).replace('\n','<br>')+'</qt>')
            self.interfaces.addTopLevelItem(item)
        self._loading = False
        if self.interfaces.topLevelItemCount():
            self.interfaces.setCurrentItem(self.interfaces.topLevelItem(0))
        self._filter()

    def _select(self,item,previous=None):
        if self._loading:
            return
        if not self._commit():
            self._loading = True
            self.interfaces.setCurrentItem(previous)
            self._loading = False
            return
        self._selected = item.data(0,Qt.ItemDataRole.UserRole) if item else None
        if self._selected:
            self._selected_server = self.target.name
            case = self.cases[identity(self.target.name,self._selected)]
            self.editor.set_case(self._selected,case)
            self.generated_cases.set_cases(self._selected,case.get('generated',[]),self._case_results)
            self.description.setText(str(self._selected.get('description',''))[:1500] or self._selected['name'])
        self.render_usage()
        self._update()

    def _commit(self):
        if self._selected is None or self.target is None:
            return True
        try:
            key = identity(self._selected_server,self._selected)
            manual = self.editor.case()
            generated = self.generated_cases.cases()
            self.cases[key] = {**self.cases.get(key,{}),**manual,'generated':generated}
            return True
        except ValueError as exc:
            self.status.setText('参数或断言格式错误，编辑内容已保留：'+str(exc))
            return False

    def _check_changed(self,item,column):
        if not self._loading:
            self.cases[identity(self.target.name,item.data(0,Qt.ItemDataRole.UserRole))]['enabled'] = item.checkState(0)==Qt.CheckState.Checked

    def check_all(self,checked):
        for index in range(self.interfaces.topLevelItemCount()):
            item = self.interfaces.topLevelItem(index)
            if not item.isHidden():
                item.setCheckState(0,Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked)

    def _filter(self):
        word = self.filter.text().casefold()
        for index in range(self.interfaces.topLevelItemCount()):
            item = self.interfaces.topLevelItem(index)
            item.setHidden(word not in (item.text(0)+' '+item.text(1)).casefold())

    def refresh(self):
        if self._connected and not self._busy and self._commit():
            self._busy = True
            try:
                self.session.submit({'kind':'refresh'})
            except RuntimeError as exc:
                self._busy = False
                self.status.setText(str(exc))
            self._update()

    def run(self,checked=False,*,current=False,contract=False):
        if not self._connected or self._busy or not self._commit():
            return
        selected = [self._selected] if current and self._selected else [operation for operation in self.operations
            if contract or self.cases[identity(self.target.name,operation)].get('enabled')]
        if not selected:
            self.status.setText(tr('请先勾选要测试的接口，或选择“测试当前接口”。'))
            return
        cases = [(operation,deepcopy(self.cases[identity(self.target.name,operation)])) for operation in selected]
        self._submit_cases(cases,contract)

    def _submit_cases(self,cases,contract=False):
        self.records = []
        self._busy = True
        try:
            self.session.submit(dict(kind='run',cases=cases,contract=contract,timeout=self.timeout.value()))
        except RuntimeError as exc:
            self._busy = False
            self.status.setText(str(exc))
        self._update()
        self.result_tabs.setCurrentWidget(self.preview)
        self.render_report()

    def run_generated(self,case_id=''):
        if not self._connected or self._busy or not self._selected or not self._commit():
            return
        drafts = self.cases[identity(self.target.name,self._selected)].get('generated',[])
        cases = [(self._selected,deepcopy(case)) for case in drafts if not case_id or case['id']==case_id]
        if cases:
            for _,case in cases:
                self.generated_cases.set_result(dict(case_id=case['id'],status='等待执行',message=''))
            self._submit_cases(cases)

    def generate_tests(self):
        if not self._connected or self._busy or not self._commit():
            return
        operations = [self._selected] if self.generation_scope.currentData()=='current' and self._selected else [
            operation for operation in self.operations if self.cases[identity(self.target.name,operation)].get('enabled')]
        if not operations:
            self.status.setText(tr('请先勾选需要生成测试的接口。'))
            return
        if self._generator_factory is None:
            from ui.components.mcp_test_generator import McpTestGenerator
            factory = McpTestGenerator
        else:
            factory = self._generator_factory
        dialog = factory(self.project,self._ai_config,self.target,operations,self.connection,self,provider=self._ai_provider)
        try:
            if dialog.exec()!=QDialog.DialogCode.Accepted or self._closing:
                return
            generated = deepcopy(dialog.generated)
            # Check the whole result before changing any existing draft.
            grouped = {}
            for operation in operations:
                key = identity(self.target.name,operation)
                new = [case for case in generated if case['kind']==operation['kind'] and case['operation']==operation['name']]
                if len(self.cases[key].get('generated',[]))+len(new)>60:
                    self.status.setText(tr('该接口已有较多用例，请先删除不需要的用例（每个接口最多 60 条）。'))
                    return
                grouped[key] = new
            for key,new in grouped.items():
                self.cases[key].setdefault('generated',[]).extend(new)
            # Show the first generated operation even when it was in the checked scope.
            first = generated[0] if generated else None
            for index in range(self.interfaces.topLevelItemCount()):
                item = self.interfaces.topLevelItem(index)
                operation = item.data(0,Qt.ItemDataRole.UserRole)
                if first and (operation['kind'],operation['name'])==(first['kind'],first['operation']):
                    self._loading = True
                    self.interfaces.setCurrentItem(item)
                    self._loading = False
                    self._selected = operation
                    self._selected_server = self.target.name
                    case = self.cases[identity(self.target.name,operation)]
                    self.editor.set_case(operation,case)
                    self.generated_cases.set_cases(operation,case['generated'],self._case_results)
                    self.description.setText(str(operation.get('description',''))[:1500] or operation['name'])
                    break
            self.case_tabs.setCurrentWidget(self.generated_cases)
            self.render_usage()
            self._update()
            self.status.setText(f'已生成 {len(generated)} 条测试用例；补齐实际参数后点击“接口测试”。点击“保存用例”可保留。')
        finally:
            dialog.deleteLater()

    def cancel(self):
        if self.session:
            self.session.cancel()
            self.status.setText(tr('正在取消请求并标记剩余用例…'))

    def render_report(self):
        self.markdown = markdown_report(self.target.name if self.target else '未配置',self.operations,self.records,self.connection)
        self.preview.set_markdown(self.markdown)

    def render_usage(self):
        self.usage.setHtml(usage_html(self.target,self._selected,self.connection))

    def save(self):
        if not self._commit() or self._cases_load_failed:
            return
        try:
            path = save_cases(self.project,self.cases)
            self.status.setText('用例已保存：'+str(path)+'。参数按原值保存，仅报告自动隐藏凭证。')
        except (OSError,ValueError) as exc:
            self.status.setText('保存失败：'+str(exc))

    def export(self):
        self.render_report()
        path,_ = QFileDialog.getSaveFileName(self,tr('导出 MCP 测试报告'),str(Path(self.project)/'mcp-test-report.md'),'Markdown (*.md)')
        if path:
            try:
                Path(path).write_text(self.markdown,encoding='utf-8')
                self.status.setText('报告已导出：'+path)
            except OSError as exc:
                self.status.setText('导出失败：'+str(exc))

    def show_interaction(self):
        if not self._interactions:
            self.status.setText(tr('暂无服务交互请求。'))
            return
        event = self._interactions.pop(0)
        self.interaction_button.setText(f'服务交互（{len(self._interactions)}）')
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('MCP 服务交互'))
        dialog.resize(640,520)
        layout = QVBoxLayout(dialog)
        payload = QPlainTextEdit(json.dumps(event['payload'],ensure_ascii=False,indent=2))
        payload.setReadOnly(True)
        layout.addWidget(payload)
        if not event.get('blocking',True):
            layout.addWidget(QLabel(tr('已收到非阻塞通知；本测试窗口不登记真实待确认卡片。')))
            close = QPushButton(tr('已查看'))
            close.clicked.connect(dialog.accept)
            layout.addWidget(close)
            dialog.show()
            self._interaction_windows.append(dialog)
            dialog.finished.connect(lambda _:self._interaction_windows.remove(dialog) if dialog in self._interaction_windows else None)
            return
        answer = QPlainTextEdit('{"action":"accept","content":{}}' if 'requestedSchema' in event['payload'] else '{"answer":""}')
        layout.addWidget(answer)
        submit = QPushButton(tr('提交 JSON 答复'))
        layout.addWidget(submit)
        def send():
            try:
                value = json_object(answer.toPlainText())
                event['reply'](value)
                dialog.accept()
            except (ValueError,RuntimeError) as exc:
                QMessageBox.warning(dialog,tr('答复格式错误'),str(exc))
        submit.clicked.connect(send)
        def finished(result):
            if dialog in self._interaction_windows:
                self._interaction_windows.remove(dialog)
            if result==QDialog.DialogCode.Rejected:
                event['reply']({'action':'decline'} if 'requestedSchema' in event['payload'] else {'cancelled':True})
        dialog.finished.connect(finished)
        self._interaction_windows.append(dialog)
        dialog.show()

    def closeEvent(self,event):
        if self.session and not self.session.done.is_set():
            event.ignore()
        else:
            event.accept()
        self.done(QDialog.DialogCode.Rejected)

    def done(self,result):
        if self.session and not self.session.done.is_set():
            self._close_result = result
            self._closing = True
            self.session.stop()
            self.status.setText(tr('正在清理 MCP 测试会话…'))
            self._update()
            self.close_timer.start()
            return
        self.render_timer.stop()
        self.close_timer.stop()
        for dialog in tuple(self._interaction_windows):
            dialog.reject()
        super().done(result)

    def _poll_close(self):
        if not self.session or self.session.done.is_set():
            self.close_timer.stop()
            self.done(getattr(self,'_close_result',QDialog.DialogCode.Rejected))

    def reject(self):
        # Escape follows the same owned-session cleanup as the window close button.
        self.done(QDialog.DialogCode.Rejected)

    def _about_to_quit(self):
        self.render_timer.stop()
        self.close_timer.stop()
        if self.session:
            self.session.stop()
            self.session.done.wait(5)
