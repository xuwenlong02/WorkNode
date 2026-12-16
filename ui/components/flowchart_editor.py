"""Offline FlowGram surface and a shared, transactional fence editor.

The browser holds a draft only. Python validates and writes the source through the
host's existing callback; opening, previewing or cancelling never starts a run.
"""
from ui.i18n import tr
import json
from pathlib import Path

from PyQt6.QtCore import QEvent, QObject, Qt, QTimer, QUrl, pyqtSignal, pyqtSlot
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtWebEngineCore import QWebEnginePage, QWebEngineSettings
from PyQt6.QtWebEngineWidgets import QWebEngineView
from ui.widgets.buttons import set_primary
from ui.widgets.qt import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QLabel, QPlainTextEdit, QTabWidget,
    QVBoxLayout, QWidget,
)

from core.md_plugins.flowchart_edit import canvas_document, new_flowchart_source, update_canvas_source, validate_source
from core.md_plugins.params import format_fence_info

_ASSET = Path(__file__).resolve().parents[1] / 'flowchart_assets' / 'index.html'
_DEFAULT_SOURCE = new_flowchart_source()


class _Bridge(QObject):
    connected = pyqtSignal()
    changed = pyqtSignal(dict)
    error = pyqtSignal(str)
    edit_spec = pyqtSignal(str)

    @pyqtSlot(str)
    def editSpec(self, name):
        self.edit_spec.emit(name)

    @pyqtSlot()
    def ready(self):
        self.connected.emit()

    @pyqtSlot(str)
    def onChanged(self, value):
        try:
            if len(value) > 2_000_000:
                raise ValueError('流程草稿过大')
            document = json.loads(value)
            if not isinstance(document, dict):
                raise ValueError('无效的流程草稿')
            self.changed.emit(document)
        except (ValueError, TypeError) as exc:
            self.error.emit(str(exc))

    @pyqtSlot(str)
    def onError(self, message):
        self.error.emit('画布错误：' + message)


class _CanvasPage(QWebEnginePage):
    def acceptNavigationRequest(self, url, kind, is_main_frame):
        return not is_main_frame or url == QUrl.fromLocalFile(str(_ASSET)) or url.toString() == 'about:blank'


class FlowchartCanvas(QWidget):
    changed = pyqtSignal(dict)
    error = pyqtSignal(str)
    edit_spec = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._connected, self._document, self._readonly = False, None, False
        self.editor_context = 'workflow'
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.web = QWebEngineView(self)
        self.web.setPage(_CanvasPage(self.web))
        self.web.settings().setAttribute(QWebEngineSettings.WebAttribute.LocalContentCanAccessRemoteUrls, False)
        self.channel = QWebChannel(self.web.page())
        self.bridge = _Bridge(self)
        self.channel.registerObject('flowchartBridge', self.bridge)
        self.web.page().setWebChannel(self.channel)
        self.bridge.connected.connect(self._ready)
        self.bridge.changed.connect(self.changed)
        self.bridge.error.connect(self.error)
        self.bridge.edit_spec.connect(self.edit_spec)
        self.web.loadFinished.connect(lambda ok: self.error.emit('流程画布加载失败，请重新打开窗口') if not ok else None)
        layout.addWidget(self.web)
        self.web.setUrl(QUrl.fromLocalFile(str(_ASSET)))

    def _ready(self):
        self._connected = True
        self._push()

    def set_source(self, raw, readonly=False):
        from .flowchart_view_state import FlowchartViewState
        self.set_document(FlowchartViewState().restore(canvas_document(raw)), readonly)

    def set_document(self, document, readonly=False):
        self._document, self._readonly = document, readonly
        self._push()

    def _palette(self):
        from ui.widgets.theme import THEMES, current_theme_name
        theme = THEMES[current_theme_name(QApplication.instance())]
        return dict(background=theme.window_bg, panel=theme.panel_bg, text=theme.text,
                    muted=theme.text_muted, border=theme.border, accent=theme.accent,
                    soft=theme.banner_bg)

    def _push(self):
        if self._connected and self._document is not None:
            args = json.dumps([self._document, self._readonly, self._palette(), self.editor_context], ensure_ascii=True)
            self.web.page().runJavaScript('window.worknodeFlowchart.load(...' + args + ')')
            QTimer.singleShot(200, self._fit)

    def _fit(self):
        if self._connected:
            self.web.page().runJavaScript('window.worknodeFlowchart.fit()')

    def update_runtime(self, document):
        self._document = document
        if self._connected:
            self.web.page().runJavaScript('window.worknodeFlowchart.runtime(' + json.dumps(document, ensure_ascii=True) + ')')

    def request_snapshot(self, callback):
        if not self._connected:
            self.error.emit('画布正在加载，请稍后保存')
            callback(None)
            return
        self.web.page().runJavaScript('window.worknodeFlowchart.snapshot()', callback)

    def shutdown(self):
        self._connected = False
        self._document = None
        self.web.stop()
        self.web.page().setWebChannel(None)
        self.web.setUrl(QUrl('about:blank'))

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.PaletteChange and getattr(self, '_connected', False):
            self.web.page().runJavaScript('window.worknodeFlowchart.theme(' + json.dumps(self._palette()) + ')')


