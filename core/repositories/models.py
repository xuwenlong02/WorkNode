"""Provider-neutral repository identities and discovery records."""
from dataclasses import dataclass
import re
from urllib.parse import quote, urlsplit

ORIGINS = {'github': 'https://github.com', 'gitee': 'https://gitee.com',
           'gitcode': 'https://gitcode.com'}
LABELS = {'github': 'GitHub', 'gitee': 'Gitee', 'gitcode': 'GitCode'}


class RepositoryError(RuntimeError):
    def __init__(self, message, *, stop=False):
        super().__init__(message)
        self.stop = stop


def repository_url(full_name, provider='github'):
    parts = full_name.split('/') if isinstance(full_name, str) else []
    if (provider not in ORIGINS or not 2 <= len(parts) <= (8 if provider == 'gitcode' else 2)
            or any(part in ('', '.', '..') or not re.fullmatch(r'[\w.-]+', part) for part in parts)):
        raise ValueError('无效的仓库名称')
    return ORIGINS[provider] + '/' + quote(full_name, safe='/')


def parse_repository_url(url):
    from urllib.parse import unquote
    parsed = urlsplit(url)
    for provider, origin in ORIGINS.items():
        if parsed.scheme == 'https' and parsed.netloc == urlsplit(origin).netloc:
            name = unquote(parsed.path.strip('/')).removesuffix('.git')
            repository_url(name, provider)
            return provider, name
    raise ValueError('请输入 GitHub、Gitee 或 GitCode 的 HTTPS 仓库地址')


@dataclass(frozen=True)
class RepositoryEntry:
    full_name: str
    daily_stars: int | None
    stars: int
    description: str = ''
    language: str = ''
    provider: str = 'github'

    @property
    def url(self):
        return repository_url(self.full_name, self.provider)

    @property
    def metric(self):
        return (f'今日新增 +{self.daily_stars:,} Stars · 累计 {self.stars:,}'
                if self.daily_stars is not None else f'累计 Stars {self.stars:,}')
