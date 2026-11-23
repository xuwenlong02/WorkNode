"""Pinned upstream installation in a separate Python environment, never the application's venv."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import urllib.request
import venv
import zipfile

from config.runtime_paths import APP_ROOT, state_dir
from utils.helpers import to_posix_path

COMMIT = 'a336506edf2540e4180f8ffa7b19456aa931b897'
ARCHIVE_SHA256 = '35d6b11f644bcb9463da0a8191c3688bd40392822f7b503517e9bf1aad70d38a'
REPOSITORY = 'https://github.com/threerocks/sweety-handdraw-video'


def runtime_dir():
    return state_dir() / 'tools' / 'handdraw-video'


def engine_dir():
    return runtime_dir() / ('sweety-handdraw-video-' + COMMIT) / 'skills' / 'sweety-handdraw-video'


def python_path():
    return runtime_dir() / 'venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')


def wrapper_path():
    return APP_ROOT / 'tools' / 'handdraw_video.py'


def command(*args):
    return [str(python_path()), '-X', 'utf8', str(wrapper_path()), '--engine', str(engine_dir()), *map(str, args)]


def run(command_line, **kwargs):
    if os.name == 'nt':
        kwargs.setdefault('creationflags', subprocess.CREATE_NO_WINDOW)
    result = subprocess.run(command_line, capture_output=True, text=True, encoding='utf-8', errors='replace', **kwargs)
    if result.returncode:
        raise RuntimeError((result.stderr or result.stdout or '运行失败')[-6000:])
    return result.stdout


def install_runtime():
    """Install only after an explicit UI action. Preserve upstream assets and license notices."""
    target = runtime_dir()
    target.mkdir(parents=True, exist_ok=True)
    if not (engine_dir() / 'SKILL.md').is_file():
        archive = target / (COMMIT + '.zip')
        if not archive.is_file() or hashlib.sha256(archive.read_bytes()).hexdigest() != ARCHIVE_SHA256:
            temporary = archive.with_suffix('.download')
            with urllib.request.urlopen(f'https://codeload.github.com/threerocks/sweety-handdraw-video/zip/{COMMIT}', timeout=120) as source:
                with temporary.open('wb') as output:
                    shutil.copyfileobj(source, output)
            if hashlib.sha256(temporary.read_bytes()).hexdigest() != ARCHIVE_SHA256:
                raise ValueError('上游安装包校验失败，请重新准备环境')
            temporary.replace(archive)
        with zipfile.ZipFile(archive) as package:
            for item in package.infolist():
                if not (target / item.filename).resolve().is_relative_to(target.resolve()):
                    raise ValueError('安装包路径越界')
            package.extractall(target)
    if not python_path().is_file():
        venv.EnvBuilder(with_pip=True).create(target / 'venv')
    run([str(python_path()), '-m', 'pip', 'install', '--disable-pip-version-check',
         '-r', str(engine_dir() / 'scripts' / 'requirements.txt'), 'static-ffmpeg>=3,<4'], timeout=1200)
    return environment_report(install_ffmpeg=True)


def environment_report(*, install_ffmpeg=False):
    if not python_path().is_file() or not (engine_dir() / 'SKILL.md').is_file():
        return {'ready': False, 'message': '首次使用请点击“准备生成环境”，安装独立渲染依赖。'}
    output = run(command('environment', *(['--install-ffmpeg'] if install_ffmpeg else [])), timeout=900)
    return json.loads(output.strip().splitlines()[-1])


def video_path(directory):
    return Path(directory) / 'outputs' / 'film.mp4'


def validate_video(directory):
    path = video_path(directory)
    if not path.is_file() or path.stat().st_size < 1024:
        raise ValueError('没有找到完整成片 outputs/film.mp4，请查看 AI 制作记录')
    try:
        verification = json.loads((Path(directory) / 'work' / 'verification.json').read_text(encoding='utf-8'))
        manifest = json.loads((Path(directory) / 'job.json').read_text(encoding='utf-8'))
    except (OSError, ValueError) as error:
        raise ValueError('缺少有效的原库成片检查记录，请先运行 verify') from error
    if manifest.get('runtime_fixture'):
        raise ValueError('运行测试夹具不能标记为正式成片')
    if (verification.get('status') != 'engineering_passed_review_required'
            or verification.get('video_sha256') != hashlib.sha256(path.read_bytes()).hexdigest()):
        raise ValueError('成片检查未通过，或视频在检查后已被修改')
    report = json.loads(run(command('probe', str(path)), timeout=45))
    kinds = {row.get('codec_type') for row in report.get('streams', [])}
    if not {'audio', 'video'} <= kinds or float(report.get('format', {}).get('duration') or 0) <= 0:
        raise ValueError('成片缺少有效的视频或音轨，不能标记为生成完成')
    return path


def generation_prompt(directory, record):
    # This is an adapter around the shipped upstream skill, not a second video renderer.
    arguments = [to_posix_path(value) for value in command()]
    cli = shlex.join(arguments)
    powershell = '& ' + ' '.join("'" + value.replace("'", "''") + "'" for value in arguments)
    size = (1280, 720) if record['landscape'] else (720, 1280)
    return f'''为当前项目的指定功能点制作可播放的手绘动画讲解。
项目：{record['project']}
功能点：{record['feature'] or '根据输入内容确定'}
讲解内容与补充要求：
{record['content']}

目标时长约 {record['seconds']} 秒，画布 {size[0]}×{size[1]}，简体中文。以实际旁白为准，不凑空白时长。
只读项目相关代码、需求和说明，核对功能的真实行为；只在以下制作目录写入：
{directory}

先完整读取上游制作指南：{engine_dir() / 'SKILL.md'}
并按其要求读取 references/production-kit.md、references/dependencies.md 和所需参考。
这次所有制作选项自动按功能讲解选择：逐笔绘制画风、无广告、无水印、中文字幕。
必须生成真实插画并使用上游描线/上色引擎；不得以纯文字幻灯片、静止图片或自写绘画渲染器替代。
缺少生图能力、配音或任何必要材料时明确失败原因，不伪造成功、验收记录或 token。
AI 执行统一使用 WorkNode 的 ai-module，以及本次 AI 协助所选的服务、模型、权限和可用工具。
上游仅提供制作与渲染流程。禁止另起 codex exec、claude 或其他独立 AI 客户端；不要调用原库 codex_image.py 或 art_pipeline.py gen。
插画通过当前会话已有的图像工具生成，再使用 art_pipeline.py record 登记。当前服务没有生图工具时明确报告缺少该能力，允许用户提供插画素材。

统一通过以下命令前缀调用上游（已适配 Windows 字体、UTF-8、FFmpeg 与用量记录）。
Git Bash / Linux / macOS 终端：
{cli}
Windows PowerShell 终端：
{powershell}
选择与当前终端一致的前缀，保留路径引用，避免 Windows 路径中的空格或反斜杠被误解析。
命令约定：
- environment：检查运行环境。
- upstream <脚本名.py> <原脚本参数...>：执行原库 scripts 中的脚本。
- kit <compile|plan|measure|at> <制作目录> ...：film_kit.py。
- upstream art_pipeline.py <制作目录> <prompts|record|review|status> ...：生成插画提示词、登记当前会话生成或用户提供的素材及检查状态。
- voice <制作目录>：Windows 使用本机 System.Speech 中文配音，调用原库 build_master 生成完整旁白与对齐。
- doctor|build|render|verify|finalize <制作目录>：原库制作阶段，检查失败必须处理，不跳过。
当前配音选择：{'Windows 系统中文配音（离线）' if record.get('voice') == 'system' else '原库已配置的配音后端或现成旁白'}。
先写 job.json（旁白 pages/beats、narration.source/ alignment）和 inputs/script.json，再配音，随后按实际时长完成分镜与出图。
使用 {cli} upstream <script.py> --help 查具体参数；不要对源库脚本做修改。
原库的 Windows 不支持 MLX 本地模型；系统配音使用 voice 命令，其余配音遵循项目已有可用后端。
AI 使用量由 WorkNode 的 ai-module 通过 on_usage 写入制作目录 usage.jsonl；不要手工写入、估算或补造此文件。图像工具没有报告 token 或费用时保留未知。
完成后必须运行原库 build、render、verify，保留创作方案、旁白、素材和检查报告。
成片唯一位置：{video_path(directory)}
检查有视频轨、音轨且时长有效后汇报实际文件路径和未解决事项。不要把测试夹具称为正式成片。
'''
