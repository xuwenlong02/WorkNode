"""会话管理对话框

通过 claude-agent-sdk 的 list_sessions() 获取会话列表，
左侧显示会话列表，右侧显示选中会话的消息内容。
用户可以选择会话并保存，更新 .workbuddy/session_id.txt。
"""

import os
from datetime import datetime

from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QListWidget, QListWidgetItem, QSplitter,
    QMessageBox, QAbstractItemView, QInputDialog,
    QWidget
)
from PyQt6.QtCore import Qt, pyqtSignal

# 可选导入：如果 claude-agent-sdk 不可用，提供降级处理
try:
    from claude_agent_sdk import list_sessions, get_session_messages
    _HAS_SDK = True
except ImportError:
    _HAS_SDK = False
    list_sessions = None
    get_session_messages = None

# 导入 MarkdownPreview
from ui.markdown_preview import MarkdownPreview


class SessionManagerDialog(QDialog):
    """会话管理对话框

    信号：
        session_selected(str): 用户选择并保存了新的 session_id
    """

    session_selected = pyqtSignal(str)

    def __init__(self, project_path: str, current_session_id: str = "", parent=None):
        super().__init__(parent)
        self.project_path = project_path
        self.current_session_id = current_session_id
        self._sessions: list = []
        self._selected_session_id: str = ""

        self.setWindowTitle("会话管理")
        self.setMinimumSize(900, 600)
        self._setup_ui()
        self._load_sessions()

    def _setup_ui(self) -> None:
        """初始化界面"""
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(12, 12, 12, 12)

        # 顶部说明
        info_label = QLabel(
            "选择要切换到的会话，点击「保存」后下次 AI 协助将使用选中的会话。"
        )
        info_label.setStyleSheet("color: #666; font-size: 13px;")
        layout.addWidget(info_label)

        # 分割器：左侧列表 + 右侧详情
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # ---- 左侧：会话列表 ----
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)

        left_layout.addWidget(QLabel("会话列表（按最近修改排序）"))

        self.session_list = QListWidget()
        self.session_list.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.session_list.currentItemChanged.connect(self._on_session_selected)
        self.session_list.itemDoubleClicked.connect(self._on_session_double_clicked)
        left_layout.addWidget(self.session_list)

        # 当前会话标记
        self.current_session_label = QLabel("当前会话: 未设置")
        self.current_session_label.setStyleSheet("color: #3498db; font-size: 12px;")
        if self.current_session_id:
            self.current_session_label.setText(f"当前会话: {self.current_session_id[:8]}...")
        left_layout.addWidget(self.current_session_label)

        splitter.addWidget(left_widget)

        # ---- 右侧：会话详情 ----
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(0, 0, 0, 0)

        # 会话元信息（固定高度）
        self.meta_label = QLabel("请选择一个会话查看详情")
        self.meta_label.setStyleSheet("font-weight: bold; font-size: 14px;")
        self.meta_label.setWordWrap(True)
        right_layout.addWidget(self.meta_label)

        # 消息内容 - 使用 MarkdownPreview（占据主要空间）
        self.messages_preview = MarkdownPreview()
        self.messages_preview.set_project_path(self.project_path)
        right_layout.addWidget(self.messages_preview, 1)  # stretch=1 占据剩余空间

        splitter.addWidget(right_widget)
        splitter.setSizes([350, 550])

        layout.addWidget(splitter, 1)

        # ---- 底部按钮 ----
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()

        # 新增会话按钮
        self.new_session_btn = QPushButton("➕ 新增会话")
        self.new_session_btn.setToolTip("创建一个新的空会话")
        self.new_session_btn.setStyleSheet(
            "background-color: #27ae60; color: white; font-weight: bold; padding: 6px 20px;"
        )
        self.new_session_btn.clicked.connect(self._on_new_session_clicked)
        btn_layout.addWidget(self.new_session_btn)

        self.save_btn = QPushButton("保存")
        self.save_btn.setToolTip("保存选中的会话作为当前项目的活动会话")
        self.save_btn.setStyleSheet(
            "background-color: #3498db; color: white; font-weight: bold; padding: 6px 20px;"
        )
        self.save_btn.clicked.connect(self._on_save_clicked)
        self.save_btn.setEnabled(False)
        btn_layout.addWidget(self.save_btn)

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btn_layout.addWidget(cancel_btn)

        layout.addLayout(btn_layout)

    def _load_sessions(self) -> None:
        """加载会话列表"""
        if not _HAS_SDK or not self.project_path:
            self.session_list.addItem("无法加载会话列表（SDK 不可用或项目路径未设置）")
            return

        try:
            self._sessions = list_sessions(directory=self.project_path, limit=50)
        except Exception as e:
            self.session_list.addItem(f"加载会话失败: {e}")
            return

        if not self._sessions:
            self.session_list.addItem("该项目暂无历史会话")
            return

        # 填充列表
        for session in self._sessions:
            # 构建显示文本：只显示标题，简洁明了
            title = session.summary or session.custom_title or "未命名会话"

            # 使用图标前缀区分状态
            if session.session_id == self.current_session_id:
                display_text = f"✅ {title}"
            else:
                display_text = f"💬 {title}"

            item = QListWidgetItem(display_text)
            item.setData(Qt.ItemDataRole.UserRole, session.session_id)

            # 标记当前会话
            if session.session_id == self.current_session_id:
                font = item.font()
                font.setBold(True)
                item.setFont(font)

            self.session_list.addItem(item)

    def _on_session_selected(self, current: QListWidgetItem, previous: QListWidgetItem) -> None:
        """选中会话时更新右侧详情"""
        if not current:
            return

        session_id = current.data(Qt.ItemDataRole.UserRole)
        if not session_id:
            return

        self._selected_session_id = session_id
        self.save_btn.setEnabled(True)

        # 查找会话元数据
        session_info = None
        for s in self._sessions:
            if s.session_id == session_id:
                session_info = s
                break

        if not session_info:
            return

        # 更新元信息
        title = session_info.summary or session_info.custom_title or "未命名会话"
        sid_short = session_info.session_id[:20] if len(session_info.session_id) > 20 else session_info.session_id

        last_modified = ""
        if session_info.last_modified:
            try:
                dt = datetime.fromtimestamp(session_info.last_modified / 1000)
                last_modified = dt.strftime("%Y-%m-%d %H:%M:%S")
            except (OSError, ValueError, OverflowError):
                last_modified = str(session_info.last_modified)

        meta_text = (
            f"**标题:** {title}<br>"
            f"**Session ID:** `{sid_short}`<br>"
            f"**最后修改:** {last_modified}<br>"
        )
        if session_info.git_branch:
            meta_text += f"**Git 分支:** {session_info.git_branch}<br>"
        if session_info.cwd:
            meta_text += f"**工作目录:** {session_info.cwd}<br>"
        if session_info.tag:
            meta_text += f"**标签:** {session_info.tag}<br>"
        if session_info.file_size:
            meta_text += f"**文件大小:** {session_info.file_size} bytes"

        self.meta_label.setText(meta_text)

        # 加载消息内容
        self._load_session_messages(session_id)

    def _load_session_messages(self, session_id: str) -> None:
        """加载并显示会话消息 - 使用 MarkdownPreview"""
        self.messages_preview.set_markdown("正在加载消息...")

        if not _HAS_SDK:
            self.messages_preview.set_markdown("SDK 不可用，无法加载消息")
            return

        try:
            messages = get_session_messages(session_id, directory=self.project_path, limit=100)
        except Exception as e:
            self.messages_preview.set_markdown(f"加载消息失败: {e}")
            return

        if not messages:
            self.messages_preview.set_markdown("该会话暂无消息")
            return

        # 构建 Markdown 内容
        md_lines = ["# 会话消息\n"]

        for msg in messages:
            role = msg.type if hasattr(msg, 'type') else "unknown"
            uuid = msg.uuid if hasattr(msg, 'uuid') else ""

            # 提取消息内容
            content = ""
            if hasattr(msg, 'message') and msg.message:
                msg_data = msg.message
                if isinstance(msg_data, dict):
                    # 尝试提取文本内容
                    if 'content' in msg_data:
                        content_data = msg_data['content']
                        if isinstance(content_data, list) and content_data:
                            for block in content_data:
                                if isinstance(block, dict):
                                    if 'text' in block:
                                        content += block['text']
                                elif isinstance(block, str):
                                    content += block
                        elif isinstance(content_data, str):
                            content = content_data
                    elif 'text' in msg_data:
                        content = msg_data['text']
                elif isinstance(msg_data, str):
                    content = msg_data

            # 构建 Markdown 条目
            role_display = role.upper()
            md_lines.append(f"## {role_display} ({uuid[:8]})")

            if content:
                # 截断过长的内容
                if len(content) > 1000:
                    content = content[:1000] + "..."
                md_lines.append(f"```\n{content}\n```")
            else:
                md_lines.append("*(无内容)*")

            md_lines.append("\n---\n")

        self.messages_preview.set_markdown("\n".join(md_lines))

    def _on_session_double_clicked(self, item: QListWidgetItem) -> None:
        """双击会话直接保存"""
        self._on_save_clicked()

    def _on_new_session_clicked(self) -> None:
        """创建新会话"""
        # 弹出输入对话框，让用户输入会话标题
        title, ok = QInputDialog.getText(
            self,
            "新建会话",
            "请输入会话标题（可选）:",
            text="",
        )
        if not ok:
            return

        # 生成新的 session_id
        import uuid
        new_session_id = str(uuid.uuid4())

        # 创建新会话项并添加到列表
        display_text = f"🆕 {title}" if title else f"🆕 新会话 {new_session_id[:8]}"
        item = QListWidgetItem(display_text)
        item.setData(Qt.ItemDataRole.UserRole, new_session_id)
        font = item.font()
        font.setBold(True)
        item.setFont(font)
        self.session_list.addItem(item)

        # 选中新创建的会话
        self.session_list.setCurrentItem(item)
        self._selected_session_id = new_session_id
        self.save_btn.setEnabled(True)

        # 更新右侧详情
        self.meta_label.setText(
            f"**标题:** {title or '新会话'}<br>"
            f"**Session ID:** `{new_session_id}`<br>"
            f"**状态:** 新创建（尚未使用）<br>"
        )
        self.messages_preview.set_markdown("这是一个新创建的会话，尚未有任何消息。\n\n点击「保存」将其设为当前项目的活动会话。")

    def _on_save_clicked(self) -> None:
        """保存选中的会话"""
        if not self._selected_session_id:
            QMessageBox.warning(self, "提示", "请先选择一个会话")
            return

        # 写入 session_id.txt
        if self.project_path:
            session_file = os.path.join(self.project_path, ".workbuddy", "session_id.txt")
            try:
                os.makedirs(os.path.dirname(session_file), exist_ok=True)
                with open(session_file, "w", encoding="utf-8") as f:
                    f.write(self._selected_session_id)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"保存 session_id 失败: {e}")
                return

        self.session_selected.emit(self._selected_session_id)
        self.accept()
