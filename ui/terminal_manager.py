"""终端管理器 - 动态添加/关闭终端，支持多类型终端实例管理

类似 VSCode 的终端管理：
- 用户按需添加终端（PowerShell / WSL）
- 终端自动关联当前项目，切换目录到项目路径
- 支持关闭终端，释放资源
- 提供终端查找接口（按类型匹配）
"""

import os
from typing import Callable

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTabWidget,
    QLabel, QMenu, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QAction

from ui.terminal_widget import TerminalWidget


class TerminalTab(QWidget):
    """单个终端标签页，包含终端控件和标题栏"""

    closed = pyqtSignal(str)  # tab_id

    def __init__(self, tab_id: str, name: str, terminal_type: str, parent=None):
        super().__init__(parent)
        self.tab_id = tab_id
        self.name = name
        self.terminal_type = terminal_type  # "PowerShell" | "WSL"
        self._project_path: str = ""
        self._step_title: str = ""

        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 根据类型创建终端
        if self.terminal_type == "PowerShell":
            self.terminal = TerminalWidget("PowerShell", "powershell.exe", [])
        elif self.terminal_type == "WSL":
            self.terminal = TerminalWidget("WSL", "wsl.exe", [])
        else:
            raise ValueError(f"未知的终端类型: {self.terminal_type}")

        layout.addWidget(self.terminal)

    def set_project_info(self, project_path: str, step_title: str = "") -> None:
        """设置终端关联的项目信息，并自动切换工作目录"""
        self._project_path = project_path
        self._step_title = step_title
        self.terminal.set_project_info(project_path, step_title)
        if project_path:
            self.terminal.set_working_directory(project_path)

    def execute_command(self, command: str) -> None:
        """在终端中执行命令"""
        self.terminal.execute_command_directly(command)

    def stop(self) -> None:
        """停止终端进程"""
        self.terminal.stop()