class _FlowchartAdapter:
    DEFAULT_SOURCE = _DEFAULT_SOURCE
    canvas_source = staticmethod(lambda raw: raw)
    update_source = staticmethod(update_canvas_source)
    validate_source = staticmethod(validate_source)


class VisualPluginEditorDialog(QDialog):
    """Shared canvas/source transaction; adapters own the stored fence format."""
    def __init__(self, parent=None, *, adapter, raw='', save_callback=None, canvas_factory=None,
                 readonly=False, running=False, with_reference=False, noun='流程', initial_source=''):
        super().__init__(parent)
        readonly = readonly or running
        self._adapter = adapter
        self.setWindowTitle(tr('查看{kind}' if readonly else ('编辑{kind}' if raw else '创建{kind}')).format(kind=tr(noun)))
        self.resize(1120, 780)
        self.setMinimumSize(800, 580)
        self._base = raw or initial_source or adapter.DEFAULT_SOURCE
        self._candidate = self._base
        self._result, self._save_callback, self._readonly = ('', ''), save_callback, readonly
        self._last_snapshot = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        self.tabs = QTabWidget()
        self.canvas = (canvas_factory or FlowchartCanvas)(self)
        self.canvas.editor_context = getattr(adapter, 'EDITOR_CONTEXT', 'workflow')
        self.tabs.addTab(self.canvas, tr('流程画布'))
        self.source = QPlainTextEdit(self._base)
        self.source.setReadOnly(readonly)
        self.tabs.addTab(self.source, tr('围栏源码'))
        layout.addWidget(self.tabs, 1)
        self.message = QLabel(tr('拖动节点调整位置；拖动端口连线，或在右侧添加、删除依赖。'))
        self.message.setWordWrap(True)
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.message)
        self.reference = QCheckBox(tr('同时在当前步骤引用，显示流程图与运行入口'))
        self.reference.setChecked(with_reference and not raw)
        self.reference.setVisible(with_reference and not raw and not readonly)
        layout.addWidget(self.reference)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close if readonly else
                                   QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        if not readonly:
            save = set_primary(buttons.button(QDialogButtonBox.StandardButton.Save))
            save.setText(tr('保存{kind}' if raw or save_callback else '插入{kind}').format(kind=tr(noun)))
            buttons.button(QDialogButtonBox.StandardButton.Cancel).setText(tr('取消'))
        layout.addWidget(buttons)
        self.canvas.changed.connect(self._changed)
        self.canvas.error.connect(self._error)
        self.tabs.currentChanged.connect(self._tab_changed)
        self._set_canvas_source(self._base)
        if getattr(adapter, 'FEEDBACK', False):
            self.message.setText(tr('实线是常规顺序，虚线是返工路径，不参与依赖排序。可在画布或围栏源码中调整。'))
        if running:
            self.message.setText(tr('{kind}正在执行，结构保持只读；停止当前运行后可重新打开编辑。').format(kind=tr(noun)))
        self.finished.connect(lambda: self.canvas.shutdown() if hasattr(self.canvas, 'shutdown') else None)

    def _error(self, message):
        self.message.setText(message + '；草稿仍保留，可修改后重试。')

    def _changed(self, payload):
        if self._readonly:
            return
        try:
            self._last_snapshot = payload
            self._candidate = self._update_source(self._base, payload)
            self.message.setText(tr('流程校验通过 · 移动节点只改变布局，连线决定依赖顺序。'))
            return True
        except (ValueError, TypeError, KeyError) as exc:
            self._error(str(exc))
            return False

    def _tab_changed(self, index):
        if self._readonly:
            return
        if index == 1:
            self.source.setReadOnly(True)
            def show(payload):
                if payload is None or not self._changed(payload):
                    self.tabs.blockSignals(True)
                    self.tabs.setCurrentIndex(0)
                    self.tabs.blockSignals(False)
                    self.source.setReadOnly(False)
                    return
                self.source.setPlainText(self._candidate)
                self._source_shown = self._candidate
                self.source.setReadOnly(False)
            self.canvas.request_snapshot(show)
        else:
            try:
                raw = self.source.toPlainText()
                if raw == getattr(self, '_source_shown', None):
                    return
                self._load_source(raw)
            except ValueError as exc:
                self._error(str(exc))
                self.tabs.blockSignals(True)
                self.tabs.setCurrentIndex(1)
                self.tabs.blockSignals(False)

    def _update_source(self, raw, payload):
        return self._adapter.update_source(raw, payload)

    def _set_canvas_source(self, raw):
        graph = self._adapter.canvas_source(raw)
        if getattr(self._adapter, 'FEEDBACK', False):
            from .flowchart_view_state import FlowchartViewState
            self.canvas.set_document(FlowchartViewState().restore(canvas_document(graph, feedback=True)), self._readonly)
        else:
            self.canvas.set_source(graph, self._readonly)

    def _load_source(self, raw):
        graph = self._adapter.canvas_source(raw)
        canvas_document(graph, feedback=getattr(self._adapter, 'FEEDBACK', False))
        self._base = self._candidate = raw
        self._last_snapshot = None
        self._set_canvas_source(raw)

    def _commit(self, raw):
        try:
            self._adapter.validate_source(raw)
            if self._save_callback:
                self._save_callback(raw)
            if raw and self._last_snapshot is not None and self.tabs.currentIndex() == 0:
                from .flowchart_view_state import FlowchartViewState
                FlowchartViewState().save(self._adapter.canvas_source(raw), self._last_snapshot,
                                          feedback=getattr(self._adapter, 'FEEDBACK', False))
            result = raw
            if self.reference.isChecked():
                info = format_fence_info('flowref', {'name': canvas_document(raw)['name']})
                result += '\n\n```' + info + '\n```'
            self._result = (result, '')
            self.accept()
        except (ValueError, OSError) as exc:
            self._error(str(exc))

    def save(self):
        if self._readonly:
            self.accept()
        elif self.tabs.currentIndex() == 1:
            self._commit(self.source.toPlainText())
        else:
            def save_snapshot(payload):
                if payload is None:
                    return
                try:
                    self._last_snapshot = payload
                    self._commit(self._update_source(self._base, payload))
                except (ValueError, TypeError, KeyError) as exc:
                    self._error(str(exc))
            self.canvas.request_snapshot(save_snapshot)

    def result_fence(self):
        return self._result


