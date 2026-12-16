"""Render repository sources and embedded AI with cached data and fake AI only."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from pathlib import Path
import sys
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6 import sip
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication

from core.repositories.sources import create_catalog
from tests.document_preview_stub import NativeDocumentPreview
from tests.test_repository_explorer_ui import OutputPreview, sample_evidence
from tests.test_repo_management import ManualRunner
from ui.github_repositories import RepositoryCatalogPage
from ui.repo_manager import RepoManagerPanel
from ui.repository_explorer import RepositoryExplorerPage
from ui.widgets.theme import apply_theme


def settle():
    loop = QEventLoop()
    QTimer.singleShot(80, loop.quit)
    loop.exec()


def main():
    app = QApplication(sys.argv)
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei', 10))
    destination = ROOT / 'docs/validation/repositories-ui'
    destination.mkdir(parents=True, exist_ok=True)
    with patch.object(RepositoryCatalogPage, 'on_show'), \
            patch.object(RepositoryExplorerPage, 'on_show'), \
            patch('ui.widgets.markdown_preview.MarkdownPreview', NativeDocumentPreview), \
            patch('ui.components.ai_output_tabs.MarkdownPreview', OutputPreview):
        panel = RepoManagerPanel(main_window=Mock())
        panel.resize(1440, 1000)
        panel.show()
        for theme in ('light', 'dark'):
            apply_theme(app, theme, persist=False)
            panel.return_home()
            settle()
            assert panel.grab().save(str(destination / f'{theme}-sources-home.png'))
            for provider in ('gitee', 'gitcode'):
                catalog = create_catalog(provider)
                snapshot = catalog.cached_snapshot()
                assert snapshot and len(snapshot.repos) == 50
                page = panel.open_feature(provider)
                page._catalog_loaded((0, snapshot))
                for repo in snapshot.repos:
                    detail = catalog.cached_detail(repo.full_name)
                    if detail:
                        page._detail_loaded((0, (repo.full_name, detail)))
                settle()
                assert page.repo_list.count() == 50
                assert panel.grab().save(str(destination / f'{theme}-{provider}.png'))
            page = panel.open_feature('explore')
            if theme == 'light':
                runner = ManualRunner()
                research = Mock()
                research.gather.return_value = sample_evidence()
                page._runner = runner
                page._research_factory = lambda _: research
                def run_ai(**options):
                    options['output_widget'].append_markdown(
                        '## 验证示例：仓库分析过程\n\n已查询仓库并读取 README。'
                        '这里复用 AI 输出组件显示分析、资料链接和回答；验证过程没有调用模型。\n\n'
                        '[仓库资料](https://gitee.com/owner/animation)')
                    options['on_finished'](0, '')
                    return 'verification-run'
                panel.main_window.run_ai.side_effect = run_ai
                page.send('查询 Flutter 动画库，比较功能与用法')
                runner.finish()
            settle()
            assert not page.composer.isWindow()
            assert page.output.height() > 200 and page.composer.height() > 240
            assert panel.grab().save(str(destination / f'{theme}-embedded-ai.png'))
        panel.resize(1000, 720)
        settle()
        assert page.output.height() > 100
        assert panel.grab().save(str(destination / 'dark-embedded-ai-narrow.png'))
        panel.shutdown()
        panel.close()
        sip.delete(panel)
    app.quit()
    print('Saved 9 screenshots:', destination)


if __name__ == '__main__':
    main()
