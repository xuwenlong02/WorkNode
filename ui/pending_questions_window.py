"""非阻塞确认卡片的专用窗口（全局单窗口，按项目分组）。

**为什么必须单独一个窗口**：非阻塞卡片的寿命由用户决定（可能几十分钟后才回来看），
而 AI 输出面板是流式追加的——后续消息会把卡片冲走，用户再也找不到它。
（用户原话：「直接在AI输出窗口肯定不行，因为后面的消息会冲掉。只能单独搞一个窗口
专门处理非阻塞卡片。」）

设计要点（勿回退）：

- 内嵌一个 :class:`MarkdownPreview` 复用**同一套**卡片 HTML/CSS/JS/QWebChannel
  （同 ``CardNotificationWindow`` 的做法）——选项按钮、多选、自由文本、截图
  全都由既有渲染器提供，这里不重写一套卡片渲染。
- 数据源是 :mod:`core.ai_module.pending_questions` 的落盘记录，本窗口**不持有业务真相**：
  删/答都是宿主改了盘再回调本窗口，窗口只负责画。
- **新增卡片只追加**（``add_record``）：不走整页重渲，避免把用户的滚动位置打回顶部。
  处理或忽略后就地移出待处理列表；历史卡片保留状态，可按项目和关键词查找。
- 非模态、可复用：宿主 ``show()/raise_()``，关窗只是 ``hide()``。
"""

from __future__ import annotations

from ui.i18n import tr
from typing import Optional
import json

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QLineEdit,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from core.ai_module.pending_questions import read_image_data_url
from ui.widgets.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links

_WINDOW_TITLE = "📋 待确认卡片"
_VIEW_LABELS = ("待回答卡片", "历史卡片", "任务队列（排队 / 处理中）", "已完成", "失败 / 中断")


def _matches_view(record: dict, index: int) -> bool:
    status = record.get('status')
    allowed = {0: {'pending'}, 2: {'answered', 'processing'},
               3: {'completed'}, 4: {'failed', 'interrupted'}}
    return status != 'pending' if index == 1 else status in allowed.get(index, set())


