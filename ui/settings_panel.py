"""Application preferences, embedded in the main window."""
from PyQt6.QtCore import Qt, pyqtSignal

from config.settings import load_settings, save_settings, plugins_directory, mcp_directory
from ui.components.plugin_templates_view import PluginTemplatesView
from ui.i18n import LANGUAGES, apply_language, bind, language, tr
from ui.widgets.buttons import set_primary
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.list_style import configure_navigation_list
from ui.widgets.qt import (
    QAbstractItemView, QApplication, QFileDialog, QFrame, QHeaderView, QHBoxLayout,
    QInputDialog, QLabel, QLineEdit, QListWidget, QMessageBox, QPushButton,
    QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)
from ui.widgets.scroll_wrap import wrap_scroll


class SettingsPanel(QWidget):
    settings_saved = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('settingsPanel')
        self._sections = []
        self._setup_ui()
        language.changed.connect(self._retranslate)
        self._retranslate()
        self.on_show()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 18, 24, 16)
        layout.setSpacing(16)
        header = QHBoxLayout()
        heading = bind(QLabel(), '设置')
        heading.setObjectName('settingsTitle')
        header.addWidget(heading)
        header.addSpacing(16)
        self.search = bind(QLineEdit(), '搜索设置', 'placeholderText')
        self.search.setObjectName('settingsSearch')
        self.search.setClearButtonEnabled(True)
        header.addWidget(self.search, 1)
        layout.addLayout(header)

        body = QHBoxLayout()
        body.setSpacing(16)
        self.nav = QListWidget()
        self.nav.setObjectName('settingsNav')
        self.nav.setFrameShape(QFrame.Shape.NoFrame)
        self.nav.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        body.addWidget(self.nav)
        rule = QFrame()
        rule.setObjectName('settingsRule')
        rule.setFixedWidth(1)
        body.addWidget(rule)
        self.stack = QStackedWidget()
        body.addWidget(self.stack, 1)
        layout.addLayout(body, 1)

        self.saved = bind(QLabel(), '设置已保存')
        self._general()
        self._paths()
        self._gitcode()
        self._environment()
        self._page('插件模板')
        self.plugin_templates_view = PluginTemplatesView()
        self._field('围栏插件', self.plugin_templates_view, expand=True)
        self.empty = bind(QLabel(), '没有匹配的设置')
        self.empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.stack.addWidget(self.empty)
        configure_navigation_list(self.nav)
        self.nav.currentRowChanged.connect(self.stack.setCurrentIndex)
        self.search.textChanged.connect(self._filter)
        self.nav.setCurrentRow(0)

        footer = QHBoxLayout()
        self.saved.setObjectName('settingsSaved')
        self.saved.hide()
        footer.addWidget(self.saved)
        footer.addStretch()
        self.reset_button = bind(QPushButton(), '放弃更改')
        self.reset_button.clicked.connect(self.on_show)
        footer.addWidget(self.reset_button)
        self.save_button = bind(QPushButton(), '保存设置')
        self.save_button.setObjectName('primaryBtn')
        set_primary(self.save_button)
        self.save_button.clicked.connect(self._save)
        footer.addWidget(self.save_button)
        layout.addLayout(footer)
        for edit in self.findChildren(QLineEdit):
            if edit is not self.search:
                edit.textChanged.connect(self.saved.hide)
        for combo in (self.language_combo, self.theme_combo):
            combo.currentIndexChanged.connect(self.saved.hide)
        self.env_table.itemChanged.connect(self.saved.hide)

    def _page(self, title):
        content = QWidget()
        content.setObjectName('settingsContent')
        page = QVBoxLayout(content)
        page.setContentsMargins(8, 4, 16, 20)
        page.setSpacing(20)
        heading = bind(QLabel(), title)
        heading.setObjectName('settingsHeading')
        page.addWidget(heading)
        page.addStretch()
        self._sections.append((title, page, []))
        self.nav.addItem(tr(title))
        self.stack.addWidget(wrap_scroll(content))

    def _field(self, title, widget, hint='', *, keywords='', expand=False):
        _, page, fields = self._sections[-1]
        group = QWidget()
        box = QVBoxLayout(group)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(6)
        label = bind(QLabel(), title)
        label.setObjectName('settingsLabel')
        label.setWordWrap(True)
        label.setBuddy(widget)
        box.addWidget(label)
        if hint:
            note = bind(QLabel(), hint)
            note.setObjectName('settingsHint')
            note.setWordWrap(True)
            box.addWidget(note)
        box.addWidget(widget, 1 if expand else 0)
        if expand:
            page.takeAt(page.count() - 1)
            page.addWidget(group, 1)
        else:
            page.insertWidget(page.count() - 1, group)
        fields.append((group, (title, hint, keywords)))

    def _directory(self, attr, title, hint='', default=''):
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        edit = QLineEdit()
        setattr(self, attr + '_edit', edit)
        if default:
            edit.setPlaceholderText(str(default))
        else:
            bind(edit, '选择目录…', 'placeholderText')
        layout.addWidget(edit, 1)
        button = bind(QPushButton(), '浏览…')
        def browse():
            path = QFileDialog.getExistingDirectory(self, tr(title), edit.text() or str(default))
            if path:
                edit.setText(path)
        button.clicked.connect(browse)
        layout.addWidget(button)
        row.setFocusProxy(edit)
        self._field(title, row, hint)

    def _general(self):
        self._page('常用设置')
        self.language_combo = ChoiceBox()
        self.language_combo.setObjectName('languageCombo')
        self.language_combo.addItem('', 'system')
        for code, name in LANGUAGES.items():
            self.language_combo.addItem(name, code)
        self.language_combo.setMaximumWidth(380)
        self._field('界面语言', self.language_combo, '保存后切换显示语言，笔记内容保持原样。',
                    keywords='language 语言 語言 言語 언어 langue Sprache ' + ' '.join(LANGUAGES.values()))
        self.theme_combo = ChoiceBox()
        self.theme_combo.addItem('', 'light')
        self.theme_combo.addItem('', 'dark')
        self.theme_combo.setMaximumWidth(380)
        self._field('界面主题', self.theme_combo, keywords='theme 亮色 暗色 light dark')
        self._directory('workspace', '工作目录', '工作台会在此目录中查找笔记空间。')

    def _paths(self):
        self._page('资源与扩展')
        self._directory('skill_path', '技能目录')
        self._directory('knowledge_path', '知识库目录')
        self._directory('lesson_path', '经验目录', '在笔记中使用的 Lesson 存放位置。')
        self._directory('plugin_path', '插件包目录', '包含 file-editors 和 workbench 子目录。', plugins_directory())
        self._directory('mcp_path', 'MCP 包目录', '保存后重新打开 AI 配置以加载扩展工具。', mcp_directory())

    def _list_editor(self, view, add_title, add, remove_title, remove):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(view, 1)
        tools = QHBoxLayout()
        for caption, slot in ((add_title, add), (remove_title, remove)):
            button = bind(QPushButton(), caption)
            button.clicked.connect(slot)
            tools.addWidget(button)
        tools.addStretch()
        layout.addLayout(tools)
        view.model().rowsInserted.connect(self.saved.hide)
        view.model().rowsRemoved.connect(self.saved.hide)
        widget.setFocusProxy(view)
        return widget

    def _gitcode(self):
        self._page('GitCode')
        self.token_edit = QLineEdit()
        self.token_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.token_edit.setPlaceholderText('GitCode Private Token')
        self._field('访问令牌', self.token_edit, keywords='Access Token')
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText('your@email.com')
        self._field('邮箱', self.email_edit)
        self.personal_org_edit = QLineEdit()
        self._field('个人开发组织', self.personal_org_edit)
        self.org_list = QListWidget()
        self.org_list.setMinimumHeight(110)
        self._field('组织列表', self._list_editor(self.org_list, '添加组织', self._add_org,
                    '删除选中', self._del_org), expand=True)

    def _environment(self):
        self._page('运行环境')
        self.env_table = QTableWidget(0, 2)
        self.env_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.env_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.env_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.env_table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.env_table.setMinimumHeight(180)
        self.env_table.verticalHeader().hide()
        editor = self._list_editor(self.env_table, '添加变量', self._add_env_var, '删除选中', self._del_env_var)
        self._field('环境变量', editor, '仅在 WorkNode 内生效，不修改系统环境变量。', keywords='PATH Git Node.js', expand=True)

    def _retranslate(self):
        self.language_combo.setItemText(0, tr('跟随系统'))
        for i, key in enumerate(('亮色', '暗色')):
            self.theme_combo.setItemText(i, tr(key))
        self.env_table.setHorizontalHeaderLabels([tr('变量名'), tr('变量值')])
        for i, (title, _, _) in enumerate(self._sections):
            self.nav.item(i).setText(tr(title))
        width = max(self.nav.fontMetrics().horizontalAdvance(tr(t)) for t, _, _ in self._sections)
        self.nav.setFixedWidth(max(164, width + 48))
        self.search.clear()
        self._filter()

    def _filter(self):
        query = self.search.text().strip().casefold()
        visible = []
        for i, (title, _, fields) in enumerate(self._sections):
            show_all = not query or query in tr(title).casefold() or query in title.casefold()
            for group, keys in fields:
                match = show_all or any(query in tr(key).casefold() or query in key.casefold() for key in keys)
                group.setVisible(match)
            found = any(not group.isHidden() for group, _ in fields)
            self.nav.item(i).setHidden(not found)
            if found:
                visible.append(i)
        if not visible:
            self.stack.setCurrentWidget(self.empty)
        else:
            index = self.nav.currentRow() if self.nav.currentRow() in visible else visible[0]
            self.nav.setCurrentRow(index)
            self.stack.setCurrentIndex(index)
            if query:
                self.stack.currentWidget().verticalScrollBar().setValue(0)

    def on_show(self):
        settings = load_settings()
        for field, edit in self._edits().items():
            edit.setText(getattr(settings, field))
        for combo, value in ((self.language_combo, settings.language), (self.theme_combo, settings.theme)):
            combo.setCurrentIndex(max(0, combo.findData(value)))
        self.org_list.clear()
        self.org_list.addItems([name for name in settings.organizations if name])
        self.env_table.setRowCount(0)
        for var in settings.env_vars:
            if var.get('key') or var.get('value'):
                self._insert_env(var.get('key', ''), var.get('value', ''))
        self.saved.hide()

    def _edits(self):
        return dict(workspace_dir=self.workspace_edit, gitcode_token=self.token_edit, email=self.email_edit,
                    personal_org=self.personal_org_edit, skill_path=self.skill_path_edit,
                    knowledge_path=self.knowledge_path_edit, lesson_path=self.lesson_path_edit,
                    plugin_path=self.plugin_path_edit, mcp_path=self.mcp_path_edit)

    def _add_org(self):
        text, ok = QInputDialog.getText(self, tr('添加组织'), tr('组织名称'))
        name = text.strip()
        if ok and name:
            if self.org_list.findItems(name, Qt.MatchFlag.MatchExactly):
                QMessageBox.information(self, tr('提示'), tr('组织已存在'))
            else:
                self.org_list.addItem(name)

    def _del_org(self):
        if self.org_list.currentRow() >= 0:
            self.org_list.takeItem(self.org_list.currentRow())

    def _insert_env(self, key, value):
        row = self.env_table.rowCount()
        self.env_table.insertRow(row)
        self.env_table.setItem(row, 0, QTableWidgetItem(key))
        self.env_table.setItem(row, 1, QTableWidgetItem(value))

    def _add_env_var(self):
        self._insert_env('', '')
        self.env_table.setCurrentCell(self.env_table.rowCount() - 1, 0)
        self.env_table.editItem(self.env_table.currentItem())

    def _del_env_var(self):
        if self.env_table.currentRow() >= 0:
            self.env_table.removeRow(self.env_table.currentRow())

    def _save(self):
        settings = load_settings()
        for field, edit in self._edits().items():
            setattr(settings, field, edit.text().strip())
        settings.organizations = [self.org_list.item(i).text() for i in range(self.org_list.count())]
        settings.theme = self.theme_combo.currentData()
        settings.language = self.language_combo.currentData()
        settings.env_vars = []
        for row in range(self.env_table.rowCount()):
            key, value = [(self.env_table.item(row, col).text().strip() if self.env_table.item(row, col) else '')
                          for col in (0, 1)]
            if key or value:
                settings.env_vars.append(dict(key=key, value=value))
        try:
            save_settings(settings)
        except OSError as exc:
            QMessageBox.warning(self, tr('保存失败'), str(exc))
            return
        self._apply_theme()
        apply_language(QApplication.instance(), settings.language)
        self.saved.show()
        self.settings_saved.emit()

    def _apply_theme(self):
        from ui.widgets.theme import apply_theme
        apply_theme(QApplication.instance(), self.theme_combo.currentData(), persist=False)
