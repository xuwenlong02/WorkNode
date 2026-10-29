"""工作产出 hub：项目选择 + 三类文档入口。

- 顶栏：项目 combo（选择项目）+ 🔄 刷新 + 状态行（``#mutedText`` 主题化）；
- 首页：三张 ``DocEntryCard``，文件列表留在各文档子页内；
- 三页 slot：每页「← 返回」+ 标题 + 懒构造的子页（``_ensure_page`` 首入才建，
  控制构造期 WebEngine 数）；
- ``set_workspace`` 跟随开始工作的当前项目，手选项目作为后备；
- ``_apply_project_selection`` 对已构造子页广播 ``set_project``，
  懒构造页首入时用当前上下文补喂。
"""

import os
from collections import Counter

from PyQt6.QtCore import QSignalBlocker, Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import load_settings
from core.project.project_registry import project_entries
from ui.components.doc_entry_card import DocEntryCard
from ui.components.scroll_wrap import wrap_scroll
from ui.work_products.ai_runner import ProductsAIRunner
from ui.work_products.artifacts_page import ArtifactsPage
from ui.work_products.doc_page import DocPageWidget
from ui.work_products.vertical_reader import VerticalReader

# 页定义: (kind, 图标, 标题, 描述)
PAGE_DEFS = [
    ("requirements", "📋", "需求概要设计", "需求规格 · 用户故事 · 业务流程图"),
    ("design", "📐", "开发设计文档", "模块划分 · 接口契约 · 时序与数据模型"),
    ("artifacts", "📦", "开发产物", "变更清单 · PR 记录 · 运行产出"),
]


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
        top_layout.addWidget(QLabel("项目:"))

        self.project_combo = QComboBox()
        self.project_combo.setMinimumWidth(250)
        self.project_combo.setPlaceholderText("选择项目...")
        self.project_combo.setToolTip('优先跟随开始工作的当前项目，也可临时选择其他项目查看')
        self.project_combo.currentIndexChanged.connect(self._on_project_selected)
        self.project_combo.activated.connect(self._remember_project_choice)
        top_layout.addWidget(self.project_combo)

        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.setToolTip("重新加载项目列表")
        refresh_btn.clicked.connect(self._load_projects)
        top_layout.addWidget(refresh_btn)

        self.status_label = QLabel("请选择项目")
        self.status_label.setObjectName("mutedText")
        top_layout.addWidget(self.status_label)

        top_layout.addStretch()
        main_layout.addWidget(self.project_header)

        # 页栈：卡片页 + 三页 slot
        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_cards_page())

        self._page_indices: dict[str, int] = {}
        for kind, _icon, title, _desc in PAGE_DEFS:
            slot, body = self._build_page_slot(title)
            self._page_indices[kind] = self.stack.addWidget(slot)
            self._page_bodies[kind] = body

        main_layout.addWidget(self.stack, 1)

        # 滚动包装（与拆分前一致的整页滚动）
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content))

    def _build_cards_page(self) -> QWidget:
        """卡片入口页：标题 + 提示 + 三卡片一行"""
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 16, 24, 24)
        layout.setSpacing(16)

        title = QLabel("工作产出")
        title.setObjectName("pickerTitle")
        layout.addWidget(title)

        hint = QLabel("选择一个入口进入，项目优先跟随开始工作，也可在上方手动选择")
        hint.setObjectName("mutedText")
        layout.addWidget(hint)

        row = QHBoxLayout()
        row.setSpacing(12)
        for kind, icon, card_title, desc in PAGE_DEFS:
            card = DocEntryCard(icon, card_title, desc)
            card.clicked.connect(lambda k=kind: self._enter_page(k))
            row.addWidget(card)
        row.addStretch(1)
        layout.addLayout(row)
        layout.addStretch(1)
        return page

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
        back_btn = QPushButton("← 返回")
        back_btn.clicked.connect(self._show_cards)
        head.addWidget(back_btn)

        page_title = QLabel(title)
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

    def _enter_page(self, kind: str) -> None:
        """进入指定子页（懒构造）"""
        self.restore_file_view()
        existing = kind in self._pages
        page = self._ensure_page(kind)
        self.stack.setCurrentIndex(self._page_indices[kind])
        if existing and (refresh := getattr(page, 'refresh_files', None)):
            refresh()

    def _ensure_page(self, kind: str) -> QWidget:
        """懒构造子页：首入才建，已构造直接返回"""
        if kind in self._pages:
            return self._pages[kind]

        if kind == "artifacts":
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
        request = getattr(page,'vertical_view_requested',None)
        if request is not None:
            request.connect(self._expand_file_view)

        # 已选项目时用当前上下文补喂
        if self._current_project_dir or self._current_project:
            page.set_project(self._current_project_dir, self._current_project)
        return page

    def _refresh_directory_pages(self, project_dir, origin):
        if project_dir == self._current_project_dir:
            for page in self._pages.values():
                if page is not origin and (refresh := getattr(page, 'refresh_files', None)):
                    refresh()

    def restore_file_view(self):
        self.vertical_reader.restore()

    def _expand_file_view(self,viewer):
        def tab_chrome(tabs):
            return [tabs.tabBar()]+[widget for corner in (Qt.Corner.TopLeftCorner,Qt.Corner.TopRightCorner)
                if (widget:=tabs.cornerWidget(corner)) is not None]
        slot = self.stack.currentWidget()
        hide = [self.project_header,slot.header]
        layouts = [self._content.layout(),slot.layout(),viewer.layout()]
        splitters = []
        root = next((page for page in self._pages.values() if page is viewer or page.isAncestorOf(viewer)),viewer)
        if root is not viewer:
            hide += tab_chrome(root.tabs)
            layouts.append(root.layout())
        if isinstance(viewer,DocPageWidget):
            target = viewer.tabs
            hide += [viewer.header,viewer.review.bar,viewer.count_label,viewer.directory_picker,*tab_chrome(target)]
            splitters.append(viewer.splitter)
        else:
            target = viewer.tabs
            hide += tab_chrome(target)
            if target.currentWidget() is viewer.doc_page:
                doc = viewer.doc_page
                hide += [doc.header,doc.review.bar,doc.count_label,doc.directory_picker,*tab_chrome(doc.tabs)]
                layouts.append(doc.layout())
                splitters.append(doc.splitter)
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

        # 带 placeholder 的 QComboBox 添加项目后仍可能是 -1；不要依赖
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
            self.status_label.setText(f"共 {len(directories)} 个项目")
        elif not settings.workspace_dir:
            self.status_label.setText("请先设置工作目录")
        elif not projects:
            self.status_label.setText("工作目录下没有项目")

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
        for page in self._pages.values():
            page.set_project(project_dir, project_name)
