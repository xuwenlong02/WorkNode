"""Windows-compatible launcher for the unmodified, pinned sweety-handdraw-video scripts."""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import sys
import tempfile
import wave

def prepare(engine, *, install=False):
    sys.path.insert(0, str(engine / 'scripts'))
    if install or not (shutil.which('ffmpeg') and shutil.which('ffprobe')):
        from static_ffmpeg import run
        if install:
            ffmpeg, _ = run.get_or_fetch_platform_executables_else_raise()
        else:
            # Do not download merely to inspect an environment.
            ffmpeg = shutil.which('ffmpeg', path=run.get_platform_dir())
            if not ffmpeg or not shutil.which('ffprobe', path=run.get_platform_dir()):
                raise FileNotFoundError('缺少 FFmpeg / ffprobe，请先准备生成环境')
        os.environ['PATH'] = str(Path(ffmpeg).parent) + os.pathsep + os.environ.get('PATH', '')
    if os.name == 'nt':
        import fonts
        directory = Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts'
        fonts.candidates = lambda role: [(str(directory / name), 0) for name in
            (('simkai.ttf', 'msyh.ttc', 'simsun.ttc') if role == 'handwriting' else ('msyh.ttc', 'simsun.ttc'))
            if (directory / name).is_file()]
        # ponytail: one Windows renderer process keeps font adaptation in this interpreter;
        # use upstream's worker pool when upstream supports Windows font discovery itself.
        os.environ.setdefault('HANDDRAW_RENDER_WORKERS', '1')


def environment(engine, install=False):
    missing = [name for name in ('PIL', 'numpy', 'scipy', 'fontTools', 'pypinyin', 'jieba', 'static_ffmpeg')
               if importlib.util.find_spec(name) is None]
    problems = []
    if not missing:
        try:
            prepare(engine, install=install)
            import fonts
            fonts.select('handwriting', '中文功能讲解')
        except (OSError, ValueError, RuntimeError) as error:
            problems.append(str(error))
    if missing:
        problems.append('缺少渲染依赖：' + ', '.join(missing))
    tools = {key: shutil.which(key) for key in ('ffmpeg', 'ffprobe')}
    if not tools['ffmpeg'] or not tools['ffprobe']:
        problems.append('缺少 FFmpeg / ffprobe，请准备生成环境')
    return {'ready': not missing and bool(tools['ffmpeg'] and tools['ffprobe']) and not problems,
            'tools': tools, 'message': '渲染环境已就绪；AI 使用本项目 AI 协助的服务与模型。' if not problems else '；'.join(problems)}


def adapt_subprocesses(engine):
    original = subprocess.run
    def run(args, *positional, **kwargs):
        if isinstance(args, (list, tuple)) and args and str(args[0]) == sys.executable:
            for index, value in enumerate(args[1:], 1):
                script = Path(str(value))
                if script.suffix == '.py' and script.resolve().parent == (engine / 'scripts').resolve():
                    args = [*args[:index], '-X', 'utf8', str(Path(__file__).resolve()), '--engine', str(engine),
                            'upstream', script.name, *args[index + 1:]]
                    break
        if os.name == 'nt':
            kwargs.setdefault('creationflags', subprocess.CREATE_NO_WINDOW)
        return original(args, *positional, **kwargs)
    subprocess.run = run


def windows_speech_pcm(text, *, timeout=180):
    """Return the system voice as interleaved 16-bit PCM without requiring NumPy."""
    with tempfile.TemporaryDirectory(prefix='worknode-voice-') as folder:
        source, target = Path(folder) / 'text.txt', Path(folder) / 'voice.wav'
        source.write_text(text, encoding='utf-8')
        # Paths and text are data arguments, never interpolated into PowerShell source.
        script = '''Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
 $chinese = $voice.GetInstalledVoices() | Where-Object {$_.Enabled -and $_.VoiceInfo.Culture.Name -like 'zh-*'} | Select-Object -First 1
 if (-not $chinese) { throw 'No installed Chinese system voice' }
 $voice.SelectVoice($chinese.VoiceInfo.Name)
 $voice.Rate = 1
 $voice.SetOutputToWaveFile($env:WORKNODE_VOICE_OUTPUT)
 $voice.Speak([System.IO.File]::ReadAllText($env:WORKNODE_VOICE_TEXT, [System.Text.Encoding]::UTF8))
} finally { $voice.Dispose() }
'''
        result = subprocess.run(['powershell.exe', '-NoProfile', '-NonInteractive', '-Command', script],
            env={**os.environ, 'WORKNODE_VOICE_TEXT': str(source), 'WORKNODE_VOICE_OUTPUT': str(target)},
            capture_output=True, text=True, timeout=timeout, errors='replace',
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        if result.returncode:
            raise ValueError('系统配音失败：' + result.stderr[-1200:])
        with wave.open(str(target), 'rb') as audio:
            rate, channels, width = audio.getframerate(), audio.getnchannels(), audio.getsampwidth()
            if width != 2:
                raise ValueError('系统配音返回了不支持的音频格式')
            return audio.readframes(audio.getnframes()), rate, channels


def system_voice(directory):
    if os.name != 'nt':
        raise ValueError('系统中文配音适配仅适用于 Windows；请选择原库配音后端')
    import numpy as np
    from narration_master import build_master
    root = Path(directory).resolve()
    manifest = json.loads((root / 'job.json').read_text(encoding='utf-8'))
    def synthesize(text, seed):
        pcm, rate, channels = windows_speech_pcm(text)
        samples = np.frombuffer(pcm, dtype='<i2').astype(float) / 32768
        return samples.reshape(-1, channels).mean(axis=1), rate
    master, alignment = build_master(root, manifest, synthesize,
                                    {'engine': 'Windows System.Speech', 'voice': 'installed Chinese voice'},
                                    {'asr': False})
    print(json.dumps({'master': str(master), 'alignment': str(alignment)}, ensure_ascii=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', type=Path, required=True)
    parser.add_argument('command', choices=['environment', 'probe', 'voice', 'kit', 'upstream',
                                          'doctor', 'build', 'render', 'verify', 'finalize'])
    parser.add_argument('arguments', nargs=argparse.REMAINDER)
    args = parser.parse_args()
    rest = args.arguments
    if args.command == 'environment':
        print(json.dumps(environment(args.engine, '--install-ffmpeg' in rest), ensure_ascii=False))
        return
    prepare(args.engine)
    if args.command == 'probe':
        print(subprocess.check_output(['ffprobe', '-v', 'error', '-show_streams', '-show_format',
                                       '-of', 'json', *rest], text=True, encoding='utf-8'))
        return
    adapt_subprocesses(args.engine)
    if args.command == 'voice':
        system_voice(rest[0])
        return
    names = {'kit': 'film_kit.py'}
    if args.command == 'upstream':
        name, rest = rest[0], rest[1:]
        if Path(name).name != name or not name.endswith('.py'):
            raise ValueError('上游脚本名无效')
        if name == 'codex_image.py' or (name == 'art_pipeline.py' and 'gen' in rest):
            raise ValueError('AI 统一使用本项目 ai-module；请在 AI 协助中生成插画，再用 art_pipeline.py record 登记素材')
    else:
        name = names.get(args.command, 'handdraw_video.py')
        if args.command not in names:
            rest = [args.command, *rest]
    script = args.engine / 'scripts' / name
    sys.argv = [str(script), *rest]
    runpy.run_path(str(script), run_name='__main__')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        sys.exit(1)
