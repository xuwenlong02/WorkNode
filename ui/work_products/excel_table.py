"""A virtualized Qt view of the rows and columns to copy or import."""
from PyQt6.QtCore import QAbstractListModel, QAbstractTableModel, QEvent, QModelIndex, QRect, Qt
from PyQt6.QtGui import QPalette
from core.documents.markdown_tables import pipe_table
from ui.i18n import tr
from ui.widgets.buttons import set_primary
from ui.widgets.menu_icons import menu_icon
from ui.widgets.qt import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QHBoxLayout, QHeaderView, QLineEdit,
    QListView, QPushButton, QStyle, QStyledItemDelegate, QStyleOptionButton, QStyleOptionHeader,
    QTableView, QVBoxLayout,
)

Role = Qt.ItemDataRole
Check = Qt.CheckState


class ExcelTableModel(QAbstractTableModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._icons = (menu_icon('chevron_down'), menu_icon('filter'))
        self.sheet = None
        self.set_table(None, 0)

    def set_table(self, sheet, header):
        self.beginResetModel()
        self.headers, self.rows = sheet.table(header) if sheet else ((), [])
        if sheet is None or sheet is not self.sheet:
            self.columns = set(range(len(self.headers)))
        self.sheet = sheet
        self.filters = {}
        self.visible = self.rows
        self.endResetModel()

    def column_label(self, source):
        # Keep duplicate titles and gaps left by hidden Excel columns unambiguous.
        letter = self.sheet.columns[source]
        title = ' '.join(self.headers[source].split())
        return letter if not title or letter == title else f'{letter} · {title}'

    def check_all(self, checked):
        self.columns = set(range(len(self.headers))) if checked else set()
        if self.headers:
            self.headerDataChanged.emit(Qt.Orientation.Horizontal, 0, len(self.headers) - 1)

    def toggle_column(self, column):
        self.columns ^= {column}
        self.headerDataChanged.emit(Qt.Orientation.Horizontal, column, column)

    def apply(self, search):
        query = search.strip().casefold()
        self.beginResetModel()
        self.visible = [row for row in self.rows
                        if all(row[1][col] in allowed for col, allowed in self.filters.items())
                        and (not query or any(query in v.casefold() for v in row[1]))]
        self.endResetModel()

    def markdown(self):
        if not self.visible or not self.columns:
            return ''

        columns = sorted(self.columns)

        def project(cells):
            if len(cells) == len(columns):
                return cells
            return tuple(cells[i] for i in columns)

        return pipe_table([project(self.headers), *(project(cells) for _, cells in self.visible)]) + '\n'

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.visible)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.headers)

    def data(self, index, role=Role.DisplayRole):
        if not index.isValid():
            return None
        if role in (Role.DisplayRole, Role.ToolTipRole):
            return self.visible[index.row()][1][index.column()]
        if role == Role.ForegroundRole and index.column() not in self.columns:
            return QApplication.palette().brush(QPalette.ColorRole.PlaceholderText)

    def headerData(self, section, orientation, role=Role.DisplayRole):
        if orientation == Qt.Orientation.Vertical:
            if role == Role.DisplayRole and section < len(self.visible):
                return str(self.visible[section][0])
            return None
        if not 0 <= section < len(self.headers):
            return None
        if role == Role.CheckStateRole:
            return Check.Checked if section in self.columns else Check.Unchecked
        name = self.headers[section]
        if role == Role.DecorationRole:
            return self._icons[section in self.filters]
        if role == Role.DisplayRole:
            if section in self.filters:
                values = self.filters[section]
                selected = (next(iter(values)) or tr('（空白）')) if len(values) == 1 else str(len(values))
                return f'{name} · {selected}'
            return name
        if role == Role.ToolTipRole:
            return self.column_label(section) + '\n' + tr('勾选要保留的列，点击列名筛选行')


