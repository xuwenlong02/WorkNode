"""Manual environment selection and asynchronous remote file browsing."""
from __future__ import annotations

from ui.i18n import tr
import json
import posixpath
from pathlib import Path
from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QApplication, QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLineEdit,
                            QPushButton, QLabel, QTreeWidget, QTreeWidgetItem,
                            QMessageBox)

from core.documents.working_copy import atomic_write, read_revision
from core.remote.client import RemoteConfig, AgentClient
from utils.async_worker import run_cpu
from ui.widgets.file_menu import build_file_menu


class RemoteFilesDialog(QDialog):
    file_requested = pyqtSignal(str)

    def __init__(self, client, parent=None):
        super().__init__(parent)
        self.client = client
        self._workers = []
        self._closed = False
        self._generation = 0
        self.setWindowTitle("远程工作区 · " + client.hello["root"])
        self.resize(750, 570)
        layout = QVBoxLayout(self)
        refresh = QPushButton(tr("刷新根目录"))
        refresh.clicked.connect(self.reload)
        layout.addWidget(refresh)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([tr("远程文件")])
        self.tree.itemExpanded.connect(self.expand)
        self.tree.itemDoubleClicked.connect(self.open_item)
        self.tree.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self._show_context_menu)
        layout.addWidget(self.tree)
        self.reload()

    def reload(self, path=None):
        self._generation += 1
        self.tree.clear()
        self._root = path if isinstance(path, str) else self.client.hello['root']
        root = QTreeWidgetItem([self._root])
        root.setData(0, Qt.ItemDataRole.UserRole, (self._root, True))
        self.tree.addTopLevelItem(root)
        self.expand(root)

    def build_file_menu(self, item):
        path, directory = item.data(0, Qt.ItemDataRole.UserRole)
        generation = self._generation
        def guarded(callback):
            return lambda: callback() if not self._closed and generation == self._generation else None
        base = self._root.replace('\\', '/')
        parent = posixpath.dirname(base.rstrip('/'))
        return build_file_menu(parent=self, is_dir=directory, previewable=path.lower().endswith('.md'), callbacks={
            'reload': guarded(lambda: self.reload(self._root)),
            'set_base': guarded(lambda: self.reload(path)) if directory else None,
            'up': guarded(lambda: self.reload(parent)) if self._root != self.client.hello['root'] else None,
            'root': guarded(self.reload) if self._root != self.client.hello['root'] else None,
            'copy_path': guarded(lambda: QApplication.clipboard().setText(self.client.uri(path))),
            'copy_relative_path': guarded(lambda: QApplication.clipboard().setText(posixpath.relpath(path.replace('\\', '/'), base))),
        })

    def _show_context_menu(self, position):
        item = self.tree.itemAt(position)
        if item is None:
            return
        menu = self.build_file_menu(item)
        try:
            menu.exec(self.tree.viewport().mapToGlobal(position))
        finally:
            menu.deleteLater()

    def expand(self, item):
        path, directory = item.data(0, Qt.ItemDataRole.UserRole)
        if not directory or item.data(0, Qt.ItemDataRole.UserRole + 1):
            return
        item.setData(0, Qt.ItemDataRole.UserRole + 1, True)
        generation = self._generation
        def loaded(entries):
            if self._closed or generation != self._generation or item.treeWidget() is not self.tree:
                return
            item.takeChildren()
            for entry in entries:
                child = QTreeWidgetItem([entry["name"] + ("/" if entry["directory"] else "")])
                child.setData(0, Qt.ItemDataRole.UserRole, (entry["path"], entry["directory"]))
                if entry["directory"]:
                    child.setChildIndicatorPolicy(QTreeWidgetItem.ChildIndicatorPolicy.ShowIndicator)
                item.addChild(child)
            item.setExpanded(True)
        def failed(error):
            if not self._closed and generation == self._generation:
                item.setData(0, Qt.ItemDataRole.UserRole + 1, False)
                QMessageBox.warning(self, tr("远程目录读取失败"), error)
        self._workers.append(run_cpu(lambda: self.client.call("files.list", path=path), loaded, failed))

    def open_item(self, item, _):
        path, directory = item.data(0, Qt.ItemDataRole.UserRole)
        if not directory:
            self.file_requested.emit(self.client.uri(path))
            self.accept()

    def done(self, code):
        self._closed = True
        super().done(code)


