# -*- coding: utf-8 -*-
"""AI 输出多标签容器 — 每个会话一个标签页。

「开始工作」的 AI 输出页从单一 ``MarkdownPreview`` 升级为本容器
（``QTabWidget``）。非主线会话已改经各任务/卡片的「查看AI分析」独立
窗口查看（``.worknode/source-analysis/``，见 ``docs/任务AI分析窗口.md``），
故打开项目只装载**主线会话**一个标签（``load_sessions``）；其余会话
标签由活 run 按需创建（``ensure_run_view``/``bind_run_session``）。

设计要点（勿回退）：
- **惰性物化**：未看过、未写过的标签只是便宜占位 ``QWidget``（无 WebEngine）；
  首次激活（currentChanged）或任何写入路径（ensure_run_view/append_shared/
  show_view/main_preview）才物化真 ``MarkdownPreview``——N 个历史会话标签
  不会带来 N 份 WebEngine 内存。
- **视图注册表 ``_views``/``_widgets`` 独立于 tab 存在**：用户关标签只摘
  tab（``tabCloseRequested``），视图与文件都保留；活 run 继续写入时
  ``show_view`` 自动把标签加回来（rs.target 永不悬垂）。
- **信号续接**：子 preview 的 ask_user_answered / permission_answered /
  change_answered（代码审阅卡作答）
  在物化时直连容器同名信号（PyQt signal→signal），
  宿主只需连容器一次；子 preview 打 ``_wb_answer_relay`` 标记，
  ``MainWindow._connect_target_answer_signals`` 见标记即跳过（防双重投递）。
- **临时会话标签**：新会话（init 未回 id 前）以 ``run:<run_id>`` 为键建
  「新会话」标签，init 回传 id 后 ``bind_run_session`` 改键改标签（内容不动）。
- **会话命名（流水线运行）**：``_session_titles`` 记 ``sid → 标题``（任务
  标题作为会话标题，见 ``set_session_title``）——有标题的会话标签用标题、
  没有的照旧用 id 前 8 位；打开项目时由宿主把 ``flow_run_store.session_titles``
  的映射喂给 ``load_sessions(titles=...)``，重开后标签名不丢。
"""

from __future__ import annotations

from typing import Any, Callable, Optional

from PyQt6.QtCore import QUrl, pyqtSignal
from ui.widgets.qt import QTabWidget, QWidget

from core.ai_module.ai_output import list_session_outputs, read_session_output
from ui.widgets.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links

_EMPTY_PLACEHOLDER = "*暂无 AI 输出记录*"

# 会话标题的标签截断长度（任务标题过长会把标签栏挤爆；全名在 tooltip）
_SESSION_TITLE_MAX = 20


