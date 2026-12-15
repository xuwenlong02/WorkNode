"""编辑器面板

包含文件树、编辑器标签页、AI 联动按钮的完整编辑器面板。
"""

from ui.i18n import tr
import os

from ui.widgets.qt import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTabWidget, QLabel, QToolBar,
    QMessageBox, QMenu, QInputDialog, QTreeWidget, QTreeWidgetItem, QToolButton,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QAction, QFont, QIcon, QKeySequence, QShortcut

from .editor_widget import EditorWidget
from .file_tree_widget import FileTreeWidget
from ui.widgets.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links, set_preview_document
from core.documents.editable_documents import is_editable_document
from core.documents.working_copy import WorkingCopy, SaveConflict, document_uri, read_revision
from ui.file_editors.host import FileEditorHost
# 右下角悬浮显示按钮与铺满/纵向全屏：与工作产出页共用同一套控件（勿另写平行实现）
from ui.work_products.display import ProductsDisplay
from ui.work_products.display_controls import DisplayControls
from ui.work_products.vertical_reader import VerticalReader


def _detect_line_ending(content: str) -> str:
    """检测文本的换行符风格。

    Returns:
        'crlf' 表示 \\r\\n (Windows)
        'cr'   表示 \\r (Classic Mac)
        'lf'   表示 \\n (Unix/Linux/macOS)
    """
    if "\r\n" in content:
        return "crlf"
    elif "\r" in content:
        return "cr"
    return "lf"


def _normalize_to_lf(content: str) -> str:
    """将内容中的换行符统一为 LF（用于 Monaco Editor 内部）。"""
    return content.replace("\r\n", "\n").replace("\r", "\n")


def _restore_line_endings(content: str, line_ending: str) -> str:
    """根据指定的换行符风格恢复保存内容的换行符。

    Args:
        content: Monaco Editor 返回的 LF 格式内容。
        line_ending: 目标换行符风格 ('crlf', 'cr', 'lf')。

    Returns:
        恢复换行符后的内容。
    """
    if line_ending == "crlf":
        return content.replace("\n", "\r\n")
    elif line_ending == "cr":
        return content.replace("\n", "\r")
    return content


