"""Shared source-bound chrome for every rendered fence plugin."""
import base64
import re


def render_plugin_body(plugin, content, ctx):
    """Every placement calls the plugin's own renderer, with one read-only boundary."""
    html = plugin.render(content, ctx)
    if html and ctx.instance_path and not (plugin.container or plugin.nested_fences):
        html = f'<fieldset disabled style="border:0;padding:0;margin:0">{html}</fieldset>'
    return html


def instance_source(info, args, body):
    """Give generated instances the same copy target as stored fences."""
    from .params import format_fence_info
    width = max((len(mark)+1 for mark in re.findall(r'(?m)^[ \t]*(`{3,})',body)),default=3)
    mark = '`'*width
    return f'{mark}{format_fence_info(info,args)}\n{body}\n{mark}'


def wrap_plugin_html(source: str, html: str, *, container: bool) -> str:
    encoded = base64.b64encode(source.encode('utf-8')).decode('ascii')
    return (
        f'<div class="wb-plugin-block" data-wb-plugin-source="{encoded}" '
        f'data-wb-plugin-container="{str(container).lower()}">'
        f'<div class="wb-plugin-content">{html}</div>'
        '<button type="button" class="wb-plugin-copy" title="复制内容" aria-label="复制内容" '
        'onclick="wbCopyPluginContent(event,this)">'
        '<svg class="wb-copy-symbol" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true">'
        '<rect x="8" y="8" width="12" height="12" rx="2"></rect>'
        '<path d="M16 8V5a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h3"></path></svg>'
        '<svg class="wb-copy-done" width="16" height="16" viewBox="0 0 24 24" '
        'fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true">'
        '<path d="m5 12 4 4L19 6"></path></svg></button></div>'
    )
