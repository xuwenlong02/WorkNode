"""Render generated profiler evidence in both themes, without WebEngine or devices."""
import os
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import json
from pathlib import Path
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from PyQt6.QtCore import QEventLoop, QTimer
from PyQt6.QtGui import QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication
from core.profiling import ProfilerService
from ui.components.profiler_panel import ProfilerPanel
from ui.widgets.theme import apply_theme
from tests.test_heap_snapshot import json_heap
from tests.test_profiler_expanded import TSAN
from tests.test_profiling import FakeDevices


def main():
    app = QApplication(sys.argv)
    font_path = Path('C:/Windows/Fonts/msyh.ttc')
    if font_path.is_file():
        QFontDatabase.addApplicationFont(str(font_path))
        app.setFont(QFont('Microsoft YaHei', 10))
    apply_theme(app, 'light', persist=False)
    output = ROOT / 'docs/validation/profiler-expanded-ui'
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='worknode-profiler-ui-') as folder:
        workspace = Path(folder)
        devices = FakeDevices()
        service = ProfilerService(workspace, devices)
        samples = workspace / 'qa.process.json'
        samples.write_text(json.dumps(dict(worknode_profile=1, mode='memory', application='com.example.qa',
            notes=['生成的界面验证数据，不代表设备性能。'], samples=[dict(ts_ns=10**9 * (i + 1),
            rss_bytes=(48 + i * .6) * 1024**2, pss_bytes=(30 + i) * 1024**2,
            cpu_ticks=10 + i, system_ticks=1000 + i * 100, cores=8, threads=12 + i // 5)
            for i in range(16)])), encoding='utf8')
        # Sampler requires integer byte counters, as real /proc output does.
        data = json.loads(samples.read_text(encoding='utf8'))
        for row in data['samples']:
            row['rss_bytes'] = int(row['rss_bytes'])
        samples.write_text(json.dumps(data), encoding='utf8')
        memory = service.import_trace(samples)
        heaps = []
        for i in range(2):
            source = workspace / f'qa-{i}.heapsnapshot'
            source.write_text(json.dumps(json_heap(bool(i))), encoding='utf8')
            heaps.append(service.import_trace(source))
        heap = service.compare_records(heaps[0]['id'], heaps[1]['id'])
        source = workspace / 'qa-tsan.log'
        source.write_text(TSAN, encoding='utf8')
        race = service.import_trace(source)
        assert all(r['status'] == 'ready' for r in [memory, heap, race])
        panel = ProfilerPanel(device_service=devices)
        panel.set_workspace(str(workspace))
        panel.resize(1440, 900)
        for theme in ('light', 'dark'):
            apply_theme(app, theme, persist=False)
            for name, record, subtab in [('memory', memory, 0), ('heap', heap, 2), ('race', race, 1)]:
                panel.refresh_records(record['id'])
                panel.tabs.setCurrentWidget(panel.visual_analysis)
                panel.visual_analysis.setCurrentIndex(subtab)
                if name == 'heap':
                    picker = panel.visual_analysis.heap_picker
                    picker.setCurrentIndex(next(i for i in range(picker.count()) if picker.itemData(i)[0] == 'heap_comparison'))
                if name == 'race':
                    panel.visual_analysis._finding_selected(0, 0)
                panel.show()
                loop = QEventLoop()
                QTimer.singleShot(50, loop.quit)
                loop.exec()
                assert panel.grab().save(str(output / f'{theme}-{name}.png'))
            panel.resize(1000, 640)
            panel.refresh_records(memory['id'])
            panel.tabs.setCurrentWidget(panel.visual_analysis)
            panel.visual_analysis.setCurrentIndex(0)
            app.processEvents()
            assert panel.height() == 640
            assert panel.tabs.height() >= 624
            assert panel.settings_scroll.widget().width() <= panel.settings_scroll.viewport().width()
            assert panel.grab().save(str(output / f'{theme}-narrow-memory.png'))
            panel.resize(1440, 900)
        panel.shutdown()
        panel.close()
        from PyQt6 import sip
        sip.delete(panel)
        print('Saved 8 native screenshots (desktop + narrow):', output, flush=True)
        # Dispose native widgets before local QApplication leaves scope on Windows.
        app.quit()


if __name__ == '__main__':
    main()
