"""GitHub daily trending candidates, ranked explicitly by displayed daily star gains.

The all-language Trending page is not a global top-50-by-stars API. We combine it
with common language pages, record coverage, and never pass off total stars or
GitHub's opaque trending order as daily star gains.
"""
import re
from html.parser import HTMLParser

import requests

from core.integrations.github_api import GitHubError
from core.repositories.models import RepositoryEntry

LANGUAGES = ('', 'python', 'typescript', 'javascript', 'go', 'rust', 'java',
             'c%2B%2B', 'c', 'c%23', 'shell', 'html', 'dart', 'swift', 'kotlin')
SOURCE = 'GitHub Trending（全站与 14 种常用语言日榜）'
SCOPE = '候选仓库按 GitHub 页面显示的今日新增 Stars 降序；非全 GitHub 精确增量排名。'


TrendingRepository = RepositoryEntry


class _TrendingParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.repos = []
        self.article = None
        self._heading = False
        self._field = ''
        self._field_tag = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'article' and 'Box-row' in attrs.get('class', '').split():
            self.article = {'name': '', 'text': [], 'description': [], 'language': [], 'stars': []}
        if self.article is None:
            return
        if tag == 'h2':
            self._heading = True
        if tag == 'a':
            href = attrs.get('href', '')
            if self._heading and re.fullmatch(r'/[\w.-]+/[\w.-]+', href):
                self.article['name'] = href[1:]
            if href.endswith('/stargazers'):
                self._field, self._field_tag = 'stars', 'a'
        elif tag == 'p':
            self._field, self._field_tag = 'description', 'p'
        elif attrs.get('itemprop') == 'programmingLanguage':
            self._field, self._field_tag = 'language', tag

    def handle_data(self, data):
        if self.article is not None:
            self.article['text'].append(data)
            if self._field:
                self.article[self._field].append(data)

    def handle_endtag(self, tag):
        if tag == 'h2':
            self._heading = False
        if tag == self._field_tag:
            self._field = self._field_tag = ''
        if tag != 'article' or self.article is None:
            return
        item = self.article
        self.article = None
        daily = re.search(r'([\d,]+)\s+stars?\s+today', ' '.join(item['text']), re.IGNORECASE)
        total = re.sub(r'[^\d]', '', ''.join(item['stars']))
        if item['name'] and daily and total:
            self.repos.append(TrendingRepository(
                item['name'], int(daily[1].replace(',', '')), int(total),
                ' '.join(''.join(item['description']).split()),
                ' '.join(''.join(item['language']).split()),
            ))


def parse_trending(html):
    parser = _TrendingParser()
    parser.feed(html)
    return parser.repos


class GitHubDailyTrends:
    def __init__(self, session=None, languages=LANGUAGES):
        self.session = session or requests.Session()
        self.languages = languages

    def fetch(self, cancelled, progress=lambda message: None):
        candidates, failures = {}, []
        for index, language in enumerate(self.languages):
            if cancelled.is_set():
                raise GitHubError('获取已停止。', stop=True)
            progress(f'正在获取日榜 {index + 1}/{len(self.languages)}：{language or "全站"}')
            try:
                response = self.session.get('https://github.com/trending/' + language,
                    params={'since': 'daily'}, timeout=(5, 15),
                    headers={'User-Agent': 'WorkNode-Repositories', 'Accept-Language': 'en-US,en;q=0.8'})
                response.raise_for_status()
                repos = parse_trending(response.content.decode('utf-8'))
                if not repos:
                    raise ValueError('empty trending page')
            except (requests.RequestException, ValueError):
                failures.append(language or '全站')
                # Avoid sending another fourteen requests into a network outage.
                if len(failures) == 3 and not candidates:
                    break
                continue
            for repo in repos:
                key = repo.full_name.casefold()
                if key not in candidates or repo.daily_stars > candidates[key].daily_stars:
                    candidates[key] = repo
        if not candidates:
            raise GitHubError('未能获取 GitHub 日榜，请检查网络，或稍后重试。', stop=True)
        repos = sorted(candidates.values(), key=lambda repo: (-repo.daily_stars, -repo.stars, repo.full_name))[:50]
        notes = []
        if failures:
            notes.append('部分日榜获取失败：' + '、'.join(failures))
        if len(repos) < 50:
            notes.append(f'本次仅获取到 {len(repos)} 个有当日增量的仓库，未补入累计 Stars 榜单。')
        return repos, len(candidates), '；'.join(notes)
