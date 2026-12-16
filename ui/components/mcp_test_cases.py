"""Multiple editable test cards per operation, using the shared parameter editor."""
from ui.i18n import tr
from copy import deepcopy

from PyQt6.QtCore import Qt,pyqtSignal
from ui.widgets.qt import (QWidget,QVBoxLayout,QHBoxLayout,QLabel,QPushButton,
                            QLineEdit,QPlainTextEdit,QScrollArea,QGroupBox)
from .mcp_parameter_form import ParameterEditor
from core.mcp_testing.schema import resolve,control_schema,parameter_help


class TestCaseCard(QGroupBox):
    __test__ = False
    run_requested = pyqtSignal(str)
    remove_requested = pyqtSignal(str)

    def __init__(self,operation,case,parent=None):
        super().__init__(parent)
        self._case = deepcopy(case)
        layout = QVBoxLayout(self)
        heading = QHBoxLayout()
        self.title = QLineEdit(case['title'])
        self.title.setAccessibleName(tr('测试用例标题'))
        heading.addWidget(self.title,1)
        self.run_button = QPushButton(tr('接口测试'))
        self.run_button.setObjectName('runGeneratedCase')
        self.run_button.clicked.connect(lambda:self.run_requested.emit(case['id']))
        heading.addWidget(self.run_button)
        remove = QPushButton(tr('删除'))
        remove.clicked.connect(lambda:self.remove_requested.emit(case['id']))
        heading.addWidget(remove)
        layout.addLayout(heading)
        pending = case.get('needs_input',[])
        self.status = QLabel('待补实际参数：'+', '.join(pending) if pending else tr('待测试'))
        if case.get('validation_errors') and not pending:
            self.status.setText('请检查参数：'+'；'.join(case['validation_errors'])[:1000])
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self.editor = ParameterEditor()
        schema = operation['inputSchema']
        fields = resolve(schema).get('properties',{})
        lines = sum(len(parameter_help(control_schema(prop,schema)).splitlines())+
                    bool(case.get('parameter_notes',{}).get(name)) for name,prop in fields.items())
        self.editor.setFixedHeight(min(420,max(220,70+len(fields)*36+lines*18)))
        self.editor.set_case(operation,case)
        self.editor.setTabText(3,tr('自动断言'))
        layout.addWidget(self.editor)
        layout.addWidget(QLabel(tr('期望结果')))
        self.expected = QPlainTextEdit(case['expected'])
        self.expected.setAccessibleName(tr('期望结果'))
        self.expected.setMaximumHeight(90)
        layout.addWidget(self.expected)
        hint = QLabel(tr('“自动断言”决定通过或失败；文字期望中未覆盖的部分请结合测试报告核对。'))
        hint.setWordWrap(True)
        hint.setStyleSheet('font-size: 12px;')
        layout.addWidget(hint)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)

    def case(self):
        title = self.title.text().strip()
        expected = self.expected.toPlainText().strip()
        if not title or not expected:
            raise ValueError('用例标题和期望结果不能为空')
        return {**self._case,**self.editor.case(),'title':title,'expected':expected}

    def set_result(self,record):
        self.status.setText(record['status']+'：'+str(record.get('message',''))[:1800])


class TestCasesPanel(QWidget):
    __test__ = False
    run_requested = pyqtSignal(str)
    run_all_requested = pyqtSignal()

    def __init__(self,parent=None):
        super().__init__(parent)
        self.cards = []
        self._can_run = False
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        row = QHBoxLayout()
        self.summary = QLabel(tr('尚无 AI 用例，点击上方“AI生成测试”。'))
        self.summary.setWordWrap(True)
        row.addWidget(self.summary,1)
        self.run_all_button = QPushButton(tr('测试本接口全部用例'))
        self.run_all_button.clicked.connect(self.run_all_requested)
        row.addWidget(self.run_all_button)
        layout.addLayout(row)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        self.card_layout = QVBoxLayout(content)
        self.card_layout.setContentsMargins(0,0,0,0)
        self.card_layout.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll,1)

    def set_cases(self,operation,cases,results=None):
        for card in self.cards:
            self.card_layout.removeWidget(card)
            card.hide()
            card.deleteLater()
        self.cards = []
        for case in cases:
            card = TestCaseCard(operation,case)
            card.run_requested.connect(self.run_requested)
            card.remove_requested.connect(self._remove)
            self.card_layout.insertWidget(len(self.cards),card)
            self.cards.append(card)
            if (results or {}).get(case['id']):
                card.set_result(results[case['id']])
        self._update()

    def _remove(self,case_id):
        card = next((item for item in self.cards if item._case['id']==case_id),None)
        if card:
            self.cards.remove(card)
            self.card_layout.removeWidget(card)
            card.hide()
            card.deleteLater()
            self._update()

    def _update(self):
        count = len(self.cards)
        self.summary.setText(f'本接口 {count} 条 AI 用例；参数可直接修改。' if count else tr('尚无 AI 用例，点击上方“AI生成测试”。'))
        self.run_all_button.setEnabled(bool(count) and self._can_run)
        for card in self.cards:
            card.run_button.setEnabled(self._can_run)

    def set_can_run(self,can_run):
        self._can_run = can_run
        self._update()

    def cases(self):
        return [card.case() for card in self.cards]

    def set_result(self,record):
        for card in self.cards:
            if card._case['id']==record.get('case_id'):
                card.set_result(record)
