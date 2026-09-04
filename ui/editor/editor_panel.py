"""编辑器面板

包含文件树、编辑器标签页、AI 联动按钮的完整编辑器面板。
"""

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QTabWidget, QPushButton, QLabel, QToolBar,
    QFileDialog, QMessageBox,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction, QFont, QIcon

from .editor_widget import EditorWidget
from .file_tree_widget import FileTreeWidget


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
    base_dir_selected = pyqtSignal(str)  # (path) 用户设置某目录为基准目录

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_project_path: str = ""
        self._open_files: dict[str, EditorWidget] = {}  # path -> EditorWidget
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ===== 工具栏 =====
        toolbar = QToolBar()
        toolbar.setMovable(False)

        # 打开文件按钮
        self.open_btn = QPushButton("📂 打开文件")
        self.open_btn.setToolTip("打开文件 (Ctrl+O)")
        self.open_btn.clicked.connect(self._on_open_file)
        toolbar.addWidget(self.open_btn)

        # 保存按钮
        self.save_btn = QPushButton("💾 保存")
        self.save_btn.setToolTip("保存当前文件 (Ctrl+S)")
        self.save_btn.clicked.connect(self._on_save_file)
        toolbar.addWidget(self.save_btn)

        # 刷新按钮
        self.refresh_btn = QPushButton("🔄 刷新")
        self.refresh_btn.setToolTip("刷新文件树")
        self.refresh_btn.clicked.connect(self._on_refresh)
        toolbar.addWidget(self.refresh_btn)

        toolbar.addSeparator()

        # 当前文件标签
        self.file_label = QLabel("未选择文件")
        self.file_label.setStyleSheet("color: #333333; padding: 0 10px;")
        self.file_label.setFont(QFont("Microsoft YaHei", 9))
        toolbar.addWidget(self.file_label)

        layout.addWidget(toolbar)

        # ===== 主区域：分割器（左侧文件树 + 右侧编辑器） =====
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧：文件树
        self.file_tree = FileTreeWidget()
        self.file_tree.file_opened.connect(self._on_tree_file_opened)
        self.file_tree.base_dir_selected.connect(self.base_dir_selected.emit)
        splitter.addWidget(self.file_tree)

        # 右侧：编辑器标签页
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.setMovable(True)
        self.tab_widget.tabCloseRequested.connect(self._on_tab_close)
        self.tab_widget.currentChanged.connect(self._on_tab_changed)
        splitter.addWidget(self.tab_widget)

        # 设置分割比例
        splitter.setSizes([250, 750])
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)

        layout.addWidget(splitter, 1)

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

    def save_current_file(self) -> None:
        """保存当前文件"""
        current_editor = self._get_current_editor()
        if not current_editor:
            return

        path = current_editor.get_current_file()
        if not path:
            return

        # 获取内容（Monaco Editor 内部为 LF）
        content = current_editor.get_content()
        if content is None:
            return

        # 恢复原始换行符风格
        line_ending = getattr(current_editor, '_line_ending', 'lf')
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

        # 更新标签页标题（移除修改标记）
        index = self.tab_widget.currentIndex()
        if index >= 0:
            file_name = os.path.basename(path)
            self.tab_widget.setTabText(index, file_name)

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

    # ---------- 事件处理 ----------

    def _on_tree_file_opened(self, path: str) -> None:
        """处理文件树双击打开文件"""
        self.open_file(path)

    def _on_tab_close(self, index: int) -> None:
        """处理标签页关闭"""
        widget = self.tab_widget.widget(index)
        if isinstance(widget, EditorWidget):
            path = widget.get_current_file()
            if path in self._open_files:
                del self._open_files[path]

        self.tab_widget.removeTab(index)

        # 更新文件标签
        current_editor = self._get_current_editor()
        if current_editor:
            self.file_label.setText(current_editor.get_current_file())
        else:
            self.file_label.setText("未选择文件")

    def _on_tab_changed(self, index: int) -> None:
        """处理标签页切换"""
        current_editor = self._get_current_editor()
        if current_editor:
            self.file_label.setText(current_editor.get_current_file())
        else:
            self.file_label.setText("未选择文件")

    def _on_open_file(self) -> None:
        """处理打开文件按钮"""
        path, _ = QFileDialog.getOpenFileName(
            self, "打开文件", self._current_project_path or ""
        )
        if path:
            self.open_file(path)

    def _on_save_file(self) -> None:
        """处理保存按钮"""
        self.save_current_file()

    def _on_refresh(self) -> None:
        """处理刷新按钮"""
        self.file_tree.refresh()

    def _on_editor_file_saved(self, path: str, content: str) -> None:
        """处理编辑器保存事件"""
        self.file_saved.emit(path, content)

    def _on_editor_content_changed(self, path: str, content: str) -> None:
        """处理编辑器内容变化"""
        # 更新标签页标题（添加修改标记）
        index = self._get_tab_index(path)
        if index >= 0:
            file_name = os.path.basename(path)
            if not file_name.startswith("● "):
                self.tab_widget.setTabText(index, f"● {file_name}")
