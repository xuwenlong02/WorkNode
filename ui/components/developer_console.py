"""Per-workspace Output / Tasks / Problems. No WebEngine or automatic shell."""
from __future__ import annotations

from ui.i18n import tr
from collections import deque
import json
import os
from pathlib import Path
import threading

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QTabWidget, QTextEdit,
                            QPlainTextEdit, QComboBox, QPushButton, QTreeWidget,
                            QTreeWidgetItem, QSplitter, QLineEdit, QMessageBox, QLabel)
from ui.widgets.qt import QHeaderView
from urllib.parse import unquote, urlsplit

from core.diagnostics.problems import DiagnosticStore
from core.documents.working_copy import atomic_write
from core.execution.tasks import TaskRun, load_tasks, task_order
from core.execution.events import subscribe, unsubscribe
from core.terminal_output import strip_terminal_output


class DeveloperConsole(QWidget):
    location_requested = pyqtSignal(str, int, int)
    edit_requested = pyqtSignal(str)
    environment_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.workspace = ""
        self.diagnostics = DiagnosticStore()
        self.runs = {}
        self._items, self._tails, self._logs = {}, {}, {}
        self._task_items, self._task_tails, self._task_logs = {}, {}, {}
        self._cancel_callbacks = {}
        self._shutdown_callbacks = {}
        self._finished_runs = set()
        self._task_owners = {}
        self._incoming, self._outputs = deque(), {}
        self._lock = threading.Lock()
        self._subscription = None
        self.executor = None
        self.tabs = QTabWidget()
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.document().setMaximumBlockCount(4000)
        self.log.setStyleSheet("font-family: Consolas, monospace; font-size: 12px;")
        self.tabs.addTab(self.log, "Log")
        tasks = QWidget()
        layout = QVBoxLayout(tasks)
        controls = QHBoxLayout()
        self.task_picker = QComboBox()
        self.task_picker.setMinimumContentsLength(12)
        controls.addWidget(self.task_picker, 1)
        for title, callback in (("运行", self.run_selected), ("停止", self.stop_selected)):
            button = QPushButton(title)
            button.clicked.connect(callback)
            controls.addWidget(button)
        layout.addLayout(controls)
        controls = QHBoxLayout()
        for title, callback in (("任务配置", self.edit_tasks), ("完整日志", self.open_log),
                                ("开发环境", self.environment_requested.emit)):
            button = QPushButton(title)
            button.clicked.connect(callback)
            controls.addWidget(button)
        controls.addStretch(1)
        layout.addLayout(controls)
        self.environment_label = QLabel(tr("本机 · 任务使用独立进程，终端由用户手动创建"))
        self.environment_label.setWordWrap(True)
        layout.addWidget(self.environment_label)
        splitter = QSplitter(Qt.Orientation.Vertical)
        self.task_tree = QTreeWidget()
        self.task_tree.setHeaderLabels([tr("任务"), tr("状态 / 退出码")])
        self.task_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.task_tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        self.task_tree.currentItemChanged.connect(self._show_output)
        self.output = QPlainTextEdit()
        self.output.setReadOnly(True)
        self.output.setMaximumBlockCount(3000)
        self.output.setStyleSheet("font-family: Consolas, monospace;")
        splitter.addWidget(self.task_tree)
        splitter.addWidget(self.output)
        layout.addWidget(splitter, 1)
        layout.addWidget(QLabel(tr("显示最近输出；完整日志保存在 .worknode/output。取消不计为成功。")))
        self.tabs.addTab(tasks, "Tasks")
        problems = QWidget()
        layout = QVBoxLayout(problems)
        filters = QHBoxLayout()
        self.severity = QComboBox()
        self.severity.addItems(["全部", "error", "warning", "info"])
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("筛选消息、文件或来源"))
        self.severity.currentTextChanged.connect(self.refresh_problems)
        self.search.textChanged.connect(self.refresh_problems)
        filters.addWidget(self.severity)
        filters.addWidget(self.search, 1)
        clear = QPushButton(tr("清除诊断"))
        clear.clicked.connect(self.clear_problems)
        filters.addWidget(clear)
        layout.addLayout(filters)
        self.problem_tree = QTreeWidget()
        self.problem_tree.setHeaderLabels([tr("级别"), tr("消息"), tr("文件 : 行 : 列"), tr("来源")])
        self.problem_tree.header().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.problem_tree.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.problem_tree.setColumnWidth(2, 165)
        self.problem_tree.header().setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        self.problem_tree.itemDoubleClicked.connect(self._navigate_problem)
        layout.addWidget(self.problem_tree)
        self.tabs.addTab(problems, "Problems (0)")
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.tabs)
        self.timer = QTimer(self)
        self.timer.setInterval(120)
        self.timer.timeout.connect(self.drain_events)
        self.timer.start()

    def append(self, text):
        self.log.append(text)

    def toPlainText(self):
        return self.log.toPlainText()

    def clear(self):
        self.log.clear()

    def set_workspace(self, path):
        if self._subscription:
            unsubscribe(self._subscription)
        self.workspace = path
        self._subscription = subscribe(path, self.enqueue)
        self.reload_tasks()

    def reload_tasks(self):
        selected = self.task_picker.currentData()
        self.task_picker.clear()
        try:
            tasks = load_tasks(self.workspace)
            for key, task in tasks.items():
                self.task_picker.addItem(task.label, key)
            index = self.task_picker.findData(selected)
            if index >= 0:
                self.task_picker.setCurrentIndex(index)
            if not tasks:
                self.task_picker.setPlaceholderText(tr("先配置 .worknode/tasks.json"))
        except (OSError, ValueError, TypeError) as exc:
            self.append(f"任务配置错误：{exc}")

    def edit_tasks(self):
        if not self.workspace:
            return
        path = Path(self.workspace, ".worknode", "tasks.json")
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            example = {"version": 1, "tasks": [{"id": "check", "label": "Python 语法检查（按项目修改）",
                       "argv": ["${python}", "-m", "compileall", "-q", "${workspaceFolder}"],
                       "cwd": "${workspaceFolder}", "dependsOn": [], "env": {}}]}
            atomic_write(str(path), (json.dumps(example, ensure_ascii=False, indent=2) + "\n").encode(), "missing")
        self.edit_requested.emit(str(path))

    def run_selected(self):
        key = self.task_picker.currentData()
        self.reload_tasks()
        key = key or self.task_picker.currentData()
        if not key:
            self.edit_tasks()
            return
        try:
            tasks = task_order(load_tasks(self.workspace), key)
            if self.executor is not None:
                tasks = self.executor.map_tasks(tasks)
            run = TaskRun(self.workspace, tasks, self.enqueue, self.executor)
            self.runs[run.id] = run
            self._add_run(run.id, tasks[-1].label)
            run.start()
        except (OSError, ValueError, TypeError) as exc:
            QMessageBox.warning(self, tr("无法运行任务"), str(exc))

    def _add_run(self, run_id, label):
        # Keep the current and active runs; bounded completed history.
        if len(self._items) >= 100:
            for old in list(self._items):
                if old in self._finished_runs:
                    item = self._items.pop(old)
                    self.task_tree.takeTopLevelItem(self.task_tree.indexOfTopLevelItem(item))
                    self._tails.pop(old, None)
                    self._logs.pop(old, None)
                    self.runs.pop(old, None)
                    self._finished_runs.discard(old)
                    for mapping in (self._task_items, self._task_tails, self._task_logs):
                        for key in list(mapping):
                            if key[0] == old:
                                mapping.pop(key, None)
                    for owner in list(self.diagnostics.owners):
                        if owner.startswith(old + ":"):
                            self.diagnostics.owners.pop(owner, None)
                    self._task_owners = {task: owner for task, owner in self._task_owners.items() if owner != old}
                    break
        item = QTreeWidgetItem([label, "排队中"])
        item.setData(0, Qt.ItemDataRole.UserRole, run_id)
        self.task_tree.addTopLevelItem(item)
        self._items[run_id] = item
        self.task_tree.setCurrentItem(item)

    def enqueue(self, event):
        with self._lock:
            if event["kind"] == "output":
                self._outputs[(event["run_id"], event.get("task_id", ""))] = event
            else:
                self._incoming.append(event)

    def drain_events(self):
        with self._lock:
            events = list(self._incoming) + list(self._outputs.values())
            self._incoming.clear()
            self._outputs.clear()
        changed = False
        for event in events:
            run_id, kind = event["run_id"], event["kind"]
            if run_id not in self._items:
                self._add_run(run_id, event.get("label", "围栏命令"))
            item = self._items[run_id]
            if kind in ("state", "finished"):
                state = event.get("state", "")
                label = {"queued": "排队中", "running": "运行中", "failed": "失败", "succeeded": "成功", "cancelled": "已取消"}.get(state, state)
                item.setText(1, label + (f" ({event['exit_code']})" if "exit_code" in event else ""))
                if kind == "finished":
                    self._finished_runs.add(run_id)
                    self._cancel_callbacks.pop(run_id, None)
                    self._shutdown_callbacks.pop(run_id, None)
            if kind == "task_started":
                item.setText(1, "运行中 · " + event.get("label", ""))
                self._logs[run_id] = event.get("log_path", "")
                task_id = event.get("task_id", run_id)
                key = (run_id, task_id)
                child = QTreeWidgetItem([event.get("label", task_id), "运行中"])
                child.setData(0, Qt.ItemDataRole.UserRole, key)
                item.addChild(child)
                item.setExpanded(True)
                self._task_items[key] = child
                self._task_logs[key] = event.get("log_path", "")
                if self._selected_id() == run_id:
                    self.task_tree.setCurrentItem(child)
                previous = self._task_owners.get(task_id)
                if previous and previous in self._finished_runs:
                    self.diagnostics.owners.pop(previous + ":" + task_id, None)
                self._task_owners[task_id] = run_id
                self.diagnostics.replace(run_id + ":" + task_id, [])
                if event.get("cancel"):
                    self._cancel_callbacks[run_id] = event["cancel"]
                if event.get("shutdown"):
                    self._shutdown_callbacks[run_id] = event["shutdown"]
                changed = True
            if kind == "output":
                self._tails[run_id] = event.get("tail", "")
                self._task_tails[(run_id, event.get("task_id", ""))] = event.get("tail", "")
            if kind == "problems":
                owner = run_id + ":" + event.get("task_id", run_id)
                problems = self.diagnostics.owners.get(owner, []) + event["problems"]
                self.diagnostics.replace(owner, problems[-10000:])
                changed = True
            if kind == "task_finished":
                self._logs[run_id] = event.get("log_path", "")
                key = (run_id, event.get("task_id", ""))
                self._task_logs[key] = event.get("log_path", "")
                if key in self._task_items:
                    code = event.get("exit_code", 1)
                    state = "已取消" if code == -1 else "成功" if code == 0 else "失败"
                    self._task_items[key].setText(1, f"{state} ({code})")
        if changed:
            self.refresh_problems()
        self._show_output()

    def _selected_id(self):
        key = self._selected_key()
        return key[0] if isinstance(key, tuple) else key

    def _selected_key(self):
        item = self.task_tree.currentItem()
        return item.data(0, Qt.ItemDataRole.UserRole) if item else ""

    def _show_output(self, *_):
        key = self._selected_key()
        text = strip_terminal_output(self._task_tails.get(key, self._tails.get(self._selected_id(), "")))
        if self.output.toPlainText() != text:
            scroll = self.output.verticalScrollBar()
            follow = scroll.value() >= scroll.maximum() - 2
            position = scroll.value()
            self.output.setPlainText(text)
            scroll.setValue(scroll.maximum() if follow else position)

    def stop_selected(self):
        run = self.runs.get(self._selected_id())
        if run and not run.done.is_set():
            threading.Thread(target=run.cancel, daemon=True).start()
        elif self._selected_id() in self._cancel_callbacks:
            threading.Thread(target=self._cancel_callbacks[self._selected_id()], daemon=True).start()

    def open_log(self):
        path = self._task_logs.get(self._selected_key(), self._logs.get(self._selected_id()))
        if path and os.path.isfile(path):
            if os.path.getsize(path) > 2 * 1024 * 1024:
                from PyQt6.QtGui import QDesktopServices
                from PyQt6.QtCore import QUrl
                QDesktopServices.openUrl(QUrl.fromLocalFile(path))
            else:
                self.edit_requested.emit(path)

    def clear_problems(self):
        self.diagnostics.owners.clear()
        self.refresh_problems()

    def document_changed(self, uri, version):
        self.diagnostics.change_document(uri, version)
        self.refresh_problems()

    def publish_diagnostics(self, owner, problems):
        self.diagnostics.replace(owner, problems)
        self.refresh_problems()

    def refresh_problems(self, *_):
        self.problem_tree.clear()
        problems = self.diagnostics.all()
        query, severity = self.search.text().casefold(), self.severity.currentText()
        for problem in problems:
            if severity != "全部" and problem.severity != severity:
                continue
            if query not in f"{problem.uri} {problem.message} {problem.source}".casefold():
                continue
            short_path = "/".join(unquote(urlsplit(problem.uri).path).replace("\\", "/").split("/")[-2:])
            item = QTreeWidgetItem([problem.severity, problem.message,
                                   f"{short_path}:{problem.line}:{problem.column}", problem.source])
            item.setToolTip(1, problem.message)
            item.setToolTip(2, problem.uri)
            item.setData(0, Qt.ItemDataRole.UserRole, problem)
            self.problem_tree.addTopLevelItem(item)
        self.tabs.setTabText(2, f"Problems ({len(problems)})")

    def _navigate_problem(self, item, _column):
        problem = item.data(0, Qt.ItemDataRole.UserRole)
        self.location_requested.emit(problem.uri, problem.line, problem.column)

    def shutdown(self):
        self.timer.stop()
        if self._subscription:
            unsubscribe(self._subscription)
            self._subscription = None
        for run in self.runs.values():
            if not run.done.is_set():
                threading.Thread(target=run.cancel, daemon=True).start()
        for callback in self._shutdown_callbacks.values():
            threading.Thread(target=callback, daemon=True).start()
        self._cancel_callbacks.clear()
        self._shutdown_callbacks.clear()
        if self.executor is not None:
            threading.Thread(target=self.executor.close, daemon=True).start()
