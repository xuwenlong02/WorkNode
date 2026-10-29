"""Plan an exact prose replacement while keeping unrelated block IDs stable."""
import re

from core.md_plugins.task_list import split_task_sections

from .prose import find_nth, prose_gap_value


def plan_prose_patch(original, updated, entries, commit):
    """Return rebased entries for one ordinary prose edit, or request a rebuild.

    Fence/task structures and document-wide directives use the full renderer. The
    fast path never guesses a position or changes an unrelated source range.
    """
    try:
        index, value = int(commit['idx']), commit['value']
        entry = entries[index] if index >= 0 else None
    except (KeyError, TypeError, ValueError, IndexError):
        return None
    if not entry or entry['kind'] not in ('prose', 'heading', 'prose-gap') or not isinstance(value, str):
        return None
    raw = entry['raw']
    gap = entry['kind'] == 'prose-gap'
    if gap:
        if entry['document'] != original:
            return None
        start, end = entry['offset'], entry['end']
        replacement = prose_gap_value(entry, value)
        value = value.replace('\r\n', '\n')
        if '\r\n' in original:
            value = value.replace('\n', '\r\n')
    else:
        start = find_nth(original, raw, entry.get('nth', 0))
        end, replacement = start + len(raw), value
    if start < 0 or not value.strip() or updated != original[:start] + replacement + original[end:]:
        return None
    # Definitions/TOCs can change rendering outside this block. Host directives
    # and HTML can introduce structures with their own lifecycle.
    if re.search(r'<!--|^\s*(?:`{3,}|~{3,}|@(?:LESSON|OUTPUT|FLOW|IN|OUT)\b)|\[ACTION_|\[TOC\]',
                 raw + '\n' + value, re.MULTILINE | re.IGNORECASE):
        return None
    definitions = re.compile(r'^ {0,3}\[[^\]\r\n]+\]:[^\r\n]*', re.MULTILINE)
    if definitions.findall(raw) != definitions.findall(value):
        return None
    if definitions.search(original[:start] + original[end:]) or '[TOC]' in original:
        return None
    if split_task_sections(value):
        return None
    content_start = start + replacement.find(value) if gap else start
    if content_start < start:
        return None
    delta, rebased = len(replacement) - len(raw), []
    for position, item in enumerate(entries):
        kind = item['kind']
        if kind == 'retired':
            rebased.append(dict(item))
            continue
        if kind == 'document':
            rebased.append({**item, 'raw': updated, 'offset': 0, 'nth': 0})
            continue
        if position == index:
            target = {key: value for key, value in item.items() if key not in ('end', 'document')}
            kind = 'heading' if item['kind'] == 'heading' and '\n' not in value else 'prose'
            rebased.append({**target, 'kind': kind, 'raw': value, 'offset': content_start,
                            'nth': updated.count(value, 0, content_start)})
            continue
        offset = item.get('offset', -1)
        finish = item.get('end', offset + len(item['raw']))
        if offset < 0 or original[offset:finish] != item['raw']:
            return None
        if kind == 'prose-gap' and item.get('document') != original:
            return None
        if offset >= end:
            offset, finish = offset + delta, finish + delta
        elif offset <= start and finish >= end and kind in ('plugin', 'task'):
            finish += delta
            parent_raw = updated[offset:finish]
            rebased.append({**item, 'raw': parent_raw, 'nth': updated.count(parent_raw, 0, offset)})
            continue
        elif finish > start:
            return None
        if updated[offset:finish] != item['raw']:
            return None
        changed = {**item, 'offset': offset,
                   'nth': updated.count(item['raw'], 0, offset) if item['raw'] else 0}
        if kind == 'prose-gap':
            changed.update(end=finish, document=updated)
        rebased.append(changed)
    if gap:
        for left, right in ((start, content_start), (content_start + len(value), end + delta)):
            rebased.append({'kind': 'prose-gap', 'raw': updated[left:right], 'offset': left,
                            'end': right, 'document': updated, 'nth': 0})
    return index, value, rebased
