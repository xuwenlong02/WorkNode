"""Shared list variants that keep native selection, editing and keyboard behavior."""
from PyQt6.QtCore import QSize


def configure_navigation_list(view):
    """Roomy page selectors; focus belongs to the list perimeter, not inside a row."""
    view.setProperty('listDensity', 'navigation')
    view.setProperty('listFocus', 'perimeter')
    view.setSpacing(2)
    height = max(38, view.fontMetrics().height() + 12)
    for index in range(view.count()):
        view.item(index).setSizeHint(QSize(0, height))


def configure_list_table(view):
    """A native table whose rows represent a list of records, not a spreadsheet."""
    view.setProperty('listRows', True)
    view.setShowGrid(False)
    view.setAlternatingRowColors(True)
    header = view.verticalHeader()
    header.hide()
    header.setDefaultSectionSize(max(34, view.fontMetrics().height() + 14))
