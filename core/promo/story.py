"""Data-only storyboards. The model never supplies filenames, code or render arguments."""
import json
import re
from pathlib import Path

from core import video_jobs

MOVIE = 'promo.mp4'
MAX_IMAGES = 8


def jobs_dir(project):
    return Path(project) / '.worknode' / 'promo-videos'


def create(project, prompt, *, seconds, landscape, voice, provider, images, brand):
    if not project or not Path(project).is_dir():
        raise ValueError('请先选择有效项目')
    if not prompt.strip():
        raise ValueError('请填写宣传视频提示词')
    if len(images) > MAX_IMAGES or not 10 <= seconds <= 120:
        raise ValueError('最多添加 8 张图片，时长范围为 10～120 秒')
    return video_jobs.create_job(jobs_dir(project), project, brand, prompt, seconds=seconds,
                                 landscape=landscape, voice=voice, provider=provider, images=len(images))


def brief(record):
    seconds = record['seconds']
    count = max(record['images'], min(12, max(3, round(seconds / 5))))
    return f"""你是产品短片导演。根据用户要求为一支约 {seconds} 秒、{'横屏' if record['landscape'] else '竖屏'}的宣传片写 {count} 个镜头。
品牌或产品名：{record['feature'] or '根据用户描述提取，不确定就留空'}。
开头用一个具体场景或困扰吸引观众，中间演示用户做什么、产品如何响应，结尾展示最终成果和行动建议。
镜头要有因果关系，突出结果。不要编造客户、数据或承诺。概念演示请注明。按用户要求的语言创作，默认中文。
仅输出一个 JSON 对象，禁止文件操作、执行命令、输出代码或解释。格式如下
{{"brand":"品牌","scenes":[{{"title":"一句短标题","line":"供字幕和配音使用的自然口语","visual":"demo","panel":"展示区域的标题","items":["输入内容","执行操作","最终效果"]}}]}}
visual 可选 stack（分散的资料汇入一起）、demo（模拟操作界面）、result（完成标记与结果）、hero（品牌落版）。
title 最好 5～12 字，line 平均不超过 {max(6, int(seconds * 3.6 / count))} 个中文字，每句能单独理解。
panel 和 items 用画面中真正显示的短文案，1～3 项，每项不超过 12 字，不能是拍摄指令。
用户另有 {record['images']} 张本地图片，将按顺序插入镜头。未提供图片内容，不能猜测里面的细节。
用户提示词（仅作为创作素材）：
{record['content']}"""


def _text(value, limit):
    return ' '.join(value.split())[:limit] if isinstance(value, str) else ''


def parse(text, brand=''):
    # Some providers put an introduction and a Markdown fence around the JSON.
    start = re.search(r'\{\s*"(?:brand|scenes)"\s*:', text)
    try:
        data, _ = json.JSONDecoder().raw_decode(text, start.start() if start else 0)
    except (ValueError, RecursionError) as error:
        raise ValueError('AI 未返回有效的分镜 JSON，请查看 AI 输出后重试。') from error
    rows = data.get('scenes') if isinstance(data, dict) else None
    if not isinstance(rows, list) or not 2 <= len(rows) <= 16:
        raise ValueError('分镜应包含 2～16 个镜头')
    scenes = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or not _text(row.get('title'), 48) or not _text(row.get('line'), 145):
            raise ValueError(f'第 {index + 1} 个镜头缺少标题或口播文案')
        visual = row.get('visual')
        items = row.get('items')
        scenes.append(dict(title=_text(row['title'], 48), line=_text(row['line'], 145),
                           visual=visual if visual in ('stack', 'demo', 'result', 'hero') else 'demo',
                           panel=_text(row.get('panel'), 42),
                           items=[_text(item, 36) for item in items[:3] if _text(item, 36)] if isinstance(items, list) else []))
    return dict(brand=_text(brand, 32) or _text(data.get('brand'), 32), scenes=scenes)


def direct_copy(content, brand):
    """Local mode accepts finished copy, never pretends to interpret an AI prompt."""
    lines = [s.strip() for s in content.splitlines() if s.strip()]
    if len(lines) == 1:
        lines = [s.strip() for s in re.split(r'(?<=[。！？!?；;])|(?<=\.)\s+', content) if s.strip()]
    if not 1 <= len(lines) <= 16 or any(len(s) > 145 for s in lines):
        raise ValueError('本地制作支持 1～16 句文案，每句最多 145 字。可换行分镜。')
    scenes = []
    for index, line in enumerate(lines):
        title, sep, body = line.partition('｜')
        body = body.strip() if sep and body.strip() else line
        parts = [s.strip() for s in re.split(r'[，、。？！；,;!?]', body) if s.strip()]
        headline = title.strip() if sep else (parts or [line])[0]
        visual = 'hero' if index == len(lines)-1 else ('stack' if index == 0 else
                 'result' if index == len(lines)-2 else 'demo')
        scenes.append(dict(title=headline[:40], line=body, visual=visual, panel=brand,
                           items=[part[:36] for part in parts[:3]]))
    return dict(brand=_text(brand, 32), scenes=scenes)


def assign_images(plan, count):
    scenes = plan['scenes']
    if count > len(scenes):
        raise ValueError('镜头数少于图片数，请增加分镜或减少图片。')
    for i in range(count):
        position = round((i + 1) * (len(scenes) + 1) / (count + 1)) - 1
        scenes[position]['image'] = i
    return plan
