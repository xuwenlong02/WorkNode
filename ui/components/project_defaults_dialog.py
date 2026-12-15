"""Project scanning reuses the owned drafting UI and provider read-only permissions."""
from ui.i18n import tr
from PyQt6.QtCore import QTimer

from core.specifications.project_defaults import SYSTEM_PROMPT, scan_prompt, parse_defaults
from .ai_draft_dialog import AIDraftDialog


class ProjectDefaultsDialog(AIDraftDialog):
    def __init__(self, project, config, parent=None, *, provider='claude', auto_start=True, **kwargs):
        super().__init__(project, config, parent, title='扫描项目 · 生成默认项目配置',
            hint='使用 Spec Kit 只读扫描项目，生成家规、需求、验收及设计。'
                 '用户修改过的文字、文件引用和代码关注目录会保留；缺少依据的内容列为待确认。',
            system_prompt=SYSTEM_PROMPT, build_prompt=lambda note: scan_prompt(project, note, config=self.config),
            parse_output=parse_defaults, provider=provider, read_project=True, **kwargs)
        self.generate_button.setText(tr('扫描并生成'))
        if auto_start:
            QTimer.singleShot(0, self.start)
