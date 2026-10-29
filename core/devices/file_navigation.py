"""Known Harmony navigation paths recovered from DevEco VirtualFileNodeBuilder.

These entries bridge non-enumerable parents. They do not grant file access.
"""
import posixpath
import re

APPLICATION_BASES = frozenset('/data/app/' + level + '/100/' + kind
    for level in ('el1', 'el2') for kind in ('base', 'database'))
COMMON_DIRECTORIES = APPLICATION_BASES | frozenset({
    '/data/local/tmp', '/data/log/hilog', '/system/fonts',
    '/storage/media/100/local/files/Docs', '/storage/media/100/local/files/Photo',
    '/mnt/data/100/media_fuse/Photo'})
SANDBOX_DIRECTORIES = frozenset('/data/storage/' + level + '/' + kind
    for level, kinds in [('el1', ('base', 'bundle', 'database')), ('el2', ('base', 'cloud', 'database'))]
    for kind in kinds)


def navigation_children(path, leaves=COMMON_DIRECTORIES):
    prefix = path.rstrip('/') + '/'
    children = {prefix + leaf[len(prefix):].split('/')[0]
                for leaf in leaves if leaf.startswith(prefix) and leaf != path}
    return sorted(children)


def navigation_only(path):
    return bool(navigation_children(path)) or path in APPLICATION_BASES


def application_children(path, output):
    """Consume only valid bundle IDs, never bm headers or shell syntax."""
    names = {line.strip() for line in output.splitlines()
             if re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+', line.strip())
             and len(line.strip()) <= 255}
    return [posixpath.join(path, name) for name in sorted(names)]
