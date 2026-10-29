"""Bounded layout decoding that retains UI parents through response wrappers."""
from dataclasses import dataclass
import json
import re
import xml.etree.ElementTree as ET

MAX_LAYOUT = 2 * 1024 * 1024
MAX_LAYOUT_NODES = 10000


def truth(value):
    return value is True or str(value).lower() in ('true','1')


_INPUT_KIND = re.compile(r'(EditText|TextInput|InputText|TextArea|TextField|TextBox|SearchField|Search)$',re.I)
_READ_ONLY_FLAGS = {'readonly','isreadonly','ariareadonly'}
_EDITABLE_FLAGS = {'editable','iseditable','texteditable','istexteditable'}


def _boolean(value):
    if value is True or str(value).lower() in ('true','1'):
        return True
    if value is False or str(value).lower() in ('false','0'):
        return False
    return None


def _editable(attributes, kind, native_surface):
    flags = [(re.sub(r'[-_]','',str(key)).lower(),_boolean(value)) for key,value in attributes.items()]
    if any(value is True for key,value in flags if key in _READ_ONLY_FLAGS):
        return False
    explicit = [value for key,value in flags if key in _EDITABLE_FLAGS and value is not None]
    if explicit:
        return all(explicit)  # Explicit non-editable state overrides a type name.
    if not _INPUT_KIND.search(kind):
        return False
    if native_surface:
        # Some native surfaces expose selectable read-only text as TextInput.
        # Long-press selection and focus alone do not establish editability.
        return any(key == 'clickable' and value is True for key,value in flags)
    return True


def node_traits(attributes, *, native_surface=False):
    kind = str(attributes.get('type',attributes.get('class','')))
    editable = _editable(attributes,kind,native_surface)
    clickable = any(truth(attributes.get(key)) for key in ('clickable','long-clickable','longClickable','checkable')) or bool(
        re.search(r'(Button|Spinner|ComboBox|CheckBox|RadioButton|Switch|Toggle|Picker|Select)$',kind,re.I))
    password = truth(attributes.get('password')) or str(attributes.get('inputType','')).lower() == 'password'
    return kind,editable,clickable,password


@dataclass(frozen=True)
class LayoutNode:
    attributes: dict
    parent: int | None


@dataclass(frozen=True)
class NodeTraits:
    kind: str
    editable: bool
    clickable: bool
    password: bool
    native_surface: bool


def classify_nodes(nodes):
    """One capability policy shared by field creation and label association."""
    traits = []
    for node in nodes:
        kind = str(node.attributes.get('type',node.attributes.get('class','')))
        native_surface = kind.endswith('XComponent') or bool(
            node.parent is not None and traits[node.parent].native_surface)
        traits.append(NodeTraits(*node_traits(node.attributes,native_surface=native_surface),native_surface))
    return traits


def read_layout(raw):
    if not isinstance(raw,str) or len(raw.encode('utf-8')) > MAX_LAYOUT:
        raise ValueError('控件布局为空或超过 2 MiB')
    nodes,rotation = [],0
    pending = [(raw,None)]

    def add(attributes, parent):
        if not any(key in attributes for key in ('bounds','type','class')):
            return parent
        if len(nodes) >= MAX_LAYOUT_NODES:
            raise ValueError('控件节点过多')
        nodes.append(LayoutNode(attributes,parent))
        return len(nodes)-1

    while pending:
        value,parent = pending.pop()
        if isinstance(value,str):
            value = value.strip()
            if value.startswith('<'):
                if '<!DOCTYPE' in value.upper() or '<!ENTITY' in value.upper():
                    raise ValueError('不支持包含实体的控件布局')
                root = ET.fromstring(value)
                rotation = int(root.attrib.get('rotation','0'))
                pending.append((root,parent))
            elif value.startswith(('{','[')):
                try:
                    pending.append((json.loads(value),parent))
                except RecursionError as exc:
                    raise ValueError('控件布局嵌套超出解析范围') from exc
        elif isinstance(value,ET.Element):
            owner = add(dict(value.attrib),parent)
            pending.extend((child,owner) for child in reversed(list(value)))
        elif isinstance(value,list):
            pending.extend((child,parent) for child in reversed(value))
        elif isinstance(value,dict):
            attributes = value.get('attributes',value)
            owner = add(attributes,parent) if isinstance(attributes,dict) else parent
            for key,child in reversed(value.items()):
                if isinstance(child,(dict,list)) and key != 'attributes':
                    pending.append((child,owner))
                elif key in ('result','data','layout','value','hierarchy') and isinstance(child,str):
                    pending.append((child,owner))
    return nodes,rotation
