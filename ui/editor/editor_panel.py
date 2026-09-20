"""编辑器面板

包含文件树、编辑器标签页、AI 联动按钮的完整编辑器面板。
"""

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTabWidget, QLabel, QToolBar,
    QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QFont, QIcon, QKeySequence, QShortcut

from .editor_widget import EditorWidget
from .file_tree_widget import FileTreeWidget
from ui.markdown_preview import MarkdownPreview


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

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_project_path: str = ""
        self._open_files: dict[str, EditorWidget] = {}  # path -> EditorWidget
        self._preview_tabs: dict[str, MarkdownPreview] = {}  # path -> 预览标签页控件
        # 预览控件工厂（测试注入点：离屏验证用 Fake 桩防 WebEngine）
        self._preview_factory = MarkdownPreview
        self._init_ui()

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
        self.file_label = QLabel("未选择文件")
        self.file_label.setStyleSheet("padding: 0 10px;")
        self.file_label.setFont(QFont("Microsoft YaHei", 9))
        toolbar.addWidget(self.file_label)

        layout.addWidget(toolbar)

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
        splitter.addWidget(self.file_tree)

        # 右侧：编辑器标签页
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.setMovable(True)
        self.tab_widget.tabCloseRequested.connect(self._on_tab_close)
        self.tab_widget.currentChanged.connect(self._on_tab_changed)
        editor_area = QWidget()
        editor_layout = QVBoxLayout(editor_area)
        editor_layout.setContentsMargins(0, 0, 0, 0)
        editor_layout.addWidget(self.tab_widget, 1)
        self.session_actions_layout = QHBoxLayout()
        self.session_actions_layout.setContentsMargins(4, 6, 4, 6)
        self.session_actions_layout.setSpacing(4)
        self.session_actions_layout.addStretch(1)
        editor_layout.addLayout(self.session_actions_layout)
        splitter.addWidget(editor_area)

        # 设置分割比例
        splitter.setSizes([300, 700])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter, 1)

        # Ctrl+S 保存（焦点在面板内任意位置触发：文件树/工具栏等普通控件走
        # QShortcut；Monaco 是 QWebEngineView、会吃掉 ShortcutOverride，由
        # EditorWidget 的 eventFilter 另发 save_requested 到同一入口——两条
        # 路径都落 save_current_file，幂等无害，对齐 ScheduleEditor 双路径先例）
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._save_shortcut.activated.connect(self.save_current_file)

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.components.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    # ---------- 公共接口 ----------

    def set_project_path(self, path: str) -> None:
        """设置项目路径（项目根目录，作为文件树「回到根目录」的目标）"""
        self._current_project_path = path
        self.file_tree.set_root_path(path, reset_original=True)

    def open_file(self, path: str) -> None:
        """打开文件"""
        if not path or not os.path.isfile(path):
            return

        # 如果文件已经打开，切换到对应标签页
        if path in self._open_files:
            index = self._get_tab_index(path)
            if index >= 0:
                self.tab_widget.setCurrentIndex(index)
            return

        # 读取文件内容（保留原始换行符，用于后续保存时恢复）
        try:
            with open(path, 'rb') as f:
                raw_bytes = f.read()
            # 用 utf-8 解码，保留原始换行符用于后续恢复
            original_content = raw_bytes.decode('utf-8')
            # 检测并记录换行符风格
            line_ending = _detect_line_ending(original_content)
            # 转换为 LF 供 Monaco Editor 使用
            content = _normalize_to_lf(original_content)
        except Exception as e:
            QMessageBox.warning(self, "错误", f"无法读取文件: {e}")
            return

        # 创建编辑器
        editor = EditorWidget()
        editor.open_file(path, content)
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

        # 更新文件标签
        self.file_label.setText(path)

        # 发射信号
        self.file_opened.emit(path)

    def open_preview(self, path: str) -> None:
        """在编辑器标签区渲染预览（先支持 markdown，可预览后缀见 file_tree_widget.PREVIEW_SUFFIXES）。

        预览标签与 Monaco 编辑标签并存（标题带 👁 前缀）；同文件重复预览只
        切回已有标签不重建（``_preview_tabs`` 按路径登记）；该文件在编辑器里
        保存后预览就地刷新（``_refresh_preview_if_open``）。
        """
        if not path or not os.path.isfile(path):
            return

        widget = self._preview_tabs.get(path)
        if widget is not None:
            index = self._tab_index_of(widget)
            if index >= 0:
                self.tab_widget.setCurrentIndex(index)
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
        except Exception as e:
            QMessageBox.warning(self, "错误", f"无法读取文件: {e}")
            return

        preview = self._preview_factory()
        # 项目路径 = 文件所在目录（@OUTPUT 相对路径解析 + 预览内部执行 cwd）
        preview.set_project_path(os.path.dirname(path) or ".")
        preview.set_markdown(text)
        self._preview_tabs[path] = preview
        index = self.tab_widget.addTab(preview, f"👁 {os.path.basename(path)}")
        self.tab_widget.setCurrentIndex(index)
        self.file_label.setText(path)

    def save_current_file(self) -> None:
        """保存当前文件"""
        current_editor = self._get_current_editor()
        if not current_editor:
            return

        path = current_editor.get_current_file()
        if not path:
            return
        self.save_file(path)

    def save_file(self, path: str) -> None:
        """保存指定文件（须已在编辑器标签中打开；目录/文件右键、Ctrl+S 共用）"""
        editor = self._open_files.get(path)
        if editor is None:
            return

        # 获取内容（Monaco Editor 内部为 LF）
        content = editor.get_content()
        if content is None:
            return

        # 恢复原始换行符风格
        line_ending = getattr(editor, '_line_ending', 'lf')
        content = _restore_line_endings(content, line_ending)

        # 保存文件
        try:
            with open(path, 'wb') as f:
                f.write(content.encode('utf-8'))
        except Exception as e:
            QMessageBox.warning(self, "错误", f"无法保存文件: {e}")
            return

        # 发射信号
        self.file_saved.emit(path, content)
        # 同文件开着预览 → 同步刷新（保存后预览跟上，免手动重开）
        self._refresh_preview_if_open(path, content)

        # 更新标签页标题（移除修改标记）
        index = self._get_tab_index(path)
        if index >= 0:
            self.tab_widget.setTabText(index, os.path.basename(path))

    def get_current_file(self) -> str:
        """获取当前打开的文件路径"""
        current_editor = self._get_current_editor()
        if current_editor:
            return current_editor.get_current_file()
        return ""

    def get_current_content(self) -> str:
        """获取当前编辑器内容"""
        current_editor = self._get_current_editor()
        if current_editor:
            return current_editor.get_content()
        return ""

    def reload_file(self, path: str) -> None:
        """重新加载文件（AI 修改后）"""
        if path not in self._open_files:
            return

        try:
            with open(path, 'rb') as f:
                raw_bytes = f.read()
            original_content = raw_bytes.decode('utf-8')
            # 检测换行符风格并转换为 LF 供 Monaco Editor 使用
            line_ending = _detect_line_ending(original_content)
            content = _normalize_to_lf(original_content)
        except Exception:
            return

        editor = self._open_files[path]
        # 更新换行符风格缓存
        editor._line_ending = line_ending
        editor.reload_file(path, content)

    # ---------- 内部方法 ----------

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
        """处理文件右键「刷新」：从盘重载该文件（未打开无内容可重载，静默返回）。
        编辑内容与盘上不一致（有未保存修改）时先确认，防手滑丢改动。"""
        editor = self._open_files.get(path)
        if editor is None:
            return
        try:
            with open(path, 'rb') as f:
                disk_lf = _normalize_to_lf(f.read().decode('utf-8'))
        except Exception:
            return  # 盘上读不到（被删/被占用）：reload_file 同样读不到，无事可做
        if editor.get_content() != disk_lf:
            ret = QMessageBox.question(
                self, "刷新",
                f"{os.path.basename(path)} 有未保存的修改，"
                "刷新将从磁盘重新加载并丢弃这些修改。\n\n是否继续？")
            if ret != QMessageBox.StandardButton.Yes:
                return
        self.reload_file(path)

    def _refresh_preview_if_open(self, path: str, content: str) -> None:
        """同文件开着预览标签 → 就地刷新（编辑器保存后预览跟上，免手动重开）"""
        preview = self._preview_tabs.get(path)
        if preview is not None:
            preview.set_markdown(content)

    def _on_tab_close(self, index: int) -> None:
        """处理标签页关闭"""
        widget = self.tab_widget.widget(index)
        if isinstance(widget, EditorWidget):
            path = widget.get_current_file()
            if path in self._open_files:
                del self._open_files[path]
        else:
            # 预览标签页：按控件身份反查路径清理登记（break 免迭代中删键）
            for p, w in self._preview_tabs.items():
                if w is widget:
                    del self._preview_tabs[p]
                    break

        self.tab_widget.removeTab(index)

        # 更新文件标签
        self._sync_file_label()

    def _on_tab_changed(self, index: int) -> None:
        """处理标签页切换"""
        self._sync_file_label()

    def _sync_file_label(self) -> None:
        """按当前标签同步顶部文件标签（编辑标签显路径；预览标签也显路径）"""
        current_editor = self._get_current_editor()
        if current_editor:
            self.file_label.setText(current_editor.get_current_file())
            return
        widget = self.tab_widget.widget(self.tab_widget.currentIndex())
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
        index = self._get_tab_index(path)
        if index >= 0:
            file_name = os.path.basename(path)
            if not file_name.startswith("● "):
                self.tab_widget.setTabText(index, f"● {file_name}")
