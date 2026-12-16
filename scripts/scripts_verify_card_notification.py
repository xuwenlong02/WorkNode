# -*- coding: utf-8 -*-
"""可交互卡片通知窗验证 —— 源码断言，不实例化 WebEngine。

背景：Bash 沙箱里 new QWebEngineView（MarkdownPreview.setHtml）必崩（exit 127，
见 memory [[webengine-crashes-in-bash-sandbox]]），故本脚本**只做源码断言**，不 new 真渲染器。

覆盖：
  1. ui/components/card_notification.py：CardNotificationWindow 存在；frameless + 置顶 + WA_ShowWithoutActivating；
     **不含** WindowDoesNotAcceptFocus（需要点击选项/自定义输入）；内嵌 MarkdownPreview；连接 ask/perm 作答信号；
     show_ask_user / show_permission / _position_bottom_right。
  2. ui/main_window.py：import CardNotificationWindow；_card_notif 惰性属性；_card_ui_hidden 命中时走
     _show_card_notif（而非 _notify_card）；_show_card_notif 内 connect_answers 连到 _on_*_answered；
     _notif_pending 类型登记与作答后 _pop_notif_pending 同步；_handle_ai_finished 回收未响应卡。
  3. ui/widgets/markdown_preview.py：mark_ask_user_state 存在且与 mark_permission_state 同构（ask-{id} + ask-answered-note）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

PASSED = 0
FAILED = 0

_CNPATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "ui", "components", "card_notification.py")
_MWPATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                       "..", "ui", "widgets", "markdown_preview.py")


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def _read(path: str) -> str:
    with open(os.path.normpath(path), encoding="utf-8") as f:
        return f.read()


def main():
    cn = _read(_CNPATH)
    mw = _read(os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                             "..", "ui", "main_window.py")))
    mp = _read(_MWPATH)

    # ———— card_notification.py ————
    check("card_notification 有 CardNotificationWindow 类", "class CardNotificationWindow(QWidget):" in cn)
    check("card_notification 内嵌 MarkdownPreview", "from ui.widgets.markdown_preview import MarkdownPreview" in cn
          and "MarkdownPreview(self._shell)" in cn)
    check("card_notification 半透明不需要（opaque 深色 QFrame 外壳）",
          "#cardNotifShell" in cn and "QFrame#cardNotifShell" in cn)
    # 窗口标志：frameless + 置顶 + 不激活弹出；无 WindowDoesNotAcceptFocus
    check("card_notification frameless + 置顶",
          "FramelessWindowHint" in cn and "WindowType.WindowStaysOnTopHint" in cn)
    check("card_notification WA_ShowWithoutActivating", "WA_ShowWithoutActivating" in cn)
    check("card_notification 无 WindowDoesNotAcceptFocus",
          "Qt.WindowType.WindowDoesNotAcceptFocus" not in cn
          and "WindowDoesNotAcceptFocus)" not in cn)
    check("card_notification 连 ask/perm 作答信号",
          "def connect_answers(" in cn
          and "ask_user_answered.connect(ask_slot)" in cn
          and "permission_answered.connect(perm_slot)" in cn)
    check("card_notification show_ask_user/show_permission 追加渲染",
          "def show_ask_user(" in cn and "append_ask_user(question_id, payload)" in cn
          and "def show_permission(" in cn and "append_permission(request_id, payload)" in cn)
    check("card_notification 右下角定位", "def _position_bottom_right(" in cn
          and "availableGeometry()" in cn and "_MARGIN" in cn)

    # ———— main_window.py ————
    check("main_window import CardNotificationWindow",
          "from ui.components.card_notification import CardNotificationWindow" in mw)
    check("main_window _card_notif 惰性属性", "self._card_notif: CardNotificationWindow | None = None" in mw)
    check("main_window _notif_pending 登记未决卡片类型", "self._notif_pending: dict[str, str] = {}" in mw)
    # 元组带 run_id：同项目两条 run 并存时，run A 结束**不得**回收 run B 仍在
    # 等待的卡片（B 的 can_use_tool/ask Future 还挂着 → 按 ctx 过滤会把它标成
    # 「未响应」并把元信息 pop 掉，那条 run 永久卡死）
    check("main_window _pending_ask_meta 记录 ctx/run/target",
          "self._pending_ask_meta: dict[str, tuple[ProjectWorkspace, str, MarkdownPreview]]" in mw
          and "self._pending_permission_meta: dict[str, tuple[ProjectWorkspace, str, MarkdownPreview, str]]" in mw)
    check("main_window _card_ui_hidden 命中走 _show_card_notif（ask）",
          '_show_card_notif("ask", question_id, payload, "🤖 AI 提问")' in mw)
    check("main_window _card_ui_hidden 命中走 _show_card_notif（perm）",
          '_show_card_notif("perm", request_id, payload, "🔐 权限请求")' in mw)
    check("main_window 隐藏时不再只弹纯文本 toast",
          "self._notify_card(\"🤖 AI 提问\", self._ask_user_toast_text(payload))" not in mw
          and "self._notify_card(\"🔐 权限请求\", self._permission_toast_text(payload))" not in mw)
    check("main_window _show_card_notif 内 connect_answers 到作答槽",
          "connect_answers(self._on_ask_user_answered, self._on_permission_answered)" in mw)
    check("main_window _show_card_notif 降级纯文本 toast",
          "self._notify_card(title, text)" in mw)
    check("main_window _pop_notif_pending 清空后隐藏通知",
          "def _pop_notif_pending(" in mw and "self._notif_pending.pop(card_id, None)" in mw
          and "self._card_notif.hide()" in mw)
    check("main_window 作答后 pop 待决 + 标记面板卡已决（ask）",
          "_pop_notif_pending(question_id)" in mw and "target.mark_ask_user_state(question_id" in mw)
    check("main_window 作答后 pop 待决 + 标记面板卡已决（perm）",
          "_pop_notif_pending(request_id, state)" in mw and "mark_permission_state(request_id" in mw)
    check("main_window 运行结束回收未响应卡片",
          "mark_ask_user_state(qid, \"⚠️ 未响应（运行已结束）\")" in mw
          and '_pop_notif_pending(qid, "⚠️ 未响应（运行已结束）")' in mw)

    # ———— 贴右下角：不再被屏幕边缘切掉（用户报过右/下被遮住）————
    check("card_notification 用共享的贴边几何",
          "from ui.components.notification_placement import bottom_right_position, fit_size" in cn
          and "bottom_right_position(self._screen_rect(), self.size(), _MARGIN)" in cn)
    check("card_notification show 前先夹进可用区",
          "self._clamp_to_screen()" in cn
          and cn.index("self._clamp_to_screen()") < cn.index("self._position_bottom_right()\n        self.show()"))
    # WebEngine 异步撑高：show()/resize 之后必须重新贴边，否则下半截越出屏幕
    check("card_notification showEvent/resizeEvent 重新贴边",
          "def showEvent(self, event)" in cn and "def resizeEvent(self, event)" in cn
          and cn.count("self._position_bottom_right()") >= 3,
          f"调用点 {cn.count('self._position_bottom_right()')} 处（_show + showEvent + resizeEvent）")

    from PyQt6.QtCore import QPoint, QRect, QSize

    from ui.components.notification_placement import bottom_right_position, fit_size

    geo = QRect(0, 0, 1920, 1040)
    check("bottom_right_position 把窗口放进可用区（四边都不越界）",
          bottom_right_position(geo, QSize(460, 300), 14)
          == QPoint(geo.right() - 14 - 460, geo.bottom() - 14 - 300))
    check("bottom_right_position 窗口比屏幕还高 → 回落到上缘 margin 处",
          bottom_right_position(geo, QSize(460, 3000), 14).y() == 14)
    check("fit_size 把过高的卡片夹进可用区",
          fit_size(geo, QSize(460, 3000), 14) == QSize(460, geo.height() - 28))
    check("fit_size 不返回 0 尺寸（极端小屏也不会不可见）",
          fit_size(QRect(0, 0, 8, 8), QSize(460, 300), 14) == QSize(1, 1))

    # ———— markdown_preview.py ————
    check("markdown_preview.mark_ask_user_state 存在", "def mark_ask_user_state(self, question_id" in mp)
    check("mark_ask_user_state 用 ask-{id} + ask-answered-note",
          "ask-{question_id}" in mp and "ask-answered-note" in mp and "classList.contains('answered')" in mp)
    check("mark_ask_user_state 与 mark_permission_state 同构",
          mp.index("def mark_ask_user_state(") > mp.index("def mark_permission_state(")
          and "perm-note" in mp)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