class PendingQuestionsWindow(QWidget):
    _session_scope = None

    def set_session_scope(self, project_dir=None, session_id=None):
        self._session_scope = (project_dir, session_id) if project_dir and session_id else None
        self.setWindowTitle(_WINDOW_TITLE + (f' · 会话 {session_id[:8]}' if self._session_scope else ''))
        self._search.clear()
        self._project_filter.setCurrentIndex(0)
        self._view_filter.setCurrentIndex(0)

    def _scope_records(self, directory, records):
        scope = getattr(self, '_session_scope', None)
        if scope is None:
            return records
        return [r for r in records if directory == scope[0] and r.get('session_id') == scope[1]]
    """非阻塞 AskUserQuestion 卡片的专用窗口。

    信号全部转发自内嵌预览控件（宿主一次性 ``connect_answers`` 后即可收到）。
    """

    pending_ignore_requested = pyqtSignal(str)
    ask_user_answered = pyqtSignal(str, str)        # (question_id, answer_json)
    pending_process_requested = pyqtSignal(str)     # 「▶ 立即处理」
    pending_delete_requested = pyqtSignal(str)      # 「🗑 删除」
    pending_repro_requested = pyqtSignal(str)       # 「🔄 复现」（resume 卡片会话重现场景）
    hide_answered_changed = pyqtSignal(bool)        # 顶栏「隐藏/显示已处理」开关

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(None)  # 顶层窗口，宿主持引用防 GC
        self.setWindowTitle(_WINDOW_TITLE)
        self.setWindowFlags(Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.resize(760, 640)
        self.setMinimumSize(520, 380)

        # 已画出的分组名（避免重复插入项目标题）+ 已画出的卡片 id → 记录
        self._groups: list[str] = []
        self._cards: dict[str, dict] = {}
        # 当前的项目目录（作答后宿主回填状态用；同一窗口可能跨项目，故按 id 查）
        self._card_project: dict[str, str] = {}
        self._records = []

        root = QVBoxLayout(self)
        root.setContentsMargins(8, 8, 8, 8)
        root.setSpacing(6)

        bar = QHBoxLayout()
        self._hint = QLabel(tr("提交后保存人工结论；需要 AI 续办的进入任务队列，其余直接完成。"))
        self._hint.setObjectName("mutedText")
        bar.addWidget(self._hint)
        bar.addStretch(1)
        self._refresh_btn = QPushButton(tr("🔄 刷新"))
        bar.addWidget(self._refresh_btn)
        root.addLayout(bar)

        filters = QHBoxLayout()
        self._view_filter = ChoiceBox()
        self._view_filter.addItems([f'{label}（0）' for label in _VIEW_LABELS])
        self._view_filter.setSizeAdjustPolicy(ChoiceBox.SizeAdjustPolicy.AdjustToContents)
        self._view_filter.setToolTip(tr('数量按当前项目和搜索条件统计；历史包含所有已提交或已忽略卡片。'))
        self._project_filter = ChoiceBox()
        self._project_filter.addItem(tr("全部项目"), "")
        self._search = QLineEdit()
        self._search.setPlaceholderText(tr("搜索卡片内容、回答或项目"))
        filters.addWidget(self._view_filter)
        filters.addWidget(self._project_filter)
        filters.addWidget(self._search, 1)
        root.addLayout(filters)
        self._preview = MarkdownPreview(self)
        bind_preview_links(self._preview)
        self._preview.ask_user_answered.connect(self.ask_user_answered)
        self._preview.pending_process_requested.connect(self.pending_process_requested)
        self._preview.pending_delete_requested.connect(self.pending_delete_requested)
        self._preview.pending_repro_requested.connect(self.pending_repro_requested)
        self._preview.pending_ignore_requested.connect(self.pending_ignore_requested)
        root.addWidget(self._preview, 1)
        self._view_filter.currentIndexChanged.connect(
            lambda index: self._on_hide_answered_toggled(index == 0))
        self._project_filter.currentIndexChanged.connect(self._render_records)
        self._search.textChanged.connect(self._render_records)
        from PyQt6.QtCore import QTimer
        self._queue_timer = QTimer(self)
        self._queue_timer.setInterval(1500)
        self._queue_timer.timeout.connect(self._poll_records)
        self._queue_timer.start()

    # ------------------------------------------------------------------
    # 宿主接线
    # ------------------------------------------------------------------
    def connect_answers(self, ask_slot, process_slot, delete_slot, repro_slot=None) -> None:
        """一次性接上作答 / 立即处理 / 删除 / 复现四个槽（第 4 参带默认值，旧三参调用不炸）。"""
        self.ask_user_answered.connect(ask_slot)
        self.pending_process_requested.connect(process_slot)
        self.pending_delete_requested.connect(delete_slot)
        if repro_slot is not None:
            self.pending_repro_requested.connect(repro_slot)

    def set_refresh_slot(self, slot) -> None:
        """接上顶栏「🔄 刷新」回调（宿主重新从盘上读并回灌 ``set_records``）。"""
        self._refresh_btn.clicked.connect(slot)

    def hide_answered(self) -> bool:
        """当前是否隐藏已处理卡片。"""
        return self._view_filter.currentIndex() == 0

    # ------------------------------------------------------------------
    # 渲染
    # ------------------------------------------------------------------
    @staticmethod
    def _status_note(record: dict) -> str:
        from core.ai_module.pending_execution import status_label
        return '' if record.get('status') == 'pending' else status_label(record)

    def _payload(self, record: dict) -> dict:
        """把落盘记录包成 ``append_ask_user`` 认得的 payload。"""
        payload: dict = {"questions": record.get("questions") or [], 'queue_paused': bool(record.get('queue_paused', False))}
        images = record.get("images") or []
        if images:
            payload["images"] = images
        return payload

    def _resolved_images(self, record: dict, project_dir: str) -> dict:
        """把记录里的图片引用读成 data URL（读不回来的不放进映射 → 卡片降级显示路径）。"""
        refs: list[str] = list(record.get("images") or [])
        for q in record.get("questions") or []:
            if isinstance(q, dict) and isinstance(q.get("images"), list):
                refs.extend(str(x) for x in q["images"])
        resolved: dict[str, str] = {}
        for ref in refs:
            if not isinstance(ref, str) or not ref.strip():
                continue
            data_url = read_image_data_url(project_dir, ref)
            if data_url:
                resolved[ref.strip()] = data_url
        # Step galleries load local originals lazily, not a giant base64 HTML.
        from pathlib import Path
        from core.ai_module.pending_questions import resolve_image_path
        for question in record.get("questions") or []:
            case = question.get("test_case") if isinstance(question, dict) else None
            for step in (case.get("steps") or []) if isinstance(case, dict) else []:
                if not isinstance(step, dict):
                    continue
                ref = str(step.get("image") or "")
                if ref:
                    try:
                        path = Path(resolve_image_path(project_dir, ref))
                        if path.is_file():
                            resolved[ref] = path.resolve().as_uri()
                    except (OSError, ValueError):
                        pass
        return resolved

    def _visible(self, record: dict) -> bool:
        if not _matches_view(record, self._view_filter.currentIndex()):
            return False
        query = self._search.text().strip().casefold()
        return not query or query in json.dumps(record, ensure_ascii=False).casefold()

    def _update_counts(self):
        selected = self._project_filter.currentData()
        query = self._search.text().strip().casefold()
        counts = [0] * len(_VIEW_LABELS)
        for _, directory, records in self._records:
            if selected not in ('', directory):
                continue
            for record in records:
                if not record.get('id') or (query and query not in json.dumps(record, ensure_ascii=False).casefold()):
                    continue
                for index in range(len(counts)):
                    counts[index] += _matches_view(record, index)
        blocked = self._view_filter.blockSignals(True)
        try:
            for index, label in enumerate(_VIEW_LABELS):
                self._view_filter.setItemText(index, f'{label}（{counts[index]}）')
        finally:
            self._view_filter.blockSignals(blocked)

    def _draw_card(self, project_name: str, project_dir: str, record: dict) -> None:
        qid = str(record.get("id") or "")
        if (not qid or not self._visible(record)
                or self._project_filter.currentData() not in ("", project_dir)):
            return
        if project_name not in self._groups:
            self._groups.append(project_name)
            self._preview.append_markdown(f"\n## 📁 {project_name}\n")
        self._cards[qid] = record
        self._card_project[qid] = project_dir
        self._preview.append_ask_user(
            qid,
            self._payload(record),
            pending=True,
            status=self._status_note(record),
            resolved_images=self._resolved_images(record, project_dir),
            # 重渲的已作答卡片要带 answered：块上的 answered 类是 JS 侧
            # onPendingProcess 守卫放行「▶ 立即处理」的前提，缺了它
            # 重开窗口后点 ▶ 会静默无反应
            answered=record.get("status") != "pending",
        )

        if record.get("status") not in ("pending", "answered"):
            self._preview.mark_ask_user_state(qid, self._status_note(record), lock_process=True)

    def _poll_records(self):
        """Update changed cards only; preserve unanswered drafts and expanded panels."""
        if not self.isVisible():
            return
        from core.ai_module.pending_questions import read_pending
        groups = []
        for name, directory, previous in self._records:
            records = self._scope_records(directory, read_pending(directory))
            old = {r['id']: r for r in previous}
            current_ids = {r['id'] for r in records}
            for qid in old.keys() - current_ids:
                self._hide_card(qid)
            for record in records:
                qid = record['id']
                if record == old.get(qid):
                    continue
                if not self._visible(record):
                    self._hide_card(qid)
                elif qid not in self._cards:
                    self._draw_card(name, directory, record)
                else:
                    self._cards[qid] = record
                    if record.get('status') != 'pending':
                        self._preview.mark_ask_user_state(
                            qid, self._status_note(record),
                            lock_process=record.get('status') != 'answered')
            groups.append((name, directory, records))
        self._records = groups
        self._update_counts()

    def _update_projects(self):
        selected = self._project_filter.currentData()
        self._project_filter.blockSignals(True)
        self._project_filter.clear()
        self._project_filter.addItem(tr("全部项目"), "")
        seen = set()
        for name, directory, records in self._records:
            if directory not in seen:
                self._project_filter.addItem(name, directory)
                seen.add(directory)
        self._project_filter.setCurrentIndex(max(0, self._project_filter.findData(selected)))
        self._project_filter.blockSignals(False)

    def set_records(self, groups: list[tuple[str, str, list[dict]]]) -> None:
        """整页重渲。``groups`` = ``[(项目名, 项目目录, [记录...]), ...]``。"""
        self._records = [(name, directory, self._scope_records(directory, records))
                         for name, directory, records in groups]
        self._update_projects()
        self._render_records()

    def _render_records(self, *_args):
        self._update_counts()
        self._groups = []
        self._cards = {}
        self._card_project = {}
        scope = getattr(self, '_session_scope', None)
        hint = (f"仅显示当前会话 {scope[1][:8]} 的卡片；工具栏入口可查看全部卡片。"
                if scope else "下面按项目列出 AI 登记的非阻塞确认项。")
        self._preview.set_markdown(f"\n> {hint}\n")
        for project_name, project_dir, records in self._records:
            for record in records:
                self._draw_card(project_name, project_dir, record)
        if not self._cards:
            self._preview.append_markdown("\n> 🎉 当前没有符合筛选条件的卡片。\n")

    def add_record(self, project_name: str, project_dir: str, record: dict) -> None:
        """追加一张卡片（**不重渲**，不打回滚动位置）。

        卡片到达时窗口可能还没画过任何内容（``_groups`` 为空且预览是空的）
        → 先补一句总起，再走正常的「补分组标题 + 画卡」。
        """
        if not self._scope_records(project_dir, [record]):
            return
        for name, directory, records in self._records:
            if directory == project_dir:
                if any(r.get("id") == record.get("id") for r in records):
                    return
                records.append(record)
                break
        else:
            self._records.append((project_name, project_dir, [record]))
        self._update_projects()
        self._update_counts()
        if not self._groups and not self._cards:
            self._preview.set_markdown("\n> 下面按项目列出 AI 登记的非阻塞确认项。\n")
        if not self._visible(record):
            return
        self._draw_card(project_name, project_dir, record)

    def remove_card(self, question_id: str) -> None:
        """移除一张卡片（就地删 DOM，不重渲）。"""
        for _, _, records in self._records:
            records[:] = [r for r in records if r.get("id") != question_id]
        self._hide_card(question_id)
        self._update_counts()

    def _hide_card(self, question_id):
        self._cards.pop(question_id, None)
        self._card_project.pop(question_id, None)
        self._preview.remove_ask_card(question_id)

    def _mark_status(self, question_id, status, note):
        for _, _, records in self._records:
            for record in records:
                if record.get("id") == question_id:
                    record["status"] = status
        self._update_counts()
        if self.hide_answered():
            self._hide_card(question_id)
        else:
            self._preview.mark_ask_user_state(
                question_id, note, lock_process=status != "answered")

    def mark_answered(self, question_id: str, note: str) -> None:
        self._mark_status(question_id, "answered", note)

    def mark_consumed(self, question_id: str) -> None:
        self._mark_status(question_id, "consumed", "✅ 已提交给 AI")

    def mark_ignored(self, question_id: str) -> None:
        self._mark_status(question_id, "ignored", "已忽略，无需处理")

    def project_dir_of(self, question_id: str) -> str:
        """这张卡片属于哪个项目目录（作答后宿主据此落盘）。"""
        return self._card_project.get(question_id, "")

    def count(self) -> int:
        """当前窗口里画着的卡片数。"""
        return len(self._cards)

    # ------------------------------------------------------------------
    # 顶栏交互
    # ------------------------------------------------------------------
    def _on_hide_answered_toggled(self, checked: bool) -> None:
        self._render_records()
        self.hide_answered_changed.emit(bool(checked))

    def closeEvent(self, event) -> None:  # noqa: N802 (Qt 命名)
        """关窗只隐藏，窗口对象留着复用（与 CardNotificationWindow 一致）。"""
        event.ignore()
        self.hide()
