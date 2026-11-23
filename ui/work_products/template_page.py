"""Template tasks on the left; independent file editor plugins on the right."""
from datetime import datetime
from dataclasses import replace
from pathlib import Path

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
                            QListWidget, QListWidgetItem, QPlainTextEdit, QPushButton,
                            QSplitter, QTabWidget, QVBoxLayout, QWidget)

from core.documents.file_templates import FILE_FILTER, inspect_template, parse_replacements, template_prompt, write_template
from core.documents.template_outputs import default_output_dir, list_outputs
from core.project.product_document_sources import save_directory_selection
from ui.components.ai_assistant import AIAssistant
from ui.file_editors.host import FileEditorHost
from ui.markdown_preview import MarkdownPreview
from ui.work_products.ai_requests import ensure_ai_output, prune_ai_outputs, run_document_ai, run_file_edit, sync_assistant_choices
from ui.components.checkable_file_list import CheckableFileList
from ui.work_products.document_directories import DocumentDirectoriesPicker
from utils.async_worker import run_cpu

# 模板生成的轮数上限：正常完成实测 7-14 次模型请求（读资料 + 出 JSON），60 是
# 宽松上限——真机事故：无上限的 run 陷入工具死循环跑了整夜（readonly 已禁写，
# 但当时任务工具没禁）。超限时 CLI 以 max_turns 收尾，宿主按未完成处理。
_GENERATE_MAX_TURNS = 60


