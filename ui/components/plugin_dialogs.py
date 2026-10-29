"""Choose a specialized editor without coupling generic fence dialogs to WebEngine."""


def flowchart_is_running(parent, name):
    """Recognize the existing host/preview run state without owning another runner."""
    while parent is not None:
        state = getattr(parent, '__dict__', {})
        if any(key[0] == name and value[0] == 'running'
               for key, value in state.get('_last_pipeline_states', {}).items()):
            return True
        if any(run.chart_name == name and run.runner and run.runner.is_active
               for run in state.get('_pipelines', {}).values()):
            return True
        parent = parent.parentWidget() if hasattr(parent, 'parentWidget') else None
    return False


def create_plugin_insert_dialog(parent=None, plugin_name='', *, with_reference=False, allowed_plugins=None, **kwargs):
    if allowed_plugins is not None and plugin_name not in allowed_plugins:
        raise ValueError('当前容器不支持此插件')
    if plugin_name in ('flowchart', 'flowchart_ai'):
        from .flowchart_editor import FlowchartEditorDialog
        return FlowchartEditorDialog(parent, with_reference=with_reference)
    if plugin_name == 'loop':
        from .loop_editor import LoopEditorDialog
        return LoopEditorDialog(parent)
    from .plugin_insert_dialog import PluginInsertDialog
    dialog = PluginInsertDialog(parent, plugin_name=plugin_name, **kwargs)
    if allowed_plugins is not None:
        from PyQt6.QtCore import Qt
        for i in range(dialog.template_list.count()):
            item = dialog.template_list.item(i)
            if item.text() not in allowed_plugins:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEnabled)
    return dialog


def create_plugin_edit_dialog(raw, save_callback, parent=None, *, edit_content=False, section='', **kwargs):
    from core.md_plugins.editing import plugin_source
    if not section and edit_content and plugin_source(raw)['info'] in ('flowchart', 'flowchart_ai'):
        from .flowchart_editor import FlowchartEditorDialog
        return FlowchartEditorDialog(parent, raw=raw, save_callback=save_callback)
    if not section and edit_content and plugin_source(raw)['info'] == 'loop':
        from .loop_editor import LoopEditorDialog
        return LoopEditorDialog(parent, raw=raw, save_callback=save_callback)
    from .plugin_edit_dialog import PluginEditDialog
    return PluginEditDialog(raw, save_callback, parent, edit_content=edit_content, section=section, **kwargs)
