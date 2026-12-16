"""Human-readable query forms; the real MCP schema remains inspectable."""
from ui.i18n import tr
import json
from PyQt6.QtCore import pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import QWidget, QFormLayout, QLineEdit, QCheckBox, QSpinBox, QPlainTextEdit, QLabel

LABELS = dict(directory='索引项目', qualified_name='目标符号', name='符号名称', type='节点 / 关系类型',
              file_pattern='源码路径包含', count_only='只统计数量', limit='结果上限', edge_type='关系类型',
              direction='追踪方向', depth='追踪跳数', node_type='节点类型', exclude_structural='排除结构关系',
              source='来源符号包含', target='目标符号包含', sql='只读查询', node_id='符号 ID（消歧，选填）', compact='按文件紧凑分组')
FIELDS = {
    'index_rebuild': ['directory'], 'symbol_search': ['name', 'type', 'file_pattern', 'count_only', 'limit'],
    'symbol_context': ['qualified_name', 'node_id', 'edge_type', 'limit'],
    'code_overview': ['directory', 'limit'], 'signature_check': ['qualified_name', 'node_id', 'limit'],
    'symbol_inbound': ['qualified_name', 'node_id', 'edge_type', 'limit', 'compact'],
    'symbol_outbound': ['qualified_name', 'node_id', 'edge_type', 'limit', 'compact'],
    'symbol_trace': ['qualified_name', 'node_id', 'direction', 'edge_type', 'depth', 'limit', 'compact'],
    'symbol_unreferenced': ['node_type', 'edge_type', 'exclude_structural', 'limit'],
    'edge_search': ['type', 'source', 'target', 'limit'], 'graph_stats': [],
    'graph_query': ['sql', 'limit'], 'impact_analysis': ['qualified_name', 'node_id', 'direction', 'edge_type', 'depth', 'limit', 'compact'],
}


class ToolParameterEditor(QWidget):
    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._form = QFormLayout(self)
        self._form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        self._inputs = {}

    def _emit_change(self, *_args):
        self.changed.emit()

    def set_tool(self, name, values, schema=None):
        while self._form.rowCount():
            self._form.removeRow(0)
        self._inputs = {}
        properties = (schema or {}).get('properties') or {}
        fields = list(FIELDS.get(name, properties.keys()))
        if name != 'index_rebuild':
            fields.extend(key for key in properties if key not in fields and key not in ('db_path', 'project'))
        if not fields:
            hint = QLabel(tr('该能力无需查询参数，点击“执行”即可读取当前项目的图谱信息。'))
            hint.setWordWrap(True)
            hint.setObjectName('mutedText')
            self._form.addRow(hint)
        for key in fields:
            spec, value = properties.get(key, {}), values.get(key)
            if key in ('count_only', 'exclude_structural', 'compact') or spec.get('type') == 'boolean':
                widget = QCheckBox()
                widget.setChecked(bool(value))
                widget.toggled.connect(self._emit_change)
            elif key != 'node_id' and (key in ('depth', 'limit') or spec.get('type') in ('number', 'integer')):
                widget = QSpinBox()
                widget.setRange(int(spec.get('minimum', 1)), int(spec.get('maximum', 10 if key == 'depth' else 500)))
                widget.setValue(int(value if value is not None else 100 if key == 'limit' else 1))
                widget.valueChanged.connect(self._emit_change)
            elif key == 'direction' or spec.get('enum'):
                widget = ChoiceBox()
                for entry in spec.get('enum') or (['both', 'inbound', 'outbound'] if name == 'impact_analysis' else ['inbound', 'outbound']):
                    label = {'both': '上游与下游', 'inbound': '谁引用它 / 上游', 'outbound': '它引用谁 / 下游'}.get(entry, str(entry))
                    widget.addItem(label, entry)
                widget.setCurrentIndex(max(0, widget.findData(value)))
                widget.currentIndexChanged.connect(self._emit_change)
            elif key == 'sql':
                widget = QPlainTextEdit()
                widget.setPlainText(str(value or ''))
                widget.setMinimumHeight(110)
                widget.textChanged.connect(self._emit_change)
            else:
                widget = QLineEdit()
                widget.setText(json.dumps(value, ensure_ascii=False) if isinstance(value, (list, dict)) else str(value or ''))
                widget.setPlaceholderText(tr('选填') if key not in (schema or {}).get('required', []) else tr('必填'))
                if key == 'directory' and name == 'index_rebuild':
                    widget.setReadOnly(True)
                widget.textChanged.connect(self._emit_change)
            widget.setToolTip(spec.get('description', '') or LABELS.get(key, key))
            self._inputs[key] = widget
            label = '概览目录（相对路径）' if name == 'code_overview' and key == 'directory' else LABELS.get(key, key)
            self._form.addRow(label, widget)

    def values(self):
        result = {}
        for key, widget in self._inputs.items():
            if isinstance(widget, QCheckBox):
                result[key] = widget.isChecked()
            elif isinstance(widget, QSpinBox):
                result[key] = widget.value()
            elif isinstance(widget, ChoiceBox):
                result[key] = widget.currentData()
            else:
                value = widget.toPlainText().strip() if isinstance(widget, QPlainTextEdit) else widget.text().strip()
                if value:
                    if key == 'node_id':
                        try:
                            value = int(value)
                        except ValueError:
                            pass
                    if key == 'edge_type' and value.startswith('['):
                        try:
                            value = json.loads(value)
                        except ValueError:
                            pass
                    result[key] = value
        return result
