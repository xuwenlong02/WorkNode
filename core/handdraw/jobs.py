"""Hand-drawn explainer settings and project feature choices."""
from pathlib import Path

from core import video_jobs
from core.video_jobs import (PROCESS_SESSION, STATUS_LABELS, TOKEN_FIELDS, append_usage,
                             read_usage, save_job, usage_summary)
from core.project.schedule_parser import parse_schedule


def jobs_dir(project):
    return Path(project) / '.worknode' / 'handdraw-videos'


def create_job(project, feature, content, *, seconds=60, landscape=True, voice='system'):
    if not project or not Path(project).is_dir():
        raise ValueError('请先选择有效项目')
    if not str(content).strip() and not str(feature).strip():
        raise ValueError('请填写讲解内容或选择一个功能点')
    if not 10 <= int(seconds) <= 600:
        raise ValueError('目标时长须为 10～600 秒')
    return video_jobs.create_job(jobs_dir(project), project, feature, content, seconds=seconds,
                                 landscape=landscape, voice=voice)


def list_jobs(project):
    return video_jobs.list_jobs(jobs_dir(project)) if project else []


def feature_choices(project):
    root = parse_schedule(str(Path(project) / '.worknode' / 'schedule.md')) if project else None
    result = []
    def visit(step, parents):
        for child in step.children:
            titles = (*parents, child.title)
            result.append((' / '.join(titles), '\n'.join(child.content)))
            visit(child, titles)
    if root:
        visit(root, ())
    return result
