"""「按模板生成」的任务清单：一次参考多个模板文件，生成多个文件。

用户原话（2026-12-08）「可以一次参考多个模板文件，生成多个文件，生成的文档默认放在项目根目录的
output 目录」。每个模板生成一个输出文件，全部放产出目录；同时选中的其它模板写进提示词当参考
（只借鉴结构和叫法，不把内容套进本模板）。

纯逻辑、零 Qt。模板的读取、填充协议与写盘在 :mod:`core.documents.file_templates`。
"""
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .file_templates import FileTemplate, template_prompt

REFERENCE_NOTE = '同时选中的其它模板（只参考它们的结构和叫法，不要把内容套进本模板；需要时自行 Read）：'


@dataclass(frozen=True)
class TemplateJob:
    """一个模板对应的一个输出文件。"""
    template: FileTemplate
    destination: str


def output_name(template_path, extension: str, now: datetime | None = None) -> str:
    """``<模板名>-生成-<年月日-时分秒-微秒><扩展名>``：同一批里多个模板、同一模板多次生成都不会撞名。"""
    stamp = (now or datetime.now()).strftime('%Y%m%d-%H%M%S-%f')
    return f'{Path(template_path).stem}-生成-{stamp}{extension}'


def plan_jobs(templates, output_dir, *, now: datetime | None = None) -> tuple[TemplateJob, ...]:
    """按勾选顺序给每个模板排一个输出文件；没有模板或输出文件已存在时报错。"""
    templates = tuple(templates)
    if not templates:
        raise ValueError('请至少勾选一个模板文件。')
    jobs = tuple(TemplateJob(template, str(Path(output_dir) / output_name(template.path, template.extension, now)))
                 for template in templates)
    for job in jobs:
        if Path(job.destination).exists():
            raise ValueError('输出文件已存在，请重新生成：' + job.destination)
    return jobs


def job_prompt(job: TemplateJob, instruction: str, siblings=()) -> str:
    """单个生成任务的提示词：模板内容 + 任务要求 + 同批其它模板（参考）。"""
    text = template_prompt(job.template, instruction)
    others = [Path(other.template.path) for other in siblings if other.template.path != job.template.path]
    if others:
        text += '\n' + REFERENCE_NOTE + '\n' + '\n'.join(f'- {path}' for path in others)
    return text


def combine_instruction(requirement: str, extra: str = '') -> str:
    """对话框里填的任务要求 + AI 协助窗口里补充的要求。"""
    requirement, extra = (requirement or '').strip(), (extra or '').strip()
    if requirement and extra:
        return requirement + '\n补充要求：\n' + extra
    return requirement or extra
