"""步骤编辑器组件 — 编辑/预览双模式，保存/加载 schedule.md 片段"""

from ui.i18n import bind, tr
import os
import re
from collections.abc import Callable

from ui.widgets.qt import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QComboBox,
    QTextEdit, QLabel, QTabWidget, QDialog, QListWidget,
    QListWidgetItem, QLineEdit, QMessageBox, QMenu, QFrame,
    QGridLayout, QScrollArea, QApplication, QAbstractItemView,
)
from PyQt6.QtCore import Qt, pyqtSignal, QSize, QEvent
from PyQt6.QtGui import QTextCursor, QFont, QKeySequence, QShortcut

from models.data_models import WorkStep, WorkStatus
from core.project.schedule_parser import (
    parse_schedule, normalize_title, find_step_by_title,
)
from config.settings import load_settings
from core.md_plugins.flowchart_ai import (
    build_flow_state_fence,
    default_flow_state_entries,
    find_flow_state,
    find_flow_state_status,
    find_flowchart_by_name,
    insert_flow_state_fence,
    update_flow_state_in_text,
    update_flow_state_entries,
    reset_flow_progress,
)
from core.md_plugins.fences import FenceState as _FenceState
from core.md_plugins.lesson import lesson_description, list_lessons
from ui.widgets.described_item_delegate import DescribedItemDelegate, configure_described_list
from core.md_plugins.task_list import (
    fence_mark_len,
    parse_task_sections,
    toggle_task_status_in_text,
    widen_tasklist_carrier_at,
)

# 状态映射
_STATUS_TO_LABEL = {
    WorkStatus.NOT_STARTED: "未开始",
    WorkStatus.IN_PROGRESS: "正在进行",
    WorkStatus.COMPLETED: "已完成",
    WorkStatus.BLOCKED: "阻塞",
}
_LABEL_TO_STATUS = {v: k for k, v in _STATUS_TO_LABEL.items()}

_HEADING_RE = re.compile(r"^(#{1,3})\s+(.+)")


def _strip_status_suffix(title: str) -> str:
    """剥掉标题末尾的 [状态] 标记（未开始/正在进行/已完成/阻塞）。"""
    return re.sub(r"\s*\[(未开始|正在进行|已完成|阻塞)\]\s*$", "", title)


def _iter_step_headings(lines: list[str]):
    """按行迭代 ``(行号, _HEADING_RE 匹配)``，**跳过代码围栏内部的行**。

    围栏是**成对解析**的（勿回退）：开/闭围栏之间的任何内容都按围栏内部
    语法处理——```` ```gitbash ```` 里的 `# 其他` 是 shell 注释，不是一级
    标题步骤，绝不能在围栏中间把步骤/围栏切断。判界与 ``task_list._FenceState``
    同一条规则（等长同种反引号才关闭，嵌套围栏不误判）。
    """
    fence = _FenceState()
    for i, line in enumerate(lines):
        if fence.update(line) or fence.in_fence:
            continue
        m = _HEADING_RE.match(line.strip())
        if m:
            yield i, m


def _scan_heading_range(
    lines: list[str], title: str, level_hint: int = 0
) -> tuple[int, int]:
    """按标题定位该步骤的起止行号（围栏感知），供定位/切片/写回共用。

    与标题比较前先剥末尾 ``[状态]`` 再 ``normalize_title``；``level_hint > 0``
    时结束边界按该级别收（``_find_heading_range`` 用步骤自身级别），否则用
    命中标题行的级别。返回 ``(start, end)``：找不到 ``start == -1``；
    ``end == -1`` 表示到文件末尾（EOF 语义由调用方各自处理）。
    """
    normalized = normalize_title((title or "").strip())
    if not normalized:
        return -1, -1
    headings = list(_iter_step_headings(lines))
    for i, m in headings:
        title_part = _strip_status_suffix(m.group(2)).strip()
        if normalize_title(title_part) != normalized:
            continue
        level = level_hint if level_hint > 0 else len(m.group(1))
        end = -1
        for j, m2 in headings:
            if j > i and 1 <= len(m2.group(1)) <= level:
                end = j
                break
        return i, end
    return -1, -1


