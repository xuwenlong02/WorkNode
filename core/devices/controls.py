"""Bounded accessibility layouts, actionable controls, and video hit testing."""
from dataclasses import dataclass, field, replace
from pathlib import Path
import re
import tempfile
import uuid
from .layout_tree import MAX_LAYOUT, MAX_LAYOUT_NODES as MAX_LAYOUT_NODES, read_layout, classify_nodes, truth as _truth


@dataclass(frozen=True)
class Control:
    bounds: tuple[int, int, int, int]
    kind: str
    editable: bool
    label: str = ''
    identifier: str = ''
    text: str | None = field(default=None, repr=False)
    multiline: bool = False
    password: bool = False
    focused: bool = False
    clickable: bool = False
    input_label: bool = field(default=False,repr=False)
    hint: str = field(default='',repr=False)
    runtime_id: str = field(default='',repr=False)
    hierarchy: str = field(default='',repr=False)
    binding: str = field(default='',repr=False)
    view_id: str = field(default='',repr=False)
    window_id: str = field(default='',repr=False)
    native_id: str = field(default='',repr=False)
    native_surface: bool = field(default=False,repr=False)
    related_labels: tuple = field(default=(),repr=False)
    readable_text: str | None = field(default=None,repr=False)

    @property
    def display_text(self):
        if self.password:
            return ''
        if self.editable:
            return self.text or ''
        return self.readable_text if self.readable_text is not None else self.label


def _bounds(value):
    if isinstance(value, dict):
        values = [value.get(k) for k in ('left','top','right','bottom')]
    elif isinstance(value, (list,tuple)):
        values = value
    else:
        values = re.findall(r'-?\d+', str(value))
    try:
        if len(values) != 4:
            return None
        l,t,r,b = map(int, values)
        return (l,t,r,b) if 0 <= l < r <= 32768 and 0 <= t < b <= 32768 else None
    except (ValueError,TypeError):
        return None


def parse_layout(raw, video_size, source_size=None, *, include_text=False, include_static=False):
    """Accept UIAutomator XML and Harmony captureLayout JSON/XML wrappers.

    Text editing opts into editable values; full static text needs both flags.
    Password values stay hidden. Disabled visible controls remain copy-only.
    Bounds returned here use the decoded video coordinate system.
    """
    nodes,rotation = read_layout(raw)
    traits = classify_nodes(nodes)
    boxes = [(index,node.attributes,_bounds(node.attributes.get('bounds'))) for index,node in enumerate(nodes)]
    boxes = [(index,node,box) for index,node,box in boxes if box]
    if not boxes:
        raise ValueError('设备没有返回可识别的控件树')
    if source_size:
        width,height = source_size
        if rotation % 2:
            width,height = height,width
    else:
        width = max(box[2] for _,_,box in boxes)
        height = max(box[3] for _,_,box in boxes)
    vw,vh = video_size
    if not (0 < width <= 32768 and 0 < height <= 32768 and vw > 0 and vh > 0):
        raise ValueError('控件布局尺寸无效')
    if abs((width/height)/(vw/vh)-1) > .15:
        raise ValueError('控件树与投屏方向不一致，请稍后重试')
    controls = {}
    from .control_identity import runtime_identity,binding_identity,view_identity
    scopes = []
    for index,node in enumerate(nodes):
        scope = dict(scopes[node.parent]) if node.parent is not None else {}
        scope.update((key,str(node.attributes[key])) for key in ('bundleName','hostWindowId','displayId')
                     if node.attributes.get(key) is not None)
        if traits[index].native_surface:
            scope['_native_surface'] = True
        scopes.append(scope)
    for index,node,(l,t,r,b) in boxes:
        enabled = str(node.get('enabled','true')).lower() not in ('false','0')
        if (not enabled and not include_static) or str(node.get('visible','true')).lower() in ('false','0'):
            continue
        trait = traits[index]
        kind,editable,clickable,secret = trait.kind,trait.editable and enabled,trait.clickable and enabled,trait.password
        bounds = (max(0,round(l*vw/width)),max(0,round(t*vh/height)),
                  min(vw,round(r*vw/width)),min(vh,round(b*vh/height)))
        if bounds[0] >= bounds[2] or bounds[1] >= bounds[3]:
            continue
        content = str(node.get('text') or node.get('content-desc') or node.get('label') or '')
        label = '' if editable or secret else content[:120]
        text = str(node['text']) if include_text and editable and not secret and 'text' in node else None
        multiline = bool(re.search(r'TextArea$', kind, re.I)) or any(
            _truth(node.get(key)) for key in ('multiLine', 'multiline', 'multi-line')) or bool(text and '\n' in text)
        controls[index] = Control(bounds,kind,editable,label,
            str(node.get('resource-id',node.get('id','')))[:256],
            text, multiline, secret, _truth(node.get('focused')), clickable,
            hint=str(node.get('hint') or node.get('placeholder') or '')[:120] if editable else '',
            runtime_id=runtime_identity(node,scopes[index]),hierarchy=str(node.get('hierarchy') or '')[:512],
            window_id=str(scopes[index].get('displayId',''))+':'+str(scopes[index]['hostWindowId'])
                      if 'hostWindowId' in scopes[index] else '',
            native_id=str(node.get('accessibilityId') or ''),
            native_surface=trait.native_surface,
            readable_text=content if include_text and include_static and not editable and not secret else None)
        if len(controls) >= 2000:
            break
    from .input_layout import input_label_bindings
    bindings = input_label_bindings(nodes,controls,traits=traits)
    labels = set().union(*bindings.values())
    controls = {index:replace(control,input_label=index in labels,
                related_labels=tuple(replace(controls[label],input_label=True)
                                     for label in sorted(bindings.get(index,()))),
                binding=binding_identity(control.hint,(controls[label].label for label in bindings.get(index,()))))
                for index,control in controls.items()}
    stamp = view_identity(controls.values())
    return tuple(replace(control,view_id=stamp) for control in controls.values()
                 if include_static or control.editable or control.clickable)


def hit_test(controls, point):
    x,y = point
    matches = [node for node in controls if node.bounds[0] <= x < node.bounds[2] and node.bounds[1] <= y < node.bounds[3]]
    return min(matches,key=lambda node: ((node.bounds[2]-node.bounds[0])*(node.bounds[3]-node.bounds[1]),not node.editable)) if matches else None


def android_layout(service, device, video_size, **options):
    remote = '/data/local/tmp/worknode-ui-' + uuid.uuid4().hex + '.xml'
    try:
        service.shell(device,['uiautomator','dump','--compressed',remote],timeout=10)
        with tempfile.TemporaryDirectory(prefix='worknode-ui-') as folder:
            local = Path(folder)/'layout.xml'
            service.pull(device,remote,local,timeout=8)
            if local.stat().st_size > MAX_LAYOUT:
                raise ValueError('Android 控件树超过 2 MiB')
            raw = local.read_text(encoding='utf-8')
        sizes = re.findall(r'(?:Physical|Override) size:\s*(\d+)x(\d+)',service.shell(device,['wm','size'],timeout=5))
        source = tuple(map(int,sizes[-1])) if sizes else None
        return parse_layout(raw,video_size,source,**options)
    finally:
        try:
            # A cancelled inspection still owns its temporary XML. Give only
            # this exact cleanup a fresh, bounded operation scope.
            with service.operation('ui-layout-cleanup-'+uuid.uuid4().hex):
                service.shell(device,['rm','-f',remote],timeout=4)
        except Exception:
            pass