def _read_text(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except OSError:
        return ""


class _AIOutputPreview(MarkdownPreview):
    def showEvent(self, event) -> None:
        super().showEvent(event)
        self.scroll_to_bottom()


class AIOutputTabs(QTabWidget):
    """AI 输出的会话标签容器（每 workspace 一个，挂进 _ai_output_stack）。"""

    # 子 preview 作答信号的续接出口（宿主连容器即可，无需逐标签连接）
    ask_user_answered = pyqtSignal(str, str)
    session_cards_requested = pyqtSignal(str, str)
    permission_answered = pyqtSignal(str, str)
    # 代码修改审阅卡作答（change_id, answer_json）——与上两者同款中继
    change_answered = pyqtSignal(str, str)
    file_link_requested = pyqtSignal(QUrl)

    def __init__(self, preview_factory: Optional[Callable[[], Any]] = None, parent=None, *, editor_file_links=False):
        super().__init__(parent)
        self._editor_file_links = editor_file_links
        # preview 工厂默认真 MarkdownPreview；验证脚本注入 Fake 工厂绕开 WebEngine
        self._factory: Callable[[], Any] = preview_factory or _AIOutputPreview
        self._project_dir: Optional[str] = None
        # 主线会话的 key（"sid:<sid>"；项目无主线会话时 "_main"）
        self._mainline_key: str = "_main"
        # key -> 当前承载控件（未物化 = 占位 QWidget，已物化 = MarkdownPreview）
        self._widgets: dict[str, QWidget] = {}
        # key -> 已物化的 preview（独立于 tab 是否被用户关闭）
        self._views: dict[str, Any] = {}
        # sid -> 会话标题（流水线运行：任务标题作为会话标题；空 = 未命名，
        # 标签回落 id 前 8 位）。打开项目时由 load_sessions(titles=...) 重建。
        self._session_titles: dict[str, str] = {}
        # run_id -> 该 run 当前落位的 key（"sid:<sid>" 或临时 "run:<run_id>"）
        self._run_keys: dict[str, str] = {}
        # 未物化标签的待装载全文（物化时 set_markdown 用掉即清）
        self._lazy_content: dict[str, str] = {}
        # 装载/清空期间抑制 currentChanged 的物化（由装载逻辑显式物化激活页）
        self._loading = False

        self.setTabsClosable(True)
        self.setMovable(True)
        self.currentChanged.connect(self._on_current_changed)
        self.tabCloseRequested.connect(self._on_tab_close_requested)

    @property
    def local_file_link_handler(self):
        return self.file_link_requested.emit if self._editor_file_links else None

    # ------------------------------------------------------------------
    # 标签键与命名
    # ------------------------------------------------------------------
    @staticmethod
    def _sid_key(sid: str) -> str:
        return f"sid:{sid}"

    def _label_for(self, key: str, label_hint: str = "") -> str:
        if key == "_legacy":
            return "历史输出"
        if key == "_main":
            return "通用"
        if key.startswith("sid:"):
            sid = key[4:]
            prefix = "主线·" if key == self._mainline_key else ""
            title = (self._session_titles.get(sid) or "").strip()
            if title:
                if len(title) > _SESSION_TITLE_MAX:
                    return f"{prefix}{title[:_SESSION_TITLE_MAX]}…"
                return f"{prefix}{title}"
            return f"{prefix}{sid[:8]}"
        # run:<run_id> 临时标签：用 run 表头前 12 字区分并发的新会话
        return (label_hint or "").strip()[:12] or "新会话"

    def _tooltip_for(self, key: str, label_hint: str = "") -> str:
        if key == "_legacy":
            return "旧版 ai_out.md 迁移的历史输出（只读展示，不再追加）"
        if key == "_main":
            return "无会话归属的通用输出（横幅 / 未建立会话的记录）"
        if key.startswith("sid:"):
            sid = key[4:]
            tip = f"会话 {sid}" + ("（主线）" if key == self._mainline_key else "")
            title = (self._session_titles.get(sid) or "").strip()
            if title:
                tip += f" · {title}"
            return tip
        run_id = key[4:]
        tip = f"新会话（run {run_id}）"
        if label_hint:
            tip += f" · {label_hint}"
        return tip

    def _key_of_widget(self, w: QWidget) -> Optional[str]:
        for key, widget in self._widgets.items():
            if widget is w:
                return key
        return None

    def _tab_index(self, key: str) -> int:
        w = self._widgets.get(key)
        return self.indexOf(w) if w is not None else -1

    # ------------------------------------------------------------------
    # 标签生命周期
    # ------------------------------------------------------------------
    def _add_tab(self, key: str, label_hint: str = "") -> None:
        """建一个惰性占位标签（内容延迟到物化时装载）。"""
        placeholder = QWidget()
        self._widgets[key] = placeholder
        idx = self.addTab(placeholder, self._label_for(key, label_hint))
        self.setTabToolTip(idx, self._tooltip_for(key, label_hint))

    def _materialize(self, key: str, label_hint: str = "") -> Any:
        """把占位标签换成真 preview（幂等）；写入路径必须先物化再写。"""
        preview = self._views.get(key)
        if preview is not None:
            return preview
        preview = self._factory()
        bind_preview_links(preview, self)
        # 标记「作答信号已由容器续接」：宿主的 _connect_target_answer_signals
        # 见此标记直接返回，避免同一次作答被投递两次
        preview._wb_answer_relay = True
        for name in ("ask_user_answered", "permission_answered", "change_answered", "session_cards_requested"):
            sig = getattr(preview, name, None)
            if sig is not None:
                sig.connect(getattr(self, name))
        if self._project_dir:
            try:
                preview.set_project_path(self._project_dir)
            except Exception:
                pass
        content = self._lazy_content.pop(key, "")
        preview.set_markdown(content if content else _EMPTY_PLACEHOLDER)
        self._views[key] = preview

        idx = self._tab_index(key)
        if idx >= 0:
            label = self.tabText(idx)
            tip = self.tabToolTip(idx)
            was_current = self.currentIndex() == idx
            # 抑制换装期间的 currentChanged：摘当前占位标签会让 Qt 把当前
            # 标签挪到邻居上，未抑制时会把邻居页也提前物化（破坏惰性保证）
            self._loading = True
            try:
                self.removeTab(idx)
                self.insertTab(idx, preview, label)
                if tip:
                    self.setTabToolTip(idx, tip)
            finally:
                self._loading = False
            if was_current:
                self.setCurrentWidget(preview)
        else:
            self.addTab(preview, self._label_for(key, label_hint))
        self._widgets[key] = preview
        return preview

    def _on_current_changed(self, idx: int) -> None:
        if self._loading or idx < 0:
            return
        key = self._key_of_widget(self.widget(idx))
        if key is not None:
            self._materialize(key)

    def _on_tab_close_requested(self, idx: int) -> None:
        # 只摘视图（文件与 _views 注册表保留）；活 run 继续写入时 show_view 回流
        self.removeTab(idx)

    def _ensure_visible(self, key: str) -> None:
        """key 的标签不存在（被关）则加回，并切换过去。"""
        w = self._widgets.get(key)
        if w is None:
            return
        if self.indexOf(w) < 0:
            self.addTab(w, self._tab_label_or_default(key))
        self.setCurrentWidget(w)

    def _tab_label_or_default(self, key: str) -> str:
        idx = self._tab_index(key)
        return self.tabText(idx) if idx >= 0 else self._label_for(key)

    # ------------------------------------------------------------------
    # 装载（打开项目时）
    # ------------------------------------------------------------------
    def load_sessions(
        self,
        project_dir: Optional[str],
        mainline_sid: str = "",
        titles: Optional[dict[str, str]] = None,
    ) -> None:
        """清空并**只装载主线会话**一个标签。

        非主线会话不再装成标签（经各任务/卡片的「查看AI分析」独立窗口
        查看，见 ``docs/任务AI分析窗口.md``）。无主线会话（或主线文件
        缺失）时按 ``_main``（通用）→ ``_legacy``（历史输出）→ 空「通用」
        占位回落，恒为一个标签。``titles`` = 会话标题映射（流水线运行的
        ``flow_run_store.session_titles``）仍整表登记——标签按需创建
        （``ensure_run_view``）时标题即生效，重开项目不丢。
        """
        self._loading = True
        try:
            self._clear_all()
            self._project_dir = project_dir or None
            self._mainline_key = self._sid_key(mainline_sid) if mainline_sid else "_main"
            self._session_titles = {
                str(k): str(v).strip()
                for k, v in (titles or {}).items()
                if str(v or "").strip()
            }

            entries = list_session_outputs(project_dir) if project_dir else []
            by_key = {}
            for entry in entries:
                if entry.kind == "legacy":
                    by_key["_legacy"] = entry
                elif entry.kind == "main":
                    by_key["_main"] = entry
                else:
                    by_key[self._sid_key(entry.key)] = entry
            # 唯一标签：主线会话 → 通用 → 历史输出 → 空「通用」占位
            activate = next(
                (k for k in (self._mainline_key, "_main", "_legacy") if k in by_key),
                "_main",
            )
            self._add_tab(activate)
            entry = by_key.get(activate)
            self._lazy_content[activate] = _read_text(entry.path) if entry is not None else ""
        finally:
            self._loading = False
        self._materialize(activate)
        w = self._widgets.get(activate)
        if w is not None:
            self.setCurrentWidget(w)

    def set_mainline(self, sid: str) -> None:
        """标记主线会话（tab 加「主线·」前缀；横幅/回退路由跟随）。"""
        new_key = self._sid_key(sid) if sid else "_main"
        if new_key == self._mainline_key:
            return
        old_key = self._mainline_key
        self._mainline_key = new_key
        for key in (old_key, new_key):
            idx = self._tab_index(key)
            if idx >= 0:
                self.setTabText(idx, self._label_for(key))

    def set_session_title(self, sid: str, title: str) -> None:
        """登记会话标题（sid → 标题），有标签的就地改名。

        流水线运行的「任务标题作为会话标题」落点：首节点 init 回绑时与
        begin_run 预注册时各调一次（幂等）；空标题 = 清除登记，标签回落
        id 前 8 位。标签按 ``_SESSION_TITLE_MAX`` 截断，tooltip 存全名。
        """
        if not sid:
            return
        title = (title or "").strip()
        if title:
            self._session_titles[sid] = title
        else:
            self._session_titles.pop(sid, None)
        key = self._sid_key(sid)
        idx = self._tab_index(key)
        if idx >= 0:
            self.setTabText(idx, self._label_for(key))
            self.setTabToolTip(idx, self._tooltip_for(key))

    # ------------------------------------------------------------------
    # run 视图路由
    # ------------------------------------------------------------------
    def ensure_run_view(self, run_id: str, session_id: str = "", label_hint: str = "") -> Any:
        """取/建一条 run 的输出视图。

        session_id 非空 → 该会话的标签（已有则复用；无文件也建空标签）；
        为空 → 「新会话」临时标签（键 ``run:<run_id>``，init 回传 id 后
        ``bind_run_session`` 改键）。建完即物化并切换过去（用户点运行就该
        看到它；普通流式输出中途绝不抢切换）。
        """
        if session_id:
            key = self._sid_key(session_id)
        else:
            key = f"run:{run_id}"
        self._run_keys[run_id] = key
        if self._tab_index(key) < 0:
            self._add_tab(key, label_hint)
            if session_id and self._project_dir:
                self._lazy_content[key] = read_session_output(self._project_dir, session_id)
        preview = self._materialize(key, label_hint)
        self._ensure_visible(key)
        return preview

    def bind_run_session(self, run_id: str, session_id: str, label_hint: str = "") -> Any:
        """init 回传会话 id 后，把该 run 的临时标签绑定到会话键。

        - 会话键尚无标签（常规）：临时标签**原地改键改名**，内容不动；
        - 会话键已有标签（防御分支，如 resume 降级换 id 重绑）：把临时
          preview 已渲染的 md 条目按序重放进既有标签，再关掉临时标签。
        """
        sid_key = self._sid_key(session_id)
        old_key = self._run_keys.get(run_id, "")
        self._run_keys[run_id] = sid_key

        if self._tab_index(sid_key) >= 0 and old_key and old_key != sid_key:
            existing = self._materialize(sid_key)
            old_preview = self._views.get(old_key)
            if old_preview is not None and old_preview is not existing:
                for kind, text in getattr(old_preview, "_append_log", []):
                    if kind == "md" and text:
                        existing.append_markdown(text)
                old_idx = self._tab_index(old_key)
                if old_idx >= 0:
                    self.removeTab(old_idx)
            self._ensure_visible(sid_key)
            return existing

        if old_key and old_key.startswith("run:") and old_key != sid_key:
            # 原地改键：注册表搬移 + 改标签文字
            widget = self._widgets.pop(old_key, None)
            preview = self._views.pop(old_key, None)
            content = self._lazy_content.pop(old_key, None)
            if widget is not None:
                self._widgets[sid_key] = widget
            if preview is not None:
                self._views[sid_key] = preview
            if content is not None:
                self._lazy_content.setdefault(sid_key, content)
            idx = self._tab_index(sid_key)
            if idx >= 0:
                self.setTabText(idx, self._label_for(sid_key))
                self.setTabToolTip(idx, self._tooltip_for(sid_key))
        preview = self._materialize(sid_key, label_hint)
        self._ensure_visible(sid_key)
        return preview

    # ------------------------------------------------------------------
    # 查询与外部兼容入口
    # ------------------------------------------------------------------
    def owns(self, target: Any) -> bool:
        """target 是否本容器的子 preview（持久化/提 Dock 闸门用）。"""
        return any(view is target for view in self._views.values())

    def session_view(self, sid: str) -> Any:
        """某会话的 preview（不存在该会话标签时 None；命中即物化）。"""
        key = self._sid_key(sid)
        if key in self._widgets:
            return self._materialize(key)
        return None

    def loaded_session_view(self, sid: str) -> Any:
        """Read an already visible journal without creating a hidden WebEngine."""
        return self._views.get(sid if sid in ('_main', '_legacy') else self._sid_key(sid))

    def main_preview(self) -> Any:
        """主线会话的 preview；无主线回退「通用」/第一个标签（必要时新建）。"""
        for key in (self._mainline_key, "_main"):
            if key in self._widgets:
                return self._materialize(key)
        if self._widgets:
            return self._materialize(next(iter(self._widgets)))
        self._add_tab("_main")
        return self._materialize("_main")

    def append_shared(self, text: str) -> None:
        """无 run 上下文的横幅（提示词预览/流水线起跑提示等）→ 主线标签。"""
        preview = self.main_preview()
        append = getattr(preview, "append_markdown", None)
        if append is not None:
            append(text)

    def show_view(self, target: Any = None) -> None:
        """切到 target 所在标签（标签被关则加回——活 run 写入回流）。"""
        if target is None:
            return
        key = self._key_of_widget(target)
        if key is not None:
            self._ensure_visible(key)

    # 旧外部入口转发（AIAssistant.tool_*_signal 目前无 emit 方，保形不炸）
    def append_tool_placeholder(self, tool_id: str, summary: str) -> None:
        fn = getattr(self.main_preview(), "append_tool_placeholder", None)
        if fn is not None:
            fn(tool_id, summary)

    def append_tool_result(self, tool_id: str, content: str, summary: str = "",
                           is_error: bool = False, expanded: bool = True) -> None:
        fn = getattr(self.main_preview(), "append_tool_result", None)
        if fn is not None:
            fn(tool_id, content, summary, is_error, expanded)

    # ------------------------------------------------------------------
    # 清理
    # ------------------------------------------------------------------
    def clear(self) -> None:
        """清空全部标签与子 preview（关 workspace 时调用；形状对齐旧预览）。"""
        self._loading = True
        try:
            self._clear_all()
        finally:
            self._loading = False

    def _cleanup_temp_html(self) -> None:
        """逐个子 preview 清理大文档临时文件（外部既有调用形状）。"""
        for preview in self._views.values():
            fn = getattr(preview, "_cleanup_temp_html", None)
            if fn is not None:
                fn()

    def _clear_all(self) -> None:
        widgets = set(self._widgets.values()) | {
            self.widget(index) for index in range(self.count())
        }
        for preview in self._views.values():
            reset = getattr(preview, "clear", None)
            if reset is not None:
                reset()
            cleanup = getattr(preview, "_cleanup_temp_html", None)
            if cleanup is not None:
                cleanup()
        while self.count():
            self.removeTab(0)
        for widget in widgets:
            widget.deleteLater()
        self._widgets.clear()
        self._views.clear()
        self._run_keys.clear()
        self._lazy_content.clear()
        self._session_titles.clear()
        self._project_dir = None
        self._mainline_key = "_main"
