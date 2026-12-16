"""Compatibility alias; new code imports the widget library directly."""
import sys

from ui.widgets import described_item_delegate as _implementation

sys.modules[__name__] = _implementation
