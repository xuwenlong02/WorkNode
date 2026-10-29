"""Pick one visible device control without importing the whole page."""
import re

from .controls import hit_test

_VISUAL = re.compile(r'(Image|ImageView|Icon|Canvas|Video|Slider|Progress|ProgressBar)$',re.I)


def clicked_control_context(controls, point):
    if point is None:
        return ()
    candidates = tuple(control for control in controls if control.editable or (
        not control.password and (control.display_text or control.clickable or _VISUAL.search(control.kind))))
    target = hit_test(candidates,point)
    if target is None:
        return ()
    # Some editable components expose their value as a smaller child Text.
    # A real nested button still remains independently selectable.
    if not target.editable and not target.clickable:
        editor = hit_test(tuple(control for control in candidates if control.editable),point)
        if editor is not None:
            target = editor
    return (target,*target.related_labels) if target.editable else (target,)
