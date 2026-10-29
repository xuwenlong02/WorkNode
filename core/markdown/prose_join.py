"""Validate adjacent prose source ranges before sharing an editing surface."""
from .prose import find_nth


def plan_prose_join(source, entries, current_index, previous_index):
    try:
        current_index, previous_index = int(current_index), int(previous_index)
        if min(current_index, previous_index) < 0 or current_index == previous_index:
            return None
        current, previous = entries[current_index], entries[previous_index]
    except (TypeError, ValueError, IndexError):
        return None
    if current['kind'] not in ('prose', 'prose-gap') or previous['kind'] not in ('heading', 'prose'):
        return None

    def span(entry):
        if entry['kind'] == 'prose-gap':
            if entry.get('document') != source:
                return -1, -1
            return entry['offset'], entry['end']
        start = find_nth(source, entry['raw'], entry.get('nth', 0))
        return start, start + len(entry['raw'])

    left, left_end = span(previous)
    right, right_end = span(current)
    if left < 0 or right < left_end or source[left_end:right].strip():
        return None
    retired = []
    for index, entry in enumerate(entries):
        if index in (current_index, previous_index) or entry['kind'] in ('document', 'retired'):
            continue
        start = entry.get('offset', -1)
        end = entry.get('end', start + len(entry['raw']))
        if end <= left or start >= right_end:
            continue
        if entry['kind'] in ('plugin', 'task') and start <= left and end >= right_end:
            continue  # The two text islands may belong to one container.
        if entry['kind'] != 'prose-gap' or start < left_end or end > right:
            return None
        retired.append(index)
    raw = source[left:right_end]
    result = [dict(entry) for entry in entries]
    for index in [previous_index, *retired]:
        result[index] = {'kind': 'retired', 'raw': '', 'offset': left, 'nth': 0}
    result[current_index] = {'kind': 'prose', 'raw': raw, 'offset': left,
                             'nth': source.count(raw, 0, left)}
    prefix = source[left:right] + (current['raw'] if current['kind'] == 'prose-gap' else '')
    return {'entries': result, 'raw': raw, 'prefix': prefix, 'previous': previous['raw']}
