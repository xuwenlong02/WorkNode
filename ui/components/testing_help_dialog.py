"""应用内批量测试使用说明，与 docs 中的文档共用内容。"""

from ui.i18n import tr
from pathlib import Path

from ui.widgets.qt import QDialog, QDialogButtonBox, QTextBrowser, QVBoxLayout


class TestingHelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("批量测试与人工验收使用说明"))
        self.resize(860, 680)
        self.setMinimumSize(560, 400)
        layout = QVBoxLayout(self)
        self.browser = QTextBrowser(self)
        self.browser.setOpenExternalLinks(True)
        self.browser.document().setDocumentMargin(20)
        layout.addWidget(self.browser)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Close, self)
        buttons.rejected.connect(self.close)
        layout.addWidget(buttons)

    def refresh(self):
        path = Path(__file__).resolve().parents[2] / "docs" / "human-testing.md"
        try:
            self.browser.setMarkdown(path.read_text(encoding="utf-8"))
        except OSError:
            self.browser.setPlainText(f"无法读取使用说明，请检查文件是否存在：\n{path}")
