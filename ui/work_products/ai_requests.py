"""Shared model/permission configuration and output routing for document AI tasks."""
from ui.i18n import tr
from copy import deepcopy
import os

from core.ai_module import ai_config
from core.ai_module.runtime_choices import panel_run_options

# Office 评审修订的轮数上限：内容已全部进提示词，正常 1-3 轮即出 JSON；上限防
# 只读 run 陷入工具循环（对齐模板生成的 _GENERATE_MAX_TURNS，更紧）。
_OFFICE_REVIEW_MAX_TURNS = 30


def _configured_skills(cfg) -> list:
    """项目配置层技能清单（工作产出页无上下文清单覆盖，只看 cfg.skills）。"""
    return [s for s in (getattr(cfg, 'skills', None) or []) if s]


def _skills_for_run(page, cfg) -> list:
    """本次实际携带的技能：悬浮窗临时勾选 > 项目配置（对齐 start_work 语义）。"""
    temp = page.__dict__.get('_temp_skills')
    return list(temp) if temp is not None else _configured_skills(cfg)


def _tools_for_run(page, cfg) -> list:
    temp = page.__dict__.get('_temp_tools')
    if temp is not None:
        return list(temp)
    return list(getattr(cfg, 'allowed_tools', None) or [])


def _bind_run_choices_signals(page) -> None:
    """一次性接悬浮窗的技能/工具勾选信号（存页面临时态并回推显示）。

    2026-11-19 真机反馈：工作产出各页的悬浮窗技能一直是空的——同步函数只推
    模型/预设、从没推过技能，勾选信号也没接。与 start_work 的
    _on_window_skills_applied/_on_window_tools_applied 同款会话级临时语义。
    """
    if page.__dict__.get('_run_choices_bound'):
        return
    page.__dict__['_run_choices_bound'] = True
    assistant = getattr(page, 'ai_assistant', None)
    if assistant is None:
        return

    def skills_applied(skills):
        page.__dict__['_temp_skills'] = [s for s in (skills or []) if s] or None
        sync_assistant_choices(page)

    def tools_applied(tools):
        page.__dict__['_temp_tools'] = [t for t in (tools or []) if t] or None
        sync_assistant_choices(page)

    assistant.skills_applied.connect(skills_applied)
    assistant.tools_applied.connect(tools_applied)


def sync_assistant_choices(page):
    if page.ai_assistant is None:
        return
    _bind_run_choices_signals(page)
    cfg = ai_config.load_config(page._project_dir) if page._project_dir else ai_config.default_config()
    page.ai_assistant.set_model_choices(cfg.model, list((cfg.tier_models or {}).values()), cfg.effort)
    page.ai_assistant.set_model_context(page._project_dir, cfg)
    page.ai_assistant.set_preset_choices(ai_config.preset_choices())
    from ui.ai_config_dialog import _tool_catalog
    page.ai_assistant.set_run_choices(
        _configured_skills(cfg), _skills_for_run(page, cfg),
        _tool_catalog(cfg), _tools_for_run(page, cfg))


def ensure_ai_output(page, preview_factory):
    """Persist output separately for each project and retain active run targets."""
    if not page._project_dir:
        return None
    if page.ai_output is None:
        from ui.document_links import bind_preview_links
        key = os.path.normcase(page._project_dir)
        page.ai_output = page._ai_outputs.get(key)
        if page.ai_output is None:
            path = page._ai_output_file()
            page.ai_output = preview_factory()
            bind_preview_links(page.ai_output, page.tabs)
            page.ai_output.set_project_path(page._project_dir)
            page.ai_output._ai_output_path = str(path)
            page.ai_output._ai_output_error = page._report_ai_status
            try:
                history = path.read_text(encoding='utf-8')
            except FileNotFoundError:
                history = ''
            except (OSError, UnicodeError) as error:
                history = ''
                page._report_ai_status(f'AI 输出历史读取失败（{path}）：{error}')
            page.ai_output.set_markdown(history)
            page._ai_outputs[key] = page.ai_output
        page.tabs.addTab(page.ai_output, tr('✨ AI 输出'))
    return page.ai_output


def prune_ai_outputs(page):
    runner = page._ai_runner
    active = getattr(runner, 'output_widget', None)
    for key, output in list(page._ai_outputs.items()):
        retained = runner.owns_output(output) if hasattr(runner, 'owns_output') else output is active
        if output is not page.ai_output and not retained:
            del page._ai_outputs[key]
            output.deleteLater()


