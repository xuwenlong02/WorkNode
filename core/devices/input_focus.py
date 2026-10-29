"""Bind an accepted live-screen click to one stable embedded input field."""
from dataclasses import dataclass, field
from threading import Event

from .control_identity import find_control, view_identity
from .input_layout import is_sole_focused_input


def _same_window(controls, target):
    return tuple(control for control in controls if not target.window_id or not control.window_id
                 or control.window_id == target.window_id)


def _binding_scope(controls, target):
    """Same-window controls that every snapshot keeps, whatever its detail level.

    The panel captures the click from a full snapshot (include_static=True, so
    labels can render beside the virtual inputs) while the commit path inspects
    actionable controls only. parse_layout drops static non-clickable nodes in
    the latter, so digesting the raw same-window list would compare two
    different control sets and never match on real pages with any label text.
    """
    return tuple(control for control in _same_window(controls, target)
                 if control.editable or control.clickable)


def _competing_focus(controls, target):
    return any(control is not target and control.editable and control.focused
               for control in _same_window(controls, target))


@dataclass(frozen=True)
class ClickedInputFocus:
    target: object
    layout_id: str
    _invalidated: Event = field(default_factory=Event, repr=False, compare=False)

    def invalidate(self):
        self._invalidated.set()

    @property
    def active(self):
        return not self._invalidated.is_set()

    @classmethod
    def capture(cls, controls, point):
        if point is None:
            return None
        x, y = point
        hits = [control for control in controls if control.editable
                and control.bounds[0] <= x < control.bounds[2]
                and control.bounds[1] <= y < control.bounds[3]]
        if len(hits) != 1:
            return None
        target = hits[0]
        if not target.native_surface or not target.native_id or _competing_focus(controls, target):
            return None
        try:
            find_control(controls, target)
        except ValueError:
            return None
        return cls(target, view_identity(_binding_scope(controls, target)))

    def matches(self, controls, target):
        if not self.active:
            return False
        try:
            current = find_control(controls, self.target)
        except ValueError:
            return False
        return (current is target and target.native_surface and target.native_id == self.target.native_id
                and target.window_id == self.target.window_id
                and not _competing_focus(controls, target)
                and view_identity(_binding_scope(controls, target)) == self.layout_id)


def has_confirmed_input_focus(controls, target, clicked_focus=None):
    if isinstance(clicked_focus, ClickedInputFocus) and not clicked_focus.active:
        return False
    return is_sole_focused_input(controls, target) or (
        isinstance(clicked_focus, ClickedInputFocus) and clicked_focus.matches(controls, target))
