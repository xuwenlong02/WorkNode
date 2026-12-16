"""Track the editable AI draft and guard every transition that can leave it."""
from ui.i18n import tr
from copy import deepcopy

from PyQt6.QtCore import QTimer
from ui.widgets.qt import QMessageBox

from core.ai_module import ai_config


class AIConfigChanges:
    def __init__(self, dialog):
        self.dialog = dialog
        self.ready = False
        self.clean = None
        self.confirming = False
        self.timer = QTimer(dialog)
        self.timer.setSingleShot(True)
        self.timer.timeout.connect(self.refresh)

    def snapshot(self):
        state = ai_config.to_dict(self.dialog._collect_all())
        panel = getattr(self.dialog, 'mcp_servers_panel', None)
        if panel is not None:
            state['__mcp_catalog_draft__'] = panel.servers()
        project = getattr(self.dialog, 'project_panel', None)
        if project is not None:
            state['__product_output_dir__'] = project.output_dir.text().strip()
        return state

    def checkpoint(self):
        self.timer.stop()
        try:
            self.clean = self.snapshot()
        except ValueError:
            self.clean = None
        self.ready = True
        self._set_dirty(False)

    def changed(self):
        if not self.ready or self.dialog._loading:
            return
        self._set_dirty(True)
        self.timer.start(0)

    def refresh(self):
        if not self.ready or self.dialog._loading:
            return False
        try:
            dirty = self.snapshot() != self.clean
        except ValueError:
            # An unfinished JSON field must still be discardable or cancellable.
            dirty = self.clean is not None or self.dialog._dirty
        self._set_dirty(dirty)
        return dirty

    def _set_dirty(self, dirty):
        self.dialog._dirty = dirty
        self.dialog._update_dirty_label()

    def discard(self):
        self.dialog._config = ai_config.from_dict(deepcopy(self.dialog._baseline))
        self.dialog._load_pages()
        if hasattr(self.dialog, 'project_panel'):
            self.dialog.project_panel.load_output()
        self.checkpoint()

    def ask(self, action):
        buttons = QMessageBox.StandardButton
        box = QMessageBox(QMessageBox.Icon.Warning, tr('AI 配置未保存'),
                          tr('AI 配置有未保存的更改，是否保存后{action}？').format(action=tr(action)),
                          buttons.Save | buttons.Discard | buttons.Cancel, self.dialog)
        box.setInformativeText(tr('选择“放弃更改”将恢复上次保存的配置。'))
        for button, label in ((buttons.Save, '保存'), (buttons.Discard, '放弃更改'), (buttons.Cancel, '取消')):
            box.button(button).setText(tr(label))
        box.setDefaultButton(buttons.Save)
        box.setEscapeButton(buttons.Cancel)
        return box.exec()

    def confirm(self, action):
        if self.confirming:
            return False
        if not self.refresh():
            return True
        self.confirming = True
        try:
            choice = self.ask(action)
            if choice == QMessageBox.StandardButton.Save:
                return self.dialog._save_changes()
            if choice == QMessageBox.StandardButton.Discard:
                self.discard()
                return True
            return False
        finally:
            self.confirming = False
