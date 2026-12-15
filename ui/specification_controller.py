"""Coordinate one feature workspace through existing AI-assistant and run interfaces."""
from ui.i18n import tr
from pathlib import Path

from PyQt6.QtCore import QObject,Qt
from ui.widgets.qt import QInputDialog

from core.ai_module import ai_config
from core.ai_module.runtime_choices import panel_run_options,project_config_for_run
from core.specifications.store import SpecificationStore
from core.documents.importing import read_import
from core.specifications.model import parse_requirements,parse_tasks
from core.specifications.presets import PresetCatalog,builtin_preset
from core.specifications.prompts import build_stage_prompt,build_execution_prompt
from core.specifications.execution import record_execution,task_states,accept_verification,verification_document
from ui.components.ai_assistant import AIAssistant
from ui.components.specification_workspace import STAGES,SpecificationWorkspace
from ui.components.specification_templates_dialog import SpecificationTemplatesDialog
from ui.work_products.ai_runner import ProductsAIRunner
from utils.async_worker import run_cpu


class SpecificationController(QObject):
    def __init__(self,view,main_window=None,*,workspace_key=None,step_binding='',runner=None,catalog=None):
        super().__init__(view)
        self.view = view
        self.store = SpecificationStore(view.project_dir)
        self.catalog = catalog or PresetCatalog()
        self.default_preset = builtin_preset()
        self.feature = ''
        self.kind = 'requirements'
        self.step_binding = step_binding
        self.runner = runner or ProductsAIRunner(main_window,self,workspace_key=workspace_key)
        self.assistant = AIAssistant(view)
        self.assistant.hide()
        self.assistant.run_stop_requested.connect(self.runner.stop)
        self.assistant.window_opened.connect(self._assistant_opened)
        self._worker = None
        view.select_requested.connect(self.select)
        view.create_requested.connect(self.create)
        view.import_requested.connect(self.import_files)
        view.stage_requested.connect(self.request_stage)
        view.execute_requested.connect(self.request_execution)
        view.save_requested.connect(self.save)
        view.approve_requested.connect(self.approve)
        view.bind_requested.connect(self.bind)
        view.accept_requested.connect(self.accept)
        view.source_requested.connect(self.source)
        view.templates_requested.connect(self.templates)
        view.stop_button.clicked.connect(self.runner.stop)
        self.runner.state_changed.connect(view.set_busy)
        self.reload()

    def message(self,text):
        self.view.status.setText(str(text))

    def _assistant_opened(self):
        cfg = ai_config.load_config(str(self.store.project))
        self.assistant.set_model_choices(cfg.model,list((cfg.tier_models or {}).values()),cfg.effort)
        self.assistant.set_model_context(str(self.store.project),cfg)
        self.assistant.set_preset_choices(ai_config.preset_choices())

    def reload(self,feature=None,kind=None):
        features = self.store.features()
        feature = feature or self.feature or self.store.bound(self.step_binding) or (features[0]['id'] if features else '')
        self.view.set_features(features,feature)
        self._load(feature,kind or self.kind)

    def _load(self,feature,kind):
        if self.feature!=feature:
            self.view.tasks.clear()
        self.feature,self.kind = feature,kind
        self.assistant.set_scope((str(self.store.project), feature, kind))
        self.view.set_template(self.store.template(feature) if feature else self.default_preset)
        if not feature:
            self.view.load_document('',kind,'','', 'missing')
            self.view.set_tasks([],{})
            self.view.set_sources([])
            return
        text,digest = self.store.read(feature,kind)
        self.view.load_document(feature,kind,text,self.store.path(feature,kind),digest,
            approved=self.store.approved(feature,kind) if kind in ('requirements','design') else False,
            current=self.store.current(feature,kind))
        requirements = self.store.read(feature,'requirements')[0]
        tasks = self.store.read(feature,'tasks')[0]
        parsed = []
        if requirements and tasks:
            try:
                parsed = parse_tasks(tasks,parse_requirements(requirements))
            except ValueError as exc:
                self.message(exc)
        self.view.set_tasks(parsed,task_states(self.store,feature))
        self.view.set_sources(self.store.metadata(feature)['sources'])
        self.view.bind_button.setEnabled(bool(self.step_binding) and not self.runner.is_running)
        self.view.bind_button.setText(tr('已关联当前步骤') if self.step_binding and self.store.bound(self.step_binding)==feature else tr('关联当前步骤'))

    def select(self,feature,kind):
        if not self.view.ensure_saved():
            self.view.set_features(self.store.features(),self.feature)
            self.view.stage_buttons[self.kind].setChecked(True)
            return
        try:
            self._load(feature,kind)
        except (OSError,ValueError) as exc:
            self.message(exc)

    def create(self,title):
        if not self.view.ensure_saved():
            return
        try:
            self.reload(self.store.create(title,self.default_preset),'requirements')
            self.message('功能已创建。可导入已有需求资料，或点击“整理需求”描述要做的功能。')
        except (OSError,ValueError) as exc:
            self.message(exc)

    def templates(self):
        feature = self.feature
        current = self.store.template(feature) if feature else self.default_preset
        dialog = SpecificationTemplatesDialog(current,self.view,catalog=self.catalog,
            can_apply=not self.runner.is_running and self._worker is None)
        if dialog.exec() and dialog.selected_preset:
            self.apply_template(dialog.selected_preset,feature)
        dialog.deleteLater()

    def apply_template(self,preset,feature=None):
        if self.runner.is_running or self._worker is not None or not self.view.ensure_saved():
            return
        try:
            target = self.feature if feature is None else feature
            if target:
                self.store.apply_template(target,preset)
            self.default_preset = preset
            self.reload(target or None)
            self.message('已选用“'+preset['name']+'”。后续各阶段按此模板执行；已有文档需检查后保存并重新确认。')
        except (OSError,ValueError) as exc:
            self.message(exc)

    def import_files(self,paths):
        if self.runner.is_running or self._worker is not None or not self.view.ensure_saved():
            return
        if not self.feature:
            self.create(Path(paths[0]).stem)
        if not self.feature:
            return
        feature = self.feature
        self.view.set_busy(True)
        self.message('正在导入需求资料…')
        def work():
            added,errors,warnings = [],[],[]
            for path in paths:
                try:
                    imported = read_import(path)
                    if self.store.import_document(feature,imported):
                        added.append(imported.name)
                    warnings.extend(imported.warnings)
                except Exception as exc:
                    errors.append(Path(path).name+'：'+str(exc))
            return added,errors,warnings
        def finished(result):
            self._worker = None
            self.view.set_busy(False)
            self.reload()
            added,errors,warnings = result
            self.message(('已导入 '+str(len(added))+' 份资料；重复文件已跳过。原文件保留，点击“整理需求”生成可验收的规格。')
                +'\n'+'\n'.join(dict.fromkeys([*errors,*warnings])))
        def failed(error):
            self._worker = None
            self.view.set_busy(False)
            self.message(error)
        self._worker = run_cpu(work,finished,failed)

    def source(self,source):
        if not self.view.ensure_saved():
            return
        path = (self.store.directory(self.feature)/source['markdown']).resolve()
        if not path.is_relative_to(self.store.directory(self.feature)):
            self.message('资料路径超出当前功能')
            return
        try:
            self.view.show_source(source['name'],path.read_text(encoding='utf-8'),path)
        except OSError as exc:
            self.message(exc)

    def save(self):
        if not self.feature or self.view._source:
            return
        try:
            self.store.save(self.feature,self.kind,self.view.editor.toPlainText(),expected=self.view.baseline)
            self.reload()
            self.message('修改已保存；需求或设计变化后，下游文档需要更新并重新确认。')
        except (OSError,ValueError) as exc:
            self.message('保存失败：'+str(exc))

    def approve(self):
        if not self.view.ensure_saved():
            return
        try:
            self.store.approve(self.feature,self.kind)
            self.reload()
            self.message('当前版本已确认。后续开发将使用这一版需求与设计。')
        except (OSError,ValueError) as exc:
            self.message(exc)

    def bind(self):
        if not self.step_binding or not self.feature:
            return
        try:
            self.store.bind(self.feature,self.step_binding)
            self.reload()
            self.message('已关联。此步骤发起普通 AI 运行时，会复用该功能的规格与验收条件。')
        except (OSError,ValueError) as exc:
            self.message(exc)

    def request_stage(self,kind):
        if not self.feature or not self.view.ensure_saved():
            return
        feature = self.feature
        self.assistant.request_execution(dict(requirements='整理需求',design='生成开发设计',tasks='拆分开发任务',
            artifacts='生成交付说明')[kind],lambda text,permission,options:self._run_document(feature,kind,text,permission,options))

    def _run_document(self,feature,kind,text,permission,options):
        try:
            if kind=='requirements' and not text.strip() and not self.store.metadata(feature)['sources'] and not self.store.read(feature,kind)[0]:
                raise ValueError('请先导入需求文件，或在 AI 协助中填写功能描述')
            snapshot = self.store.snapshot(feature)
            prompt = build_stage_prompt(self.store,feature,kind,text)
            self.store.assert_snapshot(snapshot)
            kwargs = panel_run_options(ai_config.load_config(str(self.store.project)),options,permission)
            kwargs['spec_review_enabled'] = False  # The generated document has its own explicit approval action.
        except (OSError,ValueError) as exc:
            self.message(exc)
            return
        results = []
        def finished(code,error=''):
            if self.runner.cancelled or code or error or not results:
                self.message(error or ('已停止，保留原文档。' if self.runner.cancelled else '未生成有效文档，保留原文档。'))
                return
            try:
                self.store.save(feature,kind,'\n'.join(results),snapshot=snapshot,generated=True)
                if self.feature==feature and not self.view.dirty:
                    self.reload(feature,kind)
                    self.view.tabs.setCurrentIndex(0)
                self.message('文档已保存。需求和设计可编辑检查后点击“确认”；工作产出中可查看同一份文档。')
            except (OSError,ValueError) as exc:
                self.message(str(exc)+'；AI 输出仍可查看。')
        if not self.runner.run(prompt=prompt,cwd=self.store.project,run_label='规格开发 · '+dict(STAGES)[kind],
            assistant=self.assistant, assistant_scope=options.get('_assistant_scope'),
            output_widget=self.view.ensure_output(),on_result=results.append,on_finished=finished,
            readonly_task=True,**kwargs):
            self.message('AI 未启动，请确认项目工作区可用。')

    def request_execution(self,verification):
        if not self.feature or not self.view.ensure_saved():
            return
        feature,task_ids = self.feature,self.view.selected_tasks()
        try:
            self.store.execution_context(feature,task_ids)
        except (OSError,ValueError) as exc:
            self.message(exc)
            return
        self.assistant.request_execution('执行验证' if verification else '按规格开发',
            lambda text,permission,options:self._run_execution(feature,task_ids,verification,text,permission,options))

    def _run_execution(self,feature,task_ids,verification,text,permission,options):
        try:
            prompt,context,token = build_execution_prompt(self.store,feature,task_ids,verification=verification,note=text)
            cfg = ai_config.load_config(str(self.store.project))
            kwargs = panel_run_options(cfg,options,permission)
            resolved = project_config_for_run(cfg,options)
            tools = {key:getattr(resolved,key) for key in ('enable_hypium','enable_user_tool','enable_code_analysis',
                     'enable_ask_user','enable_history','enable_actions','enable_harmony_docs','enable_agent_memory','mcp_servers')}
        except (OSError,ValueError) as exc:
            self.message(exc)
            return
        results = []
        def finished(code,error=''):
            try:
                record = record_execution(self.store,feature,context=context,token=token,result='\n'.join(results),
                    verification=verification,error=error or (f'退出码 {code}' if code else ''),cancelled=self.runner.cancelled)
                self.store.save(feature,'verification',verification_document(self.store,feature),generated=True)
                if self.feature==feature and not self.view.dirty:
                    self.reload(feature,'verification' if verification else 'tasks')
                self.message(record.get('error') or '执行记录已保存。AI 报告通过后，请核对证据并点击“确认验收”。')
            except (OSError,ValueError) as exc:
                self.message(exc)
        if not self.runner.run(prompt=prompt,cwd=self.store.project,run_label='规格开发 · '+('验证' if verification else '开发'),
            assistant=self.assistant, assistant_scope=options.get('_assistant_scope'),
            output_widget=self.view.ensure_output(),on_result=results.append,on_finished=finished,
            specification_context=context,tools_config=tools,**kwargs):
            self.message('AI 未启动，请确认项目工作区可用。')

    def accept(self):
        if not self.feature:
            return
        note,ok = QInputDialog.getMultiLineText(self.view,tr('确认实际验收结果'),tr('请核对运行结果与证据，填写实际验收结论：'))
        if not ok:
            return
        try:
            accept_verification(self.store,self.feature,self.view.selected_tasks(),note)
            self.store.save(self.feature,'verification',verification_document(self.store,self.feature),generated=True)
            self.reload()
            self.message('验收结论已保存。可在“产出”阶段生成交付说明。')
        except (OSError,ValueError) as exc:
            self.message(exc)


def open_specification_workspace(project_dir,main_window=None,parent=None,*,workspace_key=None,step_binding='',feature='',kind='requirements'):
    owner = main_window if main_window is not None else parent
    windows = getattr(owner,'_specification_windows',None)
    if windows is None:
        windows = {}
        owner._specification_windows = windows
    key = str(Path(project_dir).resolve())
    view = windows.get(key)
    if view is None:
        view = SpecificationWorkspace(key,owner)
        view.controller = SpecificationController(view,main_window,workspace_key=workspace_key,step_binding=step_binding)
        windows[key] = view
    else:
        view.controller.step_binding = step_binding
        if not view.controller.runner.is_running:
            view.controller.runner._workspace_key = workspace_key
        if not view.dirty:
            view.controller.reload(feature or None,kind)
    if feature and not view.dirty:
        view.controller.reload(feature,kind)
    view.show()
    view.raise_()
    view.activateWindow()
    return view
