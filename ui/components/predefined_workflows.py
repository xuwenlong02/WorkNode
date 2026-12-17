"""Compact workflow library; all changes stay in the AI configuration draft."""
from ui.i18n import tr
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QKeySequence, QShortcut
from ui.widgets.buttons import set_primary
from ui.widgets.qt import (
    QApplication, QButtonGroup, QFrame, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMenu, QPlainTextEdit, QPushButton, QSizePolicy, QSplitter, QStackedWidget,
    QToolButton, QVBoxLayout, QWidget,
)
from core.md_plugins import loop_edit
from core.md_plugins.flowchart_edit import canvas_document
from core.project.predefined_tasks import definitions, replace_definition
from core.project.workflow_source import canvas_source, identity, import_source, invocation, new_source, unique_name, validate_source
from core.project.workflow_drafts import WorkflowSourceDrafts
from ui.widgets.described_item_delegate import configure_described_list
from ui.widgets.elided_label import ElidedLabel
from ui.widgets.menu_icons import menu_icon


class PredefinedWorkflowsList(QWidget):
    changed = pyqtSignal()

    def __init__(self, source, update, parent=None, *, editor_factory=None, canvas_factory=None,
                 source_editor=None, project_name=None):
        super().__init__(parent)
        self.setObjectName('workflowLibrary')
        self._source, self._update = source, update
        self._project_name = project_name
        self._editor_factory, self._canvas_factory = editor_factory, canvas_factory
        self.preview, self._preview_source = None, None
        self._creating_preview = False
        self._drafts, self._source_raw = WorkflowSourceDrafts(), ''
        self._source_mode = False
        self._full_source_mode = False
        self._entries, self._preferred_name, self._deleted = {}, '', None
        self._parse_error = ''
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        self.source_editor = source_editor
        self._build_header(layout)
        self.views = QStackedWidget()
        layout.addWidget(self.views, 1)
        self._build_browser()
        self._build_empty()
        if source_editor is not None:
            source_editor.setObjectName('workflowSource')
            self.views.addWidget(source_editor)
        self._build_footer(layout)
        for key, callback in (('Ctrl+N', self.add), ('Ctrl+F', self.search.setFocus),
                              (QKeySequence.StandardKey.Copy, self.copy),
                              (QKeySequence.StandardKey.Paste, self.paste)):
            shortcut = QShortcut(QKeySequence(key), self)
            shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
            shortcut.activated.connect(callback)

    def _build_header(self, layout):
        heading = QHBoxLayout()
        title = QLabel(tr('预定义工作流'))
        title.setObjectName('workflowPageTitle')
        heading.addWidget(title)
        self.count_label = QLabel(tr('0 个'))
        self.count_label.setObjectName('workflowCount')
        heading.addWidget(self.count_label)
        heading.addStretch()
        self.mode_group, self.mode_buttons = QButtonGroup(self), []
        if self.source_editor is not None:
            for index, text in enumerate(('工作流', '源码')):
                button = QToolButton()
                button.setText(text)
                button.setObjectName('workflowMode')
                button.setCheckable(True)
                button.setChecked(index == 0)
                button.clicked.connect(lambda _, value=index: self.set_source_mode(value == 1))
                self.mode_group.addButton(button, index)
                self.mode_buttons.append(button)
                heading.addWidget(button)
        self.copy_button, self.paste_button = QToolButton(), QToolButton()
        for button, icon, text, title, key, action in (
            (self.copy_button, 'copy', tr('复制'), tr('复制工作流'), 'Ctrl+C', self.copy),
            (self.paste_button, 'paste', tr('粘贴'), tr('粘贴工作流'), 'Ctrl+V', self.paste),
        ):
            button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            button.setIcon(menu_icon(icon))
            button.setText(text)
            button.setToolTip(f'{title} ({key})')
            button.setAccessibleName(title)
            button.clicked.connect(action)
            heading.addWidget(button)
        self.add_button = QPushButton(tr('新建工作流'))
        self.add_button.setAutoDefault(False)
        set_primary(self.add_button)
        self.add_button.setToolTip(tr('选择单次执行或循环执行；Ctrl+N 创建单次工作流'))
        self.new_menu = QMenu(self)
        self.new_menu.setToolTipsVisible(True)
        self.new_menu.addAction(tr('单次工作流'), lambda: self.add('flowchart')).setToolTip(tr('按节点依赖执行一次'))
        self.new_menu.addAction(tr('循环工作流'), lambda: self.add('loop')).setToolTip(tr('对列表中的每一项执行同一套步骤，可设置并发数'))
        self.add_button.setMenu(self.new_menu)
        heading.addWidget(self.add_button)
        layout.addLayout(heading)

    def _build_browser(self):
        self.browser = QWidget()
        browser_layout = QVBoxLayout(self.browser)
        browser_layout.setContentsMargins(0, 0, 0, 0)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        self.splitter.setObjectName('workflowSplitter')
        self.splitter.setHandleWidth(8)
        self.splitter.setChildrenCollapsible(False)
        browser_layout.addWidget(self.splitter)
        self.sidebar = QFrame()
        self.sidebar.setObjectName('workflowSidebar')
        self.sidebar.setMinimumWidth(165)
        self.sidebar.setMaximumWidth(280)
        side = QVBoxLayout(self.sidebar)
        side.setContentsMargins(8, 10, 8, 8)
        side.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('搜索工作流'))
        self.search.setClearButtonEnabled(True)
        self.search.setAccessibleName(tr('搜索工作流'))
        self.search.textChanged.connect(self._filter)
        side.addWidget(self.search)
        self.list = QListWidget()
        self.list.setObjectName('workflowList')
        configure_described_list(self.list, description_role=Qt.ItemDataRole.UserRole + 1)
        self.list.itemActivated.connect(lambda _: self.edit())
        self.list.currentItemChanged.connect(self._selection_changed)
        side.addWidget(self.list, 1)
        self.splitter.addWidget(self.sidebar)
        card = QFrame()
        card.setObjectName('workflowPreviewCard')
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(0, 0, 0, 0)
        card_layout.setSpacing(0)
        self.selection_header = QWidget()
        self.selection_header.setObjectName('workflowSelectionHeader')
        bar = QHBoxLayout(self.selection_header)
        bar.setContentsMargins(14, 12, 12, 12)
        self.selected_title = ElidedLabel()
        self.selected_title.setObjectName('workflowSelectedTitle')
        bar.addWidget(self.selected_title, 1)
        self.edit_button = QPushButton(tr('编辑'))
        self.edit_button.setAutoDefault(False)
        self.edit_button.setIcon(menu_icon('edit'))
        self.edit_button.setToolTip(tr('编辑节点和连线，也可双击工作流打开'))
        self.edit_button.clicked.connect(self.edit)
        bar.addWidget(self.edit_button)
        self.more_button = QToolButton()
        self.more_button.setObjectName('workflowMore')
        self.more_button.setText('···')
        self.more_button.setAccessibleName(tr('更多工作流操作'))
        self.more_button.setToolTip(tr('更多操作'))
        self.more_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.more_button)
        menu.addAction(menu_icon('copy'), tr('创建副本'), self.duplicate)
        self.create_loop_action = menu.addAction(tr('基于此流程创建循环…'), self.create_loop)
        menu.addSeparator()
        menu.addAction(menu_icon('delete'), tr('删除工作流'), self.remove)
        self.more_button.setMenu(menu)
        bar.addWidget(self.more_button)
        card_layout.addWidget(self.selection_header)
        self.loop_summary = QLabel()
        self.loop_summary.setTextFormat(Qt.TextFormat.PlainText)
        self.loop_summary.setWordWrap(True)
        self.loop_summary.setContentsMargins(14, 0, 14, 8)
        self.loop_summary.hide()
        card_layout.addWidget(self.loop_summary)
        self.content_views = QStackedWidget()
        card_layout.addWidget(self.content_views, 1)
        self.preview_host = QWidget()
        self.preview_layout = QVBoxLayout(self.preview_host)
        self.preview_layout.setContentsMargins(0, 0, 0, 0)
        self.content_views.addWidget(self.preview_host)
        self.selected_source = QPlainTextEdit()
        self.selected_source.setObjectName('workflowSource')
        self.selected_source.setAccessibleName(tr('当前工作流源码'))
        self.selected_source.setPlaceholderText(tr('从左侧选择工作流查看或编辑源码'))
        self.selected_source.textChanged.connect(self._source_changed)
        self.content_views.addWidget(self.selected_source)
        self.placeholder = QLabel(tr('没有匹配的工作流'))
        self.placeholder.setObjectName('workflowPlaceholder')
        self.placeholder.setWordWrap(True)
        self.placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_layout.addWidget(self.placeholder)
        self.selection_footer = QWidget()
        self.selection_footer.setObjectName('workflowSelectionFooter')
        footer = QHBoxLayout(self.selection_footer)
        footer.setContentsMargins(14, 8, 12, 10)
        self.details = QLabel()
        self.details.setObjectName('mutedText')
        footer.addWidget(self.details, 1)
        self.apply_source_button = QPushButton(tr('应用源码'))
        self.apply_source_button.setAutoDefault(False)
        self.apply_source_button.clicked.connect(self.apply_source)
        self.apply_source_button.hide()
        footer.addWidget(self.apply_source_button)
        self.reference_button = QPushButton(tr('复制调用'))
        self.reference_button.setAutoDefault(False)
        self.reference_button.setIcon(menu_icon('link'))
        self.reference_button.setToolTip(tr('复制调用代码，粘贴到任务中使用此工作流'))
        self.reference_button.clicked.connect(self.copy_reference)
        footer.addWidget(self.reference_button)
        card_layout.addWidget(self.selection_footer)
        self.splitter.addWidget(card)
        self.splitter.setSizes([190, 650])
        self.splitter.setStretchFactor(1, 1)
        self.views.addWidget(self.browser)

    def _build_empty(self):
        self.empty = QFrame()
        self.empty.setObjectName('workflowEmpty')
        empty_layout = QVBoxLayout(self.empty)
        empty_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_icon = QLabel()
        self.empty_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_icon.setPixmap(menu_icon('workflow').pixmap(48, 48))
        empty_layout.addWidget(self.empty_icon)
        self.empty_title = QLabel(tr('创建第一个工作流'))
        self.empty_title.setObjectName('workflowEmptyTitle')
        self.empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self.empty_title)
        self.empty_description = QLabel(tr('把常用任务编排成流程，在项目中重复使用。'))
        self.empty_description.setObjectName('mutedText')
        self.empty_description.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_description.setWordWrap(True)
        empty_layout.addWidget(self.empty_description)
        row = QHBoxLayout()
        row.addStretch()
        self.empty_action = QPushButton(tr('新建工作流'))
        self.empty_action.setAutoDefault(False)
        set_primary(self.empty_action)
        self.empty_action.setMenu(self.new_menu)
        self.empty_action.clicked.connect(lambda: self.set_source_mode(True) if self._parse_error else self.add())
        row.addWidget(self.empty_action)
        row.addStretch()
        empty_layout.addLayout(row)
        self.views.addWidget(self.empty)

    def _build_footer(self, layout):
        foot = QHBoxLayout()
        self.notice = QLabel(tr('修改随 AI 配置一起保存'))
        self.notice.setObjectName('workflowNotice')
        self.notice.setTextFormat(Qt.TextFormat.PlainText)
        self.notice.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        foot.addWidget(self.notice, 1)
        self.undo_button = QPushButton(tr('撤销删除'))
        self.undo_button.setAutoDefault(False)
        self.undo_button.setIcon(menu_icon('undo'))
        self.undo_button.clicked.connect(self.undo_remove)
        self.undo_button.hide()
        foot.addWidget(self.undo_button)
        layout.addLayout(foot)

    def set_source_mode(self, enabled):
        if not enabled and not self.apply_source():
            if self.mode_buttons:
                self.mode_buttons[1].setChecked(True)
            return
        self._source_mode = bool(enabled)
        self._full_source_mode = bool(enabled and not self._entries)
        self.content_views.setCurrentIndex(1 if enabled else 0)
        if self.mode_buttons:
            self.mode_buttons[1 if enabled else 0].setChecked(True)
        self.views.setCurrentWidget(self.source_editor if self._full_source_mode and self.source_editor is not None else self.browser if self._entries else
                                    self.source_editor if enabled and self.source_editor is not None else self.empty)
        self.add_button.setVisible(bool(self._entries) or enabled)
        self._selection_changed()

    def clear_source_drafts(self):
        self._drafts.clear()
        self._source_raw = ''

    def document_source(self):
        return self._drafts.document(self._source())

    def accept_source(self, text):
        self.clear_source_drafts()
        self._update(text)
        self.refresh()

    def _source_changed(self):
        if not self._source_raw:
            return
        self._drafts.stage(self._source_raw, self.selected_source.toPlainText())
        self.apply_source_button.setVisible(self._source_mode and bool(self._drafts.values))
        self._set_notice('源码草稿随 AI 配置一起保存' if self._drafts.values else '修改随 AI 配置一起保存')
        self.changed.emit()

    def apply_source(self):
        if not self._drafts.values:
            return True
        try:
            text = self.document_source()
            name = identity(self._drafts.value(self._selected()))[1] if self._selected() else ''
            self.search.clear()
            self._publish(text, name)
            return True
        except ValueError as exc:
            self._set_notice(str(exc) + '；源码草稿已保留', error=True)
            return False

    def refresh(self):
        if self._deleted and self._source() == self._deleted[0]:
            self._deleted = None
            self.undo_button.hide()
        key = self._preferred_name or (self.list.currentItem().data(Qt.ItemDataRole.UserRole)[0] if self.list.currentItem() else '')
        self._preferred_name, self._entries, self._parse_error = '', {}, ''
        self.list.blockSignals(True)
        self.list.clear()
        try:
            for (kind, name), raw in definitions(self._source()).items():
                canvas = canvas_source(raw)
                graph = canvas_document(canvas)
                loop = loop_edit.configuration(raw) if kind == 'loop' else None
                self._entries[name] = dict(raw=raw, graph=graph, canvas=canvas, loop=loop)
                item = QListWidgetItem(name)
                description = (f"循环 · {len(loop['items'].splitlines())} 项" if loop else '单次') + f" · {len(graph['nodes'])} 个节点"
                item.setToolTip(name + '\n' + description + '\n双击编辑工作流')
                item.setData(Qt.ItemDataRole.UserRole, (name, raw))
                item.setData(Qt.ItemDataRole.UserRole + 1, description)
                self.list.addItem(item)
                if name == key:
                    self.list.setCurrentItem(item)
            self.count_label.setText(f'{len(self._entries)} 个')
            self._set_notice('修改随 AI 配置一起保存')
        except ValueError as exc:
            self._entries.clear()
            self.list.clear()
            self._parse_error = str(exc)
            self.count_label.setText(tr('格式待修正'))
            self._set_notice(str(exc), error=True)
        finally:
            self.list.blockSignals(False)
        self.empty_title.setText(tr('源码中有待修正的内容') if self._parse_error else tr('创建第一个工作流'))
        self.empty_description.setText(tr('切换源码修正后，工作流会自动出现在这里。') if self._parse_error else tr('统一管理单次与循环工作流，在任务中重复使用。'))
        self.empty_action.setText(tr('查看源码') if self._parse_error else tr('新建工作流'))
        self.empty_action.setMenu(None if self._parse_error else self.new_menu)
        self.views.setCurrentWidget(self.source_editor if self._full_source_mode and self.source_editor is not None else self.browser if self._entries else
                                    self.source_editor if self._source_mode and self.source_editor is not None else self.empty)
        self.add_button.setVisible(bool(self._entries) or self.views.currentWidget() is self.source_editor)
        self.add_button.setEnabled(not self._parse_error)
        self.paste_button.setEnabled(not self._parse_error)
        self._filter()

    def _filter(self):
        query = self.search.text().strip().casefold()
        visible = []
        self.list.blockSignals(True)
        for index in range(self.list.count()):
            item = self.list.item(index)
            item.setHidden(query not in item.text().casefold())
            if not item.isHidden():
                visible.append(item)
        if self.list.currentItem() not in visible:
            self.list.setCurrentItem(visible[0] if visible else None)
        self.list.blockSignals(False)
        self._selection_changed()

    def showEvent(self, event):
        super().showEvent(event)
        self.empty_icon.setPixmap(menu_icon('workflow').pixmap(48, 48))
        self._selection_changed()

    def _show_details(self, name, entry):
        graph, loop = entry['graph'], entry['loop']
        self.selected_title.set_full_text(name)
        description = (f"循环 · {len(loop['items'].splitlines())} 项 · 并发 {loop['concurrency']}" if loop else '单次执行')
        self.details.setText(f"{description} · {len(graph['nodes'])} 个节点 · {len(graph['edges'])} 条依赖")
        self.details.setToolTip(self.details.text())
        self.create_loop_action.setEnabled(not loop)
        self.reference_button.setText(tr('复制调用'))
        self.reference_button.setToolTip(tr('复制 loopref 引用，粘贴到任务后可独立设置元素、提示词和并发数') if loop else tr('复制调用代码，粘贴到任务中使用此工作流'))
        self.loop_summary.setVisible(bool(loop))
        if loop:
            items = '、'.join(loop['items'].splitlines())
            prompt = ' '.join(loop['prompt'].split())
            self.loop_summary.setText('处理对象：' + (items[:117] + '…' if len(items) > 120 else items)
                                      + '\n每项目标：' + (prompt[:117] + '…' if len(prompt) > 120 else prompt))

    def _selection_changed(self, *_):
        raw = self._selected()
        self.copy_button.setEnabled(bool(raw) and not self._full_source_mode)
        self.selection_header.setVisible(bool(raw))
        self.selection_footer.setVisible(bool(raw))
        self.apply_source_button.setVisible(self._source_mode and bool(self._drafts.values))
        if not raw:
            self.loop_summary.hide()
            self._source_raw = ''
            self.selected_source.blockSignals(True)
            self.selected_source.clear()
            self.selected_source.blockSignals(False)
            self.selected_source.setReadOnly(True)
            if self.preview:
                self.preview.hide()
            self.placeholder.show()
            self._preview_source = None
            return
        name = self.list.currentItem().data(Qt.ItemDataRole.UserRole)[0]
        entry = self._entries[name]
        self._show_details(name, entry)
        self._source_raw = raw
        self.selected_source.setReadOnly(False)
        value = self._drafts.value(raw).replace('\r\n', '\n')
        if self.selected_source.toPlainText() != value:
            self.selected_source.blockSignals(True)
            self.selected_source.setPlainText(value)
            self.selected_source.blockSignals(False)
        if self._source_mode or not self.isVisible() or self.views.currentWidget() is not self.browser:
            return
        if self.preview is None:
            if self._creating_preview:
                return
            factory = self._canvas_factory
            if factory is None:
                from .flowchart_editor import FlowchartCanvas
                factory = FlowchartCanvas
            self._creating_preview = True
            try:
                self.preview = factory(self.preview_host)
                self.preview.editor_context = 'catalogue'
                self.preview.error.connect(lambda message: self._set_notice(message, error=True))
                self.preview_layout.addWidget(self.preview)
            finally:
                self._creating_preview = False
            # WebEngine may process selection events while its native view starts.
            self._selection_changed()
            return
        self.placeholder.hide()
        self.preview.show()
        if raw != self._preview_source:
            self._preview_source = raw
            self.preview.set_source(entry['canvas'], readonly=True)

    def _set_notice(self, message, *, error=False):
        self.notice.setText(message)
        self.notice.setToolTip(message)
        self.notice.setProperty('error', error)
        self.notice.style().unpolish(self.notice)
        self.notice.style().polish(self.notice)

    def shutdown(self):
        if self.preview is not None and hasattr(self.preview, 'shutdown'):
            self.preview.shutdown()

    def _selected(self):
        item = self.list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole)[1] if item and not item.isHidden() else ''

    def _publish(self, text, name=''):
        self._preferred_name = name
        self.clear_source_drafts()
        self._update(text)
        self.refresh()

    def _names(self, text):
        names = {name for _, name in definitions(text)}
        if self._project_name:
            names.add(self._project_name())
        return names

    def _open(self, raw='', *, kind='flowchart', execution=''):
        if raw:
            kind, _ = identity(raw)
        factory = self._editor_factory
        if factory is None:
            if kind == 'loop':
                from .loop_editor import LoopEditorDialog
                factory = LoopEditorDialog
            else:
                from .flowchart_editor import FlowchartEditorDialog
                factory = FlowchartEditorDialog
        before = self._source()
        def save(updated):
            if self._source() != before:
                raise ValueError('配置已在编辑期间变化，请保留草稿并重新打开流程')
            self.search.clear()
            self._publish(replace_definition(before, raw, updated), identity(updated)[1])
        kwargs = dict(raw=raw, save_callback=save, noun='循环工作流' if kind == 'loop' else '工作流')
        if not raw:
            base = identity(execution)[1] + '循环' if execution else '新循环工作流' if kind == 'loop' else '新工作流'
            kwargs['initial_source'] = new_source(kind, unique_name(base, self._names(before)), execution=execution)
        dialog = factory(self, **kwargs)
        dialog.exec()

    def add(self, kind='flowchart'):
        if not self._parse_error and self.apply_source():
            self._open(kind=kind)

    def create_loop(self):
        if self.apply_source() and (raw := self._selected()) and identity(raw)[0] == 'flowchart':
            self._open(kind='loop', execution=raw)

    def edit(self):
        if self.apply_source() and (raw := self._selected()):
            self._open(raw)

    def copy(self):
        if not self.copy_button.isEnabled() or not (raw := self._selected()):
            return
        raw = self._drafts.value(raw)
        try:
            validate_source(raw)
        except ValueError as exc:
            self._set_notice(str(exc), error=True)
            return
        QApplication.clipboard().setText(raw)
        self._set_notice(tr('已复制完整工作流，可粘贴到其他项目'))

    def paste(self):
        if not self._parse_error:
            self._insert_workflow(QApplication.clipboard().text().strip())

    def duplicate(self):
        if raw := self._selected():
            self._insert_workflow(self._drafts.value(raw))

    def _insert_workflow(self, raw):
        try:
            before = self.document_source()
            names = self._names(before)
        except ValueError as exc:
            self._set_notice(str(exc), error=True)
            return
        try:
            name, imported = import_source(raw, names)
            updated = replace_definition(before, '', imported)
        except ValueError:
            self._set_notice(tr('请复制一个完整的单次或循环工作流，不能使用调用代码'), error=True)
            return
        self.search.clear()
        self._full_source_mode = False
        self._publish(updated, name)
        self._set_notice(tr('已添加「{name}」，点击「应用更改」保存').format(name=name))

    def copy_reference(self):
        if self.apply_source() and (raw := self._selected()):
            QApplication.clipboard().setText(invocation(raw))
            self._set_notice('循环引用已复制，粘贴到任务即可使用；插件设置可调整本次参数' if identity(raw)[0] == 'loop' else '调用已复制，粘贴到任务中即可使用')

    def remove(self):
        if self.apply_source() and (raw := self._selected()):
            before = self._source()
            after = replace_definition(before, raw, '')
            self._deleted = (before, after, raw)
            self._publish(after)
            self.undo_button.show()
            self._set_notice('已删除工作流')

    def undo_remove(self):
        if not self._deleted or not self.apply_source():
            return
        before, after, raw = self._deleted
        try:
            restored = before if self._source() == after else replace_definition(self._source(), '', raw)
            self.search.clear()
            self._publish(restored, identity(raw)[1])
            self._deleted = None
            self.undo_button.hide()
            self._set_notice('已恢复工作流')
        except ValueError as exc:
            self._set_notice(str(exc), error=True)
