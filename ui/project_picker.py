"""项目选择页：「开始工作」Tab 页的第一个固定标签。

多项目并行（勿回退）：每项目一个 Tab（StartWorkPanel + ProjectWorkspace），
本页是第 0 个固定标签，负责列出/新建/打开项目；点击项目由 MainWindow
open_project 打开（或切换到）对应项目的 Tab。原开始工作面板顶部的项目
下拉框/刷新/新建逻辑迁移至此（项目不再随面板切换，面板构造即绑定项目）。

2026-09 改版（信息层级）：卡片矩阵不动，新增顶部**筛选胶囊 + 搜索框**
（P3：项目多了快速定位）与 **5s 运行态轮询**（徽章 🟢运行中 就地翻牌，
状态机见 ``core.project.project_stats.project_status`` 单一事实源）。
"""

from ui.i18n import bind, tr
import os

import markdown as md_lib
from PyQt6.QtCore import QSize, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QFont
from ui.widgets.qt import (
    QButtonGroup, QDialog, QFileDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QListView, QListWidget, QListWidgetItem, QMenu, QMessageBox, QPushButton,
    QTabWidget, QTextEdit, QVBoxLayout, QWidget,
)

from config.settings import load_settings
from core.ai_module import is_claude_running
from core.project.project_manager import create_project, ensure_project
from core.project.project_registry import project_entries, register_project_dir
from core.project.project_stats import ProjectStatsCache, project_status
from core.project.subproject_links import project_subprojects
from ui.components.project_card import CARD_HEIGHT, CARD_WIDTH, ProjectCard

# 筛选胶囊（label, key）：key 进 _cur_pill / PILL_MATCH；「最近使用」额外
# 控制 refresh() 的排序模式（按最近活动降序）
PILLS = (
    ("全部", "all"),
    ("最近使用", "recent"),
    ("进行中", "in_progress"),
    ("已完成", "done"),
    ("报错", "error"),
)

# 胶囊 key → 命中的 project_status 集合（None = 不过滤）。
# 「进行中」含 blocked（阻塞的项目正是需要关注的未完事项）与 running。
PILL_MATCH = {
    "all": None,
    "recent": None,
    "in_progress": {"in_progress", "running", "blocked"},
    "done": {"done"},
    "error": {"error"},
}

# 运行态轮询间隔（ms）：徽章翻「运行中」≤5s；两拍滞回扛 ~10s 流水线节点
# 间隙（见 _poll_running）
POLL_INTERVAL_MS = 5000


