"""One authoring surface for all four workbench plugin slots."""
from ui.i18n import bind, language, tr
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4
from PyQt6.QtCore import Qt, QUrl
from PyQt6.QtGui import QDesktopServices
from ui.widgets.qt import (QFileDialog, QHBoxLayout, QLabel, QMenu, QMessageBox, QPlainTextEdit,
    QPushButton, QSizePolicy, QSplitter, QTabWidget, QTextBrowser, QToolButton, QVBoxLayout, QWidget)
from ui.widgets.buttons import set_primary
from ui.widgets.elided_label import ElidedLabel
from ui.widgets.scroll_wrap import wrap_scroll
from ui.components.plugin_request_form import PluginRequestForm
from ui.components.plugin_source_editor import PluginSourceEditor
from ui.components.plugin_library import PluginLibrary
from config.runtime_paths import APP_ROOT, state_dir
from core.documents.working_copy import atomic_write
from core.md_plugins.params import format_fence_info
from core.workbench_plugins import KINDS, PluginContext
from core.workbench_plugins.authoring import authoring_prompt, parse_bundle, template, write_bundle
from ui.workbench_plugins import release_plugin


class PluginDesigner(QWidget):
    def __init__(self, main_window, runtime):
        super().__init__()
        self.main_window, self.runtime = main_window, runtime
        self.preview = None
        self._run_id = ''
        self._draft_path = None
        self._saved_source = ''
        self._has_draft = False
        self._generating = False
        self._stopping = False
        self._ai_has_run = False
        self._preview_source = ''
        self._build_ui()
        runtime.changed.connect(self.refresh)
        language.changed.connect(self._retranslate)
        self._retranslate()
        self.refresh()

    def _retranslate(self):
        for i, name in enumerate(('需求', '源码', '预览', '方案与检查', 'AI 记录')):
            self.tabs.setTabText(i, tr(name))
        for i, name in enumerate(KINDS.values()):
            self.request.kind.setItemText(i, tr(name))
        self.library_toggle.setText(tr('隐藏插件库' if self.library_toggle.isChecked() else '显示插件库'))
        self.source_page.mode.setText(tr('返回文件列表' if self.source_page.mode.isChecked() else '源码包 JSON'))
        self._update_controls()

    def _build_ui(self):
        self.setObjectName('pluginDesigner')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)
        header = QHBoxLayout()
        title = bind(QLabel(), '插件设计')
        title.setObjectName('pluginDesignerTitle')
        header.addWidget(title, 1)
        self.library_toggle = QToolButton()
        self.library_toggle.setText(tr('隐藏插件库'))
        self.library_toggle.setCheckable(True)
        self.library_toggle.setChecked(True)
        self.library_toggle.toggled.connect(self._toggle_library)
        header.addWidget(self.library_toggle)
        self.open_button = bind(QPushButton(), '打开草稿…')
        self.open_button.clicked.connect(self.open_draft)
        header.addWidget(self.open_button)
        self.new_button = bind(QPushButton(), '从模板新建')
        menu = QMenu(self.new_button)
        for kind, name in KINDS.items():
            action = bind(menu.addAction('', lambda _checked=False, key=kind: self.new_template(key)), name)
            action.setProperty('menuIconKind', dict(project_action='tool', navigation='sidebar',
                                                   ai_tool='settings', lesson='book')[kind])
        self.new_button.setMenu(menu)
        header.addWidget(self.new_button)
        layout.addLayout(header)

        self.splitter = QSplitter()
        self.splitter.setHandleWidth(12)
        self.splitter.setChildrenCollapsible(False)
        self.library = PluginLibrary()
        for signal, action in [(self.library.import_requested, self.install_folder),
                (self.library.refresh_requested, lambda: self.runtime.reload(force=True)),
                (self.library.edit_requested, self.edit_copy), (self.library.toggle_requested, self.toggle),
                (self.library.remove_requested, self.uninstall), (self.library.folder_requested, self.open_folder),
                (self.library.insert_requested, self.insert_lesson)]:
            signal.connect(action)
        self.splitter.addWidget(self.library)
        self.editor_panel = QWidget()
        right = QVBoxLayout(self.editor_panel)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(8)
        self._build_draft_header(right)
        self._build_workspace(right)
        self._build_actions(right)
        self.splitter.addWidget(self.editor_panel)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([252, 850])
        self.splitter.splitterMoved.connect(self._remember_library_width)
        self._library_width = 252
        layout.addWidget(self.splitter, 1)

    def _remember_library_width(self, *_):
        if self.library_toggle.isChecked():
            self._library_width = self.splitter.sizes()[0]

    def _toggle_library(self, visible):
        self.library.setVisible(visible)
        self.library_toggle.setText(tr('隐藏插件库') if visible else tr('显示插件库'))
        if visible:
            self.splitter.setSizes([self._library_width, max(0, self.splitter.width() - self._library_width)])

    def _build_draft_header(self, layout):
        row = QHBoxLayout()
        self.draft_title = ElidedLabel()
        self.draft_title.setObjectName('pluginDraftTitle')
        row.addWidget(self.draft_title, 1)
        self.draft_state = QLabel()
        self.draft_state.setProperty('designerRole', 'muted')
        row.addWidget(self.draft_state)
        self.save_button = bind(QPushButton(), '保存草稿')
        self.save_button.clicked.connect(self.save_draft)
        row.addWidget(self.save_button)
        help_button = bind(QPushButton(), '开发说明')
        help_button.clicked.connect(lambda: QDesktopServices.openUrl(
            QUrl.fromLocalFile(str(APP_ROOT / 'docs' / '笔记工作台与插件开发.md'))))
        row.addWidget(help_button)
        layout.addLayout(row)

    def _build_workspace(self, layout):
        self.tabs = QTabWidget()
        self.tabs.setObjectName('pluginEditorTabs')
        self.request = PluginRequestForm()
        self.request.goal.textChanged.connect(self._update_controls)
        self.request.generate_requested.connect(self.generate)
        self.request.stop_requested.connect(self.stop)
        self.request.configure_requested.connect(self.configure_ai)
        self.request_page = wrap_scroll(self.request)
        self.tabs.addTab(self.request_page, '需求')
        self.source_page = PluginSourceEditor()
        self.code = self.source_page.bundle
        self.code.textChanged.connect(self._update_controls)
        self.tabs.addTab(self.source_page, '源码')
        self._build_preview()
        self.report = QTextBrowser()
        self.report.setOpenExternalLinks(True)
        self.tabs.addTab(self.report, '方案与检查')
        self.ai_page = QWidget()
        self.ai_layout = QVBoxLayout(self.ai_page)
        self.ai_hint = bind(QLabel(), '生成草稿时，可在这里查看 AI 输出。')
        self.ai_hint.setProperty('designerRole', 'muted')
        self.ai_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.ai_layout.addWidget(self.ai_hint)
        self.ai_stop = bind(QPushButton(), '停止生成')
        self.ai_stop.setObjectName('pluginStopButton')
        self.ai_stop.clicked.connect(self.stop)
        self.ai_layout.addWidget(self.ai_stop, 0, Qt.AlignmentFlag.AlignRight)
        self.ai_output = None
        self.tabs.addTab(self.ai_page, 'AI 记录')
        self.tabs.currentChanged.connect(self._update_controls)
        layout.addWidget(self.tabs, 1)

    def _build_preview(self):
        self.preview_page = QWidget()
        self.preview_layout = QVBoxLayout(self.preview_page)
        self.preview_layout.setContentsMargins(12, 12, 12, 12)
        self.preview_layout.setSpacing(8)
        header = QHBoxLayout()
        self.preview_note = QLabel()
        self.preview_note.setProperty('designerRole', 'muted')
        self.preview_note.setWordWrap(True)
        header.addWidget(self.preview_note, 1)
        self.log_toggle = QToolButton()
        self.log_toggle.setText(tr('调试日志'))
        self.log_toggle.setCheckable(True)
        header.addWidget(self.log_toggle)
        self.preview_layout.addLayout(header)
        self.preview_hint = bind(QLabel(), '点击底部「运行预览」，将在本机加载草稿。')
        self.preview_hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_hint.setWordWrap(True)
        self.preview_layout.addWidget(self.preview_hint, 1)
        self.preview_console = QPlainTextEdit(readOnly=True)
        self.preview_console.setMaximumHeight(116)
        bind(self.preview_console, '插件的调试日志会显示在这里。', 'placeholderText')
        self.preview_console.hide()
        self.log_toggle.toggled.connect(self.preview_console.setVisible)
        self.preview_layout.addWidget(self.preview_console)
        self.tabs.addTab(self.preview_page, '预览')

    def _build_actions(self, layout):
        self.status = QLabel()
        self.status.setObjectName('pluginDesignerStatus')
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        self.status.setWordWrap(True)
        self.status.setMinimumHeight(20)
        self.status.setMaximumHeight(50)
        self.status.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.status)
        self.draft_actions = QWidget()
        row = QHBoxLayout(self.draft_actions)
        row.setContentsMargins(0, 0, 0, 0)
        row.addStretch(1)
        self.check_button = bind(QPushButton(), '检查源码')
        self.check_button.clicked.connect(self.validate)
        row.addWidget(self.check_button)
        self.preview_button = bind(QPushButton(), '运行预览')
        self.preview_button.clicked.connect(self.debug)
        row.addWidget(self.preview_button)
        self.install_button = bind(QPushButton(), '安装插件')
        self.install_button.clicked.connect(self.install_draft)
        row.addWidget(self.install_button)
        layout.addWidget(self.draft_actions)

    def _update_controls(self, *_):
        if not hasattr(self, 'install_button'):
            return
        try:
            manifest = json.loads(self.code.toPlainText()).get('manifest', {})
            if not isinstance(manifest, dict):
                manifest = {}
        except (ValueError, AttributeError):
            manifest = {}
        name = str(manifest.get('name') or tr('未命名插件'))
        kind = manifest.get('kind')
        location = tr(KINDS.get(kind, '')) if isinstance(kind, str) else ''
        title = f'{name} · {location}' if location else name
        self.draft_title.set_full_text(title if self._has_draft else tr('未创建草稿'))
        source = self.code.toPlainText()
        dirty = self._has_draft and source != self._saved_source
        self.draft_state.setText(tr('未保存') if dirty else tr('已保存') if self._draft_path else '')
        for page in (self.source_page, self.preview_page, self.report):
            self.tabs.setTabEnabled(self.tabs.indexOf(page), self._has_draft)
        self.tabs.setTabEnabled(self.tabs.indexOf(self.ai_page), self._ai_has_run)
        self.request.generate.setText(tr('按需求改进') if self._has_draft else tr('生成草稿'))
        self.request.generate.setEnabled(bool(self.request.goal.toPlainText().strip()) and not self._generating)
        self.request.set_running(self._generating)
        self.ai_stop.setVisible(self._generating)
        for stop in (self.request.stop, self.ai_stop):
            stop.setEnabled(self._generating and not self._stopping)
            stop.setText(tr('正在停止…') if self._stopping else tr('停止生成'))
        ready = self.preview is not None and self._preview_source == source
        can_edit = self._has_draft and not self._generating
        self.save_button.setEnabled(can_edit)
        self.open_button.setEnabled(not self._generating)
        self.new_button.setEnabled(not self._generating)
        self.library.set_editing_available(not self._generating)
        for button in (self.check_button, self.preview_button, self.install_button):
            button.setEnabled(can_edit)
        bind(self.install_button, '安装前会检查源码；建议先运行预览确认效果。', 'toolTip')
        self.preview_note.setText(tr('预览使用当前草稿。') if ready else
                                  tr('源码已变化，重新运行后才能看到最新效果。') if self.preview is not None else
                                  tr('预览会在本机加载插件，请先核对源码。'))
        self.request.context.setText(tr('当前草稿的挂载位置以清单为准；要换位置，请用对应模板新建。') if self._has_draft
                                     else tr('也可以从模板新建，不需要调用 AI。'))
        self.request.kind.setEnabled(not self._has_draft and not self._generating)
        request_visible = self.tabs.currentWidget() is self.request_page
        self.draft_actions.setVisible(self._has_draft and not request_visible)
        set_primary(self.request.generate, request_visible)
        set_primary(self.preview_button, not ready)
        set_primary(self.install_button, ready)

    def _set_running(self, running):
        self._generating = running
        if not running:
            self._stopping = False
        self._update_controls()

    def _set_status(self, message):
        bind(self.status, message)
        bind(self.status, message, 'toolTip')

    def _preview_log(self, text):
        self.preview_console.appendPlainText(text)
        self.log_toggle.setChecked(True)

    def _act(self, action):
        try:
            return action()
        except Exception as error:
            if isinstance(error, json.JSONDecodeError):
                message = f'JSON 格式不正确（第 {error.lineno} 行），请检查内容或查看 AI 记录后重试。'
            elif isinstance(error, SyntaxError):
                message = f'源码有语法错误：{error.filename or "当前文件"}，第 {error.lineno} 行。{error.msg}'
            else:
                message = str(error)
            self._set_status('操作未完成：' + message)
            return None

    def _set_bundle(self, bundle):
        kind = bundle['manifest'].get('kind')
        if not isinstance(kind, str) or kind not in KINDS:
            raise ValueError('草稿中的插件位置无效，请使用四种支持的位置之一')
        entry = bundle['manifest'].get('entry', '')
        if not isinstance(entry, str):
            raise ValueError('插件入口必须是文本')
        self._clear_preview()
        self._has_draft = True
        self._draft_path = None
        self.code.setPlainText(json.dumps(bundle, ensure_ascii=False, indent=2))
        self.request.kind.setCurrentIndex(list(KINDS).index(kind))
        self.report.setMarkdown(str(bundle.get('report', '')))
        self.source_page.mode.setChecked(False)
        self._update_controls()
        self.tabs.setCurrentWidget(self.source_page)
        entry = entry.split(':', 1)[0]
        if entry in bundle['files']:
            self.source_page.files.setCurrentText(entry)
        self._saved_source = ''
        self._update_controls()
        self._set_status('草稿已就绪。修改后可检查源码、运行预览或保存。')

    def _can_replace(self):
        return self.code.toPlainText() == self._saved_source or QMessageBox.question(
            self, tr('保留源码修改'), tr('当前源码尚未保存，替换为另一份草稿？'),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes

    def new_template(self, kind=None):
        if not self._generating and self._can_replace():
            chosen = kind if kind in KINDS else self.request.kind.currentData()
            self._act(lambda: self._set_bundle(template(chosen, 'my-plugin-' + uuid4().hex[:6])))

    def selected(self):
        return self.library.selected()

    def refresh(self):
        self.library.set_plugins(self.runtime.items)
        if self.runtime.registry.errors:
            self._set_status('\n'.join(self.runtime.registry.errors))
        elif not self.status.text():
            self._set_status('写下需求，或从模板开始')

    def open_folder(self):
        if spec := self.selected():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(spec.directory if spec.directory.is_dir() else spec.directory.parent)))

    def _release(self, spec):
        return self.main_window.release_workbench_plugin(spec.id)

    def toggle(self):
        spec = self.selected()
        if spec and self._release(spec):
            if self._act(lambda: (self.runtime.registry.enable(spec.id, not spec.enabled), True)):
                self.runtime.reload(force=True)
                self._set_status(('已停用：' if spec.enabled else '已启用：') + spec.name)
        elif spec:
            self._set_status('插件仍在使用，请结束操作后再试。')

    def uninstall(self):
        spec = self.selected()
        if spec and QMessageBox.question(
                self, tr('卸载插件'), f'卸载「{spec.name}」？原插件包将移入备份。',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No) == QMessageBox.StandardButton.Yes:
            if not self._release(spec):
                self._set_status('插件仍在使用，请结束操作后再卸载。')
                return
            archive = self._act(lambda: self.runtime.registry.remove(spec.id))
            if archive:
                self.runtime.reload(force=True)
                self._set_status('已卸载，原包保留在：' + str(archive))

    def install_folder(self):
        folder = QFileDialog.getExistingDirectory(self, tr('选择插件包目录'))
        if not folder:
            return
        if QMessageBox.question(self, tr('导入插件'), tr('插件可以在本机运行。只导入你信任的插件，是否继续？'),
                                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                QMessageBox.StandardButton.No) != QMessageBox.StandardButton.Yes:
            return
        if target := self._act(lambda: self.runtime.registry.install(folder)):
            self.runtime.reload(force=True)
            self._set_status('已导入：' + target.name)

    def edit_copy(self):
        spec = self.selected()
        if self._generating or not spec or not self._can_replace():
            return
        def load():
            if spec.metadata.get('adapter') == 'mcp':
                raise ValueError('MCP 包保留原有工具服务格式，请点击「打开插件目录」编辑，再从目录安装')
            if spec.kind == 'lesson':
                bundle = template('lesson', 'lesson-' + uuid4().hex[:6], spec.name)
                entry = spec.directory / spec.entry if spec.directory.is_dir() else spec.directory
                bundle['files'][bundle['manifest']['entry']] = entry.read_text(encoding='utf-8')
            else:
                files = {p.relative_to(spec.directory).as_posix(): p.read_text(encoding='utf-8')
                    for p in spec.directory.rglob('*') if p.is_file() and not p.is_symlink()
                    and p.resolve().is_relative_to(spec.directory.resolve()) and p.suffix in ('.py', '.md', '.json', '.html', '.css', '.js')
                    and p.name != 'plugin.json' and not any(part.startswith('.') or part == '__pycache__' for part in p.relative_to(spec.directory).parts)}
                bundle = {'manifest': dict(spec.metadata), 'files': files, 'report': '来自已安装插件的副本；安装前请使用新的 id。'}
            self._set_bundle(bundle)
        self._act(load)

    def open_draft(self):
        if self._generating:
            return
        path, _ = QFileDialog.getOpenFileName(self, tr('打开草稿源码包'), str(state_dir() / 'plugin-drafts'), 'JSON (*.json)')
        if path and self._can_replace():
            def load():
                raw = Path(path).read_text(encoding='utf-8-sig')
                try:
                    self._set_bundle(parse_bundle(raw))
                except (ValueError, SyntaxError):
                    self._clear_preview()
                    self._has_draft = True
                    self.code.setPlainText(raw)
                    self.source_page.mode.setChecked(True)
                    self.report.clear()
                    self._update_controls()
                    self.tabs.setCurrentWidget(self.source_page)
                self._saved_source = self.code.toPlainText()
                self._draft_path = Path(path).parent
                self._update_controls()
                self._set_status('已打开草稿：' + path)
            self._act(load)

    def save_draft(self):
        def save():
            # Saving is for recovery, even while JSON or Python is incomplete.
            # Create a new snapshot so opening an external bundle never overwrites it.
            folder = state_dir() / 'plugin-drafts' / ('saved-' + uuid4().hex)
            folder.mkdir(parents=True)
            source = self.code.toPlainText()
            path = folder / 'bundle.json'
            atomic_write(str(path), source.encode('utf-8'), 'missing')
            self._draft_path = folder
            self._saved_source = source
            self._update_controls()
            self._set_status('草稿已保存：' + str(path))
            return folder
        return self._act(save)

    def validate(self):
        def check():
            with TemporaryDirectory(prefix='worknode-plugin-check-') as directory:
                _, bundle = write_bundle(self.code.toPlainText(), directory)
            self.report.setMarkdown('## 源码检查通过\n\n清单、路径与 Python/JSON 语法有效。尚未运行插件或验证外部工具。\n\n'
                                    + str(bundle.get('report', '')))
            self.tabs.setCurrentWidget(self.report)
            self._set_status('源码检查通过，可以运行预览。')
        self._act(check)

    def _clear_preview(self):
        if self.preview is not None:
            if not release_plugin(self.preview):
                raise ValueError('预览中的操作尚未停止，请先完成或停止后重试')
            self.preview_layout.removeWidget(self.preview)
            self.preview.deleteLater()
            self.preview = None
        self._preview_source = ''
        self.preview_hint.show()
        self.preview_console.clear()
        self.log_toggle.setChecked(False)
        self._update_controls()

    def debug(self):
        def run():
            source = self.code.toPlainText()
            folder, _ = write_bundle(source, state_dir() / 'plugin-drafts')
            self._clear_preview()
            spec = self.runtime.registry.manifest(folder)
            if spec.kind == 'lesson':
                from ui.widgets.markdown_preview import MarkdownPreview
                self.preview = MarkdownPreview()
                self.preview.set_project_path(str(folder))
                self.preview.set_lesson_library(str(folder.parent))
                fence = format_fence_info('lesson', {'name': spec.id})
                self.preview.set_markdown(f'```{fence}\n```\n')
            else:
                panel = getattr(self.main_window._active_workspace(), 'panel', None)
                context = PluginContext(self.main_window, self.preview_page, panel,
                    getattr(getattr(panel, '_project', None), 'local_path', ''), self, True,
                    log_sink=self._preview_log)
                self.preview = self.runtime.registry.create(spec, context)
                if not isinstance(self.preview, QWidget):
                    self.preview = None
                    raise ValueError('create(context) 必须返回 QWidget')
                if callable(getattr(self.preview, 'load_config', None)):
                    from core.ai_module.ai_config import load_config
                    self.preview.load_config(load_config(context.workspace or str(APP_ROOT)))
            self.preview_layout.insertWidget(1, self.preview, 1)
            self.preview_hint.hide()
            if callable(getattr(self.preview, 'on_show', None)):
                self.preview.on_show()
            self.tabs.setCurrentWidget(self.preview_page)
            self._preview_source = source
            self._update_controls()
            self._set_status('Lesson 预览已就绪，调试命令在草稿目录运行。' if spec.kind == 'lesson' else
                             '预览已就绪，可以在这里交互。确认效果后安装到工作台。')
        self._act(run)

    def _hook_dirty(self, control):
        # AI-tool preview uses the same contract as AIConfigDialog, without persisting settings.
        control.setToolTip((control.toolTip() or '') + '\n预览中的配置仅用于调试')

    def install_draft(self):
        def install():
            folder, bundle = write_bundle(self.code.toPlainText(), state_dir() / 'plugin-drafts')
            target = self.runtime.registry.install(folder)
            self.runtime.reload(force=True)
            self._saved_source = self.code.toPlainText()
            self._update_controls()
            self._set_status('已安装到' + KINDS[bundle['manifest']['kind']] + '：' + bundle['manifest']['name'])
            self.status.setToolTip(str(target))
            return bundle
        self._act(install)

    def insert_lesson(self):
        spec = self.selected()
        if spec and spec.kind == 'lesson' and spec.enabled:
            panel = getattr(self.main_window._active_workspace(), 'panel', None)
            if self._act(lambda: (PluginContext(project_panel=panel).insert_lesson(spec.metadata.get('lesson_name', spec.id)), True)):
                self.main_window.switch_page(0)
                self._set_status('Lesson 已插入当前笔记，请按正常保存流程保存。')
        else:
            self._set_status('请在左侧选择已启用的 Lesson')

    def generate(self):
        if not self._generating:
            self._act(self._start_generation)

    def _workspace_path(self):
        panel = getattr(self.main_window._active_workspace(), 'panel', None)
        return getattr(getattr(panel, '_project', None), 'local_path', '') or str(APP_ROOT)

    def _start_generation(self):
        goal = self.request.goal.toPlainText().strip()
        if not goal:
            raise ValueError('请填写插件需求')
        before = self.code.toPlainText()
        bundle = parse_bundle(before) if self._has_draft else template(
            self.request.kind.currentData(), 'my-plugin-' + uuid4().hex[:6])
        kind = bundle['manifest'].get('kind')
        if not isinstance(kind, str) or kind not in KINDS:
            raise ValueError('请先修正清单中的插件挂载位置')
        from core.ai_module.ai_config import load_config, build_ai_config_extra
        from core.ai_module.service_profiles import config_for_service
        workspace, provider = self._workspace_path(), self.request.provider.currentData()
        cfg = config_for_service(load_config(workspace), provider)
        options = build_ai_config_extra(cfg)
        options.update(system_prompt_preset=None, output_format=None)
        if self.ai_output is None:
            from ui.widgets.markdown_preview import MarkdownPreview
            self.ai_output = MarkdownPreview()
            self.ai_hint.hide()
            self.ai_layout.insertWidget(1, self.ai_output, 1)
        if '_plugin_design' not in self.main_window._workspaces:
            self.main_window._create_workspace('_plugin_design', lightweight=True)
        parts = []
        self._ai_has_run = True
        self._set_running(True)
        self.tabs.setCurrentWidget(self.ai_page)
        self._set_status('正在生成草稿。可以在「AI 记录」里查看进度。')
        done = False

        def finished(code, error):
            nonlocal done
            if not done:
                done = True
                self._act(lambda: self._finish_generation(code, error, before, parts, kind))

        try:
            run_id = self.main_window.run_ai(
                user_prompt=authoring_prompt(goal, bundle, source=self.request.source.text()),
                cwd=workspace, model=cfg.model or None, max_turns=30 if provider == 'claude' else None, provider=provider,
                readonly_task=True, output_widget=self.ai_output, workspace_key='_plugin_design',
                run_label='插件设计 · 生成草稿', on_result=parts.append, on_finished=finished, **options)
        except Exception:
            self._set_running(False)
            raise
        if not done:
            if run_id:
                self._run_id = run_id
            else:
                finished(1, 'AI 未启动，请检查模型与服务配置')

    def _finish_generation(self, code, error, before, parts, kind):
        stopped = self._stopping
        self._run_id = ''
        self._set_running(False)
        if stopped or code or error:
            self._set_status('生成已停止，当前草稿未修改。' if stopped else 'AI 未完成：' + (error or str(code)))
            return
        output = ''.join(parts)
        if self.code.toPlainText() != before:
            self._preserve_ai_result(output, '保留了运行期间的源码修改')
            return
        try:
            candidate = parse_bundle(output)
            if candidate['manifest'].get('kind') != kind:
                raise ValueError('返回的插件位置与本次请求不一致')
            self._set_bundle(candidate)
        except (OSError, ValueError) as error:
            self._preserve_ai_result(output, f'草稿未导入：{error}')
            return
        self._set_status('AI 草稿已生成，检查源码后可运行预览。')

    def _preserve_ai_result(self, output, reason):
        if not output.strip():
            self._set_status(reason + '。AI 没有返回草稿，请查看 AI 记录。')
            return
        path = state_dir() / 'plugin-drafts' / ('ai-result-' + uuid4().hex + '.txt')
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(output, encoding='utf-8')
        self._set_status(reason + '。AI 输出已另存：' + str(path))

    def configure_ai(self):
        self.main_window.open_project_ai_config(self._workspace_path(), parent=self)

    def stop(self):
        if not self._run_id or self._stopping:
            return
        from core.ai_module import run_client_key, stop_claude
        from utils.async_worker import run_cpu
        self._stopping = True
        self._update_controls()
        key = run_client_key('_plugin_design', self._run_id)

        def failed(error):
            if self._generating:
                self._stopping = False
                self._update_controls()
                self._set_status('未能停止生成：' + str(error))

        self._stop_worker = run_cpu(lambda: stop_claude(key), lambda _: None, failed)

    def on_show(self):
        self.runtime.reload()
        if not getattr(self, '_shown_once', False):
            self._shown_once = True
            self.request.goal.setFocus()

    def confirm_close(self):
        if self.code.toPlainText() != self._saved_source:
            return self.save_draft() is not None  # Preserve edits automatically on application exit.
        return True

    def shutdown(self):
        return self.preview is None or release_plugin(self.preview)
