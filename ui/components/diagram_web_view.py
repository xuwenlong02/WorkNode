"""Keep browser context actions while making the offline diagram gallery discoverable."""
from ui.i18n import tr
from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWebEngineWidgets import QWebEngineView


class DiagramWebView(QWebEngineView):
    examples_requested = pyqtSignal()
    diagram_examples_enabled = True

    def contextMenuEvent(self,event):
        if not self.diagram_examples_enabled:
            return super().contextMenuEvent(event)
        menu = self.createStandardContextMenu()
        menu.addSeparator()
        examples = menu.addAction(tr('图表图例（示意图 / 框架图）…'))
        chosen = menu.exec(event.globalPos())
        if chosen is examples:
            self.examples_requested.emit()
        menu.deleteLater()
