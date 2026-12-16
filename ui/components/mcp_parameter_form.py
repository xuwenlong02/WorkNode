"""Schema-driven parameter editing, with lossless JSON fallback for any schema."""
from ui.i18n import tr
import json
import html
from copy import deepcopy
from PyQt6.QtCore import Qt,QSize,QRectF
from PyQt6.QtGui import QPainter,QColor,QPalette
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (QWidget,QFormLayout,QHBoxLayout,QVBoxLayout,QLabel,
    QLineEdit,QCheckBox,QPlainTextEdit,QScrollArea,QTabWidget)
from core.mcp_testing.schema import resolve,control_schema,parameter_help


def json_object(text):
    if len(text.encode('utf-8'))>256*1024:
        raise ValueError('单个参数或断言对象超过 256 KiB')
    def invalid(value):
        raise ValueError('JSON 不支持 '+value)
    value = json.loads(text or '{}',parse_constant=invalid)
    if not isinstance(value,dict):
        raise ValueError('请输入 JSON 对象')
    return value


class BoolSwitch(QCheckBox):
    """Keyboard-accessible boolean switch; omission is a separate field checkbox."""
    def sizeHint(self):
        return QSize(88,28)

    def hitButton(self,pos):
        return self.rect().contains(pos)

    def paintEvent(self,event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setOpacity(1 if self.isEnabled() else .45)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor('#3478d4') if self.isChecked() else QColor('#7c8490'))
        painter.drawRoundedRect(QRectF(1,4,38,20),10,10)
        painter.setBrush(QColor('white'))
        painter.drawEllipse(QRectF(21 if self.isChecked() else 3,6,16,16))
        painter.setPen(self.palette().color(QPalette.ColorRole.Text))
        painter.drawText(QRectF(46,0,40,28),Qt.AlignmentFlag.AlignVCenter,'开启' if self.isChecked() else '关闭')
        if self.hasFocus():
            painter.setPen(self.palette().color(QPalette.ColorRole.Highlight))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(0,1,self.width()-1,self.height()-2),4,4)


