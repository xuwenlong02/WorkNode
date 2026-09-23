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
    compress_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._drag_pos: QPoint | None = None
        self._is_minimized = False
        self.setFont(QFont("Microsoft YaHei", 10))
        self._init_ui()
        self._setup_style()
        self._fix_input_text_color()

    def _init_ui(self):
        """A quiet composer with context, input and actions in separate rows."""
        from PyQt6.QtWidgets import QCheckBox, QFrame, QGridLayout, QButtonGroup, QSizeGrip
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setWindowTitle("AI 协助")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMinimumSize(500, 460)
        self.resize(620, 570)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.main_widget = QWidget(self)
        self.main_widget.setObjectName("mainWidget")
        from ui.components.scroll_wrap import wrap_scroll
        layout.addWidget(wrap_scroll(self.main_widget), 1)
        main_layout = QVBoxLayout(self.main_widget)
        main_layout.setContentsMargins(22, 18, 22, 14)
        main_layout.setSpacing(14)

        title_layout = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(3)
        self.title_label = QLabel("AI 协助")
        self.title_label.setObjectName("assistantTitle")
        heading.addWidget(self.title_label)
        subtitle = QLabel("描述目标，让 AI 接着处理当前工作")
        subtitle.setObjectName("muted")
        heading.addWidget(subtitle)
        title_layout.addLayout(heading, 1)
        self.min_btn = QPushButton("−")
        self.min_btn.setObjectName("windowControl")
        self.min_btn.setFixedSize(30, 30)
        self.min_btn.setToolTip("最小化")
        self.min_btn.clicked.connect(self._toggle_minimize)
        title_layout.addWidget(self.min_btn)
        self.close_btn = QPushButton("×")
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.setFixedSize(30, 30)
        self.close_btn.setToolTip("关闭")
        self.close_btn.clicked.connect(self._on_close)
        title_layout.addWidget(self.close_btn)
        main_layout.addLayout(title_layout)

        session_card = QFrame()
        session_card.setObjectName("sessionCard")
        session_layout = QHBoxLayout(session_card)
        session_layout.setContentsMargins(14, 12, 14, 12)
        session_copy = QVBoxLayout()
        session_copy.setSpacing(6)
        caption = QLabel("会话上下文")
        caption.setObjectName("sectionTitle")
        session_copy.addWidget(caption)
        self.session_tokens_label = QLabel("正在读取会话占用…")
        self.session_tokens_label.setWordWrap(True)
        self.session_tokens_label.setObjectName("muted")
        session_copy.addWidget(self.session_tokens_label)
        session_layout.addLayout(session_copy, 1)
        self.compress_session_btn = QPushButton("压缩会话")
        self.compress_session_btn.setObjectName("secondaryAction")
        self.compress_session_btn.setToolTip("生成交接摘要，确认后下次发送开启新会话；生成摘要会调用模型")
        self.compress_session_btn.setEnabled(False)
        self.compress_session_btn.clicked.connect(self.compress_requested.emit)
        session_layout.addWidget(self.compress_session_btn)
        main_layout.addWidget(session_card)

        context_row = QHBoxLayout()
        context_label = QLabel("携带内容")
        context_label.setObjectName("muted")
        context_row.addWidget(context_label)
        self.use_task_cb = QCheckBox("当前任务")
        self.use_task_cb.setChecked(True)
        self.use_task_cb.setToolTip("将当前工作步骤作为任务内容；取消后只使用输入内容")
        context_row.addWidget(self.use_task_cb)
        self.use_task_list_cb = QCheckBox("任务列表")
        self.use_task_list_cb.setChecked(True)
        self.use_task_list_cb.setToolTip("附带工作计划中的任务列表，供 AI 参考进度")
        context_row.addWidget(self.use_task_list_cb)
        context_row.addStretch()
        main_layout.addLayout(context_row)

        self.ai_prompt = QTextEdit()
        self.ai_prompt.setObjectName("aiInput")
        self.ai_prompt.setAcceptRichText(False)
        self.ai_prompt.setPlaceholderText("这次需要做什么？\n\n例如：分析当前任务，先定位问题，再修改并验证。")
        self.ai_prompt.setMinimumHeight(160)
        self.ai_prompt.installEventFilter(self)
        main_layout.addWidget(self.ai_prompt, 1)
        self.hint_label = QLabel("Enter 发送  ·  Shift + Enter 换行  ·  / 打开命令")
        self.hint_label.setObjectName("muted")
        self.hint_label.setWordWrap(True)
        main_layout.addWidget(self.hint_label)

        self._perm_toggle_btn = QPushButton("权限设置  ·  自动接受编辑  ›")
        self._perm_toggle_btn.setObjectName("permissionToggle")
        self._perm_toggle_btn.setCheckable(True)
        self._perm_toggle_btn.toggled.connect(self._toggle_perm_panel)
        main_layout.addWidget(self._perm_toggle_btn)
        self._perm_frame = QFrame()
        self._perm_frame.setObjectName("permissionCard")
        perm_layout = QGridLayout(self._perm_frame)
        perm_layout.setContentsMargins(12, 10, 12, 10)
        perm_layout.setSpacing(12)
        self._perm_defs = [
            ("default", "标准权限", False, "标准权限行为"),
            ("acceptEdits", "自动接受编辑", True, "自动接受文件编辑"),
            ("plan", "仅做规划", False, "只探索，不编辑"),
            ("dontAsk", "仅允许已授权操作", False, "拒绝未预先批准的操作"),
            ("bypassPermissions", "跳过权限检查", False, "绕过权限检查，谨慎使用"),
        ]
        self._perm_checkboxes = {}
        self._permission_group = QButtonGroup(self)
        self._permission_group.setExclusive(True)
        for i, (key, label, default, tip) in enumerate(self._perm_defs):
            cb = QCheckBox(label)
            cb.setToolTip(tip)
            self._permission_group.addButton(cb)
            cb.setChecked(default)
            cb.toggled.connect(lambda _checked: self._update_permission_caption())
            self._perm_checkboxes[key] = cb
            perm_layout.addWidget(cb, i // 2, i % 2)
        self._perm_frame.hide()
        main_layout.addWidget(self._perm_frame)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        self.clear_btn = QPushButton("清空")
        self.clear_btn.clicked.connect(self.ai_prompt.clear)
        self.help_btn = QPushButton("命令帮助")
        self.help_btn.clicked.connect(self._show_help)
        self.default_btn = QPushButton("示例提示")
        self.default_btn.clicked.connect(self._insert_default_prompt)
        for button in (self.clear_btn, self.help_btn, self.default_btn):
            button.setObjectName("quietAction")
            btn_layout.addWidget(button)
        btn_layout.addStretch()
        self.exec_btn = QPushButton("发送  ↗")
        self.exec_btn.setObjectName("primaryAction")
        self.exec_btn.setMinimumWidth(96)
        self.exec_btn.setToolTip("发送 AI 请求 (Enter)")
        self.exec_btn.clicked.connect(self._on_execute)
        btn_layout.addWidget(self.exec_btn)
        btn_layout.addWidget(QSizeGrip(self))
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
        from ui.theme import LIGHT, DARK
        t = DARK if QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128 else LIGHT
        self.setStyleSheet(f"""
            QWidget#mainWidget {{ background: {t.panel_bg}; border: 1px solid {t.card_border}; border-radius: 14px; }}
            QLabel {{ color: {t.text}; background: transparent; border: none; font-size: 12px; }}
            QLabel#assistantTitle {{ font-size: 20px; font-weight: 600; }}
            QLabel#muted {{ color: {t.text_muted}; font-size: 12px; }}
            QLabel#sectionTitle {{ font-weight: 600; }}
            QFrame#sessionCard, QFrame#permissionCard {{ background: {t.window_bg}; border: 1px solid {t.card_border}; border-radius: 10px; }}
            QTextEdit#aiInput {{ background: {t.input_bg}; color: {t.text}; border: 1px solid {t.card_border}; border-radius: 10px; padding: 12px; font-size: 14px; selection-background-color: {t.accent}; selection-color: white; }}
            QTextEdit#aiInput:focus {{ border: 1px solid {t.accent}; }}
            QCheckBox {{ color: {t.text}; background: transparent; spacing: 7px; padding: 3px; font-size: 12px; }}
            QPushButton {{ background: {t.panel_bg}; color: {t.text}; border: 1px solid {t.card_border}; border-radius: 7px; padding: 8px 12px; font-size: 12px; }}
            QPushButton:hover {{ background: {t.window_bg}; border-color: {t.accent}; }}
            QPushButton:disabled {{ color: {t.text_muted}; background: {t.window_bg}; border-color: {t.card_border}; }}
            QPushButton#primaryAction {{ background: {t.accent}; color: white; border-color: {t.accent}; font-weight: 600; }}
            QPushButton#primaryAction:hover {{ background: {t.accent_hover}; }}
            QPushButton#quietAction, QPushButton#permissionToggle {{ background: transparent; border: none; color: {t.text_muted}; }}
            QPushButton#permissionToggle {{ text-align: left; padding: 4px 0; }}
            QPushButton#quietAction:hover, QPushButton#permissionToggle:hover {{ color: {t.accent}; }}
            QPushButton#windowControl, QPushButton#closeBtn {{ background: transparent; border: none; padding: 0; font-size: 20px; color: {t.text_muted}; }}
            QPushButton#closeBtn:hover {{ background: {t.badge_err_bg}; color: {t.badge_err_text}; }}
        """)
        self._fix_input_text_color()

    def _fix_input_text_color(self):
        from ui.theme import LIGHT, DARK
        t = DARK if QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128 else LIGHT
        pal = self.ai_prompt.palette()
        pal.setColor(QPalette.ColorRole.Text, QColor(t.text))
        pal.setColor(QPalette.ColorRole.Base, QColor(t.input_bg))
        pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(t.placeholder))
        self.ai_prompt.setPalette(pal)
        self.ai_prompt.viewport().setPalette(pal)

    def showEvent(self, event):
        self._setup_style()
        super().showEvent(event)

    def _update_permission_caption(self):
        key = self.get_selected_permission_mode()
        label = next((label for mode, label, _, _ in self._perm_defs if mode == key), "自动接受编辑")
        arrow = "⌄" if self._perm_toggle_btn.isChecked() else "›"
        self._perm_toggle_btn.setText(f"权限设置  ·  {label}  {arrow}")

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
                self.min_btn.setText("−")
                self.min_btn.setToolTip("最小化")
            elif self.windowState() & Qt.WindowState.WindowMinimized:
                self._is_minimized = True
                self.min_btn.setText("□")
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
        self._update_permission_caption()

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
            self.min_btn.setText("−")
            self.min_btn.setToolTip("最小化")
        else:
            self.showMinimized()
            self._is_minimized = True
            self.min_btn.setText("□")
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
