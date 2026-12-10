"""Device feature catalog and shared mirroring lifecycle."""
from PyQt6.QtCore import pyqtSignal
from core.devices import get_device_service
from ui.components.feature_pages import FeaturePages
from ui.components.device_mirror_options import mirror_options


class DeviceManagerPanel(FeaturePages):
    status_changed = pyqtSignal(str)

    def __init__(self, parent=None, service=None, manager=None):
        super().__init__('设备管理', '选择功能卡片进入设备投屏、多设备对比或文件浏览。', parent)
        self.service = service or get_device_service()
        if manager is None:
            from core.devices.mirroring import MirrorManager
            manager = MirrorManager(service=self.service)
        self.manager = manager
        self.register_feature('mirroring', '设备投屏',
            '连接多台设备，切换查看当前设备的画面；截屏、录屏与设备终端。', self._mirror_page)
        self.register_feature('comparison', '多设备对比',
            '并排查看应用，合并录屏；用 AI 生成脚本，同步执行点按、滑动和双指手势。', self._compare_page)
        self.register_feature('files', '文件浏览',
            '独立浏览设备文件树，逐层加载目录并管理文件。', self._files_page)

    def _mirror_page(self, parent):
        from ui.components.device_mirror_panel import DeviceMirrorPanel
        page = DeviceMirrorPanel(parent, self.service, self.manager, selector_layout=self.header_actions)
        page.status_changed.connect(self.status_changed)
        return page

    def _compare_page(self, parent):
        from ui.components.device_compare_page import DeviceComparePage
        mirror = self.pages.get('mirroring')
        devices = mirror.available_devices() if mirror else ()
        page = DeviceComparePage(self.service, self.manager, devices, self.workspace or 'device-manager',
                                  mirror_options(self.service), parent)
        page.status_changed.connect(self.status_changed)
        return page

    def _files_page(self, parent):
        from ui.components.device_file_browser_page import DeviceFileBrowserPage
        page = DeviceFileBrowserPage(parent, self.service, selector_layout=self.header_actions)
        page.status_changed.connect(self.status_changed)
        return page

    def open_mirroring(self):
        return self.open_feature('mirroring')

    def open_comparison(self):
        return self.open_feature('comparison')

    def open_files(self):
        return self.open_feature('files')

    def close_workspace(self, path):
        super().close_workspace(path)
        self.service.cancel_owner(str(path))
        self.manager.stop_owner(str(path))

    def shutdown(self):
        ready = super().shutdown()
        self.manager.shutdown()
        return ready and not self.manager.sessions()
