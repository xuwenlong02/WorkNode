"""Optional local review notes and their preview overlay, independent of AI dispatch."""
from ui.i18n import tr
import json

from PyQt6.QtCore import QObject, pyqtSignal
from ui.widgets.qt import QHBoxLayout, QLabel, QPushButton, QWidget

from core.documents.markdown_files import read_markdown_file
from core.documents.reviews import DocumentReviewStore, review_comments, unresolved_comments
from ui.markdown_review import PreviewReview
from .review_workspace import jump_location


class DocumentReviewController(QObject):
    changed = pyqtSignal(str)
    document_changed = pyqtSignal(str)
    status_changed = pyqtSignal()   # 「为什么点不了」变了（见 problem）：hub 据此刷新右侧列表上方的提示

    def __init__(self, page):
        super().__init__(page)
        self.page = page
        self.project = self.path = self.source = self.error = ''
        self.comments = []
        self.intermediate = False  # source 是否为 Office 中间副本（见 load）
        self.view = PreviewReview(page.preview)
        self.view.requested.connect(self.handle_action)
        # 评审模式开着却没在页面上生效（页面没就绪 / 脚本出错 / 文档没有可定位的段落）
        # 不能只表现为「点了没反应」：原因显示出来（本页评审条；hub 里评审条是藏着的，
        # 改显示在右侧评审列表上方，见 problem），并落到 .worknode/logs/review-overlay.log
        self.view.status_changed.connect(self._overlay_changed)
        # 切到「📎 文件」「✨ AI 输出」等标签后正文点不了：提示要跟着换
        tabs = getattr(page, 'tabs', None)
        if tabs is not None:
            tabs.currentChanged.connect(lambda _index: self._overlay_changed())
        self.bar = QWidget()
        row = QHBoxLayout(self.bar)
        row.setContentsMargins(0, 0, 0, 0)
        self.mode = QPushButton(tr('评审模式'))
        self.mode.setCheckable(True)
        self.mode.setToolTip(tr('开启后点击或框选正文添加评审意见；点哪里就评审哪里。'
                             '正开着意见框时点别处会在那里新建；要合并多段先点意见框里的「扩大范围」。关闭后恢复正文编辑'))
        self.mode.toggled.connect(self._mode_changed)
        row.addWidget(self.mode)
        self.count = QLabel(tr('0 条意见 · 开启评审模式后点击正文或框选文字添加'))
        self.count.setObjectName('mutedText')
        row.addWidget(self.count)
        row.addStretch()
        self.sync_state()

    def _mode_changed(self, enabled):
        self.view.set_enabled(enabled)
        self.mode.setText(tr('退出评审') if enabled else tr('评审模式'))
        self.sync_state()

    def locate(self, note):
        """把文档滚到这条评审的位置（右侧评审列表点击跳转）。"""
        location = jump_location(note)
        if location:
            self.view.locate(location)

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

    @property
    def problem(self):
        """评审模式开着却没法在正文上点击的原因（一句话）；能评审返回 None。

        三类：用户没停在可评审的那一页（Office 文档打开时停在「📎 文件」编辑页，评审
        只能点「📄 文档」页里的渲染）；本页自己的原因（页面的 ``review_blocker()``，目前
        没有页面实现它——原「按模板生成」页 2026-12-08 已去掉）；或评审模式没在那一页生效（页面
        还在加载、脚本出错、没有能定位到源码的段落，见 PreviewReview.problem）。
        """
        if not self.mode.isChecked():
            return None
        tabs = getattr(self.page, 'tabs', None)
        # 还没有可评审的文档（没选文件、PDF、Office 的评审副本还没生成）时不指路：那一页上没东西可点
        if tabs is not None and self.path and tabs.currentWidget() is not self.page.preview:
            title = tabs.tabText(tabs.indexOf(self.page.preview)) or '文档'
            return '评审要点「' + title + '」页里的正文；现在停在「' + tabs.tabText(tabs.currentIndex()) + '」页'
        blocker = getattr(self.page, 'review_blocker', None)
        if blocker is not None and blocker():
            return blocker()
        reason = self.view.problem
        return '评审模式还没有在文档上生效：' + reason if reason else None

    def _overlay_changed(self):
        self.sync_state()
        self.status_changed.emit()

    def sync_state(self):
        self.mode.setEnabled(bool(self.path))
        reviewing = self.mode.isChecked()
        hint = '点哪里就评审哪里，框选可精确到行' if reviewing else '开启评审模式后点击正文添加意见'
        problem = self.problem
        if self.error:
            text = '评审意见加载失败'
        elif problem:
            text = '⚠ ' + problem
        else:
            text = f'{len(self.comments)} 条意见 · {len(unresolved_comments(self.comments))} 条待分析 · {hint}'
        self.count.setText(text)
        self.count.setToolTip(self.error or problem or '')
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
