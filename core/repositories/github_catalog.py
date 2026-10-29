"""Compatibility entry point for the GitHub repository source."""
import time

from core.integrations.github_api import GitHubAPI
from core.integrations.github_trending import GitHubDailyTrends
from .catalog import CatalogSnapshot, RepositoryCatalog, RepositoryDetail


class GitHubCatalog(RepositoryCatalog):
    def __init__(self, cache_dir=None, trends=None, api=None, clock=time.time):
        super().__init__('github', trends or GitHubDailyTrends(), api or GitHubAPI(), cache_dir, clock)