class ScheduleEditor(QWidget):
    """步骤详情编辑器：单页渲染视图（源码/渲染经 toggle_view 切换）、
    Ctrl+S 保存、状态切换、SKILL/LESSON 插入"""

    saved = pyqtSignal()  # 保存后触发，通知外部同步树
    log_message = pyqtSignal(str)
    context_editor_requested = pyqtSignal()  # 请求打开上下文清单编辑对话框
    skills_picker_requested = pyqtSignal()  # 本次会话的临时技能选择
    # 请求执行整条流水线（流水线名, 归属任务标题）：预览里点了「▶ 执行流程」，
    # 由面板的串行执行器逐节点跑（见 ui/pipeline_runner.py）。任务标题是**调用处**
    # 的第二维度——同名流水线被多个任务引用时靠它定位哪一份状态清单。
    flow_run_requested = pyqtSignal(str, str)
    flow_restart_requested = pyqtSignal(str, str)
    flow_inspect_requested = pyqtSignal(str, str)
    loop_action_requested = pyqtSignal(str, str)
    # 本地执行任务「▶ 本地执行」(任务标题)：宿主直接跑任务正文里的命令围栏、
    # 不经 AI（执行编排在面板层，编辑器只转发）
    task_run_requested = pyqtSignal(str)
    # (任务标题, 追问内容)：💬 追问保存——正文引用块写入文档（不发 AI run）
    task_followup_save_requested = pyqtSignal(str, str)
    # 视图模式变化（True = 源码 / False = 渲染）。源码/渲染已合并为单页（默认
    # 渲染），切换由宿主的「源码/渲染切换」按钮驱动（放「会话管理」左侧），
    # 编辑器内部切页（如插入插件模板前切到源码页）也经它同步按钮文案。
    view_mode_changed = pyqtSignal(bool)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_step: WorkStep | None = None
        self._schedule_path: str = ""
        # 光标是否「活」：用户在编辑区点过/打过字才算。右键菜单插插件时用它判断
        # 插到光标处还是任务末尾——**不能用 hasFocus()**：右键后焦点在任务树上，
        # 恒为 False，会让每次插入都跑到文末。
        self._caret_active = False
        # 程序化 setPlainText（加载步骤）期间不认光标移动，避免把加载当成用户操作
        self._loading_text = False
        # 渲染页 textarea 的最后一版草稿。只暂存在内存；失焦、切换步骤或保存时
        # 合并进源码。WebEngine 的 blur 即使晚到，草稿也不会随页面销毁而消失。
        self._pending_preview_edit: dict | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        # 编辑/预览标签页
        self.detail_tabs = QTabWidget()

        # 编辑页
        edit_widget = QWidget()
        edit_layout = QVBoxLayout(edit_widget)
        edit_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_edit = QTextEdit()
        self.detail_edit.setStyleSheet(
            "font-family: Consolas, monospace; font-size: 13px;"
        )
        edit_layout.addWidget(self.detail_edit)
        self.detail_tabs.addTab(edit_widget, tr("📝 源码"))

        # 预览页
        from ui.widgets.markdown_preview import MarkdownPreview
        preview_widget = QWidget()
        preview_layout = QVBoxLayout(preview_widget)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_preview = MarkdownPreview()
        from ui.document_links import bind_preview_links
        bind_preview_links(self.detail_preview)
        preview_layout.addWidget(self.detail_preview)
        self.detail_tabs.addTab(preview_widget, tr("👁 渲染"))

        # 源码/渲染合并为单页（用户只看渲染）：标签栏隐藏，切换由宿主放在
        # 「会话管理」左侧的「源码/渲染切换」按钮驱动（toggle_view）。
        # QTabWidget 保留（currentChanged/textChanged 的刷新逻辑不动），索引
        # 语义也不变：0 = 源码、1 = 渲染，默认落在渲染页。
        self.detail_tabs.tabBar().setVisible(False)
        self.detail_tabs.setCurrentIndex(1)
        self.detail_tabs.currentChanged.connect(self._on_detail_tab_changed)
        self.detail_edit.textChanged.connect(
            lambda: self._refresh_preview()
            if self.detail_tabs.currentIndex() == 1
            else None
        )
        self.detail_edit.installEventFilter(self)
        # 用户动过光标 → 之后插插件按「光标处」走（见 _caret_active）
        self.detail_edit.cursorPositionChanged.connect(self._on_cursor_moved)

        # 连接预览区的保存信号
        self.detail_preview.save_requested.connect(self.save)
        # 连接预览区任务列表勾选切换 → 写回 schedule.md
        self.detail_preview.task_toggle_requested.connect(self._on_task_toggle)
        self.detail_preview.flow_toggle_requested.connect(self._on_flow_toggle)
        # 「▶ 执行流程」→ 转发给面板（执行器需要客户/会话等面板级资源，编辑器不管）
        self.detail_preview.flow_run_requested.connect(self.flow_run_requested)
        self.detail_preview.flow_restart_requested.connect(self.flow_restart_requested)
        if inspect_signal := getattr(self.detail_preview, 'flow_inspect_requested', None):
            inspect_signal.connect(self.flow_inspect_requested)
        self.detail_preview.loop_action_requested.connect(self.loop_action_requested)
        # 本地执行任务「▶ 本地执行」→ 同样转发给面板（执行编排在面板层）
        self.detail_preview.task_run_requested.connect(self.task_run_requested)
        self.detail_preview.task_followup_save_requested.connect(self.task_followup_save_requested)
        # Typora 式就地编辑：预览页双击渲染块直接改源码（见 _on_preview_edit_committed）
        self.detail_preview.enable_inline_edit()
        self.detail_preview.edit_block_drafted.connect(self._on_preview_edit_drafted)
        self.detail_preview.edit_block_cancelled.connect(self._on_preview_edit_cancelled)
        self.detail_preview.edit_block_committed.connect(self._on_preview_edit_committed)
        # 原生设置窗口需要同步确认结果；Qt 信号不会把槽的保存失败返回给窗口。
        self.detail_preview._edit_commit_handler = self._on_preview_edit_committed
        # ctx.document 供给者 = 整份文档的**当前态**（document_text：盘上全文 + 当前
        # 步骤区间换成编辑区内容）。步骤式编辑只装当前步骤，而 flow_status 调用处的
        # **定义回查**要跨步骤找 flowchart_ai 围栏（定义集中在「项目任务计划」、引用
        # 散在各步骤是常见写法）——不注入则预览出降级块（真机 second 项目报过
        # 「⚠️ 没找到名为 X 的流水线定义」）。渲染范围不变：仍只渲染当前步骤文本。
        self.detail_preview.set_document_provider(self.definition_document)

        layout.addWidget(self.detail_tabs, 1)

        # Ctrl+S 保存（焦点在编辑器区域内即触发——源码编辑、按钮栏、渲染页；
        # 渲染页里 MarkdownPreview 另有 eventFilter 拦 Ctrl+S → save_requested，
        # 两条路径都落到同一个 save()，幂等无害）
        self._save_shortcut = QShortcut(QKeySequence.StandardKey.Save, self)
        self._save_shortcut.setContext(Qt.ShortcutContext.WidgetWithChildrenShortcut)
        self._save_shortcut.activated.connect(self.save)

        # 按钮栏（紧凑图标按钮 + 弹出菜单）
        btn_layout = QHBoxLayout()
        self._button_layout = btn_layout
        btn_layout.setSpacing(4)

        # 状态按钮（带颜色指示）
        self.status_btn = bind(QPushButton(), "🚦 状态")
        bind(self.status_btn, "切换步骤状态", 'toolTip')
        self.status_btn.setStyleSheet("padding: 4px 8px;")
        self.status_btn.clicked.connect(self._show_status_menu)
        btn_layout.addWidget(self.status_btn)

        # SKILL 按钮
        skills_btn = QPushButton("🛠️ SKILL")
        self.skills_btn = skills_btn
        bind(skills_btn, "选择本次会话使用的技能", 'toolTip')
        skills_btn.setStyleSheet("padding: 4px 8px;")
        skills_btn.clicked.connect(self._show_skills_menu)
        btn_layout.addWidget(skills_btn)

        # LESSON 按钮
        lesson_btn = QPushButton("📚 LESSON")
        bind(lesson_btn, "添加经验", 'toolTip')
        lesson_btn.setStyleSheet("padding: 4px 8px;")
        lesson_btn.clicked.connect(self._show_lessons_menu)
        btn_layout.addWidget(lesson_btn)

        # 上下文镜按钮（打开可编辑的上下文清单对话框，纯本地，不调 AI）
        ctx_btn = bind(QPushButton(), "🧭 上下文")
        self.context_btn = ctx_btn
        bind(ctx_btn, "查看/编辑上下文清单（项目规格·技能·教训·继承结论·范围文件）；临时或永久生效，不消耗 token", 'toolTip')
        ctx_btn.setStyleSheet("padding: 4px 8px;")
        ctx_btn.clicked.connect(self.context_editor_requested.emit)
        btn_layout.addWidget(ctx_btn)

        btn_layout.addStretch()

        save_btn = bind(QPushButton(), "💾 保存")
        save_btn.setStyleSheet(
            "background-color: #3498db; color: white; padding: 4px 12px; font-size: 13px;"
        )
        save_btn.clicked.connect(self.save)
        btn_layout.addWidget(save_btn)

        layout.addLayout(btn_layout)

    # ---- 公共接口 ----

    def add_ai_button(self, ai_widget: QWidget) -> None:
        """将 AI 协助按钮插入到保存按钮左侧"""
        btn_layout = self._button_layout
        if btn_layout:
            # 在倒数第二个位置插入（save_btn 是最后一个，stretch 是倒数第二个）
            count = btn_layout.count()
            btn_layout.insertWidget(count - 1, ai_widget)

    # ---- 源码/渲染视图（单页 + 切换按钮，勿回退成双 Tab 标签页）----

    def is_source_view(self) -> bool:
        """当前是否源码视图（False = 渲染视图，默认）。"""
        return self.detail_tabs.currentIndex() == 0

    def toggle_view(self) -> bool:
        """源码/渲染视图互换，返回切换后是否源码视图。

        由宿主的「源码/渲染切换」按钮调用；插入插件模板等编辑器内部切页
        （setCurrentIndex）也会经 ``view_mode_changed`` 通知宿主同步按钮文案。
        """
        self.detail_tabs.setCurrentIndex(
            1 if self.detail_tabs.currentIndex() == 0 else 0)
        return self.is_source_view()

    def _on_detail_tab_changed(self, idx: int) -> None:
        """页切换：切到渲染页时刷新预览（源码改动落进渲染），并广播视图模式。"""
        if idx == 1:
            self._refresh_preview()
        self.view_mode_changed.emit(idx == 0)

    def set_step(self, step: WorkStep, schedule_path: str) -> None:
        """加载步骤并显示其内容"""
        if not self.save_if_modified():
            return
        self._current_step = step
        self._schedule_path = schedule_path
        from ui.document_links import set_preview_document
        set_preview_document(self.detail_preview, schedule_path)
        self.detail_preview.set_execution_scope(repr(
            (step.level, step.source_path if step.source_path is not None else step.title)))

        # 加载期间光标被程序重置：不认作「用户动过光标」，切完步骤从文末追加
        self._loading_text = True
        self._caret_active = False
        try:
            self.detail_edit.setPlainText("")
            self.detail_preview.clear()

            if step.level == 0:
                # 根节点：加载整个文件
                if os.path.exists(schedule_path):
                    with open(schedule_path, "r", encoding="utf-8") as f:
                        self.detail_edit.setPlainText(f.read())
            else:
                text = self._extract_text_from_file(step)
                self.detail_edit.setPlainText(text)
        finally:
            self._loading_text = False
        self._saved_editor_text = self.detail_edit.toPlainText()
        self._refresh_preview()

    def eventFilter(self, obj, event):
        if (obj is self.detail_edit and event.type() == QEvent.Type.FocusOut
                and not self._loading_text):
            self.save_if_modified()
        return super().eventFilter(obj, event)

    def save_if_modified(self) -> bool:
        """Commit source edits before losing focus, reloading a step or running AI."""
        if not self._current_step or not self._schedule_path:
            return True
        if not self._materialize_pending_preview_edit():
            return False
        baseline = getattr(self, '_saved_editor_text', None)
        if self.detail_edit.toPlainText() == baseline:
            self._pending_preview_edit = None
            return True  # 不用未修改的编辑器覆盖磁盘上的外部修改
        try:
            saved = self.save()
        except OSError as exc:
            self.log_message.emit(f"保存失败，编辑内容已保留：{exc}\n")
            return False
        if not saved:
            self.log_message.emit("保存未完成，编辑内容已保留，未切换步骤或执行 AI。\n")
        return bool(saved)

    def save(self) -> bool:
        """保存编辑框内容到 schedule.md，返回新的 root_step 通过 saved 信号。

        注意：状态写在标题末尾 [未开始]，编辑器内容和文件内容一致。
        """
        if not self._current_step or not self._schedule_path:
            return False
        if not self._materialize_pending_preview_edit():
            return False
        raw = self.detail_edit.toPlainText()
        if not raw.strip():
            return False

        # 根节点（level=0）：直接替换整个文件内容
        if self._current_step.level == 0:
            # 规范化内容：确保文件以换行符结尾
            content = raw.rstrip('\n') + '\n'
            with open(self._schedule_path, "w", encoding="utf-8") as f:
                f.write(content)
            new_root = parse_schedule(self._schedule_path)
            if new_root:
                self._current_step = new_root
            self.log_message.emit("整个文件已保存\n")
            self._saved_editor_text = raw
            self._pending_preview_edit = None
            self.saved.emit()
            return True

        # 非根节点：定位并替换文件中对应步骤的范围
        # 读取文件
        try:
            with open(self._schedule_path, "r", encoding="utf-8") as f:
                file_lines = f.readlines()
        except Exception:
            file_lines = []

        # 定位当前步骤范围（先用旧标题查找；若失败则用编辑内容中的新标题重试）
        start_idx, end_idx = self._find_heading_range(
            file_lines, self._current_step
        )
        if start_idx == -1:
            # 用户可能修改了标题：从编辑内容提取新标题后再试
            new_title = self._extract_heading_from_raw(raw)
            if new_title:
                temp_step = WorkStep(
                    title=new_title,
                    level=self._current_step.level,
                    source_path=self._current_step.source_path,
                )
                start_idx, end_idx = self._find_heading_range(
                    file_lines, temp_step
                )

        # 构建新内容：标题末尾追加 [状态]
        new_lines = file_lines.copy()
        if start_idx >= 0:
            if end_idx == -1:
                end_idx = len(file_lines)
            # 按行拆分替换，避免多行内容被压成一行
            new_content_lines = raw.splitlines(keepends=True)
            if not raw.endswith("\n"):
                new_content_lines[-1] += "\n"
            # 标题行末尾追加 [状态]
            status_text = _STATUS_TO_LABEL.get(self._current_step.status, "未开始")
            # 找到标题行（第一行），在末尾追加 [状态]
            if new_content_lines:
                first_line = new_content_lines[0].rstrip('\n')
                # 如果标题末尾已有 [状态]，先移除（使用非捕获组 (?:...)）
                first_line = re.sub(r'\s*\[(?:未开始|正在进行|已完成|阻塞)\]\s*$', '', first_line)
                new_content_lines[0] = f"{first_line} [{status_text}]\n"
            new_lines[start_idx:end_idx] = new_content_lines
        else:
            # 找不到标题行 → 报错，不追加（避免文件内容重复）
            self.log_message.emit(
                f"错误: 在文件中未找到步骤 '{self._current_step.title}'，保存失败\n"
            )
            return False

        # 写回文件
        with open(self._schedule_path, "w", encoding="utf-8") as f:
            f.writelines(new_lines)

        # 重新解析，通过 saved 信号传递新 root（避免外部再读文件）
        new_root = parse_schedule(self._schedule_path)
        if new_root:
            # 从编辑内容中提取可能已修改的标题
            new_title = self._extract_heading_from_raw(raw)
            search_title = new_title if new_title else self._current_step.title
            found = None
            if self._current_step.source_path is not None:
                found = new_root
                try:
                    for index in self._current_step.source_path:
                        found = found.children[index]
                    if found.title != normalize_title(search_title):
                        found = None
                except IndexError:
                    found = None
            else:
                found = find_step_by_title(new_root, search_title)
            if found and found.level == self._current_step.level:
                self._current_step = found

        self.log_message.emit(f"步骤 '{self._current_step.title}' 已保存\n")
        self._saved_editor_text = raw
        self._pending_preview_edit = None
        self.saved.emit()
        return True

    @property
    def current_step(self) -> WorkStep | None:
        return self._current_step

    @property
    def editor_text(self) -> str:
        return self.detail_edit.toPlainText()

    def definition_document(self) -> str:
        from core.project.predefined_tasks import project_definition_document, project_dir_for_schedule
        return project_definition_document(self.document_text(), project_dir_for_schedule(self._schedule_path))

    def document_text(self) -> str:
        """整份 schedule.md 的**当前态**（跨步骤读用，勿替代 editor_text）。

        步骤式编辑只把当前步骤装进编辑区，而流水线的**定义**与**引用**可能分属
        不同步骤（定义集中在「项目任务计划」、引用散在各步骤）——按名定位定义
        这类跨步骤查找需要整份文档。取法：盘上全文 + 当前步骤区间用编辑区内容
        替换（未保存改动可见）；根步骤（level 0）编辑区本就是全文，直接返回。
        任何失败（无路径/文件缺失/定位不到）回落 editor_text。只读不落盘。
        """
        raw = self.detail_edit.toPlainText()
        if not self._current_step or not self._schedule_path:
            return raw
        if self._current_step.level == 0:
            return raw
        try:
            with open(self._schedule_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
        except OSError:
            return raw
        start, end = self._find_heading_range(lines, self._current_step)
        if start == -1:
            return raw
        if end == -1:
            end = len(lines)
        raw_lines = raw.splitlines(keepends=True)
        if raw_lines and not raw_lines[-1].endswith("\n"):
            raw_lines[-1] += "\n"
        return "".join(lines[:start] + raw_lines + lines[end:])

    # ---- 内部 ----

    def _on_status_changed(self, text: str) -> None:
        """状态下拉框变化时的回调（保留用于兼容）"""
        self._set_status(text)

    def _extract_heading_from_raw(self, raw: str) -> str | None:
        """从编辑内容中提取第一条标题的文本，用于检测用户是否修改了标题。

        围栏感知（``_iter_step_headings``）：围栏里的 `#` 注释不是标题。
        """
        # 状态不属于步骤标题，否则改名后的模型无法与 parse_schedule 对齐。
        for _i, m in _iter_step_headings(raw.splitlines()):
            return _strip_status_suffix(m.group(2)).strip()
        return None

    def _find_heading_range(
        self, lines: list[str], step: WorkStep
    ) -> tuple[int, int]:
        """在文件行列表中定位步骤的起止行号（支持标题末尾 [状态]）。

        围栏感知（``_scan_heading_range``）：围栏里的 `#` 注释不参与定位，
        也不会提前收步骤边界。结束时点 = 文件末尾时返回 ``len(lines)``。
        """
        if step.source_path is not None:
            from core.project.schedule_edit import heading_spans
            span = heading_spans(''.join(lines)).get(step.source_path)
            if span:
                start, end, level = span
                match = _HEADING_RE.match(lines[start]) if start < len(lines) else None
                if (match and level == step.level and
                        normalize_title(_strip_status_suffix(match.group(2))) == normalize_title(step.title)):
                    return start, end
            return -1, -1
        start, end = _scan_heading_range(lines, step.title, level_hint=step.level)
        if start == -1:
            return -1, -1
        return start, (len(lines) if end == -1 else end)

    def _locate_title_range(self, lines: list[str], title: str) -> tuple[int, int]:
        """在文档行列表里**按标题**定位某步骤的起止行号（级别取自命中的标题行）。

        与 ``slice_step_text`` 同一套匹配（``normalize_title``、标题末尾 ``[状态]``
        剥离后比较）；结束行 = 下一个级别**不深于**它的标题（均跳过围栏内部）。
        找不到返回 ``(-1, -1)``，结束行 -1 表示到文件末尾。写回切段用
        （``_write_document_transform`` 的跨步骤分支）——不能假定级别 1：``##``
        子步骤也要按自己的级别收边界，否则会吞掉兄弟步骤的文本。
        """
        return _scan_heading_range(lines, title)

    def _extract_text_from_file(self, step: WorkStep) -> str:
        if not self._schedule_path or not os.path.exists(self._schedule_path):
            return ""

        with open(self._schedule_path, "r", encoding="utf-8") as f:
            lines = f.readlines()

        start, end = self._find_heading_range(lines, step)
        if start == -1:
            return ""
        return "".join(lines[start:end]).rstrip("\n")

    def _refresh_preview(self) -> None:
        step = self.current_step
        self.detail_preview._analysis_source_scope = step.title if step is not None and step.level > 0 else ''
        raw = self.detail_edit.toPlainText()
        if raw.strip() or step is not None:
            self.detail_preview.set_markdown(raw)
        else:
            self.detail_preview.clear()

    def _on_task_toggle(self, title: str, status: str) -> None:
        """预览区任务状态下拉框选择：把新状态写回任务列表项并持久化。

        status 为下拉框直选的目标状态（pending/in_progress/ai_done/done/
        blocked，见 core.md_plugins.task_list.STATUS_ALL）。预览**不整页重渲**——
        set_markdown 会重建文档把滚动位置打回顶部，用户每次切换都得重新
        翻回该任务；这里阻断 textChanged 触发的 _refresh_preview，改为
        update_task_item_status 就地修补 DOM。
        """
        if not title:
            return
        if self.set_task_status(title, status):
            return
        # 状态本就一致，或 DOM 与编辑文本不一致（未命中同名任务）：
        # 把下拉框复位回该任务在文本中的实际状态，避免显示失真
        raw = self.detail_edit.toPlainText()
        current = self._find_task_status(raw, title)
        if current and current != status:
            self.detail_preview.update_task_item_status(title, current)

    def set_task_status(
        self, title: str, status: str, step_title: str = "", *, expected_task=None
    ) -> bool:
        """把任务列表项的状态**按整份文档**写回并就地更新预览；成功返回 True。

        **唯一程序化写回入口**（下拉框 ``_on_task_toggle`` 与宿主流水线执行器共用）：
        任务状态回传（未解决 → 进行中 → AI完成）全走这里，两份实现不会漂移。

        写回是**文档级**的（用户拍板「写回本来要求就是文档级写回」）：``step_title``
        指明任务清单所在步骤（流水线传起跑步骤 ``origin_step``；手动下拉框省略 =
        当前步骤）。变化落在当前步骤时编辑区就地更新 + ``save()``；落在其它步骤
        时整份文档直接写盘、当前界面不动（见 ``_write_document_transform``）。

        返回 False = 文本没变（状态本就一致、未命中同名任务，或目标步骤在盘上
        已定位不到——被改名/删除）——调用方据此决定是否复位下拉框 / 是否提示。
        """
        if not title:
            return False
        from core.md_plugins.tasklist_edit import task_unchanged

        def transform(text):
            if expected_task is not None and not task_unchanged(text, expected_task):
                return text
            return toggle_task_status_in_text(text, title, status)

        changed, updated = self._write_document_transform(
            transform,
            step_title=step_title,
        )
        if not changed:
            return False
        if updated is None:
            return True  # 变化落在其它步骤：文档已写盘，当前步骤界面不动
        # 预览就地更新（保持滚动位置），并同步 buffer 供后续全量重渲
        self.detail_preview.update_task_item_status(
            title, status, updated_markdown=updated
        )
        self.save()
        return True

    def set_task_followup(self, title: str, followup: str, step_title: str = "") -> bool:
        """把「💬 追问」写入任务正文末尾（引用块，替换已有追问）并置进行中。

        追问**不发起 AI run**（2026-11-24 用户纠正）：它保存在任务正文里，随
        下次「勾选任务列表」的 AI 分析一并进入提示词；AI 回填结论时由
        ``write_task_ai_result`` 自动清除追问块（内容已并入结论）。成功返回 True。
        """
        if not title or not (followup or '').strip():
            return False
        from core.md_plugins.tasklist_edit import write_task_followup

        def transform(text):
            return write_task_followup(text, title, followup)

        changed, updated = self._write_document_transform(
            transform,
            step_title=step_title,
        )
        if not changed:
            return False
        if updated is None:
            return True  # 变化落在其它步骤：文档已写盘，当前步骤界面不动
        # 整页重渲（正文多了追问引用块，就地更新没有对应 API；保持滚动位置）
        self.detail_preview.set_markdown(updated, restore_scroll=None)
        self.save()
        return True

    def set_task_ai_result(
        self, title: str, conclusion: str, step_title: str = "", *, expected_task=None,
        on_rejected: Callable[[str], None] | None = None,
    ) -> bool:
        """Atomically write AI-done status and a replaceable conclusion into one task.

        ``expected_task`` is supplied by ordinary asynchronous AI runs so a task edited
        while the model was working is not overwritten.  Pipeline completion omits it;
        in that case the transform takes a snapshot from the latest document and only
        proceeds when the title identifies exactly one task.
        """
        conclusion = (conclusion or "").strip()[:4000]
        if not title or not conclusion:
            return False
        from core.md_plugins.tasklist_edit import task_change_reason, write_task_ai_result
        from core.md_plugins.task_list import parse_tasklist_fences
        rejection = ''

        def transform(text):
            nonlocal rejection
            target = expected_task
            if target is None:
                matches = [
                    task for task in parse_task_sections(text) + parse_tasklist_fences(text)
                    if task.title == title
                ]
                if len(matches) != 1:
                    rejection = '任务不存在或存在多个同名任务，无法唯一定位'
                    return text
                target = matches[0]
            rejection = task_change_reason(text, target)
            if rejection:
                return text
            return write_task_ai_result(text, target, conclusion)

        changed, updated = self._write_document_transform(
            transform,
            step_title=step_title,
        )
        if not changed:
            if on_rejected:
                on_rejected(rejection or '目标步骤未找到或未能写入，或结论已存在')
            return False
        if updated is None:
            return True
        if self.save() is False:
            if on_rejected:
                on_rejected('任务文件保存失败，变更仅保留在编辑器中')
            return False
        self.detail_preview.update_task_ai_result(title, conclusion, updated)
        return True

    def _write_document_transform(
        self, transform: Callable[[str], str], step_title: str = ""
    ) -> tuple[bool, str | None]:
        """把一次行级文本变换**按目标步骤**作用到文档上并写回；返回 ``(changed, updated_raw)``。

        文档级写回的公共底座（``set_task_status`` / ``set_flow_node_status`` 用）。
        目标步骤 = ``step_title``（流水线传起跑步骤 ``origin_step``，指明清单块所在
        步骤），省略时默认**当前步骤**（手动下拉框：块就显示在本步骤预览里）。

        - 目标 == 当前步骤（或编辑区本就是全文——无步骤/根级 level 0）：变换只
          作用在**编辑区内容**上（该步骤的权威文本，含未存改动）。没变 →
          ``(False, None)``；变了 → 编辑区已 blockSignals 就地更新，返回
          ``(True, new_raw)``，调用方拿它修补预览并 ``save()``（保留标题
          ``[状态]`` 归一 / 重解析 / ``saved`` 信号的既有语义，单次写盘）。
          **不做整文档首处命中**：两个步骤各有一条同键清单（跨步骤并发运行）
          时，首处命中会把状态写进别人的块。
        - 目标 == 其它步骤：文档取 ``document_text``（盘上全文 + 当前步骤区间
          换成编辑区内容——未存改动不丢，用户切到根级编辑也能带上），按标题切
          出该步骤文本段，变换只作用在这段上。没变 → ``(False, None)``；变了 →
          整份文档直接写盘，返回 ``(True, None)``——当前步骤的编辑区/预览不动
          （用户正在看的文本不受扰动；后续 ``save()`` 读盘拼接，不会回滚这笔
          写入）。定位不到目标步骤（被改名/删除）→ ``(False, None)``：宁可不写
          也不写错地方。

        这些变换（``toggle_task_status_in_text`` / ``update_flow_state_in_text``）
        都是命中即改数据行、不碰标题行，故按步骤切段/回拼不会错位。
        """
        raw = self.detail_edit.toPlainText()
        step = self._current_step
        if step is not None and step.level > 0:
            cur_title = (step.title or "").strip()
        else:
            cur_title = ""  # 无步骤/根级：编辑区本就是整份文档
        target = (step_title or "").strip() or cur_title
        if target == cur_title:
            updated = transform(raw)
            if updated == raw:
                return False, None
            self.detail_edit.blockSignals(True)
            self.detail_edit.setPlainText(updated)
            self.detail_edit.blockSignals(False)
            return True, updated
        # 目标是其它步骤：document_text 切段 → 变换 → 整份写盘（当前界面不动）
        if not self._schedule_path:
            return False, None
        doc = self.document_text()
        if not doc:
            return False, None
        lines = doc.splitlines(keepends=True)
        t_start, t_end = self._locate_title_range(lines, target)
        if t_start < 0:
            return False, None  # 目标步骤被改名/删除：宁可不写也不写错地方
        if t_end < 0:
            t_end = len(lines)
        seg = "".join(lines[t_start:t_end])
        new_seg = transform(seg)
        if new_seg == seg:
            return False, None
        updated_doc = "".join(lines[:t_start]) + new_seg + "".join(lines[t_end:])
        try:
            with open(self._schedule_path, "w", encoding="utf-8") as f:
                f.write(updated_doc)
        except OSError:
            return False, None
        return True, None

    def slice_step_text(self, title: str) -> str | None:
        """按标题切出某一步骤在整份文档里的文本（跨步骤运行取目标用，只读）。

        匹配与 ``_locate_title_range`` 同一套（围栏感知：围栏里的 `#` 注释
        不切断步骤）；文档里没有该步骤返回 None，调用方回落整份文档
        （``document_text``）。流水线起跑后用户切走步骤时，目标解析仍取
        **起跑步骤**的文本（见 start_work._pipeline_goal_text）。
        """
        normalized = normalize_title((title or "").strip())
        if not normalized:
            return None
        text = self.document_text()
        if not text:
            return None
        lines = text.splitlines(keepends=True)
        i, end = self._locate_title_range(lines, title)
        if i == -1:
            return None
        if end == -1:
            end = len(lines)
        return "".join(lines[i:end]).rstrip("\n")

    def _on_preview_edit_drafted(self, idx: str, value: str, scroll_y: str) -> bool:
        """暂存 WebEngine textarea 的最新值，不改 DOM、不写盘。"""
        try:
            entry = self.detail_preview.editable_source(int(idx))
        except ValueError:
            return False
        if entry is None:
            return False
        current = self._pending_preview_edit
        if current and (current.get('idx') != idx or current['entry'] != entry):
            # Rendered indices are recycled. Finish the previous source-bound
            # draft before staging a different block, even when its idx is equal.
            if not self._materialize_pending_preview_edit():
                return False
            self._pending_preview_edit = current = None
        if current:
            if current['entry'].get('kind') == 'prose-gap':
                from core.markdown.prose import prose_gap_value
                value = prose_gap_value(current['entry'], value)
            pos = current.get("materialized_pos")
            if pos is not None:
                raw = self.detail_edit.toPlainText()
                previous = current["value"]
                if raw[pos:pos + len(previous)] == previous:
                    updated = raw[:pos] + value + raw[pos + len(previous):]
                    self.detail_edit.blockSignals(True)
                    self.detail_edit.setPlainText(updated)
                    self.detail_edit.blockSignals(False)
            current["value"] = value
            current["scroll"] = scroll_y
            return True
        if entry.get('kind') == 'prose-gap':
            from core.markdown.prose import prose_gap_value
            value = prose_gap_value(entry, value)
        if value == entry['raw']:
            return True  # Merely opening/focusing an input creates no draft.
        self._pending_preview_edit = {
            "idx": idx,
            "value": value,
            "scroll": scroll_y,
            "entry": dict(entry),
            "materialized_pos": None,
        }
        return True

    def _on_preview_edit_cancelled(self, idx: str) -> None:
        draft = self._pending_preview_edit
        if not draft or draft.get("idx") != idx:
            return
        pos = draft.get("materialized_pos")
        if pos is not None:
            raw = self.detail_edit.toPlainText()
            value = draft["value"]
            if raw[pos:pos + len(value)] == value:
                restored = raw[:pos] + draft["entry"]["raw"] + raw[pos + len(value):]
                self.detail_edit.blockSignals(True)
                self.detail_edit.setPlainText(restored)
                self.detail_edit.blockSignals(False)
        self._pending_preview_edit = None

    def _materialize_pending_preview_edit(self) -> bool:
        """保存或换步骤前，把渲染页草稿可靠地合并进源码编辑器。"""
        draft = self._pending_preview_edit
        if not draft:
            return True
        old = draft["entry"]["raw"]
        value = draft["value"]
        if old == value:
            self._pending_preview_edit = None
            return True  # An unchanged input cannot conflict with a later render.
        raw = self.detail_edit.toPlainText()
        pos = draft.get("materialized_pos")
        if pos is not None and raw[pos:pos + len(value)] == value:
            return True
        if draft['entry'].get('kind') == 'prose-gap':
            pos = draft['entry']['offset'] if raw == draft['entry']['document'] else -1
        elif draft["entry"].get("kind") == "document":
            # 文档级追加也支持空任务；整段匹配避免覆盖已改变的任务正文。
            pos = 0 if raw == old else -1
        else:
            pos = self._find_nth(raw, old, draft["entry"].get("nth", 0))
        if pos < 0:
            QApplication.beep()
            self.log_message.emit(
                "⚠️ 预览编辑暂未保存：对应源码已变化；草稿仍保留在编辑框中，请检查后重试。"
            )
            self.detail_preview.inline_edit_commit_failed(draft["idx"])
            return False
        updated = raw[:pos] + value + raw[pos + len(old):]
        self.detail_edit.blockSignals(True)
        self.detail_edit.setPlainText(updated)
        self.detail_edit.blockSignals(False)
        draft["materialized_pos"] = pos
        return True

    def _on_preview_edit_committed(self, idx: str, value: str, scroll_y: str) -> bool:
        """预览块就地编辑提交：按登记的原始源码 find-and-splice 写回并保存。

        用「按内容查找」而不是字符偏移——偏移在保存/外部改动后必然过期，
        内容匹配天然自校验：找不到（源码已变化）就放弃写入并把预览刷回当前
        真实状态，绝不把编辑写错位置。同文重复块按登记时的出现序号（nth）
        定位，两个任务里嵌一模一样的围栏也不会串。
        """
        if not self._current_step or not self._schedule_path:
            self.log_message.emit("修改未保存：请先打开任务计划或选择任务节点。\n")
            self.detail_preview.inline_edit_commit_failed(idx)
            return False
        if not self._on_preview_edit_drafted(idx, value, scroll_y):
            self.detail_preview.inline_edit_commit_failed(idx)
            return False
        if not self.save_if_modified():
            self.detail_preview.inline_edit_commit_failed(idx)
            return False
        updated = self.detail_edit.toPlainText()
        scroll = self.detail_preview.decode_scroll_restore(scroll_y)
        # 整页重渲（新源码要重新渲染）+ 滚回原处，否则每次提交都被打回顶部
        self.detail_preview.set_markdown(updated, restore_scroll=scroll)
        return True

    @staticmethod
    def _find_nth(text: str, needle: str, nth: int) -> int:
        """needle 在 text 里第 nth+1 次出现的起始位置；不足那么多次返回 -1

        实现在零 Qt 的 ``core.markdown.prose.find_nth``（与 prose_gap_value
        同居，就地编辑的定位公共底座；``MarkdownPreview.find_nth`` 也委托
        同一份）。**勿改回经 ``ui.widgets.markdown_preview`` 中转**：验证脚本会用桩
        模块整只替换它，槽里取不到属性就是 RuntimeError 原生中止。
        """
        from core.markdown.prose import find_nth

        return find_nth(text, needle, nth)

    def set_flow_node_status(
        self,
        node_id: str,
        status: str,
        chart_name: str = "",
        task_title: str = "",
        step_title: str = "",
    ) -> bool:
        """把**该调用处**流水线节点的状态**按整份文档**写回并就地更新预览；成功返回 True。

        **唯一写回入口**：手动切状态下拉框（``_on_flow_toggle``）与宿主串行执行器
        （``ui/pipeline_runner``）都走这里，两份实现不会漂移。

        状态按**调用处**存（清单块在任务正文里），故定位要两个维度：
        ``chart_name``（流水线名）+ ``task_title``（归属任务）——同一条流水线被两个
        任务引用时，只按名字找会改到另一个调用处的进度。``step_title`` 指明清单块
        所在步骤（流水线传起跑步骤 ``origin_step``；手动下拉框省略 = 当前步骤，
        块就显示在本步骤预览里）。写回是**文档级**的
        （``_write_document_transform``）：清单块在其它步骤时直接落盘，当前步骤
        界面不动——两条流水线在两个步骤里**同时**跑，各自的写回也不会互相踩。

        返回 False = 文本没变（**调用块不存在**、状态本就一致，或目标步骤在盘上
        已定位不到）——执行器据此**中止而非假装成功**（否则会虚报节点完成）。
        """
        if not node_id:
            return False
        changed, updated = self._write_document_transform(
            # exact=True：task_title 为空（散文调用处）时只命中无题块，不串到任务的带题块
            lambda text: update_flow_state_in_text(
                text, chart_name, task_title, node_id, status, exact=True
            ),
            step_title=step_title,
        )
        if not changed:
            return False
        if updated is None:
            return True  # 变化落在其它步骤：文档已写盘，当前步骤界面不动
        self.detail_preview.update_flow_node_status(
            node_id,
            status,
            chart_name=chart_name,
            task_title=task_title,
            updated_markdown=updated,
        )
        self.save()  # 每节点落一次盘（sync 是增量的，开销可接受）
        return True

    def materialize_flow_state(self, chart_name: str, task_title: str = "") -> bool:
        """确保该调用处有状态清单块（**没有就用定义里的默认状态建一个**）；成功返回 True。

        唯一的首次触发是「▶ 执行流程」——下拉框只存在于已存在的清单块里。块插在
        匹配的引用站点（flowref 围栏 / `@FLOW` 行，任务正文层级）之后，载体围栏
        （``tasklist``）反引号同时从 N 升到 N+1（清单块自己用 3 个反引号 +
        内层还要能嵌 exec 围栏）。

        幂等检查与插入都按 ``(chart_name, task_title)`` **双匹配**（空标题只配
        无题块——散文调用处不会挂到任务的带题块上）。找不到匹配站点（引用被删/
        改名/键不匹配）时返回 False——调用方据此提示而不是静默跑一条没有状态的
        流水线。
        """
        raw = self.detail_edit.toPlainText()
        if find_flow_state(raw, chart_name, task_title, exact=True) is not None:
            return True
        # 定义可能在**别的步骤**里（定义集中在「项目任务计划」、引用散在各步骤
        # 是常见写法）——按名定位走整份文档；清单块/插入仍落在本步骤编辑区。
        chart = find_flowchart_by_name(self.definition_document(), chart_name)
        if chart is None or not chart.nodes:
            return False
        block = build_flow_state_fence(
            chart_name, chart, task_title, default_flow_state_entries(chart)
        )
        # 载体围栏（```tasklist）的加宽由 insert_flow_state_fence 自己做——必须在插入
        # **之前**加宽（插入后等长嵌套就分不清了），故不在此处另写一遍。
        updated = insert_flow_state_fence(raw, chart_name, task_title, block)
        if updated == raw:
            return False
        self._display_flow_state_text(updated)
        return self.save()

    def _display_flow_state_text(self, updated: str) -> None:
        """物化和重置共用一次预览刷新，并恢复调用处滚动位置。"""
        self.detail_edit.blockSignals(True)
        self.detail_edit.setPlainText(updated)
        self.detail_edit.blockSignals(False)
        viewport = getattr(self.detail_preview, '_flow_start_scroll', None)
        if viewport is None:
            web = getattr(self.detail_preview, 'web', None)
            viewport = web.page().scrollPosition().y() if web is not None else 0
        if getattr(self.detail_preview, 'web', None) is None:
            self.detail_preview.set_markdown(updated)
        else:
            self.detail_preview.set_markdown(updated, restore_scroll=viewport)

    def reset_flow_state(self, chart, task_title: str = "") -> bool:
        """一次保存重置当前调用处；保存失败恢复编辑区，不启动新流程。"""
        raw = self.detail_edit.toPlainText()
        if find_flow_state(raw, chart.name, task_title, exact=True) is None:
            return False
        updated = update_flow_state_entries(
            raw, chart.name, task_title, default_flow_state_entries(reset_flow_progress(chart)), exact=True)
        self._display_flow_state_text(updated)
        try:
            if self.save():
                return True
        except Exception:
            self._display_flow_state_text(raw)
            raise
        self._display_flow_state_text(raw)
        return False

    def _on_flow_toggle(
        self, chart_name: str, task_title: str, node_id: str, status: str
    ) -> None:
        """预览区流水线节点状态下拉框：写回清单并就地更新预览。

        写回委托给 ``set_flow_node_status``；没改写成功时把下拉框复位回文本里的
        实际状态（状态本就一致、或清单块里根本没有该节点）。
        """
        if not node_id:
            return
        if self.set_flow_node_status(node_id, status, chart_name, task_title):
            return
        current = find_flow_state_status(
            self.detail_edit.toPlainText(), chart_name, node_id, task_title, exact=True
        )
        if current and current != status:
            self.detail_preview.update_flow_node_status(
                node_id, current, chart_name=chart_name, task_title=task_title
            )

    def _find_task_status(self, raw: str, title: str) -> str | None:
        """查找编辑文本中同名任务的当前状态（找不到返回 None）。"""
        norm = title.strip()
        for task in parse_task_sections(raw):
            if task.title == norm:
                return task.status
        return None

    def _show_status_menu(self) -> None:
        """弹出状态选择菜单"""
        menu = QMenu(self)
        # 主题跟随：不硬编码背景/文字色，交给全局 QSS（亮/暗主题自动适配）
        statuses = [
            ("未开始", "⚪"),
            ("正在进行", "🔵"),
            ("已完成", "🟢"),
            ("阻塞", "🔴"),
        ]
        for label, icon in statuses:
            action = menu.addAction(f"{icon} {label}")
            action.triggered.connect(lambda checked, l=label: self._set_status(l))
        menu.exec(self.status_btn.mapToGlobal(self.status_btn.rect().bottomLeft()))

    def _set_status(self, status_text: str) -> None:
        """设置步骤状态：更新标题、更新编辑器中的标题行、触发保存同步树"""
        if not self._current_step:
            return
        new_status = _LABEL_TO_STATUS.get(status_text)
        if new_status is None:
            return
        self._current_step.status = new_status

        # 更新编辑器中的标题行（第一行），追加 [状态]
        raw = self.detail_edit.toPlainText()
        lines = raw.splitlines()
        if lines:
            first_line = lines[0]
            # 如果标题末尾已有 [状态]，先移除（使用非捕获组 (?:...) 包裹所有状态选项）
            first_line = re.sub(r'\s*\[(?:未开始|正在进行|已完成|阻塞)\]\s*$', '', first_line)
            lines[0] = f"{first_line} [{status_text}]"
            self.detail_edit.setPlainText("\n".join(lines))

        # 触发保存以更新 schedule.md 和树图标
        self.save()

    def _show_skills_menu(self) -> None:
        """与任务树右键「技能列表」共用会话临时选择，不修改步骤正文。"""
        self.skills_picker_requested.emit()

    def _show_lessons_menu(self) -> None:
        """弹出 LESSON 选择菜单"""
        settings = load_settings()
        lesson_dir = settings.lesson_path
        if not lesson_dir:
            QMessageBox.information(self, tr("提示"), tr("请先在设置中配置经验路径"))
            return

        # 一个经验一个文件夹（经验名/经验名.md）；平铺在库根目录的 .md 也列出。
        lessons: list[tuple[str, str]] = list_lessons(lesson_dir)

        if not lessons:
            QMessageBox.information(self, tr("提示"), tr("经验路径下未找到经验（每个经验一个文件夹：经验名/经验名.md）"))
            return

        dialog = QDialog(self)
        dialog.setWindowTitle(tr("选择 LESSON"))
        dialog.setMinimumSize(560, 440)
        dialog.resize(680, 580)
        dialog.setSizeGripEnabled(True)
        # 主题跟随：不硬编码背景/文字色，交给全局 QSS（亮/暗主题自动适配）
        dlg_layout = QVBoxLayout(dialog)
        dlg_layout.setContentsMargins(12, 12, 12, 12)
        dlg_layout.setSpacing(8)

        lw = QListWidget()
        lw.setObjectName("lessonPickerList")
        configure_described_list(lw)
        lw.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        lw.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        lw.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        lw.setSelectionMode(QListWidget.SelectionMode.SingleSelection)
        for name, lesson_file in lessons:
            item = QListWidgetItem(name)
            try:
                with open(lesson_file, encoding="utf-8-sig") as source:
                    description = lesson_description(source.read(16384))
            except (OSError, UnicodeError):
                description = "无法读取描述"
            item.setData(Qt.ItemDataRole.UserRole, description)
            item.setSizeHint(QSize(0, DescribedItemDelegate.row_height(lw.font())))
            item.setToolTip(f"{name}\n{description}")
            lw.addItem(item)
        lw.setCurrentRow(0)
        dlg_layout.addWidget(lw)

        dlg_layout.addWidget(
            QLabel(tr("变量替换 (可选):"))
        )
        params_edit = QLineEdit()
        params_edit.setPlaceholderText("key1=value1,key2=value2")
        dlg_layout.addWidget(params_edit)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        ok_btn = QPushButton(tr("确定"))
        ok_btn.setObjectName("primary")
        cancel_btn = QPushButton(tr("取消"))
        btn_row.addWidget(ok_btn)
        btn_row.addWidget(cancel_btn)
        dlg_layout.addLayout(btn_row)

        ok_btn.clicked.connect(dialog.accept)
        cancel_btn.clicked.connect(dialog.reject)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            row = lw.currentRow()
            if row >= 0:
                name = lessons[row][0]
                params = params_edit.text().strip()
                if params:
                    text = f"@LESSON {name}({params})\n"
                else:
                    text = f"@LESSON {name}\n"
                self._insert_at_cursor(text)

    def insert_plugin_template(self, text: str, anchor: str = "") -> None:
        """把插件模板插入当前步骤正文（任务树右键「添加插件」）。

        - 用户在编辑区动过光标 → 插到**光标处**（该行有字则插到下一行，与
          🛠️ SKILL / 📚 LESSON 按钮同一套 `_insert_at_cursor` 语义）；
        - 没动过光标（刚切到该步骤）→ 追加到**任务末尾**。
        - 插入后可继续编辑，源码失焦、切换步骤或执行 AI 前自动保存；
          插入前切到源码视图（渲染页在前台时插入看不见），并经
          ``view_mode_changed`` 同步宿主的「源码/渲染切换」按钮文案。

        Args:
            text: 完整插件围栏文本（见 `core.md_plugins.templates`）。
            anchor: 可选的占位文本，插入后选中它方便直接覆写。
        """
        if not self._current_step or not text:
            return
        # 切回编辑页，保证插入可见（预览页在前台时用户会以为没反应）
        self.detail_tabs.setCurrentIndex(0)
        self._widen_carrier_at_caret(text)
        if self._caret_active:
            cursor = self._insert_at_cursor(text)
        else:
            cursor = self._append_at_end(text)
        self._select_anchor(cursor, text, anchor)
        self.detail_edit.setFocus()

    def _widen_carrier_at_caret(self, block: str) -> None:
        """插入围栏前把**光标所在的 ```tasklist 载体**加宽到严格多于该围栏。

        任务卡片（``tasklist`` 围栏）的正文里再插一个同样 3 反引号的围栏
        （``flow_status`` 清单 / ``flowchart_ai`` 定义 / exec …）时，等长嵌套在
        Markdown 语法层分不清，内层的闭合行会被当成载体的结束行、把任务正文截断。
        必须在插入**之前**加宽（插进去之后就再也分不出哪行是谁的闭行了）。

        光标没动过（``_caret_active`` 为假，插入会走文末追加）时不动正文。
        """
        if not self._caret_active:
            return
        mark_len = fence_mark_len(block)
        if not mark_len:
            return
        raw = self.detail_edit.toPlainText()
        line = self.detail_edit.textCursor().blockNumber()
        widened = widen_tasklist_carrier_at(raw, line, mark_len)
        if widened == raw:
            return
        self.detail_edit.blockSignals(True)
        self.detail_edit.setPlainText(widened)
        self.detail_edit.blockSignals(False)
        # 复位光标到原行（行号不变，只有两行的反引号串变长）
        cursor = self.detail_edit.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.Start)
        for _ in range(line):
            cursor.movePosition(QTextCursor.MoveOperation.Down)
        self.detail_edit.setTextCursor(cursor)

    def _on_cursor_moved(self) -> None:
        """用户动了光标（非程序化加载）→ 标记光标可用。"""
        if not self._loading_text:
            self._caret_active = True

    def _append_at_end(self, text: str) -> QTextCursor:
        """把 text 追加到正文末尾，返回插入后的光标。

        空文档 → 与 text 逐字相同；非空 → 视末尾换行情况补 1 个空行分隔，
        不吞掉也不重复文件末尾的换行。
        """
        existing = self.detail_edit.toPlainText()
        if not existing:
            sep = ""
        elif existing.endswith("\n\n"):
            sep = ""
        elif existing.endswith("\n"):
            sep = "\n"
        else:
            sep = "\n\n"

        cursor = QTextCursor(self.detail_edit.document())
        cursor.movePosition(QTextCursor.MoveOperation.End)
        cursor.insertText(sep + text)
        self.detail_edit.setTextCursor(cursor)
        return cursor

    def _select_anchor(self, cursor: QTextCursor, text: str, anchor: str) -> None:
        """把刚插入的 text 里的 anchor 选中（无 anchor / 未命中则不动）。"""
        if not anchor or anchor not in text:
            return
        # 两条插入路径都把 text 放在最末，故 text 起点 = 光标位置 - len(text)
        start = cursor.position() - len(text) + text.index(anchor)
        sel = QTextCursor(self.detail_edit.document())
        sel.setPosition(start)
        sel.setPosition(start + len(anchor), QTextCursor.MoveMode.KeepAnchor)
        self.detail_edit.setTextCursor(sel)

    def _insert_at_cursor(self, text: str) -> QTextCursor:
        """在光标所在行插入：该行有文字则另起一行插，空白行则原地插。

        Returns:
            插入后的光标（调用方据此定位刚插入的内容）。
        """
        cursor = self.detail_edit.textCursor()
        cursor.select(QTextCursor.SelectionType.LineUnderCursor)
        current_line = cursor.selectedText()

        if current_line.strip():
            cursor.movePosition(QTextCursor.MoveOperation.EndOfLine)
            cursor.insertText("\n" + text)
        else:
            cursor.insertText(text)
        self.detail_edit.setTextCursor(cursor)
        return cursor
