"""Native IME, opt-in hover mapping and local shortcuts; no WebEngine."""
import os
os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
from types import SimpleNamespace
import unittest
from unittest.mock import Mock,patch
from PyQt6.QtCore import Qt,QEvent,QPointF
from PyQt6.QtGui import QKeyEvent,QInputMethodEvent,QMouseEvent,QContextMenuEvent,QKeySequence
from PyQt6.QtWidgets import QApplication,QMenu
from core.devices.controls import Control
from core.devices.mirroring import Frame
from ui.components.mirror_canvas import MirrorCanvas
from ui.components.mirror_interaction import MirrorInteraction


class KeyboardTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.canvas = MirrorCanvas()
        self.addCleanup(self.canvas.deleteLater)
        self.frame = Frame(100,200,300,b'\0'*60000)
        self.canvas.set_frame(self.frame)
        self.session = SimpleNamespace(mode='embedded',state='streaming',send_input=Mock(),inspect_controls=Mock())
        self.interaction = MirrorInteraction(self.canvas)
        self.interaction.bind(self.session)
        self.addCleanup(self.interaction.shutdown)

    def key(self,key,text='',mod=Qt.KeyboardModifier.NoModifier):
        self.canvas.keyPressEvent(QKeyEvent(QEvent.Type.KeyPress,key,mod,text))

    def test_ime_preedit_stays_local_and_chinese_commit_sent_once(self):
        preedit = QInputMethodEvent('nihao',[])
        self.canvas.inputMethodEvent(preedit)
        self.session.send_input.assert_not_called()
        commit = QInputMethodEvent()
        commit.setCommitString('你好🙂')
        self.canvas.inputMethodEvent(commit)
        self.session.send_input.assert_called_once_with('text',text='你好🙂')
        self.assertEqual(self.canvas.inputMethodQuery(Qt.InputMethodQuery.ImSurroundingText),'')

    def test_key_editing_unicode_paste_and_cleared_canvas_cannot_type(self):
        self.key(Qt.Key.Key_Backspace)
        self.session.send_input.assert_called_with('key',key='backspace')
        self.key(Qt.Key.Key_Left)
        self.session.send_input.assert_called_with('key',key='left')
        self.key(Qt.Key.Key_A,mod=Qt.KeyboardModifier.ControlModifier)
        self.session.send_input.assert_called_with('select_all')
        self.app.clipboard().setText('多行\n🙂')
        self.key(Qt.Key.Key_V,mod=Qt.KeyboardModifier.ControlModifier)
        self.session.send_input.assert_called_with('text',text='多行\n🙂')
        count = self.session.send_input.call_count
        self.canvas.clear()
        self.key(Qt.Key.Key_A,'a')
        self.assertEqual(self.session.send_input.call_count,count)

    def move(self):
        pos = self.canvas.image_rect().center()
        self.canvas.mouseMoveEvent(QMouseEvent(QEvent.Type.MouseMove,pos,pos,
            Qt.MouseButton.NoButton,Qt.MouseButton.NoButton,Qt.KeyboardModifier.NoModifier))

    def test_mapping_is_off_by_default_and_stays_on_after_cached_hover_queries(self):
        jobs = []
        with patch('ui.components.mirror_interaction.run_cpu',side_effect=lambda fn,ok,fail:jobs.append((fn,ok,fail)) or object()):
            for _ in range(30):
                self.move()
            self.assertFalse(self.canvas.hasMouseTracking())
            self.assertEqual(jobs,[])
            self.assertFalse(self.canvas.mapping_enabled)
            self.canvas.mapping_action.trigger()
            self.interaction.hover((10,20))
            self.assertTrue(self.canvas.hasMouseTracking())
            self.assertTrue(self.interaction.timer.isActive())
            self.interaction.inspect()
            self.interaction.inspect()
            self.assertTrue(self.canvas.mapping_busy)
            self.assertEqual(len(jobs),1)
            control = Control((0,0,80,40),'TextInput',True)
            self.session.inspect_controls.return_value = (control,)
            self.assertEqual(jobs[0][0](),(control,))
            self.session.inspect_controls.assert_called_once_with()
            jobs[0][1]((control,))
            self.assertIs(self.canvas.control,control)
            self.assertFalse(self.canvas.mapping_busy)
            self.assertEqual(self.interaction._jobs,[])
            self.assertTrue(self.canvas.mapping_enabled)
            self.interaction.hover((90,190))
            self.assertIsNone(self.canvas.control)
            self.interaction.hover((10,20))
            self.assertIs(self.canvas.control,control)
            self.assertEqual(len(jobs),1)
            self.interaction._cached_at = 0
            self.interaction.hover((90,190))
            self.interaction.inspect()
            self.assertEqual(len(jobs),2)
            jobs[-1][1]((control,))
            self.assertIsNone(self.canvas.control)
            self.canvas.mapping_action.trigger()
            self.assertFalse(self.canvas.mapping_enabled)
            self.assertFalse(self.canvas.hasMouseTracking())
            self.move()
            self.interaction.inspect()
            self.assertEqual(len(jobs),2)

    def test_context_menu_shares_checked_mode_and_shortcut_and_dismissal_does_nothing(self):
        self.canvas.resize(600,600)
        pos = self.canvas.image_rect().center().toPoint()
        event = QContextMenuEvent(QContextMenuEvent.Reason.Mouse,pos,self.canvas.mapToGlobal(pos))
        jobs = []
        def choose(menu,position):
            action = menu.actions()[0]
            self.assertIs(action,self.canvas.mapping_action)
            self.assertEqual(action.text(),'映射控件')
            self.assertTrue(action.isCheckable())
            self.assertTrue(action.isEnabled())
            self.assertEqual(action.shortcut(),QKeySequence('Ctrl+Shift+M'))
            action.trigger()
            return action
        with patch('ui.components.mirror_interaction.run_cpu',side_effect=lambda fn,ok,fail:jobs.append((fn,ok,fail)) or object()):
            with patch.object(QMenu,'exec',return_value=None):
                self.canvas.contextMenuEvent(event)
            self.assertEqual(jobs,[])
            self.assertFalse(self.canvas.mapping_enabled)
            with patch.object(QMenu,'exec',new=choose):
                self.canvas.contextMenuEvent(event)
            self.assertTrue(self.canvas.mapping_enabled)
            self.interaction.inspect()
            control = Control((40,90,60,110),'TextInput',True)
            jobs[0][1]((control,))
            self.assertIs(self.canvas.control,control)
            with patch.object(QMenu,'exec',new=choose):
                self.assertTrue(self.canvas.mapping_action.isChecked())
                self.canvas.contextMenuEvent(event)
            self.assertFalse(self.canvas.mapping_enabled)
            self.assertIsNone(self.canvas.control)
            self.session.send_input.assert_not_called()  # A right click is never a device tap.

    def test_mapping_can_be_unchecked_while_busy_or_stopped_and_toggled_from_letterbox(self):
        self.canvas.resize(600,600)
        def choose(menu,position):
            self.assertTrue(menu.actions()[0].isEnabled())
            menu.actions()[0].trigger()
        with patch.object(QMenu,'exec',new=choose):
            outside = QPointF(10,10).toPoint()
            self.canvas.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Reason.Mouse,outside,outside))
            self.assertTrue(self.canvas.mapping_enabled)
            self.canvas.mapping_busy = True
            self.canvas.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Reason.Mouse,outside,outside))
            self.assertFalse(self.canvas.mapping_enabled)
            self.canvas.mapping_busy = False
            self.canvas.mapping_action.trigger()
            self.canvas.clear()
            self.canvas.contextMenuEvent(QContextMenuEvent(QContextMenuEvent.Reason.Mouse,outside,outside))
            self.assertFalse(self.canvas.mapping_enabled)
        self.assertFalse(self.canvas.mapping_action.isEnabled())

    def test_query_failure_preserves_mode_and_does_not_retry_in_a_loop(self):
        jobs, messages = [], []
        self.interaction.message.connect(messages.append)
        with patch('ui.components.mirror_interaction.run_cpu',side_effect=lambda fn,ok,fail:jobs.append((fn,ok,fail)) or object()):
            self.canvas.mapping_action.trigger()
            self.interaction.hover((10,20))
            self.interaction.inspect()
            jobs[0][2]('ValueError: 控件节点过多')
            self.assertFalse(self.canvas.mapping_busy)
            self.assertEqual(self.interaction._jobs,[])
            self.assertIsNone(self.canvas.control)
            self.assertTrue(self.canvas.mapping_enabled)
            self.assertFalse(self.interaction.timer.isActive())
            self.assertIn('控件节点过多',messages[-1])
            self.interaction.hover((10,20))
            self.assertFalse(self.interaction.timer.isActive())
            self.assertEqual(len(jobs),1)
            self.interaction._cached_at = 0
            self.interaction.hover((10,20))
            self.interaction.inspect()
            self.assertEqual(len(jobs),2)
            jobs[1][1](())
            self.assertTrue(self.canvas.mapping_enabled)

    def test_late_mapping_is_discarded_after_uncheck_switch_rotation_pause_stop_or_shutdown(self):
        control = Control((0,0,80,40),'TextInput',True)
        for change in ('uncheck','switch','rotation','pause','stop','shutdown'):
            with self.subTest(change=change):
                self.session.state = 'streaming'
                self.interaction.bind(self.session)
                jobs = []
                with patch('ui.components.mirror_interaction.run_cpu',side_effect=lambda fn,ok,fail:jobs.append((fn,ok,fail)) or object()):
                    self.canvas.mapping_action.setChecked(True)
                    self.interaction.hover((10,20))
                    self.interaction.inspect()
                    if change == 'uncheck':
                        self.canvas.mapping_action.setChecked(False)
                    elif change == 'switch':
                        self.interaction.bind(SimpleNamespace(mode='embedded',state='streaming',send_input=Mock()))
                    elif change == 'rotation':
                        self.canvas.set_frame(Frame(200,100,600,b'\0'*60000))
                    elif change == 'pause':
                        self.interaction.pause()
                    elif change == 'stop':
                        self.session.state = 'stopped'
                        self.interaction.bind(self.session)
                    else:
                        self.assertFalse(self.interaction.shutdown())
                    jobs[0][1]((control,))
                    self.assertIsNone(self.canvas.control)
                    self.assertFalse(self.canvas.mapping_busy)
                    self.assertEqual(len(jobs),1)
                    self.assertEqual(self.interaction._jobs,[])
                    self.assertFalse(self.interaction.timer.isActive())
                self.canvas.set_frame(self.frame)

    def test_native_shortcut_toggles_focused_canvas_and_does_not_reach_device(self):
        self.canvas.show()
        self.app.setActiveWindow(self.canvas)
        self.canvas.setFocus()
        self.assertTrue(self.canvas.hasFocus())
        self.assertEqual(self.canvas.mapping_action.shortcutContext(),Qt.ShortcutContext.WidgetShortcut)
        for checked in (True,False):
            QApplication.sendEvent(self.canvas,QKeyEvent(QEvent.Type.KeyPress,Qt.Key.Key_M,
                Qt.KeyboardModifier.ControlModifier|Qt.KeyboardModifier.ShiftModifier,'M'))
            self.assertEqual(self.canvas.mapping_enabled,checked)
            self.assertEqual(self.canvas.mapping_action.isChecked(),checked)
        self.session.send_input.assert_not_called()
        self.canvas.hide()

    def test_reenable_during_inflight_query_discards_old_result_and_refreshes_enabled_mode(self):
        jobs = []
        with patch('ui.components.mirror_interaction.run_cpu',side_effect=lambda fn,ok,fail:jobs.append((fn,ok,fail)) or object()):
            self.canvas.mapping_action.trigger()
            self.interaction.hover((10,20))
            self.interaction.inspect()
            self.canvas.mapping_action.trigger()
            self.canvas.mapping_action.trigger()
            self.interaction.hover((10,20))
            self.interaction.inspect()
            self.assertEqual(len(jobs),1)
            control = Control((0,0,80,40),'TextInput',True)
            jobs[0][1]((control,))
            self.assertIsNone(self.canvas.control)
            self.assertTrue(self.interaction.timer.isActive())
            self.interaction.inspect()
            self.assertEqual(len(jobs),2)
            jobs[1][1]((control,))
            self.assertIs(self.canvas.control,control)
            self.assertTrue(self.canvas.mapping_enabled)

    def test_mapping_remains_independent_between_canvases(self):
        other = MirrorCanvas()
        self.addCleanup(other.deleteLater)
        other.set_frame(self.frame)
        other_interaction = MirrorInteraction(other)
        self.addCleanup(other_interaction.shutdown)
        other_interaction.bind(self.session)
        self.canvas.mapping_action.trigger()
        self.assertTrue(self.canvas.mapping_enabled)
        self.assertFalse(other.mapping_enabled)
        self.assertFalse(other.hasMouseTracking())

    def test_letterboxed_control_rect_and_keyboard_stay_on_bound_device(self):
        self.canvas.resize(600,600)
        self.canvas.set_control(Control((10,20,90,60),'EditText',True))
        rect = self.canvas.control_rect()
        self.assertEqual((rect.x(),rect.y(),rect.width(),rect.height()),(180,60,240,120))
        other = SimpleNamespace(mode='embedded',state='streaming',send_input=Mock())
        self.interaction.bind(other)
        self.key(Qt.Key.Key_X,'x')
        other.send_input.assert_called_once_with('text',text='x')
        self.session.send_input.assert_not_called()

    def test_qt_tab_reaches_device_and_device_switch_cancels_preedit(self):
        tab = QKeyEvent(QEvent.Type.KeyPress,Qt.Key.Key_Tab,Qt.KeyboardModifier.NoModifier,'\t')
        QApplication.sendEvent(self.canvas,tab)
        self.session.send_input.assert_called_with('key',key='tab')
        self.canvas.inputMethodEvent(QInputMethodEvent('unfinished',[]))
        other = SimpleNamespace(mode='embedded',state='streaming',send_input=Mock())
        self.interaction.bind(other)
        self.assertEqual(self.canvas._preedit,'')
        other.send_input.assert_not_called()

    def test_typing_defers_mapping_and_discards_layout_captured_before_edit(self):
        jobs = []
        with patch('ui.components.mirror_interaction.time.monotonic', return_value=100) as clock, \
                patch('ui.components.mirror_interaction.run_cpu', side_effect=lambda fn, ok, fail: jobs.append((fn, ok, fail)) or object()):
            self.canvas.mapping_action.setChecked(True)
            self.interaction.hover((10, 20))
            self.interaction.inspect()
            self.assertEqual(len(jobs), 1)
            self.key(Qt.Key.Key_X, 'x')
            jobs[0][1]((Control((0, 0, 80, 40), 'TextInput', True),))
            self.assertIsNone(self.canvas.control)
            self.assertGreaterEqual(self.interaction.timer.interval(), 790)
            for at in (100.1, 100.3, 100.7):
                clock.return_value = at
                self.interaction.hover((10, 20))
                self.interaction.inspect()
            self.assertEqual(len(jobs), 1)
            clock.return_value = 100.9
            self.interaction.inspect()
            self.assertEqual(len(jobs), 2)
            control = Control((0, 0, 80, 40), 'TextInput', True)
            jobs[1][1]((control,))
            self.assertIs(self.canvas.control, control)
            self.session.send_input.assert_called_once_with('text', text='x')

    def test_ime_composition_keeps_mapping_idle_until_commit_and_quiet_period(self):
        jobs = []
        with patch('ui.components.mirror_interaction.time.monotonic', return_value=100) as clock, \
                patch('ui.components.mirror_interaction.run_cpu', side_effect=lambda fn, ok, fail: jobs.append((fn, ok, fail)) or object()):
            self.canvas.mapping_action.setChecked(True)
            self.interaction.hover((10, 20))
            for at in (100, 101, 102):
                clock.return_value = at
                self.canvas.inputMethodEvent(QInputMethodEvent('nihao', []))
                self.interaction.hover((10, 20))
                self.interaction.inspect()
                self.assertFalse(self.interaction.timer.isActive())
            self.assertEqual(jobs, [])
            self.session.send_input.assert_not_called()
            commit = QInputMethodEvent()
            commit.setCommitString('你好🙂')
            self.canvas.inputMethodEvent(commit)
            self.session.send_input.assert_called_once_with('text', text='你好🙂')
            self.interaction.inspect()
            self.assertEqual(jobs, [])
            clock.return_value = 102.9
            self.interaction.inspect()
            self.assertEqual(len(jobs), 1)
            jobs[0][1](())


if __name__ == '__main__':
    unittest.main()
