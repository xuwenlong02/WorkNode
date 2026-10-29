"""Small text tables for arguments, environment variables and request headers."""
from PyQt6.QtWidgets import QAbstractItemView, QHBoxLayout, QHeaderView, QPushButton, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget


class McpValueEditor(QWidget):
    def __init__(self, columns, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(4)
        self.table = QTableWidget(0,len(columns))
        self.table.setHorizontalHeaderLabels(columns)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.verticalHeader().hide()
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setMinimumHeight(80)
        self.table.setMaximumHeight(140)
        layout.addWidget(self.table)
        buttons = QHBoxLayout()
        for text, callback in (('添加一行', self.add_row), ('删除选中行', self.remove_row)):
            button = QPushButton(text)
            button.setAutoDefault(False)
            button.clicked.connect(callback)
            buttons.addWidget(button)
        buttons.addStretch()
        layout.addLayout(buttons)

    def add_row(self):
        row = self.table.rowCount()
        self.table.insertRow(row)
        for column in range(self.table.columnCount()):
            self.table.setItem(row,column,QTableWidgetItem(''))
        self.table.setCurrentCell(row,0)
        self.table.editItem(self.table.item(row,0))

    def remove_row(self):
        if self.table.currentRow() >= 0:
            self.table.removeRow(self.table.currentRow())

    def set_rows(self, rows):
        self.table.setRowCount(0)
        for values in rows:
            row = self.table.rowCount()
            self.table.insertRow(row)
            for column,value in enumerate(values):
                self.table.setItem(row,column,QTableWidgetItem(str(value)))

    def rows(self):
        return [[self.table.item(row,column).text() if self.table.item(row,column) else ''
                 for column in range(self.table.columnCount())] for row in range(self.table.rowCount())]

    def mapping(self):
        result = {}
        for key,value in self.rows():
            key = key.strip()
            if not key and not value:
                continue
            if not key or key in result:
                raise ValueError('参数名称不能为空或重复：' + key)
            result[key] = value
        return result