class _ProjectGrid(QListWidget):
    """Distribute complete columns across the viewport, keeping card gaps uniform."""

    def fit_columns(self):
        if not self.count():
            return
        width = self.viewport().width()
        gap = self.spacing() * 2
        # Reserve scrollbar space when choosing column count so showing/hiding
        # the scrollbar cannot alternate between one and two columns.
        available = self.maximumViewportSize().width() - self.verticalScrollBar().sizeHint().width()
        width = min(width, max(1, available))
        columns = max(1, available // CARD_WIDTH)
        cell_width = max(1, (width - 1) // columns)
        card_width = max(1, cell_width - gap)
        grid_size = QSize(cell_width, CARD_HEIGHT + gap)
        if self.gridSize() != grid_size:
            self.setGridSize(grid_size)
        for index in range(self.count()):
            item = self.item(index)
            size = QSize(card_width, CARD_HEIGHT)
            if item.sizeHint() != size:
                item.setSizeHint(size)
            card = self.itemWidget(item)
            if card is not None and card.width() != card_width:
                card.setFixedWidth(card_width)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_columns()


class ProjectPickerPage(QWidget):
    """项目选择页（固定第 0 个 Tab，不可关闭）。"""

    # 请求打开项目（工作区项目传名称，注册的目录项目传绝对路径）。
    open_project_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        # 统计缓存：_on_menu_changed 每次进开始工作页都 refresh()，缓存后
        # 每次只是 N×4 个 os.stat（指纹含 last_run.json mtime → 轮询通道
        # 拿报错态不用整页刷新），usage.jsonl 只在 mtime 变了才重读
        self._stats_cache = ProjectStatsCache()
        # 筛选/搜索/轮询状态：当前胶囊 key、name → 上拍 shown 运行态、
        # name → 连续 miss 次数（两拍滞回）、refresh() 时缓存的 workspace 路径
        self._cur_pill = "all"
        self._running: dict[str, bool] = {}
        self._miss: dict[str, int] = {}
        self._workspace_dir = ""
        self._setup_ui()
        # 运行态轮询：页面可见才干活（槽首 isVisible 早退），离屏验证无
        # 事件循环不触发
        self._poll_timer = QTimer(self)
        self._poll_timer.setInterval(POLL_INTERVAL_MS)
        self._poll_timer.timeout.connect(self._poll_running)
        self._poll_timer.start()

    def _setup_ui(self) -> None:
        content = QWidget()
        content.setObjectName("pickerPage")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # ---- 顶部标题 + 工具栏（主题 QSS 统一，不硬编码颜色）----
        title = bind(QLabel(), "📝 打开一份笔记，开始你的工作")
        title.setObjectName("pickerTitle")
        heading_layout = QHBoxLayout()
        heading_layout.addWidget(title)
        heading_layout.addStretch()

        new_btn = bind(QPushButton(), "➕ 新建笔记空间")
        bind(new_btn, "建立存放笔记、文件、经验和结果的工作空间", 'toolTip')
        new_btn.clicked.connect(self._create_project)
        heading_layout.addWidget(new_btn)

        directory_btn = bind(QPushButton(), "📂 打开目录")
        bind(directory_btn, "选择已有目录创建项目，并保留在首页", 'toolTip')
        directory_btn.clicked.connect(self._open_directory)
        heading_layout.addWidget(directory_btn)

        # 占用与清理：各项目 .worknode 的磁盘占用 + AI 辅助文件 / 临时目录一键清理
        self.storage_btn = bind(QPushButton(), "🧹 占用与清理")
        bind(self.storage_btn, "查看各项目 .worknode 的磁盘占用，清理 AI 辅助文件和临时目录", 'toolTip')
        self.storage_btn.clicked.connect(self._open_storage)
        heading_layout.addWidget(self.storage_btn)
        layout.addLayout(heading_layout)

        hint = bind(QLabel(), "记录想法，连接软件、网页与文件；每份笔记都可以成为自己的工作台。")
        hint.setObjectName("mutedText")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        # ---- 筛选胶囊 + 搜索 + 刷新/新建（项目多了快速定位）----
        top_layout = QHBoxLayout()
        top_layout.setContentsMargins(0, 4, 0, 4)
        top_layout.setSpacing(8)

        # 胶囊排他组（QButtonGroup 管单选；checked 态走 QSS #filterPill）
        self._pill_group = QButtonGroup(self)
        self._pill_group.setExclusive(True)
        for i, (label, key) in enumerate(PILLS):
            pill = bind(QPushButton(), label)
            pill.setObjectName("filterPill")
            pill.setCheckable(True)
            pill.setChecked(i == 0)
            pill.setProperty("pill", key)
            pill.setCursor(Qt.CursorShape.PointingHandCursor)
            pill.clicked.connect(lambda _c=False, _k=key: self._on_pill_clicked(_k))
            self._pill_group.addButton(pill)
            top_layout.addWidget(pill)

        top_layout.addStretch()

        self._search = QLineEdit()
        self._search.setObjectName("projectSearch")
        bind(self._search, "🔍 搜索项目", 'placeholderText')
        self._search.setClearButtonEnabled(True)
        self._search.setFixedWidth(200)
        self._search.textChanged.connect(self._apply_filter)
        top_layout.addWidget(self._search)

        refresh_btn = bind(QPushButton(), "🔄 刷新")
        bind(refresh_btn, "重新扫描工作区目录下的项目", 'toolTip')
        refresh_btn.clicked.connect(self.refresh)
        top_layout.addWidget(refresh_btn)

        layout.addLayout(top_layout)
        layout.addSpacing(4)

        # ---- 项目卡片矩阵（IconMode 自动换行网格：一行多卡而非单列全宽；
        #      单击卡片直接打开；itemActivated 兜底键盘 Enter；
        #      主题 QSS 的 #projectList / #projectCard* 提供配色）----
        self.project_list = _ProjectGrid()
        self.project_list.setObjectName("projectList")
        self.project_list.setFont(self._list_font())
        # 矩阵排布：IconMode + 换行 → 按宽度逐行铺放（Adjust 随窗口重排）；
        # Static 禁止拖动卡片；网格单元 = 卡片固定尺寸（常量同构，勿用
        # card.sizeHint()——QSS 字体未 polish 时偏小），卡间间隙统一 spacing
        self.project_list.setViewMode(QListView.ViewMode.IconMode)
        self.project_list.setWrapping(True)
        self.project_list.setMovement(QListView.Movement.Static)
        self.project_list.setResizeMode(QListView.ResizeMode.Adjust)
        self.project_list.setSpacing(12)
        self.project_list.setGridSize(QSize(CARD_WIDTH, CARD_HEIGHT))
        self.project_list.itemDoubleClicked.connect(self._emit_open)
        self.project_list.itemActivated.connect(self._emit_open)
        layout.addWidget(self.project_list, 1)

        # 底部「打开项目」按钮已删除（用户原话「占空间」——单击卡片即直接
        # 打开，键盘 Enter 经 itemActivated 兜底，无需独立按钮）

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.widgets.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    @staticmethod
    def _list_font():
        return QFont("Microsoft YaHei", 11)

    # ------------------------------------------------------------------
    # 列表刷新 / 打开
    # ------------------------------------------------------------------
    def on_show(self) -> None:
        """进入「开始工作」页时刷新项目列表。"""
        self.refresh()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.refresh()

    def refresh(self) -> None:
        """重新扫描工作区目录，以项目卡片填充列表。

        「首页」形态：矩阵网格每格一张 ``ProjectCard``（徽章/时间/进度/
        统计），**单击卡片直接打开**；行文本留空、项目名仍存 UserRole
        → ``first_project()``/``_selected_name()`` 契约不变（启动自动打开
        首个项目不受影响）。``setSizeHint`` 必须设——itemWidget 不给尺寸
        提示时行高会塌成 0；用与 gridSize 同构的固定常量（勿用
        ``card.sizeHint()``：构造时 QSS 字体未 polish、行高偏小，标题行
        会被挤）。

        - 「最近使用」胶囊：按 ``max(last_ts, last_run_ts)`` 降序（两个
          时间串同为定长格式，字典序即时间序），从未跑过的排最后；
        - 每行 ``running`` = ``is_claude_running(ws_key)``（前缀匹配本
          项目任意 run）；stats 存 UserRole+1 供筛选/轮询复用；
        - 重建后 ``_apply_filter()`` 恢复 胶囊 ∧ 搜索 的过滤态。
        """
        settings = load_settings()
        self._workspace_dir = settings.workspace_dir
        try:
            projects = project_entries(settings.workspace_dir)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr("提示"), f"读取项目目录失败：{exc}")
            return
        if self._pill_key() == "recent":

            def _recency(name: str) -> str:
                stats = self._stats_cache.get(
                    os.path.join(settings.workspace_dir, name), name
                )
                return max(
                    filter(None, (stats.last_ts, stats.last_run_ts)), default=""
                )

            projects = sorted(projects, key=_recency, reverse=True)
        current = self._selected_name()
        self.project_list.clear()
        self._running.clear()
        self._miss.clear()
        for name in projects:
            project_dir = os.path.join(settings.workspace_dir, name)
            ws_key = os.path.normcase(os.path.abspath(project_dir))
            running = is_claude_running(ws_key)
            stats = self._stats_cache.get(project_dir, name)
            self._running[name] = running
            self._miss[name] = 0
            card = ProjectCard(os.path.basename(os.path.normpath(name)) or name, stats, running)
            card.setToolTip(project_dir)
            card.clicked.connect(lambda _n=name: self._open_by_name(_n))
            try:
                card.set_subproject_count(len(project_subprojects(project_dir)))
            except (OSError, ValueError):
                card.set_subproject_count(0, failed=True)
            card.subprojects_requested.connect(
                lambda point, _n=name, _c=card: self._show_subprojects(_n, _c, point))
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, name)
            item.setData(Qt.ItemDataRole.UserRole + 1, stats)
            item.setSizeHint(QSize(CARD_WIDTH, CARD_HEIGHT))
            self.project_list.addItem(item)
            self.project_list.setItemWidget(item, card)
        # 保持原选中（项目列表没变时）
        if current in projects:
            self._select_name(current)
        self._apply_filter()
        self.project_list.fit_columns()

    # ------------------------------------------------------------------
    # 筛选 / 搜索 / 运行态轮询（2026-09 改版）
    # ------------------------------------------------------------------
    def _pill_key(self) -> str:
        """当前筛选胶囊 key（默认 "all"；「全部」按钮初始 checked）。"""
        return self._cur_pill

    def _on_pill_clicked(self, key: str) -> None:
        """切换筛选胶囊：进出「最近使用」要 ``refresh()`` 重排序，其余就地过滤。"""
        if key == self._cur_pill:
            return
        reorder = key == "recent" or self._cur_pill == "recent"
        self._cur_pill = key
        if reorder:
            self.refresh()
        else:
            self._apply_filter()

    def _apply_filter(self) -> None:
        """按 当前胶囊 ∧ 搜索词 过滤行（两者叠加；搜索词对项目名子串匹配）。"""
        match = PILL_MATCH.get(self._cur_pill)
        text = self._search.text().strip().lower()
        for i in range(self.project_list.count()):
            item = self.project_list.item(i)
            name = item.data(Qt.ItemDataRole.UserRole) or ""
            ok = True
            if match is not None:
                stats = item.data(Qt.ItemDataRole.UserRole + 1)
                st = (
                    project_status(stats, self._running.get(name, False))
                    if stats is not None
                    else "idle"
                )
                ok = st in match
            if ok and text:
                ok = text in name.lower()
            self.project_list.setRowHidden(i, not ok)

    def _poll_running(self) -> None:
        """5s 运行态轮询：页面可见时就地刷新各卡徽章/进度/时间。

        - ``isVisible`` 门控：不可见/未刷新过直接返回（离屏验证无事件循
          环天然不触发）；
        - **两拍滞回**：``is_claude_running`` 在流水线节点间隙里会短暂
          False（上一节点 client 已摘、下一节点未起），连续 miss 2 拍才
          落下，扛 ~10s 间隙闪烁；running 立即上翻；
        - stats 经 ``ProjectStatsCache`` 取（指纹含 last_run.json mtime）→
          run 收尾落盘后 ≤5s 拿到 🟠报错/新态，无需整页刷新；
        - shown 翻转才重跑 ``_apply_filter``（进行中/报错胶囊下运行态变
          化要跟着显隐）。
        """
        if not self.isVisible() or not self.project_list.count():
            return
        changed = False
        for i in range(self.project_list.count()):
            item = self.project_list.item(i)
            name = item.data(Qt.ItemDataRole.UserRole) or ""
            card = self.project_list.itemWidget(item)
            if not name or card is None:
                continue
            project_dir = os.path.join(self._workspace_dir, name)
            running = is_claude_running(
                os.path.normcase(os.path.abspath(project_dir))
            )
            prev = self._running.get(name, False)
            if running:
                self._miss[name] = 0
                shown = True
            else:
                miss = self._miss.get(name, 0) + 1
                self._miss[name] = miss
                shown = prev and miss < 2
            self._running[name] = shown
            stats = self._stats_cache.get(project_dir, name)
            item.setData(Qt.ItemDataRole.UserRole + 1, stats)
            card.update_state(stats, shown)
            if shown != prev:
                changed = True
        if changed:
            self._apply_filter()

    def _open_by_name(self, name: str) -> None:
        """卡片单击：同步选中态再请求打开（单击 = 直接打开）。"""
        self._select_name(name)
        if name:
            self.open_project_requested.emit(name)

    def _show_subprojects(self, name, card, point) -> None:
        from ui.components.work_tree_menu import add_subproject_menu

        directory = os.path.join(self._workspace_dir, name)
        try:
            projects = project_subprojects(directory)
        except (OSError, ValueError) as exc:
            card.set_subproject_count(0, failed=True)
            QMessageBox.warning(self, tr("打开子项目"), f"读取子项目列表失败：{exc}")
            return
        card.set_subproject_count(len(projects))
        parent_menu = QMenu(card)
        menu = add_subproject_menu(parent_menu, projects, self._open_subproject)
        if menu is None:
            menu = parent_menu
            bind(menu.addAction(''), "暂无关联子项目").setEnabled(False)
        try:
            menu.exec(point)
        finally:
            parent_menu.deleteLater()

    def _open_subproject(self, directory: str) -> None:
        if not os.path.isdir(directory) or not os.path.isfile(os.path.join(directory, '.worknode', 'schedule.md')):
            QMessageBox.warning(self, tr("打开子项目"), "子项目目录或任务计划不存在：" + directory)
            return
        self.open_project_requested.emit(os.path.abspath(directory))

    def _selected_name(self) -> str:
        item = self.project_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else ""

    def first_project(self) -> str:
        """列表中的第一个项目名（启动时自动打开用；空列表返回 ""）。"""
        if self.project_list.count() == 0:
            return ""
        return self.project_list.item(0).data(Qt.ItemDataRole.UserRole) or ""

    def _select_name(self, name: str) -> None:
        for i in range(self.project_list.count()):
            if self.project_list.item(i).data(Qt.ItemDataRole.UserRole) == name:
                self.project_list.setCurrentRow(i)
                return

    def _emit_open(self, *args) -> None:
        name = self._selected_name()
        if name:
            self.open_project_requested.emit(name)

    # ------------------------------------------------------------------
    # 占用与清理（各项目 .worknode 的磁盘占用；规则见 core.project.worknode_storage）
    # ------------------------------------------------------------------
    def _open_storage(self) -> None:
        """打开「占用与清理」对话框：统计所有项目（含子项目）的 .worknode，可一键清理。"""
        from ui.components.storage_dialog import StorageDialog

        settings = load_settings()
        try:
            entries = project_entries(settings.workspace_dir)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr("提示"), f"读取项目目录失败：{exc}")
            return
        StorageDialog(settings.workspace_dir, entries, self).exec()

    # ------------------------------------------------------------------
    # 新建项目（自原开始工作面板迁移；创建成功后刷新并请求打开新 Tab）
    # ------------------------------------------------------------------
    def _open_directory(self) -> None:
        settings = load_settings()
        directory = QFileDialog.getExistingDirectory(
            self, tr("选择目录创建项目"), settings.workspace_dir or os.path.expanduser("~")
        )
        if not directory:
            return
        directory = os.path.abspath(directory)
        try:
            project = ensure_project(directory)
            if project is None:
                raise ValueError("无法加载所选目录的项目计划")
            register_project_dir(directory)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr("提示"), f"从目录创建项目失败：{exc}")
            return
        self.refresh()
        self._select_name(directory)
        self.open_project_requested.emit(directory)

    def _create_project(self) -> None:
        dialog = QDialog(self)
        bind(dialog, "创建新项目", 'windowTitle')
        dialog.resize(800, 600)
        dialog.setMinimumWidth(700)
        dialog.setMinimumHeight(450)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(12)
        layout.setContentsMargins(16, 16, 16, 16)

        form_layout = QFormLayout()
        form_layout.setSpacing(10)
        name_edit = QLineEdit()
        bind(name_edit, "给这份笔记空间起个名字", 'placeholderText')
        form_layout.addRow(tr("项目名称:"), name_edit)
        url_edit = QLineEdit()
        bind(url_edit, "Git clone URL (可选)", 'placeholderText')
        form_layout.addRow("Git URL:", url_edit)
        layout.addLayout(form_layout)

        layout.addWidget(bind(QLabel(), "工作计划 (schedule.md):"))
        tab_widget = QTabWidget()

        edit_tab = QWidget()
        edit_layout = QVBoxLayout(edit_tab)
        edit_layout.setContentsMargins(4, 4, 4, 4)
        from core.project.project_manager import default_schedule
        schedule_edit = QTextEdit()
        schedule_edit.setPlainText(default_schedule())
        bind(schedule_edit, '自由填写笔记、想法、任务和可执行经验。', 'placeholderText')
        schedule_edit.setStyleSheet(
            "font-family: Consolas, monospace; font-size: 13px;"
        )
        edit_layout.addWidget(schedule_edit)
        tab_widget.addTab(edit_tab, tr("📝 编辑"))

        preview_tab = QWidget()
        preview_layout = QVBoxLayout(preview_tab)
        preview_layout.setContentsMargins(4, 4, 4, 4)
        preview_browser = QTextEdit()
        preview_browser.setReadOnly(True)
        preview_browser.setStyleSheet("font-size: 13px;")  # 背景交给全局主题
        preview_layout.addWidget(preview_browser)
        tab_widget.addTab(preview_tab, tr("👁 预览"))

        def _update_preview():
            raw = schedule_edit.toPlainText()
            if raw.strip():
                html = md_lib.markdown(
                    raw, extensions=["nl2br", "tables", "fenced_code"]
                )
                # 使用 str.replace 转义花括号，避免 f-string 将用户输入中的 {} 误解析
                styled_html = (
                    """<style>
                    body { font-family: "Microsoft YaHei", sans-serif; font-size: 14px; line-height: 1.6; color: #333; }
                    h1 { color: #2c3e50; border-bottom: 2px solid #3498db; padding-bottom: 4px; }
                    h2 { color: #34495e; border-bottom: 1px solid #bdc3c7; padding-bottom: 2px; }
                    h3 { color: #7f8c8d; }
                    code { background: #f0f0f0; padding: 2px 6px; border-radius: 3px; font-family: Consolas, monospace; }
                    pre { background: #f8f9fa; padding: 10px; border-radius: 4px; overflow-x: auto; }
                    blockquote { border-left: 4px solid #3498db; margin: 0; padding-left: 12px; color: #555; }
                    table { border-collapse: collapse; width: 100%; }
                    th, td { border: 1px solid #ddd; padding: 6px; }
                    th { background: #f2f2f2; }
                </style>
                <body>__HTML_PLACEHOLDER__</body>
                """.replace("__HTML_PLACEHOLDER__", html)
                )
                preview_browser.setHtml(styled_html)
            else:
                preview_browser.setPlainText("（空内容，请输入 Markdown 文本）")

        tab_widget.currentChanged.connect(
            lambda idx: _update_preview() if idx == 1 else None
        )
        schedule_edit.textChanged.connect(
            lambda: _update_preview()
            if tab_widget.currentIndex() == 1
            else None
        )
        layout.addWidget(tab_widget, 1)

        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        ok_btn = bind(QPushButton(), "💾 创建")
        ok_btn.setStyleSheet("padding: 6px 20px; font-size: 14px;")
        cancel_btn = bind(QPushButton(), "取消")
        cancel_btn.setStyleSheet("padding: 6px 20px; font-size: 14px;")
        btn_layout.addWidget(ok_btn)
        btn_layout.addWidget(cancel_btn)
        layout.addLayout(btn_layout)

        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)

        if dialog.exec() != QDialog.DialogCode.Accepted:
            return

        name = name_edit.text().strip()
        url = url_edit.text().strip()
        schedule_content = schedule_edit.toPlainText().strip()

        if not name:
            QMessageBox.warning(self, tr("提示"), tr("项目名称不能为空"))
            return

        settings = load_settings()
        if not settings.workspace_dir:
            QMessageBox.warning(self, tr("提示"), tr("请先在设置中配置工作目录"))
            return

        project = create_project(name, url, settings.workspace_dir, schedule_content)
        if project:
            self.refresh()
            self.open_project_requested.emit(name)  # 新项目直接开 Tab
        else:
            QMessageBox.warning(self, tr("提示"), tr("项目创建失败"))
