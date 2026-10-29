"""Manifest-driven optional packages; the host contains no vendor-specific form."""
from copy import deepcopy

from PyQt6.QtWidgets import QCheckBox, QFormLayout, QGroupBox, QLabel, QPushButton

from core.ai_module.extensions import load_symbol, manifests
from .tool_directory_picker import ToolDirectoryPicker


def setting_at(value, path):
    for key in path.split('.'):
        value = value.get(key) if isinstance(value, dict) else None
    return value


def put_setting(value, path, entry):
    keys = path.split('.')
    for key in keys[:-1]:
        if not isinstance(value.get(key), dict):
            value[key] = {}
        value = value[key]
    value[keys[-1]] = entry


def description(text):
    label = QLabel(text)
    label.setWordWrap(True)
    return label


class ExtensionPanel:
    def __init__(self, dialog, layout, manifest):
        self.dialog, self.manifest = dialog, manifest
        self.config = None
        self.loading = False
        self.controls = {}
        self.fields = manifest.get('settings', [])
        self.group = QGroupBox(manifest.get('label', manifest['id']))
        form = QFormLayout(self.group)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        form.addRow(description(manifest.get('description', '')))
        self.feature_text = description('\n'.join(manifest.get('features', [])))
        form.addRow(self.feature_text)
        self.enabled = QCheckBox('启用此扩展')
        self.controls['enabled'] = self.enabled
        form.addRow(self.enabled)
        self.body = QGroupBox('功能与工具环境')
        body = QFormLayout(self.body)
        for capability in manifest.get('capabilities', []):
            field = capability['key'] + '.enabled'
            control = QCheckBox(capability['label'])
            control.setToolTip(capability.get('description', ''))
            self.controls[field] = control
            body.addRow(control)
            if capability.get('description'):
                body.addRow(description(capability['description']))
        for field in self.fields:
            if field['type'] == 'boolean':
                control = QCheckBox(field['label'])
                body.addRow(control)
            elif field['type'] == 'directory':
                control = ToolDirectoryPicker()
                body.addRow(field['label'] + '：', control)
                control.textChanged.connect(self.refresh_environment)
            else:
                continue
            self.controls[field['key']] = control
            control.setToolTip(field.get('description', ''))
            if field.get('description'):
                body.addRow(description(field['description']))
        refresh = QPushButton('重新检测工具环境')
        refresh.clicked.connect(self.refresh_environment)
        body.addRow(refresh)
        form.addRow(self.body)
        self.enabled.toggled.connect(self.body.setEnabled)
        for control in self.controls.values():
            dialog._hook_dirty(control)
        layout.addWidget(self.group)

    def load(self, config):
        self.config = config
        values = config.extensions.get(self.manifest['id'], {})
        self.loading = True
        try:
            for field, control in self.controls.items():
                value = setting_at(values, field)
                if isinstance(control, QCheckBox):
                    control.setChecked(value is True)
                else:
                    control.setText(value if isinstance(value, str) else '')
        finally:
            self.loading = False
        self.body.setEnabled(self.enabled.isChecked())
        self.refresh_environment()

    def collect(self, original):
        result = deepcopy(original) if isinstance(original, dict) else {}
        for field, control in self.controls.items():
            value = control.isChecked() if isinstance(control, QCheckBox) else control.text().strip()
            put_setting(result, field, value)
        return result

    def inspect(self, config, values=None):
        resolver = self.manifest.get('environment_resolver')
        if not resolver:
            return {}
        from core.ai_module.service_profiles import config_for_service
        resolved = config_for_service(config, self.manifest['id']) if self.manifest.get('provider') else config
        return load_symbol(resolver)(resolved, values if values is not None else self.collect({}))

    def refresh_environment(self, *_):
        if self.config is None or self.loading:
            return
        try:
            result = self.inspect(self.config)
        except (ImportError, OSError, ValueError, RuntimeError) as exc:
            result = {field.get('resolver_key'): {'error': str(exc)} for field in self.fields}
        for field in self.fields:
            control = self.controls.get(field['key'])
            if isinstance(control, ToolDirectoryPicker):
                control.show_detection(result.get(field.get('resolver_key'), {}))


class AIExtensions:
    def __init__(self, dialog, layout):
        self.panels = {name: ExtensionPanel(dialog, layout, manifest)
                       for name, manifest in manifests().items()}

    def load(self, config):
        for panel in self.panels.values():
            panel.load(config)

    def collect(self, config):
        result = deepcopy(config.extensions)
        for name, panel in self.panels.items():
            result[name] = panel.collect(result.get(name, {}))
        config.extensions = result