class _ProjectPolicyAdapter(_FlowchartAdapter):
    FEEDBACK = True
    EDITOR_CONTEXT = 'project-policy'

    @staticmethod
    def update_source(raw, payload):
        from core.project.workflow_policy import update_project_source
        return update_project_source(raw, payload)

    @staticmethod
    def validate_source(raw):
        from core.project.workflow_policy import policy_chart
        return policy_chart(raw) if raw else None


class FlowchartEditorDialog(VisualPluginEditorDialog):
    def saved_nodes(self):
        """Only visual edits have reliable node identities across renames."""
        if self.tabs.currentIndex() == 0 and self._last_snapshot:
            return self._last_snapshot['nodes']
        return []

    def __init__(self, parent=None, *, raw='', save_callback=None, canvas_factory=None, readonly=False,
                 with_reference=False, initial_source='', noun='流程', project_policy=False):
        from .plugin_dialogs import flowchart_is_running
        running = bool(raw) and not project_policy and flowchart_is_running(parent, canvas_document(raw)['name'])
        adapter = _ProjectPolicyAdapter if project_policy else _FlowchartAdapter
        super().__init__(parent, adapter=adapter, raw=raw, save_callback=save_callback,
                         canvas_factory=canvas_factory, readonly=readonly, running=running, with_reference=with_reference,
                         initial_source=initial_source, noun=noun)