class ExcelHeader(QHeaderView):
    """Keep the checkbox hit area separate from filtering and the resize handle."""
    def __init__(self, parent):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self._pressed = -1
        self.setSectionsClickable(True)
        self.setMinimumSectionSize(76)
        self.setDefaultSectionSize(138)
        self.setStretchLastSection(True)
        self.setDefaultAlignment(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)

    def _indicator(self, section):
        width = self.style().pixelMetric(QStyle.PixelMetric.PM_IndicatorWidth, None, self)
        height = self.style().pixelMetric(QStyle.PixelMetric.PM_IndicatorHeight, None, self)
        return QRect(self.sectionViewportPosition(section) + 9, (self.height() - height) // 2, width, height)

    def sectionSizeFromContents(self, section):
        size = super().sectionSizeFromContents(section)
        size.setWidth(size.width() + self._indicator(section).width() + 10)
        return size

    def paintSection(self, painter, rect, section):
        if not rect.isValid():
            return
        header = QStyleOptionHeader()
        self.initStyleOption(header)
        self.initStyleOptionForIndex(header, section)
        header.rect = rect
        style = self.style()
        painter.save()
        style.drawControl(QStyle.ControlElement.CE_HeaderSection, header, painter, self)
        check = QStyleOptionButton()
        check.initFrom(self)
        check.rect = self._indicator(section)
        checked = self.model().headerData(section, self.orientation(), Role.CheckStateRole) == Check.Checked
        check.state |= QStyle.StateFlag.State_On if checked else QStyle.StateFlag.State_Off
        style.drawPrimitive(QStyle.PrimitiveElement.PE_IndicatorCheckBox, check, painter, self)
        icon_rect = QRect(rect.right() - 22, rect.center().y() - 7, 15, 15)
        header.icon.paint(painter, icon_rect)
        label = rect.adjusted(check.rect.width() + 15, 0, -25, 0)
        font = painter.font()
        font.setBold(checked)
        painter.setFont(font)
        painter.setPen(header.palette.buttonText().color() if checked else header.palette.placeholderText().color())
        painter.drawText(label, self.defaultAlignment(),
                         painter.fontMetrics().elidedText(header.text, Qt.TextElideMode.ElideRight, label.width()))
        painter.restore()

    def _checkbox_at(self, event):
        point = event.position().toPoint()
        section = self.logicalIndexAt(point)
        if section >= 0 and self._indicator(section).adjusted(-4, -6, 4, 6).contains(point):
            return section
        return -1

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = self._checkbox_at(event)
            if self._pressed >= 0:
                event.accept()
                return
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton and self._pressed >= 0:
            section, self._pressed = self._pressed, -1
            if section == self._checkbox_at(event):
                self.model().toggle_column(section)
            event.accept()
            return
        super().mouseReleaseEvent(event)


class ExcelTableView(QTableView):
    def __init__(self, model):
        super().__init__()
        self.setHorizontalHeader(ExcelHeader(self))
        self.setModel(model)
        self.setAlternatingRowColors(True)
        self.setWordWrap(False)
        self.verticalHeader().setMinimumWidth(34)
        self.verticalHeader().setDefaultSectionSize(32)
        self.setCornerButtonEnabled(False)
        self.check_all = QCheckBox(self)
        self.check_all.setToolTip(tr('全选或取消全选所有列'))
        self.check_all.setAccessibleName(self.check_all.toolTip())
        self.check_all.clicked.connect(model.check_all)
        model.headerDataChanged.connect(self._sync_checks)
        model.modelReset.connect(self._sync_checks)
        self._sync_checks()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Space and not event.modifiers() and self.currentIndex().isValid():
            self.model().toggle_column(self.currentIndex().column())
            return
        super().keyPressEvent(event)

    def updateGeometries(self):
        super().updateGeometries()
        if hasattr(self, 'check_all'):
            size = self.check_all.sizeHint()
            x = self.verticalHeader().geometry().center().x() - size.width() // 2
            y = self.horizontalHeader().geometry().center().y() - size.height() // 2
            self.check_all.setGeometry(QRect(x, y, size.width(), size.height()))

    def _sync_checks(self):
        model = self.model()
        self.check_all.setEnabled(bool(model.headers))
        if not model.columns:
            state = Check.Unchecked
        else:
            state = Check.Checked if len(model.columns) == model.columnCount() else Check.PartiallyChecked
        self.check_all.setCheckState(state)
        self.viewport().update()


class _Values(QAbstractListModel):
    """Store distinct values once, including the empty string as a real choice."""
    def __init__(self, values, selected, parent):
        super().__init__(parent)
        self.items = list(values)
        self.matches = self.items
        self.checked = set(self.items if selected is None else selected)

    def search(self, text):
        self.beginResetModel()
        query = text.strip().casefold()
        self.matches = [v for v in self.items if query in v.casefold()] if query else self.items
        self.endResetModel()

    def toggle_all(self, checked):
        if not self.matches:
            return
        if checked:
            self.checked.update(self.matches)
        else:
            self.checked.difference_update(self.matches)
        self.dataChanged.emit(self.index(0), self.index(len(self.matches)-1), [Role.CheckStateRole])

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.matches)

    def data(self, index, role=Role.DisplayRole):
        if not index.isValid():
            return None
        value = self.matches[index.row()]
        if role in (Role.DisplayRole, Role.ToolTipRole):
            return value or tr('（空白）')
        if role == Role.CheckStateRole:
            return Check.Checked if value in self.checked else Check.Unchecked

    def flags(self, index):
        return super().flags(index) | Qt.ItemFlag.ItemIsUserCheckable

    def setData(self, index, value, role=Role.EditRole):
        if not index.isValid() or role != Role.CheckStateRole:
            return False
        item = self.matches[index.row()]
        if Check(value) == Check.Checked:
            self.checked.add(item)
        else:
            self.checked.discard(item)
        self.dataChanged.emit(index, index, [role])
        return True


