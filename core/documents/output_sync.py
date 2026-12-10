"""「产出文档同步」的纯逻辑：哪些改动算代码改动、同步任务的提示词。

用户原话（2026-12-08）：「一个新项目创建之后，每次修改代码自动完善 output 下的产出文档。但是不是记
流水账，而是按最新的建议和方案修改完善。保证产出是按最新的，只针对 markdown 文档，其他格式文档
不动，但是要补充一个内容一样的 markdown 文档」。

- 触发面（定时、排队、开关）在 :mod:`ui.work_products.output_sync`；
- 其它格式文档的 Markdown 副本在 :mod:`core.documents.markdown_twins`（同步前先补齐，之后只维护 Markdown）。
"""
import os
from pathlib import Path

from core.project.product_documents import markdown_outputs
from core.project.product_settings import product_output_dir
from .file_tasks import MAX_INSPECTED, document_checks
from .doc_style import prompt_sections

#: 这条 run 在 AI 输出里的名字；也是「同步 run 自己的改动不再触发同步」的识别依据
SYNC_LABEL = '产出文档同步'
#: 同步 run 能用的工具：只读写文件，不给命令——改文档用不着，也免得绕过目录限制
SYNC_TOOLS = ('Read', 'Glob', 'Grep', 'Edit', 'Write')
SYNC_DISALLOWED = ('Bash', 'Task', 'Agent', 'NotebookEdit', 'TodoWrite', 'ExitPlanMode')
#: 同步 run 的轮数上限：逐篇读文档、改若干处；超限多半是跑偏了
SYNC_MAX_TURNS = 40
#: 提示词里最多列多少个改动文件（其余只报个数，模型按需自己查）
MAX_LISTED_CHANGES = 60
#: 工作数据目录：里面的文件变了不算「修改代码」
_DATA_DIRS = ('.worknode', '.claude')

SYNC_SYSTEM_PROMPT = (
    '你负责维护本项目的产出文档：只依据读到的代码事实更新文档，不臆测、不编造；'
    '只改任务指定的产出目录里的 Markdown 文件，不改代码和其它文件；不执行命令、不运行测试。')


def code_changes(project_dir, changed_files) -> list[str]:
    """一次 run 真正改动的项目文件（相对项目根、正斜杠、排序去重）。

    只算「修改代码」：产出目录里的文档（同步 run 自己改的就是它们）、``.worknode`` / ``.claude``
    下的工作数据、项目之外的文件都不算——算进去同步 run 会自己触发自己。
    """
    if not project_dir:
        return []
    project = os.path.normcase(os.path.abspath(project_dir))
    output = os.path.normcase(os.path.abspath(product_output_dir(project_dir)))
    found = set()
    for path in changed_files or ():
        if not path:
            continue
        full = os.path.normcase(os.path.abspath(os.path.join(project_dir, str(path))))
        if not full.startswith(project + os.sep):
            continue
        parts = os.path.relpath(full, project).split(os.sep)
        if parts[0].casefold() in _DATA_DIRS or full == output or full.startswith(output + os.sep):
            continue
        found.add('/'.join(parts))
    return sorted(found, key=str.casefold)


def _change_list(changes) -> str:
    shown, hidden = list(changes)[:MAX_LISTED_CHANGES], max(0, len(changes) - MAX_LISTED_CHANGES)
    lines = [f'- {path}' for path in shown]
    if hidden:
        lines.append(f'- （另有 {hidden} 个文件未列出，需要时用 Glob / Grep 查看）')
    return '\n'.join(lines)


def build_sync_prompt(project_dir, changes=()) -> str:
    """同步任务的提示词：按代码现状改写产出目录里的 Markdown 文档，不写流水账。

    ``changes`` 为空 = 手动同步（没有具体的改动清单，让模型逐篇对照代码核对）。
    """
    output = product_output_dir(project_dir)
    documents = markdown_outputs(project_dir)
    output_name = os.path.relpath(output, project_dir).replace(os.sep, '/')
    if changes:
        trigger = ('## 刚发生的代码改动（相对项目根）\n\n' + _change_list(changes)
                   + '\n\n先读这些文件，弄清改了什么：接口、模块划分、数据结构、流程、配置项。')
    else:
        trigger = ('## 触发原因\n\n用户要求把产出文档同步到最新，没有给出具体的改动清单：'
                   '以当前代码为准，逐篇检查产出文档里与代码相关的内容是否仍然准确。')
    document_list = '\n'.join(
        f'- {os.path.relpath(path, project_dir).replace(os.sep, "/")}（{Path(path).stat().st_size} 字节）'
        for path in documents) or '（无）'
    parts = [
        f'把项目产出目录下的 Markdown 文档更新到与代码现状一致（{SYNC_LABEL}）。',
        f'项目目录：{project_dir}\n产出目录：{output}',
        trigger,
        '需要了解当前的计划与任务状态时，读 .worknode/schedule.md。',
        f'''## 要做的事

1. 逐篇看产出目录下的 Markdown 文档，找出讲到上述内容的地方（模块划分、接口契约、数据模型、流程、
   测试步骤、验收标准等）。
2. 按代码现状改写这些内容，让文档描述的就是现在最新的方案和实现：
   - 直接替换过时的段落、表格、图；新增的内容并进合适的章节；代码里已经不存在的内容删掉。
   - 文档里不写「本次修改了什么」「更新记录」「修订说明」这类流水账，也不新增变更日志章节——
     读者看到的始终是当下的完整方案。
   - 代码改动没有影响到的章节不动；文档已经是最新就不改，并在结论里说明。
3. 产出目录里的其它格式文档（Word / PPT / Excel / PDF）不要动；它们各有一份同名 Markdown，
   改那份 Markdown 即可。''',
        f'''## 限制

- 只修改产出目录 {output_name} 下的 .md 文件（图片放同名的 .assets 目录）；不改代码、配置和其它目录的任何文件。
- 不运行命令、不执行测试；结论只根据读到的代码。''',
        '## 产出目录现有的 Markdown 文档\n\n' + document_list,
        document_checks(documents[:MAX_INSPECTED],
                        heading='## 文档体检（宿主自动统计；改到相关章节时一并处理，不扩大修改范围）'),
        *prompt_sections(project_dir, editing=True),
        '## 结论\n\n最后用三五条说明：更新了哪些文档的哪些章节（一句话一条）；没有需要更新的也如实说明。',
    ]
    return '\n\n'.join(part for part in parts if part)
