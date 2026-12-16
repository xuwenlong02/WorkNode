"""Review and edit a bounded handoff before selecting a new session."""
from ui.i18n import tr
from ui.widgets.qt import QDialog, QVBoxLayout, QLabel, QPlainTextEdit, QPushButton, QDialogButtonBox
from core.ai_module.constants import estimate_tokens
from core.ai_module.session_handoff import generate_handoff_summary
from utils.async_worker import run_cpu
from PyQt6.QtCore import pyqtSignal
import threading


class SessionHandoffDialog(QDialog):
    progress_received = pyqtSignal(str)

    def __init__(self, project, sid, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('压缩交接并新建会话'))
        self.resize(840, 660)
        layout = QVBoxLayout(self)
        label = QLabel(tr('正在使用项目模型生成结构化交接摘要（产生摘要调用费用；长历史会分段处理）。原始消息和日志留在本地供检索。请核对摘要。\n'
                       '确认后下次发送开启新会话，仅携带交接内容；原会话完整保留。上限约 5,000 token，超限请编辑，不自动截尾。'))
        label.setWordWrap(True)
        layout.addWidget(label)
        self.editor = QPlainTextEdit()
        self.editor.setPlaceholderText(tr('正在归档历史并生成摘要，请稍候…'))
        self.editor.setEnabled(False)
        layout.addWidget(self.editor)
        self.count = QLabel('')
        layout.addWidget(self.count)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.confirm = QPushButton(tr('确认交接，下次开启新会话'))
        buttons.addButton(self.confirm, QDialogButtonBox.ButtonRole.AcceptRole)
        self.confirm.setEnabled(False)
        buttons.accepted.connect(self._confirm_handoff)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.editor.textChanged.connect(self._update_count)
        self._cancel_generation = threading.Event()
        self.progress_received.connect(self.count.setText)
        self.finished.connect(lambda _: self._cancel_generation.set())
        self.worker = run_cpu(generate_handoff_summary, self._ready, self._failed,
                              args=(project, sid, self.progress_received.emit, self._cancel_generation.is_set))

    def _ready(self, text):
        if self._cancel_generation.is_set():
            return
        self.editor.setEnabled(True)
        self.editor.setPlainText(text)

    def _failed(self, error):
        if not self._cancel_generation.is_set():
            self.count.setText('摘要生成失败：' + str(error))

    def _validation_error(self):
        text = self.content()
        if not text:
            return '交接内容不能为空，请填写后再确认。'
        if estimate_tokens(text) > 5000:
            return '交接内容超过 5,000 token，请精简后再确认。'
        if '[请' in text:
            return '还有待核对的占位内容：请填写或删除所有「[请…]」后再确认。'
        return ''

    def _confirm_handoff(self):
        error = self._validation_error()
        if error:
            self.count.setText(error)
            self.count.setStyleSheet('color: #c62828; font-weight: bold;')
            self.editor.setFocus()
            if '[请' in self.content():
                from PyQt6.QtGui import QTextCursor
                cursor = self.editor.textCursor()
                cursor.movePosition(QTextCursor.MoveOperation.Start)
                self.editor.setTextCursor(cursor)
                self.editor.find('[请')
            return
        self.accept()

    def _update_count(self):
        text = self.editor.toPlainText().strip()
        tokens = estimate_tokens(text)
        pending = '[请' in text
        self.count.setText(f'交接内容约 {tokens:,} / 5,000 token' + ('；请填写或删除待核对占位内容' if pending else ''))
        self.count.setStyleSheet('')
        self.confirm.setEnabled(self.editor.isEnabled())
        self.confirm.setToolTip(self._validation_error() or '保存交接内容，下次发送使用新会话')

    def content(self):
        return self.editor.toPlainText().strip()