class _CheckRowDelegate(QStyledItemDelegate):
    """The entire row acts like its checkbox. Keep native keyboard behavior."""
    def editorEvent(self, event, model, option, index):
        if event.type() == QEvent.Type.MouseButtonRelease and event.button() == Qt.MouseButton.LeftButton:
            checked = index.data(Role.CheckStateRole) == Check.Checked
            return model.setData(index, Check.Unchecked if checked else Check.Checked, Role.CheckStateRole)
        return super().editorEvent(event, model, option, index)

    def initStyleOption(self, option, index):
        super().initStyleOption(option, index)
        if not option.state & QStyle.StateFlag.State_KeyboardFocusChange:
            option.state &= ~QStyle.StateFlag.State_HasFocus


class ColumnFilter(QDialog):
    def __init__(self, name, values, selected, parent):
        super().__init__(parent)
        self.setWindowTitle(tr('筛选') + ' · ' + name)
        self.resize(340, 430)
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setClearButtonEnabled(True)
        self.search.setPlaceholderText(tr('搜索列值，只保留匹配项'))
        layout.addWidget(self.search)
        self.values = _Values(sorted(values, key=str.casefold), selected, self)
        self.search.textChanged.connect(self.values.search)
        actions = QHBoxLayout()
        for text, checked in [('全选', True), ('全不选', False)]:
            button = QPushButton(tr(text))
            button.setAutoDefault(False)
            button.clicked.connect(lambda _, flag=checked: self.values.toggle_all(flag))
            actions.addWidget(button)
        actions.addStretch()
        layout.addLayout(actions)
        view = QListView()
        view.setItemDelegate(_CheckRowDelegate(view))
        view.setSelectionMode(QListView.SelectionMode.NoSelection)
        # A pasted cell may span several lines. Only reuse a single row measurement
        # when all distinct values occupy one line.
        view.setUniformItemSizes(not any('\n' in value or '\r' in value for value in self.values.items))
        view.setSpacing(2)
        view.setModel(self.values)
        layout.addWidget(view, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        set_primary(buttons.button(QDialogButtonBox.StandardButton.Ok)).setText(tr('应用筛选'))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def chosen(self):
        return self.values.checked.intersection(self.values.matches)
