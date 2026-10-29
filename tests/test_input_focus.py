"""Missing Harmony focus flags never authorize an unrelated or stale field."""
import unittest
from dataclasses import replace
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

from core.devices.controls import Control
from core.devices.input_focus import ClickedInputFocus, has_confirmed_input_focus
from core.devices.text_editing import replace_control_text


class InputFocusTests(unittest.TestCase):
    def setUp(self):
        self.target = Control((20, 80, 340, 130), 'TextInput', True, text='old',
            runtime_id='field-1', native_id='12345678901234', native_surface=True, window_id='0:141')
        self.other = replace(self.target, bounds=(20, 160, 340, 210), runtime_id='field-2',
                             native_id='12345678901235')
        self.controls = (self.target, self.other)
        self.binding = ClickedInputFocus.capture(self.controls, (50, 100))
        self.session = SimpleNamespace(device=SimpleNamespace(platform='harmony'),
            inspect_controls=Mock(return_value=self.controls), replace_focused_text=Mock(),
            paste_from_ime=Mock(), focus_text_at=Mock(), _cancelled=Event())

    def test_accepted_click_binds_one_field_and_allows_missing_focus_flags(self):
        self.assertIsNotNone(self.binding)
        value = '中文🙂\n尾行\n'
        after = (replace(self.target, text=value), self.other)
        self.session.inspect_controls.side_effect = [self.controls, after]
        result = replace_control_text(self.session, self.target, value,
                                      use_current_focus=True, clicked_focus=self.binding)
        self.assertEqual(result.text, value)
        self.session.replace_focused_text.assert_called_once_with(value)
        self.session.focus_text_at.assert_not_called()

    def test_a_snapshot_without_a_real_click_still_cannot_authorize_focus_writes(self):
        with self.assertRaisesRegex(ValueError, '焦点'):
            replace_control_text(self.session, self.target, 'new', use_current_focus=True)
        self.session.replace_focused_text.assert_not_called()

    def test_changed_field_page_readonly_or_conflicting_focus_rejects_the_binding(self):
        for controls in (
            (replace(self.target, runtime_id='recycled'), self.other),
            (replace(self.target, bounds=self.other.bounds), self.other),
            (replace(self.target, native_id='different'), self.other),
            (replace(self.target, editable=False), self.other),
            (self.target, replace(self.other, focused=True)),
            (replace(self.target, window_id='0:142'), self.other),
        ):
            with self.subTest(controls=controls), self.assertRaises(ValueError):
                self.session.inspect_controls.side_effect = None
                self.session.inspect_controls.return_value = controls
                replace_control_text(self.session, self.target, 'new',
                                     use_current_focus=True, clicked_focus=self.binding)
        self.session.replace_focused_text.assert_not_called()

    def test_overlapping_missing_or_unidentified_click_targets_are_not_bound(self):
        for controls, point in (
            (self.controls, None), (self.controls, (0, 0)),
            ((self.target, replace(self.other, bounds=self.target.bounds)), (50, 100)),
            ((replace(self.target, native_id=''),), (50, 100)),
            ((replace(self.target, runtime_id='', native_id='', identifier=''),), (50, 100)),
            ((replace(self.target, editable=False),), (50, 100)),
            ((self.target, replace(self.other, focused=True)), (50, 100)),
        ):
            with self.subTest(controls=controls, point=point):
                self.assertIsNone(ClickedInputFocus.capture(controls, point))

    def test_binding_survives_the_commit_snapshot_dropping_static_labels(self):
        """The click is captured from a label snapshot; the commit path reads less.

        Regression: the layout digest used to cover the raw same-window list, so
        parse_layout dropping static label nodes between the two reads made every
        embedded-field backfill fail with 焦点已离开 on pages with any label.
        """
        label = Control((0, 0, 360, 40), 'Text', False, label='用户名', window_id='0:141')
        binding = ClickedInputFocus.capture((label, self.target, self.other), (50, 100))
        self.assertIsNotNone(binding)
        value = '中文🙂\n尾行\n'
        self.session.inspect_controls.side_effect = [
            (self.target, self.other),                       # commit snapshot: no labels kept
            (replace(self.target, text=value), self.other),  # readback
        ]
        result = replace_control_text(self.session, self.target, value,
                                      use_current_focus=True, clicked_focus=binding)
        self.assertEqual(result.text, value)
        self.session.replace_focused_text.assert_called_once_with(value)
        self.session.focus_text_at.assert_not_called()

    def test_a_separate_ime_window_does_not_invalidate_the_application_binding(self):
        ime = replace(self.other, window_id='0:200', runtime_id='ime', focused=True)
        current = (*self.controls, ime)
        self.assertTrue(has_confirmed_input_focus(current, self.target, self.binding))
        self.assertFalse(has_confirmed_input_focus(self.controls, self.other, self.binding))

    def test_binding_revocation_during_inspection_blocks_writes_even_with_a_focus_flag(self):
        def inspect(**_):
            self.binding.invalidate()
            return (replace(self.target, focused=True), self.other)
        self.session.inspect_controls.side_effect = inspect
        with self.assertRaisesRegex(ValueError, '焦点'):
            replace_control_text(self.session, self.target, 'new',
                                 use_current_focus=True, clicked_focus=self.binding)
        self.session.replace_focused_text.assert_not_called()

    def test_phone_edits_since_the_click_are_not_overwritten(self):
        self.session.inspect_controls.return_value = (replace(self.target, text='phone edit'), self.other)
        with self.assertRaisesRegex(ValueError, '内容已变化'):
            replace_control_text(self.session, self.target, 'new',
                                 use_current_focus=True, clicked_focus=self.binding)
        self.session.replace_focused_text.assert_not_called()

    def test_ime_fallback_works_without_focus_flags_but_stops_if_focus_changes(self):
        for changed_focus in (False, True):
            binding = ClickedInputFocus.capture(self.controls, (50, 100))
            empty = (replace(self.target, text=''), replace(self.other, focused=changed_focus))
            actual = (replace(self.target, text='中文'), self.other)
            self.session.inspect_controls.side_effect = [self.controls, empty, actual]
            self.session.paste_from_ime.reset_mock()
            if changed_focus:
                with self.assertRaisesRegex(ValueError, '输入目标已变化'):
                    replace_control_text(self.session, self.target, '中文',
                                         use_current_focus=True, clicked_focus=binding)
                self.session.paste_from_ime.assert_not_called()
            else:
                result = replace_control_text(self.session, self.target, '中文',
                                              use_current_focus=True, clicked_focus=binding)
                self.assertEqual(result.text, '中文')
                self.session.paste_from_ime.assert_called_once_with('中文')


if __name__ == '__main__':
    unittest.main()
