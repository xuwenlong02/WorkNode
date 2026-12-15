"""Localize presentation strings only. Project data and action IDs stay untouched."""
import json
import logging
from pathlib import Path
import re
from weakref import WeakKeyDictionary

from PyQt6 import sip
from PyQt6.QtCore import QLibraryInfo, QLocale, QObject, QTranslator, pyqtSignal


LANGUAGES = {
    'zh-CN': '简体中文',
    'zh-TW': '繁體中文（台灣）',
    'en': 'English',
    'ja': '日本語',
    'ko': '한국어',
    'fr': 'Français',
    'de': 'Deutsch',
}


def resolve_language(preference='system', system_languages=None):
    """Use OS display-language order, including script tags, not number formats."""
    if isinstance(preference, str) and preference in LANGUAGES:
        return preference
    if system_languages is None:
        system_languages = QLocale.system().uiLanguages()
    for tag in system_languages:
        language, *parts = tag.lower().replace('_', '-').split('-')
        if language == 'zh':
            traditional = 'hant' in parts or ('hans' not in parts and {'tw', 'hk', 'mo'}.intersection(parts))
            return 'zh-TW' if traditional else 'zh-CN'
        if language in LANGUAGES:
            return language
    return 'en'


class _Language(QObject):
    changed = pyqtSignal()
    code = 'zh-CN'


language = _Language()
_catalog = {}
_bindings = WeakKeyDictionary()
_decorated = re.compile(r'([^\w\u4e00-\u9fff(（<]*)(.*?)(\s*(?:\.\.\.|…|:|：| ▾| ▸| ▼|→)?\s*)', re.S)


def tr(source):
    """Look up a UI literal, keeping any icon, shortcut decoration or ellipsis."""
    if not _catalog or not source:
        return source
    if source in _catalog:
        return _catalog[source]
    prefix, key, suffix = _decorated.fullmatch(source).groups()
    if key not in _catalog:
        return source
    if language.code in ('en', 'de', 'fr'):
        suffix = suffix.replace('：', ':')
    return prefix + _catalog[key] + suffix


def bind(widget, source, prop='text', **values):
    """Bind an explicitly marked UI property. Never scan user content for matches."""
    value = tr(source)
    if values:
        value = value.format(**values)
    widget.setProperty(prop, value)
    _bindings.setdefault(widget, {})[prop] = (source, value, values)
    return widget


def apply_language(app, preference='system'):
    global _catalog
    code = resolve_language(preference)
    if getattr(app, '_worknode_language', None) == code:
        return
    path = Path(__file__).with_name(code + '.json')
    try:
        catalog = {} if code == 'zh-CN' else json.loads(path.read_text(encoding='utf-8'))
        if not isinstance(catalog, dict):
            raise ValueError('Invalid language catalog')
    except (OSError, ValueError):
        # A damaged installation must still allow the user to reach Settings.
        logging.getLogger(__name__).exception('Cannot load %s', path)
        code, catalog = 'zh-CN', {}
    _catalog = catalog
    language.code = app._worknode_language = code
    old = getattr(app, '_worknode_qt_translator', None)
    if old is not None:
        app.removeTranslator(old)
    qt = QTranslator()
    directory = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if qt.load('qtbase_' + code.replace('-', '_'), directory):
        app.installTranslator(qt)
    app._worknode_qt_translator = qt
    for widget, props in list(_bindings.items()):
        if sip.isdeleted(widget):
            continue
        for prop, (source, previous, values) in list(props.items()):
            # A dynamic caption may have superseded its original placeholder.
            if widget.property(prop) == previous:
                bind(widget, source, prop, **values)
    language.changed.emit()
