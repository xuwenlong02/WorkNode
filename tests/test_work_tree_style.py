"""Rendered regression for the Start Work tree's hierarchy style."""
import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtGui import QColor
from ui.components.work_tree_widget import WorkTreeWidget
from ui.widgets.qt import QApplication, QTreeWidget, QTreeWidgetItem
from ui.widgets.theme import apply_theme
from models.data_models import WorkStatus, WorkStep


class WorkTreeStyleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(['work-tree-style-test'])

    def test_highlight_is_continuous_across_indent_and_text_in_both_themes(self):
        tree = WorkTreeWidget()
        tree.resize(330, 210)
        step = WorkStep(2, '回归验证', status=WorkStatus.IN_PROGRESS)
        tree.build('示例项目', WorkStep(0, '', children=[WorkStep(1, '开发任务', children=[step])]))
        index = tree.item_model.item(0).child(0).child(0).index()
        tree.setCurrentIndex(index)
        plain = QTreeWidget()
        QTreeWidgetItem(plain, ['普通树节点'])
        try:
            for theme in ('light', 'dark'):
                with self.subTest(theme=theme):
                    tokens = apply_theme(self.app, theme, persist=False)
                    tree.ensurePolished()
                    tree.doItemsLayout()
                    rect = tree.visualRect(index)
                    self.assertGreater(rect.left(), tree.indentation())
                    self.assertGreaterEqual(rect.height(), plain.sizeHintForRow(0) + 4)
                    self.assertEqual(tree.step_at(rect.center()), step)
                    pixmap = tree.viewport().grab()
                    image = pixmap.toImage()
                    dpr = pixmap.devicePixelRatio()
                    # Check before, across and after the branch/item boundary.
                    for x in (3, rect.left() - 1, rect.left(), rect.left() + 3, rect.right() - 5):
                        y = round((rect.center().y() - 6) * dpr)
                        self.assertEqual(image.pixelColor(round(x * dpr), y), QColor(tokens.accent), x)
        finally:
            apply_theme(self.app, 'light', persist=False)
