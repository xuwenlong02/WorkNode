"""Render comparison widgets with labeled generated frames; no device I/O."""
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import Mock, patch

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from ui.main_window import MainWindow  # Import WebEngine modules before QApplication, never instantiate.
from PyQt6.QtCore import Qt, QRect
from PyQt6.QtGui import QImage, QPainter, QColor, QFont, QFontDatabase
from PyQt6.QtWidgets import QApplication
from core.devices import DeviceRef
from core.devices.mirroring import Frame
from ui.components.device_compare_page import DeviceComparePage
from ui.components.device_script_dialog import DeviceScriptDialog, EXAMPLE
from ui.device_manager import DeviceManagerPanel
from ui.widgets.theme import apply_theme


def fixture(platform):
    width, height = (360, 720) if platform == 'harmony' else (400, 760)
    image = QImage(width, height, QImage.Format.Format_RGB888)
    image.fill(QColor('#f3f6fb'))
    painter = QPainter(image)
    painter.fillRect(QRect(0,0,width,80), QColor('#e4effe'))
    painter.setPen(QColor('#172b4d'))
    painter.setFont(QFont('Microsoft YaHei', 13))
    painter.drawText(QRect(12,0,width-24,80), Qt.AlignmentFlag.AlignCenter, '跨平台应用 · QA 样例')
    painter.setFont(QFont('Microsoft YaHei', 10))
    for index, text in enumerate(('功能首页', '创建项目', '查看记录', '账号设置')):
        painter.fillRect(QRect(18,105+index*83,width-36,64), QColor('#ffffff'))
        painter.drawText(QRect(32,105+index*83,width-64,64), Qt.AlignmentFlag.AlignVCenter, text)
    painter.setPen(QColor('#64748b'))
    painter.drawText(QRect(18,height-140,width-36,100),
        Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
        platform + '\n生成的验证画面\n非设备运行截图')
    painter.end()
    stride = image.bytesPerLine()
    return Frame(width,height,stride,image.constBits().asstring(stride*height))


def main():
    app = QApplication(sys.argv)
    font = Path('C:/Windows/Fonts/msyh.ttc')
    if font.is_file():
        QFontDatabase.addApplicationFont(str(font))
        app.setFont(QFont('Microsoft YaHei',10))
    sessions = [SimpleNamespace(id=platform, device=DeviceRef(platform,platform+'-QA','QA '+platform),
        owner='QA / 跨平台对比', mode='embedded', state='streaming', message='QA 生成画面',
        latest_frame=fixture(platform), send_input=Mock(), stop=Mock()) for platform in ('harmony','android')]
    manager = Mock()
    manager.sessions.return_value = sessions
    manager.subscribe.return_value = lambda: None
    output = ROOT/'docs/validation/device-assistants'
    result = dict(status='passed',deviceOperations=False,data='Generated labeled QA frames; not hardware evidence',sizes={})
    service = Mock()
    service.paths.overrides.return_value = {}
    service.tool.side_effect = RuntimeError('QA fixture does not discover tools')
    host = DeviceManagerPanel(service=service,manager=manager)
    host.set_workspace(sessions[0].owner)
    with patch.object(DeviceComparePage,'on_show'):
        dialog = host.open_comparison()
    dialog.set_devices([item.device for item in sessions])
    for item in sessions:
        dialog.add_device(item.device)
    dialog.tiles[sessions[0].device.key][1].device_hover_action.setChecked(True)
    dialog.tiles[sessions[0].device.key][1].cancel_device_hover()
    dialog.sync.setChecked(True)
    for theme in ('light','dark'):
        apply_theme(app,theme,persist=False)
        host.resize(1280,880)
        host.show()
        host.ensurePolished()
        host.layout().activate()
        path = output/('comparison-'+theme+'.png')
        if not host.grab().save(str(path)):
            raise RuntimeError('Failed to save '+str(path))
        result['sizes'][theme] = dict(width=host.width(),height=host.height(),
            minimumWidth=host.minimumSizeHint().width(),minimumHeight=host.minimumSizeHint().height())
        script = DeviceScriptDialog(str(ROOT), {s.device.key:s for s in sessions}, host)
        script.set_script(EXAMPLE)
        script.requirements.setPlainText('向上滑动，等待页面稳定，然后双指捏合缩小，再张开放大。')
        script.show()
        script.ensurePolished()
        script.layout().activate()
        script.grab().save(str(output/('comparison-script-'+theme+'.png')))
        script.reject()
        script.deleteLater()
        host.hide()
    host.shutdown()
    host.deleteLater()
    (output/'comparison-ui.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False))


if __name__ == '__main__':
    main()
