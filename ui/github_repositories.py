"""Shared repository discovery page with per-source ranking and documentation."""
from ui.i18n import tr
import threading
from datetime import datetime, timezone

from PyQt6.QtCore import QObject, Qt, QUrl, pyqtSignal
from PyQt6.QtGui import QDesktopServices, QGuiApplication
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QProgressBar,
    QPushButton,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from config.settings import load_settings
from core.repositories.sources import SOURCES, create_catalog, settings_tokens
from core.repositories.readme_sections import extract_sections
from ui.components.github_repository_delegate import (
    STATE_ROLE,
    configure_repository_list,
)
from ui.widgets.markdown_document import MarkdownDocument as RepositoryDocument
from utils.async_worker import run_cpu


class _CatalogEvents(QObject):
    catalog = pyqtSignal(object)
    detail = pyqtSignal(object)
    progress = pyqtSignal(object)


class RepositoryCatalogPage(QWidget):
    log_signal = pyqtSignal(str)
    explore_requested = pyqtSignal(object)

    def __init__(self, parent=None, *, provider='github', service=None, runner=run_cpu, preview_factory=None):
        super().__init__(parent)
        self.source = SOURCES[provider]
        self._default_service = service is None
        self.service = service or create_catalog(provider)
        self._runner = runner
        self._preview_factory = preview_factory
        self._snapshot = None
        self._details = {}
        self._received = set()
        self._items = {}
        self._started = self._busy = self._closed = False
        self._generation = 0
        self._cancelled = threading.Event()
        self._events = self._job = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        title = QLabel(self.source.label + ' · ' + self.source.title)
        title.setObjectName('repositoryPageTitle')
        top.addWidget(title)
        top.addStretch()
        self.refresh_btn = QPushButton(tr('刷新榜单'))
        self.refresh_btn.clicked.connect(lambda: self.load(force=True))
        self.retry_btn = QPushButton(tr('继续获取介绍'))
        self.retry_btn.clicked.connect(lambda: self.load())
        self.stop_btn = QPushButton(tr('停止获取'))
        self.stop_btn.clicked.connect(self.stop)
        for button in (self.refresh_btn, self.retry_btn, self.stop_btn):
            top.addWidget(button)
        layout.addLayout(top)
        self.source_label = QLabel(self.source.source + '\n' + self.source.scope)
        self.source_label.setWordWrap(True)
        self.source_label.setTextFormat(Qt.TextFormat.PlainText)
        self.source_label.setObjectName('repositoryMuted')
        layout.addWidget(self.source_label)
        self.snapshot_label = QLabel(tr('首次进入自动获取榜单，之后优先使用缓存。'))
        self.snapshot_label.setWordWrap(True)
        self.snapshot_label.setObjectName('repositoryMuted')
        layout.addWidget(self.snapshot_label)
        self.splitter = QSplitter(Qt.Orientation.Horizontal)
        left = QWidget()
        left.setMinimumWidth(310)
        column = QVBoxLayout(left)
        column.setContentsMargins(0, 0, 6, 0)
        list_title = QLabel(tr('热门仓库'))
        list_title.setObjectName('repositorySectionTitle')
        column.addWidget(list_title)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('搜索仓库、功能介绍…'))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        column.addWidget(self.search)
        self.language = ChoiceBox()
        self.language.addItem('全部语言')
        self.language.currentTextChanged.connect(self._filter)
        column.addWidget(self.language)
        self.repo_list = QListWidget()
        configure_repository_list(self.repo_list)
        self.repo_list.currentItemChanged.connect(self._selected)
        column.addWidget(self.repo_list, 1)
        self.count_label = QLabel(tr('等待获取日榜'))
        self.count_label.setObjectName('repositoryMuted')
        column.addWidget(self.count_label)
        self.splitter.addWidget(left)
        right = QWidget()
        right.setMinimumWidth(300)
        details = QVBoxLayout(right)
        details.setContentsMargins(6, 0, 0, 0)
        self.repo_title = QLabel(tr('选择仓库，查看功能、用法和使用场景'))
        self.repo_title.setTextFormat(Qt.TextFormat.PlainText)
        self.repo_title.setWordWrap(True)
        self.repo_title.setStyleSheet('font-size:17px; font-weight:600;')
        self.repo_meta = QLabel('')
        self.repo_meta.setTextFormat(Qt.TextFormat.PlainText)
        self.repo_meta.setWordWrap(True)
        details.addWidget(self.repo_title)
        details.addWidget(self.repo_meta)
        actions = QHBoxLayout()
        self.open_btn = QPushButton('打开 ' + self.source.label)
        self.open_btn.clicked.connect(self._open_repository)
        self.copy_btn = QPushButton(tr('复制仓库地址'))
        self.copy_btn.clicked.connect(self._copy_repository)
        actions.addWidget(self.open_btn)
        actions.addWidget(self.copy_btn)
        self.explore_btn = QPushButton(tr('AI 问答与探索'))
        self.explore_btn.clicked.connect(lambda: self.explore_requested.emit(self.current_repo()))
        actions.addWidget(self.explore_btn)
        actions.addStretch()
        details.addLayout(actions)
        self.documents = QTabWidget()
        self.overview = RepositoryDocument(preview_factory=self._preview_factory, link_tabs=self.documents)
        self.readme = RepositoryDocument(preview_factory=self._preview_factory, link_tabs=self.documents)
        self.documents.addTab(self.overview, tr('功能、用法与场景'))
        self.documents.addTab(self.readme, tr('README 原文'))
        details.addWidget(self.documents, 1)
        self.splitter.addWidget(right)
        self.splitter.setSizes([410, 830])
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        layout.addWidget(self.splitter, 1)
        footer = QHBoxLayout()
        self.status = QLabel(tr('就绪'))
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        footer.addWidget(self.status, 1)
        self.progress = QProgressBar()
        self.progress.setMaximumWidth(180)
        footer.addWidget(self.progress)
        layout.addLayout(footer)
        self._set_busy(False)
        self._selected()

    def on_show(self):
        if not self._started or (self._snapshot and not self.service.is_fresh_snapshot(self._snapshot)):
            self.load()

    def _set_busy(self, busy):
        self._busy = busy
        self.refresh_btn.setEnabled(not busy and not self._closed)
        self.retry_btn.setEnabled(not busy and not self._closed)
        self.stop_btn.setEnabled(busy and not self._cancelled.is_set())
        self.progress.setVisible(busy)

    def load(self, *, force=False):
        if self._busy or self._closed:
            return
        if self._default_service:
            self.service.api.token = settings_tokens(load_settings())[self.source.id]
        self._started = True
        self._generation += 1
        self._received.clear()
        generation = self._generation
        self._cancelled = cancelled = threading.Event()
        self.progress.setRange(0, 0)
        self.status.setText(tr('正在获取每日热门仓库…'))
        self._set_busy(True)
        events = _CatalogEvents()
        self._events = events
        events.catalog.connect(self._catalog_loaded)
        events.detail.connect(self._detail_loaded)
        events.progress.connect(self._progress_changed)
        service = self.service

        def execute():
            def emit(signal, value):
                if not cancelled.is_set():
                    signal.emit((generation, value))
            message = service.collect(cancelled,
                lambda snapshot: emit(events.catalog, snapshot),
                lambda name, detail: emit(events.detail, (name, detail)),
                lambda message: emit(events.progress, message), force=force)
            return generation, message
        self._job = self._runner(execute, self._finished, self._failed)

    def _accept(self, generation):
        return not self._closed and generation == self._generation and not self._cancelled.is_set()

    def _catalog_loaded(self, event):
        generation, snapshot = event
        if not self._accept(generation):
            return
        self._snapshot = snapshot
        selected_language = self.language.currentText()
        self.language.blockSignals(True)
        self.language.clear()
        self.language.addItems(['全部语言'] + sorted({r.language for r in snapshot.repos if r.language}))
        self.language.setCurrentText(selected_language if self.language.findText(selected_language) >= 0 else '全部语言')
        self.language.blockSignals(False)
        at = datetime.fromtimestamp(snapshot.fetched_at, timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M')
        self.snapshot_label.setText(f'{"缓存榜单" if snapshot.cached else "榜单获取时间"}：{at} · '
                                   f'{snapshot.candidates} 个候选，展示 {len(snapshot.repos)} 个仓库'
                                   + ('\n' + snapshot.warning if snapshot.warning else ''))
        self.progress.setRange(0, len(snapshot.repos))
        self.progress.setValue(0)
        self._filter()

    def _filter(self, *_):
        current = self.current_repo()
        selected = current.full_name if current else ''
        needle = self.search.text().strip().casefold()
        language = self.language.currentText()
        self.repo_list.blockSignals(True)
        self.repo_list.clear()
        self._items.clear()
        for rank, repo in enumerate(self._snapshot.repos if self._snapshot else (), 1):
            if language != '全部语言' and repo.language != language:
                continue
            if needle and needle not in (repo.full_name + ' ' + repo.description).casefold():
                continue
            item = QListWidgetItem()
            item.setData(Qt.ItemDataRole.UserRole, repo)
            item.setData(Qt.ItemDataRole.UserRole + 1, rank)
            self._items[repo.full_name] = item
            self._update_item(item)
            self.repo_list.addItem(item)
            if repo.full_name == selected:
                self.repo_list.setCurrentItem(item)
        if self.repo_list.currentRow() < 0 and self.repo_list.count():
            self.repo_list.setCurrentRow(0)
        self.repo_list.blockSignals(False)
        self.count_label.setText(f'显示 {self.repo_list.count()} / {len(self._snapshot.repos) if self._snapshot else 0} 个仓库')
        self._selected()

    def _update_item(self, item):
        repo = item.data(Qt.ItemDataRole.UserRole)
        rank = item.data(Qt.ItemDataRole.UserRole + 1)
        detail = self._details.get(repo.full_name)
        state = ('获取失败' if detail.error else '已获取介绍') if detail else '待获取介绍'
        item.setData(STATE_ROLE, state)
        item.setText(f'#{rank:02d}  {repo.full_name}\n'
                     f'{repo.metric}\n'
                     f'{repo.language or "未标注语言"} · {state}\n{repo.description}')
        item.setToolTip(f'{repo.full_name}\n{repo.description}\n'
                        f'{repo.metric}\n{repo.url}')

    def current_repo(self):
        item = self.repo_list.currentItem()
        return item.data(Qt.ItemDataRole.UserRole) if item else None

    def _selected(self, *_):
        repo = self.current_repo()
        self.open_btn.setEnabled(repo is not None)
        self.copy_btn.setEnabled(repo is not None)
        self.explore_btn.setEnabled(repo is not None)
        if repo is None:
            self.repo_title.setText(tr('选择仓库，查看功能、用法和使用场景'))
            self.repo_meta.clear()
            self.overview.clear()
            self.readme.clear()
            return
        self.repo_title.setText(repo.full_name)
        self.repo_meta.setText(f'{repo.metric} · {repo.language or "未标注语言"}')
        detail = self._details.get(repo.full_name)
        source = detail.url if detail else repo.url + '#readme'
        text = detail.markdown if detail else ''
        sections = extract_sections(text, repo.description)
        note = ('正在等待后台获取 README。' if self._busy else '点击“继续获取介绍”获取 README。')
        if detail:
            at = datetime.fromtimestamp(detail.fetched_at, timezone.utc).astimezone().strftime('%Y-%m-%d %H:%M')
            note = detail.error or f'摘录自仓库说明与 README · 获取时间 {at}'
            if not detail.markdown and not detail.error:
                note = '仓库未提供可读取的 README。'
        markdown = f'{note}\n\n'
        for key, title in (('features', '功能介绍'), ('usage', '用法'), ('scenarios', '使用场景')):
            markdown += f'## {title}\n\n' + (sections[key] or ('README 未明确提供该部分，请查看原文。' if detail else '等待获取 README…')) + '\n\n'
        markdown += f'[查看 {self.source.label} 原文]({source})'
        self.overview.show_markdown(markdown, source)
        self.readme.show_markdown(text or note, source)

    def _detail_loaded(self, event):
        generation, (name, detail) = event
        if not self._accept(generation):
            return
        self._details[name] = detail
        self._received.add(name)
        if name in self._items:
            self._update_item(self._items[name])
        self.progress.setValue(sum(repo.full_name in self._received for repo in self._snapshot.repos))
        current = self.current_repo()
        if current and current.full_name == name:
            self._selected()

    def _progress_changed(self, event):
        generation, message = event
        if self._accept(generation):
            self.status.setText(message)

    def _finished(self, result):
        generation, message = result
        if self._closed or generation != self._generation:
            return
        self._set_busy(False)
        self.status.setText(message)
        self.log_signal.emit(self.source.label + ' 仓库：' + message + '\n')
        self._selected()

    def _failed(self, message):
        if not self._closed:
            self._set_busy(False)
            self.status.setText(message)
            self.log_signal.emit(self.source.label + ' 仓库获取失败：' + message + '\n')
            self._selected()

    def stop(self):
        self._cancelled.set()
        self.stop_btn.setEnabled(False)
        self.status.setText(tr('正在停止获取，已显示的内容会保留。'))

    def shutdown(self):
        self._closed = True
        self._cancelled.set()
        return True

    def _open_repository(self):
        repo = self.current_repo()
        if repo:
            QDesktopServices.openUrl(QUrl(repo.url))

    def _copy_repository(self):
        repo = self.current_repo()
        if repo:
            QGuiApplication.clipboard().setText(repo.url)


class GitHubRepositoriesPage(RepositoryCatalogPage):
    """Keep the existing entry point while other forges share the same page."""
