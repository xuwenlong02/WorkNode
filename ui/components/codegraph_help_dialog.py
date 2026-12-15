"""Application help for the graph workspace, sourced from its Markdown guide."""
from ui.i18n import tr
from pathlib import Path

from ui.widgets.qt import QDialog, QDialogButtonBox, QVBoxLayout, QStyle
from .codegraph_document_view import GraphDocumentView


class CodeGraphHelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('代码知识图谱使用说明'))
        self.resize(900, 720)
        self.setMinimumSize(560, 400)
        layout = QVBoxLayout(self)
        self.view = GraphDocumentView(parent=self)
        self.browser = self.view.browser
        layout.addWidget(self.view, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        close = buttons.button(QDialogButtonBox.StandardButton.Close)
        close.setText(tr('关闭'))
        close.setIcon(self.style().standardIcon(QStyle.StandardPixmap.SP_DialogCloseButton))
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)
        self.refresh()

    def refresh(self):
        path = Path(__file__).resolve().parents[2] / 'docs' / 'codegraph-mcp.md'
        try:
            self.view.set_document(path.read_text(encoding='utf-8'), base=path.parent)
        except OSError:
            self.view.setPlainText('无法读取使用说明，请检查文件：\n' + str(path))
