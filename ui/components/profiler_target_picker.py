"""Application and process selection with finite, device-bound background requests."""
from ui.i18n import tr
from contextlib import nullcontext
import threading
import uuid

from PyQt6.QtCore import QObject, Qt, QSignalBlocker, QStringListModel, pyqtSignal
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
                            QComboBox, QCompleter, QSpinBox, QSizePolicy)

from core.profiling.targets import PACKAGE, list_targets, launch_application, process_matches


class _Events(QObject):
    completed = pyqtSignal(str, str, object, str)


class ProfilerTargetPicker(QWidget):
    selection_changed = pyqtSignal(str, int)

    def __init__(self, devices, parent=None, *, submit=None):
        super().__init__(parent)
        self.devices, self.device = devices, None
        self._submit = submit or self._background
        self._closed, self._request, self._targets = False, None, {}
        self._process_hint = ''
        self._events = _Events(self)
        self._events.completed.connect(self._completed)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(QLabel(tr('应用')))
        self.application = QComboBox()
        self.application.setEditable(True)
        self.application.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.application.setMinimumContentsLength(12)
        self.application.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.application.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.application.lineEdit().setPlaceholderText(tr('选择应用或手动输入包名'))
        # 输入即过滤应用清单（包含匹配、大小写不敏感）；NoInsert 不变，手动输入包名语义不受影响
        self._app_model = QStringListModel([])
        self._app_completer = QCompleter(self._app_model, self)
        self._app_completer.setCompletionMode(QCompleter.CompletionMode.PopupCompletion)
        self._app_completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self._app_completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.application.setCompleter(self._app_completer)
        self.application.currentTextChanged.connect(self._application_changed)
        layout.addWidget(self.application)
        row = QHBoxLayout()
        self.refresh_button = QPushButton(tr('刷新应用 / 进程'))
        self.refresh_button.clicked.connect(self.refresh)
        self.launch_button = QPushButton(tr('启动应用'))
        self.launch_button.clicked.connect(self.launch)
        row.addWidget(self.refresh_button)
        row.addWidget(self.launch_button)
        layout.addLayout(row)
        layout.addWidget(QLabel(tr('运行进程 / PID')))
        row = QHBoxLayout()
        self.process_picker = QComboBox()
        self.process_picker.setMinimumContentsLength(8)
        self.process_picker.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.process_picker.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.process_picker.activated.connect(self._process_selected)
        row.addWidget(self.process_picker, 2)
        self.pid = QSpinBox()
        self.pid.setRange(0, 2**31 - 1)
        self.pid.setSpecialValueText('自动 PID')
        self.pid.setPrefix('PID ')
        self.pid.valueChanged.connect(self._pid_changed)
        row.addWidget(self.pid)
        layout.addLayout(row)
        self.status = QLabel(tr('选择在线设备后读取应用和进程；也可手动填写包名与 PID。'))
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self._filter_processes()
        self._update_buttons()

    @staticmethod
    def _background(fn):
        threading.Thread(target=fn, daemon=True, name='profiler-targets').start()

    def _update_buttons(self):
        online = bool(self.device and self.device.state == 'device' and not self._closed)
        self.refresh_button.setEnabled(online and self._request is None)
        self.launch_button.setEnabled(online and self._request is None and bool(PACKAGE.fullmatch(self.application.currentText().strip())))

    def _invalidate(self):
        request, self._request = self._request, None
        if request:
            request['cancel'].set()
            cancel_owner = getattr(self.devices, 'cancel_owner', None)
            if callable(cancel_owner):
                cancel_owner(request['owner'])

    def set_device(self, device):
        if self._closed:
            return
        if device == self.device:
            return
        self._invalidate()
        self.device, self._targets = device, {}
        with QSignalBlocker(self.application):
            self.application.clear()
            self.application.setCurrentText('')
        self._app_model.setStringList([])
        self.pid.setValue(0)
        self._filter_processes()
        self._update_buttons()
        if device and device.state == 'device':
            self.refresh()
        else:
            self.status.setText(tr('设备未在线，可手动填写包名与 PID。'))

    def refresh(self):
        self._start('refresh', lambda device: list_targets(self.devices, device))

    def launch(self):
        application = self.application.currentText().strip()
        if not PACKAGE.fullmatch(application):
            self.status.setText(tr('请选择或输入有效的应用包名。'))
            return
        self._start('launch', lambda device: launch_application(self.devices, device, application))

    def _start(self, kind, function):
        if self._closed or self._request or not self.device or self.device.state != 'device':
            return
        device, token, cancelled = self.device, uuid.uuid4().hex, threading.Event()
        owner = 'profiler-targets:' + token
        self._request = dict(token=token, owner=owner, cancel=cancelled, device=device.key)
        self.status.setText(tr('正在读取应用和运行进程…') if kind == 'refresh' else tr('正在启动所选应用…'))
        self._update_buttons()

        def work():
            value, error = None, ''
            try:
                operation = getattr(self.devices, 'operation', None)
                with operation(owner) if callable(operation) else nullcontext():
                    if cancelled.is_set():
                        return
                    value = function(device)
            except Exception as exc:
                error = str(exc)
            if not cancelled.is_set() and not self._closed:
                try:
                    self._events.completed.emit(token, kind, value, error)
                except RuntimeError:
                    pass
        try:
            self._submit(work)
        except Exception as exc:
            self._completed(token, kind, None, str(exc))

    def _completed(self, token, kind, value, error):
        if self._closed or not self._request or self._request['token'] != token or not self.device or self._request['device'] != self.device.key:
            return
        self._request = None
        if error:
            self.status.setText('读取/启动失败，可手动填写包名与 PID：' + error[:1000])
        elif kind == 'launch':
            self.refresh()
            return
        else:
            self._targets = value or {}
            application = self.application.currentText()
            apps = self._targets.get('applications', [])
            with QSignalBlocker(self.application):
                self.application.clear()
                for app in apps:
                    name = app['application']
                    self.application.addItem(name, app)
                    tip = ('可调试应用' if app.get('debuggable') else '未确认可调试权限') + f' · {len(app.get("processes", []))} 个运行进程'
                    self.application.setItemData(self.application.count() - 1, tip, Qt.ItemDataRole.ToolTipRole)
                self._app_model.setStringList([app['application'] for app in apps])
                self.application.setCurrentText(application)
            self._filter_processes()
            warnings = self._targets.get('warnings', [])
            self._show_status(f'{len(apps)} 个应用，{len(self._targets.get("processes", []))} 个进程。' + '；'.join(warnings)[:800])
        self._update_buttons()

    def _application_changed(self, _text):
        self.pid.setValue(0)
        self._filter_processes()
        self._update_buttons()
        self._show_status()
        self.selection_changed.emit(self.application.currentText().strip(), self.pid.value())

    def _show_status(self, base=''):
        """组合基础统计行与当前进程识别提示；两者皆空时保留现有状态文本。"""
        hint = self._process_hint
        if base and hint:
            self.status.setText(base + '；' + hint)
        elif base or hint:
            self.status.setText(base or hint)

    def _filter_processes(self):
        application = self.application.currentText().strip()
        with QSignalBlocker(self.process_picker):
            self.process_picker.clear()
            self.process_picker.addItem(tr('自动识别 PID / 手动填写'), None)
            for process in self._targets.get('processes', []):
                # comm 截断容错：设备 ps 的 NAME 列最长 15 字符，长包名只剩前缀
                if not process_matches(application, process['name']):
                    continue
                self.process_picker.addItem(f'{process["pid"]} · {process["name"]}', process)
        matched = [self.process_picker.itemData(i) for i in range(1, self.process_picker.count())]
        self._process_hint = ''
        if application:
            if len(matched) == 1:
                self._process_hint = f'已自动识别唯一运行进程 PID {matched[0]["pid"]}（{matched[0]["name"]}）。'
            elif matched:
                self._process_hint = f'该应用有 {len(matched)} 个运行进程，请在「运行进程」下拉框选择要采集的进程。'
            else:
                self._process_hint = '该应用当前没有运行进程，可点「启动应用」后刷新，或手动填写 PID。'
        if len(matched) == 1 and self.pid.value() == 0:
            self.pid.setValue(matched[0]['pid'])
        self._pid_changed(self.pid.value())

    def _process_selected(self, index):
        process = self.process_picker.itemData(index)
        if process and not self.application.currentText().strip():
            name = process['name'].split(':', 1)[0]
            if PACKAGE.fullmatch(name):
                self.application.setCurrentText(name)
        self.pid.setValue(process['pid'] if process else 0)

    def _pid_changed(self, pid):
        with QSignalBlocker(self.process_picker):
            index = next((i for i in range(1, self.process_picker.count())
                          if self.process_picker.itemData(i)['pid'] == pid), 0)
            self.process_picker.setCurrentIndex(index)
        self.selection_changed.emit(self.application.currentText().strip(), pid)

    def shutdown(self):
        self._closed = True
        self._invalidate()
        self._update_buttons()
