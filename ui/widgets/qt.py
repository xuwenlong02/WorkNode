"""WorkNode's native controls: use Qt behavior with the shared WorkNode theme.

Keep native class identity for Qt-created children (menus, combo-box popup
views, dialog buttons), Designer compatibility and isinstance/findChild.
Appearance is applied once by widgets.theme, not by per-page subclasses.
"""

from PyQt6.QtGui import QFileSystemModel as QFileSystemModel
from PyQt6.QtWidgets import (
    QAbstractItemView as QAbstractItemView,
    QApplication as QApplication,
    QButtonGroup as QButtonGroup,
    QCheckBox as QCheckBox,
    QComboBox as _ComboBoxBase,
    QCompleter as QCompleter,
    QDialog as QDialog,
    QDialogButtonBox as QDialogButtonBox,
    QDockWidget as QDockWidget,
    QDoubleSpinBox as QDoubleSpinBox,
    QFileDialog as QFileDialog,
    QFormLayout as QFormLayout,
    QFrame as QFrame,
    QGraphicsDropShadowEffect as QGraphicsDropShadowEffect,
    QGraphicsItem as QGraphicsItem,
    QGraphicsPathItem as QGraphicsPathItem,
    QGraphicsScene as QGraphicsScene,
    QGraphicsTextItem as QGraphicsTextItem,
    QGraphicsView as QGraphicsView,
    QGridLayout as QGridLayout,
    QGroupBox as QGroupBox,
    QHBoxLayout as QHBoxLayout,
    QHeaderView as QHeaderView,
    QInputDialog as QInputDialog,
    QLabel as QLabel,
    QLineEdit as QLineEdit,
    QListView as QListView,
    QListWidget as QListWidget,
    QListWidgetItem as QListWidgetItem,
    QMainWindow as QMainWindow,
    QMenu as QMenu,
    QMenuBar as QMenuBar,
    QMessageBox as QMessageBox,
    QPlainTextEdit as QPlainTextEdit,
    QProgressBar as QProgressBar,
    QProxyStyle as QProxyStyle,
    QPushButton as QPushButton,
    QRadioButton as QRadioButton,
    QScrollArea as QScrollArea,
    QSizeGrip as QSizeGrip,
    QSizePolicy as QSizePolicy,
    QSlider as QSlider,
    QSpinBox as QSpinBox,
    QSplitter as QSplitter,
    QStackedWidget as QStackedWidget,
    QStyle as QStyle,
    QStyleOptionButton as QStyleOptionButton,
    QStyleOptionComboBox as QStyleOptionComboBox,
    QStyleOptionFrame as QStyleOptionFrame,
    QStyleOptionHeader as QStyleOptionHeader,
    QStyleOptionMenuItem as QStyleOptionMenuItem,
    QStyleOptionViewItem as QStyleOptionViewItem,
    QStylePainter as QStylePainter,
    QStyledItemDelegate as QStyledItemDelegate,
    QTabBar as QTabBar,
    QTabWidget as QTabWidget,
    QTableView as QTableView,
    QTableWidget as QTableWidget,
    QTableWidgetItem as QTableWidgetItem,
    QTextBrowser as QTextBrowser,
    QTextEdit as QTextEdit,
    QToolBar as QToolBar,
    QToolButton as QToolButton,
    QToolTip as QToolTip,
    QTreeView as QTreeView,
    QTreeWidget as QTreeWidget,
    QTreeWidgetItem as QTreeWidgetItem,
    QVBoxLayout as QVBoxLayout,
    QWidget as QWidget,
    QWidgetAction as QWidgetAction,
)


def __getattr__(name):
    # Plugins written against the former public import get the shared picker too.
    if name == 'QComboBox':
        from .combo_box import ChoiceBox
        return ChoiceBox
    raise AttributeError(name)
