"""Compatibility alias; new code imports the widget library directly."""
import sys

from ui.widgets import count_badge as _implementation

sys.modules[__name__] = _implementation
