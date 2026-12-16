"""Paste, discover, review and add MCP connections; no server is started here."""
from ui.i18n import tr
from copy import deepcopy
from collections import Counter

from PyQt6.QtCore import Qt
from ui.widgets.buttons import set_primary
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QApplication, QDialog, QDialogButtonBox, QFileDialog,
    QFormLayout, QGroupBox, QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
    QPlainTextEdit, QPushButton, QScrollArea, QSplitter, QToolButton, QVBoxLayout, QWidget)

from core.mcp_setup.sources import merge_entries, parse_setup_input, validated_entries
from .mcp_install_hint import McpInstallHint
from .mcp_value_editor import McpValueEditor


def plain_label(text=''):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    return label


class McpSetupDialog(QDialog):
    def __init__(self, parent=None, *, existing=(), entry=None, resolver=None, npm_resolver=None):
        super().__init__(parent)
        self.setWindowTitle(tr('编辑 MCP') if entry else tr('添加 MCP'))
        self.resize(820,760)
        self.setMinimumSize(650,540)
        self.existing, self.entries = deepcopy(list(existing)), []
        self._editing = entry is not None
        self._resolver, self._worker = resolver, None
        self._npm_resolver = npm_resolver
        self._generation, self._closed, self._selected = 0, False, -1
        self._candidates = []
        self.finished.connect(self._finished)
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        self.input_group = QGroupBox(tr('粘贴 MCP 地址、命令、JSON 或 GitHub 项目地址'))
        source_layout = QVBoxLayout(self.input_group)
        self.source = QPlainTextEdit()
        self.source.setObjectName('mcpSetupSource')
        self.source.setPlaceholderText(tr('https://example.com/mcp\nnpx -y 包名 或 npm install -g 包名\n{"mcpServers": { ... }}\nhttps://github.com/owner/repository'))
        self.source.setMinimumHeight(80)
        self.source.setMaximumHeight(120)
        self.source.textChanged.connect(self._source_changed)
        source_layout.addWidget(self.source)
        shortcuts = QHBoxLayout()
        for text,callback in (('从剪贴板粘贴',self.paste),('从文件读取',self.read_file),('手动填写',self.manual)):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(callback)
            shortcuts.addWidget(button)
        shortcuts.addStretch()
        self.inspect_button = QPushButton(tr('识别并填入'))
        set_primary(self.inspect_button)
        self.inspect_button.clicked.connect(self.inspect)
        shortcuts.addWidget(self.inspect_button)
        source_layout.addLayout(shortcuts)
        layout.addWidget(self.input_group)
        self.notice = plain_label(tr('先识别连接信息，再确认名称和参数。'))
        self.notice.setObjectName('mcpSetupNotice')
        layout.addWidget(self.notice)
        self.review = QSplitter(Qt.Orientation.Horizontal)
        self.review.setChildrenCollapsible(False)
        self.choices = QListWidget()
        self.choices.setMaximumWidth(210)
        self.choices.setMinimumWidth(140)
        self.choices.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.choices.setTextElideMode(Qt.TextElideMode.ElideRight)
        self.choices.currentRowChanged.connect(self._choose)
        self.choices.itemChanged.connect(self._update_count)
        self.review.addWidget(self.choices)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        body = QWidget()
        form = QFormLayout(body)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self.install_hint = McpInstallHint()
        form.addRow(self.install_hint)
        self.name = QLineEdit()
        self.name.setObjectName('mcpSetupName')
        self.name.setPlaceholderText(tr('服务名称，如 my-mcp'))
        self.kind = ChoiceBox()
        for label,value in (('本地启动（stdio）','stdio'),('远程 HTTP','http'),('远程 SSE','sse')):
            self.kind.addItem(label,value)
        self.target = QLineEdit()
        self.target.setObjectName('mcpSetupTarget')
        self.target_label = QLabel()
        self.args = McpValueEditor(['启动参数（每行一个参数）'])
        self.env = McpValueEditor(['环境变量名称','值'])
        self.headers = McpValueEditor(['请求头名称','值'])
        form.addRow(tr('名称'),self.name)
        form.addRow(tr('连接方式'),self.kind)
        form.addRow(self.target_label,self.target)
        form.addRow(self.args)
        self.advanced_button = QToolButton()
        self.advanced_button.setText(tr('环境变量与请求头'))
        self.advanced_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
        self.advanced_button.setArrowType(Qt.ArrowType.RightArrow)
        self.advanced_button.setCheckable(True)
        form.addRow(self.advanced_button)
        self.advanced = QWidget()
        advanced = QVBoxLayout(self.advanced)
        advanced.setContentsMargins(0,0,0,0)
        advanced.addWidget(self.env)
        advanced.addWidget(self.headers)
        form.addRow(self.advanced)
        self.advanced.hide()
        self.advanced_button.toggled.connect(self._toggle_advanced)
        self.kind.currentIndexChanged.connect(self._transport_changed)
        self.recipe_note = plain_label()
        self.recipe_note.setObjectName('mutedText')
        form.addRow(self.recipe_note)
        scroll.setWidget(body)
        self.review.addWidget(scroll)
        self.review.setStretchFactor(1,1)
        self.review.setSizes([170,610])
        layout.addWidget(self.review,1)
        self.review.hide()
        layout.addWidget(plain_label(tr('添加后随 AI 配置一起保存；服务在连接测试或 AI 调用时启动。')))
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self.add_button = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self.add_button.setText(tr('添加到配置'))
        set_primary(self.add_button)
        self.add_button.setEnabled(False)
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('取消'))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        if entry is not None:
            self.input_group.hide()
            self.set_candidates([dict(entry=entry,source='当前配置')])
            self.add_button.setText(tr('保存修改'))

    def _finished(self, _):
        self._closed = True
        self._generation += 1

    def _source_changed(self):
        self._generation += 1
        self.inspect_button.setEnabled(True)
        self.inspect_button.setText(tr('读取项目安装信息') if self.source.toPlainText().strip().startswith('https://github.com/') else tr('识别并填入'))
        self._candidates, self._selected = [], -1
        self.review.hide()
        self.add_button.setEnabled(False)
        self.notice.setText('点击“' + self.inspect_button.text() + '”读取连接信息。')

    def paste(self):
        self.source.setPlainText(QApplication.clipboard().text())

    def read_file(self):
        from pathlib import Path
        path,_ = QFileDialog.getOpenFileName(self,tr('读取 MCP 配置'),'','JSON (*.json);;所有文件 (*)')
        if path:
            try:
                if Path(path).stat().st_size > 1_000_000:
                    raise ValueError('配置文件过大，请只导入需要的 MCP 配置')
                self.source.setPlainText(Path(path).read_text(encoding='utf-8-sig'))
            except (OSError,ValueError) as exc:
                self.notice.setText(str(exc))

    def inspect(self):
        text = self.source.toPlainText().strip()
        self._generation += 1
        try:
            if text.startswith('https://github.com/'):
                from core.mcp_setup.sources import github_repository
                github_repository(text)
                from core.mcp_setup.github import resolve_github
                self._discover(text, self._resolver or resolve_github, '正在读取项目中的 MCP 安装信息…')
            else:
                from core.mcp_setup.npm import global_install, resolve_npm_install
                if global_install(text) is not None:
                    self._discover(text, self._npm_resolver or resolve_npm_install, '正在读取 npm 包声明的启动程序…')
                else:
                    entries = parse_setup_input(text)
                    self.set_candidates([dict(entry=entry,source='粘贴的连接配置') for entry in entries])
        except (ValueError,TypeError) as exc:
            self.notice.setText(str(exc))

    def _discover(self, text, resolver, message):
        from utils.async_worker import run_cpu
        generation = self._generation
        self.inspect_button.setEnabled(False)
        self.notice.setText(message)
        self._worker = run_cpu(lambda: (generation, resolver(text)), self._discovered,
                              lambda error: self._failed(generation, error))

    def _failed(self, generation, error):
        if not self._closed and generation == self._generation:
            self.inspect_button.setEnabled(True)
            self.notice.setText(str(error))

    def _discovered(self, result):
        generation, discovery = result
        if self._closed or generation != self._generation:
            return
        self.inspect_button.setEnabled(True)
        self.set_candidates(discovery['candidates'])
        self.notice.setText(discovery.get('note','') + '\n来源：' + discovery.get('url',''))

    def manual(self):
        self._generation += 1
        self.inspect_button.setEnabled(True)
        self.set_candidates([dict(entry=dict(name='my-mcp',type='http',url=''),source='手动填写')])

    def set_candidates(self, candidates):
        self._candidates = deepcopy(candidates)
        self._selected = -1
        self.choices.blockSignals(True)
        self.choices.clear()
        names = set()
        counts = Counter(candidate['entry'].get('name','新 MCP') for candidate in self._candidates)
        for candidate in self._candidates:
            entry = candidate['entry']
            name = entry.get('name','新 MCP')
            item = QListWidgetItem(name + (' · '+entry.get('command',entry.get('type','')) if counts[name]>1 else ''))
            item.setToolTip(item.text())
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked if name in names else Qt.CheckState.Checked)
            names.add(name)
            self.choices.addItem(item)
        self.choices.blockSignals(False)
        self.choices.setVisible(len(candidates)>1)
        self.review.show()
        self.notice.setText(f'已识别 {len(candidates)} 项，确认下方连接信息后添加。')
        self.choices.setCurrentRow(0)
        self._update_count()

    def _store_form(self):
        if self._selected < 0:
            return
        old = self._candidates[self._selected]['entry']
        kind = self.kind.currentData()
        # Preserve transport extras on a no-op edit; validation reports unsupported fields.
        entry = {key:deepcopy(value) for key,value in old.items()
                 if key not in ('name','type','command','url','args','env','headers')}
        entry.update(name=self.name.text().strip(),type=kind)
        entry['command' if kind=='stdio' else 'url'] = self.target.text().strip()
        if kind == 'stdio':
            arguments = [row[0] for row in self.args.rows()]
            if arguments or 'args' in old:
                entry['args'] = arguments
            env = self.env.mapping()
            if env or 'env' in old:
                entry['env'] = env
        else:
            headers = self.headers.mapping()
            if headers or 'headers' in old:
                entry['headers'] = headers
        self._candidates[self._selected]['entry'] = entry

    def _choose(self, row):
        try:
            self._store_form()
        except ValueError as exc:
            self.notice.setText(str(exc))
            self.choices.blockSignals(True)
            self.choices.setCurrentRow(self._selected)
            self.choices.blockSignals(False)
            return
        self._selected = row
        if row < 0:
            return
        candidate = self._candidates[row]
        entry = candidate['entry']
        self.name.setText(entry.get('name',''))
        self.kind.setCurrentIndex(max(0,self.kind.findData(entry.get('type','stdio'))))
        self.target.setText(entry.get('command') or entry.get('url') or '')
        self.args.set_rows([[value] for value in entry.get('args',[])])
        self.env.set_rows((entry.get('env') or {}).items())
        self.headers.set_rows((entry.get('headers') or {}).items())
        self.recipe_note.setText(' · '.join(value for value in (candidate.get('source'),candidate.get('runtime')) if value))
        self.advanced_button.setChecked(bool(entry.get('env') or entry.get('headers')))
        self._transport_changed()

    def _transport_changed(self, *_):
        local = self.kind.currentData()=='stdio'
        candidate = self._candidates[self._selected] if self._selected >= 0 else {}
        self.install_hint.set_command(candidate.get('install_command', '') if local else '')
        self.target_label.setText(tr('启动程序') if local else tr('服务器地址'))
        self.target.setPlaceholderText(tr('如 npx、uvx、python 或程序完整路径') if local else 'https://example.com/mcp')
        self.args.setVisible(local)
        self.env.setVisible(local)
        self.headers.setVisible(not local)

    def _toggle_advanced(self, opened):
        self.advanced.setVisible(opened)
        self.advanced_button.setArrowType(Qt.ArrowType.DownArrow if opened else Qt.ArrowType.RightArrow)

    def _update_count(self, *_):
        count = sum(self.choices.item(index).checkState()==Qt.CheckState.Checked for index in range(self.choices.count()))
        self.add_button.setEnabled(count>0)
        self.add_button.setText(tr('保存修改') if self._editing else (f'添加 {count} 个 MCP' if count>1 else '添加到配置'))

    def accept(self):
        try:
            self._store_form()
            entries = [candidate['entry'] for index,candidate in enumerate(self._candidates)
                       if self.choices.item(index).checkState()==Qt.CheckState.Checked]
            self.entries = validated_entries(entries)
            merge_entries(self.existing,self.entries)
        except (ValueError,TypeError) as exc:
            self.notice.setText(str(exc))
            return
        super().accept()