def run_file_edit(page, instruction, permission, options, *, files=(), current_file='', default_output='', on_finished=None, review_batch=None):
    from core.documents.file_tasks import build_file_task_prompt
    from core.documents.review_tasks import pending_reviews, feedback_contract, build_review_task_prompt, apply_feedback
    from core.documents.editable_documents import is_office_document
    project = page._project_dir
    files = tuple(files)
    # 本次调用先解析评审批次（原语义：review_batch 按 id 过滤最新状态；files 路径
    # 顺带发现未解决评审——files=() 表示全项目）。文件路径解析失败不阻断直接编辑
    # （batch=None）；review_batch 路径失败按原行为报错返回。
    batch = review_batch
    try:
        if batch is not None:
            allowed = {document: {note['id'] for note in notes} for document, notes in batch.items()}
            latest = pending_reviews(project, tuple(allowed))
            batch = {document: [note for note in notes if note['id'] in allowed[document]]
                     for document, notes in latest.items()}
            batch = {document: notes for document, notes in batch.items() if notes}
        else:
            batch = pending_reviews(project, files) or None
    except (OSError, ValueError) as error:
        if review_batch is not None:
            page._report_ai_status(str(error))
            return False
        batch = None  # Optional metadata cannot block an explicit file-edit task.
    # Office 文档（Word/PPT/Excel）不能按文本直接改：各自走「中间副本 → 结构化替换
    # → 修订副本」请求（顺序排队），文本评审走原路径。同一用户操作拆出的多个请求
    # 由这里统一汇报（report_queue=False），逐条刷「已排队」会让用户误以为排到了
    # 别的任务后面（真机反馈：「只有一个任务啊，排什么队」）。
    office_batch = {document: notes for document, notes in (batch or {}).items()
                    if is_office_document(document)}
    fanout = bool(office_batch)
    if office_batch:
        # 空字典（而非 None）：build_file_task_prompt 对 None 会逐文件回查评审，
        # 把刚分出去的 Office 意见又带回文本路径。
        batch = {document: notes for document, notes in (batch or {}).items()
                 if document not in office_batch}
        for document, notes in office_batch.items():
            _run_office_review_edit(page, document, notes, instruction, permission, options, on_finished,
                                    report_queue=False)
        if not batch and (review_batch is not None or (not files and not instruction.strip())):
            page._report_ai_status(f'已提交 {len(office_batch)} 个顺序任务（Office 评审修订），逐个执行。')
            return True  # 只有 Office 评审：请求已全部入队

    def prepare():
        nonlocal batch
        # 起跑时重查最新评审状态：排队等待期间意见可能已被人工处理/验收，陈旧
        # 快照会把已解决的再发给 AI（Office 分区保持调用时的决定——它们的独立
        # 请求已入队，这里只重解析文本部分）。
        if review_batch is not None:
            allowed = {document: {note['id'] for note in notes}
                       for document, notes in review_batch.items() if document not in office_batch}
            latest = pending_reviews(project, tuple(allowed))
            batch = {document: [note for note in notes if note['id'] in allowed[document]]
                     for document, notes in latest.items()}
            batch = {document: notes for document, notes in batch.items() if notes}
            prompt = build_review_task_prompt(project, batch, instruction)
        else:
            try:
                batch = pending_reviews(project, files)
            except (OSError, ValueError):
                batch = None  # Optional metadata cannot block an explicit file-edit task.
            if office_batch and batch:
                batch = {document: notes for document, notes in batch.items()
                         if document not in office_batch}
            prompt = build_file_task_prompt(project, instruction, files,
                                            current_file=current_file, default_output=default_output, reviews=batch)
            if batch:
                prompt += '\n\n' + feedback_contract(batch)
        return dict(prompt=prompt, fresh_session=bool(batch))
    try:
        prepared = prepare()
    except (OSError, ValueError) as error:
        page._report_ai_status(str(error))
        return False
    results = []
    def finished(code, error=''):
        feedback = ''
        if code == 0 and batch and not getattr(page._ai_runner, 'cancelled', False):
            try:
                applied, remaining = apply_feedback(project, batch, results[-1] if results else '')
                # 回填成功不打扰（状态在评审工作区可见）；只报未回填的（2026-11-20 拍板）
                if remaining:
                    feedback = f'；{remaining} 条评审未回填或已由人工更新'
            except (OSError, ValueError) as problem:
                feedback = '；评审回填未完成：' + str(problem)
        if page._project_dir == project:
            if on_finished is not None:
                on_finished()
            page._report_ai_status(f'文件任务结束（code {code}）' + (': ' + error if error else '；请核对逐文件修改结果。') + feedback)
        signal = getattr(page._ai_runner, 'reviews_changed', None)
        if signal is not None:
            signal.emit(project)
    label = '未解决评审' if review_batch is not None else f'文件修改 · {len(files)} 个勾选文件' if files else '指定文件任务'
    started = run_document_ai(page, prepared['prompt'], label, permission, options, finished,
                              on_result=results.append, fresh_session=prepared['fresh_session'],
                              prepare_request=prepare, report_queue=not fanout)
    if started and fanout:
        page._report_ai_status(f'已提交 {len(office_batch) + 1} 个顺序任务'
                               f'（Office 评审修订 {len(office_batch)} 份、文件修改 1 项），逐个执行。')
    return started


