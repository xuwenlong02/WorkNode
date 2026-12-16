"""Architectural guards for the shared desktop controls and both release variants."""
import ast
from pathlib import Path
import subprocess
import sys
import unittest

from tools.packaging.payload import inventory

ROOT = Path(__file__).resolve().parents[1]
LIBRARY = ROOT / 'ui/widgets'
LEGACY_MODULES = {
    'ui.markdown_preview', 'ui.theme',
    *(f'ui.components.{name}' for name in (
        'checkable_file_list', 'collapsible_section', 'count_badge', 'described_item_delegate',
        'device_picker', 'elided_label', 'file_menu', 'markdown_document', 'menu_icons', 'popup_menu_style', 'scroll_wrap',
    )),
}


class LibraryTests(unittest.TestCase):
    def test_desktop_code_uses_library_not_native_toolkit_or_compatibility_aliases(self):
        violations = []
        entries = (ROOT / 'main.py', ROOT / 'mirror_main.py', *(ROOT / 'ui').rglob('*.py'))
        for path in entries:
            if path == LIBRARY / 'qt.py':
                continue
            for node in ast.walk(ast.parse(path.read_bytes(), filename=str(path))):
                if isinstance(node, ast.ImportFrom) and any(
                        alias.name in {'QComboBox', 'QFontComboBox', 'DevicePicker'} for alias in node.names):
                    violations.append(f'{path.relative_to(ROOT)}:{node.lineno} use ChoiceBox')
                if isinstance(node, ast.Attribute) and (
                        node.attr in {'QComboBox', 'QFontComboBox'} or
                        (node.attr == 'getItem' and isinstance(node.value, ast.Name) and node.value.id == 'QInputDialog')):
                    violations.append(f'{path.relative_to(ROOT)}:{node.lineno} use ChoiceBox or choose_item')
                if isinstance(node, ast.ImportFrom) and node.level == 0:
                    package = node.module or ''
                    modules = [package, *(f'{package}.{name.name}' for name in node.names)]
                elif isinstance(node, ast.Import):
                    modules = [name.name for name in node.names]
                else:
                    continue
                if set(modules).intersection(LEGACY_MODULES | {'PyQt6.QtWidgets'}):
                    violations.append(f'{path.relative_to(ROOT)}:{node.lineno}')
        self.assertEqual(violations, [])

    def test_native_controls_and_theme_do_not_initialize_preview_or_ai(self):
        code = '''
import sys
from PyQt6.QtWidgets import QListWidget as NativeList, QMenu as NativeMenu
from ui.widgets.qt import QListWidget, QMenu
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import QComboBox as LegacyCombo
from ui.components.device_picker import DevicePicker
from ui.widgets import buttons, file_menu, popup_menu_style, theme
import ui.theme as legacy_theme
assert ChoiceBox is DevicePicker is LegacyCombo
assert QListWidget is NativeList and QMenu is NativeMenu and legacy_theme is theme
assert 'PyQt6.QtWebEngineWidgets' not in sys.modules
assert 'ui.widgets.markdown_preview' not in sys.modules
assert 'core.ai_module' not in sys.modules
'''
        result = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_preview_has_one_implementation_and_reuses_its_assets(self):
        code = '''
from pathlib import Path
import ui.markdown_preview as legacy
from ui.widgets import markdown_preview as current
assert legacy is current
assert current.MarkdownPreview.__module__ == 'ui.widgets.markdown_preview'
assert Path(current._ASSET_DIR, 'user.css').is_file()
assert Path(current._ASSET_DIR, 'exec_results.js').is_file()
'''
        result = subprocess.run([sys.executable, '-c', code], cwd=ROOT, capture_output=True, text=True, timeout=20)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_release_boundaries(self):
        desktop = {path.as_posix() for path in inventory(ROOT, 'worknode')}
        mirror = {path.as_posix() for path in inventory(ROOT, 'mirror')}
        native = {'ui/widgets/qt.py', 'ui/widgets/theme.py', 'ui/widgets/popup_menu_style.py',
                  'ui/widgets/combo_box.py'}
        self.assertTrue(native <= desktop and native <= mirror)
        preview = {'ui/widgets/markdown_preview.py', 'ui/widgets/markdown_document.py'}
        self.assertTrue(preview <= desktop)
        self.assertTrue(preview.isdisjoint(mirror))
