"""Shared dropdown behavior in desktop forms and modal pickers."""
import os
import unittest

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTest import QTest
from ui.widgets.combo_box import ChoiceBox, choose_item
from ui.widgets.qt import QApplication, QCompleter, QLineEdit
from ui.widgets.theme import apply_theme


class ChoiceBoxTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_theme_switch_does_not_clip_the_popup_or_change_values(self):
        box = ChoiceBox()
        self.addCleanup(box.close)
        self.addCleanup(apply_theme, self.app, 'light', persist=False)
        long_name = 'WorkNode ' * 20
        box.addItem(long_name, 'original')
        box.addItem('Second', 'second')
        box.resize(180, 36)
        box.show()
        for theme in ('light', 'dark'):
            apply_theme(self.app, theme, persist=False)
            box.setCurrentIndex(0)
            box.grab()
            self.assertEqual(box.currentText(), long_name)
            box.showPopup()
            view = box.view()
            self.assertTrue(view.isVisible())
            self.assertTrue(view.viewport().rect().contains(view.visualRect(box.model().index(1, 0))))
            QTest.keyClick(view, Qt.Key.Key_Down)
            QTest.keyClick(view, Qt.Key.Key_Return)
            self.assertEqual(box.currentData(), 'second')
            self.assertFalse(view.isVisible())

    def test_editable_choice_keeps_editor_completer_and_no_insert_policy(self):
        box = ChoiceBox()
        self.addCleanup(box.close)
        box.addItems(['com.example.first', 'com.example.second'])
        box.setEditable(True)
        box.setInsertPolicy(ChoiceBox.InsertPolicy.NoInsert)
        completer = QCompleter(box.model(), box)
        box.setCompleter(completer)
        box.show()
        editor = box.lineEdit()
        self.assertIsInstance(editor, QLineEdit)
        self.assertIs(editor.completer(), completer)
        editor.selectAll()
        QTest.keyClicks(editor, 'my.app')
        QTest.keyClick(editor, Qt.Key.Key_Return)
        self.assertEqual(box.currentText(), 'my.app')
        self.assertEqual(box.count(), 2)

    def test_modal_picker_only_returns_a_confirmed_selection(self):
        selections = []

        def select():
            dialog = self.app.activeModalWidget()
            box = dialog.findChild(ChoiceBox)
            if box is None:
                dialog.reject()
                return
            selections.append((box.isEditable(), box.currentIndex()))
            box.setCurrentIndex(1)
            dialog.accept()

        QTimer.singleShot(0, select)
        self.assertEqual(choose_item(None, 'Select', 'Device', ['One', 'Two']), ('Two', True))
        self.assertEqual(selections, [(False, 0)])
        QTimer.singleShot(0, lambda: self.app.activeModalWidget().reject())
        self.assertEqual(choose_item(None, 'Select', 'Device', ['One', 'Two']), ('', False))
