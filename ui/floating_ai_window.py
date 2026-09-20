"""悬浮 AI 协助窗口 - 可拖拽、可关闭、支持快捷键"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit,
    QLabel, QSizePolicy, QApplication, QListWidget, QListWidgetItem,
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QSize
from PyQt6.QtGui import QFont, QKeyEvent, QColor, QPalette, QPainter, QPainterPath


class FloatingAIWindow(QWidget):
    """
    悬浮 AI 协助窗口。
    支持拖拽移动、关闭、最小化，带有现代化的视觉效果。
    """

    # 信号
    execute_requested = pyqtSignal(str)  # 用户请求执行 AI
    closed = pyqtSignal()  # 窗口关闭信号

    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_pos: QPoint | None = None
        self._is_minimized = False
        self._init_ui()
        self._setup_style()
        self._fix_input_text_color()

    def _init_ui(self):
        """初始化 UI"""
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(500, 300)
        self.setMaximumSize(800, 600)
        self.resize(550, 380)

        # 主布局
        self.main_widget = QWidget(self)
        self.main_widget.setObjectName("mainWidget")
        from ui.components.scroll_wrap import wrap_scroll
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(wrap_scroll(self.main_widget), 1)

        main_layout = QVBoxLayout(self.main_widget)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(8)

        # ===== 标题栏 =====
        title_layout = QHBoxLayout()
        title_layout.setSpacing(8)

        # 标题图标 + 文字
        self.title_label = QLabel("🤖 AI 协助")
        self.title_label.setFont(QFont("Microsoft YaHei", 11, QFont.Weight.Bold))
        self.title_label.setStyleSheet("color: #e0e0e0;")
        title_layout.addWidget(self.title_label)

        title_layout.addStretch()

        # 最小化按钮
        self.min_btn = QPushButton("🗕")
        self.min_btn.setFixedSize(28, 28)
        self.min_btn.setToolTip("最小化")
        self.min_btn.clicked.connect(self._toggle_minimize)
        title_layout.addWidget(self.min_btn)

        # 关闭按钮
        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(28, 28)
        self.close_btn.setToolTip("关闭")
        self.close_btn.clicked.connect(self._on_close)
        title_layout.addWidget(self.close_btn)

        main_layout.addLayout(title_layout)

        # ===== 提示文本 + 使用任务选择框 =====
        hint_layout = QHBoxLayout()
        hint_layout.setSpacing(8)
        self.hint_label = QLabel("💡 按 Enter 执行，Shift+Enter 换行 | 支持 /init /model /compact 等命令")
        self.hint_label.setFont(QFont("Microsoft YaHei", 9))
        self.hint_label.setStyleSheet("color: #a0a0a0;")
        # 单行标签会把整句宽度算进最小宽度（58 字 ≈ 696px），超过 550px 窗口宽度；
        # 外层 wrap_scroll 又关掉了水平滚动条 → 内容右侧被裁掉，输入框跟着超出窗口。
        # 允许换行后最小宽度降到可小，内容即可收缩回视口，输入框重新贴齐窗口。
        self.hint_label.setWordWrap(True)
        hint_layout.addWidget(self.hint_label)
        hint_layout.addStretch()

        from PyQt6.QtWidgets import QCheckBox
        self.use_task_cb = QCheckBox("使用任务")
        self.use_task_cb.setChecked(True)
        self.use_task_cb.setToolTip(
            "勾选：将当前工作步骤内容作为提示词核心任务\n"
            "取消：仅使用本窗口输入的内容作为提示词"
        )
        self.use_task_cb.setStyleSheet("QCheckBox{color: #e0e0e0; font-size: 12px;}"
                                       "QCheckBox::indicator{width: 14px; height: 14px;}")
        hint_layout.addWidget(self.use_task_cb)

        self.use_task_list_cb = QCheckBox("包含任务列表")
        self.use_task_list_cb.setChecked(True)
        self.use_task_list_cb.setToolTip(
            "勾选：把工作计划中的任务列表（#### 📋 任务列表）作为提示词一部分，\n"
            "AI 重点解决未解决任务、参考已解决任务内容\n"
            "取消：不注入任务列表"
        )
        self.use_task_list_cb.setStyleSheet(
            "QCheckBox{color: #e0e0e0; font-size: 12px;}"
            "QCheckBox::indicator{width: 14px; height: 14px;}"
        )
        hint_layout.addWidget(self.use_task_list_cb)
        main_layout.addLayout(hint_layout)

        # ===== 输入区域 =====
        self.ai_prompt = QTextEdit()
        self.ai_prompt.setObjectName("aiInput")
        # 关键：只接受纯文本，粘贴时丢弃来源颜色/字号等格式——
        # 否则从别处复制的文字保留其黑色前景，在深色背景上完全看不见。
        self.ai_prompt.setAcceptRichText(False)
        self.ai_prompt.setPlaceholderText(
            "输入 AI 提示...\n"
            "按 Enter 执行，Shift+Enter 换行\n"
            "支持命令: /init /model /compact /clear /cost /memory /help"
        )
        self.ai_prompt.setMinimumHeight(120)
        self.ai_prompt.installEventFilter(self)
        main_layout.addWidget(self.ai_prompt, 1)

        # ===== 权限模式选择区（可折叠） =====
        from PyQt6.QtWidgets import QCheckBox, QFrame, QGridLayout
        self._perm_toggle_btn = QPushButton("🔒 权限模式 ▶")
        self._perm_toggle_btn.setToolTip("展开/收起权限模式选择")
        self._perm_toggle_btn.setCheckable(True)
        self._perm_toggle_btn.setStyleSheet("text-align: left; padding: 2px 6px;")
        self._perm_toggle_btn.toggled.connect(self._toggle_perm_panel)
        main_layout.addWidget(self._perm_toggle_btn)

        self._perm_frame = QFrame()
        self._perm_frame.setStyleSheet("QFrame{background:#2a2a2a; border-radius:4px;}")
        perm_layout = QGridLayout(self._perm_frame)
        perm_layout.setContentsMargins(8, 6, 8, 6)
        perm_layout.setSpacing(4)
        # 权限模式定义：(key, 标签, 默认勾选, 说明)
        self._perm_defs = [
            ("default", "default", False, "标准权限行为"),
            ("acceptEdits", "acceptEdits", True, "自动接受文件编辑（推荐）"),
            ("plan", "plan", False, "规划模式 - 只探索不编辑"),
            ("dontAsk", "dontAsk", False, "拒绝未预先批准的操作"),
            ("bypassPermissions", "bypassPermissions", False, "绕过权限检查（谨慎使用）"),
        ]
        self._perm_checkboxes: dict[str, QCheckBox] = {}
        for i, (key, label, default, tip) in enumerate(self._perm_defs):
            cb = QCheckBox(label)
            cb.setChecked(default)
            cb.setToolTip(tip)
            cb.setStyleSheet("color: #e0e0e0;")
            self._perm_checkboxes[key] = cb
            perm_layout.addWidget(cb, i // 3, i % 3)
        self._perm_frame.setVisible(False)
        main_layout.addWidget(self._perm_frame)

        # ===== 底部按钮栏 =====
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        # 左侧：命令快捷按钮
        self.clear_btn = QPushButton("🗑 清空")
        self.clear_btn.setToolTip("清空输入框")
        self.clear_btn.clicked.connect(self.ai_prompt.clear)
        btn_layout.addWidget(self.clear_btn)

        self.help_btn = QPushButton("❓ 帮助")
        self.help_btn.setToolTip("显示命令帮助")
        self.help_btn.clicked.connect(self._show_help)
        btn_layout.addWidget(self.help_btn)

        self.default_btn = QPushButton("📝 默认")
        self.default_btn.setToolTip("插入默认提示词")
        self.default_btn.clicked.connect(self._insert_default_prompt)
        btn_layout.addWidget(self.default_btn)

        btn_layout.addStretch()

        # 右侧：执行按钮
        self.exec_btn = QPushButton("🚀 执行")
        self.exec_btn.setToolTip("执行 AI 请求 (Enter)")
        self.exec_btn.setMinimumWidth(80)
        self.exec_btn.setStyleSheet(
            "background-color: #10a37f; color: white; font-weight: bold;"
        )
        self.exec_btn.clicked.connect(self._on_execute)
        btn_layout.addWidget(self.exec_btn)

        main_layout.addLayout(btn_layout)

        # ===== 命令补全弹出框 =====
        self._cmd_popup = QListWidget(self)
        self._cmd_popup.setWindowFlags(Qt.WindowType.Popup)
        self._cmd_popup.setMaximumHeight(180)
        self._cmd_popup.setMaximumWidth(260)
        self._cmd_popup.itemClicked.connect(self._on_cmd_selected)
        self._cmd_popup.hide()
        self._cmd_list = [
            "/init", "/model", "/compact", "/clear", "/cost", "/memory", "/help"
        ]
        # 子命令选项
        self._model_options = [
            ("sonnet", "Claude Sonnet (默认)"),
            ("opus", "Claude Opus (最强能力)"),
            ("haiku", "Claude Haiku (最快)"),
        ]

    def _setup_style(self):
        """设置现代化样式"""
        self.setStyleSheet("""
            #mainWidget {
                background-color: #1a1a2e;
                border: 1px solid #2d2d44;
                border-radius: 12px;
            }
            /* 输入框：浅底深字，避免粘贴来源文字（黑字）在黑底上看不见 */
            QTextEdit#aiInput {
                background-color: #ffffff;
                color: #1a1a2e;
                border: 1px solid #2d2d44;
                border-radius: 8px;
                padding: 8px;
                font-family: Consolas, Microsoft YaHei, monospace;
                font-size: 13px;
                line-height: 1.5;
                selection-background-color: #10a37f;
                selection-color: #ffffff;
            }
            QTextEdit#aiInput:focus {
                border: 1px solid #10a37f;
            }
            QPushButton {
                background-color: #2d2d44;
                color: #e0e0e0;
                border: none;
                border-radius: 6px;
                padding: 6px 12px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #3d3d5c;
            }
            QPushButton:pressed {
                background-color: #4d4d6c;
            }
            QPushButton#closeBtn {
                background-color: transparent;
                color: #ff6b6b;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton#closeBtn:hover {
                background-color: #ff6b6b;
                color: white;
            }
        """)
        # 给关闭按钮设置对象名以便应用特殊样式
        self.close_btn.setObjectName("closeBtn")

    def _fix_input_text_color(self) -> None:
        """显式设置输入框文字/占位符颜色，避免 QSS color 与调色板冲突导致文字隐形。

        QTextEdit 是 QAbstractScrollArea 子类，文字由 viewport 用 QPalette::Text
        绘制；仅靠 QSS 的 `color` 有时不会同步到 viewport 调色板（透明无边框窗口
        更易触发），会回落到应用默认调色板文字色——浅色主题下为深色，在深色背景
        上完全看不见。这里给控件和 viewport 都显式设 palette，保证文字永远可见。
        """
        pal = self.ai_prompt.palette()
        # 输入框为浅底（#ffffff），文字/占位符用深色，与 QSS 一致（输入框是 QAbstractScrollArea
        # 子类，文字由 viewport 用 QPalette::Text 绘制，仅靠 QSS `color` 有时不生效）。
        pal.setColor(QPalette.ColorRole.Text, QColor("#1a1a2e"))
        pal.setColor(QPalette.ColorRole.PlaceholderText, QColor("#8a8a9a"))
        self.ai_prompt.setPalette(pal)
        vp = self.ai_prompt.viewport()
        if vp is not None:
            vp.setPalette(pal)

    def eventFilter(self, obj, event):
        """拦截键盘事件"""
        if obj is self.ai_prompt:
            if event.type() == event.Type.KeyPress:
                key_event = event
                key = key_event.key()
                modifiers = key_event.modifiers()

                # 命令补全弹出框的导航
                if self._cmd_popup.isVisible():
                    if key == Qt.Key.Key_Down:
                        self._cmd_popup.setCurrentRow((self._cmd_popup.currentRow() + 1) % self._cmd_popup.count())
                        return True
                    if key == Qt.Key.Key_Up:
                        self._cmd_popup.setCurrentRow((self._cmd_popup.currentRow() - 1) % self._cmd_popup.count())
                        return True
                    if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                        item = self._cmd_popup.currentItem()
                        if item:
                            self._on_cmd_selected(item)
                        return True
                    if key == Qt.Key.Key_Escape:
                        self._cmd_popup.hide()
                        return True

                # Shift+Enter 换行（不拦截）
                if key == Qt.Key.Key_Return and modifiers == Qt.KeyboardModifier.ShiftModifier:
                    return super().eventFilter(obj, event)

                # Enter/Return 执行 AI
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    self._on_execute()
                    return True

                # Escape 关闭窗口
                if key == Qt.Key.Key_Escape:
                    self._on_close()
                    return True

            elif event.type() == event.Type.KeyRelease:
                # 检测 / 触发命令补全
                text = self.ai_prompt.toPlainText()
                cursor = self.ai_prompt.textCursor()
                pos = cursor.position()
                # 获取光标所在行
                lines_before = text[:pos].splitlines()
                current_line = lines_before[-1] if lines_before else ""
                if current_line.startswith("/") and len(current_line) >= 1 and not current_line.startswith("//"):
                    self._show_cmd_popup(current_line)
                else:
                    self._cmd_popup.hide()

        return super().eventFilter(obj, event)

    # ===== changeEvent：同步窗口状态 =====
    def changeEvent(self, event):
        """监听窗口状态变化（如通过任务栏恢复），同步最小化按钮状态"""
        if event.type() == event.Type.WindowStateChange:
            if self.windowState() == Qt.WindowState.WindowNoState:
                self._is_minimized = False
                self.min_btn.setText("🗕")
                self.min_btn.setToolTip("最小化")
            elif self.windowState() & Qt.WindowState.WindowMinimized:
                self._is_minimized = True
                self.min_btn.setText("🗖")
                self.min_btn.setToolTip("恢复")
        super().changeEvent(event)

    # ===== 鼠标事件（实现拖拽） =====
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    # ===== 槽函数 =====
    def _on_execute(self):
        """执行 AI 请求，然后关闭窗口"""
        text = self.ai_prompt.toPlainText().strip()
        if text:
            self.execute_requested.emit(text)
            self.ai_prompt.clear()
            self.hide()
            self.closed.emit()

    def _toggle_perm_panel(self, checked: bool) -> None:
        """展开/收起权限模式选择区"""
        self._perm_frame.setVisible(checked)
        self._perm_toggle_btn.setText("🔒 权限模式 ▼" if checked else "🔒 权限模式 ▶")

    def get_selected_permission_mode(self) -> str:
        """返回用户选择的权限模式（默认 acceptEdits）"""
        for key, cb in self._perm_checkboxes.items():
            if cb.isChecked():
                return key
        return "acceptEdits"

    def is_use_task(self) -> bool:
        """返回是否使用当前任务步骤作为提示词核心（默认 True）"""
        return self.use_task_cb.isChecked()

    def is_use_task_list(self) -> bool:
        """返回是否把任务列表注入提示词（默认 True）"""
        return self.use_task_list_cb.isChecked()

    def _on_close(self):
        """关闭窗口"""
        self.hide()
        self.closed.emit()

    def _toggle_minimize(self):
        """最小化/恢复窗口"""
        if self._is_minimized:
            self.showNormal()
            self._is_minimized = False
            self.min_btn.setText("🗕")
            self.min_btn.setToolTip("最小化")
        else:
            self.showMinimized()
            self._is_minimized = True
            self.min_btn.setText("🗖")
            self.min_btn.setToolTip("恢复")

    def _show_help(self):
        """显示帮助信息（与 /help 命令行为一致）"""
        self.execute_requested.emit("/help")

    def set_text(self, text: str) -> None:
        """设置输入框文本"""
        self.ai_prompt.setPlainText(text)

    def get_text(self) -> str:
        """获取输入框文本"""
        return self.ai_prompt.toPlainText()

    def _show_cmd_popup(self, current_line: str) -> None:
        """显示命令补全弹出框"""
        # 确保信号连接到命令选择（已确认的 itemClicked 信号）
        try:
            self._cmd_popup.itemClicked.disconnect()
        except Exception:
            pass
        self._cmd_popup.itemClicked.connect(self._on_cmd_selected)

        self._cmd_popup.clear()
        prefix = current_line.lower()
        matched = [cmd for cmd in self._cmd_list if cmd.lower().startswith(prefix)]
        if not matched:
            self._cmd_popup.hide()
            return
        for cmd in matched:
            QListWidgetItem(cmd, self._cmd_popup)
        self._cmd_popup.setCurrentRow(0)
        # 定位弹出框到光标下方，确保不超出屏幕边界
        cursor = self.ai_prompt.textCursor()
        cursor_rect = self.ai_prompt.cursorRect(cursor)
        global_pos = self.ai_prompt.mapToGlobal(cursor_rect.bottomLeft())
        self._adjust_popup_position(global_pos, len(matched))
        self._cmd_popup.show()

    def _adjust_popup_position(self, global_pos: QPoint, item_count: int) -> None:
        """调整弹出框位置，确保不超出屏幕边界"""
        screen = QApplication.primaryScreen()
        if not screen:
            self._cmd_popup.move(global_pos)
            return
        screen_geo = screen.availableGeometry()
        popup_w = self._cmd_popup.maximumWidth()
        popup_h = min(item_count, 8) * 24 + 4
        x = global_pos.x()
        y = global_pos.y()
        # 右侧超出 → 向左偏移
        if x + popup_w > screen_geo.right():
            x = screen_geo.right() - popup_w
        # 底部超出 → 显示在光标上方
        if y + popup_h > screen_geo.bottom():
            y = global_pos.y() - popup_h - 20
        self._cmd_popup.move(x, y)

    def _on_cmd_selected(self, item: QListWidgetItem) -> None:
        """选择命令补全项：如果是 /model 则弹出模型选择，其它命令直接执行"""
        cmd = item.text()
        self._cmd_popup.hide()

        if cmd == "/model":
            # 清空编辑框并弹出模型选项
            self.ai_prompt.clear()
            self._show_model_submenu()
        elif cmd == "/help":
            self.ai_prompt.clear()
            self.execute_requested.emit("/help")
        elif cmd == "/clear":
            self.ai_prompt.clear()
            self.execute_requested.emit("/clear")
        elif cmd == "/init":
            self.ai_prompt.clear()
            self.execute_requested.emit("/init")
        elif cmd == "/compact":
            self.ai_prompt.clear()
            self.execute_requested.emit("/compact")
        elif cmd == "/cost":
            self.ai_prompt.clear()
            self.execute_requested.emit("/cost")
        elif cmd == "/memory":
            self.ai_prompt.clear()
            self.execute_requested.emit("/memory")
        else:
            # 普通命令，填入编辑框
            self.ai_prompt.setPlainText(cmd)
            self.ai_prompt.setFocus()

    def _show_model_submenu(self) -> None:
        """显示模型选择子菜单"""
        self._cmd_popup.clear()
        for model_id, desc in self._model_options:
            item = QListWidgetItem(f"{model_id}  {desc}", self._cmd_popup)
            item.setData(Qt.ItemDataRole.UserRole, model_id)
        self._cmd_popup.setCurrentRow(0)
        # 定位到编辑框下方，确保不超出屏幕边界
        cursor_rect = self.ai_prompt.cursorRect(self.ai_prompt.textCursor())
        global_pos = self.ai_prompt.mapToGlobal(cursor_rect.bottomLeft())
        self._adjust_popup_position(global_pos, len(self._model_options))
        self._cmd_popup.show()
        # 断开所有连接，再连接模型选择槽
        try:
            self._cmd_popup.itemClicked.disconnect()
        except Exception:
            pass
        self._cmd_popup.itemClicked.connect(self._on_model_selected)

    def _on_model_selected(self, item: QListWidgetItem) -> None:
        """选择模型后执行 /model <模型名>"""
        model = item.data(Qt.ItemDataRole.UserRole)
        self._cmd_popup.hide()
        # 恢复命令补全连接
        try:
            self._cmd_popup.itemClicked.disconnect()
        except Exception:
            pass
        self._cmd_popup.itemClicked.connect(self._on_cmd_selected)
        # 直接执行，不显示到编辑框
        self.execute_requested.emit(f"/model {model}")

    def _insert_default_prompt(self) -> None:
        """插入默认提示词"""
        default = (
            "请分析上述工作内容，提供详细的实现方案、代码或文档。"
            "如果有代码需要修改，请给出完整的修改说明和代码片段。"
        )
        self.ai_prompt.setPlainText(default)
        self.ai_prompt.setFocus()
