"""Native, no-model preview of the same stage rules used by specification runners."""
from ui.i18n import tr
from PyQt6.QtCore import Qt
from ui.widgets.qt import (QButtonGroup,QHBoxLayout,QLabel,QPlainTextEdit,QPushButton,
                            QTabWidget,QTextBrowser,QVBoxLayout,QWidget)

from core.specifications.presets import STAGES,stage_instructions

GATES = {'requirements':'处理待确认项后，点击“确认需求”进入设计。',
         'design':'需求已确认；检查设计后，点击“确认设计”进入任务拆分。',
         'tasks':'需求与设计均已确认；勾选本次任务，并包含尚未完成的依赖。',
         'develop':'按选中任务和 SDD 确认执行；AI 回报实现结果后继续验证。',
         'verification':'对照验收条件核对真实证据，最后由用户点击“确认验收”。',
         'artifacts':'依据实际运行与验收记录汇总，未验证项明确标注。'}


def plain_label(text='',object_name=''):
    label = QLabel(text)
    label.setTextFormat(Qt.TextFormat.PlainText)
    label.setWordWrap(True)
    if object_name:
        label.setObjectName(object_name)
    return label


class SpecificationTemplatePreview(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.preset = None
        self.kind = 'requirements'
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12,10,12,10)
        layout.setSpacing(10)
        self.title = plain_label(object_name='pickerTitle')
        layout.addWidget(self.title)
        self.summary = plain_label()
        layout.addWidget(self.summary)
        self.traits = plain_label(object_name='mutedText')
        layout.addWidget(self.traits)
        self.suitable = plain_label()
        layout.addWidget(self.suitable)
        layout.addWidget(plain_label(tr('开发流程 · 点击阶段查看要求与产出'),'mutedText'))
        flow = QHBoxLayout()
        flow.setSpacing(4)
        self.buttons = {}
        group = QButtonGroup(self)
        for index,(kind,title) in enumerate(STAGES):
            if index:
                flow.addWidget(QLabel('→'))
            button = QPushButton(str(index+1)+' '+title)
            button.setCheckable(True)
            button.setMinimumHeight(34)
            button.setStyleSheet('QPushButton:checked {background:palette(highlight);color:palette(highlighted-text);border-color:palette(highlight);}')
            button.clicked.connect(lambda _,key=kind:self.show_stage(key))
            group.addButton(button)
            self.buttons[kind] = button
            flow.addWidget(button,1)
        layout.addLayout(flow)
        self.stage_summary = plain_label()
        layout.addWidget(self.stage_summary)
        self.output = plain_label(object_name='mutedText')
        layout.addWidget(self.output)
        self.gate = plain_label(object_name='mutedText')
        layout.addWidget(self.gate)
        self.tabs = QTabWidget()
        self.outline = QTextBrowser()
        self.outline.setOpenLinks(False)
        self.outline.setOpenExternalLinks(False)
        self.outline.document().setDefaultStyleSheet('h1 {font-size:20px} h2 {font-size:16px} h3 {font-size:14px} p,li {line-height:1.5}')
        self.tabs.addTab(self.outline,tr('产出结构示例'))
        self.rules = QPlainTextEdit()
        self.rules.setReadOnly(True)
        self.rules.setLineWrapMode(QPlainTextEdit.LineWrapMode.WidgetWidth)
        self.tabs.addTab(self.rules,tr('实际执行规则'))
        layout.addWidget(self.tabs,1)
        layout.addWidget(plain_label(tr('示例用于了解结构，生成时会替换为实际内容。六阶段顺序及需求、设计、验收确认由 WorkNode 管理。'),'mutedText'))

    def set_preset(self,preset):
        self.preset = preset
        self.title.setText(preset['name']+'  ·  '+preset['version'])
        self.summary.setText(preset['summary'])
        self.traits.setText('  ·  '.join(preset['traits']))
        self.suitable.setText('适用场景：'+preset['suitable'])
        self.show_stage(self.kind)

    def show_stage(self,kind):
        self.kind = kind
        self.buttons[kind].setChecked(True)
        if not self.preset:
            return
        stage = self.preset['stages'][kind]
        self.stage_summary.setText(stage['summary'])
        self.output.setText('产出：'+stage['output'])
        self.gate.setText('继续条件：'+GATES[kind])
        self.outline.setMarkdown(stage['outline'])
        self.rules.setPlainText(stage_instructions(self.preset,kind))
