"""Real Office viewport regression: independent modes, hidden file tree and parent resizing.

Reuses the prepared engine read-only; a separate plugin/data directory keeps the
verifier's sessions isolated from documents already open in WorkNode.
"""
import ctypes
from ctypes import wintypes
import importlib
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor

os.environ['QT_QPA_PLATFORM'] = 'windows'
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.verify_onlyoffice_desktop import Browser, wait_for, run_io
import requests
from docx import Document
from openpyxl import Workbook
from pptx import Presentation
from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtGui import QCursor
from PyQt6.QtTest import QTest
from core.file_editors.registry import EditorRegistry
from tests.test_work_products_vertical_reader import VerticalReaderTests
from utils.qt_shutdown import dispose_windows

user = ctypes.windll.user32
user.GetWindow.argtypes = [wintypes.HWND, wintypes.UINT]
user.GetWindow.restype = wintypes.HWND
user.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user.WindowFromPoint.argtypes = [wintypes.POINT]
user.WindowFromPoint.restype = wintypes.HWND
user.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
user.GetAncestor.restype = wintypes.HWND
user.ScreenToClient.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.POINT)]
user.PostMessageW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]


def native_dimensions(view):
    surface = int(view.surface.winId())
    container = user.GetWindow(surface, 5)  # GW_CHILD
    browser = user.GetWindow(container, 5) if container else None
    result = {'handles': [surface, container, browser]}
    for label, hwnd in zip(('surface', 'container', 'browser'), result['handles']):
        rect = wintypes.RECT()
        result[label] = [rect.right, rect.bottom] if hwnd and user.GetClientRect(hwnd, ctypes.byref(rect)) else [0, 0]
    return result


def click(controls, button):
    QCursor.setPos(controls.hotspot().center())
    wait_for(controls.isVisible, 'hover icons')
    QCursor.setPos(button.mapToGlobal(button.rect().center()))
    QTest.qWait(120)
    point = wintypes.POINT()
    user.GetCursorPos(ctypes.byref(point))
    hwnd = user.WindowFromPoint(point)
    assert user.GetAncestor(hwnd, 2) == int(controls.winId()), 'Icon hit-test passed through'
    user.ScreenToClient(hwnd, ctypes.byref(point))
    position = (point.y << 16) | (point.x & 0xffff)
    user.PostMessageW(hwnd, 0x0201, 1, position)
    user.PostMessageW(hwnd, 0x0202, 0, position)
    QTest.qWait(100)


