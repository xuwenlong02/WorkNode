"""Service-specific project configuration, separate from the settings form pages."""
from ui.i18n import tr
import json

from PyQt6.QtCore import QObject, Qt
from ui.widgets.qt import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QApplication,
)

from core.ai_module.service_profiles import (
    config_for_service,
    store_service_config,
    validate_service_config,
)

from .ai_model_catalog import AIModelCatalog
from .tool_directory_picker import ToolDirectoryPicker
from core.ai_module.providers import SPECS, provider_family


class ConfigModelChoice(QComboBox):
    """Catalog selection that also preserves an existing gateway model setting."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setEditable(False)
        self.setMinimumContentsLength(12)
        self.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.setObjectName('aiConfigModel')
        self.choices = []
        self.allow_default = True
        self.setText('')

    def text(self):
        return self.currentData() or ''

    def setText(self, model):
        selected = model or ''
        was_blocked = self.blockSignals(True)
        self.clear()
        self.addItem(tr('服务默认模型'), '')
        self.model().item(0).setEnabled(self.allow_default)
        for item in self.choices:
            if self.findData(item.id) < 0:
                self.addItem(item.label, item.id)
                self.setItemData(self.count() - 1, item.id + '\n' + item.description, Qt.ItemDataRole.ToolTipRole)
        if selected and self.findData(selected) < 0:
            self.addItem(selected + '（已配置）', selected)
        self.setCurrentIndex(max(0, self.findData(selected)))
        self.blockSignals(was_blocked)


class AIConfigServices(QObject):
    def __init__(self, dialog):
        super().__init__(dialog)
        self.dialog = dialog
        self.provider = 'claude'
        self.catalog = AIModelCatalog(self, view=self)

    def build_selector(self, root):
        from core.ai_module.providers import refresh_providers
        refresh_providers()
        row = QHBoxLayout()
        row.addWidget(QLabel(tr('配置服务：')))
        self.selector = QComboBox()
        self.selector.setObjectName('aiConfigService')
        from core.ai_module.providers import SPECS
        for name, spec in SPECS.items():
            self.selector.addItem(spec.label, name)
        self.selector.currentIndexChanged.connect(self._switch)
        row.addWidget(self.selector)
        check = QPushButton(tr('检测连接'))
        check.clicked.connect(self.dialog._ping)
        row.addWidget(check)
        row.addStretch()
        root.addLayout(row)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        root.addWidget(self.hint)

    def build_codex_options(self, form):
        self.cli_path = ToolDirectoryPicker()
        self.cli_path.setDirectoryMode(False)
        self.cli_path.textChanged.connect(self._refresh_cli_detection)
        self.cli_path.setObjectName('aiConfigCodexPath')
        self.cli_path.setPlaceholderText(tr('自动查找本机 Codex；留空复用系统安装和登录'))
        self.timeout = QSpinBox()
        self.timeout.setRange(1, 600)
        self.timeout.setSuffix(' 秒')
        form.addRow(tr('服务 CLI 路径：'), self.cli_path)
        form.addRow(tr('服务请求超时：'), self.timeout)
        for control in (self.cli_path, self.timeout):
            self.dialog._hook_dirty(control)
        self.opencode_group = QGroupBox('OpenCode')
        fields = QFormLayout(self.opencode_group)
        self.agent = QComboBox()
        self.agent.addItems(['build', 'plan'])
        self.variant = QLineEdit()
        self.variant.setPlaceholderText(tr('服务默认；可用 variant 见所选模型说明'))
        self.start_timeout = QSpinBox()
        self.start_timeout.setRange(1, 600)
        self.start_timeout.setSuffix(' 秒')
        self.providers = QPlainTextEdit()
        self.providers.setObjectName('aiConfigOpenCodeProviders')
        self.providers.setPlaceholderText(tr('模型供应商 JSON；格式示例见 docs/OpenCode接入方案.md。密钥可使用 {env:变量名} 引用环境页。'))
        self.providers.setMinimumHeight(150)
        fields.addRow(tr('工作模式：'), self.agent)
        fields.addRow(tr('模型档位 variant：'), self.variant)
        fields.addRow(tr('服务启动超时：'), self.start_timeout)
        fields.addRow(tr('模型供应商：'), self.providers)
        self.setup = QPushButton(tr('复制受管目录的登录命令'))
        self.setup.setToolTip(tr('先保存配置，再将命令粘贴到项目终端；原生程序会引导登录和协议确认。'))
        self.setup.clicked.connect(self.copy_setup_command)
        fields.addRow(self.setup)
        form.addRow(self.opencode_group)
        for control in (self.agent, self.variant, self.start_timeout, self.providers):
            self.dialog._hook_dirty(control)

    def current_config(self, config):
        return config_for_service(config, self.provider)

    def collect(self, draft):
        if self.provider == 'chatgpt':
            if self.dialog.effort.currentIndex() == 0:
                draft.effort = ''
            draft.codex_cli_path = self.cli_path.text().strip()
            draft.codex_request_timeout = self.timeout.value()
        elif provider_family(self.provider) == 'opencode':
            try:
                providers = json.loads(self.providers.toPlainText() or '{}')
            except ValueError as exc:
                raise ValueError(SPECS[self.provider].label + ' 模型供应商 JSON 格式错误：' + str(exc)) from None
            draft.effort = ''
            options = {'cli_path': self.cli_path.text().strip(), 'request_timeout': self.timeout.value(),
                'start_timeout': self.start_timeout.value(), 'agent': self.agent.currentText(),
                'variant': self.variant.text().strip(), 'providers': providers}
            field = SPECS[self.provider].options_field
            setattr(draft, field, {**getattr(draft, field), **options})
        return store_service_config(self.dialog._config, draft, self.provider)

    def loaded(self):
        dialog = self.dialog
        from core.ai_module.providers import SPECS
        claude = SPECS[self.provider].claude_options
        config = self.current_config(dialog._config)
        dialog.model_edit.allow_default = not claude
        dialog.model_edit.setText(dialog.model_edit.text())
        opencode = provider_family(self.provider) == 'opencode'
        label = SPECS[self.provider].label
        options = getattr(config, SPECS[self.provider].options_field) if opencode else {}
        self.cli_path.setText(options.get('cli_path', '') if opencode else (config.codex_cli_path or ''))
        self.cli_path.setPlaceholderText(('自动查找 ' + label + ' CLI') if opencode else tr('自动查找本机 Codex；留空复用系统安装和登录'))
        self.timeout.setValue(int(options.get('request_timeout', 30) if opencode else config.codex_request_timeout))
        self.opencode_group.setVisible(opencode)
        self.opencode_group.setTitle(label)
        from core.ai_module.extensions import manifests
        manifest = manifests().get(SPECS[self.provider].extension, {})
        self.cli_path.setDirectoryMode(bool(manifest))
        self.setup.setVisible(bool(manifest.get('provider', {}).get('setup_module')))
        self.agent.setCurrentText(options.get('agent', 'build'))
        self.variant.setText(options.get('variant', ''))
        self.start_timeout.setValue(int(options.get('start_timeout', 25)))
        self.providers.setPlainText(json.dumps(options.get('providers', {}), ensure_ascii=False, indent=2))
        self.cli_path.setEnabled(not claude)
        self.timeout.setEnabled(not claude)
        self.hint.setText(tr('Claude：旧项目配置继续生效。项目配置、技能、MCP、追加提示词与附加目录为公共设置。') if claude else
            tr('ChatGPT（Codex）：模型、权限、推理强度、环境变量和 CLI 设置独立保存；复用本机 Codex 登录。'
            '置灰选项为 Claude 专有；项目配置、技能、MCP、追加提示词与附加目录共用。'))
        controls = [dialog.tool_search, dialog.tool_allowed, dialog.permission_prompt_tool,
                    dialog.prompt_preset, dialog.preset_preview, dialog.preset_combo, dialog.preset_btn,
                    dialog.fallback_edit, dialog.model_sync_btn, *dialog.tier_edits.values(),
                    dialog.price_input, dialog.price_output, dialog.price_cache_read, dialog.price_cache_write,
                    dialog.handoff_group, dialog.max_turns, dialog.max_budget, dialog.continue_cv,
                    dialog.max_thinking, dialog.thinking, dialog.output_format, dialog.store_flush]
        for control in controls:
            control.setEnabled(claude)
            control.setToolTip('' if claude else tr('Claude 专有设置；当前服务不支持此选项，原 Claude 配置会保留。'))
        dialog.effort.setEnabled(not opencode)
        if opencode:
            self.hint.setText(label + '：独立服务和会话；模型使用 供应商ID/模型ID。供应商认证在环境页设置。' + manifest.get('provider', {}).get('description', ''))
            for control in (dialog.price_input, dialog.price_output, dialog.price_cache_read, dialog.price_cache_write):
                control.setEnabled(True)
                control.setToolTip(tr('用于当前配置模型的实际单价；未配置时显示后端上报的估算费用。'))
        dialog.effort.blockSignals(True)
        dialog.effort.clear()
        dialog.effort.addItems(['low', 'medium', 'high', 'xhigh', 'max'] if claude else ['', 'low', 'medium', 'high', 'xhigh'])
        dialog.effort.setItemText(0, 'low' if claude else tr('服务默认'))
        if not claude:
            dialog.effort.setItemData(0, '')
        dialog.effort.setCurrentIndex(max(0, dialog.effort.findText(config.effort or ('medium' if claude else ''))))
        dialog.effort.blockSignals(False)
        if not claude:
            dialog.preset_preview.setPlainText(label + ' 使用自身的编码代理指令；下方追加内容和项目规格仍会发送。')
        dialog.ov_cli.setText(tr('由 claude-agent-sdk 自动探查') if claude else (('自动探查 ' + label + ' CLI') if opencode else '自动探查 Codex CLI（含 VS Code / Cursor 扩展）'))
        if not claude:
            from core.ai_module.main_sessions import main_session
            session = main_session(dialog._project_dir, '', self.provider)
            dialog.ov_session.setText(session or tr('(无)'))
            dialog.ov_resume.setText(tr('是') if session else tr('否'))
        for page, button in dialog._sync_buttons.items():
            if page == '工具':
                button.setEnabled(claude and bool(button.property('parentAvailable')))
        self._refresh_cli_detection()

    def _refresh_cli_detection(self, *_):
        panels = getattr(getattr(self.dialog, '_extensions', None), 'panels', {})
        panel = panels.get(SPECS[self.provider].extension)
        if panel is None:
            return
        from core.ai_module.extensions import manifests
        key = manifests().get(self.provider, {}).get('provider', {}).get('cli_resolver_key')
        if not key:
            return
        config = self.current_config(self.dialog._config)
        config.provider_options = {**config.provider_options, 'cli_path': self.cli_path.text().strip()}
        try:
            from core.ai_module.extensions import load_symbol
            resolver = panel.manifest.get('environment_resolver')
            result = load_symbol(resolver)(config, panel.collect({})) if resolver else {}
            self.cli_path.show_detection(result.get(key, {}))
        except (ImportError, OSError, RuntimeError, ValueError) as exc:
            self.cli_path.show_detection({'error': str(exc)})

    def _switch(self):
        selected = self.selector.currentData()
        if self.dialog._loading or selected == self.provider:
            return
        if selected not in SPECS:
            return
        if not self.dialog._confirm_config_changes('切换 AI 服务'):
            blocked = self.selector.blockSignals(True)
            self.selector.setCurrentIndex(self.selector.findData(self.provider))
            self.selector.blockSignals(blocked)
            return
        try:
            collected = self.dialog._collect_all()
        except ValueError as error:
            self.selector.blockSignals(True)
            self.selector.setCurrentIndex(self.selector.findData(self.provider))
            self.selector.blockSignals(False)
            QMessageBox.warning(self.dialog, tr('请先修正配置'), str(error))
            return
        self.dialog._config = collected
        self.provider = selected
        self.dialog.model_edit.choices = []
        self.dialog._load_pages()
        self.dialog._changes.checkpoint()
        self.dialog._set_status('gray', '检测中…', '')
        self.refresh_models()
        self.dialog._ping()

    def validate(self, config):
        for provider in ('claude', *config.service_profiles):
            if provider in SPECS:
                validate_service_config(config, provider)

    def refresh_models(self, force=False):
        config = self.snapshot()
        self.catalog.set_context(self.dialog._project_dir, config)
        if force:
            self.catalog.refresh(force=True)

    def snapshot(self):
        """Connection/catalog input never parses unrelated, unfinished MCP drafts."""
        draft = self.current_config(self.dialog._config)
        draft.model = self.dialog.model_edit.text()
        draft.effort = self.dialog.effort.currentText()
        draft.env_vars = self.dialog._env_collect()
        self.dialog._extensions.collect(draft)
        return self.collect(draft)

    def copy_setup_command(self):
        import sys
        import os
        import shlex
        def quote(value):
            return "'" + value.replace("'", "''") + "'"
        from core.ai_module.extensions import manifests, package_directory
        provider = manifests().get(self.provider, {}).get('provider', {})
        if not provider.get('setup_module'):
            return
        from core.ai_module import extension_setup
        args = [sys.executable, extension_setup.__file__, self.provider, '--packages', str(package_directory()),
                '--project', self.dialog._project_dir, 'login']
        command = '& ' + ' '.join(quote(arg) for arg in args)
        if os.name != 'nt':
            command = shlex.join(args)
        QApplication.clipboard().setText(command)
        self.dialog.model_status.setText(provider.get('setup_help', '初始化命令已复制，请先保存配置，再在项目终端执行。'))

    # AIModelCatalog view contract, reused by the assist window and this editor.
    def get_run_options(self):
        return {'provider': self.provider}

    def reset_model_catalog(self):
        self.dialog.model_edit.choices = []
        self.dialog.model_edit.setText(self.dialog.model_edit.text())

    def set_model_catalog(self, provider, choices):
        if provider == self.provider:
            model = self.dialog.model_edit
            selected = model.text()
            model.choices = list(choices)
            model.setText(selected)
            self.dialog.model_status.setText('' if choices else tr('服务未返回模型；可保留已配置模型或使用服务默认。'))
            self.dialog.model_refresh_btn.setEnabled(True)

    def set_model_catalog_loading(self, provider):
        if provider == self.provider:
            self.dialog.model_status.setText(tr('正在读取模型列表…'))
            self.dialog.model_refresh_btn.setEnabled(False)

    def set_model_catalog_error(self, provider, error):
        if provider == self.provider:
            self.dialog.model_status.setText(tr('模型列表加载失败，可保留当前配置或点击刷新重试。'))
            self.dialog.model_status.setToolTip(error)
            self.dialog.model_refresh_btn.setEnabled(True)
