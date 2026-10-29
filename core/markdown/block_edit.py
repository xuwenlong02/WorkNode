"""Apply a registered preview edit to its source, shared by file hosts."""
from .prose import find_nth, prose_gap_value


def replace_editable_block(text, entry, value):
    raw = entry['raw']
    kind = entry.get('kind')
    if kind == 'prose-gap':
        replacement = prose_gap_value(entry,value)
        position = entry['offset'] if text == entry['document'] else -1
    elif kind == 'document':
        replacement = value
        position = 0 if text == raw else -1
    else:
        replacement = value
        position = find_nth(text,raw,entry.get('nth',0))
    if position < 0:
        raise ValueError('源码已变化，未写入；请刷新文档后重新编辑')
    return text[:position]+replacement+text[position+len(raw):]