def _run_office_review_edit(page, document, notes, instruction, permission, options, on_finished, report_queue=True):
    """单份 Office 文档的评审修订请求：中间副本提示词 → replacements + 评审回填 → 修订副本。

    AI 只读（全部内容已进提示词，禁止直接改二进制源文件）；写回由宿主用
    ``write_template`` 生成「*-修订-*」兄弟文件，绝不覆盖源文件。
    """
    from pathlib import Path
    from core.documents.review_intermediate import (
        build_intermediate, build_office_review_prompt, parse_office_review, revision_destination)
    from core.documents.file_templates import write_template
    project = page._project_dir
    results = []
    state = {}  # prepare 时捕获的模板：完成回写必须用 AI 实际看到的同一份字段清单
    # （现场重解析会让 write_template 的源文件 digest 校验自洽失效——外部改动保护失明）

    def prepare():
        _, template = build_intermediate(document)
        state['template'] = template
        return dict(prompt=build_office_review_prompt(document, template, notes, instruction))

    def finished(code, error=''):
        try:
            if code or error or getattr(page._ai_runner, 'cancelled', False):
                page._report_ai_status(f'评审修订未完成（{document}）：' + (error or '任务已停止或失败。'))
                return
            template = state.get('template')
            if template is None:
                page._report_ai_status('评审修订未回写（' + document + '）：请求未正常启动。')
                return
            answer = results[-1] if results else ''
            replacements, _feedback = parse_office_review(answer, template, document, notes)
        except (OSError, ValueError) as problem:
            page._report_ai_status('评审修订未回写（' + document + '）：' + str(problem))
            return
        written = ''
        if replacements:
            try:
                destination = revision_destination(document, template.extension)
                write_template(template, replacements, str(destination))
                written = str(destination)
            except (OSError, ValueError) as problem:
                # 写回失败时意见不得标 ai_done（AI 声称的修改并未落盘）
                page._report_ai_status('修订副本写入失败（' + document + '）：' + str(problem) + '；评审保持原状态。')
                return
        feedback = ''
        try:
            from core.documents.review_tasks import apply_feedback
            applied, remaining = apply_feedback(project, {document: notes}, answer)
            if remaining:
                feedback = f'；{remaining} 条评审未回填或已由人工更新'
        except (OSError, ValueError) as problem:
            feedback = '；评审回填未完成：' + str(problem)
        page._report_ai_status(('已生成修订副本：' + written if written else '本次无需生成修订副本')
                               + feedback + '。原文件未改动；AI完成仍需人工验收。')
        if on_finished is not None:
            on_finished()
        signal = getattr(page._ai_runner, 'reviews_changed', None)
        if signal is not None:
            signal.emit(project)

    return run_document_ai(page, '', f'评审修订 · {Path(document).name}', permission, options, finished,
                           on_result=results.append, readonly_task=True, prepare_request=prepare,
                           report_queue=report_queue, max_turns=_OFFICE_REVIEW_MAX_TURNS)


def run_document_ai(page, prompt, label, permission_mode, options, on_finished, *, on_result=None, on_usage=None, max_turns=None, readonly_task=False, activate_output=True, fresh_session=False, prepare_request=None, report_queue=True):
    if page._ai_runner is None or not page._project_dir:
        return False
    cfg = ai_config.load_config(page._project_dir)
    # 技能/工具随本次发送读取（悬浮窗临时勾选 > 项目配置），readonly run 由
    # readonly_config 自行剥除技能（模板生成契约：只返回 JSON）
    options = {**(options or {})}
    options.setdefault('skills', _skills_for_run(page, cfg))
    options.setdefault('tools', _tools_for_run(page, cfg))
    kwargs = panel_run_options(cfg, deepcopy(options), permission_mode)
    if on_result is not None:
        kwargs['on_result'] = on_result
    if on_usage is not None:
        kwargs['on_usage'] = on_usage
    if max_turns is not None and kwargs.get('provider') == 'claude':
        kwargs['max_turns'] = max_turns
    if readonly_task:
        kwargs['readonly_task'] = True
    if fresh_session:
        kwargs['fresh_session'] = True
    if prepare_request is not None:
        kwargs['prepare_request'] = prepare_request
    output = page._ensure_ai_output()
    if activate_output:
        page.tabs.setCurrentWidget(output)
    queued = page._ai_runner.is_running
    started = page._ai_runner.run(prompt=prompt, cwd=page._project_dir, run_label=label,
                                  assistant=getattr(page, 'ai_assistant', None), assistant_scope=(options or {}).get('_assistant_scope'),
                                  output_widget=output, on_finished=on_finished, **kwargs)
    if not started:
        page._report_ai_status('AI 正在运行中（或宿主不可用），请稍后再试')
    elif queued and report_queue:
        # report_queue=False：同一用户操作拆出的内部批次（如 Office 评审修订 + 文件
        # 修改）由调用方统一汇报，逐条刷「已排队」会让用户以为排到了别的任务后面。
        page._report_ai_status('任务已排队，当前任务继续执行，完成后自动处理。')
    return started
