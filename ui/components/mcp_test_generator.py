"""Owned AI drafting dialog; callbacks cross into Qt and stale runs are ignored."""
from copy import deepcopy
import threading
from uuid import uuid4

from PyQt6.QtCore import Qt,pyqtSignal
from PyQt6.QtWidgets import (QDialog,QVBoxLayout,QHBoxLayout,QFormLayout,QLabel,
                            QComboBox,QSpinBox,QPlainTextEdit,QPushButton)

from core.ai_module import run_ai,request_stop_ai,remove_client
from core.ai_module.service_profiles import config_for_service
from core.mcp_testing.ai_cases import build_prompt,parse_cases,generation_config,MAX_OUTPUT
from .ai_config_services import ConfigModelChoice
from .ai_model_catalog import AIModelCatalog


class McpTestGenerator(QDialog):
    arrived = pyqtSignal(object)

    def __init__(self,project,config,target,operations,connection=None,parent=None,
                 provider='claude',run_factory=None,catalog_factory=AIModelCatalog):
        super().__init__(parent)
        self.project,self.config,self.target = str(project),deepcopy(config),deepcopy(target)
        self.operations,self.connection = deepcopy(operations),deepcopy(connection)
        self._run = run_factory or run_ai
        self._key = None
        self._closed = False
        self._chunks = []
        self._final = ''
        self._error = ''
        self._size = 0
        self.generated = []
        self._models = {}
        self.setWindowTitle('AI生成测试')
        self.resize(680,500)
        layout = QVBoxLayout(self)
        hint = QLabel(f'根据 {target.name} 的使用说明和 {len(operations)} 个接口定义生成用例。\n'
                      '生成后可修改参数与期望结果；点击每条“接口测试”才会调用 MCP。')
        hint.setTextFormat(Qt.TextFormat.PlainText)
        hint.setWordWrap(True)
        layout.addWidget(hint)
        form = QFormLayout()
        self.provider = QComboBox()
        self.provider.addItem('Claude','claude')
        self.provider.addItem('ChatGPT（Codex）','chatgpt')
        self.provider.setCurrentIndex(max(0,self.provider.findData(provider)))
        form.addRow('AI 服务',self.provider)
        self.model_choice = ConfigModelChoice()
        form.addRow('模型',self.model_choice)
        self.count = QSpinBox()
        self.count.setRange(1,5)
        self.count.setValue(3)
        form.addRow('每个接口用例数',self.count)
        layout.addLayout(form)
        model_row = QHBoxLayout()
        self.model_status = QLabel()
        self.model_status.setWordWrap(True)
        model_row.addWidget(self.model_status,1)
        self.refresh_models = QPushButton('刷新模型')
        model_row.addWidget(self.refresh_models)
        layout.addLayout(model_row)
        layout.addWidget(QLabel('补充要求（可选）'))
        self.requirements = QPlainTextEdit()
        self.requirements.setPlaceholderText('例如：重点覆盖空结果、分页边界；不要填写凭证。')
        self.requirements.setMaximumHeight(110)
        layout.addWidget(self.requirements)
        self.status = QLabel('复用所选 AI 服务在项目中的配置和本机登录。生成会发送服务说明和接口定义。')
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setWordWrap(True)
        layout.addWidget(self.status,1)
        row = QHBoxLayout()
        row.addStretch()
        self.cancel_button = QPushButton('取消')
        self.cancel_button.clicked.connect(self.reject)
        row.addWidget(self.cancel_button)
        self.generate_button = QPushButton('生成测试用例')
        self.generate_button.clicked.connect(self.start)
        row.addWidget(self.generate_button)
        layout.addLayout(row)
        for button in self.findChildren(QPushButton):
            button.setAutoDefault(False)
        self.arrived.connect(self._event,Qt.ConnectionType.QueuedConnection)
        self.catalog = catalog_factory(self,view=self)
        self.provider.currentIndexChanged.connect(self._provider_changed)
        self.model_choice.currentIndexChanged.connect(self._remember_model)
        self.refresh_models.clicked.connect(lambda:self.catalog.refresh(force=True))
        self._load_model()
        self.catalog.set_context(project,self.config)
        # Closures retain only owned keys, never cancel unrelated AI calls.
        self.destroyed.connect(lambda:self._dispose())

    def get_run_options(self):
        return {'provider':self.provider.currentData()}

    def _remember_model(self):
        self._models[self.provider.currentData()] = self.model_choice.text()

    def _load_model(self):
        provider = self.provider.currentData()
        resolved = config_for_service(self.config,provider)
        self.model_choice.choices = []
        self.model_choice.allow_default = True
        self.model_choice.setText(self._models.get(provider,resolved.model or ''))

    def _provider_changed(self):
        self._load_model()
        self.catalog.refresh()

    def reset_model_catalog(self):
        self._load_model()

    def set_model_catalog(self,provider,choices):
        if provider==self.provider.currentData():
            selected = self.model_choice.text()
            self.model_choice.choices = list(choices)
            self.model_choice.setText(selected)
            self.model_status.setText('' if choices else '未返回模型列表，可使用已配置模型或服务默认模型。')
            self.refresh_models.setEnabled(self._key is None)

    def set_model_catalog_loading(self,provider):
        if provider==self.provider.currentData():
            self.model_status.setText('正在读取模型列表…')
            self.refresh_models.setEnabled(False)

    def set_model_catalog_error(self,provider,error):
        if provider==self.provider.currentData():
            self.model_status.setText('模型列表读取失败，可保留当前模型并生成，或刷新重试。')
            self.model_status.setToolTip(error)
            self.refresh_models.setEnabled(self._key is None)

    def _set_busy(self,busy):
        for control in (self.provider,self.model_choice,self.count,self.requirements,self.generate_button,self.refresh_models):
            control.setEnabled(not busy)
        self.cancel_button.setText('停止生成并关闭' if busy else '取消')

    def start(self):
        if self._key or self._closed:
            return
        try:
            prompt = build_prompt(self.target,self.operations,self.connection,self.count.value(),self.requirements.toPlainText())
            config = generation_config(self.project,self.config,self.provider.currentData(),self.model_choice.text())
        except (ValueError,TypeError) as exc:
            self.status.setText(str(exc))
            return
        self._chunks,self._final,self._error,self._size = [],'','',0
        key = self._key = 'mcp-test-generation:'+uuid4().hex
        self._set_busy(True)
        self.status.setText('AI 正在设计测试用例…')
        def emit(kind,*data):
            try:
                self.arrived.emit((key,kind,data))
            except RuntimeError:
                pass
        try:
            self._run(prompt,config,client_key=key,
                on_output=lambda text,subtype:emit('output',text,subtype),
                on_error=lambda message:emit('error',message),
                on_finished=lambda code:emit('finished',code))
        except Exception as exc:
            emit('error',str(exc))
            emit('finished',1)

    def _event(self,event):
        key,kind,data = event
        if self._closed or key!=self._key:
            return
        if kind=='output':
            text,subtype = data
            if subtype not in ('assistant','success'):
                return
            self._size += len(text.encode('utf-8'))
            if self._size>MAX_OUTPUT*2:
                self._error = 'AI 输出过长，请减少用例数后重试'
                self._cleanup_key()
                self._set_busy(False)
                self.status.setText(self._error)
                return
            if subtype=='success':
                self._final = text
            else:
                self._chunks.append(text)
        elif kind=='error':
            self._error = str(data[0])[:2000]
            self.status.setText(self._error)
        elif kind=='finished':
            self._cleanup_key()
            self._set_busy(False)
            if data[0]!=0 or self._error:
                self.status.setText('生成失败：'+(self._error or f'AI 退出码 {data[0]}')+'。可修改配置后重试。')
                return
            try:
                self.generated = parse_cases(self._final or '\n'.join(self._chunks),self.operations,self.count.value())
            except (ValueError,TypeError) as exc:
                self.status.setText(str(exc))
                return
            self.accept()

    def _cleanup_key(self):
        key,self._key = self._key,None
        if key:
            request_stop_ai(key)
            threading.Thread(target=remove_client,args=(key,),daemon=True,name='mcp-ai-draft-cleanup').start()

    def _dispose(self):
        self._closed = True
        self._cleanup_key()

    def done(self,result):
        self._dispose()
        super().done(result)