class ParameterForm(QWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.form = QFormLayout(self)
        self.fields = {}
        self._extra = {}

    def set_parameters(self,schema,arguments,notes=None):
        self.fields.clear()
        while self.form.rowCount():
            self.form.removeRow(0)
        resolved = resolve(schema)
        properties = resolved.get('properties',{})
        self._extra = {key:deepcopy(value) for key,value in arguments.items() if key not in properties}
        if not properties:
            hint = QLabel(tr('此接口无简单字段；复杂参数、额外字段可在 JSON 参数页编辑。'))
            hint.setWordWrap(True)
            self.form.addRow(hint)
        for name,original in properties.items():
            prop = control_schema(original,schema)
            present = name in arguments
            value = arguments.get(name)
            row = QWidget()
            content = QVBoxLayout(row)
            content.setContentsMargins(0,0,0,0)
            layout = QHBoxLayout()
            content.addLayout(layout)
            layout.setContentsMargins(0,0,0,0)
            used = QCheckBox()
            used.setAccessibleName('发送参数 '+name)
            used.setToolTip(tr('勾选后发送此参数；未勾选则省略'))
            layout.addWidget(used)
            kind = prop.get('type','string')
            choices = prop.get('enum',[prop['const']] if 'const' in prop else None)
            simple_value = not present or (value is None and prop.get('_nullable')) or ((kind=='string' and isinstance(value,str)) or
                (kind=='boolean' and isinstance(value,bool)) or
                (kind in ('integer','number') and isinstance(value,(int,float)) and not isinstance(value,bool)))
            if kind=='boolean' and simple_value:
                editor = BoolSwitch()
                editor.setChecked(bool(value))
                read = lambda widget=editor:widget.isChecked()
            elif choices is not None:
                editor = ChoiceBox()
                options = choices
                for item in options:
                    editor.addItem(json.dumps(item,ensure_ascii=False),item)
                index = next((i for i,item in enumerate(options) if type(item)==type(value) and item==value),-1)
                if present and index<0:
                    editor.addItem(json.dumps(value,ensure_ascii=False),value)
                    index = editor.count()-1
                editor.setCurrentIndex(max(0,index))
                read = lambda widget=editor:deepcopy(widget.currentData())
            elif kind in ('string','integer','number') and simple_value and not any(k in prop for k in ('oneOf','anyOf')):
                editor = QLineEdit('' if not present else str(value))
                editor.setPlaceholderText(tr('输入文本') if kind=='string' else ('输入整数' if kind=='integer' else '输入数字'))
                if prop.get('examples'):
                    editor.setPlaceholderText('例如：'+str(prop['examples'][0]))
                if prop.get('writeOnly') or prop.get('format')=='password':
                    editor.setEchoMode(QLineEdit.EchoMode.Password)
                if kind=='string':
                    read = lambda widget=editor:widget.text()
                else:
                    def read(widget=editor,kind=kind):
                        result = json.loads(widget.text(),parse_constant=lambda value:None)
                        if isinstance(result,bool) or not isinstance(result,(int,float)) or (kind=='integer' and not isinstance(result,int)):
                            raise ValueError('数值参数格式不正确')
                        return result
            else:
                editor = QPlainTextEdit(json.dumps(value,ensure_ascii=False,indent=2) if present else '')
                editor.setPlaceholderText(tr('输入 JSON，例如 ["a", "b"]') if kind=='array' else tr('输入 JSON 对象，例如 {"key": "value"}'))
                editor.setMaximumHeight(110)
                read = lambda widget=editor:json.loads(widget.toPlainText())
            used.setChecked(present)
            editor.setEnabled(present)
            used.toggled.connect(editor.setEnabled)
            if prop.get('_nullable') and kind in ('string','integer','number','boolean') and (choices is None or isinstance(editor,BoolSwitch)):
                null = QCheckBox('null')
                null.setAccessibleName(name+' 发送 null')
                null.setChecked(present and value is None)
                null.setEnabled(present)
                used.toggled.connect(null.setEnabled)
                def enable_editor(_=None,editor=editor,used=used,null=null):
                    editor.setEnabled(used.isChecked() and not null.isChecked())
                used.toggled.connect(enable_editor)
                null.toggled.connect(enable_editor)
                enable_editor()
                layout.addWidget(null)
                read_value = read
                read = lambda read=read_value,null=null:None if null.isChecked() else read()
                if present and value is None and isinstance(editor,QLineEdit):
                    editor.clear()
            # Typing into an included field preserves an intentional empty value.
            tooltip = '<qt>'+html.escape(str(prop.get('description',''))).replace('\n','<br>')+'</qt>'
            editor.setToolTip(tooltip)
            editor.setAccessibleName(name)
            layout.addWidget(editor,1)
            help_text = parameter_help(prop,name in resolved.get('required',[]))
            if (notes or {}).get(name):
                help_text += '\n本用例：'+notes[name]
            hint = QLabel(help_text)
            hint.setTextFormat(Qt.TextFormat.PlainText)
            hint.setWordWrap(True)
            hint.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            hint.setStyleSheet('font-size: 12px;')
            content.addWidget(hint)
            label = QLabel(name+(' *' if name in resolved.get('required',[]) else ''))
            label.setTextFormat(Qt.TextFormat.PlainText)
            label.setToolTip(tooltip)
            self.form.addRow(label,row)
            self.fields[name] = (used,editor,read)

    def arguments(self):
        value = deepcopy(self._extra)
        for name,(used,editor,read) in self.fields.items():
            if used.isChecked():
                try:
                    value[name] = read()
                except (ValueError,TypeError) as exc:
                    raise ValueError(name+'：'+str(exc)) from exc
        return value


class ParameterEditor(QTabWidget):
    def __init__(self,parent=None):
        super().__init__(parent)
        self.form = ParameterForm()
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(self.form)
        self.addTab(scroll,tr('参数表单'))
        self.json = QPlainTextEdit('{}')
        self.addTab(self.json,tr('JSON 参数'))
        self.definition = QPlainTextEdit()
        self.definition.setReadOnly(True)
        self.addTab(self.definition,tr('接口定义'))
        self.expect = QPlainTextEdit('{}')
        self.expect.setPlaceholderText(tr('{"contains":["预期文字"],"json":[{"pointer":"/structuredContent/value","equals":1}]}'))
        self.expect.setToolTip(tr('支持 isError（默认 false）、contains、json（pointer/equals）；JSON 文本内容可加 source:"text" 和 index:0'))
        self.addTab(self.expect,tr('结果断言'))
        self._mode = 0
        self._loading = False
        self._schema = {}
        self.currentChanged.connect(self._switch)

    def set_case(self,operation,case):
        self._loading = True
        self._schema = operation['inputSchema']
        self._notes = case.get('parameter_notes',{})
        self.json.setPlainText(json.dumps(case.get('arguments',{}),ensure_ascii=False,indent=2))
        self.form.set_parameters(self._schema,case.get('arguments',{}),self._notes)
        self.definition.setPlainText(json.dumps(operation,ensure_ascii=False,indent=2))
        self.expect.setPlainText(json.dumps(case.get('expect',{}),ensure_ascii=False,indent=2))
        self._mode = 1 if self.currentIndex()==1 else 0
        self._loading = False

    def _switch(self,index):
        if self._loading or index not in (0,1) or index==self._mode:
            return
        try:
            if index==1:
                self.json.setPlainText(json.dumps(self.form.arguments(),ensure_ascii=False,indent=2))
            else:
                self.form.set_parameters(self._schema,json_object(self.json.toPlainText()),self._notes)
        except ValueError:
            self._loading = True
            self.setCurrentIndex(self._mode)
            self._loading = False
            return
        self._mode = index

    def case(self):
        arguments = self.form.arguments() if self._mode==0 else json_object(self.json.toPlainText())
        json.dumps(arguments,allow_nan=False)
        return dict(arguments=arguments,
                    expect=json_object(self.expect.toPlainText()))
