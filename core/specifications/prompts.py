"""Adapt the feature's frozen template set to WorkNode-owned documents and runs."""
import json
import re
import uuid

from .model import parse_requirements, parse_tasks

from .contracts import RULES
from .presets import stage_instructions


def _artifact_context(store, feature):
    parts = []
    for kind in ('requirements','design','tasks'):
        text,_ = store.read(feature,kind)
        if text:
            parts.append(f"### {store.path(feature,kind)}\n{text}")
    return '\n\n'.join(parts)


def build_stage_prompt(store, feature, kind, note=''):
    if kind not in RULES:
        raise ValueError('未知文档阶段')
    if kind in ('design','tasks') and not store.approved(feature,'requirements'):
        raise ValueError('请先确认需求，再继续设计和任务拆分')
    if kind=='tasks' and (not store.approved(feature,'design') or not store.current(feature,'design')):
        raise ValueError('请先更新并确认设计，再拆分任务')
    meta = store.metadata(feature)
    parts = [f"当前功能：{meta['title']}（{feature}）\n功能目录：{store.directory(feature)}",
             stage_instructions(store.template(feature),kind),
             '本次只读资料并在最终答复输出目标文档，宿主负责保存；不直接写入文件，不执行开发或测试。',
             f'本次补充要求：\n{note.strip()}' if note.strip() else '',_artifact_context(store,feature)]
    for relative in ('AGENTS.md','CLAUDE.md','.specify/memory/constitution.md'):
        path = store.project/relative
        if path.is_file():
            body = path.read_text(encoding='utf-8-sig')
            parts.append('项目约定（'+str(path)+'）：\n'+body[:12_000]
                         + ('\n【约定超预算，请按需读取原文件补全】' if len(body)>12_000 else ''))
    if kind=='requirements':
        remaining = 45_000
        for source in meta['sources']:
            path = store.directory(feature)/source['markdown']
            text = path.read_text(encoding='utf-8')
            excerpt = text[:max(0,remaining)]
            remaining -= len(excerpt)
            parts.append(f"### 原始需求资料：{source['name']}\n转换正文：{path}\n{excerpt}"
                + ('\n【正文超预算，必须按需读取上述转换文件补全，不可将节选视为全文】' if excerpt!=text else ''))
    if kind=='artifacts':
        parts.append('宿主保存的运行与验收记录（实际状态）：\n'+json.dumps(store.runs(feature),ensure_ascii=False))
    return '\n\n'.join(part for part in parts if part)


def build_execution_prompt(store, feature, task_ids, *, verification=False, note=''):
    context = store.execution_context(feature,task_ids)
    context['workflow_policy'] = stage_instructions(store.template(feature),'verification' if verification else 'develop',reference=False)
    token = uuid.uuid4().hex
    tasks = parse_tasks(store.read(feature,'tasks')[0],parse_requirements(store.read(feature,'requirements')[0]))
    selected = [task for task in tasks if task.id in context['task_ids']]
    from .execution import task_states
    states = task_states(store,feature)
    pending = {dep for task in selected for dep in task.dependencies} - set(context['task_ids'])
    if any(states.get(key) not in ('AI 已实现','AI 报告通过','已验收') for key in pending):
        raise ValueError('所选任务依赖其他任务，请一并勾选依赖任务')
    action = ('针对所选任务执行真实测试/验证，保存必要证据；发现缺口时报告，暂不修改业务代码。'
              if verification else '仅实现所选任务，先检查相关架构，再按依赖开发并进行必要验证。')
    prompt = '\n\n'.join([stage_instructions(store.template(feature),'verification' if verification else 'develop'),action,
        '只处理以下任务，需求与设计全文用于背景，不授权执行其余任务：\n'+'\n'.join(task.id+' '+task.title for task in selected),
        _artifact_context(store,feature),
        '进度由宿主管理：不要修改规格、设计、任务勾选或验收状态。上游勾选进度步骤由下方回执替代。'
        '测试证据存入当前项目 .worknode/ai_work/，返回真实命令、环境、退出码与证据路径；没有执行就明确报告未执行。',
        note.strip(),
        '最终答复末尾必须在代码围栏外返回唯一的 HTML 注释回执，逐项报告所选任务，不得省略或添加任务。\n'
        '<!-- WB_SPEC_RESULT\n'+json.dumps(dict(run_token=token,tasks=[dict(id=task.id,
            status='passed' if verification else 'implemented',conclusion='填写实际结论',evidence=[])
            for task in selected]),ensure_ascii=False)+'\n-->\n'
        'status 仅可为 implemented、passed、failed、blocked、not_run。仅实际验证通过可写 passed；'
        'evidence 为项目内实际证据文件的相对路径数组。回执只代表 AI 报告，验收由用户确认。'])
    from .execution import context_is_current
    if not context_is_current(context):
        raise ValueError('规格或流程模板已变化，请刷新后重新执行')
    return prompt,context,token


def parse_run_result(text, token, task_ids):
    from core.ai_module.execution_completion import unique_fields
    from core.markdown.fences import FenceState
    fence = FenceState()
    plain = []
    for line in text.splitlines(keepends=True):
        boundary = fence.update(line)
        plain.append('\n' if boundary or fence.in_fence else line)
    matches = re.findall(r'<!--\s*WB_SPEC_RESULT\s+(.*?)-->', ''.join(plain),re.S)
    if len(matches)!=1:
        raise ValueError('未收到唯一、完整的规格任务回执，已保留任务原状态')
    value = json.loads(matches[0],object_pairs_hook=unique_fields)
    if value.get('run_token')!=token or not isinstance(value.get('tasks'),list):
        raise ValueError('规格任务回执不属于本次执行')
    rows = value['tasks']
    if any(not isinstance(row,dict) for row in rows):
        raise ValueError('回执任务条目格式不正确')
    if len(rows)!=len(task_ids) or {row.get('id') for row in rows}!=set(task_ids):
        raise ValueError('回执任务与本次所选任务不一致')
    for row in rows:
        if row.get('status') not in ('implemented','passed','failed','blocked','not_run') or not isinstance(row.get('conclusion'),str) or not row['conclusion'].strip() or row['conclusion']=='填写实际结论':
            raise ValueError('回执缺少有效的执行状态或结论')
        if not isinstance(row.get('evidence',[]),list) or len(row.get('evidence',[]))>20 or any(not isinstance(path,str) for path in row.get('evidence',[])):
            raise ValueError('证据路径格式不正确')
    return rows
