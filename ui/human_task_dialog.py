"""Human workbench: evidence, external materials, durable drafts and explicit results."""
from ui.i18n import tr
import json
from pathlib import Path
from urllib.parse import urlsplit

from PyQt6.QtCore import Qt, QTimer, QUrl
from PyQt6.QtGui import QDesktopServices
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QDialog, QVBoxLayout, QHBoxLayout, QSplitter, QListWidget,
    QWidget, QLabel, QPushButton, QPlainTextEdit, QMessageBox, QScrollArea, QCheckBox)

from core.ai_module import pending_questions as store
from core.ai_module.human_tasks import items_for, validate_answer
from core.documents.text_files import read_text_file
from ui.widgets.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links, set_preview_document
from ui.pending_card_analysis import analysis_markdown


class CardAnalysisDialog(QDialog):
    def __init__(self, project_dir, qid, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr('AI 处理过程与结论'))
        self.resize(1000, 760)
        layout = QVBoxLayout(self)
        bar = QHBoxLayout()
        automatic = QCheckBox(tr('自动刷新'))
        automatic.setChecked(True)
        bar.addWidget(automatic)
        bar.addStretch()
        reload_button = QPushButton(tr('刷新'))
        bar.addWidget(reload_button)
        layout.addLayout(bar)
        self.preview = MarkdownPreview(self)
        bind_preview_links(self.preview)
        self.preview.set_project_path(project_dir)
        layout.addWidget(self.preview)
        self._last = None
        def refresh(force=False):
            if not self.isVisible() and self._last is not None:
                return
            if not force and not automatic.isChecked():
                return
            text = analysis_markdown(project_dir, qid)
            if text != self._last:
                if self._last is None:
                    self.preview.set_markdown(text)
                else:
                    self.preview.web.page().runJavaScript('window.scrollY',
                        lambda position, text=text: self.preview.set_markdown(text, restore_scroll=position or 0))
                self._last = text
        reload_button.clicked.connect(lambda: refresh(True))
        self.timer = QTimer(self)
        self.timer.timeout.connect(refresh)
        self.timer.start(2000)
        refresh()


def resource_url(project_dir, resource):
    location = resource['location']
    if resource['kind'] in ('url', 'branch'):
        parsed = urlsplit(location)
        if parsed.scheme not in ('https', 'http') or not parsed.hostname:
            raise ValueError('在线材料需要完整的 http(s) 地址')
        return QUrl(location)
    path = Path(location)
    if not path.is_absolute():
        path = Path(project_dir) / path
    if not path.is_file():
        raise ValueError(f'文件不存在：{path}')
    if path.suffix.lower() not in {'.xlsx', '.xls', '.xlsm', '.ods', '.csv', '.md', '.txt', '.pdf', '.docx', '.doc', '.png', '.jpg', '.jpeg', '.webp'}:
        raise ValueError('此类文件不支持从人工处理面板启动')
    return QUrl.fromLocalFile(str(path.resolve()))