class DevelopmentEnvironmentDialog(QDialog):
    connected = pyqtSignal(object, object)
    disconnect_requested = pyqtSignal()
    file_requested = pyqtSignal(str)
    terminal_requested = pyqtSignal()

    def __init__(self, workspace, client=None, parent=None):
        super().__init__(parent)
        self.workspace, self.client = workspace, client
        self._closed = False
        self.setWindowTitle(tr("开发环境（用户手动连接）"))
        self.resize(650, 370)
        layout = QVBoxLayout(self)
        form = QFormLayout()
        self.kind = ChoiceBox()
        self.kind.addItems(["wsl", "ssh"])
        self.target = QLineEdit()
        self.target.setPlaceholderText(tr("WSL 发行版名称 / ~/.ssh/config 中的 Host 或 user@host"))
        self.root = QLineEdit()
        self.root.setPlaceholderText(tr("远程已有项目的绝对路径，例如 /home/me/project"))
        self.python = QLineEdit("python3")
        for label, widget in (("连接方式", self.kind), ("目标", self.target), ("项目目录", self.root), ("Python", self.python)):
            form.addRow(label, widget)
        layout.addLayout(form)
        self.status = QLabel(tr("需要目标环境已安装 Python 3.10+；SSH 使用现有密钥/SSH 配置与已信任主机。"))
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        note = QLabel(tr("远程范围：文件、构建任务、交互终端。AI 和语言服务仍使用本机项目。\n配置只保存连接信息；打开项目不会自动连接，不会自动开启代码图谱。"))
        note.setWordWrap(True)
        layout.addWidget(note)
        controls = QHBoxLayout()
        self.connect_button = QPushButton(tr("连接并保存配置"))
        self.connect_button.clicked.connect(self.connect_agent)
        controls.addWidget(self.connect_button)
        for title, callback in (("断开", self.disconnect_agent), ("浏览远程文件", self.browse), ("新建远程终端", self.create_terminal)):
            button = QPushButton(title)
            button.clicked.connect(callback)
            controls.addWidget(button)
        layout.addLayout(controls)
        self.config_path = Path(workspace, ".worknode", "remote.json")
        try:
            data = json.loads(self.config_path.read_text(encoding="utf-8"))
            self.kind.setCurrentText(data["kind"])
            self.target.setText(data["target"])
            self.root.setText(data["root"])
            self.python.setText(data.get("python", "python3"))
        except (OSError, ValueError, KeyError):
            pass
        if client:
            self.status.setText("已连接：" + client.hello["root"])

    def connect_agent(self):
        if self.client:
            QMessageBox.information(self, tr("已有连接"), tr("请先断开当前环境，再建立新连接。"))
            return
        config = RemoteConfig(self.kind.currentText(), self.target.text().strip(), self.root.text().strip(), self.python.text().strip())
        if not config.root.startswith("/") or not config.python:
            QMessageBox.warning(self, tr("连接参数"), tr("请填写远程绝对路径和 Python 命令。"))
            return
        try:
            argv = config.argv()
        except ValueError as exc:
            QMessageBox.warning(self, tr("连接参数"), str(exc))
            return
        self.connect_button.setEnabled(False)
        self.status.setText(tr("正在连接并检查 Agent 能力……"))
        def connected(client):
            if self._closed:
                import threading
                threading.Thread(target=client.close, daemon=True).start()
                return
            self.client = client
            self.connect_button.setEnabled(True)
            try:
                self.config_path.parent.mkdir(parents=True, exist_ok=True)
                payload = dict(version=1, kind=config.kind, target=config.target, root=config.root, python=config.python)
                atomic_write(str(self.config_path), json.dumps(payload, ensure_ascii=False, indent=2).encode(), read_revision(str(self.config_path))[1])
            except OSError as exc:
                self.status.setText(f"已连接，配置未保存：{exc}")
            else:
                self.status.setText("已连接：" + client.hello["root"])
            self.connected.emit(client, config)
        def failed(error):
            if not self._closed:
                self.connect_button.setEnabled(True)
                self.status.setText("连接失败：" + error)
        self._worker = run_cpu(lambda: AgentClient(argv, environment_id=config.environment_id), connected, failed)

    def disconnect_agent(self):
        if self.client:
            self.disconnect_requested.emit()
            self.client = None
            self.status.setText(tr("已断开；任务恢复使用本机。远程未保存内容仍保留在编辑标签中。"))

    def browse(self):
        if not self.client:
            return
        dialog = RemoteFilesDialog(self.client, self)
        dialog.file_requested.connect(self.file_requested.emit)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            self.accept()

    def create_terminal(self):
        if self.client:
            self.terminal_requested.emit()
            self.accept()

    def done(self, code):
        self._closed = True
        super().done(code)
