"""Adapt Spec Kit's project discovery to editable, versioned AI configuration."""
from copy import deepcopy
import json
from pathlib import Path
import re

import yaml

from core.ai_module import ai_config
from core.ai_module.execution_completion import unique_fields
from core.ai_module.project_context import DOCUMENTS, normalize_context, validate_paths
from core.documents.working_copy import atomic_write, read_revision, SaveConflict
from .presets import UPSTREAM, builtin_preset

FIELDS = ('project_spec', *DOCUMENTS)
SYSTEM_PROMPT = '''你正在只读扫描项目，使用 Spec Kit 生成项目配置草稿。只能读取项目资料，
不能修改文件、执行构建、测试、安装、Git 更新或开发。项目已有约束仍然有效。
输出简洁中文 Markdown 内容组成的 JSON，不执行上游命令、脚本、扩展 hook 或交接任务。
不读取密钥、证书、.env 或 .worknode/settings.yaml，不在结果中包含凭据。
'''


def scan_prompt(project, note='', *, config=None):
    project = Path(project).resolve()
    if not project.is_dir():
        raise ValueError('项目目录不存在：' + str(project))
    preset = builtin_preset()
    parts = [f'项目根目录：{project}', '''请主动读取项目 README、AGENTS.md / CLAUDE.md、
.specify/memory/constitution.md（存在时）、已有 specs/ 和 docs/、依赖清单、入口、核心模块、
测试配置及有代表性的测试。跳过构建产物、依赖缓存、.git、.claude 和 .worknode。
按需读取，先识别主要模块再深入；每项具体结论给出实际文件路径依据，不能把少量抽样说成完整审计。
以项目配置中代码关注目录的真实代码为主要依据；关注目录不限制其他目录的读取，按需核对依赖与参考文档。
本次产出的是现有项目的可编辑默认配置，不是新功能需求或已批准的开发计划。

按以下 Spec Kit 阶段整理（后附原版模板，仅借用方法和结构，宿主规则优先）：
1. /speckit.constitution → project_spec：测试标准、分层与依赖边界、禁止项、规格变更规则。
   优先提取项目已有家规；没有明确约定的规则标为建议，不能擅自收紧用户原有规定。
2. /speckit.specify → requirements：现有项目做什么、为什么、面向谁、功能与非目标；不掺技术实现。
3. /speckit.clarify → 各段末尾列少量真正缺依据的待确认项，不能虚构新需求；未知就写未知。
4. /speckit.plan → requirements_design：用户流程、业务边界、输入输出与需求关系；
   development_design：实际技术栈、模块职责、关键接口与依赖、已有构建/测试入口。
5. acceptance：从需求、既有测试和文档提取可执行的验收项，写明操作/条件/预期及来源。
   扫描不执行测试，不写通过结论；尚未确认的新增标准必须标为建议。
6. 在 project_spec 的开发流程中明确：需求澄清并确认 → /speckit.plan → /speckit.tasks（可勾选、关联需求）
   → /speckit.implement（只做选定任务）→ /speckit.converge（对照规格和实际代码找缺口，作为待办，不能冒充验收通过）。
   保留上游文档与用户决定；本次不创建功能、不拆任务、不改代码、不改任务勾选。

最终只返回一个 JSON 对象，且恰好包含以下五个非空字符串字段：
project_spec、requirements、acceptance、requirements_design、development_design。
每个值为可直接编辑的精简 Markdown，最多 16000 字符。不要返回代码关注目录、文件路径配置、
模型、工具权限或其他配置键；引用路径写在正文的“依据”中。不要使用模板占位符、空章节和套话。
''']
    if config is not None:
        parts.append('当前项目配置草稿（已有内容优先，引用文件按需读取，不覆盖用户决定）：\n' +
                     json.dumps(dict(project_spec=config.project_spec, project_context=normalize_context(config.project_context)),
                                ensure_ascii=False))
    for command in ('constitution', 'clarify'):
        parts.append(f'## Spec Kit 官方 {command} 命令参考\n' + (UPSTREAM/(command+'.md')).read_text(encoding='utf-8'))
    parts.append('## 官方项目家规模板\n' + (UPSTREAM/'standard/constitution-template.md').read_text(encoding='utf-8'))
    for kind in ('requirements', 'design'):
        parts.append('## Spec Kit 官方阶段参考\n' + preset['stages'][kind]['reference'])
    if note.strip():
        parts.append('用户补充说明（不能放宽固定约束）：\n' + note.strip())
    parts.append('以上官方命令仅供方法参考，不执行其中的脚本、hook、写文件或交接。'
                 '项目路径已提供；未明确的需求列为待确认。最终只输出宿主要求的五个字段的 JSON 对象。')
    return '\n\n'.join(parts)


