"""One nonmodal card per run for concise, item-by-item specification review."""
from ui.i18n import tr
import json
import math
import time

from PyQt6.QtCore import QObject, Qt, QTimer, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)


def specification_checkbox(parent=None):
    checkbox = QCheckBox(tr('先确认规格清单（SDD）'), parent)
    checkbox.setChecked(True)
    checkbox.setToolTip(tr('AI 先列出简短规格与验收标准，逐条确认后执行。闲置 5 分钟采用未处理条目的默认方案，保留修改和排除；取消勾选则直接执行。'))
    return checkbox


class SpecificationCard(QDialog):
    answered = pyqtSignal(str, str)

    def __init__(self, question_id, payload, parent=None):
        super().__init__(parent)
        self.question_id = question_id
        self.timeout = float(payload.get('timeout_seconds', 300))
        self.deadline = time.monotonic() + max(0, float(payload.get('deadline', time.time() + self.timeout)) - time.time())
        self.finished_review = False
        self.rows = []
        self.setWindowTitle(tr('确认本次执行规格'))
        self.setWindowModality(Qt.WindowModality.NonModal)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        self.resize(680, min(800, 350 + len(payload['items']) * 95))
        self.setMinimumSize(500, 460)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)
        title = QLabel(tr('先确认规格，再开始执行'))
        font = title.font()
        font.setPointSize(font.pointSize() + 3)
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        if payload.get('context'):
            context = QLabel(str(payload['context']))
            context.setTextFormat(Qt.TextFormat.PlainText)
            context.setWordWrap(True)
            layout.addWidget(context)
        note = QLabel(tr('逐条采用、排除或修改。闲置 5 分钟后，仅待确认条目采用默认；已修改和排除的条目保留。'))
        note.setWordWrap(True)
        layout.addWidget(note)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setFrameShape(QFrame.Shape.NoFrame)
        body = QWidget()
        items_layout = QVBoxLayout(body)
        items_layout.setContentsMargins(0, 0, 6, 0)
        items_layout.setSpacing(10)
        for item in payload['items']:
            frame = QFrame()
            frame.setFrameShape(QFrame.Shape.StyledPanel)
            row_layout = QVBoxLayout(frame)
            row_layout.setSpacing(6)
            top = QHBoxLayout()
            text = QLabel(item['id'] + '  ' + item['requirement'])
            text.setWordWrap(True)
            text.setTextFormat(Qt.TextFormat.PlainText)
            text.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            top.addWidget(text, 1)
            choice = ChoiceBox()
            for label, action in (('待确认', 'pending'), ('采用', 'accept'), ('排除', 'reject'), ('修改', 'replace')):
                choice.addItem(label, action)
            choice.setAccessibleName(item['id'] + ' 的决定')
            top.addWidget(choice, 0, Qt.AlignmentFlag.AlignTop)
            row_layout.addLayout(top)
            acceptance = QLabel('验收：' + item['acceptance'])
            acceptance.setTextFormat(Qt.TextFormat.PlainText)
            acceptance.setWordWrap(True)
            row_layout.addWidget(acceptance)
            if item.get('source'):
                source = QLabel('来源：'+str(item['source']))
                source.setTextFormat(Qt.TextFormat.PlainText)
                source.setWordWrap(True)
                source.setObjectName('mutedText')
                row_layout.addWidget(source)
            replacement = QPlainTextEdit()
            replacement.setPlaceholderText(tr('填写你的替代要求和验收方式（替换这一条）'))
            replacement.setMaximumHeight(68)
            replacement.setAccessibleName(item['id'] + ' 的替代规格')
            replacement.hide()
            row_layout.addWidget(replacement)
            self.rows.append((item, choice, replacement))
            choice.currentIndexChanged.connect(self._changed)
            replacement.textChanged.connect(self._changed)
            items_layout.addWidget(frame)
        items_layout.addStretch()
        area.setWidget(body)
        layout.addWidget(area, 1)
        self.requirements = QPlainTextEdit()
        self.requirements.setPlaceholderText(tr('补充要求或整体替代方案（选填）'))
        self.requirements.setMaximumHeight(80)
        self.requirements.textChanged.connect(self._changed)
        layout.addWidget(self.requirements)
        self.status = QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        buttons = QHBoxLayout()
        cancel = QPushButton(tr('取消任务'))
        cancel.setAutoDefault(False)
        cancel.clicked.connect(self.reject)
        buttons.addWidget(cancel)
        buttons.addStretch()
        self.defaults = QPushButton(tr('采用剩余默认'))
        self.defaults.setAutoDefault(False)
        self.defaults.clicked.connect(self._use_defaults)
        buttons.addWidget(self.defaults)
        self.execute = QPushButton(tr('按清单执行'))
        self.execute.setDefault(False)
        self.execute.setAutoDefault(False)
        self.execute.clicked.connect(self._submit)
        buttons.addWidget(self.execute)
        layout.addLayout(buttons)
        self.draft_timer = QTimer(self)
        self.draft_timer.setSingleShot(True)
        self.draft_timer.setInterval(150)
        self.draft_timer.timeout.connect(self._send_draft)
        self.clock = QTimer(self)
        self.clock.setInterval(500)
        self.clock.timeout.connect(self._refresh)
        self.clock.start()
        self._refresh()

    def answer(self):
        return {'items': [{'id': item['id'], 'action': choice.currentData(),
                          'replacement': edit.toPlainText().strip()}
                         for item, choice, edit in self.rows],
                'requirements': self.requirements.toPlainText().strip()}

    def _changed(self):
        if self.finished_review:
            return
        self.deadline = time.monotonic() + self.timeout
        for _item, choice, edit in self.rows:
            edit.setVisible(choice.currentData() == 'replace')
        if not self.draft_timer.isActive():
            self.draft_timer.start()
        self._refresh()

    def _refresh(self):
        pending = sum(choice.currentData() == 'pending' for _, choice, _ in self.rows)
        invalid = any(choice.currentData() == 'replace' and
                      (not edit.toPlainText().strip() or len(edit.toPlainText().strip()) > 1200)
                      for _, choice, edit in self.rows)
        too_long = len(self.requirements.toPlainText().strip()) > 4000
        seconds = math.ceil(max(0, self.deadline - time.monotonic()))
        self.status.setText(f'待确认 {pending} 条 · 闲置 {seconds // 60}:{seconds % 60:02} 后采用剩余默认'
                            + (' · 请填写简短替代要求；留空超时将排除此条' if invalid else '')
                            + (' · 补充要求过长，请缩短' if too_long else ''))
        self.execute.setEnabled(not pending and not invalid and not too_long)
        all_rejected = all(choice.currentData() == 'reject' for _, choice, _ in self.rows)
        self.execute.setText(tr('结束本次任务') if all_rejected and not self.requirements.toPlainText().strip() else tr('按清单执行'))
        self.defaults.setEnabled(not invalid and not too_long)

    def _send_draft(self):
        if not self.finished_review:
            self.answered.emit(self.question_id, json.dumps({**self.answer(), '_spec_draft': True}, ensure_ascii=False))

    def _use_defaults(self):
        for _, choice, _ in self.rows:
            if choice.currentData() == 'pending':
                choice.setCurrentIndex(choice.findData('accept'))
        self._refresh()

    def _submit(self):
        self._refresh()
        if not self.execute.isEnabled():
            return
        self.answered.emit(self.question_id, json.dumps(self.answer(), ensure_ascii=False))
        self.close_review()

    def close_review(self):
        self.finished_review = True
        self.draft_timer.stop()
        self.clock.stop()
        self.accept()

    def reject(self):
        if not self.finished_review:
            self.answered.emit(self.question_id, json.dumps({'spec_cancelled': True}))
        self.close_review()


class SpecificationCards(QObject):
    """UI-only delivery; answers use the existing UUID routing to worker threads."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.cards = {}

    def show_question(self, question_id, payload, *, run_id=''):
        if payload.get('_closed'):
            entry = self.cards.pop(question_id, None)
            if entry:
                entry[1].close_review()
            return
        if question_id in self.cards:
            return
        card = SpecificationCard(question_id, payload, self.parent())
        card.answered.connect(self._answer)
        card.finished.connect(lambda _result: self.cards.pop(question_id, None))
        card.destroyed.connect(lambda: self._cancel_destroyed(question_id))
        self.cards[question_id] = (run_id, card)
        card.show()

    def _cancel_destroyed(self, question_id):
        if self.cards.pop(question_id, None) is not None:
            self._answer(question_id, json.dumps({'spec_cancelled': True}))

    @staticmethod
    def _answer(question_id, answer_json):
        from core.bridge.ask_user import resolve_any
        resolve_any(question_id, json.loads(answer_json))

    def close_run(self, run_id):
        for question_id, (owner, card) in tuple(self.cards.items()):
            if owner == run_id:
                self.cards.pop(question_id, None)
                card.close_review()
