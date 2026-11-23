"""Optional local review notes and their preview overlay, independent of AI dispatch."""
import json

from PyQt6.QtCore import QObject, pyqtSignal
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from core.documents.markdown_files import read_markdown_file
from core.documents.reviews import DocumentReviewStore, review_comments, unresolved_comments
from ui.markdown_review import PreviewReview


class DocumentReviewController(QObject):
    changed = pyqtSignal(str)
    document_changed = pyqtSignal(str)

    def __init__(self, page):
        super().__init__(page)
        self.page = page
        self.project = self.path = self.source = self.error = ''
        self.comments = []
        self.intermediate = False  # source 是否为 Office 中间副本（见 load）
        self.view = PreviewReview(page.preview)
        self.view.requested.connect(self.handle_action)
        self.bar = QWidget()
        row = QHBoxLayout(self.bar)
        row.setContentsMargins(0, 0, 0, 0)
        self.mode = QPushButton('评审模式')
        self.mode.setCheckable(True)
        self.mode.setToolTip('开启后点击正文添加评审意见，意见框打开时可继续点击扩大范围；关闭后恢复正文编辑')
        self.mode.toggled.connect(self._mode_changed)
        row.addWidget(self.mode)
        self.count = QLabel('0 条意见 · 开启评审模式后点击正文或框选文字添加')
        self.count.setObjectName('mutedText')
        row.addWidget(self.count)
        row.addStretch()
        self.sync_state()

    def _mode_changed(self, enabled):
        self.view.set_enabled(enabled)
        self.mode.setText('退出评审' if enabled else '评审模式')
        self.sync_state()

    def load(self, project, path, source, *, intermediate=None):
        """载入评审上下文。

        intermediate：source 是否为 Office 文档的中间副本（锚点文本指向副本而非
        源文件原文）。None = 保持上次值（panel 重载同文档时用）；显式 True/False
        由文档页各打开路径传入。中间副本模式下 add/move 跳过「源文件原文比对」
        守卫（Office 是二进制，锚点漂移由 exact 文本重定位兜底）。
        """
        self.project, self.path, self.source = project, path, source
        if intermediate is not None:
            self.intermediate = bool(intermediate)
        self.error = ''
        try:
            self.comments = review_comments(source, DocumentReviewStore(project).load(path)) if project and path else []
        except (OSError, ValueError) as error:
            self.comments = []
            self.error = str(error)
            self.page._report_ai_status(self.error)
        self.view.set_document(path, source, self.comments)
        self.sync_state()
        self.document_changed.emit(path)

    def sync_state(self):
        self.mode.setEnabled(bool(self.path))
        hint = '点击正文添加意见，可继续点击扩大范围' if self.mode.isChecked() else '开启评审模式后点击正文添加意见'
        self.count.setText('评审意见加载失败' if self.error else f'{len(self.comments)} 条意见 · {len(unresolved_comments(self.comments))} 条待分析 · {hint}')
        self.count.setToolTip(self.error)
        self.page._sync_ai_action()

    def handle_action(self, payload):
        request = ''
        try:
            data = json.loads(payload)
            request = data.get('request', '')
            if data.get('token') != self.view.token or not self.project or not self.path:
                raise ValueError('文档已切换，请在当前文档重新添加意见')
            store = DocumentReviewStore(self.project)
            if data['action'] in ('add', 'move'):
                if not self.intermediate and read_markdown_file(self.path) != self.source:
                    raise ValueError('文件已被外部修改，请先刷新文档；当前输入仍保留')
                if data['action'] == 'add':
                    store.add(self.path, self.source, data['start'], data['end'], data['body'])
                else:
                    store.move(self.path, self.source, data['id'], data['start'], data['end'])
            elif data['action'] == 'delete':
                store.delete(self.path, data['id'])
            elif data['action'] == 'status':
                store.set_status(self.path, data['id'], data['status'])
            else:
                raise ValueError('不支持的评审操作')
            self.view.feedback(request)
            self.load(self.project, self.path, self.source)
            self.changed.emit(self.project)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            self.view.feedback(request, str(error))
            self.page._report_ai_status('评审意见未保存：' + str(error))
