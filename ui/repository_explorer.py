"""Embedded repository research using the existing composer and AI output view."""
from hashlib import sha256
from pathlib import Path
import threading
import uuid

from PyQt6.QtCore import Qt, QObject, pyqtSignal
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                            QComboBox, QPushButton, QSplitter)

from config.settings import load_settings
from core.ai_module import ai_config
from core.repositories.exploration import RepositoryResearch, evidence_prompt, analysis_options
from core.repositories.sources import SOURCES, create_catalog, settings_tokens
from ui.components.ai_model_catalog import AIModelCatalog
from ui.components.ai_output_tabs import AIOutputTabs
from ui.floating_ai_window import AIComposer
from utils.async_worker import run_cpu


class _Events(QObject):
    progress = pyqtSignal(str, str)


class RepositoryExplorerPage(QWidget):
    log_signal = pyqtSignal(str)

    def __init__(self, parent=None, *, main_window=None, runner=run_cpu,
                 research_factory=RepositoryResearch, preview_factory=None, config_loader=ai_config.load_config):
        super().__init__(parent)
        self.main_window = main_window
        self.workspace = ''
        self.focus = None
        self._runner, self._research_factory, self._config_loader = runner, research_factory, config_loader
        self._run = None
        self._sessions = {}
        self._closed = False
        self._jobs = {}
        self._events = _Events(self)
        self._events.progress.connect(self._progress)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.scope = QComboBox()
        self.scope.addItem('查询所有仓库来源', 'all')
        for key, source in SOURCES.items():
            self.scope.addItem(source.label, key)
        row.addWidget(self.scope)
        self.query = QLineEdit()
        self.query.setPlaceholderText('检索关键词（可选；留空从问题提取）')
        self.query.setClearButtonEnabled(True)
        row.addWidget(self.query, 1)
        self.reset_button = QPushButton('新对话')
        self.reset_button.clicked.connect(self.new_conversation)
        row.addWidget(self.reset_button)
        self.stop_button = QPushButton('停止')
        self.stop_button.clicked.connect(self.cancel)
        row.addWidget(self.stop_button)
        layout.addLayout(row)
        self.context_label = QLabel('输入问题即可查询仓库，也可从仓库详情进入，围绕指定仓库提问。')
        self.context_label.setWordWrap(True)
        self.context_label.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.context_label)
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.output = AIOutputTabs(preview_factory=preview_factory)
        self.splitter.addWidget(self.output)
        self.composer = AIComposer()
        self.composer.setMinimumHeight(300)
        self.composer.title_label.setText('仓库 AI 问答与探索')
        self.composer.subtitle.setText('发送后先检索仓库与 README，再基于实际资料分析。')
        self.composer.session_card.hide()
        self.composer.main_widget.layout().setContentsMargins(12, 8, 12, 8)
        self.composer.main_widget.layout().setSpacing(6)
        for widget in (self.composer.title_label, self.composer.subtitle, self.composer.context_caption,
                       self.composer._provider_note, self.composer.use_task_cb, self.composer.use_task_list_cb,
                       self.composer.codegraph_cb, self.composer.spec_review_cb,
                       self.composer._skills_btn, self.composer._tools_btn,
                       self.composer._choice_groups[self.composer._perm_btn]):
            widget.hide()
        self.composer.ai_prompt.setMinimumHeight(90)
        self.composer.ai_prompt.setMaximumHeight(110)
        self.composer.ai_prompt.setPlaceholderText('例如：查询适合 Flutter 的动画库，比较功能、接入方法和适用场景。')
        self.composer.default_btn.clicked.disconnect()
        self.composer.default_btn.clicked.connect(lambda: self.composer.set_text(
            '查询跨平台应用的性能分析工具，比较功能、接入方式和适用场景，并引用仓库资料。'))
        self.composer.long_paste.connect(self.composer.insert_at_cursor)
        self.composer.execute_requested.connect(self.send)
        self.splitter.addWidget(self.composer)
        self.splitter.setSizes([520, 340])
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        layout.addWidget(self.splitter, 1)
        self.status = QLabel('就绪 · 沿用当前项目的 AI 配置；未打开项目时使用应用默认配置。')
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        self._models = AIModelCatalog(self, view=self.composer)
        self.composer.provider_changed.connect(lambda _: self._models.refresh())
        self.composer.model_refresh_requested.connect(lambda: self._models.refresh(force=True))
        self._set_busy(False)

    def _root(self):
        identity = sha256(self.workspace.encode()).hexdigest()[:16]
        from config.runtime_paths import state_dir
        root = state_dir() / 'repository-exploration' / identity
        root.mkdir(parents=True, exist_ok=True)
        return str(root)

    def on_show(self):
        if not self._closed:
            config = self._config_loader(self.workspace or self._root())
            self.composer.set_model_choices(config.model, [], config.effort)
            self._models.set_context(self.workspace or self._root(), config)
            self.composer.set_preset_choices(ai_config.preset_choices())

    def set_workspace(self, path):
        path = str(path or '')
        if self.workspace == path:
            return
        self.cancel()
        self.workspace = path
        self._sessions.clear()
        self.focus = None
        self.output.clear()
        self.context_label.setText('输入问题即可查询仓库，也可从仓库详情进入，围绕指定仓库提问。')

    def set_repository(self, repo):
        if self.focus != repo:
            self.cancel()
            self._sessions.clear()
        self.focus = repo
        if repo:
            self.scope.setCurrentIndex(self.scope.findData(repo.provider))
            self.context_label.setText('当前查询仓库：' + repo.url)
            self.composer.set_text('分析这个仓库的功能、接入方式和适用场景。')

    def _set_busy(self, busy):
        self.composer.exec_btn.setEnabled(not busy and not self._closed)
        self.stop_button.setEnabled(busy)
        self.reset_button.setEnabled(not busy)
        self.scope.setEnabled(not busy)
        self.query.setEnabled(not busy)

    def _active(self, token):
        return bool(not self._closed and self._run and self._run['token'] == token)

    def send(self, question):
        if self._closed or self._run or not question.strip():
            return
        if question.strip() == '/clear':
            self.new_conversation()
            return
        if question.strip() == '/help':
            self.output.append_shared('## 仓库问答与探索\n\n'
                '输入问题查询仓库；可选择来源或补充检索关键词。输入仓库 HTTPS 地址可直接查询该仓库。'
                '从仓库详情的“AI 问答与探索”进入可固定当前仓库。\n\n'
                '`/clear` 开始新对话；“停止”只停止此处的检索和分析。\n\n')
            return
        if not self.main_window or not hasattr(self.main_window, 'run_ai'):
            self.status.setText('AI 运行入口不可用')
            self.composer.set_text(question)
            return
        token = uuid.uuid4().hex
        choices = self.composer.get_run_options()
        config = self._config_loader(self.workspace or self._root())
        self._run = dict(token=token, cancel=threading.Event(), run_id='',
                         choices=choices, question=question, config=config, target=None)
        providers = list(SOURCES) if self.scope.currentData() == 'all' else [self.scope.currentData()]
        query, focus = self.query.text(), self.focus
        tokens = settings_tokens(load_settings(), config.env_vars)
        self._set_busy(True)
        self.status.setText('正在查询仓库资料…')
        cancelled = self._run['cancel']

        def prepare():
            catalogs = {provider: create_catalog(provider, token=tokens[provider]) for provider in SOURCES}
            research = self._research_factory(catalogs)
            return research.gather(question, providers, cancelled, query=query, focus=focus,
                progress=lambda text: self._events.progress.emit(token, text))

        self._jobs[token] = self._runner(prepare, lambda evidence: self._prepared(token, evidence),
                                         lambda text: self._failed(token, text))

    def _progress(self, token, text):
        if self._active(token):
            self.status.setText(text)

    def _prepared(self, token, evidence):
        self._jobs.pop(token, None)
        if not self._active(token):
            return
        run = self._run
        if not evidence['repositories']:
            target = self.output.ensure_run_view(token, label_hint='仓库检索')
            target.set_markdown('## 仓库检索未完成\n\n' + '\n\n'.join(evidence['warnings']))
            self._failed(token, '没有可用于回答的仓库资料；可调整关键词或检查网络和 Token 后重试。')
            return
        provider = run['choices'].get('provider', 'claude')
        sid = self._sessions.get(provider, '')
        target = self.output.ensure_run_view(token, sid, label_hint=run['question'][:20])
        if not sid:
            target.set_markdown('')
        run['target'] = target
        links = '\n'.join(f'- [{row["full_name"]}]({row["url"]})' for row in evidence['repositories'])
        target.append_markdown('\n\n## 本轮仓库检索\n\n' + links + '\n\n'
                               + '\n\n'.join(evidence['warnings']) + '\n\n')
        options = analysis_options(run['config'], run['choices'])
        self.status.setText(f'已查询 {len(evidence["repositories"])} 个仓库，AI 正在分析…')

        def bound(session_id):
            if self._active(token):
                self._sessions[provider] = session_id
                self.output.set_session_title(session_id, '仓库问答与探索')
                self.output.bind_run_session(token, session_id)

        try:
            run_id = self.main_window.run_ai(user_prompt=evidence_prompt(run['question'], evidence),
                cwd=self._root(), workspace_key='_repositories', output_widget=target,
                session_id=sid or None, resume=bool(sid), on_session_id=bound,
                on_finished=lambda code, error='': self._finished(token, code, error),
                run_label=run['question'].splitlines()[0][:80], **options)
            if self._active(token):
                run['run_id'] = run_id or ''
                if not run_id:
                    self._failed(token, 'AI 未启动')
        except Exception as exc:
            self._failed(token, str(exc))

    def _failed(self, token, text):
        self._jobs.pop(token, None)
        if self._active(token):
            self.composer.set_text(self._run['question'])
            self._run = None
            self._set_busy(False)
            self.status.setText(str(text))
            self.log_signal.emit('仓库探索失败：' + str(text) + '\n')

    def _finished(self, token, code, error):
        if not self._active(token):
            return
        if code or error:
            self._failed(token, error or f'AI 退出码 {code}')
        else:
            self._run = None
            self._set_busy(False)
            self.status.setText('分析完成，可继续提问；每次发送都会重新查询仓库。')

    def cancel(self):
        run, self._run = self._run, None
        if run:
            run['cancel'].set()
            self.composer.set_text(run['question'])
            if run['run_id']:
                from core.ai_module import request_stop_claude, stop_claude, run_client_key
                key = run_client_key('_repositories', run['run_id'])
                request_stop_claude(key)
                job = 'stop:' + run['token']
                def done(_=None):
                    self._jobs.pop(job, None)
                self._jobs[job] = self._runner(lambda: stop_claude(key), done, done)
            self.status.setText('已停止，已显示的分析内容已保留。')
        self._set_busy(False)

    def new_conversation(self):
        self.cancel()
        self._sessions.clear()
        self.focus = None
        self.context_label.setText('输入问题，查询和探索仓库。')
        self.status.setText('已开启新对话')

    def close_workspace(self, path):
        if self.workspace == str(path):
            self.set_workspace('')

    def shutdown(self):
        self.cancel()
        self._closed = True
        self.output._cleanup_temp_html()
        return True
