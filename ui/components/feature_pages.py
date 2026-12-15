"""Reusable card home and persistent, lazily constructed feature tabs."""
from ui.i18n import bind, language, tr
from PyQt6.QtCore import Qt
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QGridLayout,
    QLabel, QPushButton, QTabWidget, QScrollArea, QFrame)


class FeaturePages(QWidget):
    def __init__(self, title, description, parent=None):
        super().__init__(parent)
        self.workspace = ''
        self.pages = {}
        self.cards = {}
        self._features = {}
        self._previous = None
        layout = QVBoxLayout(self)
        self.header = QFrame()
        self.header.setObjectName('featureHeader')
        header = QHBoxLayout(self.header)
        header.setContentsMargins(16, 12, 16, 12)
        header.setSpacing(14)
        self.back_button = bind(QPushButton(), '← 返回首页')
        self.back_button.setObjectName('featureBack')
        self.back_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self.back_button.setMinimumHeight(36)
        self.back_button.clicked.connect(self.return_home)
        self.back_button.setVisible(False)
        header.addWidget(self.back_button)
        self.heading = bind(QLabel(), title)
        self.heading.setObjectName('pageTitle')
        header.addWidget(self.heading)
        header.addStretch()
        self.header_actions = QHBoxLayout()
        self.header_actions.setContentsMargins(0, 0, 0, 0)
        header.addLayout(self.header_actions)
        layout.addWidget(self.header)
        self.tabs = QTabWidget()
        self.home = QWidget()
        home_layout = QVBoxLayout(self.home)
        introduction = bind(QLabel(), description)
        introduction.setWordWrap(True)
        home_layout.addWidget(introduction)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.Shape.NoFrame)
        content = QWidget()
        cards_layout = QVBoxLayout(content)
        self.card_grid = QGridLayout()
        self.card_grid.setSpacing(16)
        cards_layout.addLayout(self.card_grid)
        cards_layout.addStretch()
        scroll.setWidget(content)
        home_layout.addWidget(scroll, 1)
        self.tabs.addTab(self.home, tr('首页'))
        self.tabs.currentChanged.connect(self._tab_changed)
        layout.addWidget(self.tabs, 1)
        language.changed.connect(self._retranslate)

    def _retranslate(self):
        self.tabs.setTabText(0, tr('首页'))
        for key, page in self.pages.items():
            self.tabs.setTabText(self.tabs.indexOf(page), tr(self._features[key][0]))

    def register_feature(self, feature_id, title, description, factory):
        if feature_id in self._features or not callable(factory):
            raise ValueError('无效或重复的功能：' + feature_id)
        self._features[feature_id] = (title, factory)
        card = QPushButton()
        card.setObjectName('featureCard')
        card.setCursor(Qt.CursorShape.PointingHandCursor)
        card.setMinimumSize(250, 136)
        bind(card, title, 'accessibleName')
        bind(card, description, 'toolTip')
        card.setStyleSheet('QPushButton#featureCard {text-align:left; border-radius:10px;}')
        column = QVBoxLayout(card)
        column.setContentsMargins(22, 18, 22, 18)
        name = bind(QLabel(), title + '  →')
        name.setStyleSheet('font-size:16px; font-weight:600; background:transparent;')
        detail = bind(QLabel(), description)
        detail.setWordWrap(True)
        detail.setStyleSheet('background:transparent;')
        for label in (name, detail):
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
            column.addWidget(label)
        card.clicked.connect(lambda _=False: self.open_feature(feature_id))
        index = len(self.cards)
        self.card_grid.addWidget(card, index // 2, index % 2)
        self.card_grid.setColumnStretch(0, 1)
        self.card_grid.setColumnStretch(1, 1)
        self.cards[feature_id] = card

    def open_feature(self, feature_id):
        if feature_id not in self.pages:
            title, factory = self._features[feature_id]
            page = factory(self.tabs)
            if not isinstance(page, QWidget):
                raise TypeError('功能 factory 必须返回 QWidget')
            self.pages[feature_id] = page
            if hasattr(page, 'set_workspace'):
                page.set_workspace(self.workspace)
            self.tabs.addTab(page, tr(title))
        page = self.pages[feature_id]
        self.tabs.setCurrentWidget(page)
        return page

    def _tab_changed(self, index):
        current = self.tabs.widget(index)
        if self._previous is not None and self._previous is not current and hasattr(self._previous, 'on_leave'):
            self._previous.on_leave()
        self._previous = current
        self.back_button.setVisible(index > 0)
        if current is not self.home and hasattr(current, 'on_show'):
            current.on_show()

    def return_home(self):
        self.tabs.setCurrentWidget(self.home)

    def set_workspace(self, path):
        self.workspace = str(path or '')
        for page in self.pages.values():
            if hasattr(page, 'set_workspace'):
                page.set_workspace(self.workspace)

    def on_show(self):
        current = self.tabs.currentWidget()
        if current is not self.home and hasattr(current, 'on_show'):
            current.on_show()

    def on_leave(self):
        current = self.tabs.currentWidget()
        if current is not self.home and hasattr(current, 'on_leave'):
            current.on_leave()

    def close_workspace(self, path):
        for page in self.pages.values():
            if hasattr(page, 'close_workspace'):
                page.close_workspace(path)
        if self.workspace == str(path):
            self.set_workspace('')

    def shutdown(self):
        results = [page.shutdown() for page in self.pages.values() if hasattr(page, 'shutdown')]
        return all(result is not False for result in results)
