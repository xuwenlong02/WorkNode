"""Configure arbitrary shell executables without adding a terminal strategy."""
from ui.i18n import tr
import json
import uuid

from PyQt6.QtCore import Qt
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QDialog, QDialogButtonBox, QFileDialog, QFormLayout,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QMessageBox,
    QPlainTextEdit, QPushButton, QVBoxLayout, QWidget,
)

from core.terminal.profiles import profile_from_dict, profile_to_dict


class TerminalProfilesDialog(QDialog):
    def __init__(self, profiles, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("自定义终端"))
        self.resize(660, 500)
        self.profiles = [dict(item) for item in profiles]
        self._selected = -1
        layout = QVBoxLayout(self)
        note = QLabel(tr("已安装的常见终端会自动显示在 ➕ 菜单。此处可添加其他终端，保存后新建标签即可使用。"))
        note.setWordWrap(True)
        layout.addWidget(note)
        body = QHBoxLayout()
        layout.addLayout(body)
        left = QVBoxLayout()
        body.addLayout(left, 1)
        self.list = QListWidget()
        left.addWidget(self.list)
        actions = QHBoxLayout()
        left.addLayout(actions)
        add = QPushButton(tr("新增"))
        remove = QPushButton(tr("删除"))
        actions.addWidget(add)
        actions.addWidget(remove)
        add.clicked.connect(self._add)
        remove.clicked.connect(self._remove)
        self.form = QWidget()
        fields = QFormLayout(self.form)
        fields.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        body.addWidget(self.form, 2)
        self.name = QLineEdit()
        self.path = QLineEdit()
        picker = QHBoxLayout()
        picker.addWidget(self.path)
        browse = QPushButton(tr("浏览…"))
        picker.addWidget(browse)
        browse.clicked.connect(self._browse)
        self.args = QPlainTextEdit()
        self.args.setPlaceholderText(tr("每行一个参数，例如：\n--login\n-i"))
        self.args.setMaximumHeight(100)
        self.family = ChoiceBox()
        for label, value in (("通用", "generic"), ("PowerShell", "powershell"),
                             ("命令提示符", "cmd"), ("Bash / POSIX", "bash"), ("WSL", "wsl")):
            self.family.addItem(label, value)
        self.env = QPlainTextEdit()
        self.env.setPlaceholderText(tr('{"MY_VAR": "value"}；留空则继承环境'))
        self.env.setMaximumHeight(90)
        fields.addRow(tr("名称"), self.name)
        fields.addRow(tr("可执行文件"), picker)
        fields.addRow(tr("启动参数"), self.args)
        fields.addRow(tr("Shell 类型"), self.family)
        fields.addRow(tr("环境变量（JSON）"), self.env)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Save).setText(tr("保存"))
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr("取消"))
        layout.addWidget(buttons)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        self.list.currentRowChanged.connect(self._select)
        self._reload()

    def _stash(self):
        if 0 <= self._selected < len(self.profiles):
            item = self.profiles[self._selected]
            item.update(display_name=self.name.text().strip(), program=self.path.text().strip(),
                        args=self.args.toPlainText().splitlines(), family=self.family.currentData())
            # Keep editing invalid JSON while switching rows; validate on Save.
            item["_env_text"] = self.env.toPlainText()

    def _reload(self, row=0):
        self.list.blockSignals(True)
        self.list.clear()
        for item in self.profiles:
            self.list.addItem(item.get("display_name") or item.get("name") or "新终端")
        self.list.setCurrentRow(row if self.profiles else -1)
        self.list.blockSignals(False)
        self._selected = -1
        self._select(self.list.currentRow())

    def _select(self, row):
        self._stash()
        self._selected = row
        self.form.setEnabled(row >= 0)
        item = self.profiles[row] if row >= 0 else {}
        self.name.setText(item.get("display_name", item.get("name", "")))
        self.path.setText(item.get("program", item.get("path", "")))
        self.args.setPlainText("\n".join(item.get("args", [])))
        index = self.family.findData(item.get("family", "generic"))
        self.family.setCurrentIndex(max(0, index))
        self.env.setPlainText(item.get("_env_text", json.dumps(item.get("env", {}), ensure_ascii=False, indent=2)))

    def _add(self):
        self._stash()
        self.profiles.append(dict(key="custom-" + uuid.uuid4().hex, display_name="新终端", program="", args=[]))
        self._reload(len(self.profiles) - 1)

    def _remove(self):
        row = self.list.currentRow()
        if row >= 0:
            self.profiles.pop(row)
            self._selected = -1
            self._reload(min(row, len(self.profiles) - 1))

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, tr("选择终端程序"), self.path.text(), "程序 (*.exe *.com *.cmd *.bat);;所有文件 (*)")
        if path:
            self.path.setText(path)

    def _save(self):
        self._stash()
        result = []
        try:
            for index, item in enumerate(self.profiles):
                data = dict(item)
                data["env"] = json.loads(data.pop("_env_text", json.dumps(data.get("env", {}))).strip() or "{}")
                if not data.get("display_name"):
                    raise ValueError("请填写终端名称")
                result.append(profile_to_dict(profile_from_dict(data)))
        except (ValueError, TypeError) as error:
            QMessageBox.warning(self, tr("终端配置有误"), f"第 {index + 1} 个终端：{error}")
            return
        self.profiles = result
        self.accept()
