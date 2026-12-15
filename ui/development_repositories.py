"""开发仓库 - GitCode 仓库列表、PR 详情与过滤。

布局：
- 顶部：组织选择 + 获取仓库按钮
- 左侧：仓库列表（QListView + RepoListModel，高效加载）
- 右侧：选中仓库的 PR 详情（QTableView + PRTableModel），带状态/关键字过滤
"""

from ui.i18n import tr
from ui.widgets.qt import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QLabel, QMessageBox, QSplitter, QListView, QTableView,
    QHeaderView, QLineEdit, QAbstractItemView,
    QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal, QSortFilterProxyModel

from models.data_models import Repository, MergeRequest
from models.repo_list_model import RepoListModel
from models.pr_table_model import PRTableModel
from ui.components.label_delegate import LabelDelegate
from core.integrations.gitcode_api import async_list_repos_in_org, async_list_merge_requests
from utils.async_worker import AsyncWorker
from config.settings import load_settings


class DevelopmentRepositoriesPage(QWidget):
    """GitCode 开发仓库；入口与其他仓库来源解耦。"""

    log_signal = pyqtSignal(str)

    # PR 查询时间范围（近 2 个月）
    _PR_DAYS = 60

    def __init__(self, parent=None):
        super().__init__(parent)
        self._repos: list[Repository] = []
        self._all_prs: list = []  # 当前仓库的全部 PR（用于本地过滤）
        self._filtered_prs: list = []  # 当前过滤后的 PR
        self._current_repo: Repository | None = None
        self._pr_page: int = 1  # 当前已加载到的页码
        self._setup_ui()

    def _setup_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(4, 4, 4, 4)

        # ---- 顶部：组织选择 ----
        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel(tr("组织:")))

        self.org_combo = QComboBox()
        self.org_combo.setMinimumWidth(200)
        top_layout.addWidget(self.org_combo)

        self.fetch_btn = QPushButton(tr("获取仓库"))
        self.fetch_btn.clicked.connect(self._fetch_repos)
        top_layout.addWidget(self.fetch_btn)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # ---- 中间：左右分割 ----
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：仓库列表（QListView + Model）+ 搜索框
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel(tr("仓库列表")))

        # 仓库搜索框：输入名字实时过滤
        self.repo_search = QLineEdit()
        self.repo_search.setPlaceholderText(tr("搜索仓库名..."))
        self.repo_search.setClearButtonEnabled(True)
        self.repo_search.textChanged.connect(self._filter_repos)
        left_layout.addWidget(self.repo_search)

        self.repo_list = QListView()
        self.repo_list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.repo_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.repo_list.setUniformItemSizes(True)  # 性能优化
        self.repo_model = RepoListModel(self)
        # 用代理模型支持搜索过滤
        self.repo_proxy = QSortFilterProxyModel(self)
        self.repo_proxy.setSourceModel(self.repo_model)
        self.repo_proxy.setFilterCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.repo_list.setModel(self.repo_proxy)
        self.repo_list.selectionModel().selectionChanged.connect(self._on_repo_selected)
        left_layout.addWidget(self.repo_list, 1)
        splitter.addWidget(left_widget)

        # 右侧：PR 详情
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 0, 0, 0)

        # 仓库名标题
        self.repo_title = QLabel(tr("选择左侧仓库查看 PR"))
        self.repo_title.setStyleSheet("font-size: 14px; font-weight: bold;")
        right_layout.addWidget(self.repo_title)

        # 过滤栏：状态 + 创建者 + 关键字
        filter_layout = QHBoxLayout()
        filter_layout.addWidget(QLabel(tr("状态:")))
        self.state_filter = QComboBox()
        self.state_filter.addItems(["opened", "all", "merged", "closed"])
        # 状态变化：重新拉取该状态的 PR（数据不全，需重新请求）
        self.state_filter.currentTextChanged.connect(self._on_state_filter_changed)
        filter_layout.addWidget(self.state_filter)

        filter_layout.addWidget(QLabel(tr("创建者:")))
        self.author_filter = QComboBox()
        self.author_filter.addItem("全部")
        self.author_filter.setMinimumWidth(160)   # 加宽，名称能看全
        self.author_filter.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.author_filter.setMinimumContentsLength(12)  # 至少容纳12字符
        self.author_filter.currentTextChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.author_filter)

        filter_layout.addWidget(QLabel(tr("搜索:")))
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(tr("标题关键字..."))
        self.search_edit.textChanged.connect(self._apply_filter)
        filter_layout.addWidget(self.search_edit, 1)
        right_layout.addLayout(filter_layout)

        # PR 表格（QTableView + Model，高效）
        self.pr_table = QTableView()
        self.pr_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.pr_model = PRTableModel(self)
        self.pr_table.setModel(self.pr_model)
        self.pr_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.pr_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.pr_table.setWordWrap(True)  # 标题列多行换行
        self.pr_table.setTextElideMode(Qt.TextElideMode.ElideNone)
        # 列宽：所有列可手动调整，最后一列 Stretch 填满右侧不留白
        header = self.pr_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Interactive)   # 标题
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Interactive)   # 状态
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Interactive)   # 创建者
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.Interactive)   # CI/合并
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.Interactive)   # Labels
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.Stretch)        # PR 地址（填满右侧）
        # 初始列宽，合理分配
        self.pr_table.setColumnWidth(0, 300)   # 标题
        self.pr_table.setColumnWidth(1, 80)    # 状态
        self.pr_table.setColumnWidth(2, 160)   # 创建者（用户名/时间/邮箱多行）
        self.pr_table.setColumnWidth(3, 90)    # CI/合并
        self.pr_table.setColumnWidth(4, 180)   # Labels
        # 拖拽整列调整，按需隐藏多余头部
        header.setStretchLastSection(True)
        # Labels 列用富文本代理渲染带颜色标签
        self.pr_table.setItemDelegateForColumn(4, LabelDelegate(self.pr_table))
        self.pr_table.verticalHeader().setDefaultSectionSize(34)  # 行高容纳换行
        self.pr_table.doubleClicked.connect(self._on_pr_double_clicked)
        # 右键菜单：复制单元格 / 整行 / PR 地址 / 打开
        self.pr_table.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.pr_table.customContextMenuRequested.connect(self._show_pr_context_menu)
        # Ctrl+C 快捷键复制选中单元格
        from PyQt6.QtGui import QShortcut, QKeySequence
        self._copy_shortcut = QShortcut(QKeySequence.StandardKey.Copy, self.pr_table)
        self._copy_shortcut.activated.connect(self._copy_selected_cell)
        right_layout.addWidget(self.pr_table, 1)

        # "更多..."按钮：加载下一页 50 条
        self.more_btn = QPushButton(tr("更多... (加载后续 50 条)"))
        self.more_btn.setVisible(False)
        self.more_btn.clicked.connect(self._load_more_prs)
        right_layout.addWidget(self.more_btn)

        splitter.addWidget(right_widget)
        splitter.setSizes([300, 700])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.widgets.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    def on_show(self) -> None:
        """界面显示时刷新组织列表"""
        settings = load_settings()
        current = self.org_combo.currentText()
        self.org_combo.clear()
        orgs = settings.organizations
        if settings.personal_org:
            orgs = [settings.personal_org] + orgs
        self.org_combo.addItems(orgs)
        if current in orgs:
            self.org_combo.setCurrentText(current)

    def _fetch_repos(self) -> None:
        """获取仓库列表（异步，不阻塞 UI）"""
        settings = load_settings()
        if not settings.gitcode_token:
            QMessageBox.warning(self, tr("提示"), tr("请先在设置中配置 GitCode Token"))
            return

        org = self.org_combo.currentText()
        if not org:
            QMessageBox.warning(self, tr("提示"), tr("请选择组织"))
            return

        self._set_loading(True)
        token = settings.gitcode_token
        worker = AsyncWorker(lambda: async_list_repos_in_org(org, token), self)
        worker.finished.connect(lambda repos: self._on_repos_loaded(org, repos))
        worker.failed.connect(lambda msg: self._on_load_failed("获取仓库失败", msg))
        worker.start()

    def _set_loading(self, loading: bool) -> None:
        """加载状态切换：禁用获取按钮，避免重复点击"""
        self.fetch_btn.setEnabled(not loading)
        self.org_combo.setEnabled(not loading)
        self.fetch_btn.setText(tr("加载中...") if loading else tr("获取仓库"))

    def _on_repo_selected(self, selected, _deselected) -> None:
        """选择仓库 → 加载该仓库的 PR"""
        indexes = selected.indexes()
        if not indexes:
            return
        # proxy 索引 → source 索引，再取行号
        proxy_idx = indexes[0]
        source_idx = self.repo_proxy.mapToSource(proxy_idx)
        repo = self.repo_model.get_repo(source_idx.row())
        if not repo or repo is self._current_repo:
            return
        self._current_repo = repo
        self.repo_title.setText(f"{repo.path_with_namespace}")
        # 重置分页计数，从第 1 页加载
        self._pr_page = 1
        self._load_prs(repo, start_page=1)

    def _filter_repos(self, text: str) -> None:
        """仓库名实时过滤（大小写不敏感）"""
        self.repo_proxy.setFilterFixedString(text.strip())

    def _load_prs(self, repo: Repository, start_page: int = 1) -> None:
        """加载仓库的 PR 列表（每页 50 条，CI 字段并发补全）。

        Args:
            start_page: 起始页，"更多..."从下一页继续加载
        """
        settings = load_settings()
        if not settings.gitcode_token:
            return
        # path_with_namespace 形如 "owner/repo"，拆分并清理空白
        parts = [p.strip() for p in repo.path_with_namespace.split("/", 1)]
        if len(parts) != 2 or not parts[0] or not parts[1]:
            self.log_signal.emit(f"仓库路径无法解析 owner/repo: '{repo.path_with_namespace}'\n")
            return
        owner, repo_name = parts
        token = settings.gitcode_token
        is_first = (start_page == 1)
        if is_first:
            # 首次加载：清空表格和创建者下拉框
            self._all_prs = []
            self.author_filter.blockSignals(True)
            self.author_filter.clear()
            self.author_filter.addItem("全部")
            self.author_filter.blockSignals(False)
            self._apply_filter()
            self.more_btn.setVisible(False)
        self.repo_title.setText(f"{repo.path_with_namespace}  （加载中...）")

        # 流式 worker：按当前状态筛选，每页 50 条，只拉一页
        state = self.state_filter.currentText()
        worker = AsyncWorker(
            lambda on_batch: async_list_merge_requests(
                owner, repo_name, token,
                state=state, days=self._PR_DAYS,
                per_page=50, max_pages=1, start_page=start_page, on_batch=on_batch,
            ),
            self, with_progress=True,
        )
        worker.progress.connect(lambda batch: self._on_pr_batch(repo, batch))
        worker.finished.connect(lambda _result: self._on_prs_done(repo))
        worker.failed.connect(lambda msg: self._on_load_failed("获取 PR 失败", msg))
        worker.start()

    def _on_pr_batch(self, repo: Repository, batch: list) -> None:
        """一批 PR（含 CI）到达，追加显示"""
        self._all_prs.extend(batch)
        # 刷新创建者下拉框（从已加载 PR 提取去重作者）
        self._refresh_author_filter()
        self._apply_filter()
        # 本批满 50 条 → 显示"更多..."按钮；不满 50 说明已到末尾
        self.more_btn.setVisible(len(batch) >= 50)
        self.repo_title.setText(f"{repo.path_with_namespace}  （已加载 {len(self._all_prs)} 条...）")

    def _on_prs_done(self, repo: Repository) -> None:
        """本次加载完成（一页 50 条）"""
        title = repo.path_with_namespace
        if self.more_btn.isVisible():
            title += f"  （已加载 {len(self._all_prs)} 条，点击更多加载后续）"
        else:
            title += f"  （共 {len(self._all_prs)} 条）"
        self.repo_title.setText(title)
        self.log_signal.emit(f"仓库 '{repo.name}' 已加载 {len(self._all_prs)} 个 PR\n")
        # 恢复"更多..."按钮状态
        self.more_btn.setEnabled(True)
        self.more_btn.setText(tr("更多... (加载后续 50 条)"))

    def _load_more_prs(self) -> None:
        """点击"更多..."：加载下一页 50 条"""
        if not self._current_repo:
            return
        self._pr_page += 1
        self._load_prs(self._current_repo, start_page=self._pr_page)
        self.more_btn.setEnabled(False)
        self.more_btn.setText(tr("加载中..."))

    def _on_repos_loaded(self, org: str, repos: list) -> None:
        """仓库列表加载完成回调"""
        self._repos = repos
        self.repo_model.set_repos(repos)
        self.repo_title.setText(f"组织 '{org}' 共 {len(repos)} 个仓库")
        self.log_signal.emit(f"组织 '{org}' 共有 {len(repos)} 个仓库\n")
        self._set_loading(False)

    def _on_load_failed(self, prefix: str, msg: str) -> None:
        """加载失败回调"""
        # 清理标题中的加载进度提示（取 "  （" 之前的仓库名）
        title = self.repo_title.text().split("  （")[0].strip()
        if title:
            self.repo_title.setText(title)
        self.log_signal.emit(f"{prefix}: {msg}\n")
        self._set_loading(False)
        # 恢复"更多..."按钮
        self.more_btn.setEnabled(True)
        self.more_btn.setText(tr("更多... (加载后续 50 条)"))

    def _apply_filter(self) -> None:
        """关键字本地过滤（不重新请求），刷新表格"""
        filtered = self._filter_prs()
        self._filtered_prs = filtered
        self.pr_model.set_prs(filtered)
        # 标题列多行换行：按内容调整行高
        self.pr_table.resizeRowsToContents()

    def _on_state_filter_changed(self, _state: str) -> None:
        """状态筛选变化：重新拉取该状态的 PR（只拉第一页 50 条）"""
        if self._current_repo:
            self._pr_page = 1
            self._load_prs(self._current_repo, start_page=1)

    def _filter_prs(self) -> list:
        """本地过滤：创建者 + 标题关键字（状态由服务端筛选）"""
        author = self.author_filter.currentText().strip()
        keyword = self.search_edit.text().strip().lower()
        author_filter_on = author and author != "全部"

        filtered = []
        for pr in self._all_prs:
            # 创建者精确过滤
            if author_filter_on and pr.author_name != author:
                continue
            # 标题关键字模糊过滤
            if keyword and keyword not in pr.title.lower():
                continue
            filtered.append(pr)
        return filtered

    def _refresh_author_filter(self) -> None:
        """从已加载的 PR 中提取去重创建者，刷新下拉框（保留当前选择）"""
        current = self.author_filter.currentText()
        # 收集去重作者（按名字，空名跳过）
        seen = []
        for pr in self._all_prs:
            name = pr.author_name.strip() if pr.author_name else ""
            if name and name not in seen:
                seen.append(name)
        seen.sort()
        # 临时断开信号，避免重建时触发过滤
        self.author_filter.blockSignals(True)
        self.author_filter.clear()
        self.author_filter.addItem("全部")
        self.author_filter.addItems(seen)
        # 恢复之前的选择（若仍存在）
        idx = self.author_filter.findText(current) if current else 0
        self.author_filter.setCurrentIndex(idx if idx >= 0 else 0)
        self.author_filter.blockSignals(False)

    def _on_pr_double_clicked(self, index) -> None:
        """双击打开 PR 链接（index 为 QModelIndex）"""
        pr = self.pr_model.get_pr(index.row())
        if pr and pr.url:
            import webbrowser
            webbrowser.open(pr.url)

    def _copy_selected_cell(self) -> None:
        """Ctrl+C 复制当前选中单元格"""
        from PyQt6.QtGui import QGuiApplication
        index = self.pr_table.currentIndex()
        if not index.isValid():
            return
        item = self.pr_model.item(index.row(), index.column())
        text = item.text() if item else ""
        if text:
            QGuiApplication.clipboard().setText(text)
            self.log_signal.emit(f"已复制: {text[:80]}{'...' if len(text) > 80 else ''}\n")

    def _show_pr_context_menu(self, pos) -> None:
        """右键菜单：复制单元格 / 复制整行 / 复制PR地址 / 打开链接"""
        from ui.widgets.qt import QMenu
        from PyQt6.QtGui import QGuiApplication
        index = self.pr_table.indexAt(pos)
        if not index.isValid():
            return
        row = index.row()
        col = index.column()
        pr = self.pr_model.get_pr(row)
        if not pr:
            return

        # 单元格文本
        cell_item = self.pr_model.item(row, col)
        cell_text = cell_item.text() if cell_item else ""

        menu = QMenu(self.pr_table)
        act_copy_cell = menu.addAction(f"复制单元格") if cell_text else None
        act_copy_row = menu.addAction(tr("复制整行"))
        menu.addSeparator()
        act_copy_url = menu.addAction(tr("复制 PR 地址")) if pr.url else None
        act_open = menu.addAction(tr("在浏览器打开")) if pr.url else None

        action = menu.exec(self.pr_table.viewport().mapToGlobal(pos))

        def _copy(text: str, label: str) -> None:
            QGuiApplication.clipboard().setText(text)
            self.log_signal.emit(f"已复制{label}: {text[:80]}{'...' if len(text) > 80 else ''}\n")

        if action is act_copy_cell:
            _copy(cell_text, "单元格")
        elif action is act_copy_row:
            # 整行：各列文本用制表符分隔，方便粘贴到 Excel
            row_text = "\t".join(
                (self.pr_model.item(row, c).text() if self.pr_model.item(row, c) else "")
                for c in range(self.pr_model.columnCount())
            )
            _copy(row_text, "整行")
        elif action is act_copy_url:
            _copy(pr.url, "PR 地址")
        elif action is act_open:
            import webbrowser
            webbrowser.open(pr.url)
