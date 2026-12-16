"""Host services available to external plugins; no Qt or vendor dependencies."""
from dataclasses import dataclass


@dataclass
class PluginContext:
    main_window: object = None
    parent: object = None
    project_panel: object = None
    workspace: str = ''
    config_dialog: object = None
    preview: bool = False
    log_sink: object = None

    def open_file(self, path):
        if self.main_window is not None:
            self.main_window.open_editor_file(str(path))

    def log(self, text):
        if callable(self.log_sink):
            self.log_sink(str(text))
        elif self.project_panel is not None and hasattr(self.project_panel, 'log_signal'):
            self.project_panel.log_signal.emit(str(text) + '\n')
        elif self.main_window is not None:
            self.main_window.append_log(str(text) + '\n')

    def insert_lesson(self, name):
        """Use the notebook editor's normal insertion/save path, never rewrite schedule.md."""
        if self.project_panel is None:
            raise ValueError('请先打开一份工作台笔记')
        if getattr(self.project_panel.editor, 'current_step', None) is None:
            raise ValueError('请先在任务树选择要插入 Lesson 的笔记内容')
        self.project_panel.editor.insert_plugin_template('```lesson ' + name + '\n```\n')