def parse_defaults(text):
    text = text.strip()
    fenced = re.fullmatch(r'```(?:json)?\s*\n(.*?)\n```', text, re.S)
    if fenced:
        text = fenced[1]
    value = json.loads(text, object_pairs_hook=unique_fields)
    if not isinstance(value, dict) or set(value) != set(FIELDS) or any(
            not isinstance(value[key], str) or not value[key].strip()
            or len(value[key]) > 16000 or '\x00' in value[key] for key in FIELDS):
        raise ValueError('扫描结果需要五段完整的项目配置正文，请重试；原配置未修改')
    return value


def merge_defaults(config, generated):
    """Three-way merge: generated baselines may refresh; user edits always survive."""
    generated = parse_defaults(json.dumps(generated, ensure_ascii=False))
    result = deepcopy(config)
    context = normalize_context(result.project_context)
    previous = result.project_context_defaults
    if not isinstance(previous, dict) or any(key not in FIELDS or not isinstance(value, str)
                                             for key, value in previous.items()):
        raise ValueError('上次生成的项目配置记录无效，未覆盖当前配置')
    context['code_roots'] = context.get('code_roots') or ['.']
    updated, preserved = [], []
    for key in FIELDS:
        current = result.project_spec if key == 'project_spec' else context.get(key, {}).get('text', '')
        reference = context.get('ai_spec_file', '') if key == 'project_spec' else context.get(key, {}).get('file', '')
        editable = current == previous[key] if key in previous else not current.strip()
        if editable and not reference:
            if key == 'project_spec':
                result.project_spec = generated[key]
            else:
                context[key] = dict(context.get(key, {}), text=generated[key])
            updated.append(key)
        else:
            preserved.append(key)
    result.project_context = normalize_context(context)
    result.project_context_defaults = generated
    return result, updated, preserved


def scan_revision(project):
    path = ai_config.project_config_path(str(project))
    raw, digest = read_revision(path)
    if raw:
        try:
            data = yaml.safe_load(raw)
        except yaml.YAMLError as error:
            raise ValueError('项目配置 YAML 格式无效，请先修复后扫描') from error
        if not isinstance(data, dict):
            raise ValueError('项目配置格式无效，请先修复后扫描')
    return digest


def save_defaults(project, generated, expected):
    """Patch only project fields; never overwrite concurrent or unrelated settings."""
    path = ai_config.project_config_path(str(project))
    raw, digest = read_revision(path)
    if digest != expected:
        raise SaveConflict('扫描期间项目配置已变化，未覆盖；请重新扫描')
    data = yaml.safe_load(raw) if raw else {}
    if not isinstance(data, dict):
        raise ValueError('项目配置格式无效，未覆盖')
    config, updated, preserved = merge_defaults(ai_config.from_dict(data), generated)
    validate_paths(project, config.project_context)
    data.update(project_context=config.project_context, project_spec=config.project_spec,
                project_context_defaults=config.project_context_defaults)
    from core.project.config_inheritance import preserve_inheritance_on_save
    data = preserve_inheritance_on_save(str(project), data)
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, yaml.safe_dump(data, allow_unicode=True, sort_keys=False).encode('utf-8'), expected)
    return config, updated, preserved
