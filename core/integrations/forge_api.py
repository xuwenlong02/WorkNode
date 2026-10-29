"""Read-only Gitee/GitCode v5 repository APIs, with bounded requests."""
import base64
import os
import re

import requests

from core.documents.text_files import decode_text
from core.integrations.github_api import RepositoryReadme
from core.repositories.models import LABELS, RepositoryEntry, RepositoryError, repository_url, parse_repository_url


class ForgeAPI:
    def __init__(self, provider, token=None, session=None):
        if provider not in ('gitee', 'gitcode'):
            raise ValueError('不支持的仓库来源')
        self.provider = provider
        self.label = LABELS[provider]
        self.origin = 'https://gitee.com/api/v5' if provider == 'gitee' else 'https://api.gitcode.com/api/v5'
        self.token = token
        self.session = session or requests.Session()

    def _get(self, path, **params):
        token = self.token if self.token is not None else os.environ.get(self.provider.upper() + '_TOKEN', '')
        if token:
            params['access_token'] = token
        try:
            response = self.session.get(self.origin + path, params=params,
                headers={'Accept': 'application/json', 'User-Agent': 'WorkNode-Repositories'},
                timeout=(5, 15), allow_redirects=False)
        except requests.RequestException:
            raise RepositoryError(f'无法连接 {self.label}，请检查网络或代理后重试。', stop=True) from None
        if response.status_code == 404:
            return None
        if response.status_code == 403 and ('/readme' in path or '/contents/' in path):
            raise RepositoryError(f'{self.label} 无权读取此仓库的 README（HTTP 403），可打开原站查看。')
        if response.status_code in (401, 403, 429):
            raise RepositoryError(f'{self.label} 拒绝访问或限流，请检查 {self.provider.upper()}_TOKEN 后重试。', stop=True)
        if response.status_code != 200:
            raise RepositoryError(f'{self.label} 请求失败（HTTP {response.status_code}），请稍后重试。', stop=True)
        try:
            return response.json()
        except ValueError:
            raise RepositoryError(f'{self.label} 返回了无法解析的数据。', stop=True) from None

    def _entry(self, item):
        if not isinstance(item, dict):
            raise RepositoryError(f'{self.label} 仓库数据格式无效', stop=True)
        name = item.get('full_name') or item.get('path_with_namespace') or ''
        repository_url(name, self.provider)
        return RepositoryEntry(name, None, max(0, int(item.get('stargazers_count') or item.get('stars_count') or 0)),
                               str(item.get('description') or ''), str(item.get('language') or ''), self.provider)

    def search(self, query, *, page=1, per_page=20):
        data = self._get('/search/repositories', q=query, sort='stars_count', order='desc',
                         page=page, per_page=min(per_page, 20 if self.provider == 'gitcode' else 100))
        if not isinstance(data, list):
            raise RepositoryError(f'{self.label} 搜索结果格式无效', stop=True)
        return [self._entry(item) for item in data]

    def repository(self, full_name):
        repository_url(full_name, self.provider)
        data = self._get('/repos/' + full_name)
        if data is None:
            raise RepositoryError(f'{self.label} 仓库不存在或无权访问')
        return self._entry(data)

    def readme(self, full_name):
        root = repository_url(full_name, self.provider)
        data = self._get('/repos/' + full_name + '/readme')
        if data is None and self.provider == 'gitcode':
            # GitCode's documented file API supplies README; it has no /readme
            # endpoint in some releases, unlike GitHub and Gitee.
            data = self._get('/repos/' + full_name + '/contents/README.md')
        if data is None:
            return RepositoryReadme('', root + '#readme')
        if (not isinstance(data, dict) or data.get('encoding') != 'base64'
                or data.get('size', 0) > 1024 * 1024 or len(str(data.get('content', ''))) > 1500000):
            raise RepositoryError(f'{self.label} README 超过 1 MB 或格式不支持，请查看原文。')
        try:
            content = base64.b64decode(re.sub(r'\s+', '', data.get('content', '')), validate=True)
            markdown = decode_text(content)
        except (ValueError, UnicodeError, TypeError):
            raise RepositoryError(f'{self.label} README 编码无法解析。') from None
        source = str(data.get('html_url') or '')
        if not source.startswith(root + '/blob/'):
            source = root + '#readme'
        return RepositoryReadme(markdown, source)


class GiteeAPI(ForgeAPI):
    """Gitee's public search widget, shared with its own open-source search UI."""
    SEARCH_URL = 'https://so.gitee.com/v1/search/widget/wong1slagnlmzwvsu5ya'

    def __init__(self, token=None, session=None):
        super().__init__('gitee', token=token, session=session)

    def search(self, query, *, page=1, per_page=20):
        count = max(1, min(per_page, 100))
        try:
            response = self.session.get(self.SEARCH_URL,
                params={'query': 1048, 'q': query, 'from': (page - 1) * count, 'size': count,
                        'sort_by_f': 'Star 数'},
                headers={'User-Agent': 'WorkNode-Repositories'}, timeout=(5, 15), allow_redirects=False)
            if response.status_code != 200:
                raise RepositoryError(f'Gitee 开源搜索失败（HTTP {response.status_code}），请稍后重试。', stop=True)
            data = response.json()
            rows = []
            for hit in data['hits']['hits']:
                fields = hit['fields']
                provider, name = parse_repository_url(fields['url'][0])
                if provider != 'gitee':
                    raise ValueError('unexpected repository origin')
                rows.append(RepositoryEntry(name, None, int(fields.get('count.star', [0])[0]),
                    str(fields.get('description', [''])[0]), str(fields.get('langs', [''])[0]), 'gitee'))
            return rows
        except requests.RequestException:
            raise RepositoryError('无法连接 Gitee 开源搜索，请检查网络或代理后重试。', stop=True) from None
        except (ValueError, TypeError, KeyError, IndexError):
            raise RepositoryError('Gitee 开源搜索返回了无效数据。', stop=True) from None
