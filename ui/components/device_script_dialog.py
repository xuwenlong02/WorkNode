"""Reviewable AI drafts and explicit, cancellable multi-device execution."""
from ui.i18n import tr
import json
from pathlib import Path
import threading

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.qt import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QPlainTextEdit, QTabWidget, QTreeWidget, QTreeWidgetItem, QFileDialog, QHeaderView)

from core.devices.action_script import parse_script, run_script, SYSTEM_PROMPT, MAX_BYTES
from .ai_draft_dialog import AIDraftDialog


EXAMPLE = dict(version=1, name='滑动与双指捏合示例', steps=[
    dict(action='swipe', title='向上滑动', **{'from': [.5, .75], 'to': [.5, .3]}, duration_ms=600),
    dict(action='wait', title='等待页面稳定', ms=800),
    dict(action='pinch', title='双指捏合缩小', center=[.5, .5], start=.6, end=.2, duration_ms=700),
    dict(action='pinch', title='双指张开放大', center=[.5, .5], start=.2, end=.6, duration_ms=700)])

ACTION_LABELS = dict(tap='点按', text='输入文本', swipe='滑动', pinch='双指手势',
                     key='按键', wait='等待', wait_for='等待控件')


def step_parameters(step):
    def point(value):
        return ', '.join(f'{n*100:g}%' for n in value)
    kind = step['action']
    target = step.get('target', {})
    location = ' / '.join(target.values()) if target else ('位置 ' + point(step['point']) if 'point' in step else '')
    if kind == 'swipe':
        return point(step['from']) + ' → ' + point(step['to']) + f' · {step.get("duration_ms", 600):g} 毫秒'
    if kind == 'pinch':
        return (f'两指间距 {step["start"]*100:g}% → {step["end"]*100:g}% · 中心 ' +
                point(step['center']) + f' · {step.get("duration_ms", 600):g} 毫秒')
    if kind == 'wait':
        return f'{step["ms"]:g} 毫秒'
    if kind == 'key':
        return step['key']
    if kind == 'text':
        return location + ' · ' + step['text'][:120]
    return location


