"""Capture the native specification card and opt-out control without model calls."""
import os

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from PyQt6 import sip
from PyQt6.QtCore import QCoreApplication, Qt
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication

QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)

from core.ai_module.specification import parse_specification
from ui.components.specification_card import SpecificationCard
from ui.floating_ai_window import FloatingAIWindow
from ui.widgets.theme import apply_theme

SAMPLE = '''{"items":[
{"requirement":"在概要与开发设计页列出当前项目根目录文档","acceptance":"切换项目后只显示对应项目文件，不包含子目录"},
{"requirement":"点击列表项，在当前页面打开所选文档","acceptance":"选择两篇文档，正文随选择更新"},
{"requirement":"为 AI 生成的文档显示独立标记","acceptance":"生成完成后，列表新增文档并显示生成标记"}
]}'''


def main():
    app = QApplication([])
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei', 10))
    output = ROOT / 'docs/validation/specification-ui'
    output.mkdir(parents=True, exist_ok=True)
    for theme in ('light', 'dark'):
        apply_theme(app, theme, persist=False)
        card = SpecificationCard('preview-only', {'items': parse_specification(SAMPLE), 'context': '工作产出 · 文档选择'})
        card.rows[0][1].setCurrentIndex(1)
        card.rows[1][1].setCurrentIndex(3)
        card.rows[1][2].setPlainText('在新标签中打开所选文档，切换标签时保留阅读位置。')
        card.requirements.setPlainText('保持现有配色和布局。')
        card.show()
        app.processEvents()
        assert card.grab().save(str(output / f'{theme}-card.png'))
        composer = FloatingAIWindow()
        composer.show()
        app.processEvents()
        assert composer.grab().save(str(output / f'{theme}-composer.png'))
        sip.delete(composer)
        sip.delete(card)
    app.quit()
    print(output)


if __name__ == '__main__':
    main()
