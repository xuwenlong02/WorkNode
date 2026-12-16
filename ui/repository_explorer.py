"""Embedded repository research using the existing composer and AI output view."""
from ui.i18n import tr
from hashlib import sha256
from collections import deque
from copy import deepcopy
from pathlib import Path
import threading
import uuid

from PyQt6.QtCore import Qt, QObject, QTimer, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
                            QPushButton, QSplitter)

from config.settings import load_settings
from core.ai_module import ai_config
from core.repositories.exploration import RepositoryResearch, evidence_prompt, analysis_options
from core.repositories.sources import SOURCES, create_catalog, settings_tokens
from ui.components.ai_model_catalog import AIModelCatalog
from ui.components.ai_output_tabs import AIOutputTabs
from ui.floating_ai_window import AIComposer
from ui.quick_prompts import QuickPrompt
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
        self._pending_questions = deque()
        self._append_job = None
        self._session_id = ''
        self._closed = False
        self._jobs = {}
        self._events = _Events(self)
        self._events.progress.connect(self._progress)
        layout = QVBoxLayout(self)
        row = QHBoxLayout()
        self.scope = ChoiceBox()
        self.scope.addItem(tr('查询所有仓库来源'), 'all')
        for key, source in SOURCES.items():
            self.scope.addItem(source.label, key)
        row.addWidget(self.scope)
        self.query = QLineEdit()
        self.query.setPlaceholderText(tr('检索关键词（可选；留空从问题提取）'))
        self.query.setClearButtonEnabled(True)
        row.addWidget(self.query, 1)
        self.reset_button = QPushButton(tr('新对话'))
        self.reset_button.clicked.connect(self.new_conversation)
        row.addWidget(self.reset_button)
        self.stop_button = QPushButton(tr('停止'))
        self.stop_button.clicked.connect(self.cancel)
        row.addWidget(self.stop_button)
        layout.addLayout(row)
        self.context_label = QLabel(tr('输入问题即可查询仓库，也可从仓库详情进入，围绕指定仓库提问。'))
        self.context_label.setWordWrap(True)
        self.context_label.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.context_label)
        self.splitter = QSplitter(Qt.Orientation.Vertical)
        self.output = AIOutputTabs(preview_factory=preview_factory)
        self.splitter.addWidget(self.output)
        self.composer = AIComposer()
        self.composer.setMinimumHeight(300)
        self.composer.title_label.setText(tr('仓库 AI 问答与探索'))
        self.composer.subtitle.setText(tr('发送后先检索仓库与 README，再基于实际资料分析。'))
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
        self.composer.ai_prompt.setPlaceholderText(tr('例如：查询适合 Flutter 的动画库，比较功能、接入方法和适用场景。'))
        # 仓库问答只留一条示例提问：通用清单（检视、中断续做等）是给编码任务用的
        self.composer.set_quick_prompts((QuickPrompt(
            'example', '示例提问',
            '查询跨平台应用的性能分析工具，比较功能、接入方式和适用场景，并引用仓库资料。',
            icon='search'),))
        self.composer.long_paste.connect(self.composer.insert_at_cursor)
        self.composer.execute_requested.connect(self.send)
        self.composer.stop_requested.connect(self.cancel)
        self.splitter.addWidget(self.composer)
        self.splitter.setSizes([520, 340])
        self.splitter.setStretchFactor(0, 3)
        self.splitter.setStretchFactor(1, 2)
        layout.addWidget(self.splitter, 1)
        self.status = QLabel(tr('就绪 · 沿用当前项目的 AI 配置；未打开项目时使用应用默认配置。'))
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
        self._session_id = ''
        self.focus = None
        self.output.clear()
        self.context_label.setText(tr('输入问题即可查询仓库，也可从仓库详情进入，围绕指定仓库提问。'))

    def set_repository(self, repo):
        if self.focus != repo:
            self.cancel()
            self._session_id = ''
        self.focus = repo
        if repo:
            self.scope.setCurrentIndex(self.scope.findData(repo.provider))
            self.context_label.setText('当前查询仓库：' + repo.url)
            self.composer.set_text('分析这个仓库的功能、接入方式和适用场景。')

    def _set_busy(self, busy):
        self.composer.exec_btn.setEnabled(not self._closed)
        self.composer.set_running(busy)
        self.stop_button.setEnabled(busy)
        self.reset_button.setEnabled(not busy)
        self.scope.setEnabled(not busy)
        self.query.setEnabled(not busy)

    def _active(self, token):
        return bool(not self._closed and self._run and self._run['token'] == token)

    def send(self, question, choices=None):
        if self._closed or not question.strip():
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
        if self._run:
            self._pending_questions.append((question, deepcopy(choices or self.composer.get_run_options())))
            self.status.setText(tr('正在为追加问题检索资料，当前 AI 继续执行…'))
            self._prepare_next_question()
            return
        if not self.main_window or not hasattr(self.main_window, 'run_ai'):
            self.status.setText(tr('AI 运行入口不可用'))
            self.composer.set_text(question)
            return
        token = uuid.uuid4().hex
        choices = choices or self.composer.get_run_options()
        config = self._config_loader(self.workspace or self._root())
        self._run = dict(token=token, cancel=threading.Event(), run_id='',
                         choices=choices, question=question, config=config, target=None)
        providers = list(SOURCES) if self.scope.currentData() == 'all' else [self.scope.currentData()]
        query, focus = self.query.text(), self.focus
        tokens = settings_tokens(load_settings(), config.env_vars)
        self._run.update(providers=providers, query=query, focus=focus, tokens=tokens)
        self._set_busy(True)
        self.status.setText(tr('正在查询仓库资料…'))
        run = self._run.copy()
        self._jobs[token] = self._runner(lambda: self._gather(question, run, token), lambda evidence: self._prepared(token, evidence),
                                         lambda text: self._failed(token, text))

    def _gather(self, question, run, token):
        catalogs = {provider: create_catalog(provider, token=run['tokens'][provider]) for provider in SOURCES}
        return self._research_factory(catalogs).gather(question, run['providers'], run['cancel'],
            query=run['query'], focus=run['focus'],
            progress=lambda text: self._events.progress.emit(token, text))

    def _prepare_next_question(self):
        if not self._run or not self._run['run_id'] or not self._pending_questions or self._append_job:
            return
        run = self._run.copy()
        token = run['token']
        question = self._pending_questions[0][0]
        job = 'append:' + uuid.uuid4().hex
        self._append_job = job

        def ready(evidence=None, error=''):
            self._jobs.pop(job, None)
            if self._append_job == job:
                self._append_job = None
            if not self._active(token):
                return
            if error or not evidence['repositories']:
                self._pending_questions.popleft()
                self.composer.set_text(question)
                self.status.setText('追加问题检索失败，请重试：' + (error or '没有可用仓库资料'))
            else:
                from core.ai_module import append_ai_prompt, run_client_key
                prompt = evidence_prompt(question, evidence)
                if not append_ai_prompt(run_client_key('_repositories', run['run_id']), prompt):
                    self.status.setText(tr('原分析正在结束，追加问题将沿用当前会话发送。'))
                    return
                self._pending_questions.popleft()
                links = '\n'.join(f'- [{row["full_name"]}]({row["url"]})' for row in evidence['repositories'])
                run['target'].append_markdown('\n\n## 追加问题资料\n\n' + question + '\n\n' + links + '\n\n')
                self.status.setText(tr('追加问题已完成检索，等待发送给当前 AI；当前任务继续执行。'))
            self._prepare_next_question()

        self._jobs[job] = self._runner(lambda: self._gather(question, run, token),
                                        ready, lambda error: ready(error=str(error)))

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
        sid = self._session_id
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
                self._session_id = session_id
                self.output.set_session_title(session_id, '仓库问答与探索')
                self.output.bind_run_session(token, session_id)

        try:
            run_id = self.main_window.run_ai(user_prompt=evidence_prompt(run['question'], evidence),
                cwd=self._root(), workspace_key='_repositories', output_widget=target,
                session_id=sid or None, resume=bool(sid), on_session_id=bound,
                on_append=lambda text: self._append_question(token, text),
                on_finished=lambda code, error='': self._finished(token, code, error),
                run_label=run['question'].splitlines()[0][:80], **options)
            if self._active(token):
                run['run_id'] = run_id or ''
                if not run_id:
                    self._failed(token, 'AI 未启动')
                else:
                    self._prepare_next_question()
        except Exception as exc:
            self._failed(token, str(exc))

    def _append_question(self, token, text):
        if not self._active(token):
            return False
        self.send(text, deepcopy(self._run['choices']))
        return True

    def _failed(self, token, text):
        self._jobs.pop(token, None)
        if self._active(token):
            pending = [question for question, _options in self._pending_questions]
            self._pending_questions.clear()
            self.composer.set_text('\n\n'.join([self._run['question'], *pending]))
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
            self._run['cancel'].set()
            self._append_job = None
            self._run = None
            self._set_busy(False)
            self.status.setText(tr('分析完成，可继续提问；每次发送都会重新查询仓库。'))
            if self._pending_questions:
                QTimer.singleShot(0, self._next_question)

    def _next_question(self):
        if not self._closed and self._run is None and self._pending_questions:
            self.send(*self._pending_questions.popleft())

    def cancel(self):
        self._pending_questions.clear()
        self._append_job = None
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
            self.status.setText(tr('已停止，已显示的分析内容已保留。'))
        self._set_busy(False)

    def new_conversation(self):
        self.cancel()
        self._session_id = ''
        self.focus = None
        self.context_label.setText(tr('输入问题，查询和探索仓库。'))
        self.status.setText(tr('已开启新对话'))

    def close_workspace(self, path):
        if self.workspace == str(path):
            self.set_workspace('')

    def shutdown(self):
        self.cancel()
        self._closed = True
        self.output._cleanup_temp_html()
        return True