class DeviceScriptDialog(QDialog):
    progress = pyqtSignal(str)
    busy_changed = pyqtSignal(bool)

    def __init__(self, project, sessions, parent=None):
        super().__init__(parent)
        self.project, self.sessions = str(project), dict(sessions)
        self.cancel = threading.Event()
        self.job = None
        self.draft = None
        self._closing = False
        self.setWindowTitle(tr('多设备操作脚本'))
        self.resize(900, 740)
        layout = QVBoxLayout(self)
        note = QLabel('执行设备：' + '、'.join((s.device.name or s.device.serial) + ' · ' + s.device.platform
                                             for s in self.sessions.values()))
        note.setTextFormat(Qt.TextFormat.PlainText)
        note.setWordWrap(True)
        layout.addWidget(note)
        self.requirements = QPlainTextEdit()
        self.requirements.setPlaceholderText(tr('描述操作过程，例如：点击“图库”，打开第一张图片，双指张开放大，再捏合缩小，最后返回。'))
        self.requirements.setMaximumHeight(100)
        layout.addWidget(self.requirements)
        row = QHBoxLayout()
        self.generate = QPushButton(tr('AI 生成脚本…'))
        self.generate.clicked.connect(self.generate_script)
        self.load = QPushButton(tr('打开脚本…'))
        self.load.clicked.connect(self.load_script)
        self.save = QPushButton(tr('保存脚本…'))
        self.save.clicked.connect(self.save_script)
        self.example = QPushButton(tr('载入示例'))
        self.example.clicked.connect(lambda: self.set_script(EXAMPLE))
        for button in (self.generate, self.load, self.save, self.example):
            row.addWidget(button)
        row.addStretch()
        layout.addLayout(row)
        self.tabs = QTabWidget()
        self.steps = QTreeWidget()
        self.steps.setHeaderLabels([tr('步骤'), tr('操作'), tr('参数')])
        self.steps.setRootIsDecorated(False)
        self.steps.header().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.steps.setColumnWidth(0, 230)
        self.steps.setColumnWidth(1, 100)
        self.tabs.addTab(self.steps, tr('步骤预览'))
        self.source = QPlainTextEdit()
        self.source.setPlaceholderText(tr('AI 生成、打开 JSON 脚本，或载入示例后修改。'))
        self.source.textChanged.connect(self.preview)
        self.tabs.addTab(self.source, tr('编辑 JSON'))
        layout.addWidget(self.tabs, 1)
        self.status = QLabel(tr('先生成并检查步骤，再点击执行。同一步同时执行，全部完成后进入下一步；任一设备失败即停止。'))
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(600)
        self.log.setMaximumHeight(120)
        layout.addWidget(self.log)
        row = QHBoxLayout()
        row.addStretch()
        self.close_button = QPushButton(tr('关闭'))
        self.close_button.clicked.connect(self.reject)
        self.stop = QPushButton(tr('停止执行'))
        self.stop.setEnabled(False)
        self.stop.clicked.connect(self.stop_script)
        self.execute = QPushButton(f'在 {len(sessions)} 台设备上执行')
        self.execute.setEnabled(False)
        self.execute.clicked.connect(self.execute_script)
        for button in (self.close_button, self.stop, self.execute):
            row.addWidget(button)
        layout.addLayout(row)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.progress.connect(self.log.appendPlainText, Qt.ConnectionType.QueuedConnection)

    def set_script(self, script):
        self.source.setPlainText(json.dumps(script, ensure_ascii=False, indent=2))
        self.tabs.setCurrentIndex(0)

    def preview(self):
        self.steps.clear()
        try:
            script = parse_script(self.source.toPlainText())
            for index, step in enumerate(script['steps'], 1):
                params = {key: value for key, value in step.items() if key not in ('title', 'action')}
                item = QTreeWidgetItem([f'{index}. {step.get("title", "")}',
                    ACTION_LABELS[step['action']], step_parameters(step)])
                item.setToolTip(2, json.dumps(params, ensure_ascii=False, indent=2))
                self.steps.addTopLevelItem(item)
            self.execute.setEnabled(self.job is None)
            self.status.setText(f'{script["name"]} · {len(script["steps"])} 步 · 比例坐标范围 0～1；双指间距相对于画面短边。')
        except ValueError as exc:
            self.execute.setEnabled(False)
            self.status.setText(str(exc) if self.source.toPlainText() else tr('先生成、打开脚本，或载入示例。'))

    def generate_script(self):
        requirements = self.requirements.toPlainText().strip()
        if not requirements:
            self.status.setText(tr('请先输入操作过程。'))
            return
        if len(requirements) > 12000:
            self.status.setText(tr('操作过程不能超过 12000 字符，请分批生成。'))
            return
        try:
            from core.ai_module.ai_config import load_config
            config = load_config(self.project)
            context = [dict(platform=s.device.platform) for s in self.sessions.values()]
            self.draft = AIDraftDialog(self.project, config, self, title='AI 生成操作脚本',
                hint='按操作过程生成可编辑脚本。这里只生成草稿，关闭后点击“执行”才会操作设备。',
                system_prompt=SYSTEM_PROMPT,
                build_prompt=lambda text: '操作过程：\n' + text[:12000] + '\n目标平台：' + json.dumps(context),
                parse_output=parse_script)
            self.draft.requirements.setPlainText(requirements)
            if self.draft.exec() == QDialog.DialogCode.Accepted and not self._closing:
                self.set_script(self.draft.generated)
        except Exception as exc:
            self.status.setText('生成失败：' + str(exc))
        finally:
            if self.draft:
                self.draft.deleteLater()
                self.draft = None

    def load_script(self):
        path, _ = QFileDialog.getOpenFileName(self, tr('打开操作脚本'), self.project, 'JSON 脚本 (*.json)')
        if path:
            try:
                if Path(path).stat().st_size > MAX_BYTES:
                    raise ValueError('脚本不能超过 128 KiB')
                self.set_script(parse_script(Path(path).read_text(encoding='utf-8-sig')))
            except (OSError, ValueError) as exc:
                self.status.setText(str(exc))

    def save_script(self):
        try:
            script = parse_script(self.source.toPlainText())
            path, _ = QFileDialog.getSaveFileName(self, tr('保存操作脚本'),
                str(Path(self.project) / 'device-script.json'), 'JSON 脚本 (*.json)')
            if path:
                Path(path).write_text(json.dumps(script, ensure_ascii=False, indent=2), encoding='utf-8')
                self.status.setText('脚本已保存：' + path)
        except (OSError, ValueError) as exc:
            self.status.setText(str(exc))

    def execute_script(self):
        if self.job is not None:
            return
        try:
            script = parse_script(self.source.toPlainText())
        except ValueError as exc:
            self.status.setText(str(exc))
            return
        from utils.async_worker import run_cpu
        self.cancel = threading.Event()
        self.log.clear()
        self.status.setText(tr('正在执行；各设备收到操作的时间可能受连接延迟影响。'))
        self._busy(True)
        self.job = run_cpu(lambda: run_script(script, self.sessions, self.cancel, self.progress.emit),
                           self._finished, lambda error: self._finished('执行停止：' + error))

    def _busy(self, busy):
        for widget in (self.source, self.requirements, self.generate, self.load, self.save, self.example, self.execute):
            widget.setEnabled(not busy)
        self.stop.setEnabled(busy)
        self.busy_changed.emit(busy)

    def _finished(self, message):
        self.job = None
        self._busy(False)
        self.status.setText(message)
        self.log.appendPlainText(message)
        if self._closing:
            super().reject()

    def stop_script(self):
        self.cancel.set()
        self.stop.setEnabled(False)
        if self.job is not None:
            self.status.setText(tr('正在停止，等待已发出的设备操作返回…'))

    def shutdown(self):
        self._closing = True
        self.stop_script()
        if self.draft:
            self.draft.reject()
        if self.job is None:
            self.reject()
        return self.job is None

    def reject(self):
        if self.job is not None:
            self._closing = True
            self.stop_script()
            return
        super().reject()

    def closeEvent(self, event):
        if self.job is not None:
            self.reject()
            event.ignore()
        else:
            super().closeEvent(event)
