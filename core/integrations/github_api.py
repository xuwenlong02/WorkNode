"""Read-only GitHub public API. No Qt, AI calls, cloning or credential persistence."""
from __future__ import annotations

import base64
import os
import re
from dataclasses import dataclass
from datetime import datetime, timezone

import requests

from core.documents.text_files import decode_text
from core.repositories.models import RepositoryError, RepositoryEntry, repository_url

GitHubError = RepositoryError


@dataclass(frozen=True)
class RepositoryReadme:
    markdown: str
    url: str


class GitHubAPI:
    def __init__(self, token=None, session=None):
        self.token = token
        self.session = session or requests.Session()

    def _get(self, path, **kwargs):
        headers = {'Accept': 'application/vnd.github+json',
                   'X-GitHub-Api-Version': '2022-11-28', 'User-Agent': 'WorkNode-Repositories'}
        token = (self.token if self.token is not None else
                 os.environ.get('GITHUB_TOKEN') or os.environ.get('GH_TOKEN') or '').strip()
        if token:
            headers['Authorization'] = 'Bearer ' + token
        try:
            response = self.session.get('https://api.github.com' + path,
                                        headers=headers, timeout=(5, 15), **kwargs)
        except requests.RequestException:
            raise GitHubError('无法连接 GitHub，请检查网络或代理后重试。', stop=True) from None
        if response.status_code == 404:
            return None
        if response.status_code in (403, 429):
            reset = response.headers.get('X-RateLimit-Reset', '')
            try:
                at = datetime.fromtimestamp(int(reset), timezone.utc).astimezone().strftime('%H:%M:%S')
                hint = f'，可在 {at} 后重试'
            except (ValueError, OverflowError, OSError):
                hint = '，请稍后重试'
            raise GitHubError('GitHub 限流或拒绝访问' + hint + '。可在设置的环境变量中配置 GITHUB_TOKEN。', stop=True)
        if response.status_code == 401:
            raise GitHubError('GitHub Token 无效，请检查设置中的 GITHUB_TOKEN / GH_TOKEN。', stop=True)
        if response.status_code != 200:
            raise GitHubError(f'GitHub 请求失败（HTTP {response.status_code}），请稍后重试。',
                              stop=response.status_code >= 500)
        try:
            value = response.json()
        except ValueError:
            raise GitHubError('GitHub 返回了无法解析的数据。', stop=True) from None
        if not isinstance(value, dict):
            raise GitHubError('GitHub 返回了无法解析的数据。', stop=True)
        return value

    def readme(self, full_name):
        url = repository_url(full_name)
        data = self._get('/repos/' + full_name + '/readme')
        if data is None:
            return RepositoryReadme('', url + '#readme')
        if data.get('encoding') != 'base64' or data.get('size', 0) > 1024 * 1024:
            raise GitHubError('README 超过 1 MB 或格式不支持，请在 GitHub 查看原文。')
        try:
            content = re.sub(r'\s+', '', data.get('content', ''))
            markdown = decode_text(base64.b64decode(content, validate=True))
        except (ValueError, UnicodeError, TypeError):
            raise GitHubError('README 编码无法解析，请在 GitHub 查看原文。') from None
        # Only accept GitHub page URLs; other fields never become local file paths.
        source = str(data.get('html_url') or '')
        if not source.startswith(url + '/blob/'):
            source = url + '#readme'
        return RepositoryReadme(markdown, source)

    def search(self, query, *, page=1, per_page=20):
        data = self._get('/search/repositories', params={
            'q': query, 'sort': 'stars', 'order': 'desc', 'page': page, 'per_page': per_page})
        if not data or not isinstance(data.get('items'), list):
            raise GitHubError('GitHub 搜索结果格式无效', stop=True)
        return [self._entry(item) for item in data['items']]

    @staticmethod
    def _entry(item):
        name = item.get('full_name', '')
        repository_url(name)
        return RepositoryEntry(name, None, int(item.get('stargazers_count', 0)),
                               item.get('description') or '', item.get('language') or '')

    def repository(self, full_name):
        repository_url(full_name)
        data = self._get('/repos/' + full_name)
        if data is None:
            raise GitHubError('GitHub 仓库不存在或无权访问')
        return self._entry(data)
