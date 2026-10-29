"""Validate a mapped field before replacement, then read back the device value."""
import time
from dataclasses import replace
from .control_identity import find_control
from .input_layout import is_sole_focused_input as _sole_focused_input
from .input_focus import has_confirmed_input_focus

FOCUS_TIMEOUT = 12
READBACK_TIMEOUT = 10


def _inspect(session, deadline):
    # Slow layout captures must leave time for another fresh snapshot after
    # opening the keyboard, instead of exhausting a 3-second budget in one read.
    return session.inspect_controls(include_text=True,timeout=max(.2,min(8,deadline-time.monotonic())))


def _unchanged_value(current, target):
    if target.text is not None and current.text != target.text:
        raise ValueError('设备上的内容已变化，请手动更新同步后确认')


def _wait(session, deadline, message):
    if time.monotonic() >= deadline:
        raise ValueError(message)
    if session._cancelled.wait(.15):
        raise ValueError('设备已断开')


def replace_control_text(session, target, text, *, use_current_focus=False, clicked_focus=None):
    if not target.editable or not isinstance(text, str) or '\x00' in text or len(text.encode('utf-8')) > 16384:
        raise ValueError('输入内容不能包含空字符，且不能超过 16 KiB')
    controls = session.inspect_controls(include_text=True)
    current = find_control(controls, target)
    if not target.runtime_id and target.view_id and current.view_id != target.view_id:
        raise ValueError('设备画面已变化，请先手动更新同步')
    if not current.password and current.text == text:
        return current  # A previous acknowledged write may already have landed.
    _unchanged_value(current,target)
    harmony = getattr(getattr(session,'device',None),'platform',None) == 'harmony'
    if harmony and (not use_current_focus or (not current.native_surface and current.native_id)):
        # Native component handles identify/focus the field themselves. A stale
        # accessibility focus flag must not bypass this platform-specific path.
        actual = session.replace_native_control_text(current,text)
        return replace(current,text=actual)
    if use_current_focus:
        # Embedded surfaces may never expose focused=True. Only an accepted
        # click bound to this unchanged field/window can substitute on Harmony.
        if not has_confirmed_input_focus(controls,current,clicked_focus if harmony else None):
            raise ValueError('手机焦点已离开此输入框或无法确认，请在投屏中重新点击该输入框再确认')
        session.replace_focused_text(text)
        return _readback(session,current,text,allow_ime=True,clicked_focus=clicked_focus)
    l,t,r,b = current.bounds
    session.focus_text_at((l+r)//2, (t+b)//2)
    # Opening the keyboard can scroll the page. Confirm identity and focus
    # before clearing, then write to that focus without tapping stale bounds.
    deadline = time.monotonic() + FOCUS_TIMEOUT
    while True:
        controls = _inspect(session,deadline)
        focused = find_control(controls,current)
        _unchanged_value(focused,current)
        if _sole_focused_input(controls,focused):
            break
        _wait(session,deadline,'目标输入框未获得焦点，未执行回填')
    session.replace_focused_text(text)
    return _readback(session,current,text)


def _readback(session, current, text, *, allow_ime=False, clicked_focus=None):
    # The transport acknowledgement means execution, not successful field update.
    deadline = time.monotonic() + READBACK_TIMEOUT
    ime_attempted = False
    while True:
        controls = _inspect(session,deadline)
        actual = find_control(controls, current)
        if actual.password or actual.text == text:
            return actual
        if (allow_ime and not ime_attempted and text and actual.text == '' and
                getattr(getattr(session,'device',None),'platform',None) == 'harmony'):
            ime_attempted = True
            if not has_confirmed_input_focus(controls,actual,clicked_focus):
                raise ValueError('手机输入目标已变化，未通过输入法继续回填，请重新点击目标输入框')
            session.paste_from_ime(text)
        _wait(session,deadline,'设备回读与输入内容不一致，可刷新后重试')
