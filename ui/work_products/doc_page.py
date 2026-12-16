"""文档页：requirements / design / artifacts 三类文档页共用。

左列 = 选择多个目录后后台加载各目录当前层的 Markdown 与 Office/PDF 文档
（.docx/.xlsx/.pptx/.pdf，清单扫描见 ``core.documents.editable_documents``），
不自动遍历子目录，排除 .worknode / .claude，按 mtime 降序，以相对路径区分
同名文件；本页生成文档保留标记。Office/PDF 行可选中打开但**不进 AI 勾选批**
（``CheckableFileList`` 按行可勾性过滤，AI 文本协议改不了二进制文档）。
保留「✨ AI」「⏹ 停止」「📄 新建」「🔄 刷新」；AI 按用户要求修改勾选或点名的文件，评审意见可选。
右侧 = 「📄 文档」「MarkdownPreview」（``enable_inline_edit`` 双击就地编辑
围栏插件与散文）+ 懒建「✨ AI 输出」流式标签（有历史输出或首次生成时建）
+ 懒建「📎 文件」共享编辑器标签（``FileEditorHost``——Office/PDF 文档统一
进它打开：Office 走编辑器插件、PDF 走内置只读查看器；Markdown 留在「📄 文档」
预览保住就地编辑/评审/AI 流程）。

AI 生成走 ``ProductsAIRunner``（``_products`` 轻量 workspace，三页共享单飞
互斥）：点击「✨ AI」弹**开始工作界面既有的「AI 协助」悬浮窗**
（``AIAssistant.request_execution``——模型/思考深度/预设/权限多选全套配置，
勿回退成自设计对话框）。用户输入的简单描述（可留空）经 ``user_note`` 进
``prompts.build_doc_prompt`` 的「用户指引」段；只有「发送」才发 run，关窗
零副作用；AI 参数按「弹窗显式 > 预设 > 项目配置」合并后透传本次 run
（``_on_generate_confirmed``，语义对齐 start_work._dispatch_ai_run）。提示词
按当前 archify 就绪态装配（未预热/未就绪自动降级纯 Mermaid），archify 检测
缓存随 ``set_project`` 后台预热一次（首查含子进程，勿在 UI 线程盲调）。

就地编辑提交是**文件直写**宿主（对齐 ScheduleEditor 的文档级语义，但没有
源码编辑区）：重读盘上全文自校验 → ``editable_source(idx)`` 取登记条目 →
按 kind 分派定位（prose-gap / document / ``core.markdown.prose.find_nth``）→
命中写回文件 → ``set_markdown`` 重渲并恢复滚动；定位失败 / IO 失败 →
``inline_edit_commit_failed`` + log，**绝不盲写**。
"""

from ui.i18n import tr
import os
from datetime import datetime, timezone
from pathlib import Path

