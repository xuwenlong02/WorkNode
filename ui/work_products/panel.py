"""工作产出 hub：项目选择、文档、代码理解和动画讲解入口。

- 顶栏：项目 combo（选择项目）+ 🔄 刷新 + 状态行（``#mutedText`` 主题化）+ 评审模式 + 产出文档同步
  （「自动同步」开关 / 🔄 立即同步 / 📜 同步记录，见 ``ui/work_products/output_sync.py``）；
- 首页：多行 ``DocEntryCard``，文件列表留在各文档子页内；
- 子页 slot：每页「← 返回」+ 标题 + 懒构造的子页（``_ensure_page`` 首入才建，
  控制构造期 WebEngine 数）；
- ``set_workspace`` 跟随开始工作的当前项目，手选项目作为后备；
- ``_apply_project_selection`` 对已构造子页广播 ``set_project``，
  懒构造页首入时用当前上下文补喂。
"""

from ui.i18n import bind, tr
import os
from collections import Counter
from pathlib import Path

from PyQt6.QtCore import QEvent, QSignalBlocker, Qt, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import load_settings
from core.project.project_registry import project_entries
from ui.components.doc_entry_card import DocEntryCard
from ui.widgets.scroll_wrap import wrap_scroll
from ui.work_products.ai_runner import ProductsAIRunner
from ui.work_products.artifacts_page import ArtifactsPage
from ui.work_products.doc_page import DocPageWidget
from ui.work_products.vertical_reader import VerticalReader
from ui.work_products.display import ProductsDisplay
from ui.work_products.display_controls import DisplayControls
from ui.work_products.output_sync import OutputSyncController
from ui.work_products.review_workspace import ReviewWorkspace

# 页定义: (kind, 图标, 标题, 描述)
# 2026-12-08 用户要求去掉「按模板生成文件」页：它变成各文档页共用的「📑 按模板生成」
# （ui/components/template_generate_dialog.py），一次可选多个模板、生成多个文件。
PAGE_DEFS = [
    ("requirements", "📋", "需求概要设计", "需求规格 · 用户故事 · 业务流程图"),
    ("design", "📐", "开发设计文档", "模块划分 · 接口契约 · 时序与数据模型"),
    ("artifacts", "📦", "开发产物", "变更清单 · PR 记录 · 运行产出"),
    ("code_map", "🗺️", "代码理解", "AI 分层架构 · 按粒度缩放 · 数据走向"),
    ("animation", "🎬", "动画讲解", "指定功能点 · 手绘配音视频 · Token 消耗 · 直接播放"),
    ("promo", "🎞️", "宣传视频", "输入提示词 · AI 分镜 · 配音字幕 · 导出 MP4"),
    ("excel", "📊", "Excel 导入", "本地或在线表格 · 筛选后导入 Markdown"),
]
DOCUMENT_KINDS = ('requirements', 'design', 'artifacts')


def _project_key(path):
    return os.path.normcase(os.path.realpath(path)) if path else ''


