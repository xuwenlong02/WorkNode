"""Phone document requests run on the Windows UI thread and reuse its real preview."""
from concurrent.futures import Future, TimeoutError
import base64
import html
import json
import mimetypes
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit
from uuid import UUID

from PyQt6.QtCore import QObject, QThread, pyqtSignal

from core.companion.accounts import AccountError
from core.companion.documents import ScheduleDocuments, checked_path
from core.companion.projects import contains
from core.companion.requests import LOG_LIMIT
from core.project.schedule_parser import parse_schedule
from core.markdown.resources import document_resource_scope

EDIT_ACTIONS = {'onTaskToggle': 2, 'onFlowToggle': 4, 'onTaskFollowupSave': 2}
RUN_ACTIONS = {'onExecuteClicked': 3, 'onFlowRun': 3, 'onFlowRestart': 3,
               'onTaskRun': 1, 'onLoopAction': 2}


class CompanionDocuments(QObject):
    requested = pyqtSignal(object, object)

    def __init__(self, host, parent=None, preview_factory=None):
        super().__init__(parent)
        self.host = host
        self.preview_factory = preview_factory
        self.preview = None
        self.output_views = {}
        self.documents = ScheduleDocuments(self._render)
        self.requested.connect(self._receive)

    def handle(self, project, value, **context):
        if QThread.currentThread() == self.thread():
            return self._handle(project, value, context)
        future = Future()
        self.requested.emit((project, value, context), future)
        try:
            return future.result(timeout=25)
        except TimeoutError:
            future.cancel()
            raise AccountError(503, 'Windows 正在处理其他操作，请稍后重试') from None

    def _receive(self, request, future):
        if not future.set_running_or_notify_cancel():
            return
        try:
            future.set_result(self._handle(*request))
        except Exception as exc:
            future.set_exception(exc)

    def _workspace(self, project):
        contexts = list(getattr(self.host, '_workspaces', {}).values())
        if not contexts:
            active = self.host._active_workspace()
            contexts = [active] if active else []
        for ctx in contexts:
            panel = getattr(ctx, 'panel', None)
            model = getattr(panel, '_project', None)
            if model is not None and Path(model.local_path).resolve() == project:
                return ctx
        return None

    def _panel(self, project, open_project=False):
        ctx = self._workspace(project)
        panel = ctx.panel if ctx else None
        if panel is None and open_project:
            self.host.open_project_dir(str(project))
            ctx = self.host._active_workspace()
            panel = ctx.panel if ctx else None
        return panel

    def _flush(self, project):
        panel = self._panel(project)
        if panel and not panel.editor.save_if_modified():
            raise AccountError(409, 'Windows 当前编辑内容尚未保存，请先在电脑端处理')

    def _handle(self, project, value, context):
        op = value.get('op', 'read')
        if op == 'asset':
            return self._asset(value.get('name', ''))
        if op == 'template':
            return dict(html=self._page(''))
        if op == 'output' and context.get('render_output'):
            return self._output(project, value['detail'], value.get('request_id', ''))
        self._flush(project)
        if op == 'action':
            method, args = value.get('method'), value.get('args')
            allowed = {**EDIT_ACTIONS, **RUN_ACTIONS}
            if (method not in allowed or not isinstance(args, list) or len(args) != allowed[method]
                    or any(type(arg) not in (str, int) for arg in args)
                    or len(json.dumps(args)) > 256_000):
                raise ValueError('不支持这个预览操作')
            selected = checked_path(value.get('path', []))
            snapshot = self.documents.read(project, selected)
            if value.get('revision') != snapshot['revision']:
                raise AccountError(409, '任务内容已变化，请同步后重新操作')
            action = dict(path=list(selected), revision=snapshot['revision'], method=method, args=args)
            if method in RUN_ACTIONS:
                key = value.get('id', '')
                if str(UUID(key)) != key:
                    raise ValueError('执行请求编号不正确')
                prompt = '执行任务围栏：' + snapshot['title'] + '\n' + method + '\n' + json.dumps(args, ensure_ascii=False)
                state = context['requests'].submit(key, context['project_id'], prompt, context['owner'],
                                                   kind='preview_action', action=action)
                return dict(id=key, state=state)
            self.execute(project, action)
            return self.documents.read(project, selected)
        result = self.documents.handle(project, value)
        if op == 'save':
            panel = self._panel(project)
            if panel:
                panel._reload_project_schedule()
        return result

    def execute(self, project, action):
        self._flush(project)
        selected = checked_path(action['path'])
        current = self.documents.read(project, selected)
        if current['revision'] != action['revision']:
            raise AccountError(409, 'schedule.md 已变化，请从手机重新发起执行')
        panel = self._panel(project, open_project=True)
        if panel is None or Path(panel._project.local_path).resolve() != project:
            raise ValueError('无法打开 Windows 项目')
        root = parse_schedule(str(project / '.worknode' / 'schedule.md'))
        step = root
        for index in selected:
            step = step.children[index]
        panel._project.root_step = root
        panel.work_tree.sync(root)
        panel.editor.set_step(step, str(project / '.worknode' / 'schedule.md'))
        method = action['method']
        if method not in {**EDIT_ACTIONS, **RUN_ACTIONS}:
            raise ValueError('不支持这个预览操作')
        getattr(panel.editor.detail_preview._bridge, method)(*action['args'])

    def _preview(self):
        if self.preview is None:
            factory = self.preview_factory
            if factory is None:
                from ui.widgets.markdown_preview import MarkdownPreview
                factory = MarkdownPreview
            self.preview = factory(self.parent())
        return self.preview

    def _render(self, project, source, document):
        return self._page(self._fragment(project, source, document))

    def output(self, project, detail, request_id=''):
        return self.handle(project, dict(op='output', detail=detail, request_id=request_id), render_output=True)

    def _output(self, project, detail, request_id):
        result = dict(detail)
        target = self.output_views.get(request_id) if request_id else None
        if not request_id and detail.get('session_key'):
            ctx = self._workspace(project)
            tabs = getattr(ctx, 'ai_output', None)
            if tabs is not None:
                target = tabs.loaded_session_view(detail['session_key'])
        entries = getattr(target, '_append_log', None)
        if entries is not None and sum(len(text) for _kind, text in entries) > 4 * LOG_LIMIT:
            entries = None  # Use the existing bounded journal rather than cut HTML cards in half.
            result['logs_truncated'] = True
        logs = detail.get('logs', '')
        result['logs_html'] = self._fragment(project, logs, logs, entries=entries)
        conclusion = detail.get('conclusion', '')
        result['conclusion_html'] = self._fragment(project, conclusion, conclusion)
        return result

    def _fragment(self, project, source, document, *, entries=None):
        preview = self._preview()
        preview.set_project_path(str(project))
        preview.set_document_provider(lambda: document.replace('\r\n', '\n'))
        preview._buffer = source.replace('\r\n', '\n')
        preview._append_log = list(entries) if entries is not None else [('md', preview._buffer)]
        preview._lesson_cache = {}
        preview._action_placeholders = {}
        from config.settings import load_settings
        lesson_path = load_settings().lesson_path
        roots = [project] + ([Path(lesson_path).resolve()] if lesson_path else [])
        def allowed(path):
            candidate = Path(path)
            return any(contains(root, str(candidate)) for root in roots) and candidate.stat().st_size <= 4 * 1024 * 1024
        with document_resource_scope(allowed):
            content = preview.rendered_content()
        return self._inline_resources(content, project)

    def _page(self, content):
        page = self._preview()._html_template.replace('{content}', content)
        bridge = Path(__file__).with_name('markdown_assets').joinpath('companion_bridge.js').read_text(encoding='utf-8')
        page = page.replace('<script src="qrc:///qtwebchannel/qwebchannel.js"></script>', '<script>' + bridge + '</script>')
        output = Path(__file__).with_name('markdown_assets').joinpath('companion_output.js').read_text(encoding='utf-8')
        page = page.replace('</head>', '<script>' + output + '</script></head>')
        page = page.replace('<head>', '<head><meta name="viewport" content="width=device-width,initial-scale=1">')
        page = page.replace('</head>', '<style>html,body{min-width:0!important;max-width:100%;padding:10px!important;box-sizing:border-box} img,svg{max-width:100%}</style></head>')
        return page

    @staticmethod
    def _inline_resources(page, project):
        def inline(match):
            prefix, target, quote = match.groups()
            raw = html.unescape(target)
            if raw.startswith(('data:', 'http:', 'https:', 'blob:', '#')):
                return match[0]
            parsed = urlsplit(raw)
            local = unquote(parsed.path) if parsed.scheme == 'file' else unquote(raw)
            if re.match(r'^/[A-Za-z]:/', local):
                local = local[1:]
            candidates = [project / '.worknode' / local, project / local]
            for path in candidates:
                if contains(project, str(path)) and path.is_file() and path.stat().st_size <= 1024 * 1024:
                    mime = mimetypes.guess_type(str(path))[0] or 'application/octet-stream'
                    encoded = base64.b64encode(path.read_bytes()).decode('ascii')
                    return prefix + 'data:' + mime + ';base64,' + encoded + quote
            return prefix + '' + quote
        return re.sub(r'((?:src|poster)=["\'])([^"\']+)(["\'])', inline, page)

    @staticmethod
    def _asset(name):
        from ui.widgets.markdown_preview import _hljs_lang_src
        if name == 'mermaid':
            from ui.markdown_resources import mermaid_javascript
            return dict(code=mermaid_javascript())
        if re.fullmatch(r'hljs:[a-z0-9_-]+', name):
            language = name[5:]
            source = _hljs_lang_src(language)
            callback = 'wbApplyHljsLang' if source else 'wbHljsLangUnavailable'
            return dict(code=(source or '') + '\nif(typeof ' + callback + "==='function') "
                        + callback + '(' + json.dumps(language) + ');')
        raise ValueError('预览资源不存在')
