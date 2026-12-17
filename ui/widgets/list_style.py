"""Shared list variants that keep native selection, editing and keyboard behavior."""
from PyQt6.QtCore import Qt


def configure_navigation_list(view):
    """Roomy page selectors; focus belongs to the list perimeter, not inside a row."""
    view.setProperty('listDensity', 'navigation')
    view.setProperty('listFocus', 'perimeter')
    view.setSpacing(2)
    # Let Qt measure every row when its text or font changes, including rows added later.
    view.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)


def configure_list_table(view):
    """A native table whose rows represent a list of records, not a spreadsheet."""
    view.setProperty('listRows', True)
    view.setShowGrid(False)
    view.setAlternatingRowColors(True)
    header = view.verticalHeader()
    header.hide()
    height = max(34, view.fontMetrics().height() + 14)
    header.setMinimumSectionSize(height)
    header.setDefaultSectionSize(height)
