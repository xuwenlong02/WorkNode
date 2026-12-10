# -*- coding: utf-8 -*-
"""「代码开发」并入「开始工作」项目 Tab（任务/代码切换）+ 编辑器按钮迁移验证。

背景（勿回退）：代码编辑器曾从输出 Dock 改为左导航独立页「代码开发」，
2026-09 按用户要求再合并进「开始工作」——每个项目 Tab 内容 =
ProjectWorkTab 容器（顶部「📋 任务 / 💻 代码」互斥胶囊，默认任务；
page 0 = StartWorkPanel 任务视图，page 1 = EditorPanel 代码视图）。
左导航「代码开发」项与页顶「项目：」切换条整体删除（Tab 栏本身就是
项目切换）；「📂 打开文件」按钮已删（编辑器跟随项目根）；
「💾 保存」「🔄 刷新」在目录右键菜单 + 仅**根目录节点**右缘常驻双图标
（DirectoryActionDelegate，12px——用户嫌 16 太粗大；子目录不加图标；
刷新 = 只刷被点的那个目录子树，右键菜单仍覆盖全部目录）。

覆盖：
1. 导航/页面契约（源码守卫 + ProjectWorkTab 行为）：菜单 5 项无 code、
   _build_page_actions 索引重排、旧页三件套（_code_dev_page/_editor_stack/
   _sync_project_switcher）全删、open_project 挂容器、open_editor_file
   三步跳转、_close_workspace 容器销毁、ProjectWorkTab 默认任务/
   set_view/set_editor/view_changed。
2. EditorPanel 工具栏瘦身：三个按钮与三个 _on_* 槽已删、QFileDialog 已清、
   save_requested → save_current_file 接线（emit 即调用）。
3. FileTreeWidget 保存/刷新：_build_context_menu 目录与文件都含 保存/刷新
   （文件两路发 save_file_requested / reload_file_requested）、
   _refresh_subtree 只刷该目录子树（新增文件可见、兄弟目录不动）；
   _find_item_by_path 定位；tooltip 提图标仅根节点。
4. DirectoryActionDelegate：仅根目录行 sizeHint 预留图标区（12px）；icon_rects
   几何；editorEvent 命中刷新/保存矩形发对应信号并吞事件、未命中不吞；
   子目录行/文件行无图标；图标 = 自绘简约线性（渲染落墨 + 源码守卫，
   Qt 标准图标已弃）。
5. 分支箭头自绘：QSS data URI 写法已除根（Qt 样式表解析器不吃 → 启动刷
   "Could not parse stylesheet" 警告，且 data URI 本就不渲染 → 箭头从未
   显示）；_BranchArrowTree.drawBranches 画线性 chevron（渲染落墨 +
   样式表零解析警告 + 源码守卫）。
7. Ctrl+S 保存 + 文件右键「保存/刷新」语义：面板级 QShortcut（文件树等
   普通控件焦点）与 EditorWidget eventFilter（Monaco=QWebEngineView 吃
   ShortcutOverride，QShortcut 收不到）双路径同落 save_current_file，
   幂等无害；save_file 按文件保存（未打开回落当前文件）；「刷新」= 从盘
   重载（干净直接重载、脏改动先确认、未打开/盘读不到静默）。
8. 共享动作条（六动作 = 「任务」视图同款）：扫描项目/AI 配置/会话管理/
   AI 协助/上下文/可用技能，全部路由到**激活 workspace** 面板的公开 façade
   （业务只有 StartWorkPanel 一份）；无项目停驻隐藏容器、有项目重挂进
   编辑器 session_actions_layout；AI 协助按钮镜像面板 ai_float_btn 态
   （button_state_changed 实时刷新，无项目回落闲置绿）。
"""
import os
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# 先 import 模块（连带 QtWebEngineWidgets），后建 QApplication（次序反了 WebEngine
# import 报错，见 scripts_verify_workspace_routing.py 同款注释）
import ui.editor.editor_panel as editor_panel_mod  # noqa: E402
import ui.editor.file_tree_widget as file_tree_mod  # noqa: E402
from ui.editor.directory_actions_delegate import DirectoryActionDelegate  # noqa: E402
from ui.editor.editor_panel import EditorPanel  # noqa: E402
from ui.editor.file_tree_widget import FileTreeWidget  # noqa: E402

PASSED = 0
FAILED = 0


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def read_src(root, *parts):
    with open(os.path.join(root, *parts), "r", encoding="utf-8") as f:
        return f.read()


import re as _re


def _body(source, name):
    """取 main_window.py 里某方法的函数体原文（源码守卫用）。"""
    m = _re.search(rf"^    def {name}\(self.*?(?=^    def |\Z)", source,
                   _re.MULTILINE | _re.DOTALL)
    return m.group(0) if m else None


