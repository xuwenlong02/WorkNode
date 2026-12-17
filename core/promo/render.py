"""Local H.264/AAC production, with a single bounded encoder and a cancellable timeline."""
from array import array
from fractions import Fraction
import json
from math import ceil, exp, pi, sin
from pathlib import Path

from .frames import Shot
from .story import MOVIE

FPS = 24
RATE = 24000
SAMPLES = RATE // FPS


def _speech(text):
    from tools.handdraw_video import windows_speech_pcm
    data, rate, channels = windows_speech_pcm(text, timeout=45)
    source = array('h', data)[::channels]
    if not source:
        raise ValueError('系统配音为空，请改选纯配乐或静音')
    return array('h', (source[i*rate//RATE] for i in range(len(source)*RATE//rate)))


def _music():
    """An original eight-second loop. Slow attack and release at each bar boundary."""
    track = array('h')
    for chord in ((220, 329.63, 493.88), (174.61, 261.63, 392), (196, 293.66, 440), (164.81, 246.94, 392)):
        for n in range(RATE*2):
            t = n/RATE
            beat = t % .5
            lead = chord[(0, 1, 2, 1)[int(t*2)]]
            pad = sum(sin(pi*f*t) for f in chord) * 320
            pluck = sin(4*pi*lead*beat)*1100*exp(-6*beat)*min(1, beat*110, (.5-beat)*80)
            track.append(round((pad + pluck)*min(1, t*10, (2-t)*8)))
    return track


def _mix(track, offset, samples, count):
    audio = array('h', (0,))*count
    if track:
        for i in range(count):
            audio[i] = int(track[(offset+i) % len(track)]*min(1, (count-i)/3500, i/800))
    for i, value in enumerate(samples, start=RATE//5):
        audio[i] = max(-32768, min(32767, audio[i] + value))
    return audio


def _encode(directory, plan, record, timeline, check, progress):
    import av
    total = sum(frames for frames, _ in timeline)
    track = _music() if record['voice'] != 'mute' else None
    path = directory / 'rendering.mp4'
    with av.open(str(path), mode='w', options={'movflags': '+faststart'}) as out:
        video = out.add_stream('libx264', rate=FPS)
        video.width, video.height = (1280, 720) if record['landscape'] else (720, 1280)
        video.pix_fmt = 'yuv420p'
        video.thread_count = 3
        video.options = {'preset': 'veryfast', 'crf': '18'}
        if track:
            audio = out.add_stream('aac', rate=RATE)
            audio.layout = 'mono'
            audio.bit_rate = 96000
        pos = 0
        for index, (frames, samples) in enumerate(timeline):
            shot = Shot(directory, plan, index, record['landscape'])
            if track:
                sound = _mix(track, pos*SAMPLES, samples, frames*SAMPLES)
            for f in range(frames):
                check()
                image = shot.frame(f/frames)
                if index == 0 and f == frames//2:
                    image.save(str(directory / 'cover.jpg'), quality=92)
                frame = av.VideoFrame(image.width(), image.height(), 'rgba')
                frame.planes[0].update(image.constBits().asstring(image.sizeInBytes()))
                frame.pts = pos
                out.mux(video.encode(frame))
                if track:
                    pcm = av.AudioFrame(format='s16', layout='mono', samples=SAMPLES)
                    pcm.sample_rate, pcm.pts, pcm.time_base = RATE, pos*SAMPLES, Fraction(1, RATE)
                    pcm.planes[0].update(sound[f*SAMPLES:(f+1)*SAMPLES].tobytes())
                    out.mux(audio.encode(pcm))
                pos += 1
                if pos % 6 == 0 or pos == total:
                    progress(15 + int(83*pos/total))
        out.mux(video.encode())
        if track:
            out.mux(audio.encode())
    check()
    with av.open(str(path)) as movie:
        if (not movie.streams.video or movie.streams.video[0].frames != total or
                (track and not movie.streams.audio) or next(movie.decode(video=0), None) is None):
            raise ValueError('成片校验失败，未能读回完整视频。')
    check()
    path.replace(directory / MOVIE)
    return total/FPS


def render(directory, plan, record, cancelled, progress):
    directory = Path(directory)
    def check():
        if cancelled.is_set():
            raise InterruptedError('已停止制作')
    check()
    scenes = plan['scenes']
    (directory / 'story.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding='utf-8')
    timeline = []
    for index, scene in enumerate(scenes):
        check()
        samples = _speech(scene['line']) if record['voice'] == 'system' else ()
        target = record['seconds']*FPS
        duration = (index+1)*target//len(scenes) - index*target//len(scenes)
        timeline.append((max(duration, ceil(len(samples)/SAMPLES) + 12), samples))
        progress(2 + int(12*(index+1)/len(scenes)))
    check()
    try:
        return _encode(directory, plan, record, timeline, check, progress)
    finally:
        (directory / 'rendering.mp4').unlink(missing_ok=True)
