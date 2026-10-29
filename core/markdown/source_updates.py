"""Keep nested plugin source snapshots synchronized after local text changes."""
import base64

from core.md_plugins.plugin import get
from core.md_plugins.fences import iter_plugin_fences


def _sources(raw):
    found = []
    for match in iter_plugin_fences(raw):
        plugin = get(match['info'])
        if plugin is None:
            continue
        found.append((match['info'], base64.b64encode(match[0].encode('utf-8')).decode('ascii')))
        if plugin.container:
            found.extend(_sources(match['body']))
    return found


def plugin_source_updates(before, after):
    patches = []
    for index, (old, new) in enumerate(zip(before, after)):
        if old.get('kind') != 'plugin' or not new['raw'] or old['raw'] == new['raw']:
            continue
        a, b = _sources(old['raw']), _sources(new['raw'])
        if [x[0] for x in a] == [x[0] for x in b]:
            patches.append([index, [[x[1], y[1]] for x, y in zip(a, b)]])
    return patches