class HumanTaskDialog(QDialog):
    def __init__(self, project_dir, qid, submit, parent=None):
        super().__init__(parent)
        self.root, self.qid, self.submit = project_dir, qid, submit
        self.record = store.find_pending(project_dir, qid) or {}
        self.items = items_for(self.record)
        self.readonly = self.record.get('status') != 'pending'
        self.results = dict((self.record.get('answer') or {}).get('human_results', {}) if self.readonly
                            else self.record.get('human_draft', {}))
        self.current = -1
        self.draft_timer = QTimer(self)
        self.draft_timer.setSingleShot(True)
        self.draft_timer.setInterval(800)
        self.draft_timer.timeout.connect(self._save_draft)
        self.setWindowTitle(tr('人工处理 · 检查与填写'))
        self.resize(1120, 820)
        layout = QVBoxLayout(self)
        hint = QLabel(tr('提交后保存所有人工结论；仅标明“需要 AI 续办”的事项进入 AI 队列，其余直接完成。'))
        hint.setWordWrap(True)
        layout.addWidget(hint)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        layout.addWidget(splitter, 1)
        self.list = QListWidget()
        splitter.addWidget(self.list)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        right = QWidget()
        scroll.setWidget(right)
        splitter.addWidget(scroll)
        splitter.setSizes([260, 860])
        body = QVBoxLayout(right)
        self.details = MarkdownPreview(self)
        bind_preview_links(self.details)
        self.details.set_project_path(project_dir)
        self.details.setMinimumHeight(310)
        body.addWidget(self.details, 1)
        self.materials = QVBoxLayout()
        body.addLayout(self.materials)
        body.addWidget(QLabel(tr('人工结论（逐项必填）')))
        self.decision = ChoiceBox()
        self.decision.addItems(['请选择结论', '通过', '不通过', '已填写', '无法确认'])
        body.addWidget(self.decision)
        self.content = QPlainTextEdit()
        self.content.setPlaceholderText(tr('填写内容、检查依据或未通过原因；已自行修改文件时，请说明修改位置。'))
        self.content.setMinimumHeight(140)
        body.addWidget(self.content)
        preview_input = QPushButton(tr('预览填写内容（Markdown）'))
        preview_input.clicked.connect(self._preview_input)
        body.addWidget(preview_input)
        self.decision.setEnabled(not self.readonly)
        self.content.setReadOnly(self.readonly)
        bar = QHBoxLayout()
        self.progress = QLabel()
        bar.addWidget(self.progress)
        bar.addStretch()
        analysis = QPushButton(tr('查看AI分析'))
        analysis.clicked.connect(self._analysis)
        bar.addWidget(analysis)
        draft = QPushButton(tr('保存草稿'))
        draft.setEnabled(not self.readonly)
        draft.clicked.connect(self._save_draft)
        bar.addWidget(draft)
        send = QPushButton(tr('提交回答'))
        send.setEnabled(not self.readonly)
        send.clicked.connect(self._submit)
        bar.addWidget(send)
        layout.addLayout(bar)
        for item in self.items:
            self.list.addItem(item['title'])
        self.list.currentRowChanged.connect(self._select)
        self.list.setCurrentRow(0)
        self.decision.currentIndexChanged.connect(self._edited)
        self.content.textChanged.connect(self._edited)
        self._refresh_progress()

    def _key(self, item):
        return f"{item['question_index']}:{item['id']}"

    def _capture(self):
        if self.current >= 0 and not self.readonly:
            self.results[self._key(self.items[self.current])] = {
                'decision': self.decision.currentText() if self.decision.currentIndex() else '',
                'content': self.content.toPlainText()}

    def _edited(self, *_):
        self._capture()
        self._refresh_progress()
        if not self.readonly:
            self.draft_timer.start()

    def _refresh_progress(self):
        done = 0
        for index, item in enumerate(self.items):
            result = self.results.get(self._key(item), {})
            valid = bool(result.get('decision')) and (bool(str(result.get('content', '')).strip())
                or not (item.get('input_required') or result.get('decision') in ('不通过', '无法确认', '已填写')))
            done += valid
            self.list.item(index).setText(('✓ ' if valid else '○ ') + item['title'])
        self.progress.setText(f'已填写 {done} / {len(self.items)} 项')

    def _select(self, index):
        self._capture()
        self.current = index
        if index < 0:
            return
        item = self.items[index]
        self.details.set_markdown(f"# {item['title']}\n\n## 为什么需要人工\n{item['human_reason']}\n\n"
            f"## AI 已检查\n{item['ai_checked']}\n\n## 操作与验收\n{item['instructions']}\n\n"
            f"## 提交后处理\n" + (f"需要 AI 续办：{item.get('follow_up', '')}" if item.get('needs_ai_followup') is True
                                     else '仅保存人工结论，直接完成，不交给 AI。'))
        while self.materials.count():
            widget = self.materials.takeAt(0).widget()
            if widget:
                widget.deleteLater()
        resources = list(item.get('resources', []))
        question = self.record['questions'][item['question_index']]
        images = list(question.get('images', [])) + list(self.record.get('images', []))
        images += [step['image'] for step in (question.get('test_case') or {}).get('steps', []) if step.get('image')]
        for number, path in enumerate(dict.fromkeys(images), 1):
            resources.append(dict(label=f'截图证据 {number}', kind='file', location=path))
        for resource in resources:
            detail = ' · '.join(str(resource.get(k, '')) for k in ('sheet', 'cell', 'section') if resource.get(k))
            label = QLabel(resource['location'] + ('\n定位：' + detail if detail else ''))
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.materials.addWidget(label)
            button = QPushButton('打开材料：' + resource['label'])
            button.clicked.connect(lambda checked=False, r=resource: self._open(r))
            self.materials.addWidget(button)
        result = self.results.get(self._key(item), {})
        self.decision.blockSignals(True)
        self.content.blockSignals(True)
        self.decision.setCurrentIndex(max(0, self.decision.findText(result.get('decision', ''))))
        self.content.setPlainText(result.get('content', ''))
        self.decision.blockSignals(False)
        self.content.blockSignals(False)

    def _open(self, resource):
        try:
            url = resource_url(self.root, resource)
            if resource['kind'] == 'markdown':
                dialog = QDialog(self)
                dialog.setWindowTitle(resource['label'])
                dialog.resize(950, 720)
                layout = QVBoxLayout(dialog)
                preview = MarkdownPreview(dialog)
                bind_preview_links(preview)
                set_preview_document(preview, url.toLocalFile())
                preview.set_markdown(read_text_file(url.toLocalFile()))
                layout.addWidget(preview)
                edit = QPushButton(tr('使用本地应用打开 / 编辑'))
                edit.clicked.connect(lambda: QDesktopServices.openUrl(url))
                layout.addWidget(edit)
                dialog.show()
            elif not QDesktopServices.openUrl(url):
                raise ValueError('无法打开材料，请检查本地应用或浏览器关联')
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, tr('无法打开材料'), str(exc))

    def _save_draft(self):
        self._capture()
        record = store.find_pending(self.root, self.qid)
        if not self.readonly and record and record.get('status') == 'pending':
            if not store.update_pending(self.root, self.qid, human_draft=self.results):
                QMessageBox.warning(self, tr('保存失败'), tr('草稿未能保存，请检查项目目录。'))

    def reject(self):
        self._save_draft()
        super().reject()

    def _analysis(self):
        from core.analysis_owner import owner_key
        from ui.source_analysis import manager_for
        manager_for(self.root).show(owner_key('card', self.qid))

    def _preview_input(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(tr('填写内容预览'))
        dialog.resize(900, 650)
        layout = QVBoxLayout(dialog)
        preview = MarkdownPreview(dialog)
        bind_preview_links(preview)
        preview.set_project_path(self.root)
        preview.set_markdown(self.content.toPlainText() or '尚未填写内容。')
        layout.addWidget(preview)
        dialog.show()

    def _submit(self):
        self._capture()
        current = store.find_pending(self.root, self.qid)
        if not current or current.get('status') != 'pending' or current.get('questions') != self.record.get('questions'):
            QMessageBox.warning(self, tr('卡片已变化'), tr('请关闭后重新打开，查看最新内容和状态。'))
            return
        answer = {'answered': True, 'human_results': self.results, 'responses': [
            {'question': q.get('question', ''), 'answers': ['见逐项人工结论']} for q in current.get('questions', [])]}
        try:
            validate_answer(current, answer)
        except ValueError as exc:
            QMessageBox.warning(self, tr('尚未填写完整'), str(exc))
            return
        self.submit(self.qid, json.dumps(answer, ensure_ascii=False))
        saved = store.find_pending(self.root, self.qid)
        if saved and saved.get('status') != 'pending':
            self.readonly = True
            self.accept()
        else:
            QMessageBox.warning(self, tr('提交失败'), tr('回答尚未保存，请保留面板并重试。'))
