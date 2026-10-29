"""Render a text fragment with isolated registration and execution tables."""


def render_prose_fragment(preview, source):
    fields = ('_inline_edit', '_edit_sources', '_code_blocks', '_lesson_cache', '_lesson_counter', '_action_placeholders')
    saved = {name: getattr(preview, name) for name in fields}
    provider = getattr(preview, '_document_provider', None)
    try:
        preview._document_provider = None
        preview._inline_edit = False
        preview._edit_sources, preview._code_blocks = [], []
        preview._lesson_cache, preview._lesson_counter = {}, 0
        preview._action_placeholders = {}
        html = preview._markdown_to_html(source)
        return None if preview._code_blocks or preview._lesson_cache or preview._action_placeholders else html
    finally:
        preview._document_provider = provider
        for name, previous in saved.items():
            setattr(preview, name, previous)
