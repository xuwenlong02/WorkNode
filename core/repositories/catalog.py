"""Cancellable discovery and per-source README caches, independent of Qt."""
import hashlib
import json
import time
import uuid
from dataclasses import asdict, dataclass, replace
from datetime import datetime, timezone
from pathlib import Path

from core.repositories.models import RepositoryEntry, RepositoryError, repository_url
from config.runtime_paths import state_dir


@dataclass(frozen=True)
class CatalogSnapshot:
    repos: tuple[RepositoryEntry, ...]
    fetched_at: float
    candidates: int
    warning: str = ''
    cached: bool = False


@dataclass(frozen=True)
class RepositoryDetail:
    markdown: str
    url: str
    fetched_at: float
    error: str = ''


class RepositoryCatalog:
    def __init__(self, provider, trends, api, cache_dir=None, clock=time.time):
        self.provider = provider
        self.cache_dir = Path(cache_dir) if cache_dir else (
            state_dir() / 'cache' / provider)
        self.trends = trends
        self.api = api
        self.clock = clock

    def _read(self, name):
        try:
            value = json.loads((self.cache_dir / name).read_text(encoding='utf-8'))
            return value if isinstance(value, dict) else {}
        except (OSError, ValueError):
            return {}

    def _write(self, name, value):
        path = self.cache_dir / name
        temporary = path.with_name(path.name + '.' + uuid.uuid4().hex + '.tmp')
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary.write_text(json.dumps(value, ensure_ascii=False), encoding='utf-8')
            temporary.replace(path)
        except OSError:
            # Discovery remains usable if the application directory is read-only.
            pass
        finally:
            try:
                temporary.unlink(missing_ok=True)
            except OSError:
                pass

    def cached_snapshot(self):
        data = self._read('daily-top50.json')
        try:
            if data.get('schema') != 1:
                return None
            repos = tuple(RepositoryEntry(**item) for item in data['repos'])
            if not repos or len(repos) > 50:
                return None
            for repo in repos:
                repository_url(repo.full_name, self.provider)
                if (repo.provider != self.provider
                        or (repo.daily_stars is not None and (not isinstance(repo.daily_stars, int) or repo.daily_stars < 0))
                        or not isinstance(repo.stars, int) or repo.stars < 0
                        or not isinstance(repo.description, str) or not isinstance(repo.language, str)):
                    return None
            at = float(data['fetched_at'])
            datetime.fromtimestamp(at, timezone.utc)
            return CatalogSnapshot(repos, at, int(data['candidates']),
                                   str(data.get('warning', '')), cached=True)
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            return None

    def _detail_name(self, full_name):
        repository_url(full_name, self.provider)
        return 'readmes/' + hashlib.sha256(full_name.casefold().encode()).hexdigest() + '.json'

    def cached_detail(self, full_name):
        data = self._read(self._detail_name(full_name))
        try:
            if data.get('full_name', '').casefold() != full_name.casefold():
                return None
            detail = RepositoryDetail(str(data['markdown']), str(data['url']), float(data['fetched_at']))
            root = repository_url(full_name, self.provider)
            if not (detail.url.startswith(root + '/blob/') or detail.url == root + '#readme'):
                return None
            datetime.fromtimestamp(detail.fetched_at, timezone.utc)
            return detail
        except (KeyError, TypeError, ValueError, OverflowError, OSError):
            return None

    def is_fresh_snapshot(self, snapshot):
        if snapshot is None:
            return False
        now = self.clock()
        same_day = datetime.fromtimestamp(now, timezone.utc).date() == datetime.fromtimestamp(
            snapshot.fetched_at, timezone.utc).date()
        return same_day and 0 <= now - snapshot.fetched_at < 1800

    def collect(self, cancelled, on_catalog, on_detail, progress, *, force=False):
        snapshot = self.cached_snapshot()
        if force or not self.is_fresh_snapshot(snapshot):
            try:
                repos, candidates, warning = self.trends.fetch(cancelled, progress)
                snapshot = CatalogSnapshot(tuple(repos), self.clock(), candidates, warning)
                self._write('daily-top50.json', {'schema': 1, **asdict(snapshot)})
            except RepositoryError as exc:
                if cancelled.is_set():
                    return '获取已停止。'
                if snapshot is None:
                    raise
                # No second network operation after failure, especially fifty README calls.
                snapshot = replace(snapshot, warning=str(exc) + ' 当前显示上次获取的榜单。', cached=True)
                on_catalog(snapshot)
                for repo in snapshot.repos:
                    detail = self.cached_detail(repo.full_name)
                    if detail:
                        on_detail(repo.full_name, detail)
                return snapshot.warning
        if cancelled.is_set():
            return '获取已停止。'
        on_catalog(snapshot)
        failures = 0
        for index, repo in enumerate(snapshot.repos):
            if cancelled.is_set():
                return '获取已停止，已获取的内容已保留。'
            progress(f'正在获取功能与用法 {index + 1}/{len(snapshot.repos)}：{repo.full_name}')
            detail = self.cached_detail(repo.full_name)
            if detail is None or not 0 <= self.clock() - detail.fetched_at < 86400:
                try:
                    readme = self.api.readme(repo.full_name)
                    detail = RepositoryDetail(readme.markdown, readme.url, self.clock())
                    self._write(self._detail_name(repo.full_name), {'full_name': repo.full_name, **asdict(detail)})
                except RepositoryError as exc:
                    failures += 1
                    detail = replace(detail, error=str(exc)) if detail else RepositoryDetail(
                        '', repo.url + '#readme', self.clock(), error=str(exc))
                    on_detail(repo.full_name, detail)
                    if exc.stop:
                        return str(exc) + ' 已获取的内容已保留，可重试未完成介绍。'
                    continue
            if not cancelled.is_set():
                on_detail(repo.full_name, detail)
        message = f'已获取 {len(snapshot.repos)} 个仓库的介绍。'
        if failures:
            message = f'介绍获取完成，{failures} 个仓库暂时无法读取，可重试。'
        return message + (' ' + snapshot.warning if snapshot.warning else '')