class TemplateFilesPage(QWidget):
    log_signal = pyqtSignal(str)
    status_changed = pyqtSignal(str)

    def __init__(self, main_window=None, ai_runner=None, parent=None, *, editor_factory=FileEditorHost):
        super().__init__(parent)
        self._main_window, self._ai_runner = main_window, ai_runner
        self._project_dir = ''
        self._template = None
        self._generation = 0
        self._busy = False
        self._workers = []
        self.ai_output = None
        self._ai_outputs = {}
        self._pending_outputs = set()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self.splitter, 1)
        self.left_tabs = QTabWidget()
        self.left_tabs.setMinimumWidth(300)
        files_page = QWidget()
        files_layout = QVBoxLayout(files_page)
        files_layout.setContentsMargins(8, 8, 8, 8)
        generation_page = QWidget()
        generation_layout = QVBoxLayout(generation_page)
        generation_layout.setContentsMargins(8, 8, 8, 8)
        self.left_tabs.addTab(files_page, '文件列表')
        self.left_tabs.addTab(generation_page, '生成设置')
        form = QFormLayout()
        row = QHBoxLayout()
        self.template_path = QLineEdit()
        self.template_path.setReadOnly(True)
        self.template_path.setPlaceholderText('Word / PPT / Excel / CSV / Markdown')
        row.addWidget(self.template_path, 1)
        self.choose_button = QPushButton('选择模板…')
        self.choose_button.clicked.connect(self.choose_template)
        row.addWidget(self.choose_button)
        form.addRow('文件模板', row)
        output = QHBoxLayout()
        self.output_path = QLineEdit()
        self.output_path.setPlaceholderText('生成文件的保存位置')
        output.addWidget(self.output_path, 1)
        self.output_button = QPushButton('另存位置…')
        self.output_button.clicked.connect(self.choose_output)
        output.addWidget(self.output_button)
        form.addRow('输出文件', output)
        generation_layout.addLayout(form)
        generation_layout.addWidget(QLabel('任务要求'))
        self.instructions = QPlainTextEdit()
        self.instructions.setPlaceholderText('填写生成任务；点击 AI 协助窗口的执行/发送时自动带入。')
        self.instructions.setMinimumHeight(130)
        self.instructions.setMaximumHeight(250)
        generation_layout.addWidget(self.instructions)
        actions = QHBoxLayout()
        self.config_button = QPushButton('项目设置')
        self.config_button.clicked.connect(self.open_config)
        actions.addWidget(self.config_button)
        self.generate_button = QPushButton('✨ AI 生成')
        self.generate_button.clicked.connect(self.generate)
        actions.addWidget(self.generate_button)
        self.stop_button = QPushButton('停止')
        self.stop_button.clicked.connect(self._on_stop)
        actions.addWidget(self.stop_button)
        actions.addStretch()
        generation_layout.addLayout(actions)
        self.notes = QLabel('生成时保留原模板；生成文件可在右侧编辑。')
        self.notes.setWordWrap(True)
        generation_layout.addWidget(self.notes)
        generation_layout.addStretch()
        files_row = QHBoxLayout()
        files_row.addWidget(QLabel('文件列表'))
        files_row.addStretch()
        self.edit_files_button = QPushButton('✨ AI 修改')
        self.edit_files_button.setToolTip('勾选多个文件后统一修改，或在 AI 协助窗口直接指定文件；无需选择模板或添加评审。')
        self.edit_files_button.clicked.connect(self.modify_files)
        files_row.addWidget(self.edit_files_button)
        self.refresh_button = QPushButton('刷新')
        self.refresh_button.clicked.connect(lambda: self.refresh_files())
        files_row.addWidget(self.refresh_button)
        files_layout.addLayout(files_row)
        self.directory_picker = DocumentDirectoriesPicker(scope='templates')
        self.directory_picker.changed.connect(self._directories_changed)
        files_layout.addWidget(self.directory_picker)
        self.file_list = CheckableFileList()
        self.file_list.setMinimumHeight(180)
        self.file_list.currentItemChanged.connect(self._selected)
        files_layout.addWidget(self.file_list, 1)
        self.splitter.addWidget(self.left_tabs)
        self.tabs = QTabWidget()
        self.editor = editor_factory()
        self.editor.message.connect(self._report)
        self.editor.saved.connect(lambda _path: self.refresh_files())
        navigation = dict(up=(self._can_go_up, self._go_up), root=(self._can_go_root, self._go_root))
        self.editor.set_navigation(**navigation)
        self.editor.active_file_changed.connect(self._active_file_changed)
        from ui.components.local_path_menu import bind_path_menu
        self.file_actions = bind_path_menu(self.file_list,
            lambda point: item.data(Qt.ItemDataRole.UserRole) if (item := self.file_list.itemAt(point)) else '',
            root_path=lambda: self._project_dir, actions=self.editor.file_actions,
            save=self.editor.save_file, can_save=self.editor.can_save,
            reload_path=self._reload_files, preview=self.editor.preview_file,
            changed=lambda _path: self.refresh_files(), renamed=self._renamed_file, deleted=self._deleted_file,
            delete=lambda path: self.editor.delete_path(path, self.file_actions), **navigation)
        self.tabs.addTab(self.editor, '文件内容')
        self.splitter.addWidget(self.tabs)
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 2)
        self.splitter.setSizes([400, 850])
        self.status = QLabel('请先选择项目和文件模板。')
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.ai_assistant = AIAssistant(self)
        self.ai_assistant.hide()
        self.ai_assistant.window_opened.connect(self._sync_ai_choices)
        self.ai_assistant.ai_output_signal.connect(self._report)
        self.ai_assistant.run_stop_requested.connect(self._on_stop)
        if ai_runner is not None:
            ai_runner.state_changed.connect(self._on_runner_state)
        self._sync()

    def _report(self, text):
        self.status.setText(text)
        self.status_changed.emit(text)
        self.log_signal.emit(text + '\n')

    def _conclude(self, text, *, warn=True):
        """生成结论双通道：页面状态条 + AI 输出页（持久化、用户盯得到的位置）。

        真机事故（2026-11-19）：「AI 执行结束了，也没报错，但没看到文件生成」——
        「未生成文件：AI 未返回有效 JSON」只落在底部小状态条上被后续输出冲掉，
        用户无从知晓。结论必须落在用户正在看的 AI 输出里。
        """
        self._report(text)
        output = self.ai_output
        if output is not None:
            try:
                output.append_markdown(('> ⚠️ ' if warn else '> ✅ ')
                                       + text.replace('\n', '\n> ') + '\n\n')
            except (RuntimeError, AttributeError):
                pass  # 输出控件已销毁/桩缺接口（切项目竞态、测试桩）——状态条已兜底

    _report_ai_status = _report

    def _sync(self):
        ready = bool(self._project_dir) and not self._busy
        self.choose_button.setEnabled(ready)
        self.config_button.setEnabled(ready and self._main_window is not None)
        self.generate_button.setEnabled(ready and self._template is not None and self._ai_runner is not None)
        self.output_button.setEnabled(ready and self._template is not None)
        self.stop_button.setEnabled(bool(self._ai_runner and self._ai_runner.is_running))
        self.edit_files_button.setEnabled(ready and self._ai_runner is not None)

    def set_project(self, project_dir, project_name=''):
        if project_dir == self._project_dir:
            return
        self._generation += 1
        self._project_dir = project_dir
        self.file_list.set_scope(project_dir)
        self._template, self._busy = None, False
        self.template_path.clear()
        self.output_path.clear()
        self.instructions.clear()
        self.directory_picker.set_project(project_dir)
        self.editor.clear()
        self.editor.set_root_path(project_dir)
        self.ai_assistant.set_scope(('template-files', project_dir))
        if self.ai_output is not None:
            self.tabs.removeTab(self.tabs.indexOf(self.ai_output))
            self.ai_output = None
        prune_ai_outputs(self)
        self.refresh_files()
        if project_dir and self._ai_output_file().is_file():
            self._ensure_ai_output()
        self._report('请选择文件模板。' if project_dir else '请先选择项目。')
        self._sync()

    def _job(self, work, done, message):
        generation = self._generation
        self._busy = True
        self._sync()
        self._report(message)
        def result(value):
            if generation == self._generation:
                self._busy = False
                done(value)
                self._sync()
        def failed(error):
            if generation == self._generation:
                self._busy = False
                self._report('操作失败：' + str(error))
                self._sync()
        self._workers.append(run_cpu(work, result, failed))

    def choose_template(self):
        path, _ = QFileDialog.getOpenFileName(self, '选择文件模板', self._project_dir, FILE_FILTER)
        if path:
            self.load_template(path)

    def load_template(self, path):
        if self._project_dir and not self._busy:
            self._job(lambda: inspect_template(path), self._loaded, '正在读取模板…')

    def _loaded(self, template):
        self._template = template
        self.template_path.setText(template.path)
        name = Path(template.path).stem + '-生成-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f') + template.extension
        self.output_path.setText(str(default_output_dir(self._project_dir) / name))
        self.notes.setText('\n'.join(template.warnings) or '生成时保留原模板；模板预览只读。')
        self.editor.open_file(template.path, read_only=True)
        self.tabs.setCurrentWidget(self.editor)
        self._report(f'已读取 {len(template.fields)} 个位置。填写任务要求，打开 AI 生成并执行。')
        self._sync()

    def choose_output(self):
        if self._template:
            path, _ = QFileDialog.getSaveFileName(self, '选择新文件位置', self.output_path.text(),
                '生成文件 (*' + self._template.extension + ')')
            if path:
                self.output_path.setText(path if Path(path).suffix else path + self._template.extension)

    def open_config(self):
        if self._main_window and self._project_dir:
            self._main_window.open_project_ai_config(self._project_dir, parent=self, initial_page='项目配置')
            self._sync_ai_choices()

    def _sync_ai_choices(self):
        sync_assistant_choices(self)

    def generate(self):
        if not self._template or self._busy or not self._project_dir or self._ai_runner is None:
            return
        project = self._project_dir
        def confirmed(text, permission_mode, options):
            if project == self._project_dir:
                self._on_generate_confirmed(text, permission_mode, options)
        self.ai_assistant.request_execution('按模板生成文件', confirmed)

    def modify_files(self):
        if not self._project_dir or self._ai_runner is None or self._busy:
            return
        project = self._project_dir
        def confirmed(text, permission, options):
            if project == self._project_dir:
                run_file_edit(self, text, permission, options, files=self.file_list.checked_paths(),
                    current_file=getattr(self.editor, 'current_path', ''), on_finished=self._files_modified)
        self.ai_assistant.request_execution('修改勾选 / 指定的文件', confirmed)

    def _files_modified(self):
        if reload_editors := getattr(self.editor, 'reload_unmodified', None):
            reload_editors()
        self.refresh_files()

    def _on_generate_confirmed(self, text, permission_mode, options):
        if not self._template or self._busy:
            return
        requirements = self.instructions.toPlainText().strip()
        if not requirements and not text.strip():
            self._report('请填写任务要求，或在 AI 协助窗口输入要求。')
            return
        template, generation = self._template, self._generation
        destination = str(Path(self.output_path.text().strip()).expanduser().resolve()) if self.output_path.text().strip() else ''
        if not destination or Path(destination).exists() or Path(destination).suffix.lower() != template.extension:
            self._report('请选择尚不存在、且扩展名为 ' + template.extension + ' 的输出文件。')
            return
        if destination in self._pending_outputs:
            self._report('该输出文件已有生成任务，请选择新文件名。')
            return
        self._pending_outputs.add(destination)
        prompt = template_prompt(template, requirements + ('\n补充要求：\n' + text if text.strip() else ''))
        results = []
        def finished(code, error=''):
            if code or error or self._ai_runner.cancelled:
                self._pending_outputs.discard(destination)
                if generation == self._generation:
                    self._conclude('未生成文件：' + (error or '任务已停止或失败。'))
                return
            try:
                replacements = parse_replacements(results[-1] if results else '', template)
            except ValueError as problem:
                self._pending_outputs.discard(destination)
                if generation == self._generation:
                    self._conclude('未生成文件：' + str(problem))
                return
            def write():
                return write_template(template, replacements, destination)
            def saved(path):
                self._pending_outputs.discard(destination)
                if generation == self._generation:
                    self.refresh_files(keep=path)
                    shown = any(self.file_list.item(row).data(Qt.ItemDataRole.UserRole) == path
                                for row in range(self.file_list.count()))
                    self._conclude('已生成：' + path + ('' if shown else '\n文件所在目录未选中，请通过“选择目录…”加入后查看。'),
                                   warn=False)
            def failed(problem):
                self._pending_outputs.discard(destination)
                if generation == self._generation:
                    self._conclude('文件写入失败：' + str(problem))
            self._workers.append(run_cpu(write, saved, failed))
        try:
            started = run_document_ai(self, prompt, '按模板生成文件', permission_mode, options, finished,
                                      on_result=results.append, readonly_task=True,
                                      max_turns=_GENERATE_MAX_TURNS)
        except Exception:
            self._pending_outputs.discard(destination)
            raise
        if not started:
            self._pending_outputs.discard(destination)

    def refresh_files(self, keep=''):
        selected = self.file_list.currentItem()
        current = keep or (selected.data(Qt.ItemDataRole.UserRole) if selected else '')
        self.file_list.blockSignals(True)
        visible = set()
        try:
            self.file_list.clear()
            directories = self.directory_picker.refresh()
            rows = list_outputs(self._project_dir, directories=directories) if self._project_dir and directories is not None else []
            for path in rows:
                visible.add(str(path))
                try:
                    label = str(path.relative_to(Path(self._project_dir).resolve()))
                except ValueError:
                    label = str(path)
                item = QListWidgetItem(label)
                item.setToolTip(str(path))
                item.setData(Qt.ItemDataRole.UserRole, str(path))
                self.file_list.addItem(item)
                if str(path) == current:
                    self.file_list.set_preview_item(item)
        except (OSError, ValueError) as problem:
            self._report('文件列表读取失败：' + str(problem))
        finally:
            self.file_list.blockSignals(False)
        self.file_list.finish_reload()
        if keep and keep in visible:
            self.editor.open_file(keep, read_only=bool(self._template and Path(keep).resolve() == Path(self._template.path).resolve()))
            self.tabs.setCurrentWidget(self.editor)

    def _directories_changed(self, project):
        if project == self._project_dir:
            self.editor.clear()
            self.refresh_files()

    def _active_file_changed(self, path):
        self.file_list.blockSignals(True)
        try:
            match = next((self.file_list.item(row) for row in range(self.file_list.count())
                          if self.file_list.item(row).data(Qt.ItemDataRole.UserRole) == path), None)
            self.file_list.set_preview_item(match)
        finally:
            self.file_list.blockSignals(False)

    def _reload_files(self, path):
        self.editor.reload_file(path)
        self.refresh_files()

    def _renamed_file(self, old, new):
        from core.documents.reviews import DocumentReviewStore
        try:
            DocumentReviewStore(self._project_dir).rename_path(old, new)
            signal = getattr(self._ai_runner, 'reviews_changed', None)
            if signal is not None:
                signal.emit(self._project_dir)
        except (OSError, ValueError, KeyError, TypeError) as error:
            self._report('文件已重命名，评审记录迁移失败：' + str(error))
        self.file_list.retarget(old, new)
        if self._template and (Path(self._template.path) == Path(old) or Path(self._template.path).is_relative_to(old)):
            self._template = replace(self._template, path=str(Path(new) / Path(self._template.path).relative_to(old)))
            self.template_path.setText(self._template.path)
        self.refresh_files(keep=new)

    def _deleted_file(self, path):
        if self._template and (Path(self._template.path) == Path(path) or Path(self._template.path).is_relative_to(path)):
            self._template = None
            self.template_path.clear()
            self._sync()
        self.refresh_files()

    def _can_go_up(self):
        directories = self.directory_picker.refresh()
        return bool(directories and len(directories) == 1 and Path(directories[0]).parent != Path(directories[0]))

    def _can_go_root(self):
        directories = self.directory_picker.refresh()
        return bool(self._project_dir and directories != (str(Path(self._project_dir).resolve()),))

    def _go_up(self):
        if self._can_go_up():
            self._set_directory(Path(self.directory_picker.refresh()[0]).parent)

    def _go_root(self):
        if self._project_dir:
            self._set_directory(self._project_dir)

    def _set_directory(self, directory):
        save_directory_selection(self._project_dir, [str(directory)], scope='templates')
        self._directories_changed(self._project_dir)

    def _selected(self, item, _previous=None):
        if item:
            path = item.data(Qt.ItemDataRole.UserRole)
            self.editor.open_file(path, read_only=bool(self._template and Path(path).resolve() == Path(self._template.path).resolve()))
            self.tabs.setCurrentWidget(self.editor)

    def _ai_output_file(self):
        return Path(self._project_dir) / '.worknode/ai_out/products/templates.md'

    def _ensure_ai_output(self):
        return ensure_ai_output(self, MarkdownPreview)

    def _on_runner_state(self, _running):
        prune_ai_outputs(self)
        self._sync()

    def _on_stop(self):
        if self._ai_runner:
            self._ai_runner.stop()

    def confirm_close(self):
        return self.editor.confirm_close()

    def shutdown(self):
        self._generation += 1
        if self._ai_runner and self._ai_runner.is_running:
            self._ai_runner.stop()
        self.editor.dispose()
