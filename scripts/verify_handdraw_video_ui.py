"""Native playback/UI check using an upstream offline fixture; never a production film or bill."""
import argparse
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
os.environ.setdefault('QTWEBENGINE_CHROMIUM_FLAGS', '--disable-gpu --disable-gpu-compositing --no-sandbox')
from PyQt6.QtCore import QCoreApplication, Qt
QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
from PyQt6.QtMultimedia import QMediaPlayer
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QMainWindow
from PyQt6.QtGui import QFont, QFontDatabase
from core.handdraw import jobs, runtime
from ui.work_products.panel import WorkProductsPanel


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fixture', type=Path, required=True, help='Upstream smoke-test directory containing outputs/film.mp4')
    parser.add_argument('--preview', action='store_true', help='Keep the verification window open until closed for manual interaction checks')
    args = parser.parse_args()
    app = QApplication(['handdraw-video-ui-verification'])
    if os.name == 'nt':
        QFontDatabase.addApplicationFont(str(Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/msyh.ttc'))
    app.setFont(QFont('Microsoft YaHei', 10))
    def wait_for(predicate, seconds=20):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            app.processEvents()
            if predicate():
                return
            QTest.qWait(20)
        raise AssertionError('Timed out waiting for video playback')
    with tempfile.TemporaryDirectory(prefix='worknode-video-ui-') as folder:
        project = Path(folder)
        (project / '.worknode').mkdir()
        (project / '.worknode/schedule.md').write_text('# 用户管理\n## 登录功能\n讲解输入、身份验证和进入工作台的过程。', encoding='utf-8')
        directory = jobs.create_job(str(project), '登录功能（界面播放验证）', '上游离线运行夹具，非正式成片。')
        jobs.save_job(directory, status='验证样片')
        runtime.video_path(directory).parent.mkdir()
        shutil.copyfile(runtime.video_path(args.fixture), runtime.video_path(directory))
        window = QMainWindow()
        window.resize(1366, 760)
        with (patch('ui.work_products.panel.load_settings', return_value=SimpleNamespace(workspace_dir='')),
              patch('ui.work_products.panel.project_entries', return_value=[])):
            panel = WorkProductsPanel()
        window.setCentralWidget(panel)
        panel.set_workspace(str(project))
        panel._enter_page('animation')
        window.show()
        page = panel._pages['animation']
        media = page.video_player
        media.audio.setVolume(0)
        last_frame = [None]
        frame_time = [-1]
        def rendered(frame):
            if frame.isValid():
                last_frame[0], frame_time[0] = frame.toImage(), frame.startTime()
        media.surface.sink.videoFrameChanged.connect(rendered)
        wait_for(lambda: not page._preparing)
        assert page._environment_ready, page.environment_label.text()
        assert page.job_list.count() == 1
        assert media.play_button.isEnabled()
        assert '尚未报告' in page.usage_label.text()
        QTest.mouseClick(media.play_button, Qt.MouseButton.LeftButton)
        wait_for(lambda: media.player.duration() > 1000 and media.player.position() > 100 and last_frame[0] is not None)
        assert media.player.error() == QMediaPlayer.Error.NoError, media.player.errorString()
        media.player.setPosition(11000)
        wait_for(lambda: media.player.position() >= 10800 and frame_time[0] >= 10800000)
        QTest.qWait(200)
        QTest.mouseClick(media.play_button, Qt.MouseButton.LeftButton)
        assert media.player.playbackState() == QMediaPlayer.PlaybackState.PausedState
        assert not last_frame[0].isNull()
        assert not media.surface.image.isNull()
        output = ROOT / '.worknode/validation'
        assert last_frame[0].save(str(output / 'handdraw-playback-frame.png'))
        page._report('播放验收：上游离线测试样片，非正式成片；没有调用收费 AI。')
        QTest.qWait(100)
        assert window.grab().save(str(output / 'handdraw-video-page.png'))
        # Check the actual painted widget, not just the decoder's frame callback.
        screen = media.surface.grab().toImage()
        center = screen.pixelColor(screen.width() // 2, screen.height() // 2)
        assert max(center.red(), center.green(), center.blue()) > 100, 'Decoded video is invisible in the page'
        assert media.play_button.mapTo(window, media.play_button.rect().center()).y() < window.height(), 'Playback controls are below the window'
        if args.preview:
            window.setWindowTitle('WorkNode · 动画讲解播放验证（测试样片）')
            app.exec()
        # Explicit test reports exercise the same persistent page counters; these are not real usage.
        jobs.append_usage(directory, dict(input_tokens=100, output_tokens=25, cache_read_tokens=20,
                                         model='UI verification fixture (not billed)'))
        page._refresh_usage()
        assert '145' in page.usage_label.text() and '费用未报告' in page.usage_label.text()
        other = project / 'other'
        other.mkdir()
        page.set_project(str(other), 'other')
        assert media.player.source().isEmpty() and not media.play_button.isEnabled()
        assert '尚未报告' in page.project_usage_label.text()
        window.close()
    print('PASS: real work-products animation route, installed environment, H264/AAC playback, pause/seek, usage display and project isolation')
    print('SCREENSHOT=' + str(output / 'handdraw-video-page.png'))


if __name__ == '__main__':
    main()