def main():
    VerticalReaderTests.setUpClass()
    app = VerticalReaderTests.app
    output = ROOT / '.worknode/validation/work-products-native-layout'
    output.mkdir(parents=True, exist_ok=True)
    paths = {ext: output / ('viewport' + ext) for ext in ('.docx', '.pptx', '.xlsx')}
    document = Document()
    document.add_heading('Office parent-size verification', 0)
    document.save(paths['.docx'])
    slides = Presentation()
    slides.slides.add_slide(slides.slide_layouts[0]).shapes.title.text = 'Native viewport'
    slides.save(paths['.pptx'])
    book = Workbook()
    book.active['A1'] = 'Parent resize'
    book.save(paths['.xlsx'])
    registry = EditorRegistry(output / 'plugins', ROOT / 'externals/plugins/file-editors')
    if any(value['id'] == 'onlyoffice-desktop' for value in registry.discover()):
        registry.remove('onlyoffice-desktop')
    item = registry.install(ROOT / 'externals/plugins/file-editors/onlyoffice-desktop')
    module = registry.load(item)
    installation = importlib.import_module(module.__name__ + '.installation')
    runtime_module = importlib.import_module(module.__name__ + '.runtime')
    editor_module = importlib.import_module(module.__name__ + '.editor')
    shared_engine = installation.runtime_path(ROOT / '.worknode/file-editors/onlyoffice-desktop')
    case = VerticalReaderTests()
    case.setUp()
    window, panel = case.host, case.panel
    case.nav.setFixedWidth(160)
    window.resize(1300, 760)
    panel._enter_page('templates')
    page = panel._pages['templates']
    page.editor.registry = registry
    module._runtime = runtime_module.DesktopRuntime(item['directory'], verify=True)
    runtime = module._runtime
    controls = panel.display_controls
    worker = ThreadPoolExecutor(max_workers=1)
    network = requests.Session()
    network.trust_env = False
    report = []
    browser = None
    try:
        with patch.object(runtime_module, 'runtime_path', return_value=shared_engine), \
                patch.object(editor_module, 'runtime_path', return_value=shared_engine):
            for extension, path in paths.items():
                view = page.editor.open_file(str(path))
                wait_for(lambda: runtime.ready and '已就绪' in view.status.text(), extension + ' ready')
                QTest.qWait(300)
                pages = run_io(worker, network.get, f'http://127.0.0.1:{runtime.verify_port}/json/list', timeout=3).json()
                browser = Browser(next(value for value in pages if value.get('type') == 'page')['webSocketDebuggerUrl'])
                window.activateWindow()
                window.raise_()
                QTest.qWait(100)
                identity = native_dimensions(view)['handles']
                pid = int(runtime.process.processId())

                def capture(label):
                    def fits():
                        value = native_dimensions(view)
                        return value['surface'] == value['container'] == value['browser'] and min(value['surface']) > 0
                    wait_for(fits, extension + ' ' + label + ' browser fills parent', seconds=10)
                    value = native_dimensions(view)
                    assert value['handles'] == identity and int(runtime.process.processId()) == pid
                    viewport = browser.call('Page.getLayoutMetrics')['cssLayoutViewport']
                    value.update(format=extension, state=label, fill=panel.display.fill,
                                 vertical=panel.vertical_reader.active,
                                 viewport=[viewport['clientWidth'], viewport['clientHeight']])
                    report.append(value)
                    print(extension, label, value['surface'], value['browser'], flush=True)
                    return value['surface']

                normal = capture('normal')
                click(controls, controls.vertical_button)
                vertical = capture('vertical')
                assert vertical[1] > normal[1] and not panel.display.fill
                click(controls, controls.fill_button)
                both = capture('vertical-then-fill')
                assert panel.display.fill and panel.vertical_reader.active and case.toolbar.isHidden()
                assert both[0] > vertical[0]
                panel.btn_review.setChecked(True)
                QTest.qWait(100)
                with_reviews = capture('review-sidebar-open')
                assert with_reviews[0] < both[0]
                assert panel.review_workspace.isVisible() and panel.vertical_reader.active and panel.display.fill
                panel.btn_review.setChecked(False)
                QTest.qWait(100)
                self_restored = capture('review-sidebar-closed')
                assert self_restored == both
                page.left_tabs.hide()
                QTest.qWait(100)
                hidden = capture('file-tree-hidden')
                assert hidden[0] > both[0]
                window.resize(1190, 700)
                QTest.qWait(100)
                smaller = capture('parent-resized')
                assert smaller[0] < hidden[0] and smaller[1] < hidden[1]
                page.left_tabs.show()
                QTest.qWait(100)
                capture('file-tree-shown')
                click(controls, controls.fill_button)
                capture('horizontal-restore-keeps-vertical')
                assert not panel.display.fill and panel.vertical_reader.active and case.toolbar.isHidden()
                click(controls, controls.vertical_button)
                capture('both-off')
                assert not panel.display.fill and not panel.vertical_reader.active and case.toolbar.isVisible()
                click(controls, controls.fill_button)
                click(controls, controls.vertical_button)
                capture('fill-then-vertical')
                assert panel.display.fill and panel.vertical_reader.active
                browser.capture(output / ('both' + extension + '.png'))
                click(controls, controls.vertical_button)
                capture('vertical-restore-keeps-fill')
                assert panel.display.fill and not panel.vertical_reader.active
                click(controls, controls.fill_button)
                capture('restored')
                browser.close()
                browser = None
                assert page.editor._close_tabs([view])
                runtime.wait_for_stop()
                window.resize(1300, 760)
        (output / 'verification.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
        print('PASS: real DOCX/PPTX/XLSX parent geometry and independent modes', flush=True)
    finally:
        if browser:
            browser.close()
        worker.shutdown()
        panel.shutdown()
        runtime.wait_for_stop()
        case.doCleanups()
        dispose_windows(app)


if __name__ == '__main__':
    main()
