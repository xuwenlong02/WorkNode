"""知识库管理界面 - 使用 QFileSystemModel + QTreeView 实现懒加载目录树"""

from ui.i18n import tr
import os
from typing import Optional

from ui.widgets.qt import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTreeView,
    QLabel, QSplitter, QTextEdit, QMessageBox, QFileDialog, QProgressBar, QMenu,
    QAbstractItemView,
)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QModelIndex
from PyQt6.QtGui import QFileSystemModel

from config.settings import load_settings
from core.knowledge_base import KnowledgeEngine, SimpleSummarizer, FileScanner


class ScanWorker(QThread):
    """后台扫描线程"""
    progress = pyqtSignal(int, int)       # (current, total)
    file_scanned = pyqtSignal(str)         # 当前扫描的文件路径
    finished_signal = pyqtSignal(int)     # count
    error = pyqtSignal(str)

    def __init__(self, engine: KnowledgeEngine, root_dir: str, force_rebuild: bool = False):
        super().__init__()
        self.engine = engine
        self.root_dir = root_dir
        self.force_rebuild = force_rebuild
        self.summarizer = SimpleSummarizer()
        self.scanner = FileScanner(engine, self.summarizer)
        # 连接扫描器的进度回调到信号
        self.scanner.on_progress = self._on_file_progress

    def _on_file_progress(self, file_path: str):
        """文件扫描进度回调"""
        self.file_scanned.emit(file_path)

    def run(self):
        try:
            count = self.scanner.scan_directory(self.root_dir, self.force_rebuild)
            self.finished_signal.emit(count)
        except Exception as e:
            self.error.emit(str(e))