class WorkProductsPanel(QWidget):
    """工作产出面板（薄 hub）"""

    log_signal = pyqtSignal(str)

    def __init__(self, main_window=None, parent=None):
        super().__init__(parent)
        self._main_window = main_window  # 阶段 5 消费（archify 查看器路由）
        self._current_project = ""
        self._current_project_dir = ""
        self._workspace_dir = ''
        self._user_project_dir = ''
        self._pages: dict[str, QWidget] = {}
        self._page_bodies: dict[str, QWidget] = {}
        # 三页共用一份 AI 生成运行器（"_products" 单 key 单飞互斥）
        self.ai_runner = ProductsAIRunner(main_window)
        self.vertical_reader = VerticalReader(self)
        self._setup_ui()
        self.display = ProductsDisplay(self)
        self.display_controls = DisplayControls(self)
        self.ai_runner.reviews_changed.connect(self._reviews_changed)

    # ------------------------------------------------------------------
    # UI 组装
    # ------------------------------------------------------------------
    def _setup_ui(self) -> None:
        content = QWidget()
        self._content = content
        main_layout = QVBoxLayout(content)
        main_layout.setSpacing(12)
        main_layout.setContentsMargins(12, 12, 12, 12)

        # 顶栏：项目选择 + 刷新 + 状态（原文案与控件参数保留）
        self.project_header = QWidget()
        top_layout = QHBoxLayout(self.project_header)
        top_layout.setContentsMargins(0,0,0,0)
        top_layout.setSpacing(8)
        top_layout.addWidget(bind(QLabel(), "项目:"))

        self.project_combo = ChoiceBox()
        self.project_combo.setMinimumWidth(250)
        bind(self.project_combo, "选择项目...", 'placeholderText')
        bind(self.project_combo, '优先跟随工作台的当前项目，也可临时选择其他项目查看', 'toolTip')
        self.project_combo.currentIndexChanged.connect(self._on_project_selected)
        self.project_combo.activated.connect(self._remember_project_choice)
        top_layout.addWidget(self.project_combo)

        refresh_btn = bind(QPushButton(), "🔄 刷新")
        bind(refresh_btn, "重新加载项目列表", 'toolTip')
        refresh_btn.clicked.connect(self._load_projects)
        top_layout.addWidget(refresh_btn)

        self.btn_review = bind(QPushButton(), '评审模式')
        self.btn_review.setCheckable(True)
        self.btn_review.setToolTip(tr('所有工作产出页面共用文件评审、AI 结论与人工验收'))
        self.btn_review.toggled.connect(self._toggle_review)
        top_layout.addWidget(self.btn_review)

        self.status_label = QLabel(tr("请选择项目"))
        self.status_label.setObjectName("mutedText")
        self.status_label.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        top_layout.addWidget(self.status_label, 1)

        # 产出文档同步（2026-12-08）：AI 改了项目代码后，自动把产出目录下的 Markdown 文档更新到最新。
        # 文字按钮只留开关；动作做成图标，名字在悬浮提示里——顶栏一行放不下更多字。
        self.output_sync = OutputSyncController(lambda: self.ai_runner, self)
        self.output_sync.status.connect(self._on_sync_status)
        self.output_sync.settings_changed.connect(self._on_sync_settings)
        self.btn_auto_sync = bind(QPushButton(), "自动同步")
        self.btn_auto_sync.setCheckable(True)
        self.btn_auto_sync.setToolTip(tr('AI 改了项目代码之后，自动按代码现状更新产出目录下的 Markdown 文档'
                                      '（每次同步是一次 AI 运行，会消耗 token）；点击开关'))
        self.btn_auto_sync.toggled.connect(self._on_auto_sync_toggled)
        top_layout.addWidget(self.btn_auto_sync)
        self.btn_sync_now = QPushButton("🔄")
        self.btn_sync_now.setToolTip(tr('同步产出文档：现在就按代码现状更新产出目录下的 Markdown 文档'))
        self.btn_sync_now.clicked.connect(self._on_sync_now)
        top_layout.addWidget(self.btn_sync_now)
        self.btn_sync_log = QPushButton("📜")
        self.btn_sync_log.setToolTip(tr('同步记录：查看每次产出文档同步的触发原因和结论'))
        self.btn_sync_log.clicked.connect(self._on_sync_log)
        top_layout.addWidget(self.btn_sync_log)
        # 这三个控件要挤进顶栏右边剩下的位置：顶栏一旦比文档页还宽，整页跟着变宽
        #（阅读模式要藏起顶栏才收得窄）。只收紧内边距，颜色仍走主题。
        for button in (self.btn_auto_sync, self.btn_sync_now, self.btn_sync_log):
            button.setStyleSheet('QPushButton { padding: 6px 8px; }')
        self._sync_auto_sync_button()

        top_layout.addStretch()
        main_layout.addWidget(self.project_header)

        # 页栈：卡片页 + 懒加载的功能页
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_cards_page())

        self._page_indices: dict[str, int] = {}
        for kind, _icon, title, _desc in PAGE_DEFS:
            slot, body = self._build_page_slot(title)
            self._page_indices[kind] = self.stack.addWidget(slot)
            self._page_bodies[kind] = body
        self.stack.currentChanged.connect(self._size_current_page)
        self._size_current_page(self.stack.currentIndex())

        self.review_workspace = ReviewWorkspace()
        self.review_workspace.changed.connect(self._reviews_changed)
        self.review_workspace.analyze_requested.connect(self._start_review_task)
        self.review_workspace.exit_requested.connect(lambda: self.btn_review.setChecked(False))
        self.review_workspace.jump_requested.connect(self._jump_to_review)
        self.review_workspace.setFixedWidth(360)
        self.review_workspace.hide()
        main_layout.addWidget(self.stack, 1)

        # 滚动包装（与拆分前一致的整页滚动）
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        self.scroll = wrap_scroll(content)
        self.scroll.viewport().installEventFilter(self)
        outer.addWidget(self.scroll, 1)
        outer.addWidget(self.review_workspace)

    def _size_current_page(self, current):
        # 隐藏的入口卡片或视频页不能撑高正在阅读的文档，导致滚动条挤占列宽。
        for index in range(self.stack.count()):
            policy = QSizePolicy.Policy.Preferred if index == current else QSizePolicy.Policy.Ignored
            self.stack.widget(index).setSizePolicy(policy, policy)
        self.stack.updateGeometry()

    def _build_cards_page(self) -> QWidget:
        """卡片入口页：随可用宽度排列，铺满模式等宽伸展。"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 16, 24, 24)
        layout.setSpacing(16)

        title = bind(QLabel(), "工作产出")
        title.setObjectName("pickerTitle")
        layout.addWidget(title)

        hint = bind(QLabel(), '优先跟随工作台的当前项目，也可临时选择其他项目查看')
        hint.setWordWrap(True)
        hint.setObjectName("mutedText")
        layout.addWidget(hint)

        self.cards_page = page
        self.cards_grid = QGridLayout()
        self.cards_grid.setSpacing(12)
        self.cards = []
        self._cards_layout_key = None
        for index, (kind, icon, card_title, desc) in enumerate(PAGE_DEFS):
            card = DocEntryCard(icon, card_title, desc)
            card.clicked.connect(lambda k=kind: self._enter_page(k))
            self.cards.append(card)
            self.cards_grid.addWidget(card, index//3, index%3)
        layout.addLayout(self.cards_grid)
        layout.addStretch(1)
        return page

    def _layout_cards(self):
        if not hasattr(self, 'scroll'):
            return
        fill = self.display.fill if hasattr(self, 'display') else True
        margins = self.cards_page.layout().contentsMargins()
        outer = self._content.layout().contentsMargins()
        width = self.scroll.viewport().width() - margins.left() - margins.right() - outer.left() - outer.right()
        spacing = self.cards_grid.spacing()
        columns = max(1, min(3, (width + spacing) // (DocEntryCard.CARD_WIDTH + spacing)))
        key = columns, fill
        if key == self._cards_layout_key:
            return
        self._cards_layout_key = key
        while self.cards_grid.count():
            self.cards_grid.takeAt(0)
        for column in range(4):
            self.cards_grid.setColumnStretch(column, 1 if fill and column < columns else 0)
        if not fill:
            self.cards_grid.setColumnStretch(columns, 1)
        for index, card in enumerate(self.cards):
            card.set_fill_width(fill)
            alignment = Qt.AlignmentFlag(0) if fill else Qt.AlignmentFlag.AlignLeft
            self.cards_grid.addWidget(card, index // columns, index % columns, alignment)

    def eventFilter(self, watched, event):
        if hasattr(self, 'scroll') and watched is self.scroll.viewport() and event.type() == QEvent.Type.Resize:
            self._layout_cards()
        return super().eventFilter(watched, event)

    def _toggle_vertical(self, enabled):
        if enabled:
            self._expand_file_view(self._current_viewer())
        else:
            self.restore_file_view()

    def _current_viewer(self):
        return self._pages.get(next((kind for kind, index in self._page_indices.items()
                                    if index == self.stack.currentIndex()), ''))

    def _display_target(self):
        viewer = self._current_viewer()
        if viewer is None:
            return self.stack.currentWidget()
        if isinstance(viewer, ArtifactsPage):
            viewer = viewer.tabs.currentWidget()
        if isinstance(viewer, DocPageWidget):
            return viewer.tabs.currentWidget()
        tabs = getattr(viewer, 'tabs', None)
        return tabs.currentWidget() if tabs is not None else viewer

    def _build_page_slot(self, title: str):
        """子页 slot：返回按钮行 + 懒构造子页容器"""
        slot = QWidget()
        slot_layout = QVBoxLayout(slot)
        slot_layout.setContentsMargins(0, 0, 0, 0)
        slot_layout.setSpacing(8)

        slot.header = QWidget()
        head = QHBoxLayout(slot.header)
        head.setContentsMargins(0,0,0,0)
        head.setSpacing(8)
        back_btn = bind(QPushButton(), "← 返回")
        back_btn.clicked.connect(self._show_cards)
        head.addWidget(back_btn)

        page_title = bind(QLabel(), title)
        page_title.setObjectName("pickerTitle")
        head.addWidget(page_title)
        head.addStretch()
        slot_layout.addWidget(slot.header)

        body = QWidget()
        body_layout = QVBoxLayout(body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        slot_layout.addWidget(body, 1)
        return slot, body

    # ------------------------------------------------------------------
    # 页路由
    # ------------------------------------------------------------------
    def _show_cards(self) -> None:
        """返回卡片入口页"""
        self.restore_file_view()
        self.stack.setCurrentIndex(0)
        self.scroll.verticalScrollBar().setValue(0)
        self._sync_review_target()

    def _enter_page(self, kind: str) -> None:
        """进入指定子页（懒构造）"""
        self.restore_file_view()
        existing = kind in self._pages
        page = self._ensure_page(kind)
        self.stack.setCurrentIndex(self._page_indices[kind])
        self.scroll.verticalScrollBar().setValue(0)
        self._sync_review_target()
        if existing and (refresh := getattr(page, 'refresh_files', None)):
            refresh()

    def _open_excel(self, path, online=False):
        self._enter_page('excel')
        page = self._pages['excel']
        if online:
            page.open_online()
        elif path:
            page.open_file(path)
        else:
            page.choose_file()

    def _view_imported(self, path):
        if not path or not self._current_project_dir:
            return
        self._enter_page('artifacts')
        artifacts = self._pages['artifacts']
        artifacts.tabs.setCurrentWidget(artifacts.doc_page)
        artifacts.doc_page._open_file(path)
        self._sync_review_target()

    def _ensure_page(self, kind: str) -> QWidget:
        """懒构造子页：首入才建，已构造直接返回"""
        if kind in self._pages:
            return self._pages[kind]

        if kind == 'excel':
            from .excel_page import ExcelImportPage
            page = ExcelImportPage()
            page.imported.connect(lambda _path: self._refresh_directory_pages(self._current_project_dir, page))
            page.view_document.connect(self._view_imported)
        elif kind == 'animation':
            from .animation_page import AnimationPage
            page = AnimationPage(main_window=self._main_window)
            page.check_environment()
        elif kind == 'promo':
            from .promo_page import PromoPage
            page = PromoPage(main_window=self._main_window)
        elif kind == 'code_map':
            from .code_map_page import CodeMapPage
            page = CodeMapPage(main_window=self._main_window, ai_runner=self.ai_runner)
        elif kind == "artifacts":
            page: QWidget = ArtifactsPage(main_window=self._main_window,
                                          ai_runner=self.ai_runner)
        else:
            page = DocPageWidget(kind, main_window=self._main_window,
                                 ai_runner=self.ai_runner)

        # 信号接线：日志上抛；状态行回写（有该信号的页才接）
        page_log = getattr(page, "log_signal", None)
        if page_log is not None:
            page_log.connect(self.log_signal.emit)
        page_status = getattr(page, "status_changed", None)
        if page_status is not None:
            page_status.connect(self.status_label.setText)
        changed = getattr(page, 'directories_changed', None)
        if changed is not None:
            changed.connect(lambda project, origin=page: self._refresh_directory_pages(project, origin))

        self._page_bodies[kind].layout().addWidget(page, 1)
        self._pages[kind] = page
        document_page = page.doc_page if isinstance(page, ArtifactsPage) else page
        if isinstance(document_page, DocPageWidget):
            document_page.excel_import_requested.connect(self._open_excel)
        review = getattr(document_page, 'review', None)
        if review is not None:
            review.bar.hide()
            review.mode.setChecked(self.btn_review.isChecked())
            review.changed.connect(self._reviews_changed)
            # 评审条藏在这里了：评审模式没在正文上生效的原因改在右侧评审列表上方显示
            review.status_changed.connect(self._sync_overlay_problem)
            review.document_changed.connect(lambda path, owner=page: self._review_target_changed(owner, path))
        editor = getattr(page, 'editor', None)
        if editor is not None:
            editor.active_file_changed.connect(lambda path, owner=page: self._review_target_changed(owner, path))
        signal = getattr(page, 'review_file_changed', None)
        if signal is not None:
            signal.connect(lambda path, owner=page: self._review_target_changed(owner, path))
        if tabs := getattr(page, 'tabs', None):
            tabs.currentChanged.connect(lambda _index: self._sync_review_target())
        # 已选项目时用当前上下文补喂
        if self._current_project_dir or self._current_project:
            page.set_project(self._current_project_dir, self._current_project)
        return page

    def _toggle_review(self, enabled):
        self.btn_review.setText(tr('退出评审') if enabled else tr('评审模式'))
        self.review_workspace.setVisible(enabled)
        for root in self._pages.values():
            page = root.doc_page if isinstance(root, ArtifactsPage) else root
            if review := getattr(page, 'review', None):
                review.mode.setChecked(enabled)
        if enabled:
            self.review_workspace.refresh()
            self._sync_review_target()
        self._sync_overlay_problem()
        self._layout_cards()

    def _sync_overlay_problem(self):
        """评审模式开着却没法在正文上点击时，原因显示在右侧列表上方。

        各文档页自带的评审条在 hub 里是藏着的（review.bar.hide()），页面还在加载、
        评审脚本出错、或用户停在「📎 文件」页时，用户只会看到「点了没反应」。"""
        page = self._current_viewer()
        if isinstance(page, ArtifactsPage):
            page = page.tabs.currentWidget()
        review = getattr(page, 'review', None)
        self.review_workspace.set_problem(
            review.problem if review is not None and self.btn_review.isChecked() else None)

    def _review_target_changed(self, owner, path):
        if owner is self._current_viewer():
            previous = self.review_workspace.current_file
            self._sync_review_target()
            if previous != self.review_workspace.current_file and self.btn_review.isChecked():
                self.review_workspace.refresh()

    def _sync_review_target(self):
        page = self._current_viewer()
        if isinstance(page, ArtifactsPage):
            page = page.tabs.currentWidget()
        tabs = getattr(page, 'tabs', None)
        output = getattr(tabs.currentWidget(), '_ai_output_path', '') if tabs is not None else ''
        if output:
            path = output
        elif review := getattr(page, 'review', None):
            # 没有可评审正文的文件（PDF 等）控制器不接管路径：仍按编辑器当前文件列文件级评审
            path = review.path or getattr(getattr(page, 'editor', None), 'current_path', '')
        elif editor := getattr(page, 'editor', None):
            path = getattr(editor, 'current_path', '')
        elif getter := getattr(page, 'review_file', None):
            path = getter()
        else:
            path = ''
        self.review_workspace.set_current_file(path)
        self._sync_overlay_problem()   # 切标签 / 切页之后「为什么点不了」可能变了

    def _jump_to_review(self, document, note):
        """评审列表点一条：文档跳到这段。列表是整个项目的，条目可能属于别的文档。"""
        page = self._current_viewer()
        page = getattr(page, 'doc_page', page)
        review = getattr(page, 'review', None)
        if review is None:
            return
        # 只在 Markdown 文档之间跳转；doc / pdf / ppt / excel 不为跳转而打开（用户明确不需要）
        if review.path != document:
            if Path(document).suffix.lower() != '.md' or not Path(document).is_file() \
                    or getattr(page, '_open_file', None) is None:
                return
            page._open_file(document)
            review = page.review
        tabs, preview = getattr(page, 'tabs', None), getattr(page, 'preview', None)
        if tabs is not None and preview is not None and tabs.indexOf(preview) >= 0:
            tabs.setCurrentWidget(preview)   # 正停在 AI 输出 / 文件标签时回到文档
        review.locate(note)

    def _reviews_changed(self, project):
        if project != self._current_project_dir:
            return
        if self.btn_review.isChecked():
            self.review_workspace.refresh()
        for root in self._pages.values():
            page = root.doc_page if isinstance(root, ArtifactsPage) else root
            if review := getattr(page, 'review', None):
                review.load(review.project, review.path, review.source)

    def _start_review_task(self):
        from core.documents.review_tasks import pending_reviews
        from ui.work_products.ai_requests import run_file_edit
        project = self._current_project_dir
        if not project:
            return
        page = self._current_viewer()
        if not getattr(page, 'ai_assistant', None) and not isinstance(page, ArtifactsPage):
            self._enter_page('requirements')
            page = self._current_viewer()
        if isinstance(page, ArtifactsPage):
            page = page.doc_page
        def confirmed(instruction, permission, options):
            if self._current_project_dir != project:
                return
            try:
                batch = pending_reviews(project)
                if not batch:
                    raise ValueError('没有未解决或进行中的评审；等待人工验收和阻塞项不会重复提交')
                def refreshed():
                    if isinstance(page, DocPageWidget):
                        page.refresh_files(keep=page._current_file)
                    elif hasattr(page, '_files_modified'):
                        page._files_modified()
                    else:
                        page.refresh_files()
                run_file_edit(page, instruction, permission, options, files=tuple(batch), review_batch=batch,
                              on_finished=refreshed)
            except (OSError, ValueError) as error:
                self.status_label.setText(str(error))
        page.ai_assistant.request_execution('文件评审 · 仅分析未解决项', confirmed)

    def _refresh_directory_pages(self, project_dir, origin):
        if project_dir == self._current_project_dir:
            for page in self._pages.values():
                if page is not origin and (refresh := getattr(page, 'refresh_files', None)):
                    refresh()

    def confirm_close(self):
        return all(page.confirm_close() for page in self._pages.values() if hasattr(page, 'confirm_close'))

    def shutdown(self):
        self.output_sync.shutdown()
        self.display_controls.poll_timer.stop()
        self.display_controls.dismiss()
        self.restore_file_view()
        self.display.restore()
        for page in self._pages.values():
            if hasattr(page, 'shutdown'):
                page.shutdown()

    def restore_file_view(self):
        self.vertical_reader.restore()

    def _expand_file_view(self,viewer):
        def tab_chrome(tabs):
            return [tabs.tabBar()]+[widget for corner in (Qt.Corner.TopLeftCorner,Qt.Corner.TopRightCorner)
                if (widget:=tabs.cornerWidget(corner)) is not None]
        slot = self.stack.currentWidget()
        hide = [self.project_header]
        if header := getattr(slot, 'header', None):
            hide.append(header)
        layouts = [self._content.layout(),slot.layout()]
        splitters = []
        if viewer is None:
            self.vertical_reader.enter(slot,self.stack,hide=hide,layouts=layouts)
            return
        layouts.append(viewer.layout())
        root = next((page for page in self._pages.values() if page is viewer or page.isAncestorOf(viewer)),viewer)
        if root is not viewer:
            hide += tab_chrome(root.tabs)
            layouts.append(root.layout())
        if isinstance(viewer,DocPageWidget):
            target = viewer.tabs
            hide += [viewer.header,viewer.review.bar,viewer.count_label,viewer.directory_picker,*tab_chrome(target)]
            splitters.append(viewer.splitter)
        elif isinstance(viewer, ArtifactsPage):
            target = viewer.tabs
            hide += tab_chrome(target)
            if target.currentWidget() is viewer.doc_page:
                doc = viewer.doc_page
                hide += [doc.header,doc.review.bar,doc.count_label,doc.directory_picker,*tab_chrome(doc.tabs)]
                layouts.append(doc.layout())
                splitters.append(doc.splitter)
        else:
            target = viewer.tabs
            hide += tab_chrome(target)
            if header := getattr(viewer, 'header', None):
                hide.append(header)
            hide += [getattr(viewer, name) for name in ('status', 'scope', 'breadcrumbs')
                     if isinstance(getattr(viewer, name, None), QWidget)]
            if splitter := getattr(viewer, 'splitter', None):
                splitters.append(splitter)
        self.vertical_reader.enter(root,target,hide=hide,layouts=layouts,splitters=splitters)

    # ------------------------------------------------------------------
    # 项目选择
    # ------------------------------------------------------------------
    def set_workspace(self, project_dir: str) -> None:
        """Receive the current start-work project without changing its tabs."""
        project_dir = os.path.abspath(project_dir) if project_dir else ''
        if _project_key(project_dir) == _project_key(self._workspace_dir):
            return
        self._workspace_dir = project_dir
        self._load_projects()

    def close_workspace(self, project_dir: str) -> None:
        if project_dir and _project_key(project_dir) == _project_key(self._workspace_dir):
            self.set_workspace('')

    def on_show(self) -> None:
        """页面激活时刷新项目列表"""
        self._load_projects()

    def _load_projects(self) -> None:
        """Choose start-work project, then user choice, then the available fallback."""
        settings = load_settings()
        error = ""
        try:
            projects = project_entries(settings.workspace_dir)
        except (OSError, ValueError) as e:
            projects = []
            error = f"加载项目失败: {e}"

        directories = [os.path.abspath(os.path.join(settings.workspace_dir, entry)) for entry in projects]
        keys = {_project_key(directory) for directory in directories}
        # An opened directory need not be registered in the project home list.
        # Keep it local to this picker; never change the project registry here.
        for directory in (self._workspace_dir, self._user_project_dir):
            if directory and os.path.isdir(directory) and _project_key(directory) not in keys:
                directories.append(directory)
                keys.add(_project_key(directory))
        preferred = next((_project_key(path) for path in (
            self._workspace_dir, self._user_project_dir, self._current_project_dir,
        ) if path and _project_key(path) in keys), '')
        names = [os.path.basename(directory) or directory for directory in directories]
        counts = Counter(name.casefold() for name in names)

        # 带 placeholder 的 ChoiceBox 添加项目后仍可能是 -1；不要依赖
        # addItems 隐式选择，也不要把清空/重建过程中的临时状态广播给子页。
        with QSignalBlocker(self.project_combo):
            self.project_combo.clear()
            index = 0 if directories else -1
            for row, (name, directory) in enumerate(zip(names, directories)):
                label = f"{name}（{directory}）" if counts[name.casefold()] > 1 else name
                self.project_combo.addItem(label, directory)
                self.project_combo.setItemData(row, directory, Qt.ItemDataRole.ToolTipRole)
                if _project_key(directory) == preferred:
                    index = row
            self.project_combo.setCurrentIndex(index)
        self._apply_project_selection()

        if error:
            self.status_label.setText(error)
            self.log_signal.emit(error + "\n")
        elif directories:
            bind(self.status_label, "共 {n} 个项目", n=len(directories))
        elif not settings.workspace_dir:
            self.status_label.setText(tr("请先设置工作目录"))
        elif not projects:
            self.status_label.setText(tr("工作目录下没有项目"))

    def _on_project_selected(self, _index: int = -1) -> None:
        self._remember_project_choice()
        self._apply_project_selection()

    def _remember_project_choice(self, _index: int = -1) -> None:
        self._user_project_dir = self.project_combo.currentData() or ''

    def _apply_project_selection(self) -> None:
        """按下拉项保存的真实目录广播，名称仅用于展示。"""
        project_dir = self.project_combo.currentData() or ""
        if project_dir!=self._current_project_dir:
            self.restore_file_view()
        project_name = os.path.basename(project_dir) or project_dir
        self._current_project = project_name
        self._current_project_dir = project_dir
        self.review_workspace.set_project(project_dir)
        for page in self._pages.values():
            page.set_project(project_dir, project_name)
        self._sync_review_target()
        self._sync_auto_sync_button()

    # ------------------------------------------------------------------
    # 产出文档同步（顶栏开关 + 立即同步 + 同步记录）
    # ------------------------------------------------------------------
    def _sync_auto_sync_button(self) -> None:
        has_project = bool(self._current_project_dir)
        self.btn_auto_sync.setEnabled(has_project)
        self.btn_sync_now.setEnabled(has_project)
        self.btn_sync_log.setEnabled(has_project)
        with QSignalBlocker(self.btn_auto_sync):
            self.btn_auto_sync.setChecked(self.output_sync.enabled(self._current_project_dir))

    def _on_auto_sync_toggled(self, checked: bool) -> None:
        if self._current_project_dir:
            self.output_sync.set_enabled(self._current_project_dir, checked)
            self.status_label.setText('代码改动后自动同步产出文档：已' + ('开启' if checked else '关闭'))

    def _on_sync_now(self) -> None:
        self.output_sync.start(self._current_project_dir)

    def _on_sync_log(self) -> None:
        self.output_sync.show_output(self._current_project_dir)

    def _on_sync_status(self, project_dir: str, text: str) -> None:
        if project_dir == self._current_project_dir:
            self.status_label.setText(text)

    def _on_sync_settings(self, project_dir: str) -> None:
        if project_dir == self._current_project_dir:
            self._sync_auto_sync_button()
