"""The companion API as plain function calls; the desktop's relay connector is its only caller.

Nothing here listens on a port. A relayed phone request arrives as (method, target, headers, body)
and leaves as (status, JSON payload). Remote clients can read shared projects and submit tasks;
approving tasks and accounts happens only on the desktop.
"""
import logging

from .accounts import AccountError, open_local_accounts
from .projects import SharedProjects, task_context
from core.md_plugins.templates import TEMPLATES
from .protocol import parse_credentials, parse_object, parse_submission
from .requests import Requests
from .outputs import latest_output
from . import ai_settings
from .documents import MAX_DOCUMENT, ScheduleDocuments

TOKEN_LENGTH = (16, 128)
log = logging.getLogger(__name__)


class CompanionAPI:
    def __init__(self, paths, accounts=None, trusted_paths=(), documents=None, render_output=None):
        if not paths or len(paths) > 50:
            raise ValueError('请选择 1–50 个共享项目')
        self.projects = SharedProjects(paths, trusted_paths=trusted_paths)
        self.requests = Requests()
        self.accounts = accounts if accounts is not None else open_local_accounts()
        self.documents = documents if documents is not None else ScheduleDocuments()
        self.render_output = render_output

    def handle(self, method: str, target: str, headers=(), body: bytes = b'') -> tuple[int, dict]:
        """Answer one request. `headers` are the phone's [name, value] pairs; nothing raised reaches a phone."""
        try:
            return self._route(method, target, list(headers), body)
        except AccountError as exc:
            return exc.status, {'error': str(exc)}
        except ValueError as exc:
            return 400, {'error': str(exc)}
        except (TypeError, KeyError, IndexError, RecursionError):
            return 400, {'error': '请求内容不正确'}
        except AttributeError:
            log.exception('Desktop companion failed while handling %s %s', method, target)
            return 500, {'error': 'Windows 端处理失败，请查看电脑端错误日志并重启新版 WorkNode'}
        except OSError:
            return 500, {'error': '电脑端读写失败，请稍后再试'}

    def _route(self, method, target, headers, body):
        token = self._bearer(headers)
        user = self.accounts.session(token) if token else None
        if (method, target) == ('GET', '/v1/state'):
            return 200, self._state(self._phone(user))
        if (method, target) == ('POST', '/v1/requests'):
            return 202, self._submit(self._phone(user), body)
        if method == 'POST' and target.startswith('/v1/projects/') and target.endswith('/schedule'):
            username = self._phone(user)
            project_id = target[len('/v1/projects/'):-len('/schedule')]
            path = self.projects.path(project_id)
            if path is None:
                raise AccountError(404, '该项目未共享或已移除')
            value = parse_object(body, MAX_DOCUMENT + 8192)
            return 200, self.documents.handle(path, value, owner=username,
                                               project_id=project_id, requests=self.requests)
        if target.startswith('/v1/projects/') and target.rsplit('/', 1)[-1] in ('ai-config', 'models'):
            self._phone(user)
            project_id, operation = target[len('/v1/projects/'):].rsplit('/', 1)
            path = self.projects.path(project_id)
            if path is None:
                raise AccountError(404, '该项目未共享或已移除')
            if method == 'GET' and operation == 'ai-config':
                return 200, ai_settings.snapshot(path)
            if method == 'POST' and operation == 'models':
                value = parse_object(body)
                if set(value) != {'provider'}:
                    raise ValueError('模型查询字段不正确')
                try:
                    return 200, {'models': ai_settings.models(path, value['provider'])}
                except RuntimeError:
                    raise AccountError(502, '模型列表加载失败，可使用项目默认或手动填写模型编号') from None
            return 404, {'error': '不存在此接口'}
        if method == 'GET' and target.startswith('/v1/projects/') and target.endswith('/output'):
            self._phone(user)
            project_id = target[len('/v1/projects/'):-len('/output')]
            path = self.projects.path(project_id)
            if path is None:
                raise AccountError(404, '该项目未共享或已移除')
            detail = latest_output(path)
            snapshot = self.projects.snapshot(project_id)
            if snapshot is None:
                raise AccountError(404, '该项目未共享或已移除')
            detail['state'] = snapshot['status']
            if self.render_output:
                detail = self.render_output(path, detail)
            return 200, detail
        if method == 'GET' and target.startswith('/v1/requests/'):
            username = self._phone(user)
            detail = self.requests.detail(target.removeprefix('/v1/requests/'), username)
            if detail is None or self.projects.path(detail['project_id']) is None:
                raise AccountError(404, '该任务不存在或项目已停止共享')
            if self.render_output:
                detail = self.render_output(self.projects.path(detail['project_id']), detail, detail['id'])
            return 200, detail
        if (method, target) == ('POST', '/v1/account/logout'):
            if user:
                self.accounts.logout(token)
            return 200, {}
        if (method, target) == ('POST', '/v1/account/apply'):
            username, password, note = parse_credentials(parse_object(body), with_note=True)
            self.accounts.apply(username, password, note)
            return 202, {'state': 'pending'}
        if (method, target) == ('POST', '/v1/account/login'):
            username, password, _ = parse_credentials(parse_object(body))
            token, expires = self.accounts.login(username, password)
            return 200, {'token': token, 'expires_at': expires, 'account': username}
        return 404, {'error': '不存在此接口'}

    @staticmethod
    def _bearer(headers) -> str:
        for name, value in headers:
            if str(name).lower() == 'authorization' and isinstance(value, str) and value.startswith('Bearer '):
                return value[7:].strip()
        return ''

    @staticmethod
    def _phone(user) -> str:
        if not user:
            raise AccountError(401, '登录已失效，请重新登录')
        return user

    def _state(self, username) -> dict:
        return {'protocol': 1, 'account': username, 'projects': self.projects.snapshots(),
                'requests': self.requests.snapshots(username),
                'plugins': [dict(name=t.name, summary=t.summary, fence=t.fence, usage=t.usage)
                            for t in TEMPLATES]}

    def _submit(self, username, body) -> dict:
        key, project, prompt, tasks, options, kind = parse_submission(parse_object(body))
        path = self.projects.path(project)
        if path is None:
            raise AccountError(404, '该项目未共享或已移除')
        ai_settings.validate_for_project(path, options)
        try:
            state = self.requests.submit(key, project, prompt, username, tasks,
                                         context_factory=lambda: task_context(path, tasks),
                                         run_options=options, kind=kind)
        except ValueError as exc:
            raise AccountError(409, str(exc)) from None
        return {'id': key, 'state': state}
