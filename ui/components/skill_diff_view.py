"""Collapsible side-by-side skill review with expandable unchanged regions."""
from ui.i18n import tr
from math import ceil

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QTextLength, QTextOption, QTextTable
from ui.widgets.qt import QFrame, QHBoxLayout, QLabel, QTextBrowser, QToolButton, QVBoxLayout

from core.skill_diff import comparison_rows, comparison_html


class ExpandingDiffBrowser(QTextBrowser):
    """Size to the laid-out document; the containing page owns scrolling."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._resize_timer = QTimer(self)
        self._resize_timer.setSingleShot(True)
        self._resize_timer.timeout.connect(self._fit_document)
        self.document().documentLayout().documentSizeChanged.connect(self._schedule_fit)
        self._schedule_fit()

    def _schedule_fit(self, *_):
        self._resize_timer.start(0)

    def _fit_document(self):
        height = ceil(self.document().size().height()) + 2 * self.frameWidth() + 2
        if self.minimumHeight() != height or self.maximumHeight() != height:
            self.setFixedHeight(height)
        self.verticalScrollBar().setValue(0)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._schedule_fit()

    def showEvent(self, event):
        super().showEvent(event)
        self._schedule_fit()

    def wheelEvent(self, event):
        event.ignore()  # Let the outer scroll area handle the wheel.


class SkillDiffView(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows = []
        self._expanded = set()
        self._identity = None
        self.setStyleSheet('SkillDiffView { border:1px solid #d0d7de; border-radius:6px; }')
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        header = QHBoxLayout()
        header.setContentsMargins(8, 6, 8, 6)
        self.toggle = QToolButton()
        self.toggle.setCheckable(True)
        self.toggle.setChecked(True)
        self.toggle.setArrowType(Qt.ArrowType.DownArrow)
        self.toggle.setToolTip(tr('折叠 / 展开文件差异'))
        self.toggle.setAccessibleName(tr('折叠或展开文件差异'))
        self.toggle.toggled.connect(self._toggle)
        header.addWidget(self.toggle)
        self.path_label = QLabel()
        self.path_label.setTextFormat(Qt.TextFormat.PlainText)
        self.path_label.setWordWrap(True)
        self.path_label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        header.addWidget(self.path_label, 1)
        self.stats = QLabel()
        header.addWidget(self.stats)
        box.addLayout(header)
        self.browser = ExpandingDiffBrowser()
        self.browser.setOpenLinks(False)
        self.browser.setOpenExternalLinks(False)
        self.browser.setFrameShape(QFrame.Shape.NoFrame)
        option = self.browser.document().defaultTextOption()
        option.setWrapMode(QTextOption.WrapMode.WrapAtWordBoundaryOrAnywhere)
        self.browser.document().setDefaultTextOption(option)
        self.browser.anchorClicked.connect(self._expand)
        box.addWidget(self.browser)

    def set_comparison(self, source, span, replacement, filename):
        identity = (source, span, filename)
        if identity != self._identity:
            self._expanded.clear()
            self._identity = identity
        self.path_label.setText(filename)
        if span is None:
            self._rows = []
            self.stats.clear()
            self.browser.setPlainText('原文未唯一定位，无法生成可应用的差异。')
            return
        start, end = span
        updated = source[:start] + replacement + source[end:]
        self._rows, added, removed = comparison_rows(source, updated)
        self.stats.setText(f'<span style="color:#1a7f37">+{added}</span> '
                           f'<span style="color:#cf222e">−{removed}</span>')
        self._render()

    def _render(self):
        self.browser.setHtml(comparison_html(self._rows, self._expanded))
        # Qt's HTML importer can distribute merged header widths equally across
        # all four columns. Set explicit constraints to keep number gutters narrow.
        for frame in self.browser.document().rootFrame().childFrames():
            if isinstance(frame, QTextTable):
                fmt = frame.format()
                fmt.setColumnWidthConstraints([
                    QTextLength(QTextLength.Type.PercentageLength, width)
                    for width in (5, 45, 5, 45)
                ])
                frame.setFormat(fmt)

    def _expand(self, url):
        if url.scheme() != 'gap':
            return
        key = url.path()
        if key in self._expanded:
            self._expanded.remove(key)
        else:
            self._expanded.add(key)
        self._render()

    def _toggle(self, opened):
        self.toggle.setArrowType(Qt.ArrowType.DownArrow if opened else Qt.ArrowType.RightArrow)
        self.browser.setVisible(opened)

    def toPlainText(self):
        return self.browser.toPlainText()