def main() -> int:
    from PyQt6.QtCore import QEvent, QPointF, QRect, Qt
    from PyQt6.QtGui import QKeyEvent, QKeySequence, QMouseEvent
    from PyQt6.QtWidgets import (
        QApplication, QStyleOptionViewItem, QStyledItemDelegate, QWidget,
    )

    app = QApplication([])
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    # ══════════════════ 1. 导航/页面契约（源码守卫 + ProjectWorkTab 行为） ══════════════════
    src = read_src(root, "ui", "main_window.py")
    nsrc = read_src(root, "ui", "components", "nav_sidebar.py")
    check("1a 导航含设备管理/开发助手，无独立「代码开发」",
          'PAGE_ORDER = ["start", "products", "repos", "skills", "devices", "assistants", "settings"]' in nsrc
          and '("code", "代码开发"' not in nsrc
          and 'PAGE_ORDER = ["start", "code"' not in nsrc)
    check("1b _build_page_actions：code 项已删、索引连续重排",
          '("start", "🚀 开始工作", 0)' in src
          and '("products", "📦 工作产出", 1)' in src
          and '("repos", "📚 仓库管理", 2)' in src
          and '("skills", "🧩 SKILL管理", 3)' in src
          and '("devices", "📱 设备管理", 4)' in src
          and '("assistants", "🛠️ 开发助手", 5)' in src
          and '("skill_settings", "⚙️ 设置", 6)' in src
          and '("code", "💻 代码开发"' not in src)
    check("1c 独立页三件套整体删除（残留即错）",
          all(tok not in src for tok in (
              "_editor_stack", "_code_dev_page", "_sync_project_switcher",
              "_on_project_switcher_activated", "codeDevProjectSwitcher"))
          and "_build_code_dev_page" not in src)
    check("1d 工具栏/视图菜单不再挂 code 入口",
          'self._page_actions["code"]' not in src)
    check("1e open_project：Tab 页 = ProjectWorkTab 容器（_workspace 注入激活链）",
          "tab_view = ProjectWorkTab(panel)" in src
          and "tab_view._workspace = ctx" in src
          and "ctx.tab_view = tab_view" in src
          and "self.project_tabs.addTab(tab_view, name)" in src)
    oef = _body(src, "open_editor_file") or ""
    check("1f open_editor_file 三步：激活 Tab → 回开始工作页 → 切代码视图",
          "self.project_tabs.setCurrentWidget(tab_view)" in oef
          and "self.switch_page(0)" in oef
          and "tab_view.set_view(VIEW_CODE)" in oef
          and "self.switch_page(1)" not in oef)
    cw_body = _body(src, "_close_workspace")
    check("1g _close_workspace：容器随 Tab 销毁（tab_view.deleteLater）+ 重算门控",
          cw_body is not None
          and "ctx.tab_view.deleteLater()" in cw_body
          and "self._on_output_area_context_changed()" in cw_body
          and "_editor_stack" not in (cw_body or ""))
    ens_body = _body(src, "_ensure_editor")
    check("1h _ensure_editor：编辑器挂进 Tab 容器「代码」视图页（非 Dock 栈）",
          ens_body is not None
          and "tab_view.set_editor(editor)" in ens_body
          and "_editor_stack" not in ens_body)

    # ── 1i-1n ProjectWorkTab 行为（纯 QtWidgets，真组件离屏构造）──
    from ui.components.project_work_tab import (
        VIEW_CODE, VIEW_TASK, ProjectWorkTab,
    )

    task_page = QWidget()
    ctab = ProjectWorkTab(task_page)
    views: list[str] = []
    ctab.view_changed.connect(lambda v: views.append(v))
    check("1i 默认任务视图（用户拍板：默认任务，代码按需切换）",
          ctab.view() == VIEW_TASK and ctab.task_widget() is task_page
          and ctab.editor() is None)
    check("1i2 顶部只有一颗切换按钮，显示目标代码视图",
          ctab._switch_btn.text() == "💻 代码"
          and ctab._switch_btn.parentWidget().layout().count() == 2)
    ctab._switch_btn.click()
    check("1i3 点击切换按钮进入代码视图，按钮改显示任务",
          ctab.view() == VIEW_CODE and views == [VIEW_CODE]
          and ctab._switch_btn.text() == "📋 任务")
    ctab._switch_btn.click()
    check("1i4 再点击返回任务视图",
          ctab.view() == VIEW_TASK and views == [VIEW_CODE, VIEW_TASK]
          and ctab._switch_btn.text() == "💻 代码")
    views.clear()
    ctab.set_view(VIEW_CODE)
    check("1j set_view(code) → 切代码视图 + 发 view_changed（编程化切换同源）",
          ctab.view() == VIEW_CODE and views == [VIEW_CODE])
    ctab.set_view("bogus")
    check("1k 未知视图值忽略（不切不发）",
          ctab.view() == VIEW_CODE and views == [VIEW_CODE])
    editor_w = QWidget()
    ctab.set_editor(editor_w)
    check("1l set_editor 挂入编辑器（代码视图保持不被打断）",
          ctab.editor() is editor_w and ctab.view() == VIEW_CODE)
    ctab.set_view(VIEW_TASK)
    ctab.set_editor(editor_w)  # 重复挂同一编辑器 = 幂等 no-op
    check("1m set_editor 幂等；切回任务视图不发多余信号",
          ctab.view() == VIEW_TASK and views == [VIEW_CODE, VIEW_TASK])

    # ══════════════════ 2. EditorPanel 工具栏瘦身 ══════════════════
    panel = EditorPanel()
    gone = [a for a in ("open_btn", "save_btn", "refresh_btn",
                        "_on_open_file", "_on_save_file", "_on_refresh")
            if hasattr(panel, a)]
    check("2a 三个按钮与三个 _on_* 槽已删", not gone, gone)
    esrc = read_src(root, "ui", "editor", "editor_panel.py")
    check("2b QFileDialog 已清（不打开项目外文件）",
          "QFileDialog" not in esrc and "open_btn" not in esrc)
    check("2c 工具栏只剩当前文件标签（save/refresh 勿回退成工具栏按钮）",
          "self.file_label" in esrc and "QPushButton" not in esrc)
    # 连接发生在 __init__（绑定方法已定格），monkeypatch 实例属性触不到它——
    # 接线正确性走源码断言（3e/3i 已从行为侧验证信号通路）
    check("2d save_requested → save_current_file 接线（源码断言）",
          "self.file_tree.save_requested.connect(self.save_current_file)" in esrc)
    check("2e 工具栏有勿回退注释（打开文件已删 / 按钮迁目录）",
          "勿回退成工具栏按钮" in esrc and "不打开项目外" in esrc)

    # ══════════════════ 3. FileTreeWidget 保存/刷新 ══════════════════
    tmp = tempfile.mkdtemp(prefix="wb_codetest_")
    sub1 = os.path.join(tmp, "sub1")
    sub2 = os.path.join(tmp, "sub2")
    os.makedirs(sub1)
    os.makedirs(sub2)
    for p in (os.path.join(sub1, "a.txt"), os.path.join(sub2, "b.txt")):
        with open(p, "w", encoding="utf-8") as f:
            f.write("x")

    ft = FileTreeWidget()
    ft.set_root_path(tmp, reset_original=True)
    root_item = ft.tree.topLevelItem(0)
    check("3a 根节点已挂（路径 UserRole）",
          root_item is not None
          and root_item.data(0, Qt.ItemDataRole.UserRole) == tmp)

    # 右键菜单：目录含 保存/刷新；文件不含
    sub1_item = ft._find_item_by_path(sub1)
    check("3b _find_item_by_path 定位目录节点", sub1_item is not None)
    menu_dir = ft._build_context_menu(sub1_item, sub1, True)
    dir_texts = [a.text() for a in menu_dir.actions()]
    check("3c 目录菜单含 💾 保存 / 🔄 刷新（在设置基目录之前）",
          "💾 保存" in dir_texts and "🔄 刷新" in dir_texts
          and dir_texts.index("💾 保存") < dir_texts.index("🗂 设置基目录"),
          dir_texts)
    file_path = os.path.join(sub1, "a.txt")
    ft._refresh_subtree(sub1_item)  # 先装载 sub1 子节点，取文件节点
    file_item = ft._find_item_by_path(file_path)
    menu_file = ft._build_context_menu(file_item, file_path, False)
    file_texts = [a.text() for a in menu_file.actions()]
    check("3d 文件菜单也含 💾 保存 / 🔄 刷新（用户拍板：右键菜单支持保存、刷新）",
          "💾 保存" in file_texts and "🔄 刷新" in file_texts
          and file_texts.index("💾 保存") < file_texts.index("⬆️ 回到上一级"),
          file_texts)
    got_save_file: list[str] = []
    ft.save_file_requested.connect(lambda p: got_save_file.append(p))
    next(a for a in menu_file.actions() if a.text() == "💾 保存").trigger()
    check("3d2 文件菜单 💾 保存 → save_file_requested(path)",
          got_save_file == [file_path], got_save_file)
    got_reload: list[str] = []
    ft.reload_file_requested.connect(lambda p: got_reload.append(p))
    next(a for a in menu_file.actions() if a.text() == "🔄 刷新").trigger()
    check("3d3 文件菜单 🔄 刷新 → reload_file_requested(path)",
          got_reload == [file_path], got_reload)

    # 保存动作 → save_requested
    got_save = []
    ft.save_requested.connect(lambda: got_save.append(1))
    next(a for a in menu_dir.actions() if a.text() == "💾 保存").trigger()
    check("3e 菜单 💾 保存 → save_requested", len(got_save) == 1)

    # 刷新动作 = 只刷该目录子树：sub1 新增文件可见，sub2 不动
    with open(os.path.join(sub1, "c.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    next(a for a in menu_dir.actions() if a.text() == "🔄 刷新").trigger()
    sub1_texts = [sub1_item.child(i).text(0) for i in range(sub1_item.childCount())]
    sub2_item = ft._find_item_by_path(sub2)
    check("3f 🔄 只刷该目录（新文件 c.txt 可见）",
          "a.txt" in sub1_texts and "c.txt" in sub1_texts, sub1_texts)
    check("3g 兄弟目录 sub2 不受影响（未预装载保持懒加载占位）",
          sub2_item.childCount() == 1
          and sub2_item.child(0).text(0) == "Loading...")

    # delegate 图标点击 → 按路径定位 → 刷该目录
    with open(os.path.join(sub1, "d.txt"), "w", encoding="utf-8") as f:
        f.write("x")
    ft._action_delegate.refresh_clicked.emit(sub1)
    sub1_texts2 = [sub1_item.child(i).text(0) for i in range(sub1_item.childCount())]
    check("3h delegate 🔄 图标 → _refresh_dir_by_path 生效（d.txt 可见）",
          "d.txt" in sub1_texts2, sub1_texts2)
    got_save2 = []
    ft.save_requested.connect(lambda: got_save2.append(1))
    ft._action_delegate.save_clicked.emit(sub1)
    check("3i delegate 💾 图标 → save_requested 转发", len(got_save2) == 1)

    # tooltip 提示双图标（仅根节点；子目录只有路径）
    check("3j tooltip 提图标仅根节点（子目录不提）",
          "💾 保存" in root_item.toolTip(0) and "🔄 刷新" in root_item.toolTip(0)
          and "右侧图标" not in sub1_item.toolTip(0),
          (root_item.toolTip(0), sub1_item.toolTip(0)))
    # 找不到的路径静默（不炸）
    ft._refresh_dir_by_path(os.path.join(tmp, "no-such-dir"))
    check("3k 未知路径刷新静默忽略", True)

    # ══════════════════ 4. DirectoryActionDelegate ══════════════════
    delegate = ft._action_delegate
    base = QStyledItemDelegate()
    opt = QStyleOptionViewItem()

    check("4a0 图标 12px（用户嫌 16 太粗大）",
          DirectoryActionDelegate.ICON_SIZE == 12
          and DirectoryActionDelegate.ICON_AREA_W
          == DirectoryActionDelegate.AREA_MARGIN
          + DirectoryActionDelegate.ICON_SIZE * 2 + DirectoryActionDelegate.ICON_GAP)

    model = ft.tree.model()
    root_index = ft.tree.indexFromItem(root_item)
    sub1_index = ft.tree.indexFromItem(sub1_item)
    file_index = ft.tree.indexFromItem(file_item)
    d_size = delegate.sizeHint(opt, root_index)
    b_size = base.sizeHint(opt, root_index)
    check("4a 根目录行 sizeHint 预留图标区",
          d_size.width() == b_size.width() + DirectoryActionDelegate.ICON_AREA_W,
          (d_size.width(), b_size.width()))
    s_size = delegate.sizeHint(opt, sub1_index)
    s_base = base.sizeHint(opt, sub1_index)
    check("4a2 非根目录行不加宽（图标仅根节点，用户拍板）",
          s_size.width() == s_base.width(),
          (s_size.width(), s_base.width()))
    f_size = delegate.sizeHint(opt, file_index)
    f_base = base.sizeHint(opt, file_index)
    check("4b 文件行 sizeHint 不预留",
          f_size.width() == f_base.width())

    row_rect = QRect(0, 0, 300, 24)
    save_r, refresh_r = delegate.icon_rects(row_rect)
    check("4c icon_rects 贴行右缘（刷新在外、保存在其左）",
          refresh_r.right() == row_rect.right() - DirectoryActionDelegate.AREA_MARGIN
          and save_r.left() == refresh_r.left()
          - DirectoryActionDelegate.ICON_GAP - DirectoryActionDelegate.ICON_SIZE
          and save_r.top() >= row_rect.top() and save_r.bottom() <= row_rect.bottom())

    def mouse_release(x, y):
        return QMouseEvent(
            QEvent.Type.MouseButtonRelease, QPointF(float(x), float(y)),
            Qt.MouseButton.LeftButton, Qt.MouseButton.LeftButton,
            Qt.KeyboardModifier.NoModifier,
        )

    opt.rect = row_rect
    hit_refresh = []
    hit_save = []
    delegate.refresh_clicked.connect(lambda p: hit_refresh.append(p))
    delegate.save_clicked.connect(lambda p: hit_save.append(p))

    ev = mouse_release(refresh_r.center().x(), refresh_r.center().y())
    r = delegate.editorEvent(ev, model, opt, root_index)
    check("4d 根目录行命中 🔄 矩形 → 发 refresh_clicked 并吞事件",
          len(hit_refresh) == 1 and hit_refresh[0] == tmp and r is True)
    ev = mouse_release(save_r.center().x(), save_r.center().y())
    r = delegate.editorEvent(ev, model, opt, root_index)
    check("4e 根目录行命中 💾 矩形 → 发 save_clicked 并吞事件",
          len(hit_save) == 1 and hit_save[0] == tmp and r is True)
    hit_refresh.clear()
    hit_save.clear()
    mid_x = (save_r.left() + 0) // 2
    ev = mouse_release(max(mid_x, 2), row_rect.center().y())
    r = delegate.editorEvent(ev, model, opt, root_index)
    check("4f 根目录行未命中图标 → 不发信号不吞事件",
          not hit_refresh and not hit_save and r is not True)
    ev = mouse_release(refresh_r.center().x(), refresh_r.center().y())
    delegate.editorEvent(ev, model, opt, file_index)
    delegate.editorEvent(ev, model, opt, sub1_index)
    check("4g 文件行/子目录行不命中（图标仅根节点）",
          not hit_refresh and not hit_save)

    # ── 4h/4i 图标绘制：自绘简约线性（渲染到 QImage 验证落墨与配色）──
    from PyQt6.QtGui import QColor, QImage, QPainter

    def icon_ink(draw_fn):
        img = QImage(12, 12, QImage.Format.Format_ARGB32)
        img.fill(0)
        p = QPainter(img)
        draw_fn(p, QRect(0, 0, 12, 12), QColor("#d4d4d4"))
        p.end()
        px = [img.pixelColor(x, y) for x in range(12) for y in range(12)]
        ink = [c for c in px if c.alpha() > 40]
        near = [c for c in ink if abs(c.red() - 212) <= 45
                and abs(c.green() - 212) <= 45 and abs(c.blue() - 212) <= 45]
        return len(ink), len(near)

    s_ink, s_near = icon_ink(delegate._paint_save_icon)
    check("4h 保存图标自绘落墨且为传入色（简约线性，勿回退 Qt 标准图标）",
          s_ink >= 8 and s_near == s_ink, (s_ink, s_near))
    r_ink, r_near = icon_ink(delegate._paint_refresh_icon)
    check("4i 刷新图标自绘落墨且为传入色（开口圆弧 + 实心箭头）",
          r_ink >= 8 and r_near == r_ink, (r_ink, r_near))

    dsrc = read_src(root, "ui", "editor", "directory_actions_delegate.py")
    check("4j 图标=自绘简约线性（Qt 标准图标已弃：粗大、风格不一致）",
          "standardIcon" not in dsrc and "SP_DialogSaveButton" not in dsrc
          and "SP_BrowserReload" not in dsrc
          and "_paint_save_icon" in dsrc and "_paint_refresh_icon" in dsrc
          and "Antialiasing" in dsrc
          and "QPalette.ColorRole.Text" in dsrc)

    # ══════════════════ 5. 分支箭头自绘 + 样式表零解析警告 ══════════════════
    # 背景：原 QSS ``image: url(data:image/svg+xml,...)`` 分支箭头 Qt 样式表
    # 解析器不吃（启动即刷 "Could not parse stylesheet of object QTreeWidget"
    # 警告），且 QSS image 本就不支持 data URI → 箭头从未画出来。改为
    # _BranchArrowTree.drawBranches 自绘线性 chevron（先 super 保留 QSS
    # ::branch 的缩进指导线；::branch 规则命中而无 image 时 Qt 不画默认
    # 箭头，不会双箭头）。勿改回 QSS data URI 写法。
    from PyQt6.QtCore import QtMsgType, qInstallMessageHandler

    fsrc = read_src(root, "ui", "editor", "file_tree_widget.py")
    check("5a QSS data URI 分支箭头已除根（勿改回：解析警告 + 箭头不渲染）",
          "url(data:" not in fsrc and "image: url(" not in fsrc)
    check("5b 分支箭头 = _BranchArrowTree.drawBranches 自绘（先 super 保留缩进指导线）",
          "class _BranchArrowTree(QTreeWidget)" in fsrc
          and "def drawBranches(" in fsrc
          and "super().drawBranches(" in fsrc
          and "_BranchArrowTree(self)" in fsrc)

    # 5c 渲染落墨：经控件自身 viewport().grab()（直接拿外挂 QPainter 调
    #     drawBranches 会原生崩，勿用）；深度 0 行的箭头槽 = x∈[0,20)，取
    #     x∈[3,18)（避开 ::branch 指导线 x=0 列与行文本）
    from PyQt6.QtWidgets import QTreeWidgetItem

    leaf_row = QTreeWidgetItem(ft.tree, ["leafrow"])  # 顶层叶子行：不应有箭头
    ft.tree.resize(300, 400)
    ft.tree.show()
    vp_img = ft.tree.viewport().grab().toImage()

    def arrow_strip_ink(item) -> int:
        r = ft.tree.visualItemRect(item)
        n = 0
        for x in range(3, 19):
            for y in range(r.top(), r.bottom() + 1):
                pc = vp_img.pixelColor(x, y)
                if (abs(pc.red() - 60) + abs(pc.green() - 60)
                        + abs(pc.blue() - 60)) > 60:
                    n += 1
        return n

    root_ink = arrow_strip_ink(root_item)   # 根目录行（有 sub1/sub2 子节点）
    leaf_ink = arrow_strip_ink(leaf_row)
    check("5c 深度0箭头槽：展开父行 chevron 落墨、叶子行干净",
          root_ink >= 6 and leaf_ink == 0, (root_ink, leaf_ink))

    # 5d 样式表重新应用零解析警告（修复前每次启动刷两条）
    warns: list[str] = []

    def _on_qt_msg(mode, _ctx, message):
        if mode == QtMsgType.QtWarningMsg:
            warns.append(message)

    qInstallMessageHandler(_on_qt_msg)
    ft.tree.setStyleSheet(ft.tree.styleSheet())  # 重新 setStyleSheet → 重新解析
    qInstallMessageHandler(None)
    check("5d 树样式表零解析警告（Could not parse stylesheet 已除根）",
          not [s for s in warns if "Could not parse stylesheet" in s], warns[:2])

    # ══════════════════ 6. 输出共享门控（合并后：门控只看项目 Tab） ══════════════════
    # 输出 Dock（AI 输出/Log/终端）在项目 Tab 的任务/代码**两个视图共享同一组
    # 实例**（内容 stack 按 workspace 换页、零 reparent），门控统一收敛到
    # _output_area_visible；合并后它只剩「开始工作页 ∧ 项目 Tab」一条（🏠
    # 首页 Tab 0 不算），视图切换（view_changed）不接线任何门控重算。
    oav_body = _body(src, "_output_area_visible")
    check("6a _output_area_visible 只剩 _is_start_page（任务/代码两视图共享）",
          oav_body is not None
          and "self._is_start_page()" in oav_body
          and "currentIndex() != 1" not in oav_body
          and "_editor_stack" not in oav_body)
    check("6b 门控调用点整体迁移（残留即错）",
          "self._apply_dock_visibility_for_page(self._is_start_page())" not in src
          and "if not self._is_start_page()" not in src
          and "self._output_area_visible()" in _body(src, "_on_drawer_strip_clicked"))
    check("6c ensure_ai_output_visible 门控用 _output_area_visible"
          "（代码视图 ▶ 起跑也能拉回 AI 输出面板）",
          "_output_area_visible" in (_body(src, "ensure_ai_output_visible") or ""))
    check("6d view_changed 不接门控（切视图不动输出区，纯 UI）",
          "view_changed.connect" not in src)

    # ══════════════════ 7. Ctrl+S 保存 + 文件右键「保存/刷新」语义 ══════════════════
    # Ctrl+S 双路径：面板级 QShortcut（文件树/工具栏等普通控件焦点）+
    # EditorWidget eventFilter 拦 Monaco（QWebEngineView 接受 ShortcutOverride
    # 后宿主 QShortcut 收不到该键，qtmonaco 页面内也无保存绑定）→ 发
    # save_requested → 同一 save_current_file，幂等无害（对齐 ScheduleEditor
    # 双路径先例）。文件右键「保存」= 已打开保存该文件（未打开回落当前文件，
    # 与目录菜单一致）；「刷新」= 从盘重载（干净直接重载、脏改动先确认、
    # 未打开/盘读不到静默返回）。
    wsrc = read_src(root, "ui", "editor", "editor_widget.py")
    check("7a EditorWidget：save_requested 信号 + Monaco 挂 eventFilter（源码断言）",
          "save_requested = pyqtSignal()" in wsrc
          and "self._monaco.installEventFilter(self)" in wsrc)
    check("7b EditorPanel：Ctrl+S 快捷键 + Monaco 内保存接线（源码断言）",
          "QShortcut(QKeySequence.StandardKey.Save, self)" in esrc
          and "WidgetWithChildrenShortcut" in esrc
          and "editor.save_requested.connect(self.save_current_file)" in esrc
          and "self.file_tree.save_file_requested.connect(self._on_tree_save_file_requested)" in esrc
          and "self.file_tree.reload_file_requested.connect(self._on_tree_reload_file_requested)" in esrc)
    check("7b2 快捷键本体：StandardKey.Save + WidgetWithChildrenShortcut",
          panel._save_shortcut.key() == QKeySequence(QKeySequence.StandardKey.Save)
          and panel._save_shortcut.context()
          == Qt.ShortcutContext.WidgetWithChildrenShortcut)

    # 7c eventFilter 行为：EditorWidget 子类桩直呼 QWidget.__init__（跳过
    #     EditorWidget.__init__——它会建真 Monaco/WebEngine，离屏验证一律桩掉；
    #     子类保证 eventFilter 里的零参 super() 正常解析，且继承真 save_requested
    #     信号）。直接调用 host.eventFilter(...)：offscreen 下 QCoreApplication
    #     .sendEvent 派发合成按键会原生中止 exit 127（沙箱实证），直调同一真方法
    from PyQt6.QtCore import pyqtSignal  # noqa: F401（其它小节用）
    from ui.editor.editor_widget import EditorWidget

    class _FilterHost(EditorWidget):
        def __init__(self):
            QWidget.__init__(self)

    host = _FilterHost()
    host._monaco = QWidget()
    fired = []
    host.save_requested.connect(lambda: fired.append(1))
    r1 = host.eventFilter(
        host._monaco,
        QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_S,
                  Qt.KeyboardModifier.ControlModifier))
    check("7c eventFilter：Monaco 上 Ctrl+S → save_requested 并吞事件",
          fired == [1] and r1 is True)
    r2 = host.eventFilter(
        host._monaco,
        QKeyEvent(QEvent.Type.KeyPress, Qt.Key.Key_A,
                  Qt.KeyboardModifier.NoModifier))
    check("7c2 eventFilter：其它按键透传（不吞不误发）", fired == [1] and r2 is False)

    # 7d-7l 面板保存/重载链路（Fake 编辑器桩：直呼 QWidget.__init__ 跳过
    #     EditorWidget.__init__（不建真 Monaco），isinstance 判定照常成立）
    ptmp = tempfile.mkdtemp(prefix="wb_codesave_")
    fa = os.path.join(ptmp, "a.md")
    fb = os.path.join(ptmp, "b.md")
    with open(fa, "w", encoding="utf-8") as f:
        f.write("A0")
    with open(fb, "w", encoding="utf-8") as f:
        f.write("B0")

    class _FakeEditor(EditorWidget):
        def __init__(self, path, text):
            QWidget.__init__(self)
            self._p = path
            self._t = text

        def get_current_file(self):
            return self._p

        def get_content(self):
            return self._t

        def reload_file(self, path, content):
            self._t = content

    fa_ed, fb_ed = _FakeEditor(fa, "A1"), _FakeEditor(fb, "B1")
    panel._open_files = {fa: fa_ed, fb: fb_ed}
    panel.tab_widget.addTab(fa_ed, "● a.md")
    panel.tab_widget.addTab(fb_ed, "b.md")
    panel.tab_widget.setCurrentIndex(0)
    saved = []
    panel.file_saved.connect(lambda p, c: saved.append((p, c)))

    panel.save_current_file()
    with open(fa, "r", encoding="utf-8") as f:
        disk_a = f.read()
    check("7d save_current_file 写盘当前文件", disk_a == "A1", disk_a)
    check("7e save_current_file 发 file_saved + 清标签修改标记",
          saved == [(fa, "A1")] and panel.tab_widget.tabText(0) == "a.md",
          (saved, panel.tab_widget.tabText(0)))

    panel._save_shortcut.activated.emit()  # 面板级 Ctrl+S 路径
    check("7f Ctrl+S 快捷键 → save_current_file（emit 即保存）",
          saved == [(fa, "A1"), (fa, "A1")])

    panel._on_tree_save_file_requested(fb)  # 已打开、非当前 → 保存该文件
    with open(fb, "r", encoding="utf-8") as f:
        disk_b = f.read()
    check("7g 文件右键「保存」已打开文件 → save_file 该文件（不碰当前）",
          disk_b == "B1" and saved[-1] == (fb, "B1"))

    fa_ed._t = "A2"
    panel._on_tree_save_file_requested(os.path.join(ptmp, "nope.md"))
    with open(fa, "r", encoding="utf-8") as f:
        check("7h 未打开文件「保存」→ 回落保存当前文件（与目录菜单一致）",
              f.read() == "A2")

    # 刷新语义：干净直接重载（不弹确认）；脏改动弹确认（No 保留 / Yes 重载）；
    # 未打开 / 盘读不到静默
    from PyQt6.QtWidgets import QMessageBox
    import ui.editor.editor_panel as ep_mod

    ask_log: list[tuple] = []
    question_ret = {"ret": QMessageBox.StandardButton.Yes}
    orig_question = ep_mod.QMessageBox.question

    def _fake_question(*a, **k):
        ask_log.append(a)
        return question_ret["ret"]

    ep_mod.QMessageBox.question = staticmethod(_fake_question)
    try:
        panel._on_tree_reload_file_requested(fa)  # 盘 A2 == 编辑区 A2 → 干净
        check("7i 干净文件「刷新」→ 不弹确认直接从盘重载",
              ask_log == [] and fa_ed._t == "A2")
        fa_ed._t = "A3"  # 脏：盘 A2 ≠ 编辑区 A3
        question_ret["ret"] = QMessageBox.StandardButton.No
        panel._on_tree_reload_file_requested(fa)
        check("7j 脏文件「刷新」拒绝 → 保留编辑区内容",
              fa_ed._t == "A3" and len(ask_log) == 1)
        question_ret["ret"] = QMessageBox.StandardButton.Yes
        panel._on_tree_reload_file_requested(fa)
        check("7k 脏文件「刷新」确认 → 从盘重载（丢弃改动）",
              fa_ed._t == "A2" and len(ask_log) == 2)
        panel._on_tree_reload_file_requested(os.path.join(ptmp, "nope.md"))
        os.remove(fb)
        panel._on_tree_reload_file_requested(fb)  # 盘上已删 → 静默
        check("7l 未打开 / 盘读不到的「刷新」静默忽略（无弹窗无异常）",
              len(ask_log) == 2)
    finally:
        ep_mod.QMessageBox.question = orig_question

    # ══════════════════ 8. 页顶动作条（六动作路由 + AI 按钮镜像） ══════════════════
    # 与「开始工作」页同款六动作，业务只在 StartWorkPanel（公开 façade），
    # MainWindow 只按激活 workspace 路由——零平行实现（对齐 UI/业务分工 #7）。
    from PyQt6.QtWidgets import QPushButton

    from ui.main_window import _CODE_DEV_ACTIONS
    from ui.start_work import StartWorkPanel
    from ui.components.ai_assistant import AIAssistant

    check("8a 动作清单：六动作、顺序与「开始工作」页一致（用户点名的顺序）",
          [k for k, _, _ in _CODE_DEV_ACTIONS]
          == ["scan", "ai_config", "session", "ai", "context", "skills"])
    build_body = _body(src, "_build_code_dev_action_parking")
    check("8b 按钮构建：_codedev_btns 注册 + 统一 _on_code_dev_action 路由"
          "（_init_ui 建停驻容器后立即同步一次可用态）",
          build_body is not None
          and "self._codedev_btns" in build_body
          and "_on_code_dev_action(k)" in build_body
          and "_codedev_action_parking" in build_body
          and "self._build_code_dev_action_parking()\n"
              "        self._sync_code_dev_actions()" in src)
    route_body = _body(src, "_on_code_dev_action")
    check("8c 路由表：六动作全落面板 façade / ai_assistant.trigger（零平行实现）",
          route_body is not None
          and "panel.scan_project()" in route_body
          and "panel.open_ai_config()" in route_body
          and "panel.open_session_manager()" in route_body
          and "panel.ai_assistant.trigger()" in route_body
          and "panel.open_context_mirror()" in route_body
          and "panel.pick_temp_skills()" in route_body)
    sync_sites = (_body(src, "activate_workspace") or "") + (_body(src, "_close_workspace") or "")
    check("8d 激活/关闭 workspace 末尾同步动作条",
          sync_sites.count("self._sync_code_dev_actions()") == 2)
    check("8e _wire_workspace 接 AIAssistant.button_state_changed（镜像实时刷新）",
          "button_state_changed.connect" in (_body(src, "_wire_workspace") or ""))
    check("8f 面板 façade：扫描/AI 配置/会话/上下文 + 技能入口都在（供路由调用）",
          all(callable(getattr(StartWorkPanel, n, None)) for n in (
              "scan_project", "open_ai_config", "open_session_manager",
              "open_context_mirror", "pick_temp_skills"))
          and hasattr(AIAssistant, "button_state_changed")
          and callable(getattr(AIAssistant, "trigger", None)))

    # 8g-8l 行为侧：裸 QMainWindow 嫁接真方法，Fake 面板收路由
    from PyQt6.QtWidgets import QMainWindow

    import ui.main_window as mw_mod  # noqa: F401 - 触发模块加载（勿构造实例）
    from ui.main_window import MainWindow

    class _Ctx:
        def __init__(self, key, panel):
            self.key = key
            self.panel = panel
            self.lightweight = False

    class _FakeAssistant:
        def __init__(self):
            self.ai_float_btn = QPushButton("🤖 AI 协助")
            self.triggers = 0

        def trigger(self):
            self.triggers += 1

    class _FakePanel:
        def __init__(self):
            self.calls: list[str] = []
            self.ai_assistant = _FakeAssistant()

        def scan_project(self):
            self.calls.append("scan")

        def open_ai_config(self, initial_page=""):
            self.calls.append("ai_config")

        def open_session_manager(self):
            self.calls.append("session")

        def open_context_mirror(self, target=""):
            self.calls.append("context")

        def pick_temp_skills(self):
            self.calls.append("skills")

    win2 = QMainWindow()
    win2._workspaces = {}
    win2._active_key = None
    win2._active_workspace = MainWindow._active_workspace.__get__(win2)
    win2._on_code_dev_action = MainWindow._on_code_dev_action.__get__(win2)
    win2._sync_code_dev_actions = MainWindow._sync_code_dev_actions.__get__(win2)
    win2._codedev_btns = {key: QPushButton(label)
                          for key, label, _tip in _CODE_DEV_ACTIONS}
    for key, _label, _tip in _CODE_DEV_ACTIONS:
        win2._codedev_btns[key].clicked.connect(
            lambda _c=False, k=key: win2._on_code_dev_action(k))

    win2._sync_code_dev_actions()
    check("8g 无激活项目：六按钮全置灰、AI 按钮回落「🤖 AI 协助」闲置绿",
          all(not b.isEnabled() for b in win2._codedev_btns.values())
          and win2._codedev_btns["ai"].text() == "🤖 AI 协助"
          and "#10a37f" in win2._codedev_btns["ai"].styleSheet())
    for b in win2._codedev_btns.values():
        b.click()  # 置灰 + 无路由目标：不崩不副作用
    check("8h 置灰/无项目时点击零副作用（路由对 None 面板早退）", True)

    p1 = _FakePanel()
    ctx2 = _Ctx("k8", p1)
    win2._workspaces["k8"] = ctx2
    win2._active_key = "k8"
    win2._sync_code_dev_actions()
    check("8i 有激活项目：六按钮全部可用",
          all(b.isEnabled() for b in win2._codedev_btns.values()))
    for key, _label, _tip in _CODE_DEV_ACTIONS:
        win2._codedev_btns[key].click()
    check("8j 六动作逐键路由：五项落面板 façade、AI 项落 ai_assistant.trigger",
          p1.calls == ["scan", "ai_config", "session", "context", "skills"]
          and p1.ai_assistant.triggers == 1)

    src_btn = p1.ai_assistant.ai_float_btn
    src_btn.setText("⏹️ 停止 AI")
    src_btn.setStyleSheet("background-color: #dc3545; color: white; font-weight: bold;")
    win2._sync_code_dev_actions()
    check("8k AI 镜像按钮复制面板按钮态（运行红「⏹️ 停止 AI」+ tooltip + 样式）",
          win2._codedev_btns["ai"].text() == "⏹️ 停止 AI"
          and "#dc3545" in win2._codedev_btns["ai"].styleSheet())

    from types import SimpleNamespace
    skill_source = QPushButton("🛠️ SKILL")
    skill_source.setToolTip("选择本次会话使用的技能")
    skill_source.setStyleSheet("padding: 4px 8px;")
    p1.editor = SimpleNamespace(skills_btn=skill_source)
    win2._sync_code_dev_actions()
    skill_mirror = win2._codedev_btns["skills"]
    check("8k2 SKILL 与开始工作页同名、同提示、同样式",
          skill_mirror.text() == skill_source.text()
          and skill_mirror.toolTip() == skill_source.toolTip()
          and skill_mirror.styleSheet() == skill_source.styleSheet())
    skill_source.setEnabled(False)
    src_btn.setEnabled(False)
    win2._sync_code_dev_actions()
    check("8k3 技能和 AI 按钮禁用状态同步，避免两页可用态不同",
          not skill_mirror.isEnabled() and not win2._codedev_btns["ai"].isEnabled())

    win2._workspaces.pop("k8")
    win2._active_key = None
    win2._sync_code_dev_actions()
    check("8l 项目关闭后动作条回落（置灰 + AI 按钮回闲置绿）",
          all(not b.isEnabled() for b in win2._codedev_btns.values())
          and win2._codedev_btns["ai"].text() == "🤖 AI 协助")

    # 8m 真组件：button_state_changed 随运行态翻转（镜像刷新的信号源）；
    # trigger 与面板按钮同一入口（运行中仍打开输入框，不停止任务）。
    ai_widget = AIAssistant()
    states: list[int] = []
    ai_widget.button_state_changed.connect(lambda: states.append(1))
    ai_widget.add_run("r1")
    check("8m add_run → 短文案、动画图标 + 发 button_state_changed",
          ai_widget.ai_float_btn.text() == "AI 协助"
          and not ai_widget.ai_float_btn.icon().isNull() and len(states) == 1)
    opened = []
    ai_widget._toggle_ai_window = lambda: opened.append(True)
    ai_widget.trigger()
    check("8n trigger（运行中）→ 打开追加输入框，保留当前运行",
          opened == [True] and ai_widget.is_running() and len(states) == 1)
    ai_widget.clear_runs()

    print(f"\n=== code_dev_page: {PASSED} passed, {FAILED} failed ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
