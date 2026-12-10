"""设置面板 - 直接嵌入主窗口，非弹窗"""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QFormLayout, QLineEdit, QPushButton,
    QHBoxLayout, QFileDialog, QMessageBox, QTextEdit, QLabel,
    QListWidget, QListWidgetItem, QGroupBox, QSplitter,
    QTableWidget, QTableWidgetItem, QHeaderView, QAbstractItemView,
    QComboBox,
)
from PyQt6.QtCore import Qt, pyqtSignal

from models.data_models import AppSettings
from config.settings import load_settings, save_settings, plugins_directory, mcp_directory
from ui.components.scroll_wrap import wrap_scroll
from ui.components.plugin_templates_view import PluginTemplatesView


class SettingsPanel(QWidget):
    """设置面板 - 直接嵌入主窗口"""

    settings_saved = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._settings = load_settings()
        self._setup_ui()
        self._load_values()

    def _setup_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # 标题（主题 QSS 统一，不硬编码颜色）
        title = QLabel("⚙️ 设置")
        title.setStyleSheet("font-size: 20px; font-weight: bold;")
        layout.addWidget(title)

        # 基本设置组
        basic_group = QGroupBox("基本设置")
        basic_layout = QFormLayout(basic_group)
        basic_layout.setSpacing(10)

        # 主题
        self.theme_combo = QComboBox()
        self.theme_combo.addItem("亮色", "light")
        self.theme_combo.addItem("暗色", "dark")
        basic_layout.addRow("界面主题:", self.theme_combo)

        # 工作目录
        dir_layout = QHBoxLayout()
        self.workspace_edit = QLineEdit()
        self.workspace_edit.setPlaceholderText("选择基本工作目录...")
        browse_btn = QPushButton("浏览...")
        browse_btn.clicked.connect(self._browse_workspace)
        dir_layout.addWidget(self.workspace_edit)
        dir_layout.addWidget(browse_btn)
        basic_layout.addRow("工作目录:", dir_layout)

        # GitCode Token
        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_edit.setPlaceholderText("输入 GitCode Private Token...")
        basic_layout.addRow("Access Token:", self.token_edit)

        # 邮箱
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText("your@email.com")
        basic_layout.addRow("邮箱:", self.email_edit)

        # SKILL 路径
        skill_layout = QHBoxLayout()
        self.skill_path_edit = QLineEdit()
        self.skill_path_edit.setPlaceholderText("选择 SKILL 文件存放目录...")
        skill_browse_btn = QPushButton("浏览...")
        skill_browse_btn.clicked.connect(self._browse_skill_path)
        skill_layout.addWidget(self.skill_path_edit)
        skill_layout.addWidget(skill_browse_btn)
        basic_layout.addRow("SKILL 路径:", skill_layout)

        # 知识库路径
        knowledge_layout = QHBoxLayout()
        self.knowledge_path_edit = QLineEdit()
        self.knowledge_path_edit.setPlaceholderText("选择知识库目录（如鸿蒙接口文档）...")
        knowledge_browse_btn = QPushButton("浏览...")
        knowledge_browse_btn.clicked.connect(self._browse_knowledge_path)
        knowledge_layout.addWidget(self.knowledge_path_edit)
        knowledge_layout.addWidget(knowledge_browse_btn)
        basic_layout.addRow("知识库路径:", knowledge_layout)

        # 经验路径
        lesson_layout = QHBoxLayout()
        self.lesson_path_edit = QLineEdit()
        self.lesson_path_edit.setPlaceholderText("选择经验教训存放目录...")
        lesson_browse_btn = QPushButton("浏览...")
        lesson_browse_btn.clicked.connect(self._browse_lesson_path)
        lesson_layout.addWidget(self.lesson_path_edit)
        lesson_layout.addWidget(lesson_browse_btn)
        basic_layout.addRow("经验路径:", lesson_layout)

        for attr, title, default, hint in (
            ('plugin_path', '插件包路径', plugins_directory(), '包含 file-editors 子目录的全局插件包目录'),
            ('mcp_path', 'MCP 包路径', mcp_directory(), '包含 DevEco 等可选 MCP 包的全局目录；保存后重新打开 AI 配置'),
        ):
            row = QHBoxLayout()
            edit = QLineEdit()
            edit.setPlaceholderText(str(default))
            edit.setToolTip(hint)
            button = QPushButton('浏览...')
            button.clicked.connect(lambda _checked=False, control=edit, label=title: self._browse_package_path(control, label))
            row.addWidget(edit)
            row.addWidget(button)
            setattr(self, attr + '_edit', edit)
            basic_layout.addRow(title + ':', row)

        layout.addWidget(basic_group)

        # 组织设置组
        org_group = QGroupBox("GitCode 组织设置")
        org_layout = QVBoxLayout(org_group)
        org_layout.setSpacing(10)

        # 组织列表
        org_list_layout = QHBoxLayout()
        org_list_layout.addWidget(QLabel("组织列表:"))

        add_org_btn = QPushButton("+ 添加")
        add_org_btn.clicked.connect(self._add_org)
        org_list_layout.addWidget(add_org_btn)

        del_org_btn = QPushButton("- 删除")
        del_org_btn.clicked.connect(self._del_org)
        org_list_layout.addWidget(del_org_btn)

        org_list_layout.addStretch()
        org_layout.addLayout(org_list_layout)

        self.org_list = QListWidget()
        self.org_list.setMaximumHeight(120)
        org_layout.addWidget(self.org_list)

        # 个人开发组织
        personal_layout = QHBoxLayout()
        personal_layout.addWidget(QLabel("个人开发组织:"))
        self.personal_org_edit = QLineEdit()
        self.personal_org_edit.setPlaceholderText("输入个人开发组织名称")
        personal_layout.addWidget(self.personal_org_edit)
        org_layout.addLayout(personal_layout)

        layout.addWidget(org_group)

        # 环境变量组
        env_group = QGroupBox("运行环境变量（仅在 WorkNode 内部生效，不影响系统环境）")
        env_layout = QVBoxLayout(env_group)
        env_layout.setSpacing(8)

        env_hint = QLabel(
            "提示：可在此添加 Git、Node.js 等工具的路径。"
            "例如添加 PATH 变量指向 Git 的 bin 目录，确保终端能正确定位 bash。"
        )
        env_hint.setStyleSheet("font-size: 11px;")
        env_hint.setWordWrap(True)
        env_layout.addWidget(env_hint)

        env_toolbar = QHBoxLayout()
        add_env_btn = QPushButton("+ 添加变量")
        add_env_btn.clicked.connect(self._add_env_var)
        env_toolbar.addWidget(add_env_btn)

        del_env_btn = QPushButton("- 删除选中")
        del_env_btn.clicked.connect(self._del_env_var)
        env_toolbar.addWidget(del_env_btn)
        env_toolbar.addStretch()
        env_layout.addLayout(env_toolbar)

        self.env_table = QTableWidget(0, 2)
        self.env_table.setHorizontalHeaderLabels(["变量名", "变量值"])
        self.env_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.env_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.env_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.env_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.env_table.setMaximumHeight(200)
        self.env_table.verticalHeader().setVisible(False)
        env_layout.addWidget(self.env_table)

        layout.addWidget(env_group)

        # 插件模板组（只读）：右键「🧩 添加插件」菜单显示名称与简述、点击进入填写，
        # 模板全文（含嵌套围栏语法）在这里看——菜单保持简易、细节集中一处。
        plugin_group = QGroupBox("插件模板（右键「添加插件」插入的就是这些原文）")
        plugin_layout = QVBoxLayout(plugin_group)
        plugin_layout.setSpacing(8)
        self.plugin_templates_view = PluginTemplatesView()
        plugin_layout.addWidget(self.plugin_templates_view)
        layout.addWidget(plugin_group)

        # 保存按钮（主题 QSS 的 #primaryBtn 提供 accent 配色，不硬编码）
        save_btn = QPushButton("💾 保存设置")
        save_btn.setObjectName("primaryBtn")
        save_btn.clicked.connect(self._save)
        layout.addWidget(save_btn, alignment=Qt.AlignmentFlag.AlignCenter)
        layout.addStretch()  # 将保存按钮推到上方，而不是底部

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    def _browse_workspace(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择工作目录")
        if path:
            self.workspace_edit.setText(path)

    def _browse_skill_path(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择 SKILL 存放目录")
        if path:
            self.skill_path_edit.setText(path)

    def _browse_knowledge_path(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择知识库目录")
        if path:
            self.knowledge_path_edit.setText(path)

    def _browse_lesson_path(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "选择经验教训存放目录")
        if path:
            self.lesson_path_edit.setText(path)

    def _browse_package_path(self, control, title):
        path = QFileDialog.getExistingDirectory(self, '选择' + title, control.text() or control.placeholderText())
        if path:
            control.setText(path)

    def _load_values(self) -> None:
        self.workspace_edit.setText(self._settings.workspace_dir)
        self.token_edit.setText(self._settings.gitcode_token)
        self.email_edit.setText(self._settings.email)
        self.personal_org_edit.setText(self._settings.personal_org)
        self.skill_path_edit.setText(self._settings.skill_path)
        self.knowledge_path_edit.setText(self._settings.knowledge_path)
        self.lesson_path_edit.setText(self._settings.lesson_path)
        self.plugin_path_edit.setText(self._settings.plugin_path)
        self.mcp_path_edit.setText(self._settings.mcp_path)

        # 主题下拉
        idx = self.theme_combo.findData(self._settings.theme)
        self.theme_combo.setCurrentIndex(idx if idx >= 0 else 0)

        self.org_list.clear()
        for org in self._settings.organizations:
            if org:
                self.org_list.addItem(org)

        # 加载环境变量
        self.env_table.setRowCount(0)
        for var in self._settings.env_vars:
            key = var.get("key", "")
            value = var.get("value", "")
            if key or value:  # 即使空的也显示，方便用户删除
                row = self.env_table.rowCount()
                self.env_table.insertRow(row)
                self.env_table.setItem(row, 0, QTableWidgetItem(key))
                self.env_table.setItem(row, 1, QTableWidgetItem(value))

    def _add_org(self) -> None:
        """添加组织"""
        from PyQt6.QtWidgets import QInputDialog
        text, ok = QInputDialog.getText(self, "添加组织", "输入组织名称:")
        if ok and text.strip():
            org = text.strip()
            # 检查是否已存在
            for i in range(self.org_list.count()):
                if self.org_list.item(i).text() == org:
                    QMessageBox.information(self, "提示", f"组织 '{org}' 已存在")
                    return
            self.org_list.addItem(org)

    def _del_org(self) -> None:
        """删除选中的组织"""
        current = self.org_list.currentRow()
        if current >= 0:
            self.org_list.takeItem(current)

    def _add_env_var(self) -> None:
        """添加一行空的环境变量"""
        row = self.env_table.rowCount()
        self.env_table.insertRow(row)
        self.env_table.setItem(row, 0, QTableWidgetItem(""))
        self.env_table.setItem(row, 1, QTableWidgetItem(""))

    def _del_env_var(self) -> None:
        """删除选中的环境变量行"""
        rows = set()
        for item in self.env_table.selectedItems():
            rows.add(item.row())
        for row in sorted(rows, reverse=True):
            self.env_table.removeRow(row)

    def _save(self) -> None:
        self._settings.workspace_dir = self.workspace_edit.text().strip()
        self._settings.gitcode_token = self.token_edit.text().strip()
        self._settings.email = self.email_edit.text().strip()

        orgs = []
        for i in range(self.org_list.count()):
            orgs.append(self.org_list.item(i).text())
        self._settings.organizations = orgs

        self._settings.personal_org = self.personal_org_edit.text().strip()
        self._settings.skill_path = self.skill_path_edit.text().strip()
        self._settings.knowledge_path = self.knowledge_path_edit.text().strip()
        self._settings.lesson_path = self.lesson_path_edit.text().strip()
        self._settings.plugin_path = self.plugin_path_edit.text().strip()
        self._settings.mcp_path = self.mcp_path_edit.text().strip()

        # 界面主题
        self._settings.theme = self.theme_combo.currentData() or "light"

        # 保存环境变量
        env_vars = []
        for row in range(self.env_table.rowCount()):
            key_item = self.env_table.item(row, 0)
            value_item = self.env_table.item(row, 1)
            key = key_item.text().strip() if key_item else ""
            value = value_item.text().strip() if value_item else ""
            if key or value:
                env_vars.append({"key": key, "value": value})
        self._settings.env_vars = env_vars

        save_settings(self._settings)
        # 主题立即生效（存盘后按新主题重设全局 QSS / palette）
        self._apply_theme()
        QMessageBox.information(self, "提示", "设置已保存")
        self.settings_saved.emit()

    def _apply_theme(self) -> None:
        """把当前选中的主题应用到应用级（保存设置时触发）。"""
        name = self.theme_combo.currentData() or "light"
        try:
            from PyQt6.QtWidgets import QApplication
            from ui.theme import apply_theme
            apply_theme(QApplication.instance(), name, persist=False)
        except Exception:
            pass

    def on_show(self) -> None:
        """显示时刷新"""
        self._settings = load_settings()
        self._load_values()
