"""Associate input labels by explicit references or a single-field component."""
from bisect import bisect_left
import re
from .layout_tree import classify_nodes

_TEXT = re.compile(r'(?:^|\.)(Text|TextView|Label|Span|RichText|Paragraph|InputLabel|HelperText|ErrorText)$',re.I)
_BOUNDARY = re.compile(r'(?:^|\.)(root|Page|Window|WindowScene|Screen|Scroll|ScrollView|List|Form|Navigation|Tabs)$',re.I)
_FIELD = re.compile(r'(FormItem|FormField|TextInputLayout|InputGroup|FieldGroup|FormControl)$',re.I)
_LABEL_REFS = ('labelledBy','labeledBy','labelled-by','labeled-by','aria-labelledby',
               'accessibilityLabelledBy','accessibilityLabeledBy',
               'describedBy','described-by','aria-describedby','accessibilityDescribedBy')


def _static_text(control):
    return (not control.editable and not control.clickable and not control.password
            and bool(control.label.strip()) and bool(_TEXT.search(control.kind)))


def _refs(attributes, keys):
    for key in keys:
        value = attributes.get(key)
        if isinstance(value,(str,int)):
            yield from re.split(r'[\s,]+',str(value).strip())
        elif isinstance(value,list):
            yield from (str(item) for item in value if isinstance(item,(str,int)))


def input_label_bindings(nodes, controls, *, traits=None):
    """Return text node indices bound to visible inputs; coordinates are unused.

    Explicit label/description references take priority. Otherwise use the
    innermost component with one input, stopping at page/multi-field boundaries.
    """
    inputs = {index for index,control in controls.items() if control.editable}
    counts = [int(index in inputs) for index in range(len(nodes))]
    ends = [index+1 for index in range(len(nodes))]
    blocked = [False]*len(nodes)
    aliases = {}
    for index,node in enumerate(nodes):
        for key in ('id','resource-id','accessibilityId','hashcode','nodeId'):
            value = node.attributes.get(key)
            if value is not None and str(value):
                for alias in {str(value),str(value).rsplit('/',1)[-1]}:
                    aliases[alias] = index if alias not in aliases or aliases[alias] == index else None
    for index in reversed(range(len(nodes))):
        parent = nodes[index].parent
        if parent is not None:
            counts[parent] = min(2,counts[parent]+counts[index])
            ends[parent] = max(ends[parent],ends[index])
    traits = classify_nodes(nodes) if traits is None else traits
    for index,node in enumerate(nodes):
        if node.parent is not None:
            parent = traits[node.parent]
            blocked[index] = (blocked[node.parent] or parent.editable or parent.password
                              or (parent.clickable and counts[node.parent] == 0))
    labels = sorted(index for index,control in controls.items() if _static_text(control) and not blocked[index])
    bound, explicit = {},set()

    def linked_labels(target):
        return [] if target is None else labels[bisect_left(labels,target):bisect_left(labels,ends[target])]

    for label,node in enumerate(nodes):
        for ref in _refs(node.attributes,('for','labelFor','label-for')):
            target = aliases.get(ref)
            candidates = linked_labels(label)
            if target in inputs and candidates:
                bound.setdefault(target,set()).update(candidates)
                explicit.add(target)
    for index in inputs:
        for ref in _refs(nodes[index].attributes,_LABEL_REFS):
            target = aliases.get(ref)
            candidates = linked_labels(target)
            if candidates:
                bound.setdefault(index,set()).update(candidates)
                explicit.add(index)
        if index in explicit:
            continue
        parent = nodes[index].parent
        while parent is not None and counts[parent] == 1:
            attributes = nodes[parent].attributes
            kind = str(attributes.get('type',attributes.get('class','')))
            if _BOUNDARY.search(kind) or (nodes[parent].parent is None and not _FIELD.search(kind)):
                break
            candidates = labels[bisect_left(labels,parent):bisect_left(labels,ends[parent])]
            # A page with one input can also contain headings and paragraphs.
            # Infer an anonymous field component only when it is a distinct
            # one-input branch of a multi-field form, rather than the whole page.
            owner = nodes[parent].parent
            field_component = bool(_FIELD.search(kind)) or (owner is not None and counts[owner] > 1)
            if candidates and field_component:
                bound.setdefault(index,set()).update(candidates)
                break
            parent = nodes[parent].parent
    return bound


def input_label_nodes(nodes, controls):
    return set().union(*input_label_bindings(nodes,controls).values())


def input_context(controls):
    """Unassociated text is omitted even if it happens to be close to a field."""
    return tuple(control for control in controls if control.editable or (control.input_label and _static_text(control)))


def focused_input_context(controls, point=None):
    """Select a confirmed editor and its logically bound labels, never proximity text.

    A click can distinguish application and IME windows. It never substitutes
    for the focused flag or resolves two focused editors in the same window.
    """
    inputs = [control for control in controls if control.editable and control.focused]
    if len(inputs) > 1 and point is not None:
        x,y = point
        hits = [control for control in inputs
                if control.bounds[0] <= x < control.bounds[2] and control.bounds[1] <= y < control.bounds[3]]
        if len(hits) == 1:
            target = hits[0]
            if is_sole_focused_input(controls,target):
                inputs = hits
    if len(inputs) != 1:
        return ()
    target = inputs[0]
    return (target, *target.related_labels)


def is_sole_focused_input(controls, target):
    """An application's sole editor may coexist with a separate IME window."""
    return target.editable and target.focused and sum(control.editable and control.focused
        for control in controls if not target.window_id or not control.window_id
        or control.window_id == target.window_id) == 1
