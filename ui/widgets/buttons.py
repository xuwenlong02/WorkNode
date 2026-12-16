"""Semantic button roles for ordinary Qt buttons and dialog button boxes."""
from .qt import QPushButton


def set_primary(button: QPushButton, enabled=True) -> QPushButton:
    """Set or clear primary emphasis without changing identity or click behavior."""
    role = 'primary' if enabled else ''
    if button.property('widgetRole') == role:
        return button
    button.setProperty('widgetRole', role)
    if button.isVisible():
        style = button.style()
        style.unpolish(button)
        style.polish(button)
        button.updateGeometry()
        button.update()
    return button


def primary_button(*args, **kwargs) -> QPushButton:
    """Create a standard Qt push button with WorkNode's primary role."""
    return set_primary(QPushButton(*args, **kwargs))
