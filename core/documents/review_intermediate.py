"""Office 评审中间副本：字段清单 → Markdown 副本 → 锚点回映射 → 结构化修订回写。

评审锚点本质是文本行（``reviews.make_anchor``），Word/PPT/Excel 是二进制，直接评审
无从落地（doc_page 打开这类文档时评审上下文被清空的根因）。本模块用模板机制的
「字段清单」（``file_templates.inspect_template``，每个可编辑位置一个稳定 id）把文档
渲染成 Markdown 中间副本：每个字段一块，id 写在注释行、正文是字段值——

- **评审**：在副本上点行加意见，锚点即字段值文本（原有锚点机制原样工作）；
- **修订**：AI 走模板的 replacements 协议（只返回 id→新值，格式保留由
  ``write_template`` 本地完成），评审回填（review_results）合并进同一份 JSON；
- **写回**：生成「*-修订-*」兄弟文件，**绝不覆盖源文件**（对齐 write_template
  的既有不变量；原文件多半正被 OnlyOffice 打开，原地改写还会冲突）。

意见落盘仍以**源文件路径**为键（DocumentReviewStore），锚点文本指向中间副本；
``file_review_comments`` 对 Office 文档改为「重建副本后按原文重定位」——源文件
被编辑过也能靠 exact 文本找回位置，找不到的按既有语义显示「需重新核对」。
"""
from __future__ import annotations

from datetime import datetime
import json
from pathlib import Path
import re

from .editable_documents import is_office_document
from .file_templates import FileTemplate, inspect_template, parse_replacements

# 空字段在副本里的占位文字（可被选中评审；回映射时还原为「空值字段」）
EMPTY_PLACEHOLDER = '（空）'

_BANNER = (
    '> 📝 Office 评审副本（自动生成，请勿直接编辑此副本）。源文件：`{name}`\n'
    '> 每块上方的 `id` 注释行是修订定位键；开启评审模式后点击正文行添加意见。\n'
    '> AI 处理意见后生成「*-修订-*」新文件，**不改动源文件**；图片、样式与未提及位置原样保留。\n'
)

# (resolved path, mtime, size) → (markdown, template)；评审工作区刷新会逐文档解析，
# 无缓存时每次 refresh 都重新解包 Office 文档（大文件卡 UI）
_CACHE: dict = {}


def intermediate_markdown(template: FileTemplate) -> str:
    """把字段清单渲染成 Markdown 中间副本（id 注释行 + 字段值正文）。"""
    blocks = [_BANNER.format(name=Path(template.path).name)]
    for field in template.fields:
        value = field['value']
        text = '' if value is None else str(value)
        blocks.append(f"<!-- wb-field: {field['id']} -->\n{text or EMPTY_PLACEHOLDER}\n")
    return '\n'.join(blocks)


def build_intermediate(document) -> tuple[str, FileTemplate]:
    """解析 Office 文档并生成中间副本（按 mtime+size 缓存）。

    依赖缺失 / 文件超限等由 ``inspect_template`` 抛出可读 ValueError。
    """
    path = Path(document)
    key = str(path.resolve())
    stat = path.stat()
    signature = (stat.st_mtime_ns, stat.st_size)
    cached = _CACHE.get(key)
    if cached is not None and cached[0] == signature:
        return cached[1], cached[2]
    template = inspect_template(key)
    text = intermediate_markdown(template)
    _CACHE[key] = (signature, text, template)
    return text, template


def forget_intermediate(document) -> None:
    """源文件被修订（如生成修订副本后）时丢弃缓存，下次现读。"""
    _CACHE.pop(str(Path(document).resolve()), None)


def _normalized(text: str) -> str:
    return text.strip('\r\n')


def anchor_field(anchor, template: FileTemplate):
    """评审锚点 → 字段 id：先精确等值，再唯一包含；歧义/未命中返回 None。"""
    exact = _normalized(anchor.get('exact', ''))
    if not exact:
        return None
    equals, contains = [], []
    for field in template.fields:
        value = field['value']
        text = '' if value is None else str(value)
        rendered = text or EMPTY_PLACEHOLDER
        if _normalized(rendered) == exact:
            equals.append(field['id'])
        elif exact in rendered:
            contains.append(field['id'])
    if len(equals) == 1:
        return equals[0]
    if not equals and len(contains) == 1:
        return contains[0]
    return None


