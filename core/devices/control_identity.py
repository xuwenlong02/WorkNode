"""Device field identity; screen coordinates are never a substitute for it."""
import hashlib
import json
from collections import Counter


def _digest(value):
    return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode('utf-8')).hexdigest()


def runtime_identity(attributes, scope):
    identifiers = [(key,str(attributes[key])) for key in ('accessibilityId','hashcode','nodeId')
                   if attributes.get(key) is not None and str(attributes[key]).strip() not in ('','-1','0','undefined','null')]
    return _digest([scope,identifiers]) if identifiers else ''


def binding_identity(hint, labels):
    labels = sorted(set(label for label in labels if label))
    return _digest([hint,labels]) if hint or labels else ''


def view_identity(controls):
    return _digest([(c.kind,c.identifier,c.runtime_id,c.hierarchy,c.binding,c.bounds,
                     c.label if c.input_label else '') for c in controls])


def field_keys(controls, revision):
    inputs = [control for control in controls if control.editable]
    runtime = Counter(c.runtime_id for c in inputs)
    identifiers = Counter((c.kind,c.identifier) for c in inputs)
    bindings = Counter((c.kind,c.binding) for c in inputs)
    for ordinal,control in enumerate(inputs):
        native_type = (control.kind,control.multiline,control.password)
        if control.runtime_id and runtime[control.runtime_id] == 1:
            key = ('node',control.runtime_id,control.identifier,control.binding)
        elif control.identifier and identifiers[control.kind,control.identifier] == 1:
            key = ('id',control.identifier,control.binding,
                   control.hierarchy if control.binding else control.view_id)
        elif control.binding and bindings[control.kind,control.binding] == 1:
            key = ('binding',control.binding,control.hierarchy)
        else:
            # Never inherit a draft at a recycled position without identity.
            key = ('unidentified',revision,ordinal)
        yield control,(*native_type,*key)


def find_control(controls, target):
    candidates = [c for c in controls if c.editable and c.kind == target.kind
                  and c.password == target.password and c.multiline == target.multiline]
    if target.runtime_id:
        candidates = [c for c in candidates if c.runtime_id == target.runtime_id]
    elif target.identifier:
        candidates = [c for c in candidates if c.identifier == target.identifier]
    elif target.binding:
        candidates = [c for c in candidates if c.binding == target.binding]
    else:
        raise ValueError('设备未提供可区分此输入框的标识，未执行回填')
    candidates = [c for c in candidates if c.identifier == target.identifier and c.binding == target.binding]
    if len(candidates) != 1:
        raise ValueError('目标输入框已变化或无法唯一定位，请手动更新同步')
    return candidates[0]
