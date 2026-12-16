"""Render native repository layout with a document stand-in; no WebEngine or network.

The actual browser document renderer is exercised by markdown_document_browser.cjs.
"""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import argparse
import sys
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6 import sip
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication

from core.repositories.github_catalog import GitHubCatalog
from tests.document_preview_stub import NativeDocumentPreview
from ui.github_repositories import GitHubRepositoriesPage
from ui.repo_manager import RepoManagerPanel
from ui.widgets.theme import apply_theme


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', type=Path, default=ROOT / '.worknode/cache/github')
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/validation/repositories-ui')
    args = parser.parse_args()
    service = GitHubCatalog(cache_dir=args.cache)
    snapshot = service.cached_snapshot()
    if snapshot is None:
        parser.error('需要已经获取的 daily-top50.json 缓存，不会自动联网。')
    args.output.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv)
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei', 10))
    panel = RepoManagerPanel()
    panel.resize(1440, 900)
    page = None
    # Exercise real factories and card navigation while explicitly disabling networking.
    with patch.object(GitHubRepositoriesPage, 'on_show'), \
            patch('ui.widgets.markdown_preview.MarkdownPreview', NativeDocumentPreview):
        for theme in ('light', 'dark'):
            apply_theme(app, theme, persist=False)
            panel.return_home()
            panel.resize(1440, 900)
            panel.show()
            app.processEvents()
            assert panel.grab().save(str(args.output / f'{theme}-home.png'))
            page = panel.open_feature('github')
            page._catalog_loaded((0, snapshot))
            for repo in snapshot.repos:
                detail = service.cached_detail(repo.full_name)
                if detail:
                    page._detail_loaded((0, (repo.full_name, detail)))
            for size, width, height in (('desktop', 1440, 900), ('narrow', 1000, 640)):
                panel.resize(width, height)
                app.processEvents()
                assert page.documents.height() >= height * .4
                assert panel.grab().save(str(args.output / f'{theme}-{size}.png'))
    panel.shutdown()
    panel.close()
    sip.delete(panel)
    app.quit()
    print('Saved 6 repository screenshots:', args.output)


if __name__ == '__main__':
    main()
