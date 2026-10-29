"""File review workflow: local notes, preview overlay and the existing AI runner."""
import json
import os

from PyQt6.QtCore import QObject
from PyQt6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QWidget

from core.documents.markdown_files import read_markdown_file
from core.documents.reviews import DocumentReviewStore, build_review_prompt, review_comments
from ui.markdown_review import PreviewReview
from .ai_requests import run_document_ai


class DocumentReviewController(QObject):
    def __init__(self, page):
        super().__init__(page)
        self.page = page
        self.project = self.path = self.source = self.error = ''
        self.comments = []
        self.view = PreviewReview(page.preview)
        self.view.requested.connect(self.handle_action)
        self.bar = QWidget()
        row = QHBoxLayout(self.bar)
        row.setContentsMargins(0, 0, 0, 0)
        self.mode = QPushButton('评审模式')
        self.mode.setCheckable(True)
        self.mode.setToolTip('开启后点击正文行添加评审意见；关闭后恢复正文编辑')
        self.mode.toggled.connect(self._mode_changed)
        row.addWidget(self.mode)
        self.count = QLabel('0 条意见 · 开启评审模式后点击正文行添加')
        self.count.setObjectName('mutedText')
        row.addWidget(self.count)
        row.addStretch()
        self.sync_state()

    def _mode_changed(self, enabled):
        self.view.set_enabled(enabled)
        self.mode.setText('退出评审' if enabled else '评审模式')
        self.sync_state()

    def load(self, project, path, source):
        self.project, self.path, self.source = project, path, source
        self.error = ''
        try:
            self.comments = review_comments(source, DocumentReviewStore(project).load(path)) if project and path else []
        except (OSError, ValueError) as error:
            self.comments = []
            self.error = str(error)
            self.page._report_ai_status(self.error)
        self.view.set_document(path, source, self.comments)
        self.sync_state()

    def sync_state(self):
        self.mode.setEnabled(bool(self.path))
        hint = '点击正文行添加意见' if self.mode.isChecked() else '开启评审模式后点击正文行添加'
        self.count.setText('评审意见加载失败' if self.error else f'{len(self.comments)} 条意见 · {hint}')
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
                if read_markdown_file(self.path) != self.source:
                    raise ValueError('文件已被外部修改，请先刷新文档；当前输入仍保留')
                if data['action'] == 'add':
                    store.add(self.path, self.source, data['start'], data['end'], data['body'])
                else:
                    store.move(self.path, self.source, data['id'], data['start'], data['end'])
            elif data['action'] == 'delete':
                store.delete(self.path, data['id'])
            else:
                raise ValueError('不支持的评审操作')
            self.view.feedback(request)
            self.load(self.project, self.path, self.source)
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as error:
            self.view.feedback(request, str(error))
            self.page._report_ai_status('评审意见未保存：' + str(error))

    def request_ai(self):
        if not self.path or not self.comments or self.error or self.page.ai_assistant is None:
            return
        project, path = self.project, self.path
        self.page.ai_assistant.request_execution('按评审修改 ' + os.path.basename(path),
            lambda text, permission, options: self.run_ai(project, path, text, permission, options))

    def run_ai(self, project, path, text, permission, options):
        if (project, path) != (self.project, self.path):
            self.page._report_ai_status('当前文件已切换，请重新点击“AI”')
            return
        try:
            before = read_markdown_file(path)
            comments = review_comments(before, DocumentReviewStore(project).load(path))
            prompt = build_review_prompt(path, before, comments, text)
        except (OSError, ValueError) as error:
            self.page._report_ai_status('无法按评审修改：' + str(error))
            return

        def finished(code, error=''):
            if self.page._project_dir != project:
                return
            note = f'《{os.path.basename(path)}》'
            try:
                after = read_markdown_file(path)
                note += ('已更新，请复核；评审意见已保留' if after != before else '未检测到文件修改；评审意见已保留')
            except OSError as problem:
                note += '无法重新读取：' + str(problem)
            if code:
                note += f'（AI 退出码 {code}）'
            if error:
                note += '：' + str(error)
            self.page.refresh_files(keep=self.page._current_file)
            self.page._report_ai_status(note)
        run_document_ai(self.page, prompt, '文档评审修改 · ' + os.path.basename(path), permission, options, finished)
