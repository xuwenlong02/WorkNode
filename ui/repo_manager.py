"""仓库管理卡片入口，各来源的业务页面按需构建。"""
from PyQt6.QtCore import pyqtSignal

from ui.components.feature_pages import FeaturePages


class RepoManagerPanel(FeaturePages):
    log_signal = pyqtSignal(str)

    def __init__(self, parent=None, *, main_window=None):
        self.main_window = main_window
        super().__init__('仓库管理', '管理开发仓库，发现开源项目，或通过 AI 查询与探索仓库资料。', parent)
        self.register_feature('development', '开发仓库',
                              '管理 GitCode 组织仓库，查看、筛选和打开 PR。', self._development)
        self.register_feature('github', 'GitHub 仓库',
                              '按每日新增 Stars 发现 50 个热门仓库，了解功能、用法和使用场景。', self._github)
        for provider, label in (('gitee', 'Gitee'), ('gitcode', 'GitCode')):
            self.register_feature(provider, label + ' 仓库',
                '按累计 Stars 发现候选前 50，查看功能、用法、场景和 README。',
                lambda parent, key=provider: self._catalog(key, parent))
        self.register_feature('explore', 'AI 问答与探索',
            '查询 GitHub、Gitee、GitCode 仓库与 README，在页面内完成 AI 分析与连续问答。', self._explore)

    def _development(self, parent):
        from ui.development_repositories import DevelopmentRepositoriesPage
        return self._connect_log(DevelopmentRepositoriesPage(parent))

    def _github(self, parent):
        from ui.github_repositories import GitHubRepositoriesPage
        return self._connect_catalog(GitHubRepositoriesPage(parent))

    def _catalog(self, provider, parent):
        from ui.github_repositories import RepositoryCatalogPage
        return self._connect_catalog(RepositoryCatalogPage(parent, provider=provider))

    def _connect_catalog(self, page):
        page.explore_requested.connect(self.explore_repository)
        return self._connect_log(page)

    def _explore(self, parent):
        from ui.repository_explorer import RepositoryExplorerPage
        return self._connect_log(RepositoryExplorerPage(parent, main_window=self.main_window))

    def explore_repository(self, repo):
        self.open_feature('explore').set_repository(repo)

    def _connect_log(self, page):
        page.log_signal.connect(self.log_signal.emit)
        return page
