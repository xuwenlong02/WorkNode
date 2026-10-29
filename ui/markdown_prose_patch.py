"""Apply saved prose through the existing renderer without reloading WebEngine."""
import base64
import json
import re

from core.markdown.prose import prose_gap_html
from core.markdown.prose_patch import plan_prose_patch
from core.markdown.source_updates import plugin_source_updates
from ui.markdown_fragments import render_prose_fragment


def apply_prose_commit(preview, text, anchor):
    """Use a validated local patch; callers retain the normal rebuild fallback."""
    if not isinstance(anchor, dict) or not isinstance(anchor.get('proseCommit'), dict):
        return False
    if not preview._inline_edit or not preview._page_ready or preview._needs_render:
        return False
    if any(kind != 'md' for kind, _ in preview._append_log):
        return False
    plan = plan_prose_patch(preview._buffer, text, preview._edit_sources, anchor['proseCommit'])
    if plan is None:
        return False
    index, value, entries = plan
    # Use exactly the normal Markdown pipeline, with temporary registration
    # tables. Parsing this fragment must not disturb plugin/execution state.
    html = render_prose_fragment(preview, value)
    if html is None:
        return False
    source = base64.b64encode(value.encode('utf-8')).decode('ascii')
    attrs = f'data-wb-edit="{index}" data-wb-prose-source="{source}"'
    if entries[index]['kind'] == 'heading':
        html = re.sub(r'(<h[1-6]\b)', rf'\1 {attrs} data-wb-prose-heading', html, count=1)
    else:
        html = f'<div {attrs} data-wb-prose title="点击编辑文字">{html}</div>'
    payload = {'idx': str(index), 'value': value, 'html': html,
               'source': source, 'pluginSources': plugin_source_updates(preview._edit_sources, entries)}
    new_gaps = entries[len(preview._edit_sources):]
    if new_gaps:
        payload['gaps'] = [prose_gap_html(len(preview._edit_sources) + i,
                                         tail=entry['end'] == len(text), crlf='\r\n' in text)
                           for i, entry in enumerate(new_gaps)]
    preview._edit_sources = entries
    preview._buffer = preview._rendered_buffer = text
    from ui.markdown_prose_join import finish_prose_join
    finish_prose_join(preview, index)
    preview._append_log = [('md', text)]
    preview._restore_scroll_y = None
    preview._last_render_token += 1
    token = preview._last_render_token

    def applied(ok):
        if not ok and preview._last_render_token == token and preview._buffer == text:
            preview._restore_scroll_y = anchor
            preview._render()

    preview.web.page().runJavaScript(
        'typeof wbApplyProseCommit === "function" && wbApplyProseCommit('
        + json.dumps(payload, ensure_ascii=False) + ')', applied)
    return True