class TerminalManager(QWidget):
    """终端管理器 - 管理多个动态终端标签页

    功能：
    1. 动态添加 PowerShell / WSL 终端
    2. 自动关联当前项目路径
    3. 关闭终端释放资源
    4. 按类型查找终端（用于 markdown 代码块执行）
    """

    # 信号：命令执行完成 (command, filepath)
    command_finished = pyqtSignal(str, str)
    # 信号：日志输出
    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._tabs: dict[str, TerminalTab] = {}  # tab_id -> TerminalTab
        self._tab_counter = 0
        self._current_project_path: str = ""
        self._current_step_title: str = ""
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 工具栏：添加终端按钮
        toolbar = QHBoxLayout()
        toolbar.setContentsMargins(4, 4, 4, 4)
        toolbar.setSpacing(4)

        # 添加 PowerShell 终端按钮
        self.add_ps_btn = QPushButton("+ PowerShell")
        self.add_ps_btn.setToolTip("添加 PowerShell 终端")
        self.add_ps_btn.clicked.connect(lambda: self.add_terminal("PowerShell"))
        toolbar.addWidget(self.add_ps_btn)

        # 添加 WSL 终端按钮
        self.add_wsl_btn = QPushButton("+ WSL")
        self.add_wsl_btn.setToolTip("添加 WSL 终端")
        self.add_wsl_btn.clicked.connect(lambda: self.add_terminal("WSL"))
        toolbar.addWidget(self.add_wsl_btn)

        toolbar.addStretch()

        # 终端数量标签
        self.count_label = QLabel("终端: 0")
        toolbar.addWidget(self.count_label)

        layout.addLayout(toolbar)

        # 标签页控件
        self.tab_widget = QTabWidget()
        self.tab_widget.setTabsClosable(True)
        self.tab_widget.tabCloseRequested.connect(self._on_tab_close)
        self.tab_widget.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tab_widget.customContextMenuRequested.connect(self._on_tab_context_menu)
        self.tab_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout.addWidget(self.tab_widget, 1)

    # ---------- 公共接口 ----------

    def add_terminal(self, terminal_type: str, name: str = "") -> str:
        """添加新终端

        Args:
            terminal_type: "PowerShell" 或 "WSL"
            name: 自定义名称，为空则自动生成

        Returns:
            tab_id: 新终端的标签页 ID
        """
        self._tab_counter += 1
        tab_id = f"{terminal_type.lower()}_{self._tab_counter}"

        if not name:
            count = sum(1 for t in self._tabs.values() if t.terminal_type == terminal_type)
            name = f"{terminal_type} ({count + 1})"

        # 创建终端标签页
        tab = TerminalTab(tab_id, name, terminal_type)
        tab.set_project_info(self._current_project_path, self._current_step_title)

        # 连接命令完成信号
        tab.terminal.command_finished.connect(self._on_command_finished)

        # 添加到标签页
        index = self.tab_widget.addTab(tab, name)
        self.tab_widget.setCurrentIndex(index)

        # 记录
        self._tabs[tab_id] = tab
        self._update_count_label()

        self.log_signal.emit(f"[终端] 已添加 {name}\n")
        return tab_id

    def close_terminal(self, tab_id: str) -> bool:
        """关闭指定终端

        Args:
            tab_id: 要关闭的终端 ID

        Returns:
            是否成功关闭
        """
        tab = self._tabs.get(tab_id)
        if not tab:
            return False

        # 停止终端进程
        tab.stop()

        # 从标签页移除
        index = self._get_tab_index(tab_id)
        if index >= 0:
            self.tab_widget.removeTab(index)

        # 从记录中删除
        del self._tabs[tab_id]
        self._update_count_label()

        self.log_signal.emit(f"[终端] 已关闭 {tab.name}\n")
        return True

    def close_all_terminals(self) -> None:
        """关闭所有终端"""
        for tab_id in list(self._tabs.keys()):
            self.close_terminal(tab_id)

    def find_terminal(self, terminal_type: str) -> TerminalTab | None:
        """查找第一个匹配类型的终端

        Args:
            terminal_type: "wsl" | "powershell" | "ps" | "pwsh"

        Returns:
            匹配的 TerminalTab 或 None
        """
        # 规范化类型
        type_map = {
            "wsl": "WSL",
            "powershell": "PowerShell",
            "ps": "PowerShell",
            "pwsh": "PowerShell",
        }
        target = type_map.get(terminal_type.lower(), terminal_type)

        for tab in self._tabs.values():
            if tab.terminal_type == target:
                return tab
        return None

    def execute_command(self, command: str, terminal_type: str) -> bool:
        """在指定类型的终端中执行命令

        如果有匹配的终端，使用第一个匹配的；
        如果没有，自动创建一个临时终端。

        Args:
            command: 要执行的命令
            terminal_type: 终端类型

        Returns:
            是否成功执行
        """
        tab = self.find_terminal(terminal_type)

        if tab is None:
            # 没有匹配的终端，自动创建一个
            type_map = {
                "wsl": "WSL",
                "powershell": "PowerShell",
                "ps": "PowerShell",
                "pwsh": "PowerShell",
            }
            target_type = type_map.get(terminal_type.lower())
            if not target_type:
                self.log_signal.emit(f"[错误] 未知的终端类型: {terminal_type}\n")
                return False

            tab_id = self.add_terminal(target_type)
            tab = self._tabs.get(tab_id)
            if not tab:
                return False

        # 切换到该终端标签页并执行命令
        index = self._get_tab_index(tab.tab_id)
        if index >= 0:
            self.tab_widget.setCurrentIndex(index)

        tab.execute_command(command)
        return True

    def set_project_info(self, project_path: str, step_title: str = "") -> None:
        """设置当前项目信息，同步到所有终端

        Args:
            project_path: 项目路径
            step_title: 当前步骤标题
        """
        self._current_project_path = project_path
        self._current_step_title = step_title

        for tab in self._tabs.values():
            tab.set_project_info(project_path, step_title)

    # ---------- 内部方法 ----------

    def _get_tab_index(self, tab_id: str) -> int:
        """获取 tab_id 对应的标签页索引"""
        for i in range(self.tab_widget.count()):
            widget = self.tab_widget.widget(i)
            if isinstance(widget, TerminalTab) and widget.tab_id == tab_id:
                return i
        return -1

    def _on_tab_close(self, index: int) -> None:
        """处理标签页关闭请求"""
        widget = self.tab_widget.widget(index)
        if isinstance(widget, TerminalTab):
            self.close_terminal(widget.tab_id)

    def _on_tab_context_menu(self, pos) -> None:
        """标签页右键菜单"""
        index = self.tab_widget.tabBar().tabAt(pos)
        if index < 0:
            return

        widget = self.tab_widget.widget(index)
        if not isinstance(widget, TerminalTab):
            return

        menu = QMenu(self)

        # 重命名
        rename_action = QAction("重命名", self)
        rename_action.triggered.connect(lambda: self._rename_tab(widget.tab_id))
        menu.addAction(rename_action)

        menu.addSeparator()

        # 复制终端
        duplicate_action = QAction("复制终端", self)
        duplicate_action.triggered.connect(
            lambda: self.add_terminal(widget.terminal_type)
        )
        menu.addAction(duplicate_action)

        menu.addSeparator()

        # 关闭
        close_action = QAction("关闭", self)
        close_action.triggered.connect(lambda: self.close_terminal(widget.tab_id))
        menu.addAction(close_action)

        # 关闭其他
        close_others_action = QAction("关闭其他", self)
        close_others_action.triggered.connect(
            lambda: self._close_other_tabs(widget.tab_id)
        )
        menu.addAction(close_others_action)

        # 关闭全部
        close_all_action = QAction("关闭全部", self)
        close_all_action.triggered.connect(self.close_all_terminals)
        menu.addAction(close_all_action)

        menu.exec(self.tab_widget.tabBar().mapToGlobal(pos))

    def _rename_tab(self, tab_id: str) -> None:
        """重命名标签页"""
        from PyQt6.QtWidgets import QInputDialog

        tab = self._tabs.get(tab_id)
        if not tab:
            return

        name, ok = QInputDialog.getText(
            self, "重命名终端", "终端名称:", text=tab.name
        )
        if ok and name:
            tab.name = name
            index = self._get_tab_index(tab_id)
            if index >= 0:
                self.tab_widget.setTabText(index, name)

    def _close_other_tabs(self, keep_tab_id: str) -> None:
        """关闭除指定标签页外的所有标签页"""
        for tab_id in list(self._tabs.keys()):
            if tab_id != keep_tab_id:
                self.close_terminal(tab_id)

    def _update_count_label(self) -> None:
        """更新终端数量显示"""
        total = len(self._tabs)
        ps_count = sum(1 for t in self._tabs.values() if t.terminal_type == "PowerShell")
        wsl_count = sum(1 for t in self._tabs.values() if t.terminal_type == "WSL")
        self.count_label.setText(f"终端: {total} (PS:{ps_count} WSL:{wsl_count})")

    def _on_command_finished(self, command: str, filepath: str) -> None:
        """转发命令完成信号"""
        self.command_finished.emit(command, filepath)

    def closeEvent(self, event) -> None:
        """关闭时清理所有终端"""
        self.close_all_terminals()
        event.accept()