class KnowledgeBasePanel(QWidget):
    """知识库管理界面"""

    log_signal = pyqtSignal(str)

    # 支持的文件扩展名（用于 QFileSystemModel 过滤）
    SUPPORTED_EXTS = {'.py', '.md', '.txt', '.json', '.yaml', '.yml',
                      '.html', '.css', '.js', '.ts', '.java', '.cpp',
                      '.h', '.c', '.cfg', '.conf', '.ini', '.toml'}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._engine: Optional[KnowledgeEngine] = None
        self._engine_initialized = False
        self._fs_model = None  # QFileSystemModel 实例
        self._setup_ui()

    def _init_engine(self):
        """初始化知识库引擎（延迟加载）"""
        if self._engine is not None or self._engine_initialized:
            return
        self._engine_initialized = True
        try:
            settings = load_settings()
            kb_path = settings.knowledge_path or os.path.join(os.getcwd(), "knowledge_base")
            chroma_dir = os.path.join(kb_path, ".chroma")
            os.makedirs(chroma_dir, exist_ok=True)
            self._engine = KnowledgeEngine(persist_dir=chroma_dir)
            count = self._engine.count()
            self.stats_label.setText(f"文件数: {count}")
        except Exception as e:
            self.log_signal.emit(f"知识库引擎初始化失败: {e}\n")
            self._engine = None

    def _setup_ui(self):
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(8, 8, 8, 8)

        # 顶部工具栏
        top_layout = QHBoxLayout()

        self.scan_btn = QPushButton(tr("🔍 扫描目录"))
        self.scan_btn.clicked.connect(self._on_scan)
        top_layout.addWidget(self.scan_btn)

        self.rebuild_btn = QPushButton(tr("🔄 重建知识库"))
        self.rebuild_btn.clicked.connect(lambda: self._on_scan(force_rebuild=True))
        top_layout.addWidget(self.rebuild_btn)

        self.stats_label = QLabel(tr("文件数: 0"))
        top_layout.addWidget(self.stats_label)

        self.download_model_btn = QPushButton(tr("⬇️ 下载模型"))
        self.download_model_btn.clicked.connect(self._on_download_model)
        top_layout.addWidget(self.download_model_btn)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # 扫描日志区域（显示当前扫描的文件）
        self._scan_log_text = QTextEdit()
        self._scan_log_text.setReadOnly(True)
        self._scan_log_text.setPlaceholderText(tr("扫描日志将显示在这里..."))
        self._scan_log_text.setMaximumHeight(120)
        self._scan_log_text.setStyleSheet("font-size: 11px; font-family: Consolas, monospace;")
        layout.addWidget(QLabel(tr("📋 扫描日志:")))
        layout.addWidget(self._scan_log_text)

        # 中间分割器
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧文件树（使用 QFileSystemModel + QTreeView 实现懒加载）
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel(tr("📁 知识库文件")))

        self.file_tree = QTreeView()
        self.file_tree.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.file_tree.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.file_tree.clicked.connect(self._on_tree_item_clicked)
        self.file_tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.file_tree.customContextMenuRequested.connect(self._show_context_menu)
        from ui.components.local_path_actions import LocalPathActions
        self.file_actions = LocalPathActions(self.file_tree,
            root_path=lambda: self._fs_model.rootPath() if self._fs_model else '')
        self.file_actions.changed.connect(lambda _path: self._setup_fs_model())
        self.file_actions.deleted.connect(self._local_file_removed)
        self.file_actions.renamed.connect(lambda old, _new: self._local_file_removed(old))
        left_layout.addWidget(self.file_tree)
        splitter.addWidget(left_widget)

        # 右侧详情
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 4, 4, 4)

        # 文件信息
        info_group = QWidget()
        info_layout = QVBoxLayout(info_group)
        info_layout.setContentsMargins(0, 0, 0, 0)

        self.file_path_label = QLabel(tr("路径: -"))
        self.file_path_label.setWordWrap(True)
        info_layout.addWidget(self.file_path_label)

        self.file_summary_label = QLabel(tr("摘要: -"))
        self.file_summary_label.setWordWrap(True)
        info_layout.addWidget(self.file_summary_label)

        right_layout.addWidget(info_group)

        # 摘要内容
        right_layout.addWidget(QLabel(tr("📄 文件摘要:")))
        self.summary_text = QTextEdit()
        self.summary_text.setReadOnly(True)
        self.summary_text.setPlaceholderText(tr("选择一个文件查看摘要..."))
        right_layout.addWidget(self.summary_text, 1)

        # 相似文件
        right_layout.addWidget(QLabel(tr("🔍 相似文件:")))
        self.similar_list = QTreeView()
        self.similar_list.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.similar_list.setHeaderHidden(True)
        self.similar_list.clicked.connect(self._on_similar_selected)
        from ui.components.local_path_menu import bind_path_menu
        bind_path_menu(self.similar_list,
            lambda point: self.similar_list.indexAt(point).siblingAtColumn(0).data(Qt.ItemDataRole.UserRole) or '',
            actions=self.file_actions, preview=self._on_file_selected)
        right_layout.addWidget(self.similar_list)

        right_layout.addStretch()
        splitter.addWidget(right_widget)

        splitter.setSizes([400, 600])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        layout.addWidget(splitter, 1)

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.widgets.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    def on_show(self):
        """显示时初始化引擎并设置 QFileSystemModel"""
        self._init_engine()
        self._setup_fs_model()

    # 界面显示时跳过的目录（与 scanner.py 保持一致）
    SKIP_DIRS = {'.chroma', '__pycache__', '.git', '.venv', 'venv', 'node_modules', '.idea', '.vscode'}

    def _setup_fs_model(self):
        """设置 QFileSystemModel，实现懒加载目录树"""
        try:
            settings = load_settings()
            kb_path = settings.knowledge_path
            if not kb_path or not os.path.exists(kb_path):
                return

            # 如果 model 已存在且根路径相同，跳过
            if self._fs_model is not None:
                current_root = self._fs_model.rootPath()
                if os.path.normpath(current_root) == os.path.normpath(kb_path):
                    return

            # 创建 QFileSystemModel
            self._fs_model = QFileSystemModel()
            self._fs_model.setRootPath(kb_path)

            # 设置名称过滤器（只显示支持的文件类型）
            self._fs_model.setNameFilterDisables(False)
            filters = [f"*{ext}" for ext in self.SUPPORTED_EXTS]
            self._fs_model.setNameFilters(filters)

            # 应用到 TreeView
            self.file_tree.setModel(self._fs_model)
            self.file_tree.setRootIndex(self._fs_model.index(kb_path))

            # 隐藏不需要的列（大小、类型、修改日期），只显示文件名
            self.file_tree.setColumnHidden(1, True)  # 大小
            self.file_tree.setColumnHidden(2, True)  # 类型
            self.file_tree.setColumnHidden(3, True)  # 修改日期

            # 展开第一层
            self.file_tree.expandToDepth(0)

        except Exception as e:
            self.log_signal.emit(f"设置文件系统模型失败: {e}\n")

    def _on_tree_item_clicked(self, index: QModelIndex):
        """TreeView 项点击事件"""
        if not self._fs_model:
            return

        file_path = self._fs_model.filePath(index)
        if not file_path:
            return

        # 如果是目录，展开/折叠
        if self._fs_model.isDir(index):
            return

        # 文件被选中
        self._on_file_selected(file_path)

    def _on_file_selected(self, file_path: str):
        """选择文件"""
        self.file_path_label.setText(f"路径: {file_path}")

        # 获取摘要
        try:
            results = self._engine.collection.get(ids=[file_path])
            if results and results.get('metadatas'):
                summary = results['metadatas'][0].get('summary', '无摘要')
                self.file_summary_label.setText(f"摘要: {summary[:100]}...")
                self.summary_text.setText(summary)
        except Exception as e:
            self.file_summary_label.setText(f"摘要: 获取失败 - {e}")
            self.summary_text.setText("")

        # 查找相似文件
        self._refresh_similar_files(file_path)

    def _refresh_similar_files(self, file_path: str):
        """刷新相似文件列表"""
        # 使用简单的列表模型显示相似文件
        from PyQt6.QtGui import QStandardItemModel, QStandardItem

        model = QStandardItemModel()
        model.setHorizontalHeaderLabels([tr("文件路径"), tr("相似度")])

        try:
            results = self._engine.search(file_path, top_k=5)
            for r in results:
                if r['path'] == file_path:
                    continue
                path_item = QStandardItem(r['path'])
                path_item.setData(r['path'], Qt.ItemDataRole.UserRole)
                score_item = QStandardItem(f"{r['score']:.2f}")
                model.appendRow([path_item, score_item])
        except Exception as e:
            self.log_signal.emit(f"查找相似文件失败: {e}\n")

        self.similar_list.setModel(model)
        self.similar_list.setHeaderHidden(False)
        self.similar_list.header().setStretchLastSection(True)

    def _on_similar_selected(self, index: QModelIndex):
        """选择相似文件"""
        from PyQt6.QtGui import QStandardItemModel
        model = self.similar_list.model()
        if model is None:
            return
        path_item = model.itemFromIndex(index.siblingAtColumn(0))
        if path_item:
            file_path = path_item.data(Qt.ItemDataRole.UserRole)
            if file_path:
                self._on_file_selected(file_path)

    def _on_scan(self, force_rebuild: bool = False):
        """扫描目录"""
        self._init_engine()
        if self._engine is None:
            QMessageBox.warning(self, tr("提示"), tr("知识库引擎初始化失败，请检查网络连接或配置"))
            return

        settings = load_settings()
        kb_path = settings.knowledge_path or os.path.join(os.getcwd(), "knowledge_base")

        if not os.path.exists(kb_path):
            QMessageBox.warning(self, tr("提示"), f"知识库路径不存在: {kb_path}")
            return

        self.scan_btn.setEnabled(False)
        self.rebuild_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 无限进度

        # 清空扫描日志并显示开始信息
        self._clear_scan_log()
        self._append_scan_log(f"开始扫描: {kb_path}")
        if force_rebuild:
            self._append_scan_log("模式: 强制重建（忽略缓存）")
        else:
            self._append_scan_log("模式: 增量更新（跳过未修改文件）")

        self.worker = ScanWorker(self._engine, kb_path, force_rebuild)
        self.worker.file_scanned.connect(self._on_file_scanned)
        self.worker.finished_signal.connect(self._on_scan_finished)
        self.worker.error.connect(self._on_scan_error)
        self.worker.start()

    def _on_file_scanned(self, file_path: str):
        """扫描单个文件完成回调"""
        self._append_scan_log(f"  ✓ {os.path.basename(file_path)}")

    def _clear_scan_log(self):
        """清空扫描日志区域"""
        if hasattr(self, '_scan_log_text'):
            self._scan_log_text.clear()

    def _append_scan_log(self, text: str):
        """追加扫描日志"""
        if hasattr(self, '_scan_log_text'):
            self._scan_log_text.append(text)
            # 自动滚动到底部
            scrollbar = self._scan_log_text.verticalScrollBar()
            if scrollbar:
                scrollbar.setValue(scrollbar.maximum())

    def _on_scan_finished(self, count: int):
        """扫描完成"""
        self.scan_btn.setEnabled(True)
        self.rebuild_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self._append_scan_log(f"\n扫描完成，共处理 {count} 个文件")
        # 更新文件数统计
        try:
            total = self._engine.count()
            self.stats_label.setText(f"文件数: {total}")
        except Exception:
            pass
        self._setup_fs_model()  # 刷新文件树
        self.log_signal.emit(f"知识库扫描完成，共 {count} 个文件\n")
        QMessageBox.information(self, tr("完成"), f"知识库扫描完成，共 {count} 个文件")

    def _on_scan_error(self, error: str):
        """扫描错误"""
        self.scan_btn.setEnabled(True)
        self.rebuild_btn.setEnabled(True)
        self.progress_bar.setVisible(False)
        self._append_scan_log(f"\n扫描失败: {error}")
        self.log_signal.emit(f"知识库扫描失败: {error}\n")
        QMessageBox.critical(self, tr("错误"), f"知识库扫描失败: {error}")

    def _show_context_menu(self, position):
        """显示右键菜单"""
        index = self.file_tree.indexAt(position)
        if not index.isValid():
            return

        file_path = self._fs_model.filePath(index)
        if not file_path:
            return

        from ui.components.local_path_menu import build_path_menu
        current = self._fs_model.filePath(self.file_tree.rootIndex())
        root = self._fs_model.rootPath()
        navigate = lambda path: self.file_tree.setRootIndex(self._fs_model.index(path))
        menu = build_path_menu(self.file_actions, file_path, parent=self,
            reload=self._setup_fs_model,
            preview=lambda path: self._on_tree_item_clicked(self._fs_model.index(path)),
            set_base=navigate,
            up=(lambda: bool(current and os.path.dirname(current) != current), lambda: navigate(os.path.dirname(current))),
            root=(lambda: current != root, lambda: navigate(root)))
        try:
            menu.exec(self.file_tree.viewport().mapToGlobal(position))
        finally:
            menu.deleteLater()

    def _local_file_removed(self, path):
        if self._engine is not None:
            try:
                self._engine.delete_file(path)
            except Exception as error:
                self.log_signal.emit('知识库索引更新失败：' + str(error) + '\n')
        self._setup_fs_model()

    def _on_download_model(self):
        """下载模型按钮点击"""
        reply = QMessageBox.question(
            self, tr("下载模型"),
            tr("将从 Gitee 下载 all-MiniLM-L6-v2 模型（约 80MB），是否继续？"),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply != QMessageBox.StandardButton.Yes:
            return

        self.download_model_btn.setEnabled(False)
        self.download_model_btn.setText(tr("⬇️ 下载中..."))
        self.log_signal.emit("开始下载模型...\n")

        # 在后台线程下载
        self._download_thread = QThread()
        self._download_thread.run = self._download_model_worker
        self._download_thread.start()

    def _download_model_worker(self):
        """后台下载模型"""
        try:
            success, message = KnowledgeEngine.download_model()
            if success:
                self.log_signal.emit(f"模型下载成功: {message}\n")
                self._engine = None
                self._init_engine()
                self._setup_fs_model()
            else:
                self.log_signal.emit(f"模型下载失败: {message}\n")
        except Exception as e:
            self.log_signal.emit(f"模型下载异常: {e}\n")
        finally:
            self.download_model_btn.setEnabled(True)
            self.download_model_btn.setText(tr("⬇️ 下载模型"))

    def _delete_file(self, file_path: str):
        """删除文件"""
        self._init_engine()
        if self._engine is None:
            QMessageBox.warning(self, tr("提示"), tr("知识库引擎未初始化"))
            return
        reply = QMessageBox.question(
            self, tr("确认"), f"确定要从知识库中删除该文件吗？\n{file_path}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self._engine.delete_file(file_path)
                self._setup_fs_model()
                self.log_signal.emit(f"已从知识库删除: {file_path}\n")
            except Exception as e:
                self.log_signal.emit(f"删除失败: {e}\n")
