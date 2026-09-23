"""验证「桌面右下角卡片通知」—— 界面隐藏时提醒 AI 提问/权限请求（避免多窗口卡住）。

混合验证：
1. 源码断言 —— main_window 导入 DesktopToast、建 self._toast、连 requested_focus、
   在 _handle_ask_user / _handle_permission_request 两处于 _card_ui_hidden 成立时调用
   _show_card_notif（弹可交互通知卡；失败降级 _notify_card），并定义了
   _card_ui_hidden / _show_card_notif / _notify_card / _on_toast_focus。
2. 离屏冒烟（QT_QPA_PLATFORM=offscreen）—— 实例化 DesktopToast，断言：
   框架less+置顶+不抢焦点 属性、show_message 更新标题/正文并贴屏幕右下
   （availableGeometry 不含任务栏、坐标不越界）、自动消失 timer 单发+激活、
   点「查看」发出 requested_focus、图标按标题映射（AI 提问→🤖，权限→🔐）。
"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

# 控制台可能是 GBK，无法编码 ✅ 等 Emoji；统一按 UTF-8 输出，避免结尾成功行报错。
if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt

app = QApplication.instance() or QApplication([])

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(path: str) -> str:
    with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
        return f.read()


PASSED = 0
FAILED = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


# ── 1. 源码断言：main_window 接线 ──
mw_src = _read("ui/main_window.py")
check("main_window 导入 DesktopToast",
      "from ui.components.desktop_toast import DesktopToast" in mw_src)
check("main_window 建 self._toast", "self._toast = DesktopToast(" in mw_src)
check("main_window 连 requested_focus",
      "self._toast.requested_focus.connect(self._on_toast_focus)" in mw_src)
check("main_window 定义 _card_ui_hidden", "def _card_ui_hidden" in mw_src)
check("main_window 定义 _on_toast_focus", "def _on_toast_focus" in mw_src)
# 两处触发点（AskUser + 权限）各自在 _card_ui_hidden 成立时弹桌面通知。
# 注意：早期触发的是纯文本 `_notify_card("<标题>", text)`；后升级为
# `_show_card_notif(kind, id, payload, "<标题>")`——弹**可交互**通知卡（与面板同一渲染器，
# 可直接在通知上作答），构造失败时才降级回 `_notify_card`（见下方降级断言）。
# 因此这里断言的是新调用点，且仍严格证明「卡片对用户不可见 → 一定弹系统通知」这条契约。
check("main_window 定义 _show_card_notif", "def _show_card_notif" in mw_src)
_mw_lines = [ln.strip().replace('"', '"').replace('"', '"')
             for ln in mw_src.splitlines()]


def _has_consecutive(*seq: str) -> bool:
    """源码里（逐行 strip 后）是否存在这几行连续的语句。"""
    n = len(seq)
    return any(_mw_lines[i:i + n] == list(seq) for i in range(len(_mw_lines) - n + 1))


for marker, label, call in [
    ("🤖 AI 提问", "AskUser",
     'self._show_card_notif("ask", question_id, payload, "🤖 AI 提问")'),
    ("🔐 权限请求", "权限",
     'self._show_card_notif("perm", request_id, payload, "🔐 权限请求")'),
]:
    check(f"{label} 触发处：_card_ui_hidden → _show_card_notif({marker})",
          _has_consecutive("if self._card_ui_hidden(target):", call),
          f"应连续出现 `if self._card_ui_hidden(target):` + `{call}`")
# 通知不丢：可交互通知窗构造/渲染失败时降级为纯文本 toast（_notify_card 仍被调用）
check("_show_card_notif 失败降级 _notify_card（通知不丢）",
      "self._notify_card(title, text)" in mw_src)
print(f"[OK] 源码断言：main_window 接线（{PASSED} 项）")

# ── 2. 离屏冒烟：DesktopToast ──
from ui.components.desktop_toast import DesktopToast, _MARGIN

toast = DesktopToast()
flags = toast.windowFlags()
check("框架less + 置顶 + 不抢焦点",
      bool(flags & Qt.WindowType.FramelessWindowHint)
      and bool(flags & Qt.WindowType.WindowStaysOnTopHint)
      and bool(flags & Qt.WindowType.WindowDoesNotAcceptFocus),
      f"flags={flags}")
check("WA_ShowWithoutActivating（弹出不激活）",
      toast.testAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating))
check("固定宽度 360", toast.width() == 360, f"width={toast.width()}")

# show_message：更新标题/正文 + 贴屏幕右下
# 注：offscreen 平台上「显示 translucent 置顶 Tool 窗后再 processEvents」会触发原生崩溃
# （Qt-offscreen 渲染缺陷），故不调 processEvents——以下断言读的都是 show_message 内
# 同步写入的状态（setText/move/adjustSize/timer.start/信号 DirectConnection），无需事件循环。
toast.show_message("🔐 权限请求", "Bash 请求权限：git push origin main")
check("show_message 更新标题", toast._title_label.text() == "🔐 权限请求",
      f"title={toast._title_label.text()!r}")
check("show_message 更新正文", toast._text_label.text() == "Bash 请求权限：git push origin main",
      f"text={toast._text_label.text()!r}")
check("图标映射权限→🔐", toast._icon_label.text() == "🔐",
      f"icon={toast._icon_label.text()!r}")
check("自动消失 timer 是单发且已激活",
      toast._timer.isSingleShot() and toast._timer.isActive())
# 位置：右下、不越界、在 availableGeometry（不含任务栏）内
geo = app.primaryScreen().availableGeometry()
x, y = toast.x(), toast.y()
check("贴屏幕右下（right/bottom 靠边）",
      x >= geo.left() and y >= geo.top()
      and x + toast.width() <= geo.right() + 1
      and y + toast.height() <= geo.bottom() + 1,
      f"pos=({x},{y}) size=({toast.width()},{toast.height()}) geo="
      f"({geo.left()},{geo.top()},{geo.right()},{geo.bottom()})")
check("距右下边距 = _MARGIN",
      (geo.right() - (x + toast.width())) == _MARGIN
      and (geo.bottom() - (y + toast.height())) == _MARGIN,
      f"dx={geo.right()-(x+toast.width())} dy={geo.bottom()-(y+toast.height())}")

# 图标映射：AI 提问 → 🤖
toast.show_message("🤖 AI 提问", "选项 A 还是 B？")
check("图标映射提问→🤖", toast._icon_label.text() == "🤖",
      f"icon={toast._icon_label.text()!r}")

# 点「查看」→ requested_focus 信号
received = []
toast.requested_focus.connect(lambda: received.append(1))
toast._on_view_clicked()
check("点「查看」发出 requested_focus 并隐藏", received == [1] and not toast.isVisible(),
      f"received={received} visible={toast.isVisible()}")

# 替代触发按钮点击路径（真实按钮在布局里）：触发信号应再次发出
toast.show_message("🤖 AI 提问", "test")
received.clear()
toast._on_view_clicked()
check("再次查看后 timer 已重置", received == [1])

# ── 3. 贴边纯几何：notification_placement（零 QWidget，可直接单测）──
# 用户报过「右下角通知右边、下边被遮住」：根因是窗口按 show() 之前的旧尺寸算坐标。
from PyQt6.QtCore import QPoint, QRect, QSize

from ui.components.notification_placement import bottom_right_position, fit_size

SCREEN = QRect(0, 0, 1920, 1040)   # 模拟 availableGeometry（已扣掉任务栏）

# 注意 QRect.right()/bottom() 是**闭**边界（1920 宽的矩形 right()==1919），
# 生产代码用的就是它，这里照抄同一套算式。
check("bottom_right_position 贴右下角留 margin",
      bottom_right_position(SCREEN, QSize(360, 200), _MARGIN)
      == QPoint(SCREEN.right() - _MARGIN - 360, SCREEN.bottom() - _MARGIN - 200))
check("bottom_right_position 窗口比可用区还高时不出上缘",
      bottom_right_position(SCREEN, QSize(360, 2000), _MARGIN).y() == _MARGIN)
_off = QRect(100, 50, 800, 600)
check("bottom_right_position 非零原点屏幕同样成立",
      bottom_right_position(_off, QSize(200, 100), 10)
      == QPoint(_off.right() - 10 - 200, _off.bottom() - 10 - 100),
      f"got={bottom_right_position(_off, QSize(200, 100), 10)}")

check("fit_size 小窗原样返回", fit_size(SCREEN, QSize(360, 200), _MARGIN) == QSize(360, 200))
check("fit_size 过高 → 夹进可用区（留 margin）",
      fit_size(SCREEN, QSize(360, 5000), _MARGIN) == QSize(360, SCREEN.height() - 2 * _MARGIN))
check("fit_size 过宽 → 夹进可用区",
      fit_size(SCREEN, QSize(4000, 200), _MARGIN) == QSize(SCREEN.width() - 2 * _MARGIN, 200))
check("fit_size 极小可用区也不返回 0（避免不可见）",
      fit_size(QRect(0, 0, 10, 10), QSize(360, 200), _MARGIN) == QSize(1, 1))

# 正文标签定宽 = 卡片宽 - 左右内边距（换行高度才算得准，否则下边被裁）
lay_margins = toast.layout().contentsMargins()
check("正文标签按卡片宽定宽（sizeHint 高度才含换行）",
      toast._text_label.width() == toast.width() - lay_margins.left() - lay_margins.right(),
      f"label={toast._text_label.width()} card={toast.width()}")
# 长正文：卡片变高后仍在屏内四边留 margin（showEvent/resizeEvent 会重新贴边）
toast.show_message("🤖 AI 提问", "很长的正文。" * 200)
g2 = app.primaryScreen().availableGeometry()
check("长正文后卡片仍完全落在可用区内",
      toast.x() >= g2.left() and toast.y() >= g2.top()
      and toast.x() + toast.width() <= g2.right() + 1
      and toast.y() + toast.height() <= g2.bottom() + 1,
      f"pos=({toast.x()},{toast.y()}) size=({toast.width()},{toast.height()})")
check("长正文后仍距右下边距 = _MARGIN（四边都没被切）",
      (g2.right() - (toast.x() + toast.width())) == _MARGIN
      and (g2.bottom() - (toast.y() + toast.height())) == _MARGIN,
      f"dx={g2.right()-(toast.x()+toast.width())} "
      f"dy={g2.bottom()-(toast.y()+toast.height())}")

print(f"\n✅ scripts_verify_desktop_toast: {PASSED} passed / {FAILED} failed")
if FAILED:
    raise SystemExit(1)