class EditorPanel(QWidget):
    """编辑器面板"""

    # 信号
    file_saved = pyqtSignal(str, str)  # (path, content)
    file_opened = pyqtSignal(str)  # (path) 文件被打开
    base_dir_selected = pyqtSignal(str)  # (path) 用户设置某目录为基准目录（轻量导航）
    base_dir_as_project_selected = pyqtSignal(str)  # (path) 用户把某目录作为独立项目打开
    document_changed = pyqtSignal(str, int)  # canonical URI, working-copy version
    diagnostics_ready = pyqtSignal(str, object)

    def __init__(self, parent=None, *, document_editor_factory=FileEditorHost):
        super().__init__(parent)
        self._current_project_path: str = ""
        self._open_files: dict[str, EditorWidget] = {}  # path -> EditorWidget
        self._preview_tabs: dict[str, MarkdownPreview] = {}  # path -> 预览标签页控件
        self.documents: dict[str, WorkingCopy] = {}
        self._providers = {}
        self._remote_workers = {}
        self._wrap_enabled = False
        # 预览控件工厂（测试注入点：离屏验证用 Fake 桩防 WebEngine）
        self._preview_factory = MarkdownPreview
        # 「📎 文档」共享编辑器（FileEditorHost）：Office/PDF 等二进制文档的宿主，
        # 惰性创建（首次打开时）；document_editor_factory 是测试注入点
        self._document_editor_factory = document_editor_factory
        self._document_host = None
        self._init_ui()
        # 右下角悬浮显示按钮（铺满/纵向全屏）——与工作产出页同一套实现，
        # 行为与图标完全一致；须在 _init_ui 之后建（依赖 display/vertical_reader
        # 钩子方法与 tab_widget）
        self.vertical_reader = VerticalReader(self)
        self.display = ProductsDisplay(self)
        # 编辑视图默认不铺满（勿删）：ProductsDisplay 出厂 fill=True——工作产出页
        # 有意「默认铺满」；但 💻 代码视图与任务视图共享输出 Dock（AI 输出/Log/
        # 终端按页面门控常驻），首次显示就自动隐藏它们是错的。铺满只由用户点按钮。
        self.display.set_fill(False)
        self.display_controls = DisplayControls(self)
        self._disk_timer = QTimer(self)
        self._disk_timer.setInterval(2500)
        self._disk_timer.timeout.connect(self._poll_external_changes)
        self._disk_timer.start()
        self._analysis_timer = QTimer(self)
        self._analysis_timer.setSingleShot(True)
        self._analysis_timer.setInterval(550)
        self._analysis_timer.timeout.connect(self._analyze_current)
        self._analysis_workers = {}
        self._outline = {}
        self._polling_disk = False

    def _init_ui(self):
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ===== 工具栏 =====
        # 只有当前文件标签——打开文件按钮已删（编辑器跟随项目根，不打开项目外
        # 文件）；保存/刷新迁到目录/文件右键菜单 + 仅根目录节点右缘常驻双图标
        # （见 FileTreeWidget / DirectoryActionDelegate），另有 Ctrl+S 面板级
        # 快捷键，勿回退成工具栏按钮
        toolbar = QToolBar()
        toolbar.setMovable(False)

        # 当前文件标签
        self.file_label = QLabel(tr("未选择文件"))
        self.file_label.setStyleSheet("padding: 0 10px;")
        self.file_label.setFont(QFont("Microsoft YaHei", 9))
        toolbar.addWidget(self.file_label)
        tools = QToolButton()
        tools.setText(tr("编辑 ▾"))
        tools.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(tools)
        for title, callback in (("转到行… Ctrl+G", self._goto_line),
                                ("查找 Ctrl+F", lambda: self._editor_action("actions.find")),
                                ("替换 Ctrl+H", lambda: self._editor_action("editor.action.startFindReplaceAction")),
                                ("格式化文档", lambda: self._editor_action("editor.action.formatDocument")),
                                ("与磁盘比较", self._compare_current),
                                ("刷新当前文档", self._refresh_current),
                                ("Python 文件大纲", self._show_outline)):
            menu.addAction(title).triggered.connect(callback)
        wrap = menu.addAction(tr("自动换行"))
        wrap.setCheckable(True)
        wrap.toggled.connect(self._set_word_wrap)
        tools.setMenu(menu)
        toolbar.addWidget(tools)

        layout.addWidget(toolbar)
        # 纵向全屏（VerticalReader）要收起的竖向 chrome 引用
        self._toolbar = toolbar

        # ===== 主区域：分割器（左侧文件树 + 右侧编辑器） =====
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：文件树
        self.file_tree = FileTreeWidget()
        self.file_tree.file_opened.connect(self._on_tree_file_opened)
        self.file_tree.base_dir_selected.connect(self.base_dir_selected.emit)
        self.file_tree.base_dir_as_project_selected.connect(self.base_dir_as_project_selected.emit)
        self.file_tree.preview_requested.connect(self._on_tree_preview_requested)
        # 目录右键菜单 / 💾 图标的保存请求 → 保存当前文件
        self.file_tree.save_requested.connect(self.save_current_file)
        # 文件右键「保存」（已打开保存该文件，未打开回落当前）/
        # 「刷新」（从盘重载，有未保存改动先确认）
        self.file_tree.save_file_requested.connect(self._on_tree_save_file_requested)
        self.file_tree.reload_file_requested.connect(self._on_tree_reload_file_requested)
        self.file_tree.file_renamed.connect(self._on_file_renamed)
        splitter.addWidget(self.file_tree)

        # 右侧：编辑器标签页
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.setMovable(True)
        self.tab_widget.tabCloseRequested.connect(self._on_tab_close)
        self.tab_widget.currentChanged.connect(self._on_tab_changed)
        # 预览内本地 Office/PDF 链接 → 本面板共享文档编辑器打开；其余返回 False
        # 落回默认链接页。须在 bind_preview_links 之前挂（接收器绑定时读取一次）。
        self.tab_widget.local_file_link_handler = self._open_linked_file
        from .tab_menu import EditorTabMenu
        self._tab_menu = EditorTabMenu(self)
        editor_area = QWidget()
        editor_layout = QVBoxLayout(editor_area)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.addWidget(self.tab_widget, 1)
        self.outline_tree = QTreeWidget()
        self.outline_tree.setHeaderLabels([tr("Python 大纲（双击跳转）"), tr("行")])
        self.outline_tree.setMaximumHeight(190)
        self.outline_tree.hide()
        self.outline_tree.itemDoubleClicked.connect(self._outline_activated)
        editor_layout.addWidget(self.outline_tree)
        self.session_actions_layout = QHBoxLayout()
        self.session_actions_layout.setContentsMargins(4, 6, 4, 6)
        self.session_actions_layout.setSpacing(4)
        self.session_actions_layout.addStretch(1)
        editor_layout.addLayout(self.session_actions_layout)
        splitter.addWidget(editor_area)
        # 纵向全屏引用：编辑区布局与主分割器（收 chrome / 保列宽）
        self._editor_area_layout = editor_layout

        # 设置分割比例
        splitter.setSizes([300, 700])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        self._main_splitter = splitter

        layout.addWidget(splitter, 1)
        self._content_layout = layout

        # Ctrl+S 保存（焦点在面板内任意位置触发：文件树/工具栏等普通控件走
        # QShortcut；Monaco 是 QWebEngineView、会吃掉 ShortcutOverride，由
        # EditorWidget 的 eventFilter 另发 save_requested 到同一入口——两条
        # 路径都落 save_current_file，幂等无害，对齐 ScheduleEditor 双路径先例）
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._save_shortcut.activated.connect(self.save_current_file)
        self._goto_shortcut = QShortcut(QKeySequence("Ctrl+G"), self)
        self._goto_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._goto_shortcut.activated.connect(self._goto_line)

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.widgets.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    # ---------- 公共接口 ----------

    def set_project_path(self, path: str) -> None:
        """设置项目路径（项目根目录，作为文件树「回到根目录」的目标）"""
        self._current_project_path = path
        self.file_tree.set_root_path(path, reset_original=True)
        if self._document_host is not None:
            self._document_host.set_root_path(path)

    def open_file(self, path: str) -> None:
        """打开文件"""
        path = os.path.realpath(path) if path else path
        if not path or not os.path.isfile(path):
            return

        # Office/PDF 等二进制文档 → 「📎 文档」共享编辑器（FileEditorHost），
        # 不进 Monaco 文本编辑链
        if is_editable_document(path):
            self._open_document_file(path)
            return

        # 如果文件已经打开，切换到对应标签页
        if path in self._open_files:
            index = self._get_tab_index(path)
            if index >= 0:
                self.tab_widget.setCurrentIndex(index)
            return

        # 读取文件内容（保留原始换行符，用于后续保存时恢复）
        try:
            document = WorkingCopy.open(path)
            content = document.text
            line_ending = {"\r\n": "crlf", "\r": "cr"}.get(document.eol, "lf")
        except Exception as e:
            QMessageBox.warning(self, tr("错误"), f"无法读取文件: {e}")
            return

        # 创建编辑器
        editor = EditorWidget()
        editor.open_file(path, content)
        editor.set_word_wrap(self._wrap_enabled)
        # 保存换行符风格，用于保存时恢复
        editor._line_ending = line_ending
        editor.file_saved.connect(self._on_editor_file_saved)
        editor.content_changed.connect(self._on_editor_content_changed)
        # Monaco 内 Ctrl+S（eventFilter 拦截）→ 保存当前文件
        editor.save_requested.connect(self.save_current_file)

        # 添加到标签页
        file_name = os.path.basename(path)
        index = self.tab_widget.addTab(editor, file_name)
        self.tab_widget.setCurrentIndex(index)

        # 记录打开的文件
        self._open_files[path] = editor
        self.documents[path] = document

        # 更新文件标签
        self.file_label.setText(path)

        # 发射信号
        self.file_opened.emit(path)
        self._analysis_timer.start()

    def open_preview(self, path: str) -> None:
        """在编辑器标签区渲染预览（先支持 markdown，可预览后缀见 file_tree_widget.PREVIEW_SUFFIXES）。

        预览标签与 Monaco 编辑标签并存（标题带 👁 前缀）；同文件重复预览只
        切回已有标签不重建（``_preview_tabs`` 按路径登记）；该文件在编辑器里
        保存后预览就地刷新；预览内编辑同样保存到文件并同步源码标签。
        """
        path = os.path.realpath(path) if path else path
        if not path or not os.path.isfile(path):
            return

        widget = self._preview_tabs.get(path)
        if widget is not None:
            index = self._tab_index_of(widget)
            if index >= 0:
                self.tab_widget.setCurrentIndex(index)
            return

        try:
            document = self.documents.get(path) or WorkingCopy.open(path)
            editor = self._open_files.get(path)
            if editor is not None:
                document.edit(editor.get_content())
            text = document.text
        except Exception as e:
            QMessageBox.warning(self, tr("错误"), f"无法读取文件: {e}")
            return

        preview = self._preview_factory()
        bind_preview_links(preview, self.tab_widget)
        set_preview_document(preview, path)
        # 项目路径 = 文件所在目录（@OUTPUT 相对路径解析 + 预览内部执行 cwd）
        preview.set_project_path(os.path.dirname(path) or ".")
        from .markdown_editing import bind_markdown_editing
        bind_markdown_editing(self,path,preview)
        preview.set_markdown(text)
        self._preview_tabs[path] = preview
        index = self.tab_widget.addTab(preview, f"👁 {os.path.basename(path)}")
        self.tab_widget.setCurrentIndex(index)
        self.file_label.setText(path)

    # ---------- Office/PDF 共享文档编辑器 ----------

    def _open_document_file(self, path: str) -> None:
        """Office/PDF 文档：懒建共享编辑器（FileEditorHost）打开并切到「📎 文档」。"""
        host = self._ensure_document_host()
        host.open_file(path)
        self.tab_widget.setCurrentWidget(host)
        self.file_label.setText(path)
        self.file_opened.emit(path)

    def _ensure_document_host(self):
        """惰性创建「📎 文档」共享编辑器标签（Office/PDF 首次打开时建，摘标签不销毁）。"""
        if self._document_host is None:
            self._document_host = self._document_editor_factory()
            self._document_host.set_root_path(self._current_project_path)
            # 内层活动文件变化 → 外层标签页在台前时同步顶部文件标签
            self._document_host.active_file_changed.connect(self._on_document_active_changed)
            # 宿主菜单里的改名/删除 → 刷新文件树（树自身不知道这些操作）
            self._document_host.file_actions.renamed.connect(lambda _old, _new: self.file_tree.refresh())
            self._document_host.file_actions.deleted.connect(lambda _path: self.file_tree.refresh())
        if self._tab_index_of(self._document_host) < 0:
            self.tab_widget.addTab(self._document_host, tr('📎 文档'))
        return self._document_host

    def _on_document_active_changed(self, path: str) -> None:
        host = self._document_host
        if host is not None and self.tab_widget.currentWidget() is host:
            self.file_label.setText(path or '📎 文档')

    def _open_linked_file(self, target):
        """预览内本地链接分流：Office/PDF 进共享文档编辑器；其余返回 False 落回默认链接页。"""
        path = target.toLocalFile() if target.isLocalFile() else ''
        if path and is_editable_document(path):
            self._open_document_file(os.path.realpath(path))
            return None
        return False

    # ---------- 右下角显示按钮（铺满/纵向全屏，与工作产出页同一套控件） ----------

    def _display_target(self):
        """悬浮按钮锚定目标：当前编辑器标签页（📎 文档宿主含在内）。"""
        widget = self.tab_widget.currentWidget()
        return widget if widget is not None else self.tab_widget

    def _layout_cards(self):
        """ProductsDisplay 钩子：编辑面板无卡片网格，铺满切换无需重排。"""

    def restore_file_view(self):
        """退出纵向全屏（ProductsDisplay 面板 Hide 时也走这里）。"""
        self.vertical_reader.restore()

    def _toggle_vertical(self, enabled):
        if enabled:
            self._expand_file_view()
        else:
            self.restore_file_view()

    def _expand_file_view(self):
        """纵向全屏：收起工具栏/大纲/动作条等竖向 chrome。

        与工作产出页 ``_expand_file_view`` 同一取向——只收竖向装饰（文件树是
        横向列、分割器列宽保留），文件标签栏保留（工作区仍要切换文件，这是
        编辑视图与文档阅读视图的唯一刻意差异）。
        """
        actions = self.session_actions_layout
        hide = [self._toolbar, self.outline_tree]
        hide += [actions.itemAt(i).widget() for i in range(actions.count())
                 if actions.itemAt(i).widget() is not None]
        self.vertical_reader.enter(
            self, self.tab_widget,
            hide=hide,
            layouts=[self._content_layout, self._editor_area_layout, actions],
            splitters=[self._main_splitter],
        )

    def shutdown_display(self):
        """退出前还原铺满/纵向全屏（对齐 WorkProductsPanel.shutdown 的显示部分）。

        必须在主窗口 ``_save_layout`` 之前调——铺满态 saveState 会把被隐藏的
        Dock 存进布局，下次启动 Dock 全消失。先摘事件过滤器：restore 过程中
        Dock 复位会给面板补发 ShowToParent，不摘的话轮询/铺满会被重新唤醒。"""
        controls = self.__dict__.get('display_controls')
        if controls is not None:
            self.removeEventFilter(controls)
            controls.poll_timer.stop()
            controls.dismiss()
        if self.__dict__.get('vertical_reader') is not None:
            self.restore_file_view()
        if self.__dict__.get('display') is not None:
            self.removeEventFilter(self.display)
            self.display.restore()

    def save_current_file(self) -> None:
        """保存当前文件"""
        host = self._document_host
        if host is not None and self.tab_widget.currentWidget() is host:
            host.save()
            return
        current_editor = self._get_current_editor()
        if not current_editor:
            return

        path = current_editor.get_current_file()
        if not path:
            return
        self.save_file(path)

    def save_file(self, path: str) -> bool:
        """保存指定文件（须已在编辑器标签中打开；目录/文件右键、Ctrl+S 共用）"""
        editor = self._open_files.get(path)
        if editor is None:
            return

        # 获取内容（Monaco Editor 内部为 LF）
        content = editor.get_content()
        if content is None:
            return

        document = self.documents.get(path)
        if document is None:
            document = WorkingCopy.open(path)
            self.documents[path] = document
        document.edit(content)
        if path in self._providers:
            return self._save_remote(path, document)
        try:
            document.save()
        except SaveConflict:
            document.conflicted = True
            self._update_document_tab(path)
            box = QMessageBox(self)
            box.setWindowTitle(tr("文件已在外部修改"))
            box.setText(tr("磁盘文件与打开时不同，当前编辑已保留。\n可比较两份内容，或通过刷新重新加载磁盘版本。"))
            compare = box.addButton(tr("比较磁盘版本"), QMessageBox.ButtonRole.ActionRole)
            keep_both = box.addButton(tr("另存副本"), QMessageBox.ButtonRole.ActionRole)
            box.addButton(QMessageBox.StandardButton.Cancel)
            box.exec()
            if box.clickedButton() is compare:
                self.compare_with_disk(path)
            elif box.clickedButton() is keep_both:
                self._save_copy(path)
            return False
        except Exception as e:
            QMessageBox.warning(self, tr("错误"), f"无法保存文件: {e}")
            return False

        content = document.text.replace("\n", document.eol)

        # 发射信号
        self.file_saved.emit(path, content)
        # 同文件开着预览 → 同步刷新（保存后预览跟上，免手动重开）
        self._refresh_preview_if_open(path, content)

        # 更新标签页标题（移除修改标记）
        index = self._get_tab_index(path)
        if index >= 0:
            self.tab_widget.setTabText(index, os.path.basename(path))
        return True

    def get_current_file(self) -> str:
        """获取当前打开的文件路径"""
        current_editor = self._get_current_editor()
        if current_editor:
            return current_editor.get_current_file()
        return ""

    def open_remote_file(self, uri, provider, line=1, column=1):
        if uri in self._open_files:
            self.tab_widget.setCurrentIndex(self._get_tab_index(uri))
            self._open_files[uri].go_to(line, column)
            return
        from utils.async_worker import run_cpu
        def loaded(result):
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
            self._remote_workers.pop((uri, "read"), None)
            data, disk_revision = result
            if uri in self._open_files:
                return
            document = WorkingCopy.from_bytes(uri, data, disk_revision)
            editor = EditorWidget()
            editor.open_file(uri, document.text, language="plaintext" if uri.endswith(".py") else "")
            editor.set_word_wrap(self._wrap_enabled)
            editor.content_changed.connect(self._on_editor_content_changed)
            editor.save_requested.connect(self.save_current_file)
            self.documents[uri] = document
            self._providers[uri] = provider
            self._open_files[uri] = editor
            index = self.tab_widget.addTab(editor, "远程 · " + uri.rsplit("/", 1)[-1])
            self.tab_widget.setCurrentIndex(index)
            editor.go_to(line, column)
            self.file_opened.emit(uri)
        self._remote_workers[(uri, "read")] = run_cpu(
            lambda: provider.read(uri), loaded,
            lambda error: self._remote_error("远程文件读取失败", error))

    def _remote_error(self, title, error):
        from PyQt6 import sip
        if not sip.isdeleted(self):
            QMessageBox.warning(self, title, error)

    def _save_remote(self, uri, document):
        from utils.async_worker import run_cpu
        key = (uri, "save")
        if key in self._remote_workers:
            return False
        provider, text, data, expected = self._providers[uri], document.text, document.encoded(), document.disk_revision
        def saved(disk_revision):
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
            self._remote_workers.pop(key, None)
            if self.documents.get(uri) is not document:
                return
            document.accept_saved(text, disk_revision)
            self._update_document_tab(uri)
            self.file_saved.emit(uri, text)
        def failed(error):
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
            self._remote_workers.pop(key, None)
            if self.documents.get(uri) is document:
                document.conflicted = "SAVE_CONFLICT" in error
                self._update_document_tab(uri)
                QMessageBox.warning(self, tr("远程保存失败（编辑已保留）"), error)
        self._remote_workers[key] = run_cpu(lambda: provider.write(uri, data, expected), saved, failed)
        return False  # close must wait for asynchronous save completion

    def get_current_content(self) -> str:
        """获取当前编辑器内容"""
        current_editor = self._get_current_editor()
        if current_editor:
            return current_editor.get_content()
        return ""

    def reload_file(self, path: str, discard: bool = False) -> None:
        """重新加载文件（AI 修改后）"""
        if path not in self._open_files:
            return
        if path in self._providers:
            self._reload_remote(path, discard)
            return

        document = self.documents.get(path)
        if document and document.dirty and not discard:
            document.conflicted = True
            self._update_document_tab(path)
            return
        try:
            fresh = WorkingCopy.open(path)
        except Exception:
            return

        editor = self._open_files[path]
        # 更新换行符风格缓存
        editor._line_ending = {"\r\n": "crlf", "\r": "cr"}.get(fresh.eol, "lf")
        if document:
            document.reload_bytes(fresh.encoded())
        else:
            self.documents[path] = fresh
            document = fresh
        editor.reload_file(path, document.text)
        self._update_document_tab(path)
        self._refresh_preview_if_open(path, document.text)
        self.document_changed.emit(document.uri, document.version)

    def check_external_changes(self):
        self._apply_disk_revisions(self._disk_revisions(self._disk_snapshot()))

    def _disk_snapshot(self):
        return [(path, document, document.disk_revision) for path, document in self.documents.items()
                if path not in self._providers]

    @staticmethod
    def _disk_revisions(snapshot):
        result = []
        for path, document, expected in snapshot:
            try:
                actual = read_revision(path)[1]
                if actual != expected:
                    result.append((path, document, expected, actual))
            except OSError:
                pass
        return result

    def _poll_external_changes(self):
        from utils.async_worker import run_cpu
        if self._polling_disk or not self.documents:
            return
        self._polling_disk = True
        def loaded(result):
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
            self._polling_disk = False
            self._apply_disk_revisions(result)
        def failed(_):
            self._polling_disk = False
        self._poll_worker = run_cpu(self._disk_revisions, loaded, failed, args=(self._disk_snapshot(),))

    def _apply_disk_revisions(self, result):
        for path, document, expected, actual in result:
            if self.documents.get(path) is not document or document.disk_revision != expected:
                continue
            if document.dirty or actual == "missing" or path in self._preview_tabs:
                # A rendered tab may hold an uncommitted inline draft; do not
                # replace it during background polling of external changes.
                document.conflicted = True
                self._update_document_tab(path)
            else:
                self.reload_file(path)

    def _reload_remote(self, uri, discard=False):
        from utils.async_worker import run_cpu
        document = self.documents[uri]
        if document.dirty and not discard:
            return
        version = document.version
        provider = self._providers[uri]
        def loaded(result):
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
            self._remote_workers.pop((uri, "reload"), None)
            if self.documents.get(uri) is not document or document.version != version:
                return
            data, disk_revision = result
            document.reload_bytes(data, disk_revision)
            self._open_files[uri].open_file(uri, document.text, language="plaintext" if uri.endswith(".py") else "")
            self._update_document_tab(uri)
            self.document_changed.emit(uri, document.version)
        self._remote_workers[(uri, "reload")] = run_cpu(
            lambda: provider.read(uri), loaded,
            lambda error: self._remote_error("远程刷新失败", error))

    def compare_with_disk(self, path: str):
        from ui.widgets.qt import QDialog
        try:
            disk = WorkingCopy.open(path).text
        except OSError:
            disk = ""
        dialog = QDialog(self)
        dialog.setWindowTitle(tr("磁盘版本 ↔ 当前编辑（只读比较）"))
        dialog.resize(1000, 680)
        layout = QVBoxLayout(dialog)
        editor = EditorWidget()
        layout.addWidget(editor)
        editor.show_diff(disk, self._open_files[path].get_content(), path)
        dialog.exec()

    def _save_copy(self, path):
        from core.documents.working_copy import atomic_write
        stem, extension = os.path.splitext(os.path.basename(path))
        name, ok = QInputDialog.getText(self, tr("保留两个版本"), tr("副本名称（保存在同一目录）"), text=stem + ".worknode-copy" + extension)
        if not ok or not name:
            return
        if name != os.path.basename(name) or name in {".", ".."}:
            QMessageBox.warning(self, tr("副本名称"), tr("请输入文件名。"))
            return
        copy_path = os.path.join(os.path.dirname(path), name)
        try:
            atomic_write(copy_path, self.documents[path].encoded(), "missing")
        except OSError as exc:
            QMessageBox.warning(self, tr("副本保存失败"), str(exc))
            return
        self.open_file(copy_path)

    def confirm_close(self, paths=None) -> bool:
        host = self._document_host
        if paths is None and host is not None and not host.confirm_close():
            return False
        for path in list(self._open_files) if paths is None else paths:
            document = self.documents.get(path)
            editor = self._open_files.get(path)
            if document and editor is not None:
                document.edit(editor.get_content())
            if not document or not document.dirty:
                continue
            choice = QMessageBox.question(
                self, tr("未保存的修改"), f"保存 {os.path.basename(path)} 的修改？",
                QMessageBox.StandardButton.Save | QMessageBox.StandardButton.Discard
                | QMessageBox.StandardButton.Cancel, QMessageBox.StandardButton.Save)
            if choice == QMessageBox.StandardButton.Cancel:
                return False
            if choice == QMessageBox.StandardButton.Save and not self.save_file(path):
                return False
        return True

    def open_location(self, path: str, line: int = 1, column: int = 1):
        self.open_file(path)
        editor = self._open_files.get(os.path.realpath(path))
        if editor:
            editor.go_to(line, column)

    def _update_document_tab(self, path):
        index = self._get_tab_index(path)
        document = self.documents.get(path)
        if index >= 0 and document:
            prefix = "⚠ " if document.conflicted else "● " if document.dirty else ""
            label = ("远程 · " + path.rsplit("/", 1)[-1]) if path in self._providers else os.path.basename(path)
            self.tab_widget.setTabText(index, prefix + label)
            self.tab_widget.setTabToolTip(index, path + ("\n磁盘内容已变化，当前编辑已保留" if document.conflicted else ""))

    # ---------- 内部方法 ----------

    def _build_tab_context_menu(self, widget):
        from ui.widgets.qt import QApplication
        host = self._document_host
        if host is not None and widget is host:
            # 文档宿主标签用自己的菜单（保存/重载按 FileEditorHost 语义，含只读 PDF 置灰）
            path = host.current_path
            if not path:
                menu = QMenu(self)
                menu.addAction(tr('（未打开文档）')).setEnabled(False)
                return menu
            return host.build_file_menu(path, parent=self, widget=host.tab_widget.currentWidget())
        path = self._tab_path(widget)
        def save():
            if self._tab_index_of(widget) >= 0 and path in self._open_files:
                self.save_file(path)
        if path and path not in self._providers:
            menu = self.file_tree.build_file_menu(path, parent=self, save=save,
                                                  reload=lambda: self._reload_tab(widget))
            for action in menu.actions():
                if action.objectName() == 'reload_file':
                    action.setText(tr('🔄 重新加载'))
                elif action.objectName() == 'save_file':
                    action.setEnabled(path in self._open_files)
            return menu
        # Unsupported provider operations stay disabled in the same menu layout.
        from ui.widgets.file_menu import build_file_menu
        menu = build_file_menu(parent=self, is_dir=False, previewable=path.lower().endswith('.md'), callbacks={
            'save': save if path in self._open_files else None,
            'copy_path': (lambda: QApplication.clipboard().setText(path)) if path else None,
            'reload': (lambda: self._reload_tab(widget)) if path or callable(getattr(widget, 'reload', None)) else None,
        })
        for action in menu.actions():
            if action.objectName() == 'reload_file':
                action.setText(tr('🔄 重新加载'))
        return menu

    def _get_current_editor(self) -> EditorWidget | None:
        """获取当前编辑器"""
        index = self.tab_widget.currentIndex()
        if index < 0:
            return None
        widget = self.tab_widget.widget(index)
        if isinstance(widget, EditorWidget):
            return widget
        return None

    def _get_tab_index(self, path: str) -> int:
        """获取文件对应的标签页索引"""
        for i in range(self.tab_widget.count()):
            widget = self.tab_widget.widget(i)
            if isinstance(widget, EditorWidget) and widget.get_current_file() == path:
                return i
        return -1

    def _tab_index_of(self, widget) -> int:
        """按控件身份取标签下标（含预览页；不存在返回 -1）"""
        for i in range(self.tab_widget.count()):
            if self.tab_widget.widget(i) is widget:
                return i
        return -1

    def _tab_path(self, widget) -> str:
        if isinstance(widget, EditorWidget):
            return widget.get_current_file()
        host = self._document_host
        if host is not None and widget is host:
            return host.current_path
        path = next((p for p, preview in self._preview_tabs.items() if preview is widget), "")
        if path:
            return path
        from PyQt6.QtCore import QUrl
        target = getattr(widget, "target", None)
        return target.toLocalFile() if isinstance(target, QUrl) and target.isLocalFile() else ""

    # ---------- 事件处理 ----------

    def _on_tree_file_opened(self, path: str) -> None:
        """处理文件树双击打开文件"""
        self.open_file(path)

    def _on_tree_preview_requested(self, path: str) -> None:
        """处理文件树「打开预览」请求（.md 等 → 预览标签页）"""
        self.open_preview(path)

    def _on_tree_save_file_requested(self, path: str) -> None:
        """处理文件右键「保存」：该文件已在编辑器中打开 → 保存它；
        未打开 → 与目录菜单一致，保存当前文件（菜单项永远有动作）。"""
        if path in self._open_files:
            self.save_file(path)
        else:
            self.save_current_file()

    def _on_tree_reload_file_requested(self, path: str) -> None:
        self._request_reload_file(path)

    def _request_reload_file(self, path: str) -> None:
        """文件树、标签及工具栏共用重载入口，只确认目标文件的编辑。"""
        editor = self._open_files.get(path)
        preview = self._preview_tabs.get(path)
        if editor is None and preview is None:
            return
        remote = path in self._providers
        fresh = None
        if not remote:
            try:
                fresh = WorkingCopy.open(path)
            except (OSError, UnicodeError):
                return
        document = self.documents.get(path)
        if editor is not None:
            content = editor.get_content()
            if document is not None:
                document.edit(content)
            dirty = document.dirty if document is not None else content != fresh.text
        else:
            dirty = False
        # Inline previews may have an active edit which has not reached Python yet.
        if dirty or preview is not None:
            ret = QMessageBox.question(
                self, tr("重新加载"),
                f"重新加载 {os.path.basename(path)} 将丢弃尚未保存的编辑。\n是否继续？",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if ret != QMessageBox.StandardButton.Yes:
                return
        if editor is not None:
            self.reload_file(path, discard=True)
        elif preview is not None:
            preview.set_markdown(fresh.text)

    def _reload_tab(self, widget) -> None:
        if self._tab_index_of(widget) < 0:
            return
        host = self._document_host
        if host is not None and widget is host:
            host.reload()  # 内部自带「放弃未保存修改」确认
            return
        path = self._tab_path(widget)
        if widget in self._open_files.values() or widget in self._preview_tabs.values():
            self._request_reload_file(path)
        elif callable(getattr(widget, "reload", None)):
            widget.reload()

    def _refresh_preview_if_open(self, path: str, content: str, *, restore_scroll=None) -> None:
        """同文件开着预览标签 → 就地刷新（编辑器保存后预览跟上，免手动重开）"""
        preview = self._preview_tabs.get(path)
        if preview is not None:
            if restore_scroll is None:
                preview.set_markdown(content)
            else:
                preview.set_markdown(content,restore_scroll=restore_scroll)

    def _on_tab_close(self, index: int) -> None:
        widget = self.tab_widget.widget(index)
        if widget is not None:
            self._close_tabs([widget])

    def _close_tabs(self, widgets) -> bool:
        """先确认整批内容，再按控件身份移除，避免取消后半关闭或下标漂移。"""
        widgets = [widget for widget in widgets if self._tab_index_of(widget) >= 0]
        paths = [widget.get_current_file() for widget in widgets if isinstance(widget, EditorWidget)]
        if not self.confirm_close(paths):
            return False
        if self._document_host is not None and self._document_host in widgets \
                and not self._document_host.confirm_close():
            return False
        for widget in widgets:
            index = self._tab_index_of(widget)
            if index < 0:
                continue
            if widget is self._document_host:
                # 共享文档编辑器：摘标签不销毁（再次打开 Office/PDF 复用同一实例）
                self.tab_widget.removeTab(index)
                continue
            path = self._tab_path(widget)
            if isinstance(widget, EditorWidget):
                self._open_files.pop(path, None)
                self.documents.pop(path, None)
                self._providers.pop(path, None)
                self._outline.pop(path, None)
            elif self._preview_tabs.get(path) is widget:
                self._preview_tabs.pop(path, None)
            self.tab_widget.removeTab(index)
            widget.deleteLater()
        self._sync_file_label()
        return True

    def _on_file_renamed(self, old_path: str, new_path: str) -> None:
        """文件树或标签改名后，保存、预览编辑继续使用新路径，保留缓冲区内容。"""
        from .markdown_editing import bind_markdown_editing
        if self._document_host is not None:
            self._document_host.path_renamed(old_path, new_path)
        for path in list(self._open_files.keys() | self._preview_tabs.keys()):
            if path in self._providers:
                continue
            try:
                relative = os.path.relpath(path, old_path)
            except ValueError:
                continue
            if relative == os.pardir or relative.startswith(os.pardir + os.sep):
                continue
            target = new_path if relative == "." else os.path.join(new_path, relative)
            editor = self._open_files.pop(path, None)
            document = self.documents.pop(path, None)
            self._outline.pop(path, None)
            if document is not None:
                document.uri = document_uri(target)
                self.documents[target] = document
            if editor is not None:
                self._open_files[target] = editor
                editor.open_file(target, editor.get_content())
                self._update_document_tab(target)
            preview = self._preview_tabs.pop(path, None)
            if preview is not None:
                preview.edit_block_committed.disconnect(preview._edit_commit_handler)
                self._preview_tabs[target] = preview
                set_preview_document(preview, target)
                preview.set_project_path(os.path.dirname(target))
                bind_markdown_editing(self, target, preview)
                self.tab_widget.setTabText(self.tab_widget.indexOf(preview), f"👁 {os.path.basename(target)}")
        self._sync_file_label()

    def _on_tab_changed(self, index: int) -> None:
        """处理标签页切换"""
        self._sync_file_label()
        if hasattr(self, "_analysis_timer"):
            self._analysis_timer.start()
        if hasattr(self, "_outline"):
            self._render_outline()

    def _sync_file_label(self) -> None:
        """按当前标签同步顶部文件标签（编辑标签显路径；预览标签也显路径）"""
        self.file_label.setToolTip('')
        current_editor = self._get_current_editor()
        if current_editor:
            self.file_label.setText(current_editor.get_current_file())
            return
        widget = self.tab_widget.widget(self.tab_widget.currentIndex())
        host = self._document_host
        if host is not None and widget is host:
            self.file_label.setText(host.current_path or '📎 文档')
            return
        path = next((p for p, w in self._preview_tabs.items() if w is widget), "")
        self.file_label.setText(path or "未选择文件")

    def _on_editor_file_saved(self, path: str, content: str) -> None:
        """处理编辑器保存事件"""
        self.file_saved.emit(path, content)
        # 同文件开着预览 → 同步刷新（Monaco 内保存这条路）
        self._refresh_preview_if_open(path, content)

    def _on_editor_content_changed(self, path: str, content: str) -> None:
        """处理编辑器内容变化"""
        # 更新标签页标题（添加修改标记）
        document = self.documents.get(path)
        if document:
            if document.edit(content):
                self.document_changed.emit(document.uri, document.version)
            self._update_document_tab(path)
            self._analysis_timer.start()

    def _editor_action(self, action):
        editor = self._get_current_editor()
        if editor:
            editor.editor_action(action)

    def _set_word_wrap(self, enabled):
        self._wrap_enabled = enabled
        for editor in self._open_files.values():
            editor.set_word_wrap(enabled)

    def _goto_line(self):
        editor = self._get_current_editor()
        if editor:
            line, ok = QInputDialog.getInt(self, tr("转到行"), tr("行号"), 1, 1, max(1, editor.get_content().count("\n") + 1))
            if ok:
                editor.go_to(line)

    def _compare_current(self):
        path = self.get_current_file()
        if path and path not in self._providers:
            self.compare_with_disk(path)

    def _refresh_current(self):
        self._reload_tab(self.tab_widget.currentWidget())

    def _analyze_current(self):
        from core.documents.python_analysis import analyze_python
        from utils.async_worker import run_cpu
        path = self.get_current_file()
        document = self.documents.get(path)
        if not document or not path.endswith(".py") or path in self._providers or len(document.text) > 2 * 1024 * 1024:
            return
        version, uri, text = document.version, document.uri, document.text
        key = (uri, version)
        if key in self._analysis_workers:
            return
        def analyzed(result):
            from PyQt6 import sip
            if sip.isdeleted(self):
                return
            self._analysis_workers.pop(key, None)
            result_uri, result_version, problems, outline = result
            if self.documents.get(path) is not document or document.version != result_version:
                return
            self._outline[path] = outline
            self.diagnostics_ready.emit("python:" + result_uri, problems)
            self._open_files[path].set_problems(problems)
            self._render_outline()
        self._analysis_workers[key] = run_cpu(analyze_python, analyzed, args=(uri, text, version))

    def _show_outline(self):
        self.outline_tree.setVisible(not self.outline_tree.isVisible())
        self._analyze_current()
        self._render_outline()

    def _render_outline(self):
        self.outline_tree.clear()
        for name, line, column in self._outline.get(self.get_current_file(), []):
            item = QTreeWidgetItem([name, str(line)])
            item.setData(0, Qt.ItemDataRole.UserRole, (line, column))
            self.outline_tree.addTopLevelItem(item)

    def _outline_activated(self, item, column):
        editor = self._get_current_editor()
        if editor:
            editor.go_to(*item.data(0, Qt.ItemDataRole.UserRole))
