# -*- coding: utf-8 -*-
"""离屏复现：按模板生成文件页「✨ AI 修改」按钮链路。

1. 构造 WorkProductsPanel（真 TemplateFilesPage 懒构造）
2. 选项目 → 进入 templates 页 → 点「AI 修改」
3. 检查：按钮是否可用 / modify_files 是否被 guard 早退 / 悬浮窗是否创建并可见
"""
import os, sys, tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import QTimer

app = QApplication(sys.argv)

from ui.work_products.panel import WorkProductsPanel

tmp = tempfile.mkdtemp(prefix="wb_tpl_")
os.makedirs(os.path.join(tmp, ".worknode"), exist_ok=True)

class FakeMW:
    def run_ai(self, **kwargs):
        print("[FakeMW.run_ai] called; label =", kwargs.get("run_label"))
        return "run-1"

panel = WorkProductsPanel(FakeMW())
page = panel._ensure_page("templates")
page.set_project(tmp, "demo")
print("project_dir:", repr(page._project_dir))
print("ai_runner is None:", page._ai_runner is None)
print("busy:", page._busy)
print("edit_files_button enabled:", page.edit_files_button.isEnabled())

# 直接调 modify_files（等价于点击，clicked 信号无 checked 参数差异）
page.modify_files()
win = page.ai_assistant._ai_window
print("ai window created:", win is not None)
if win is not None:
    print("ai window visible:", win.isVisible())
    print("execution target:", win.execution_target if hasattr(win, "execution_target") else "(n/a)")
    # 模拟用户点发送：确认回调是否走通到 FakeMW.run_ai
    try:
        page.ai_assistant._on_execute_requested("把标题改成 X")
        print("send chain: OK (见上方 FakeMW.run_ai 输出)")
    except Exception as exc:
        import traceback; traceback.print_exc()
        print("send chain: FAILED ->", exc)
print("status:", page.status.text())
