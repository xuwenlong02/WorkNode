"""Compatibility alias; new code imports the widget library directly."""
import sys

from ui.widgets import popup_menu_style as _implementation

sys.modules[__name__] = _implementation
