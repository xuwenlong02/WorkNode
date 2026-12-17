"""Shared picker for inserting and editing references in the current note."""
from core.md_plugins.workflow_library import reference_choices
from ui.i18n import tr
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.menu_icons import menu_icon

ITEMS_HINT = '每行一项。单次工作流需填写，循环工作流留空时沿用模板列表。'


class WorkflowReferencePicker(ChoiceBox):
    def __init__(self, reference, provider, *, current=''):
        super().__init__()
        self.reference = reference
        current = str(current or '').strip()
        self.setMinimumHeight(36)
        self.setAccessibleName(tr('工作流名称'))
        self.document = ''
        try:
            if provider:
                self.document = provider() or ''
            self.kinds = reference_choices(self.document, reference)
        except (ValueError, OSError) as error:
            self.kinds = {}
            self.setToolTip(str(error))
        for name, kind in self.kinds.items():
            loop = kind == 'loop'
            label = tr('循环工作流') if loop else tr('单次工作流')
            title = f'{name} · {label}' if reference == 'loopref' else name
            self.addItem(menu_icon('loop' if loop else 'workflow'), title, name)
        if current and current not in self.kinds:
            # Never change a saved reference just because its definition moved.
            self.addItem(f'{current} · ' + tr('未找到'), current)
        self.setPlaceholderText(tr('选择工作流') if self.kinds else tr('暂无可用工作流，请先在 AI 配置中添加'))
        self.setCurrentIndex(self.findData(current) if current else (0 if self.count() == 1 else -1))
        self.setEnabled(bool(self.kinds))

    def requires_items(self):
        return self.reference == 'loopref' and self.kinds.get(self.currentData()) == 'flowchart'
