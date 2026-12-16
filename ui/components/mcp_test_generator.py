"""MCP-specific inputs on the shared passive AI drafting dialog."""
from ui.i18n import tr
from copy import deepcopy
from ui.widgets.qt import QSpinBox
from core.mcp_testing.ai_cases import build_prompt,parse_cases,SYSTEM_PROMPT
from .ai_draft_dialog import AIDraftDialog
from .ai_model_catalog import AIModelCatalog


class McpTestGenerator(AIDraftDialog):
    def __init__(self,project,config,target,operations,connection=None,parent=None,
                 provider='claude',run_factory=None,catalog_factory=AIModelCatalog):
        self.target,self.operations,self.connection = deepcopy(target),deepcopy(operations),deepcopy(connection)
        super().__init__(project,config,parent,title='AI生成测试',
            hint=f'根据 {target.name} 的使用说明和 {len(operations)} 个接口定义生成用例。\n'
                 '生成后可修改参数与期望结果；点击每条“接口测试”才会调用 MCP。',
            system_prompt=SYSTEM_PROMPT,
            build_prompt=lambda text:build_prompt(self.target,self.operations,self.connection,self.count.value(),text),
            parse_output=lambda text:parse_cases(text,self.operations,self.count.value()),
            provider=provider,run_factory=run_factory,catalog_factory=catalog_factory)
        self.count = QSpinBox()
        self.count.setRange(1,5)
        self.count.setValue(3)
        self.form.addRow(tr('每个接口用例数'),self.count)
        self.extra_controls.append(self.count)
        self.requirements.setPlaceholderText(tr('例如：重点覆盖空结果、分页边界；不要填写凭证。'))
        self.generate_button.setText(tr('生成测试用例'))