from PyQt6.QtCore import QSignalBlocker, Qt, pyqtSignal
from ui.widgets.combo_box import choose_item
from ui.widgets.qt import (
    QApplication,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QListWidgetItem,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.ai_module import ai_config
from core.documents.editable_documents import is_editable_document, is_office_document
from core.documents.markdown_files import first_heading as _first_heading
from core.documents.markdown_files import read_markdown_file
from core.documents.template_tasks import combine_instruction
from core.integrations.archify import archify_status, cached_status
from core.markdown.block_edit import replace_editable_block
from core.project.product_documents import create_markdown_document, product_documents_dir
from core.project.product_settings import product_output_dir, save_product_settings
from core.project.project_stats import relative_time
from ui.components.ai_assistant import AIAssistant
from ui.widgets.described_item_delegate import configure_described_list
from ui.file_editors.host import FileEditorHost
from ui.widgets.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links, set_preview_document
from ui.work_products.prompts import (
    DESIGN_FILENAME,
    build_doc_prompt,
    requirements_summary,
)
from ui.work_products.prompts import KIND_TITLES as _PAGE_TITLES
from utils.async_worker import run_cpu
from ui.work_products.document_loader import ProductDocumentsLoader
from ui.work_products.document_directories import DocumentDirectoriesPicker
from ui.work_products.document_review import DocumentReviewController
from ui.work_products.ai_requests import run_document_ai, run_file_edit, ensure_ai_output, sync_assistant_choices, prune_ai_outputs
from ui.work_products.template_runs import run_template_jobs
from ui.components.local_path_menu import bind_path_menu
from ui.widgets.checkable_file_list import CheckableFileList


class DocPageWidget(QWidget):
    """单类文档页（按 kind 区分标题与目标目录）"""

    log_signal = pyqtSignal(str)
    status_changed = pyqtSignal(str)
    directories_changed = pyqtSignal(str)
    excel_import_requested = pyqtSignal(str, bool)

    # 三页标题单一事实源在 prompts.py（提示词与页面标题共用）
    KIND_TITLES = _PAGE_TITLES

    def __init__(self, kind: str, main_window=None, ai_runner=None, parent=None, *,
                 editor_factory=FileEditorHost):
        super().__init__(parent)
        self._kind = kind
        self._main_window = main_window
        self._ai_runner = ai_runner  # None = 无 AI 能力（生成/停止按钮隐藏）
        self._project_dir = ""
        self._project_name = ""
        self._current_file = ""  # 当前打开的文档绝对路径（空 = 未打开；可为 Office/PDF）
        # 「📎 文件」共享编辑器（FileEditorHost）：惰性创建（Office/PDF 首次打开时），
        # editor_factory 是测试注入点（离屏 Fake 防真 WebEngine/插件扫描）
        self._editor_factory = editor_factory
        self._editor = None
        self._review_copy_worker = None
        # 待恢复滚动位（就地编辑提交 → refresh_files 重开文件 → set_markdown 用一次即清）
        self._pending_scroll = None
        # Only the current project and an active background run retain preview widgets.
        self.ai_output = None
        self._ai_outputs = {}
        # 「AI 协助」弹窗载体（None = 无 AI 能力页不建；悬浮窗本身惰性创建）
        self.ai_assistant = None
        # archify 检测缓存预热（后台一次；_archify_worker 持引用防 GC）
        self._archify_warmed = False
        self._archify_worker = None
        self._loading_files = False
        self._scan_current_file = ''
        self._select_generated = False
        self._document_loader = ProductDocumentsLoader(self)
        self._document_loader.ready.connect(self._apply_files)
        self._document_loader.failed.connect(self._on_files_failed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(8)

        # 顶栏：标题 + 生成/停止/新建/刷新
        self.header = QWidget()
        head = QHBoxLayout(self.header)
        head.setContentsMargins(0,0,0,0)
        head.setSpacing(8)
        title = QLabel(self.KIND_TITLES.get(kind, kind))
        title.setObjectName("pickerTitle")
        head.addWidget(title)
        head.addStretch(1)
        self.btn_ai_config = QPushButton(tr('⚙️ AI 配置'))
        self.btn_ai_config.setToolTip(tr('编辑当前所选项目的 AI 配置和项目约束'))
        self.btn_ai_config.clicked.connect(self._open_ai_config)
        head.addWidget(self.btn_ai_config)
        self.btn_generate = QPushButton("✨ AI")
        self.btn_generate.clicked.connect(self._on_ai)
        head.addWidget(self.btn_generate)
        self.btn_stop = QPushButton(tr("⏹ 停止"))
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self._on_stop)
        head.addWidget(self.btn_stop)
        if self._ai_runner is None:
            self.btn_generate.setVisible(False)
            self.btn_stop.setVisible(False)
        else:
            # 三页共享 runner：任一页在跑，各页按钮同步互斥翻转
            self._ai_runner.state_changed.connect(self._on_runner_state)
            # 「AI 协助」弹窗载体：复用开始工作界面的 AIAssistant（模型/
            # 思考深度/预设/权限多选全套配置，勿回退成自设计对话框）。
            # 仅作弹窗载体，显式隐藏按钮行：未加入 layout 的 Qt 子控件
            # 仍会随父页面显示。只经 request_execution 收集描述与 AI 参数；
            # window_opened 时推当前项目配置（模型候选 + 预设清单）。
            self.ai_assistant = AIAssistant(self)
            self.ai_assistant.hide()
            self.ai_assistant.window_opened.connect(self._sync_ai_choices)
            self.ai_assistant.ai_output_signal.connect(self._report_ai_status)
            self.ai_assistant.run_stop_requested.connect(self._on_stop)
        self.btn_new = QPushButton(tr("📄 新建"))
        self.btn_new.clicked.connect(self._on_new_doc)
        head.addWidget(self.btn_new)
        self.btn_refresh = QPushButton(tr("🔄 刷新"))
        self.btn_refresh.clicked.connect(lambda: self.refresh_files())
        head.addWidget(self.btn_refresh)
        layout.addWidget(self.header)

        # 主体：左列文件清单 | 右侧文档预览
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(self.splitter, 1)

        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(4)
        self.directory_picker = DocumentDirectoriesPicker()
        self.directory_picker.changed.connect(self._on_directories_changed)
        left_layout.addWidget(self.directory_picker)
        # 「按模板生成」与产出目录入口放在左列（文件清单上方）：顶栏已经占满一行，
        # 再往里加按钮会把整页撑宽（阅读模式要隐藏顶栏才能收窄）。
        actions = QHBoxLayout()
        self.btn_templates = QPushButton(tr("📑 按模板生成"))
        self.btn_templates.clicked.connect(self._on_template_generate)
        actions.addWidget(self.btn_templates, 1)
        self.btn_output_dir = QPushButton("📂")
        self.btn_output_dir.setToolTip(tr('产出目录：生成文档的保存位置，点击更改'))
        self.btn_output_dir.clicked.connect(self._on_output_dir)
        actions.addWidget(self.btn_output_dir)
        left_layout.addLayout(actions)
        self.btn_excel = QPushButton(tr('导入 Excel…'))
        self.btn_excel.clicked.connect(self._on_excel)
        imports = QHBoxLayout()
        imports.addWidget(self.btn_excel)
        self.btn_online = QPushButton(tr('在线表格…'))
        self.btn_online.clicked.connect(lambda: self.excel_import_requested.emit('', True))
        imports.addWidget(self.btn_online)
        left_layout.addLayout(imports)
        self.file_list = CheckableFileList()
        self.file_list.setObjectName('workProductFiles')
        configure_described_list(self.file_list, description_role=Qt.ItemDataRole.UserRole + 2)
        self.file_list.setMinimumWidth(200)
        self.file_list.currentRowChanged.connect(self._on_file_selected)
        self.file_list.checked_paths_changed.connect(self._sync_ai_action)
        left_layout.addWidget(self.file_list, 1)
        self.count_label = QLabel("")
        self.count_label.setObjectName("mutedText")
        left_layout.addWidget(self.count_label)
        self.splitter.addWidget(left)

        # 右侧：文档标签页（「📄 文档」+ 懒建「✨ AI 输出」流式标签 + 懒建「📎 文件」编辑器）
        self.tabs = QTabWidget()
        # 本地文件链接分流（须在 bind_preview_links 之前挂：接收器绑定时读取一次）：
        # Office/PDF 进本页共享编辑器；其余返回 False 落回默认 LinkDocumentPage。
        self.tabs.local_file_link_handler = self._open_linked_file
        self.preview = MarkdownPreview()
        bind_preview_links(self.preview, self.tabs)
        self.preview.enable_inline_edit()
        # 就地编辑接线（样板 = schedule_editor.py 构造期接线）：
        # - 双击提交走 edit_block_committed 信号；
        # - 原生编辑对话框走 _edit_commit_handler 同步确认（返回 False 即保存失败）。
        self.preview.edit_block_committed.connect(self._on_edit_committed)
        self.preview._edit_commit_handler = self._on_edit_committed
        # archify 引用卡「🖼 弹出」→ 主窗查看器窗口（图已内嵌正文，弹出供大图；
        # main_window 缺省时忽略——离屏验证可无宿主构造）
        self.preview.archify_open_requested.connect(self._on_archify_open)
        self.tabs.addTab(self.preview, tr("📄 文档"))
        self.splitter.addWidget(self.tabs)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.setSizes([240, 700])

        self.review = DocumentReviewController(self)
        layout.insertWidget(1, self.review.bar)
        self.file_actions = bind_path_menu(self.file_list,
            lambda point: item.data(Qt.ItemDataRole.UserRole) if (item := self.file_list.itemAt(point)) else '',
            root_path=lambda: self._project_dir, preview=self._open_file, reload=self.refresh_files,
            save=self._save_file, can_save=self._can_save_file,
            changed=lambda _: self.refresh_files(),
            renamed=self._on_document_renamed, deleted=self._on_document_deleted)

        self._show_empty_hint()
        self._on_runner_state(bool(self._ai_runner and self._ai_runner.is_running))

    def confirm_close(self) -> bool:
        """宿主关页前问询：共享编辑器里有未保存修改时逐一确认。"""
        editor = getattr(self, '_editor', None)
        return editor.confirm_close() if editor is not None else True

    def shutdown(self) -> None:
        editor = getattr(self, '_editor', None)
        if editor is not None:
            editor.dispose()

    @property
    def kind(self) -> str:
        return self._kind

    @property
    def docs_dir(self) -> str:
        """本页文档目录：产出目录下的 ``<kind>/``（默认 ``<项目>/output/<kind>/``，项目可改；无项目时空串）"""
        return product_documents_dir(self._project_dir, self._kind)

    # ------------------------------------------------------------------
    # hub 广播接口
    # ------------------------------------------------------------------
    def set_project(self, project_dir: str, project_name: str) -> None:
        """项目切换：自愈目录（双保险）+ 重载文件清单 + 预热 archify 检测"""
        project_dir = os.path.abspath(project_dir) if project_dir else ""
        if os.path.normcase(project_dir) != os.path.normcase(self._project_dir):
            self.file_list.set_scope(os.path.normcase(project_dir))
            self._current_file = ""
            self._pending_scroll = None
            with QSignalBlocker(self.file_list):
                self.file_list.clear()
            if self.ai_output is not None:
                self.tabs.removeTab(self.tabs.indexOf(self.ai_output))
                self.ai_output = None
            if self._editor is not None:
                # 换项目：编辑器内容随旧项目走（未保存项由 confirm_close 把守），「📎 文件」标签撤下
                self._editor.clear()
                self._editor.set_root_path(project_dir)
                self.tabs.removeTab(self.tabs.indexOf(self._editor))
        self._project_dir = project_dir
        self._project_name = project_name or ""
        if self.ai_assistant is not None:
            self.ai_assistant.set_scope((os.path.normcase(project_dir), self._kind))
        self.directory_picker.set_project(project_dir)
        if project_dir and (os.path.normcase(project_dir) in self._ai_outputs
                            or self._ai_output_file().is_file()):
            self._ensure_ai_output()
        self._on_runner_state(bool(self._ai_runner and self._ai_runner.is_running))
        # @OUTPUT/archify 等相对路径按项目根解析 + 预览内部执行 cwd
        self.preview.set_project_path(self._project_dir)
        self._warm_archify()
        if self.docs_dir:
            try:
                os.makedirs(self.docs_dir, exist_ok=True)
            except OSError as e:
                self.log_signal.emit(f"[{self._kind}] 创建文档目录失败: {e}\n")
        self._sync_output_tip()
        self.refresh_files()

    # ------------------------------------------------------------------
    # 产出目录 / 按模板生成（各文档页共用的功能，2026-12-08）
    # ------------------------------------------------------------------
    def _sync_output_tip(self) -> None:
        if self._project_dir:
            self.btn_output_dir.setToolTip('生成文档的保存位置：' + product_output_dir(self._project_dir)
                                           + '\n需求 / 设计 / 产物文档在它下面的同名子目录里；点击更改')
        self.btn_output_dir.setEnabled(bool(self._project_dir))

    def _on_output_dir(self) -> None:
        """📂 产出目录：项目设置，默认 <项目>/output；改了之后各文档页的清单跟着变。"""
        if not self._project_dir:
            return
        path = QFileDialog.getExistingDirectory(self, tr('选择产出目录'), product_output_dir(self._project_dir))
        if not path:
            return
        try:
            save_product_settings(self._project_dir, output_dir=path)
        except (OSError, ValueError) as problem:
            self._report_ai_status('产出目录未保存：' + str(problem))
            return
        self._on_output_dir_changed(self._project_dir)

    def _on_output_dir_changed(self, project) -> None:
        if project == self._project_dir:
            self._sync_output_tip()
            self.refresh_files()
            self.directories_changed.emit(project)

    def _on_excel(self):
        from core.documents.excel_import import EXCEL_EXTENSIONS
        path = self._current_file
        self.excel_import_requested.emit(path if path.lower().endswith(EXCEL_EXTENSIONS) else '', False)

    def _on_template_generate(self) -> None:
        """📑 按模板生成：对话框定下任务清单（多个模板 → 多个文件），AI 协助窗口给参数和补充要求。

        两步里任何一步取消都不发任务。生成的新文件放产出目录，清单里直接能看到。
        """
        if not self._project_dir or self._ai_runner is None or self.ai_assistant is None:
            return
        from ui.components.template_generate_dialog import TemplateGenerateDialog
        dialog = TemplateGenerateDialog(self._project_dir, self)
        dialog.output_dir_changed.connect(self._on_output_dir_changed)
        if dialog.exec() != QDialog.DialogCode.Accepted or not dialog.jobs():
            return
        jobs, requirement, project = dialog.jobs(), dialog.instruction(), self._project_dir

        def confirmed(text, permission, options):
            if self._project_dir == project:
                self._run_template_jobs(jobs, combine_instruction(requirement, text), permission, options)

        self.ai_assistant.request_execution(f'按模板生成文件 · {len(jobs)} 个', confirmed)

    def _run_template_jobs(self, jobs, instruction: str, permission_mode: str, run_options: dict) -> None:
        if not instruction.strip():
            self._report_ai_status('请填写任务要求（按模板生成对话框里，或 AI 协助窗口里）。')
            return
        if not run_template_jobs(self, jobs, instruction, permission_mode, run_options):
            self._report_ai_status('模板任务没有启动，请稍后再试。')

    # ------------------------------------------------------------------
    # 文件清单
    # ------------------------------------------------------------------
    def refresh_files(self, keep: str = "", *, select_generated=False) -> None:
        """Refresh the open file; load only the selected directory levels in the pool."""
        if keep and not os.path.isabs(keep):
            keep = os.path.join(self.docs_dir, keep)
        if self._current_file:
            self._open_file(self._current_file)
        self._scan_current_file = self._current_file
        self._select_generated = select_generated
        directories = self.directory_picker.refresh()
        self._loading_files = bool(self._project_dir and directories != ())
        self.count_label.setText(tr('正在加载文档…') if self._loading_files else '')
        if self._loading_files:
            self.status_changed.emit('正在加载文档…')
        if not self._current_file and not self.file_list.count():
            self._show_empty_hint()
        self._document_loader.load(self._project_dir, self._kind, keep, directories=directories)

    def _on_directories_changed(self, project_dir):
        if project_dir == self._project_dir:
            self.refresh_files()
            self.directories_changed.emit(project_dir)

    def _apply_files(self, entries, keep=''):
        self._loading_files = False
        if self._current_file != self._scan_current_file:
            keep = self._current_file  # A user selection made during scanning wins.
        keep = keep or self._current_file
        if not keep and self._select_generated:
            keep = next((entry.path for entry in entries if entry.generated), '')
        if not keep and self._kind == "design" and self.docs_dir:
            keep = os.path.join(self.docs_dir, DESIGN_FILENAME)
        select_row = -1
        with QSignalBlocker(self.file_list):
            self.file_list.clear()
            for entry in entries:
                full = entry.path
                heading = entry.heading
                ts = datetime.fromtimestamp(entry.modified_at, timezone.utc).astimezone().strftime("%Y-%m-%d %H:%M:%S")
                sub = " · ".join(x for x in (heading, relative_time(ts)) if x)
                name = os.path.basename(full)
                item = QListWidgetItem(f'【生成文档】 {name}' if entry.generated else name)
                item.setData(Qt.ItemDataRole.UserRole, full)
                item.setData(Qt.ItemDataRole.UserRole + 1, entry.generated)
                item.setData(Qt.ItemDataRole.UserRole + 2, f'{entry.name} · {sub}' if sub else entry.name)
                item.setToolTip(full)
                # Office/PDF 行：可选中打开（共享编辑器），不可勾选进 AI 批
                self.file_list.addItem(item, checkable=not is_editable_document(full))
                if keep and os.path.normcase(full) == os.path.normcase(keep):
                    select_row = self.file_list.count() - 1
            self.file_list.set_preview_item(self.file_list.item(select_row) if select_row >= 0 else None)

        self.file_list.finish_reload()
        self.count_label.setText(f"{len(entries)} 篇文档" if entries else tr('暂无文档'))
        self.status_changed.emit(
            f"{self.KIND_TITLES.get(self._kind, self._kind)}：{len(entries)} 篇文档"
        )

        if select_row >= 0:
            if self.file_list.item(select_row).data(Qt.ItemDataRole.UserRole) != self._current_file:
                self._on_file_selected(select_row)
        else:
            self._current_file = ""
            self._pending_scroll = None
            self._show_empty_hint()

    def _on_files_failed(self, error):
        self._loading_files = False
        self.count_label.setText(tr('加载文档失败'))
        self.status_changed.emit('加载文档失败，请检查目录后重试')
        self.log_signal.emit(f'加载文档失败: {error}\n')
        if not self._current_file:
            self.preview.set_markdown('*加载文档失败，请检查所选目录后重试*')

    def _show_empty_hint(self) -> None:
        """未选项目 / 未选文件时的空态提示"""
        set_preview_document(self.preview, '')
        self.review.load(self._project_dir, '', '', intermediate=False)
        if not self._project_dir:
            self.preview.set_markdown("*请先在上方选择项目*")
        elif self._loading_files and not self.file_list.count():
            self.preview.set_markdown('*正在加载文档…*')
        elif not self._current_file:
            self.preview.set_markdown(
                "*请在左侧选择要打开的文档*" if self.file_list.count() else
                '*点击左侧「选择目录…」添加文档目录；仅加载选中目录当前层的 .md 与 Office/PDF 文档。*'
            )

    def _on_file_selected(self, row: int) -> None:
        item = self.file_list.item(row)
        if item is None:
            self._current_file = ""
            self._show_empty_hint()
            return
        self._open_file(item.data(Qt.ItemDataRole.UserRole))

    def _open_file(self, path: str) -> None:
        """按后缀分流：Office/PDF 进「📎 文件」共享编辑器；Markdown 留在预览。"""
        if is_editable_document(path):
            self._open_editable_document(path)
            return
        try:
            text = read_markdown_file(path)
        except (OSError, UnicodeError) as e:
            self.log_signal.emit(f"打开文档失败 {path}: {e}\n")
            self._current_file = ""
            self._show_empty_hint()
            return
        self._current_file = path
        row = next((row for row in range(self.file_list.count())
                    if self.file_list.item(row).data(Qt.ItemDataRole.UserRole) == path), -1)
        with QSignalBlocker(self.file_list):
            self.file_list.set_preview_item(self.file_list.item(row) if row >= 0 else None)
        set_preview_document(self.preview, path)
        # 就地编辑提交后的重开会带上待恢复滚动位（用一次即清）
        restore = self._pending_scroll
        self._pending_scroll = None
        self.preview.set_markdown(text, restore_scroll=restore)
        self.review.load(self._project_dir, path, text, intermediate=False)
        self.tabs.setTabToolTip(0, path)
        self.tabs.setCurrentWidget(self.preview)

    def _open_editable_document(self, path: str) -> None:
        """Office/PDF 文档：懒建共享编辑器（FileEditorHost）打开并切到「📎 文件」。"""
        path = os.path.normpath(os.path.abspath(path))
        self._current_file = path
        row = next((row for row in range(self.file_list.count())
                    if os.path.normcase(self.file_list.item(row).data(Qt.ItemDataRole.UserRole))
                    == os.path.normcase(path)), -1)
        with QSignalBlocker(self.file_list):
            self.file_list.set_preview_item(self.file_list.item(row) if row >= 0 else None)
        # Markdown 预览与该二进制文档解除绑定；PDF 评审无中间形态（清空上下文），
        # Office 三件套随后由 _load_review_intermediate 载入中间副本供评审。
        set_preview_document(self.preview, '')
        self.review.load(self._project_dir, '', '', intermediate=False)
        editor = self._ensure_editor()
        editor.open_file(path)
        self.tabs.setCurrentWidget(editor)
        if is_office_document(path):
            self._load_review_intermediate(path)

    def _load_review_intermediate(self, path: str) -> None:
        """Office 文档的评审中间副本：后台解析 → 📄 预览页展示（评审模式点行加意见）。

        副本由字段清单渲染（每块一个稳定 id），意见仍落盘在源文件名下；AI 处理
        经 run_file_edit 的 Office 分支生成「*-修订-*」副本，源文件不动。构建失败
        只提示（Office 编辑视图不受影响，评审暂不可用）。
        """
        from core.documents.review_intermediate import build_intermediate
        def work():
            return build_intermediate(path)
        def done(result):
            text, _template = result
            if self._project_dir and self._current_file == path:
                self.preview.set_markdown(text)
                self.review.load(self._project_dir, path, text, intermediate=True)
        def failed(error):
            self._report_ai_status(f"评审副本生成失败（{path}）：{error}；Office 评审暂不可用")
        self._review_copy_worker = run_cpu(work, done, failed)

    def _ensure_editor(self):
        """惰性创建「📎 文件」共享编辑器标签（Office/PDF 首次打开时建）。"""
        if self._editor is None:
            self._editor = self._editor_factory()
            self._editor.message.connect(self._report_ai_status)
            self._editor.saved.connect(lambda _path: self.refresh_files(keep=self._current_file))
            self._editor.set_root_path(self._project_dir)
        if self.tabs.indexOf(self._editor) < 0:
            self.tabs.addTab(self._editor, tr('📎 文件'))
        return self._editor

    def _open_linked_file(self, target):
        """预览内本地链接分流：Office/PDF 进共享编辑器；其余返回 False 落回默认链接页。"""
        path = target.toLocalFile() if target.isLocalFile() else ''
        if path and is_editable_document(path):
            self._open_file(path)
            return None
        return False

    def _save_file(self, path: str) -> None:
        """右键保存：Office/PDF 交共享编辑器；Markdown 走预览就地编辑提交。"""
        if is_editable_document(path):
            editor = getattr(self, '_editor', None)
            if editor is not None:
                editor.save_file(path)
            return
        self._save_preview(path)

    def _can_save_file(self, path: str) -> bool:
        if is_editable_document(path):
            editor = getattr(self, '_editor', None)
            return bool(editor and editor.can_save(path))
        return path == self._current_file

    def _save_preview(self, path):
        if path == self._current_file and (web := getattr(self.preview, 'web', None)) is not None:
            web.page().runJavaScript('if(typeof __wbEditBackup!=="undefined") Object.keys(__wbEditBackup).forEach(wbCommitEdit);')

    def _on_document_renamed(self, old, new):
        from pathlib import Path
        from core.documents.reviews import DocumentReviewStore
        current = Path(self._current_file) if self._current_file else None
        self.file_list.retarget(old, new)
        if current and current.is_relative_to(old):
            self._current_file = str(Path(new) / current.relative_to(old))
        if self._editor is not None:
            self._editor.path_renamed(old, new)
        try:
            DocumentReviewStore(self._project_dir).rename_path(old, new)
        except (OSError, ValueError, KeyError, TypeError) as error:
            self._report_ai_status('文件已重命名，评审记录迁移失败：' + str(error))
        self.refresh_files(keep=self._current_file)

    def _on_document_deleted(self, path):
        if self._editor is not None:
            self._editor.path_deleted(path)
        self.refresh_files()

    # ------------------------------------------------------------------
    # 新建
    # ------------------------------------------------------------------
    def _on_new_doc(self) -> None:
        if not self.docs_dir:
            self.log_signal.emit(f"[{self._kind}] 请先选择项目再新建文档\n")
            return
        directories = self.directory_picker.refresh()
        if not directories:
            self.directory_picker.choose()
            directories = self.directory_picker.refresh()
        if not directories:
            return
        directory = os.path.dirname(self._current_file) if self._current_file else ''
        if directory not in directories:
            directory = directories[0]
            if len(directories) > 1:
                directory, accepted = choose_item(self, tr('新建文档'), tr('保存到目录：'), list(directories))
                if not accepted:
                    return
        title, ok = QInputDialog.getText(
            self, tr("新建文档"), tr("文档标题："), text="新文档"
        )
        if not ok:
            return
        title = title.strip() or "新文档"
        try:
            path = create_markdown_document(directory, title, f"# {title}\n")
        except OSError as e:
            self.log_signal.emit(f"新建文档失败: {e}\n")
            return
        self.log_signal.emit(f"[{self._kind}] 已新建 {os.path.basename(path)}\n")
        self.refresh_files(keep=path)

    def _on_archify_open(self, path: str) -> None:
        """archify 引用卡「🖼 弹出」：交主窗惰性单例查看器打开。"""
        if self._main_window is None:
            return
        self._main_window.open_archify_viewer(path)

    # ------------------------------------------------------------------
    # AI 生成（_products 轻量 workspace，三页共享单飞）
    # ------------------------------------------------------------------
    def _report_ai_status(self, message: str) -> None:
        """AI 操作提示同时显示在本页和日志；工作产出页不显示 Log Dock。"""
        self.status_changed.emit(message.strip())
        self.log_signal.emit(f"[{self._kind}] {message.strip()}\n")

    def _warm_archify(self) -> None:
        """后台预热 archify 检测缓存（首查含子进程，勿在 UI 线程盲调）。

        只预热一次（全局缓存）；``_on_generate`` 只读 ``cached_status()``，
        未预热返回 None → 提示词按未就绪降级，绝不阻塞。
        """
        if self._ai_runner is None or self._archify_warmed:
            return
        self._archify_warmed = True
        self._archify_worker = run_cpu(archify_status,
                                       lambda _s: None, lambda _e: None)

    def _ai_output_file(self):
        return Path(self._project_dir) / '.worknode' / 'ai_out' / 'products' / (self._kind + '.md')

    def _ensure_ai_output(self):
        """Restore this project's saved output, retaining an immutable target for active runs.

        输出页只读——勿 ``enable_inline_edit``（生成结果不是就地编辑对象）。
        """
        return ensure_ai_output(self, MarkdownPreview)

    def _sync_ai_choices(self) -> None:
        """悬浮窗每次弹出推当前项目配置（模型候选 + 预设清单）。

        样板 = ``start_work._sync_ai_window_choices``；项目未选/空目录回默认
        配置（``load_config`` 缺文件本就回默认，这里再防一手空串目录）。
        """
        sync_assistant_choices(self)

    def _on_ai(self) -> None:
        """One AI entry for named files, checked batches, or default generation."""
        self._on_generate()

    def _on_generate(self) -> None:
        """✨ AI 生成：弹既有「AI 协助」悬浮窗收集描述与 AI 参数。

        用户原话「直接使用开始工作界面的那个『AI 协助』弹窗，没必要自己
        设计。我还需要配置 AI 参数」——``request_execution`` 借 AIAssistant
        的悬浮窗（模型/思考深度/预设/权限多选齐全）；取消/关窗零副作用
        （callback 被清，不发 run）；「发送」才走 ``_on_generate_confirmed``。
        设计页先在 log 落一行需求注入状态（告诉用户还要不要指路）。
        """
        if not self._project_dir:
            self._report_ai_status("请先在上方选择项目再生成")
            return
        runner = self._ai_runner
        if runner is None or self.ai_assistant is None:
            return
        if self._kind == "design":
            self._report_ai_status(requirements_summary(self._project_dir))
        title = self.KIND_TITLES.get(self._kind, self._kind)
        project = self._project_dir
        def confirmed(text, permission, options):
            if self._project_dir == project:
                self._on_generate_confirmed(text, permission, options)
        self.ai_assistant.request_execution(f"{title} · 文件任务", confirmed)

    def _open_ai_config(self):
        if not self._project_dir or self._main_window is None:
            return
        project = self._project_dir
        self._main_window.open_project_ai_config(project, parent=self)
        if self._project_dir == project:
            self._sync_ai_choices()
            self.refresh_files()

    def _on_generate_confirmed(self, text: str, permission_mode: str,
                               run_options: dict) -> None:
        """悬浮窗「发送」回调：合并 AI 参数（弹窗显式 > 预设 > 项目配置，
        语义对齐 ``start_work._dispatch_ai_run``）→ 装配提示词 → 发 run。"""
        runner = self._ai_runner
        if runner is None or not self._project_dir:
            return

        files = self.file_list.checked_paths()
        if files:
            run_file_edit(self, text, permission_mode, run_options, files=files,
                          current_file=self._current_file, on_finished=lambda: self.refresh_files(keep=self._current_file))
            return
        title = self.KIND_TITLES.get(self._kind, self._kind)
        prompt = build_doc_prompt(self._kind, self._project_dir,
                                  self._project_name,
                                  archify=cached_status(), user_note=text or "", current_file=self._current_file)
        origin_project = self._project_dir

        def finished(code: int, error_text: str = "") -> None:
            if self._project_dir != origin_project:
                return
            # 收尾统一动作：刷新文件清单（生成可能新增/更新多篇文档）
            keep = self._current_file
            self.refresh_files(keep=keep, select_generated=not keep)
            note = f"{'文件任务' if text.strip() else 'AI 生成'}结束（code {code}）"
            if error_text:
                note += f": {error_text}"
            self._report_ai_status(note)

        run_document_ai(self, prompt, f'{title} 文件任务' if text.strip() else f'{title} 生成', permission_mode, run_options, finished)

    def _on_stop(self) -> None:
        """⏹ 停止：非阻塞（后台线程 stop_claude；按钮态由 finished 回调复位）"""
        if self._ai_runner is not None:
            self._ai_runner.stop()

    def _on_runner_state(self, running: bool) -> None:
        """项目上下文和共享 runner 共同决定生成/停止按钮状态。"""
        prune_ai_outputs(self)
        self.btn_ai_config.setEnabled(bool(self._project_dir and self._main_window))
        self._sync_ai_action()
        self.btn_stop.setEnabled(running)
        if (review := getattr(self, 'review', None)) is not None:
            review.sync_state()

    def _sync_ai_action(self) -> None:
        running = bool(self._ai_runner and self._ai_runner.is_running)
        review = getattr(self, 'review', None)
        count = len(review.comments) if review and review.path else 0
        files = self.file_list.checked_paths()
        self.btn_generate.setEnabled(bool(self._project_dir and self._ai_runner))
        self.btn_templates.setEnabled(bool(self._project_dir and self._ai_runner))
        self.btn_templates.setToolTip(
            tr('请先在上方选择项目') if not self._project_dir else
            tr('参考一个或多个模板文件，一次生成多个文件；新文件放产出目录，生成后出现在左侧清单里'))
        self.btn_generate.setToolTip(
            tr('请先在上方选择项目') if not self._project_dir else
            '打开 AI 协助追加任务，当前执行继续；停止请使用独立的停止按钮' if running else
            f'修改勾选的 {len(files)} 个文件；填写批量修改要求，无需评审。当前文件 {count} 条评审意见仅供参考。' if files else
            '直接指定要修改的文件和要求，或先在列表勾选多个文件；无需评审。未指定任务时按本页默认规则生成。'
        )

    # ------------------------------------------------------------------
    # 就地编辑提交（文件直写，绝不盲写）
    # ------------------------------------------------------------------
    def _on_edit_committed(self, idx: str, value: str, scroll: str):
        """双击就地编辑提交：重读盘 → 按 kind 定位 → 写回 → 重渲。

        返回 False = 保存失败（原生对话框路径据此提示；信号路径忽略返回值）。
        """
        entry = self.preview.editable_source(int(idx) if idx.isdigit() else -1)
        if entry is None:
            return self._commit_failed(idx, "未找到编辑块登记（页面可能已重渲）")
        if not self._current_file:
            return self._commit_failed(idx, "没有打开的文档（请先在左侧选择文档）")

        try:
            with open(self._current_file, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            return self._commit_failed(idx, f"读取文档失败: {e}")

        try:
            updated = replace_editable_block(text,entry,value)
        except ValueError as error:
            return self._commit_failed(idx,str(error))
        try:
            with open(self._current_file, "w", encoding="utf-8", newline="") as f:
                f.write(updated)
        except OSError as e:
            return self._commit_failed(idx, f"写入文档失败: {e}")

        # 成功：经 refresh_files 重开文件重渲（带回滚动位）+ mtime 排序刷新，
        # 选中保持在当前文件；页面端提交成功默认收起 textarea（仅失败才保留）。
        self._pending_scroll = self.preview.decode_scroll_restore(scroll)
        self.refresh_files(keep=self._current_file)
        return True

    def _commit_failed(self, idx: str, reason: str) -> bool:
        """保存失败统一收口：响铃 + log + 页面保留 textarea，绝不盲写"""
        QApplication.beep()
        self.log_signal.emit(f"⚠️ 文档就地编辑未写入：{reason}\n")
        self.preview.inline_edit_commit_failed(idx)
        return False
