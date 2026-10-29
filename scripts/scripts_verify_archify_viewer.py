"""验证：archify 查看器（ui/archify_viewer.py）+ 就绪检测（core/integrations/archify.py）。

查看器用 **QWeb 桩**（不实例化真 WebEngine，offscreen 安全）：
1. off-the-record profile（QWebEngineProfile 构造不带 storeName）
2. 不 setWebChannel（图页无宿主桥；源码级 + 桩级双断言）
3. show_path → QUrl.fromLocalFile(绝对路径) + show/raise/activate
4. closeEvent → ignore + hide（关窗 ≠ 销毁）
5. main_window 接线：惰性单例 + WebEngine 失败降级 webbrowser.open（源码断言）

检测模块（零子进程——which/run 全 patch）：
6. 三态消息（就绪 / 已装 Node 缺或过旧 / 未装+安装指引）
7. 模块级缓存：cached_status 未预热 None / 二次调用同对象 / force 重查
"""
import os
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtCore import QUrl, Qt
from PyQt6.QtWidgets import QApplication, QWidget

APP = QApplication.instance() or QApplication(sys.argv[:1])

# ════════════════════════════════════════════════════════════════════
# 桩：QtWebEngineWidgets（必须在 import archify_viewer 前进 sys.modules）
# ════════════════════════════════════════════════════════════════════
PROFILE_CTORS = []   # QWebEngineProfile 构造参数快照
PAGE_CTORS = []      # QWebEnginePage 构造参数快照
VIEW_CALLS = []      # QWebEngineView 方法调用序列


class _FakeProfile(QWidget):
    def __init__(self, *args, **kwargs):
        super().__init__(args[0] if args and isinstance(args[0], QWidget) else None)
        PROFILE_CTORS.append({"args": len(args), "kwargs": sorted(kwargs)})


class _FakePage(QWidget):
    def __init__(self, *args, **kwargs):
        parent = None
        for a in args:
            if isinstance(a, QWidget):
                parent = a
        super().__init__(parent)
        PAGE_CTORS.append({"n_args": len(args), "kwargs": sorted(kwargs)})


class _FakeView(QWidget):
    def setPage(self, page):
        VIEW_CALLS.append(("setPage", page))
        self._page = page

    def setUrl(self, url):
        VIEW_CALLS.append(("setUrl", url.toString()))

    def setWebChannel(self, channel):  # 查看器绝不该调它
        VIEW_CALLS.append(("setWebChannel!", channel))


_mod = types.ModuleType("PyQt6.QtWebEngineWidgets")
_mod.QWebEngineProfile = _FakeProfile
_mod.QWebEnginePage = _FakePage
_mod.QWebEngineView = _FakeView
sys.modules.setdefault("PyQt6.QtWebEngineWidgets", _mod)

from ui.archify_viewer import ArchifyViewerWindow


# ── 1/2. off-record + 无 channel ──
win = ArchifyViewerWindow()
assert len(PROFILE_CTORS) == 1, PROFILE_CTORS
assert "storeName" not in PROFILE_CTORS[0]["kwargs"], \
    f"profile 应 off-the-record（不传 storeName）: {PROFILE_CTORS[0]}"
assert len(PAGE_CTORS) == 1, PAGE_CTORS
assert PAGE_CTORS[0]["n_args"] == 2, "page 应以 (profile, parent) 构造"
assert ("setPage", win._page) in VIEW_CALLS, VIEW_CALLS
assert not any(c[0] == "setWebChannel!" for c in VIEW_CALLS), \
    f"查看器不得 setWebChannel: {VIEW_CALLS}"

# 窗口形态：顶层（parent None）+ Window 标志 + 初始尺寸
assert win.parent() is None
assert win.windowFlags() & Qt.WindowType.Window
assert win.width() == 1200 and win.height() == 800, (win.width(), win.height())
# 布局边距 0、view 是唯一子控件
assert win.view.parent() is win
print("[OK] 1 查看器：off-record profile / (profile,parent) page / 无 setWebChannel / 顶层窗口形态")

# ── 3. show_path → 本地文件 URL + 前置 ──
html = os.path.join(tempfile.mkdtemp(prefix="wb_arch_viewer_"), "x.html")
with open(html, "w", encoding="utf-8") as f:
    f.write("<html></html>\n")
_shown = []
win.show = lambda: _shown.append("show")
win.raise_ = lambda: _shown.append("raise")
win.activateWindow = lambda: _shown.append("activate")
win.show_path(html)
want_url = QUrl.fromLocalFile(os.path.abspath(html)).toString()
assert ("setUrl", want_url) in VIEW_CALLS, VIEW_CALLS
assert _shown == ["show", "raise", "activate"], _shown
# 复用同一窗口顺序打开第二张
html2 = html.replace("x.html", "y.html")
with open(html2, "w", encoding="utf-8") as f:
    f.write("<html></html>\n")
win.show_path(html2)
assert ("setUrl", QUrl.fromLocalFile(os.path.abspath(html2)).toString()) in VIEW_CALLS
print("[OK] 2 show_path：QUrl.fromLocalFile(绝对路径) / show→raise→activate / 复用窗口")

# ── 4. closeEvent → ignore + hide ──
ignored = []


class _Ev:
    def ignore(self):
        ignored.append(True)


