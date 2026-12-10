"""「按模板生成」的执行：每个模板一条只读 run，同一批按会话键在共享运行器里排队、逐个执行。

从原来的「按模板生成文件」页抽出来的通用能力（2026-12-08 用户要求去掉那个页面，改成各文档页
都能用的功能）。AI 只返回要替换的内容（JSON），解析、保留原模板格式、写盘都在本地——
协议与实现见 :mod:`core.documents.file_templates`。

结论走双通道（页面状态条 + AI 输出页）：真机事故（2026-11-19）「AI 执行结束了也没报错，
但没看到文件生成」——「未生成文件」只落在小状态条上会被后续输出冲掉。
"""
from pathlib import Path

from core.documents.file_templates import parse_replacements, write_template
from core.documents.template_tasks import TemplateJob, job_prompt
from ui.work_products.ai_requests import run_document_ai
from utils.async_worker import run_cpu

#: 模板生成的轮数上限：正常完成实测 7-14 次模型请求；无上限的 run 曾陷入工具死循环跑了整夜
GENERATE_MAX_TURNS = 60


def _conclude(page, text: str, *, warn: bool = True) -> None:
    page._report_ai_status(text)
    output = getattr(page, 'ai_output', None)
    if output is not None:
        try:
            output.append_markdown(('> ⚠️ ' if warn else '> ✅ ') + text.replace('\n', '\n> ') + '\n\n')
        except (RuntimeError, AttributeError):
            pass  # 输出控件已销毁 / 桩缺接口（切项目竞态、测试桩）——状态条已兜底


def _finish_job(page, project: str, job: TemplateJob, results: list) -> None:
    """run 结束：AI 的答复合法才写盘；停止、失败、答复不合法都不落文件并如实报告。"""
    name = Path(job.template.path).name
    if getattr(page._ai_runner, 'cancelled', False):
        _conclude(page, f'未生成文件（{name}）：任务已停止。')
        return
    try:
        replacements = parse_replacements(results[-1] if results else '', job.template)
    except ValueError as problem:
        _conclude(page, f'未生成文件（{name}）：' + str(problem))
        return
    current = lambda: page._project_dir == project   # 切了项目：文件照写，界面不动
    def saved(path):
        if current():
            page.refresh_files(keep=path)
        _conclude(page, '已生成：' + path if current() else '已生成（原项目）：' + path, warn=False)
    def failed(problem):
        _conclude(page, f'文件写入失败（{name}）：' + str(problem))
    run_cpu(lambda: write_template(job.template, replacements, job.destination), saved, failed)


def run_template_jobs(page, jobs, instruction: str, permission_mode: str, options) -> bool:
    """把一批模板任务排进页面的运行器。返回是否有任务启动；一个都排不进去时页面已给出提示。"""
    project = page._project_dir
    if not project or page._ai_runner is None or not jobs:
        return False
    started_any = False
    for index, job in enumerate(jobs):
        results: list = []
        def prepare(job=job):
            return dict(prompt=job_prompt(job, instruction, jobs))
        def finished(code, error='', job=job, results=results):
            if code or error:
                name = Path(job.template.path).name
                _conclude(page, '未生成文件（' + name + '）：' + (error or f'任务失败（code {code}）。'))
                return
            _finish_job(page, project, job, results)
        started = run_document_ai(page, '', f'按模板生成 · {Path(job.template.path).stem}', permission_mode,
                                  options, finished, on_result=results.append, readonly_task=True,
                                  max_turns=GENERATE_MAX_TURNS, prepare_request=prepare,
                                  activate_output=index == 0, report_queue=index > 0)
        started_any = started_any or started
    return started_any
