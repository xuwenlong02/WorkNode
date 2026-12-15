"""复现：切换项目后 ai_out.md 显示旧项目内容。

用 QTimer.singleShot(0) 模拟 WebEngine 的异步 loadStarted/loadFinished，
processEvents 泵事件。检查每次切换后页面实际显示的内容。
"""
import sys, time, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import QApplication, QWidget
from PyQt6.QtCore import QObject, pyqtSignal, Qt, QTimer
QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)


class FakeWebView(QWidget):
    """模拟 WebEngine：setHtml 异步触发 loadStarted→loadFinished。

    用队列模拟渲染进程：setHtml 排队；每次 loadStarted→loadFinished 从队列
    取出最早的一项作为"渲染完成显示的内容"。若连续 setHtml，中间项被顶掉。
    """
    loadStarted = pyqtSignal()
    loadFinished = pyqtSignal(bool)
    urlChanged = pyqtSignal(object)
    def __init__(self, parent=None):
        super().__init__(parent)
        self.shown_html = []          # 渲染进程实际显示的历史 html（按 loadFinished 顺序）
        self._queue = []
    def setHtml(self, html, baseUrl=None):
        self._queue.append(html)
        QTimer.singleShot(0, self._emit_loadStarted)   # 每次 setHtml 都触发一次加载
    def setUrl(self, url):
        # 大文档路径：markdown_preview._load_html 会写临时文件后 setUrl(file://)，
        # 桩里按 setHtml 一样入队（真实 WebEngine 二者都触发 loadStarted/loadFinished）
        import urllib.parse
        from pathlib import Path
        p = Path(url.toLocalFile())
        self.setHtml(p.read_text(encoding="utf-8", errors="replace"))
    def _emit_loadStarted(self):
        self.loadStarted.emit()
        QTimer.singleShot(0, self._emit_loadFinished)
    def _emit_loadFinished(self):
        if self._queue:
            done = self._queue.pop(0)   # 渲染进程展示最早排队的这份 html
            self.shown_html.append(done)
        self.loadFinished.emit(True)
    def page(self):
        return self
    def setWebChannel(self, channel):
        pass
    def runJavaScript(self, code, *args, **kwargs):
        pass
    def installEventFilter(self, obj):
        pass


import ui.widgets.markdown_preview as mp
mp.QWebEngineView = FakeWebView
app = QApplication([])
p = mp.MarkdownPreview()

# 准备两个真实项目的 ai_out.md
def load(name):
    path = rf"E:\{name}\.worknode\ai_out.md"
    if not os.path.exists(path):
        return ""
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()

a = load("AICoding") or "# AICoding 空"
b = load("ohos-rive") or "# ohos-rive 空"
print(f"AICoding ai_out.md: {len(a)} 字符; ohos-rive: {len(b)} 字符", file=sys.stderr, flush=True)

def pump(ms=50):
    t0 = time.time()
    while time.time() - t0 < ms/1000:
        app.processEvents()
        time.sleep(0.001)

def switch(content, label):
    """模拟 _on_project_loaded → set_markdown，并泵事件到页面稳定。"""
    p.set_markdown(content)
    pump(60)   # 等 loadStarted/loadFinished 完成
    # 页面"当前显示" = 最后一次 setHtml 的内容
    shown = p.web.shown_html[-1] if p.web.shown_html else "(无)"
    print(f"[{label}] _page_ready={p._page_ready} _load_count={p._load_count} "
          f"_needs_render={p._needs_render} 显示含AICoding={('AICoding' in shown)} 显示含ohos={'ohos' in shown}",
          file=sys.stderr, flush=True)
    return shown

# 场景 1：A→B 简单切换
switch(a, "A")
switch(b, "B")

# 场景 2：快速连续切换 A→B→A→B
switch(a, "A2")
switch(b, "B2")
switch(a, "A3")
switch(b, "B3")

# 场景 3：切换后立刻（页面未加载完）追加内容
p.set_markdown(a)
pump(10)  # 页面还在加载
p.append_markdown("\n--- 流式块 ---\n")   # 加载中追加
pump(60)
print(f"[A加载中追加] 页面最后setHtml含AICoding={('AICoding' in p.web.shown_html[-1])} 含流式块={'流式块' in p.web.shown_html[-1]}",
      file=sys.stderr, flush=True)

# 场景 4：切换到 B（B 内容小）后立即切回 A
switch(b, "B4")
switch(a, "A4")
print("[场景4结束] AICoding 显示正确:", "AICoding" in (p.web.shown_html[-1] if p.web.shown_html else ""),
      file=sys.stderr, flush=True)

print("\nDONE", file=sys.stderr, flush=True)