hidden = []
win.hide = lambda: hidden.append(True)
win.closeEvent(_Ev())
assert ignored == [True] and hidden == [True], (ignored, hidden)
print("[OK] 3 closeEvent：ignore + hide（关窗 ≠ 销毁）")

# ── 5. 源码守卫：不 setWebChannel / 不 storeName；main_window 惰性单例 + 降级 ──
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _src(rel: str) -> str:
    with open(os.path.join(ROOT, rel), "r", encoding="utf-8") as f:
        return f.read()


src_viewer = _src("ui/archify_viewer.py")
assert "setWebChannel" in src_viewer and "不 setWebChannel" in src_viewer, \
    "查看器应显式注释『不 setWebChannel』安全边界"
assert "storeName" not in src_viewer.split("class ArchifyViewerWindow")[1].replace("不传 storeName", ""), \
    "窗口类内不得出现 storeName 构造"
src_mw = _src("ui/main_window.py")
assert "_ensure_archify_window" in src_mw, "main_window 缺 archify 窗口惰性单例"
assert "open_archify_viewer" in src_mw, "main_window 缺 open_archify_viewer 入口"
assert "webbrowser.open" in src_mw, "main_window 缺 WebEngine 失败的 webbrowser 降级"
assert "ArchifyViewerWindow" in src_mw
print("[OK] 4 接线源码：查看器无桥注释 / main_window 单例 + open 入口 + webbrowser 降级")


# ════════════════════════════════════════════════════════════════════
# 检测模块（core/integrations/archify.py，子进程全 patch）
# ════════════════════════════════════════════════════════════════════
from unittest import mock

import core.integrations.archify as ax

TMP = tempfile.mkdtemp(prefix="wb_arch_detect_")
skill_dir = os.path.join(TMP, "archify")
os.makedirs(os.path.join(skill_dir, "bin"), exist_ok=True)
skill_md = os.path.join(skill_dir, "SKILL.md")
with open(skill_md, "w", encoding="utf-8") as f:
    f.write("---\ndescription: 图\n---\n# archify\n")
with open(os.path.join(skill_dir, "bin", "archify.mjs"), "w", encoding="utf-8") as f:
    f.write("// cli\n")


def _detect(installed: bool, node: "str | None", ver: str = "v22.1.0"):
    """patch 常量 + which/run 后跑一次 archify_status（缓存已清）。"""
    ax._cache = None
    with mock.patch.object(ax, "ARCHIFY_DIR", skill_dir), \
            mock.patch.object(ax, "ARCHIFY_SKILL_MD", skill_md), \
            mock.patch.object(ax, "ARCHIFY_CLI",
                              os.path.join(skill_dir, "bin", "archify.mjs")), \
            mock.patch("shutil.which", return_value=node), \
            mock.patch("subprocess.run",
                       return_value=mock.Mock(returncode=0, stdout=ver + "\n")):
        return ax.archify_status()


# 就绪
st = _detect(True, "C:/fake/node.exe")
assert st["installed"] is True and st["ok"] is True, st
assert st["node_major"] == 22 and st["node_path"] == "C:/fake/node.exe"
assert st["skill_md"] == skill_md and st["cli"].endswith("archify.mjs")
assert "就绪" in st["message"], st["message"]
# 已装但 Node 过旧
st2 = _detect(True, "C:/fake/node.exe", ver="v16.20.0")
assert st2["installed"] is True and st2["ok"] is False, st2
assert "Node ≥18" in st2["message"] and "16" in st2["message"], st2["message"]
# 已装但无 Node
st3 = _detect(True, None)
assert st3["ok"] is False and "未检测到 Node" in st3["message"], st3
# 未装（Node 好也不行）+ 安装指引
ax._cache = None
with mock.patch.object(ax, "ARCHIFY_SKILL_MD", os.path.join(TMP, "nope.md")), \
        mock.patch("shutil.which", return_value="C:/fake/node.exe"), \
        mock.patch("subprocess.run",
                   return_value=mock.Mock(returncode=0, stdout="v22.1.0\n")):
    st4 = ax.archify_status()
assert st4["installed"] is False and st4["ok"] is False, st4
assert ax.INSTALL_HINT in st4["message"] and "未安装" in st4["message"], st4["message"]
print("[OK] 5 archify_status 三态：就绪 / Node 过旧 / 未检测到 Node / 未装+安装指引")

# ── 6. 缓存语义 ──
ax._cache = None
assert ax.cached_status() is None, "未预热 cached_status 应为 None（消费方按未就绪降级）"
with mock.patch.object(ax, "ARCHIFY_SKILL_MD", skill_md), \
        mock.patch("shutil.which", return_value=None):
    a = ax.archify_status()
    b = ax.archify_status()  # 命中缓存：同对象、不再跑检测
assert a is b, "二次调用应命中模块级缓存（同对象）"
assert ax.cached_status() is a
# force=True 重查
with mock.patch.object(ax, "ARCHIFY_SKILL_MD", skill_md), \
        mock.patch("shutil.which", return_value="C:/fake/node.exe"), \
        mock.patch("subprocess.run",
                   return_value=mock.Mock(returncode=0, stdout="v22.9.9\n")):
    c = ax.archify_status(force=True)
assert c is not a and c["node_major"] == 22, c
print("[OK] 6 缓存：未预热 None / 二次同对象 / force 重查")

print("\n=== ALL VERIFICATIONS PASSED ===")
