"""Browse real, offline-rendered diagram examples instead of textual box drawings."""
from ui.i18n import tr
import math

from PyQt6.QtCore import Qt,QRect,QTimer
from PyQt6 import sip
from ui.widgets.buttons import set_primary
from ui.widgets.qt import (QApplication,QDialog,QHBoxLayout,QLabel,QListWidget,QListWidgetItem,
    QPlainTextEdit,QPushButton,QSplitter,QTabWidget,QVBoxLayout,QWidget)

from core.markdown.diagram_examples import EXAMPLES
from ui.widgets.theme import bind_markdown_preview_theme
from ui.widgets.described_item_delegate import configure_described_list


def default_preview():
    from ui.widgets.markdown_preview import MarkdownPreview
    return MarkdownPreview()


class DiagramExamplesDialog(QDialog):
    def __init__(self,parent=None,*,can_insert=False,preview_factory=default_preview):
        super().__init__(parent)
        self.selected_markdown = ''
        self.example = None
        self._selection_revision = 0
        self.setWindowTitle(tr('图表图例 · 示意图与框架图'))
        self.resize(1120,790)
        self.setMinimumSize(900,650)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18,16,18,16)
        title = QLabel(tr('选择图例，直接看到图形'))
        title.setObjectName('pickerTitle')
        layout.addWidget(title)
        note = QLabel(tr('设备图标、连接方式、协议标注和框架分层均可表达。复制或插入后，修改 Mermaid 源码即可调整内容。'))
        note.setWordWrap(True)
        note.setObjectName('mutedText')
        layout.addWidget(note)
        body = QSplitter(Qt.Orientation.Horizontal)
        self.examples = QListWidget()
        self.examples.setObjectName('diagramExamplesList')
        configure_described_list(self.examples,description_role=Qt.ItemDataRole.UserRole+1)
        self.examples.setMinimumWidth(205)
        for example in EXAMPLES:
            item = QListWidgetItem(example.title)
            item.setData(Qt.ItemDataRole.UserRole,example)
            item.setData(Qt.ItemDataRole.UserRole+1,example.category)
            item.setToolTip(example.description)
            self.examples.addItem(item)
        body.addWidget(self.examples)
        right = QWidget()
        content = QVBoxLayout(right)
        content.setContentsMargins(12,0,0,0)
        self.description = QLabel()
        self.description.setTextFormat(Qt.TextFormat.PlainText)
        self.description.setWordWrap(True)
        content.addWidget(self.description)
        self.tabs = QTabWidget()
        self.preview = preview_factory()
        if hasattr(self.preview,'web'):
            self.preview.web.diagram_examples_enabled = False
        bind_markdown_preview_theme(self.preview)
        self.tabs.addTab(self.preview,tr('图例预览'))
        self.source = QPlainTextEdit()
        self.source.setReadOnly(True)
        self.tabs.addTab(self.source,tr('Mermaid 源码'))
        content.addWidget(self.tabs,1)
        body.addWidget(right)
        body.setStretchFactor(1,1)
        body.setSizes([220,850])
        layout.addWidget(body,1)
        self.status = QLabel(tr('可编辑正文右键 → 插入图表 / 示意图；插入后双击图形，可修改设备、连线和协议文字。'))
        self.status.setWordWrap(True)
        self.status.setObjectName('mutedText')
        layout.addWidget(self.status)
        row = QHBoxLayout()
        self.copy_image_button = QPushButton(tr('复制图片'))
        self.copy_image_button.clicked.connect(self.copy_image)
        row.addWidget(self.copy_image_button)
        self.copy_source_button = QPushButton(tr('复制图表源码'))
        self.copy_source_button.clicked.connect(self.copy_source)
        row.addWidget(self.copy_source_button)
        row.addStretch()
        close = QPushButton(tr('关闭'))
        close.clicked.connect(self.reject)
        row.addWidget(close)
        self.insert_button = QPushButton(tr('插入图表'))
        set_primary(self.insert_button)
        self.insert_button.setVisible(can_insert)
        self.insert_button.clicked.connect(self.insert)
        row.addWidget(self.insert_button)
        layout.addLayout(row)
        self.examples.currentRowChanged.connect(self.select)
        self.examples.setCurrentRow(0)

    def select(self,index):
        if index<0:
            return
        self._selection_revision += 1
        self.example = self.examples.item(index).data(Qt.ItemDataRole.UserRole)
        self.description.setText(self.example.description)
        self.source.setPlainText(self.example.markdown)
        self.preview.set_markdown(self.example.markdown)
        self.tabs.setCurrentIndex(0)

    def copy_source(self):
        QApplication.clipboard().setText(self.example.markdown)
        self.status.setText(tr('已复制完整 mermaid 围栏，可粘贴到 Markdown 文档中显示图形。'))

    def copy_image(self):
        web = getattr(self.preview,'web',None)
        if web is None:
            return
        self.tabs.setCurrentIndex(0)
        selected = self._selection_revision
        def copied(rect):
            if sip.isdeleted(self) or selected!=self._selection_revision:
                return
            if not rect or rect['height']<=0:
                self.status.setText(tr('图表仍在渲染，请看到图形后再复制。'))
                return
            area = QRect(math.floor(rect['x']),math.floor(rect['y']),math.ceil(rect['width']),math.ceil(rect['height']))
            if not web.rect().contains(area):
                self.status.setText(tr('当前图形超出可见区域，请扩大窗口后再复制；也可复制图表源码。'))
                return
            def capture():
                if sip.isdeleted(self) or selected!=self._selection_revision:
                    return
                QApplication.clipboard().setPixmap(web.grab(area))
                self.status.setText(tr('图表图片已复制，可粘贴到文档或聊天中。'))
            # Mermaid resolves before Chromium's compositor has painted the SVG.
            # Give that frame time to reach WebEngine before copying its pixels.
            QTimer.singleShot(180,capture)
        web.page().runJavaScript("(() => { const svg=document.querySelector('.wb-mermaid svg'); if(!svg)return null; "
            "const r=svg.getBoundingClientRect(); return {x:r.x,y:r.y,width:r.width,height:r.height}; })()",copied)

    def insert(self):
        self.selected_markdown = self.example.markdown
        self.accept()
