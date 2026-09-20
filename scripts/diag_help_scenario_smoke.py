# -*- coding: utf-8 -*-
"""真机诊断：PluginHelpDialog 场景页真渲染链冒烟（**勿在 Bash 沙箱跑**）。

2026-09-16 沙箱实测（对齐 ``diag_webengine_minimal.py`` 的定位法）：

- 裸 ``QWebEngineView()`` **构造** offscreen 正常（exit 0）；
- ``setHtml()`` **页面加载**（哪怕 30 字节 hello 页）同步原生中止 exit 127，
  ``--disable-gpu`` / ``--no-sandbox`` / ``QTWEBENGINE_DISABLE_SANDBOX=1`` 全无效，
  faulthandler 拍不到栈——沙箱杀的是 Chromium 加载链，非本仓库代码问题；
- 故本脚本只在**真机**跑（PowerShell：``.venv\\Scripts\\python.exe
  scripts\\diag_help_scenario_smoke.py``）。

真机接线由 ``scripts_verify_tree_context_menu.py`` 的 Fake 工厂全量覆盖
（切换建页/喂文/复用/切插件重载），本脚本只补「真 MarkdownPreview 渲染
场景文档不崩」这最后一环。两条环境铁律（2026-09-16 沙箱实测）：

1. QtWebEngineWidgets 须在 QApplication 之前 import（PyQt6 硬性检查）；
2. **必须 ``QApplication(sys.argv)``，勿用 ``QApplication([])``**——空 argv
   时 Chromium 取不到可执行文件路径，首次 ``setHtml``（页面加载）同步
   原生中止 exit 127（构造视图没事、加载必崩；offscreen 与真平台同崩，
   faulthandler 拍不到栈）。二分实证：同脚本仅换 ``sys.argv`` 即 PASS。
"""
import sys

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, ".")

from PyQt6.QtWebEngineWidgets import QWebEngineView  # noqa: F401  须先于 QApplication

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import QApplication

app = QApplication(sys.argv)  # 勿改 QApplication([])：空 argv → setHtml 原生中止

from ui.components.plugin_help_dialog import PluginHelpDialog

dlg = PluginHelpDialog()  # 默认真工厂（惰性：此刻仍零 WebEngine 实例）
assert dlg._render_page is None, "构造即建渲染页？惰性失效"
dlg.select_plugin("flowchart")
dlg.select_scenario("④ 执行与查看状态")
dlg.scenario_toggle_btn.click()  # 首次切渲染：建真 MarkdownPreview + set_markdown
print("render page:", type(dlg._render_page).__name__, flush=True)
print("btn:", dlg.scenario_toggle_btn.text(), flush=True)
assert type(dlg._render_page).__name__ == "MarkdownPreview"

dlg.select_plugin("tasklist")  # 渲染态下切插件：实时喂新场景文档
dlg.scenario_toggle_btn.click()  # 切回源码
dlg.scenario_toggle_btn.click()  # 再切回渲染（复用同一页，不重建）
print("roundtrip ok", flush=True)

# 收尾卫生（对齐 autohide_docks 验证的经验）：落幕后 QApplication 析构可能
# 原生中止——末尾显式收掉对话框再退出，把析构拉回受控顺序
QTimer.singleShot(1500, dlg.close)
QTimer.singleShot(1600, app.quit)
app.exec()
dlg.hide()
del dlg
print("SMOKE OK: 帮助场景页真渲染链不崩", flush=True)