def build_office_review_prompt(document, template: FileTemplate, notes, instruction: str = '') -> str:
    """Office 文档的评审修订提示词：replacements + review_results 合并协议。"""
    from .reviews import format_review_comments, unresolved_comments
    notes = unresolved_comments(notes)
    if not notes:
        raise ValueError('当前文件没有待处理的评审意见')
    fields = [{'id': field['id'], 'value': field['value']} for field in template.fields]
    return ('请依据评审意见修订 Office 文档的内容。文档解析与写回由宿主完成，AI 不直接修改该文件。\n'
            '目标文件（绝对路径，仅作背景；禁止编辑）：' + json.dumps(str(document), ensure_ascii=False) + '\n'
            '最终答复必须包含一个 JSON 代码围栏，且只含一个 JSON 对象，两个键：\n'
            '- "replacements"：[{"id":"位置ID","value":"新内容"}]。id 必须来自下方清单；只返回需要修改的位置，'
            '保留无需更改的标题、标签和样式；空位置可以填写；数字和布尔值用 JSON 原生类型；'
            '不要生成电子表格公式。\n'
            '- "review_results"：[{"document":"原绝对路径","id":"意见ID","status":"ai_done|blocked|pending",'
            '"conclusion":"具体修改、验证或未解决原因"}]。逐条覆盖本次意见；AI 不得设置 done；'
            '无法定位或需要人工判断的返回 blocked 并说明，不要猜改。\n'
            '没有可修改位置时 replacements 允许为空列表，但 review_results 仍须逐条给出。\n\n'
            '文档内容（id 与 replacements.id 对应）：\n' + json.dumps(fields, ensure_ascii=False)
            + '\n\n评审意见：\n' + format_review_comments(notes)
            + ('\n\n补充要求：\n' + instruction.strip() if instruction.strip() else ''))


def _extract_replacements(text: str, template: FileTemplate) -> dict:
    """从合并 JSON 里取 replacements 并复用模板协议校验（空列表合法）。"""
    candidates = [text.strip()] if text.lstrip().startswith('{') else []
    candidates += re.findall(r'```(?:json)?\s*\n([\s\S]*?)\n```', text)
    payloads = []
    for value in dict.fromkeys(candidates):
        try:
            data = json.loads(value)
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict) and 'replacements' in data:
            payloads.append(data)
    if len(payloads) != 1:
        raise ValueError('AI 未返回唯一有效的 JSON 结果（含 replacements），评审保持原状态')
    rows = payloads[0]['replacements']
    if not isinstance(rows, list) or len(rows) > 3000:
        raise ValueError('replacements 必须是列表')
    if not rows:
        return {}
    return parse_replacements(json.dumps({'replacements': rows}, ensure_ascii=False), template)


def parse_office_review(text, template, document, notes) -> tuple[dict, dict]:
    """解析合并 JSON：replacements（模板协议校验）+ review_results（评审回填校验）。

    review_results 复用 ``review_tasks.parse_feedback``（同一围栏文本、同一批意见），
    未覆盖的意见保持原状态由宿主按未处理汇报。
    """
    from .review_tasks import parse_feedback
    replacements = _extract_replacements(text, template)
    feedback = parse_feedback(text, {str(document): notes})
    return replacements, feedback


def revision_destination(document, extension: str) -> Path:
    """「*-修订-时间戳*」兄弟文件名（扩展名跟随模板格式；不覆盖任何已有文件）。"""
    path = Path(document)
    stem = path.stem + '-修订-' + datetime.now().strftime('%Y%m%d-%H%M%S')
    candidate = path.with_name(stem + extension)
    serial = 1
    while candidate.exists():
        candidate = path.with_name(f'{stem}-{serial}{extension}')
        serial += 1
    return candidate


def office_review_source(document) -> str:
    """Office 文档的评审定位源：中间副本（构建失败返回空串，意见保留、位置失效）。"""
    if not is_office_document(str(document)):
        return ''
    try:
        return build_intermediate(document)[0]
    except (OSError, ValueError):
        return ''
