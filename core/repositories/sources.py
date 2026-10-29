"""Repository source registry and honest, bounded star-ranked discovery."""
from dataclasses import dataclass

from core.integrations.forge_api import ForgeAPI, GiteeAPI
from core.integrations.github_api import GitHubAPI
from core.integrations.github_trending import SCOPE, SOURCE
from .catalog import RepositoryCatalog
from .github_catalog import GitHubCatalog
from .models import LABELS, RepositoryError


@dataclass(frozen=True)
class RepositorySource:
    id: str
    label: str
    title: str
    source: str
    scope: str


SOURCES = {'github': RepositorySource('github', 'GitHub', '每日新增 Stars 热门 50', SOURCE, SCOPE)}
for _id in ('gitee', 'gitcode'):
    _label = LABELS[_id]
    SOURCES[_id] = RepositorySource(_id, _label, 'Stars 热门 50', f'{_label} 官方仓库搜索',
        '汇总常见领域的公开仓库候选，按累计 Stars 降序取前 50；非全站精确总榜，非今日新增 Stars。')

# Both v5 APIs require a keyword. Never pretend '*' enumerates the entire site.
DISCOVERY_QUERIES = ('a', '开源', '框架', '工具', 'AI', '数据库')


class StarCandidates:
    def __init__(self, api, queries=DISCOVERY_QUERIES):
        self.api = api
        self.queries = queries

    def fetch(self, cancelled, progress=lambda text: None):
        candidates, failures = {}, []
        for query in self.queries:
            progress(f'正在获取 {LABELS[self.api.provider]} Stars 候选：{query}')
            try:
                for page in range(1, 4):
                    if cancelled.is_set():
                        raise RepositoryError('获取已停止。', stop=True)
                    rows = self.api.search(query, page=page, per_page=20)
                    for repo in rows:
                        candidates[repo.full_name.casefold()] = repo
                    if len(rows) < 20:
                        break
            except RepositoryError as exc:
                if cancelled.is_set() or not candidates:
                    raise
                failures.append(str(exc))
                if exc.stop:
                    break
        if not candidates:
            raise RepositoryError(f'{LABELS[self.api.provider]} 未返回可用的仓库候选，请稍后重试。', stop=True)
        rows = sorted(candidates.values(), key=lambda r: (-r.stars, r.full_name))[:50]
        warning = '；'.join(dict.fromkeys(failures))
        if len(rows) < 50:
            warning += f' 本次仅获取到 {len(rows)} 个仓库。'
        return rows, len(candidates), warning.strip()


def create_catalog(provider, *, token=None, cache_dir=None):
    if provider == 'github':
        return GitHubCatalog(cache_dir=cache_dir, api=GitHubAPI(token=token))
    api = GiteeAPI(token=token) if provider == 'gitee' else ForgeAPI(provider, token=token)
    return RepositoryCatalog(provider, StarCandidates(api), api, cache_dir)


def settings_tokens(settings, env_vars=()):
    variables = {item.get('key'): item.get('value', '') for item in [*settings.env_vars, *env_vars]}
    return {'github': variables.get('GITHUB_TOKEN') or variables.get('GH_TOKEN') or None,
            'gitee': variables.get('GITEE_TOKEN') or None,
            'gitcode': variables.get('GITCODE_TOKEN') or settings.gitcode_token or None}
