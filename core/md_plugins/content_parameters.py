"""Editable content parameters, kept in their plugin's original storage format.

Loop queues and prompts live in body sections; reference prompts use the body.
These bindings let settings forms expose them without inventing header options
or rewriting the execution section.
"""
from .editing import plugin_source, update_plugin
from .params import parse_info_rest
from .plugin import get


def content_parameter_names(info):
    plugin = get(info)
    kind = plugin.name if plugin else info
    return ('items', 'prompt') if kind == 'loop' else ('prompt',) if kind in ('loopref', 'flowref') else ()


def content_parameters(raw):
    from .editing import plugin_body
    block = plugin_source(raw)
    names = content_parameter_names(block['info'])
    if 'items' in names:
        from .loop_edit import configuration
        values = configuration(raw)
        return {name: values[name] for name in names}
    return {'prompt': plugin_body(raw)} if names else {}


def update_content_parameters(raw, changes):
    if not changes:
        return raw
    block = plugin_source(raw)
    allowed = content_parameter_names(block['info'])
    if set(changes) - set(allowed):
        raise ValueError('该插件不支持此内容参数')
    if 'items' in allowed:
        from .loop_edit import configuration, update_configuration
        return update_configuration(raw, {**configuration(raw), **changes})
    params, _ = parse_info_rest(block['args'])
    return update_plugin(raw, params, changes['prompt'])
