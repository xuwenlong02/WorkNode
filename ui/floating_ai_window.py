from ui.i18n import bind, language, tr
from core.ai_module.providers import SPECS, provider_family
"""悬浮 AI 协助窗口 - 可拖拽、可关闭、支持快捷键"""

from pathlib import Path

from ui.widgets.qt import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTextEdit,
    QLabel, QSizePolicy, QApplication, QListWidget, QListWidgetItem, QComboBox,
    QSlider, QMenu,
)
from PyQt6.QtCore import Qt, pyqtSignal, QPoint, QSize, QMimeData, QPointF, QRectF
from PyQt6.QtGui import (
    QFont, QKeyEvent, QColor, QPalette, QPainter, QPainterPath, QPen, QTextCursor,
)

from ui.quick_prompts import QUICK_PROMPTS, prompt_groups

# 粘贴超过该字符数即吞掉原文、发 long_paste 信号（宿主落盘为文件并回填路径行）。
# 3000 字符 ≈ 1k+ token，直接进输入框既难编辑也会挤爆提示词预算。
LONG_PASTE_THRESHOLD = 3000

# 权限模式宽松度从低到高：悬浮窗权限列表可多选（用户拍板），发送时按最宽的一条生效。
PERM_RANK = ("plan", "dontAsk", "default", "acceptEdits", "bypassPermissions")


class _PasteAwareTextEdit(QTextEdit):
    """拦截超长粘贴的输入框：超过阈值时不进输入框，发信号交宿主落盘为文件。

    阈值内粘贴（含拖放、中键粘贴）行为与 QTextEdit 逐字节一致。
    """

    long_paste = pyqtSignal(str)

    def insertFromMimeData(self, source: QMimeData) -> None:  # noqa: N802（Qt 虚函数名）
        if source.hasText():
            text = source.text()
            if len(text) > LONG_PASTE_THRESHOLD:
                # 吞掉本次粘贴（不调 super），文本经信号交给宿主；
                # 直接连接是同步的——宿主落盘后即可就地回填路径行。
                self.long_paste.emit(text)
                return
        super().insertFromMimeData(source)


class _RunChoiceList(QListWidget):
    """整行点击切换勾选，保持浮层开启；键盘仍使用原生空格切换。"""

    def mouseReleaseEvent(self, event):
        item = self.itemAt(event.position().toPoint())
        if event.button() == Qt.MouseButton.LeftButton and item is not None:
            if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                item.setCheckState(Qt.CheckState.Unchecked if item.checkState() == Qt.CheckState.Checked
                                   else Qt.CheckState.Checked)
                event.accept()
                return
        super().mouseReleaseEvent(event)


class _TanghuluSlider(QSlider):
    """思考深度「冰糖葫芦」滑块：一根签串六颗珠，由浅到深拖动选档。

    第 0 档是最左侧的空心小珠（跟随项目配置，effort=""）；其余五颗糖珠按
    low → max 由浅到深串在签上，拖到哪颗珠就把左侧的珠全部点亮。点击/
    拖动任意位置吸附到最近的珠；键盘方向键、滚轮仍走 QSlider 原生行为。
    全自绘（paintEvent 不调 super），糖珠配色是功能色、不随主题。
    """

    # (显示名, effort 值, 该档说明) —— 值与 run_options["effort"] 对齐
    STOPS = (
        ("默认", "", "跟随项目配置的思考深度"),
        ("Low", "low", "适合日常任务，消耗更少，可用额度更持久。"),
        ("Medium", "medium", "适合日常任务，兼顾推理与用量。"),
        ("High", "high", "质量与速度的最佳综合平衡。"),
        ("Extra high", "xhigh", "适合长时间编码和智能体任务；比 High 推理更深入，消耗低于 Max。适用于 Opus 4.7 及更新模型。"),
        ("Max", "max", "最彻底的选项，适合需要最深入推理和全面分析的任务。"),
    )
    # 各档使用不同色相；不再依赖相近橙色的细微明暗差。
    _BEAD_COLORS = ("#0891b2", "#2563eb", "#8b5cf6", "#ea580c", "#dc2626")
    _PAD = 10          # 首末珠心距控件左右边
    _BEAD_R = 6        # 糖珠半径
    _CY = 15           # 签子/珠心在 30px 高控件中垂直居中

    def __init__(self, parent=None):
        super().__init__(Qt.Orientation.Horizontal, parent)
        self.setObjectName("effortSlider")
        self.setRange(0, len(self.STOPS) - 1)
        self.setValue(2)  # Medium：新窗口默认档位，发送时实际生效。
        self.setSingleStep(1)
        self.setPageStep(1)
        self.setFixedHeight(30)
        self.setMinimumWidth(120)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        bind(self, "思考深度", 'accessibleName')
        self._default_label = ""   # 宿主推送的配置默认深度（显示名），进第 0 档 tooltip
        self._provider = 'claude'
        self._dragging = False
        self.valueChanged.connect(self._update_tooltip)
        self._update_tooltip()

    # ---- 值 API（与旧下拉的 data 语义一致："" = 跟随配置） ----
    def effort(self) -> str:
        return self.STOPS[self.value()][1]

    def set_effort(self, value: str) -> None:
        index = next((i for i, (_, v, _) in enumerate(self.STOPS) if v == value), 0)
        self.setValue(index)

    def set_default_hint(self, label: str) -> None:
        """宿主推送配置默认深度的显示名（set_model_choices），只进 tooltip 不动档位。"""
        self._default_label = label or ""
        if self.value() == 0:
            self._update_tooltip()

    def set_provider(self, provider):
        self._provider = provider
        self.setMaximum(4 if provider == 'chatgpt' else 5)
        self._update_tooltip()

    def _update_tooltip(self) -> None:
        name, value, tip = self.STOPS[self.value()]
        if self._provider == 'chatgpt':
            self.setToolTip(f'思考深度：{name}（由浅到深拖动选择）\n'
                            '当前档位传给 Codex；最左档沿用 Codex 默认推理强度。可用强度取决于所选模型。')
            return
        lines = [f"思考深度：{name}（由浅到深拖动糖珠选择，最左空心珠 = 跟随配置）", tip]
        lines.append("深度控制推理投入程度，不等于扩展思考开关。当前选定档位优先于运行预设；最左档沿用预设/项目配置。")
        if not value and self._default_label:
            lines.append(f"当前配置：{self._default_label}")
        self.setToolTip("\n".join(lines))

    # ---- 交互：点击/拖动按 x 吸附到最近的珠 ----
    def _apply_position(self, x: float) -> None:
        n = self.maximum() + 1
        step = (self.width() - self._PAD * 2) / (n - 1)
        index = round((x - self._PAD) / step) if step > 0 else 0
        self.setValue(max(0, min(n - 1, int(index))))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._dragging = True
            self._apply_position(event.position().x())
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self._dragging:
            self._apply_position(event.position().x())
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        self._dragging = False
        super().mouseReleaseEvent(event)

    # ---- 自绘：签 + 空心默认珠 + 五颗糖珠 ----
    def paintEvent(self, event):
        from ui.widgets.theme import LIGHT, DARK
        t = DARK if QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128 else LIGHT
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        n = self.maximum() + 1
        value = self.value()
        step = (self.width() - self._PAD * 2) / (n - 1)
        centers = [self._PAD + i * step for i in range(n)]

        # 签子（从默认珠心贯穿到最后一颗糖珠）
        stick = QColor(t.text_muted)
        stick.setAlpha(110)
        painter.setPen(QPen(stick, 3, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(QPointF(centers[0], self._CY), QPointF(centers[-1], self._CY))

        # 第 0 档：空心小珠 = 跟随配置；选中时点一个芯
        ring = QColor(t.text_muted)
        ring.setAlpha(170)
        painter.setPen(QPen(ring, 1.6))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(QPointF(centers[0], self._CY), 4.0, 4.0)
        if value == 0:
            core = QColor(t.text_muted)
            core.setAlpha(210)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(core)
            painter.drawEllipse(QPointF(centers[0], self._CY), 1.8, 1.8)

        # 糖珠 1..5：深度左侧（含当前）上色，未到的珠灰壳占位；当前珠加大 + 糖衣高光
        for i in range(1, n):
            center = QPointF(centers[i], self._CY)
            if i <= value:
                color = QColor(self._BEAD_COLORS[i - 1])
                r = self._BEAD_R + (1.5 if i == value else 0)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawEllipse(center, r, r)
                if i == value:  # 当前档用白色中心点与放大珠体标明。
                    painter.setBrush(QColor("#ffffff"))
                    painter.drawEllipse(center, 2.3, 2.3)
            else:
                fill = QColor(t.panel_bg)
                outline = QColor(t.text_muted)
                outline.setAlpha(120)
                painter.setBrush(fill)
                painter.setPen(QPen(outline, 1.2))
                painter.drawEllipse(center, float(self._BEAD_R), float(self._BEAD_R))


class AIComposer(QWidget):
    """
    悬浮 AI 协助窗口。
    支持拖拽移动、关闭、最小化，带有现代化的视觉效果。
    """

    # 信号
    execute_requested = pyqtSignal(str)  # 用户请求执行 AI
    stop_requested = pyqtSignal()
    closed = pyqtSignal()  # 窗口关闭信号
    compress_requested = pyqtSignal()
    provider_changed = pyqtSignal(str)
    model_refresh_requested = pyqtSignal()
    # 运行配置卡（技能/工具临时选择）：list[str] = 勾选清单（列表原序）、
    # None = 「♻ 恢复默认」（清除临时覆盖，回到配置层）。勾选变化即时发射。
    skills_applied = pyqtSignal(object)
    tools_applied = pyqtSignal(object)
    # 粘贴超过 LONG_PASTE_THRESHOLD 的原文被吞掉，经此信号交宿主落盘为文件
    long_paste = pyqtSignal(str)

    def __init__(self, parent=None, *, floating=False):
        super().__init__(parent)
        self._floating = floating
        self._drag_pos: QPoint | None = None
        self._is_minimized = False
        self._running = False
        # set_run_choices 填充期间不发 skills_applied/tools_applied（程序性勾选 ≠ 用户勾选）
        self._loading = False
        self._provider = 'claude'
        self._provider_models = {'claude': '', 'chatgpt': ''}
        self._provider_efforts = {'claude': 'medium', 'chatgpt': ''}
        self._service_model_defaults = {'chatgpt': ('', '')}
        self._provider_permission_defaults = {'claude': 'acceptEdits', 'chatgpt': 'acceptEdits'}
        self._provider_permission_choices = {'claude': None, 'chatgpt': None}
        self._configured_model = None
        self._opencode_defaults = None
        self._configured_models = []
        self._model_catalogs = {'claude': [], 'chatgpt': []}
        self._model_status = {'claude': ('', '', False), 'chatgpt': ('', '', False)}
        from core.ai_module.providers import SPECS
        for provider in SPECS:
            self._provider_models.setdefault(provider, '')
            self._provider_efforts.setdefault(provider, '')
            self._service_model_defaults.setdefault(provider, ('', ''))
            self._provider_permission_defaults.setdefault(provider, 'acceptEdits')
            self._provider_permission_choices.setdefault(provider, None)
            self._model_catalogs.setdefault(provider, [])
            self._model_status.setdefault(provider, ('', '', False))
        self.setFont(QFont("Microsoft YaHei", 10))
        self._init_ui()
        self._setup_style()
        self._fix_input_text_color()

    def _init_ui(self):
        """A quiet composer with context, input and actions in separate rows."""
        from ui.widgets.qt import QCheckBox, QFrame, QSizeGrip, QTabWidget
        if self._floating:
            self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
            bind(self, "AI 协助", 'windowTitle')
            self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.setMinimumSize(520, 460)
            self.resize(620, 680)
        else:
            self.setMinimumSize(520, 240)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.main_widget = QWidget(self)
        self.main_widget.setObjectName("mainWidget")
        from ui.widgets.scroll_wrap import wrap_scroll
        layout.addWidget(wrap_scroll(self.main_widget), 1)
        main_layout = QVBoxLayout(self.main_widget)
        main_layout.setContentsMargins(22, 18, 22, 14)
        main_layout.setSpacing(14)

        title_layout = QHBoxLayout()
        heading = QVBoxLayout()
        heading.setSpacing(3)
        self.title_label = bind(QLabel(), "AI 协助")
        self.title_label.setObjectName("assistantTitle")
        heading.addWidget(self.title_label)
        self.subtitle = bind(QLabel(), "描述目标，让 AI 接着处理当前工作")
        self.subtitle.setObjectName("muted")
        self.subtitle.setWordWrap(True)
        heading.addWidget(self.subtitle)
        title_layout.addLayout(heading, 1)
        self.min_btn = QPushButton("−")
        self.min_btn.setObjectName("windowControl")
        self.min_btn.setFixedSize(30, 30)
        bind(self.min_btn, "最小化", 'toolTip')
        self.min_btn.clicked.connect(self._toggle_minimize)
        title_layout.addWidget(self.min_btn)
        self.close_btn = QPushButton("×")
        self.close_btn.setObjectName("closeBtn")
        self.close_btn.setFixedSize(30, 30)
        bind(self.close_btn, "关闭", 'toolTip')
        self.close_btn.clicked.connect(self._on_close)
        title_layout.addWidget(self.close_btn)
        self.min_btn.setVisible(self._floating)
        self.close_btn.setVisible(self._floating)
        main_layout.addLayout(title_layout)

        session_card = QFrame()
        self.session_card = session_card
        session_card.setObjectName("sessionCard")
        session_layout = QHBoxLayout(session_card)
        session_layout.setContentsMargins(14, 12, 14, 12)
        session_copy = QVBoxLayout()
        session_copy.setSpacing(6)
        caption = bind(QLabel(), "会话上下文")
        caption.setObjectName("sectionTitle")
        session_copy.addWidget(caption)
        self.session_tokens_label = bind(QLabel(), "正在读取会话占用…")
        self.session_tokens_label.setWordWrap(True)
        self.session_tokens_label.setObjectName("muted")
        session_copy.addWidget(self.session_tokens_label)
        session_layout.addLayout(session_copy, 1)
        self.compress_session_btn = bind(QPushButton(), "压缩会话")
        self.compress_session_btn.setObjectName("secondaryAction")
        bind(self.compress_session_btn, "生成交接摘要，确认后下次发送开启新会话；生成摘要会调用模型", 'toolTip')
        self.compress_session_btn.setEnabled(False)
        self.compress_session_btn.clicked.connect(self.compress_requested.emit)
        session_layout.addWidget(self.compress_session_btn)
        main_layout.addWidget(session_card)

        context_row = QHBoxLayout()
        context_label = bind(QLabel(), "携带内容")
        self.context_caption = context_label
        context_label.setObjectName("muted")
        context_row.addWidget(context_label)
        self.use_task_cb = bind(QCheckBox(), "当前任务")
        self.use_task_cb.setChecked(True)
        bind(self.use_task_cb, "将当前工作步骤作为任务内容；取消后只使用输入内容", 'toolTip')
        context_row.addWidget(self.use_task_cb)
        self.use_task_list_cb = bind(QCheckBox(), "任务列表")
        self.use_task_list_cb.setChecked(True)
        bind(self.use_task_list_cb, "附带工作计划中的任务列表，供 AI 参考进度", 'toolTip')
        context_row.addWidget(self.use_task_list_cb)
        context_row.addStretch()
        # 技能/工具临时选择放「携带内容」行右端（同为「往本次 run 里带什么」，
        # 且给下方运行配置行腾出整行宽度——用户拍板配置一行放完）
        self._skills_btn = bind(QPushButton(), "技能 0 ▾")
        self._tools_btn = bind(QPushButton(), "工具 0 ▾")
        self._skills_btn.setObjectName("composerChoice")
        self._tools_btn.setObjectName("composerChoice")
        bind(self._skills_btn, "临时选择本次运行携带的技能（发送时读取，不写配置）", 'toolTip')
        bind(self._tools_btn, "临时选择本次运行允许的工具（发送时读取，不写配置）", 'toolTip')
        self._skills_btn.clicked.connect(lambda: self._show_run_picker(0))
        self._tools_btn.clicked.connect(lambda: self._show_run_picker(1))
        context_row.addWidget(self._skills_btn)
        context_row.addWidget(self._tools_btn)
        main_layout.addLayout(context_row)

        self.codegraph_cb = bind(QCheckBox(), "使用代码图谱（开发阶段）")
        bind(self.codegraph_cb, "仅影响本次 AI 执行；勾选后允许 AI 按需查询项目代码图谱，不修改项目配置。", 'toolTip')
        main_layout.addWidget(self.codegraph_cb)

        self._composer = QFrame()
        self._composer.setObjectName("composer")
        composer_layout = QVBoxLayout(self._composer)
        composer_layout.setContentsMargins(8, 8, 8, 8)
        service_row = QHBoxLayout()
        service_row.addWidget(bind(QLabel(), "AI 服务"))
        self._provider_combo = QComboBox()
        self._provider_combo.setObjectName("aiProviderChoice")
        bind(self._provider_combo, "AI 服务", 'accessibleName')
        from core.ai_module.providers import SPECS
        for name, spec in SPECS.items():
            self._provider_combo.addItem(spec.label, name)
        bind(self._provider_combo, "仅影响此窗口发送的任务；不同服务使用独立会话，关闭再打开保留本次选择。", 'toolTip')
        service_row.addWidget(self._provider_combo)
        self._model_refresh_btn = bind(QPushButton(), '刷新模型')
        self._model_refresh_btn.setObjectName('quietAction')
        bind(self._model_refresh_btn, '重新读取当前 AI 服务的模型列表，不发送对话请求', 'toolTip')
        self._model_refresh_btn.clicked.connect(self.model_refresh_requested.emit)
        service_row.addWidget(self._model_refresh_btn)
        service_row.addStretch()
        composer_layout.addLayout(service_row)
        self._model_status_label = QLabel()
        self._model_status_label.setObjectName('muted')
        self._model_status_label.setWordWrap(True)
        self._model_status_label.hide()
        composer_layout.addWidget(self._model_status_label)
        self._provider_note = bind(QLabel(), "沿用项目 AI 配置；此处选择不修改项目默认设置。")
        self._provider_note.setObjectName("muted")
        self._provider_note.setWordWrap(True)
        composer_layout.addWidget(self._provider_note)
        from ui.components.specification_card import specification_checkbox
        self.spec_review_cb = specification_checkbox(self)
        composer_layout.addWidget(self.spec_review_cb)
        self.ai_prompt = _PasteAwareTextEdit()
        self.ai_prompt.long_paste.connect(self.long_paste.emit)
        self.ai_prompt.setObjectName("aiInput")
        self.ai_prompt.setAcceptRichText(False)
        bind(self.ai_prompt, "这次需要做什么？\n\n例如：分析当前任务，先定位问题，再修改并验证。", 'placeholderText')
        self.ai_prompt.setMinimumHeight(160)
        self.ai_prompt.installEventFilter(self)
        composer_layout.addWidget(self.ai_prompt, 1)
        # 配置行：选项在上、名称标签在下（用户拍板「标签放下面，上下放，免得占空间」）——
        # 标签不占横向宽度，选项值再长也显示得下；作用说明仍由悬停提示提供。
        # 都是「发送时读取」的临时选择（get_run_options），不即时发信号、不写配置。
        choice_row = QHBoxLayout()
        choice_row.setSpacing(6)
        self._choice_groups = {}
        def add_choice(widget, caption):
            widget.setAccessibleName(caption)
            group = QWidget()
            self._choice_groups[widget] = group
            stack = QVBoxLayout(group)
            stack.setSpacing(2)
            stack.setContentsMargins(0, 0, 0, 0)
            if widget.minimumWidth() == widget.maximumWidth():
                stack.addWidget(widget, 0, Qt.AlignmentFlag.AlignHCenter)  # 定宽滑块居中
            else:
                stack.addWidget(widget)
            label = QLabel(caption)
            label.setObjectName("composerCaption")
            label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
            stack.addWidget(label)
            choice_row.addWidget(group, 3 if widget is self._model_combo else 1)
        self._model_combo = QComboBox()
        self._model_combo.setObjectName("aiModelChoice")
        # 最小宽而非固定宽：宽窗随内容伸展、窄窗向最小值压缩——给同行的「权限」按钮留位，
        # 且 550px 窗宽（含竖向滚动条）也不出现横向滚动（勿改回固定宽；
        # 最小值预算：本行全部最小宽之和须 ≤ 550 窗宽的可用宽度，见 scripts_verify_scroll_wrap）。
        self._model_combo.setMinimumWidth(76)
        self._model_combo.setEditable(False)
        self._model_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self._model_combo.setMinimumContentsLength(6)
        self._model_combo.addItem(tr("默认模型"), "")
        bind(self._model_combo, "选择当前 AI 服务的模型；仅临时生效，不修改项目配置", 'toolTip')
        bind(self._model_combo, "模型", 'accessibleName')
        self._model_combo.view().setMinimumWidth(240)
        self._model_combo.currentIndexChanged.connect(self._update_selected_model_tooltip)
        add_choice(self._model_combo, "模型")
        self._effort_slider = _TanghuluSlider()
        self._effort_slider.setFixedWidth(112)
        add_choice(self._effort_slider, "思考深度")
        self._preset_combo = QComboBox()
        self._preset_combo.setObjectName("composerChoice")
        self._preset_combo.setMinimumWidth(96)
        bind(self._preset_combo, "运行预设", 'accessibleName')
        self._preset_combo.addItem(tr("标准编码"), "claude_code")
        self._preset_combo.setItemData(
            0, "标准编码预设，仅本次运行生效，不修改项目配置",
            Qt.ItemDataRole.ToolTipRole)
        self._preset_combo.currentIndexChanged.connect(self._update_preset_tooltip)
        self._update_preset_tooltip()
        self._preset_combo.view().setMinimumWidth(240)
        self._preset_combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToContents)
        add_choice(self._preset_combo, "运行预设")
        self._thinking_combo = QComboBox()
        self._thinking_combo.setObjectName("composerChoice")
        self._thinking_combo.setMinimumWidth(72)
        bind(self._thinking_combo, "扩展思考", 'accessibleName')
        for label, value, tip in (
            ("随预设", "", "跟随运行预设；预设未设置时沿用项目配置。扩展思考是模式开关，深度是投入档位，两者独立。"),
            ("开启", True, "本次运行开启扩展思考：模型先在内部推理再作答，复杂任务质量更好；"
                              "思考 token 按输出计费，更慢更贵"),
            ("关闭", False, "本次不显式启用扩展思考；当前 SDK 映射不会强制禁用服务端默认思考，也不会清除已有预算。"),
        ):
            self._thinking_combo.addItem(label, value)
            self._thinking_combo.setItemData(
                self._thinking_combo.count() - 1, tip, Qt.ItemDataRole.ToolTipRole)
        self._thinking_combo.currentIndexChanged.connect(self._update_thinking_tooltip)
        self._update_thinking_tooltip()
        add_choice(self._thinking_combo, "扩展思考")
        # 权限模式（用户拍板「权限配置放到输入框里，弹出列表可多选，放下面免得占空间」，
        # 勿回退成主布局整行的「权限设置」按钮 + 内嵌展开卡）：按钮常驻配置行，
        # 多选浮层锚在按钮下方弹出；发送时经 get_selected_permission_mode 读取。
        self._perm_btn = bind(QPushButton(), "权限 ▾")
        self._perm_btn.setObjectName("composerChoice")
        bind(self._perm_btn, "权限模式", 'accessibleName')
        self._perm_btn.clicked.connect(self._show_perm_picker)
        add_choice(self._perm_btn, "权限模式")
        composer_layout.addLayout(choice_row)
        self._opencode_row = QWidget()
        native_options = QHBoxLayout(self._opencode_row)
        native_options.setContentsMargins(0, 0, 0, 0)
        native_options.addWidget(bind(QLabel(), '工作模式'))
        self._opencode_agent = QComboBox()
        self._opencode_agent.addItems(['build', 'plan'])
        native_options.addWidget(self._opencode_agent)
        native_options.addWidget(bind(QLabel(), '模型档位'))
        self._opencode_variant = QComboBox()
        self._opencode_variant.addItem(tr('服务默认'), '')
        native_options.addWidget(self._opencode_variant, 1)
        self._opencode_row.hide()
        composer_layout.addWidget(self._opencode_row)
        main_layout.addWidget(self._composer, 1)
        self.hint_label = bind(QLabel(), "Enter 发送  ·  Shift + Enter 换行  ·  / 打开命令")
        self.hint_label.setObjectName("muted")
        self.hint_label.setWordWrap(True)
        main_layout.addWidget(self.hint_label)

        # ===== 运行配置卡：技能/工具临时选择（对齐权限卡的折叠形态）=====
        self._config_toggle_btn = bind(QPushButton(), "运行配置  ›")
        self._config_toggle_btn.setObjectName("permissionToggle")
        self._config_toggle_btn.setCheckable(True)
        self._config_toggle_btn.toggled.connect(self._toggle_config_panel)
        self._config_toggle_btn.hide()
        self._config_frame = QFrame()
        self._config_frame.setObjectName("runConfigCard")
        config_layout = QVBoxLayout(self._config_frame)
        config_layout.setContentsMargins(12, 10, 12, 10)
        config_layout.setSpacing(8)
        self._skills_list = self._make_run_list("runSkillsList")
        self._tools_list = self._make_run_list("runToolsList")
        self._run_tabs = QTabWidget()
        self._run_tabs.addTab(
            self._build_run_list_page(
                self._skills_list, "勾选本次会话要注入的技能（临时生效，重启恢复默认）"),
            tr("技能"))
        self._run_tabs.addTab(
            self._build_run_list_page(
                self._tools_list, "勾选 = 自动放行该工具；全不选 = 回到默认白名单（临时生效）"),
            tr("工具"))
        self._skills_list.itemChanged.connect(lambda _item: self._emit_run_choices("skills"))
        self._tools_list.itemChanged.connect(lambda _item: self._emit_run_choices("tools"))
        config_layout.addWidget(self._run_tabs)
        reset_row = QHBoxLayout()
        reset_row.addStretch()
        self._run_reset_btn = bind(QPushButton(), "♻ 恢复默认")
        self._run_reset_btn.setObjectName("quietAction")
        bind(self._run_reset_btn, "清除技能/工具的临时选择，回到项目配置", 'toolTip')
        self._run_reset_btn.clicked.connect(self._on_run_reset)
        reset_row.addWidget(self._run_reset_btn)
        config_layout.addLayout(reset_row)
        self._config_frame.hide()
        self._run_popup = QWidget(self, Qt.WindowType.Popup)
        self._run_popup.setObjectName("runPicker")
        popup_layout = QVBoxLayout(self._run_popup)
        popup_layout.setContentsMargins(8, 8, 8, 8)
        popup_layout.addWidget(self._config_frame)
        self._picker_done_btn = bind(QPushButton(), "完成")
        self._picker_done_btn.clicked.connect(self._run_popup.hide)
        popup_layout.addWidget(self._picker_done_btn)
        self._update_config_caption()

        # 权限模式多选浮层：五档模式整行点击切换勾选（与技能/工具列表同款交互），
        # 可多选；默认勾 acceptEdits，发送时按 PERM_RANK 取最宽的一条。
        self._perm_defs = [
            ("default", "标准权限", False, "标准权限行为：白名单外的操作会弹卡片询问宿主"),
            ("acceptEdits", "自动接受编辑", True, "自动接受文件编辑（默认；执行更连贯）"),
            ("plan", "仅做规划", False, "只探索分析、不修改文件，适合先出方案再执行"),
            ("dontAsk", "仅允许已授权操作", False, "拒绝未预先批准的操作，且不再弹卡片询问"),
            ("bypassPermissions", "跳过权限检查", False, "跳过所有权限检查，风险自负，谨慎勾选"),
        ]
        self._perm_list = self._make_run_list("runPermList")
        for key, label, default, tip in self._perm_defs:
            item = QListWidgetItem(tr(label))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setData(Qt.ItemDataRole.UserRole, key)
            item.setData(Qt.ItemDataRole.ToolTipRole, tr(tip))
            item.setCheckState(Qt.CheckState.Checked if default else Qt.CheckState.Unchecked)
            self._perm_list.addItem(item)
        self._perm_list.itemChanged.connect(self._on_permission_changed)
        self._perm_popup = QWidget(self, Qt.WindowType.Popup)
        self._perm_popup.setObjectName("runPicker")
        perm_popup_layout = QVBoxLayout(self._perm_popup)
        perm_popup_layout.setContentsMargins(8, 8, 8, 8)
        perm_popup_layout.addWidget(self._build_run_list_page(
            self._perm_list, "可多选；同时勾选多条时按权限最宽的一条生效（发送时读取，不写配置）"))
        self._perm_done_btn = bind(QPushButton(), "完成")
        self._perm_done_btn.clicked.connect(self._perm_popup.hide)
        perm_popup_layout.addWidget(self._perm_done_btn)
        self._perm_popup.hide()
        self._update_perm_caption()
        language.changed.connect(self._retranslate_run_controls)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(6)
        self.clear_btn = bind(QPushButton(), "清空")
        self.clear_btn.clicked.connect(self.ai_prompt.clear)
        self.help_btn = bind(QPushButton(), "命令帮助")
        self.help_btn.clicked.connect(self._show_help)
        # 固定提示词：菜单里选一条，附加到输入内容末尾（已写的内容保留，可叠加多条）。
        # 取代旧的「示例提示」——只有一句，而且会覆盖已经输入的内容。按钮文字保持 3 个字：
        # 加上菜单自带的下拉箭头后与旧按钮同宽（72px），底部一行各状态下的最小宽度不变。
        self._quick_prompts = ()
        self._prompt_menu = QMenu(self)
        self._prompt_menu.setToolTipsVisible(True)
        self._prompt_menu.triggered.connect(self._on_quick_prompt)
        self.set_quick_prompts()
        self.prompt_btn = bind(QPushButton(), "提示词")
        self.prompt_btn.setMenu(self._prompt_menu)
        bind(self.prompt_btn, "固定提示词：选一条附加到当前输入内容后面，已写的内容保留。\n"
            "上半部分是场景（处理评审意见、按任务解决、中断后续做等），下半部分是附加要求，可以叠加在场景后面。", 'toolTip')
        for button in (self.clear_btn, self.help_btn, self.prompt_btn):
            button.setObjectName("quietAction")
            btn_layout.addWidget(button)
        btn_layout.addStretch()
        self.append_target = QComboBox()
        self.append_target.setMaximumWidth(180)
        bind(self.append_target, '选择追加任务所属的执行', 'toolTip')
        self.append_target.hide()
        btn_layout.addWidget(self.append_target)
        self.stop_btn = bind(QPushButton(), '⏹ 停止')
        self.stop_btn.setObjectName('quietAction')
        self.stop_btn.clicked.connect(self.stop_requested.emit)
        self.stop_btn.hide()
        btn_layout.addWidget(self.stop_btn)
        self.exec_btn = bind(QPushButton(), "发送  ↗")
        self.exec_btn.setObjectName("primaryAction")
        self.exec_btn.setMinimumWidth(96)
        bind(self.exec_btn, "发送 AI 请求 (Enter)", 'toolTip')
        self.exec_btn.clicked.connect(self._on_execute)
        btn_layout.addWidget(self.exec_btn)
        self.resize_grip = QSizeGrip(self)
        self.resize_grip.setVisible(self._floating)
        btn_layout.addWidget(self.resize_grip)
        if self._floating:
            main_layout.addLayout(btn_layout)
        else:
            # Keep Send reachable even when an embedded panel is made short.
            btn_layout.setContentsMargins(12, 4, 12, 6)
            layout.addLayout(btn_layout)

        # ===== 命令补全弹出框 =====
        self._cmd_popup = QListWidget(self)
        self._cmd_popup.setWindowFlags(Qt.WindowType.Popup)
        self._cmd_popup.setMaximumHeight(180)
        self._cmd_popup.setMaximumWidth(260)
        self._cmd_popup.itemClicked.connect(self._on_cmd_selected)
        self._cmd_popup.hide()
        self._cmd_list = [
            "/init", "/model", "/compact", "/clear", "/cost", "/memory", "/help"
        ]
        self._provider_combo.currentIndexChanged.connect(self._on_provider_changed)

    def _setup_style(self):
        from ui.widgets.theme import LIGHT, DARK
        t = DARK if QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128 else LIGHT
        icons = (Path(__file__).resolve().parent.parent / "assets").as_posix()
        self.setStyleSheet(f"""
            QWidget#mainWidget {{ background: {t.panel_bg}; border: 1px solid {t.card_border}; border-radius: 14px; }}
            QWidget#runPicker {{ background: {t.panel_bg}; border: 1px solid {t.card_border}; border-radius: 10px; }}
            QFrame#composer {{ background: {t.input_bg}; border: 1px solid {t.card_border}; border-radius: 10px; }}
            QComboBox {{ background: {t.panel_bg}; color: {t.text}; border: 1px solid {t.border}; border-radius: 5px; padding: 5px; }}
            QComboBox#aiModelChoice {{ font-size: 12px; min-height: 18px; }}
            QPushButton#composerChoice, QComboBox#composerChoice {{ background: transparent; color: {t.text_muted}; border: 1px solid transparent; border-radius: 6px; padding: 5px 7px; font-size: 12px; min-height: 18px; }}
            QPushButton#composerChoice:hover, QComboBox#composerChoice:hover, QComboBox#composerChoice:focus {{ background: {t.window_bg}; color: {t.text}; border-color: {t.card_border}; }}
            QComboBox#composerChoice QLineEdit {{ background: transparent; color: {t.text_muted}; border: none; padding: 0; }}
            QComboBox#composerChoice::drop-down {{ border: none; width: 16px; }}
            QSlider#effortSlider {{ background: transparent; border: none; min-height: 30px; max-height: 30px; }}
            QComboBox#composerChoice QAbstractItemView {{ background: {t.panel_bg}; color: {t.text}; selection-background-color: {t.accent}; selection-color: white; border: 1px solid {t.card_border}; padding: 4px; }}
            QLabel {{ color: {t.text}; background: transparent; border: none; font-size: 12px; }}
            QLabel#assistantTitle {{ font-size: 20px; font-weight: 600; }}
            QLabel#muted {{ color: {t.text_muted}; font-size: 12px; }}
            QLabel#composerCaption {{ color: {t.text_muted}; font-size: 11px; }}
            QLabel#sectionTitle {{ font-weight: 600; }}
            QFrame#sessionCard, QFrame#runConfigCard {{ background: {t.window_bg}; border: 1px solid {t.card_border}; border-radius: 10px; }}
            QTabWidget::pane {{ background: transparent; border: none; }}
            QTabBar::tab {{ background: transparent; color: {t.text_muted}; padding: 4px 12px; font-size: 12px; }}
            QTabBar::tab:selected {{ color: {t.accent}; }}
            QListWidget#runSkillsList, QListWidget#runToolsList, QListWidget#runPermList {{ background: transparent; border: none; color: {t.text}; font-size: 12px; outline: none; }}
            QListWidget#runSkillsList::indicator, QListWidget#runToolsList::indicator, QListWidget#runPermList::indicator {{ width: 18px; height: 18px; }}
            QListWidget#runSkillsList::indicator:unchecked, QListWidget#runToolsList::indicator:unchecked, QListWidget#runPermList::indicator:unchecked {{ image: url("{icons}/choice-unchecked.svg"); }}
            QListWidget#runSkillsList::indicator:checked, QListWidget#runToolsList::indicator:checked, QListWidget#runPermList::indicator:checked {{ image: url("{icons}/choice-checked.svg"); }}
            QTextEdit#aiInput {{ background: {t.input_bg}; color: {t.text}; border: none; padding: 4px; font-size: 14px; selection-background-color: {t.accent}; selection-color: white; }}
            QCheckBox {{ color: {t.text}; background: transparent; spacing: 7px; padding: 3px; font-size: 12px; }}
            QPushButton {{ background: {t.panel_bg}; color: {t.text}; border: 1px solid {t.card_border}; border-radius: 7px; padding: 8px 12px; font-size: 12px; }}
            QPushButton:hover {{ background: {t.window_bg}; border-color: {t.accent}; }}
            QPushButton:disabled {{ color: {t.text_muted}; background: {t.window_bg}; border-color: {t.card_border}; }}
            QPushButton#primaryAction {{ background: {t.accent}; color: white; border-color: {t.accent}; font-weight: 600; }}
            QPushButton#primaryAction:hover {{ background: {t.accent_hover}; }}
            QPushButton#quietAction, QPushButton#permissionToggle {{ background: transparent; border: none; color: {t.text_muted}; }}
            QPushButton#permissionToggle {{ text-align: left; padding: 4px 0; }}
            QPushButton#quietAction:hover, QPushButton#permissionToggle:hover {{ color: {t.accent}; }}
            QPushButton#windowControl, QPushButton#closeBtn {{ background: transparent; border: none; padding: 0; font-size: 20px; color: {t.text_muted}; }}
            QPushButton#closeBtn:hover {{ background: {t.badge_err_bg}; color: {t.badge_err_text}; }}
        """)
        self._fix_input_text_color()

    def _fix_input_text_color(self):
        from ui.widgets.theme import LIGHT, DARK
        t = DARK if QApplication.palette().color(QPalette.ColorRole.Window).lightness() < 128 else LIGHT
        pal = self.ai_prompt.palette()
        pal.setColor(QPalette.ColorRole.Text, QColor(t.text))
        pal.setColor(QPalette.ColorRole.Base, QColor(t.input_bg))
        pal.setColor(QPalette.ColorRole.PlaceholderText, QColor(t.placeholder))
        self.ai_prompt.setPalette(pal)
        self.ai_prompt.viewport().setPalette(pal)

    def showEvent(self, event):
        self._setup_style()
        super().showEvent(event)

    def eventFilter(self, obj, event):
        """拦截键盘事件"""
        if obj is self.ai_prompt:
            if event.type() == event.Type.KeyPress:
                key_event = event
                key = key_event.key()
                modifiers = key_event.modifiers()

                # 命令补全弹出框的导航
                if self._cmd_popup.isVisible():
                    if key == Qt.Key.Key_Down:
                        self._cmd_popup.setCurrentRow((self._cmd_popup.currentRow() + 1) % self._cmd_popup.count())
                        return True
                    if key == Qt.Key.Key_Up:
                        self._cmd_popup.setCurrentRow((self._cmd_popup.currentRow() - 1) % self._cmd_popup.count())
                        return True
                    if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                        item = self._cmd_popup.currentItem()
                        if item:
                            self._on_cmd_selected(item)
                        return True
                    if key == Qt.Key.Key_Escape:
                        self._cmd_popup.hide()
                        return True

                # Shift+Enter 换行（不拦截）
                if key == Qt.Key.Key_Return and modifiers == Qt.KeyboardModifier.ShiftModifier:
                    return super().eventFilter(obj, event)

                # Enter/Return 执行 AI
                if key in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
                    self._on_execute()
                    return True

                # Escape 关闭窗口
                if key == Qt.Key.Key_Escape:
                    self._on_close()
                    return True

            elif event.type() == event.Type.KeyRelease:
                # 检测 / 触发命令补全
                text = self.ai_prompt.toPlainText()
                cursor = self.ai_prompt.textCursor()
                pos = cursor.position()
                # 获取光标所在行
                lines_before = text[:pos].splitlines()
                current_line = lines_before[-1] if lines_before else ""
                if current_line.startswith("/") and len(current_line) >= 1 and not current_line.startswith("//"):
                    self._show_cmd_popup(current_line)
                else:
                    self._cmd_popup.hide()

        return super().eventFilter(obj, event)

    # ===== changeEvent：同步窗口状态 =====
    def changeEvent(self, event):
        """监听窗口状态变化（如通过任务栏恢复），同步最小化按钮状态"""
        if event.type() == event.Type.WindowStateChange:
            if self.windowState() == Qt.WindowState.WindowNoState:
                self._is_minimized = False
                self.min_btn.setText("−")
                bind(self.min_btn, "最小化", 'toolTip')
            elif self.windowState() & Qt.WindowState.WindowMinimized:
                self._is_minimized = True
                self.min_btn.setText("□")
                bind(self.min_btn, "恢复", 'toolTip')
        super().changeEvent(event)

    # ===== 鼠标事件（实现拖拽） =====
    def mousePressEvent(self, event):
        if self._floating and event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() == Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)
            event.accept()

    def mouseReleaseEvent(self, event):
        self._drag_pos = None

    # ===== 槽函数 =====
    def _on_execute(self):
        """发送后收起悬浮窗；之后可重新打开追加任务。"""
        text = self.ai_prompt.toPlainText().strip()
        if self.exec_btn.isEnabled() and (text or (not self._running and getattr(self, '_execution_target', ''))):
            self.ai_prompt.clear()
            self.execute_requested.emit(text)
            if self._floating:
                self._on_close()
            else:
                self.ai_prompt.setFocus()

    def set_append_targets(self, targets):
        selected = self.append_target.currentData()
        self.append_target.clear()
        for run_id, label in targets:
            self.append_target.addItem(label, run_id)
        index = self.append_target.findData(selected)
        self.append_target.setCurrentIndex(index if index >= 0 else len(targets) - 1)
        self.append_target.setVisible(len(targets) > 1)
        locked = bool(targets)
        for group in self._choice_groups.values():
            group.setEnabled(not locked)
        for widget in (self._provider_combo, self._model_refresh_btn, self._opencode_row,
                       self._skills_btn, self._tools_btn, self.codegraph_cb, self.spec_review_cb):
            widget.setEnabled(not locked)
        self.use_task_cb.setEnabled(not locked and not getattr(self, '_execution_target', ''))
        self.use_task_list_cb.setEnabled(not locked and not getattr(self, '_execution_target', ''))
        if locked:
            self._run_popup.hide()
            self._perm_popup.hide()
        self.hint_label.setText(tr('追加内容会在运行中发送给当前 AI；沿用所选执行的会话和配置。') if locked else
                                tr('Enter 发送  ·  Shift + Enter 换行  ·  / 打开命令'))

    def set_running(self, running):
        self._running = bool(running)
        self.stop_btn.setVisible(self._running)
        self.exec_btn.setText(tr('追加任务 ↗') if self._running else ('开始执行 ↗' if getattr(self, '_execution_target', '') else '发送 ↗'))
        self.exec_btn.setToolTip(tr('运行中发送追加内容，不中断当前任务') if self._running else tr('发送 AI 请求 (Enter)'))
        title = getattr(self, '_execution_target', '')
        self.subtitle.setText(tr('当前任务继续执行，可追加新的任务。') if self._running else
                              (f'即将执行：{title}' if title else '描述目标，让 AI 接着处理当前工作'))
        self.ai_prompt.setPlaceholderText(tr('输入追加任务，当前执行不会中断') if self._running else
            ('可补充本次执行要求（可留空）' if title else '这次需要做什么？\n\n例如：分析当前任务，先定位问题，再修改并验证。'))

    def set_execution_target(self, title: str = "") -> None:
        """围栏已有任务目标，输入框只补充要求，允许留空发送。"""
        self._execution_target = title
        self.subtitle.setText(f"即将执行：{title}" if title else tr("描述目标，让 AI 接着处理当前工作"))
        self.set_running(self._running)
        # 围栏自身提供目标和上下文，避免把无关步骤或整份计划混入每个节点。
        self.use_task_cb.setEnabled(not title)
        self.use_task_list_cb.setEnabled(not title)
        self.use_task_cb.setToolTip(tr("由围栏提供当前执行目标和任务正文") if title else
                                   tr("将当前工作步骤作为任务内容；取消后只使用输入内容"))
        self.use_task_list_cb.setToolTip(tr("由围栏提供节点任务，不附带整份任务列表") if title else
                                        tr("附带工作计划中的任务列表，供 AI 参考进度"))

    def set_codegraph_default(self, enabled: bool, scope: str = "") -> None:
        """同项目保留临时选择，换项目或配置默认值变化时重新初始化。"""
        configured = (scope, bool(enabled))
        if getattr(self, '_codegraph_default', None) != configured:
            self.codegraph_cb.setChecked(enabled)
            self._codegraph_default = configured

    # ===== 运行配置卡（技能/工具临时选择） =====

    def _show_run_picker(self, tab: int) -> None:
        """多选浮层只在完成或点击外部时关闭，勾选不会关闭。"""
        self._run_tabs.setCurrentIndex(tab)
        self._config_frame.show()
        available = self.screen().availableGeometry()
        self._run_popup.resize(min(460, available.width()), min(340, available.height()))
        anchor = self._skills_btn if tab == 0 else self._tools_btn
        pos = anchor.mapToGlobal(anchor.rect().bottomLeft())
        x = max(available.left(), min(pos.x(), available.right() - self._run_popup.width() + 1))
        y = pos.y()
        if y + self._run_popup.height() > available.bottom() + 1:
            y = anchor.mapToGlobal(QPoint(0, 0)).y() - self._run_popup.height()
        self._run_popup.move(x, max(available.top(), y))
        self._run_popup.show()

    def set_model_choices(self, model: str, models, effort: str) -> None:
        """刷新配置默认值，保留用户的临时选择。"""
        self._provider_models[self._provider] = self._selected_model()
        if self._configured_model is not None and self._configured_model != model:
            self._provider_models['claude'] = ''
        self._configured_model = model
        self._configured_models = list(models)
        self._rebuild_model_choices()
        default_effort = effort if self._provider == 'claude' else ''
        label = {"low": "Low", "medium": "Medium", "high": "High", "xhigh": "Extra high", "max": "Max"}.get(default_effort, default_effort)
        self._effort_slider.set_default_hint(label)

    def _selected_model(self):
        return self._model_combo.currentData() or ''

    def set_service_model_defaults(self, provider, model, effort, permission_mode=None):
        if permission_mode:
            self._provider_permission_defaults[provider] = permission_mode
            if provider == self._provider:
                self._restore_permissions()
        if provider == 'claude':
            return
        previous = self._service_model_defaults[provider]
        self._service_model_defaults[provider] = (model, effort)
        if previous[0] != model:
            self._provider_models[provider] = ''
        if provider == self._provider:
            self._effort_slider.set_default_hint(effort or 'Codex 默认')
            self._rebuild_model_choices()

    def _rebuild_model_choices(self):
        selected = self._provider_models[self._provider]
        codex_model = self._service_model_defaults.get(self._provider, ('', ''))[0]
        model = (self._configured_model or '默认模型') if self._provider == 'claude' else (codex_model or '默认')
        models = [self._configured_model, *self._configured_models] if self._provider == 'claude' else [codex_model]
        self._model_combo.blockSignals(True)
        self._model_combo.clear()
        self._model_combo.addItem(model, "")
        from core.ai_module.providers import SPECS
        tip = f"跟随项目配置：{model}" if self._provider == 'claude' or codex_model else f'沿用 {SPECS[self._provider].label} 默认模型；下拉列表来自当前服务模型目录。'
        self._model_combo.setItemData(0, tip, Qt.ItemDataRole.ToolTipRole)
        self._model_combo.setToolTip(tip)
        seen = set()
        for entry in self._model_catalogs[self._provider]:
            if entry.id in seen:
                continue
            seen.add(entry.id)
            self._model_combo.addItem(entry.label, entry.id)
            self._model_combo.setItemData(self._model_combo.count() - 1,
                entry.id + ('\n' + entry.description if entry.description else ''), Qt.ItemDataRole.ToolTipRole)
        for name in dict.fromkeys(models):
            if name and name not in seen:
                self._model_combo.addItem(name, name)
                seen.add(name)
        if selected not in seen:
            selected = ''
            self._provider_models[self._provider] = ''
        self._model_combo.setCurrentIndex(max(0, self._model_combo.findData(selected)))
        self._model_combo.blockSignals(False)
        self._update_selected_model_tooltip()
        self._sync_opencode_variants()

    def set_available_providers(self, names):
        # Packages can be added/removed between project configuration updates.
        previous = self._provider
        self._provider_combo.blockSignals(True)
        for index in reversed(range(self._provider_combo.count())):
            if self._provider_combo.itemData(index) not in SPECS:
                self._provider_combo.removeItem(index)
        for name, spec in SPECS.items():
            if self._provider_combo.findData(name) < 0:
                self._provider_combo.addItem(spec.label, name)
            self._provider_models.setdefault(name, '')
            self._provider_efforts.setdefault(name, '')
            self._service_model_defaults.setdefault(name, ('', ''))
            self._provider_permission_defaults.setdefault(name, 'acceptEdits')
            self._provider_permission_choices.setdefault(name, None)
            self._model_catalogs.setdefault(name, [])
            self._model_status.setdefault(name, ('', '', False))
        for index in range(self._provider_combo.count()):
            name = self._provider_combo.itemData(index)
            self._provider_combo.model().item(index).setEnabled(name in names)
        if previous not in names:
            self._provider_combo.setCurrentIndex(0)
        self._provider_combo.blockSignals(False)
        if self._provider_combo.currentData() != previous:
            self._on_provider_changed()

    def set_service_options(self, provider, options):
        if provider_family(provider) != 'opencode':
            return
        defaults = (options.get('agent', 'build'), options.get('variant', ''))
        if defaults != self._opencode_defaults:
            self._opencode_defaults = defaults
            self._opencode_agent.setCurrentText(defaults[0])
            self._sync_opencode_variants(defaults[1])

    def _sync_opencode_variants(self, selected=None):
        if provider_family(self._provider) != 'opencode':
            return
        selected = self._opencode_variant.currentData() if selected is None else selected
        model = self._selected_model() or self._service_model_defaults.get(self._provider, ('', ''))[0]
        variants = next((entry.variants for entry in self._model_catalogs[self._provider] if entry.id == model), ())
        self._opencode_variant.clear()
        self._opencode_variant.addItem(tr('服务默认'), '')
        for variant in variants:
            self._opencode_variant.addItem(variant, variant)
        if selected and not variants:
            self._opencode_variant.addItem(selected + '（已配置）', selected)
        self._opencode_variant.setCurrentIndex(max(0, self._opencode_variant.findData(selected)))

    def _update_selected_model_tooltip(self):
        combo = self._model_combo
        index = combo.currentIndex()
        combo.setToolTip(combo.itemData(index, Qt.ItemDataRole.ToolTipRole) or combo.currentText())
        self._sync_opencode_variants()

    def reset_model_catalog(self):
        self._opencode_defaults = None
        self._opencode_agent.setCurrentText('build')
        self._opencode_variant.clear()
        self._opencode_variant.addItem(tr('服务默认'), '')
        from core.ai_module.providers import SPECS
        self._model_catalogs = {name: [] for name in SPECS}
        self._model_status = {name: ('', '', False) for name in SPECS}
        self._provider_models = {name: '' for name in SPECS}
        self._rebuild_model_choices()

    def set_model_catalog(self, provider, choices):
        if provider == self._provider:
            self._provider_models[provider] = self._selected_model()
        self._model_catalogs[provider] = list(choices)
        text = '' if choices else '服务未返回模型；仍可使用默认或项目配置模型。'
        self._model_status[provider] = (text, '', False)
        if provider == self._provider:
            self._rebuild_model_choices()
            self._update_model_status()

    def set_model_catalog_loading(self, provider):
        self._model_status[provider] = ('正在读取模型列表…', '', True)
        if provider == self._provider:
            self._update_model_status()

    def set_model_catalog_error(self, provider, error):
        self._model_status[provider] = ('模型列表加载失败；可用默认模型，或点击“刷新模型”重试。', error, False)
        if provider == self._provider:
            self._update_model_status()

    def _update_model_status(self):
        text, detail, loading = self._model_status[self._provider]
        self._model_status_label.setText(text)
        self._model_status_label.setToolTip(detail)
        self._model_status_label.setVisible(bool(text))
        self._model_refresh_btn.setEnabled(not loading)

    def _on_provider_changed(self):
        self._provider_models[self._provider] = self._selected_model()
        self._provider_efforts[self._provider] = self._effort_slider.effort()
        self._provider = self._provider_combo.currentData()
        self._opencode_row.setVisible(provider_family(self._provider) == 'opencode')
        for control in (self._effort_slider, self._preset_combo, self._thinking_combo):
            self._choice_groups[control].setVisible(provider_family(self._provider) != 'opencode')
        self._restore_permissions()
        from core.ai_module.providers import SPECS
        claude = SPECS[self._provider].claude_options
        self._effort_slider.set_provider(self._provider)
        self._effort_slider.set_effort(self._provider_efforts[self._provider])
        self._effort_slider.setEnabled(provider_family(self._provider) != 'opencode')
        self._effort_slider.set_default_hint('' if not claude else '项目配置')
        self._rebuild_model_choices()
        self._update_model_status()
        self._cmd_popup.hide()
        self._preset_combo.setEnabled(claude)
        self._thinking_combo.setEnabled(claude)
        self._tools_btn.setEnabled(claude)
        self._run_tabs.setTabEnabled(1, claude)
        self.compress_session_btn.setEnabled(False)
        self.compress_session_btn.setToolTip(
            tr('生成交接摘要，确认后下次发送开启新会话；生成摘要会调用模型') if claude else
            tr('Codex 使用原生压缩：可在发送内容前加 /compact。'))
        if not claude:
            self._run_popup.hide()
        self._provider_note.setText(
            tr("沿用项目 AI 配置；此处选择不修改项目默认设置。") if claude else
            tr("先用 codex login 登录 ChatGPT；或在项目 AI 配置 → 环境中设置 API Key。\n"
            "使用独立会话和 Codex 模型；Claude 预设、预算及轮数限制不适用。"))
        bind(self._provider_note, "ChatGPT 需要已安装 Codex CLI；可先执行 codex login，或在项目环境配置 CODEX_API_KEY / OPENAI_API_KEY。"
            "找不到 CLI 时可配置 CODEX_CLI_PATH。原生工具由权限模式控制，推理强度通过思考深度选择。", 'toolTip')
        if provider_family(self._provider) == 'opencode':
            label = SPECS[self._provider].label
            self._provider_note.setText(label + '：使用独立会话；请在项目 AI 配置中设置模型供应商、网关和认证环境变量。')
            bind(self._provider_note, '需要对应服务已验证的 CLI。模型档位 variant、build/plan 和网关在该服务配置中选择。', 'toolTip')
            self.compress_session_btn.setToolTip('发送内容前加 /compact，执行 ' + label + ' 原生会话压缩。')
        self.provider_changed.emit(self._provider)

    def set_preset_choices(self, choices) -> None:
        """宿主推送预设清单 [(key, label, 说明)]（window_opened 时重推）。

        程序性重建保留用户已选预设；预设被删（找不到 data）则回默认项。
        """
        selected = self._preset_combo.currentData() or ""
        self._preset_combo.blockSignals(True)
        self._preset_combo.clear()
        self._preset_combo.addItem(tr("沿用项目"), "")
        self._preset_combo.setItemData(
            0, "本次运行沿用项目 AI 配置，不套用预设（临时选择，不写配置文件）",
            Qt.ItemDataRole.ToolTipRole)
        for key, label, note in choices or []:
            if not key:
                continue
            self._preset_combo.addItem(label, key)
            self._preset_combo.setItemData(
                self._preset_combo.count() - 1, f"{key}｜{note}", Qt.ItemDataRole.ToolTipRole)
        self._preset_combo.setCurrentIndex(max(0, self._preset_combo.findData(selected)))
        self._preset_combo.blockSignals(False)
        self._update_preset_tooltip()

    def _update_preset_tooltip(self) -> None:
        tip = self._preset_combo.currentData(Qt.ItemDataRole.ToolTipRole) or ""
        self._preset_combo.setToolTip(f"运行预设：{self._preset_combo.currentText()}\n{tip}\n"
                                     "预设批量覆盖模型、权限、工具或思考参数；单独选择的模型、深度、扩展思考优先。仅影响本次运行。")

    def _update_thinking_tooltip(self) -> None:
        tip = self._thinking_combo.currentData(Qt.ItemDataRole.ToolTipRole) or ""
        self._thinking_combo.setToolTip(f"扩展思考：{self._thinking_combo.currentText()}\n{tip}")

    def get_run_options(self) -> dict:
        options = {"provider": self._provider, "enable_code_analysis": self.codegraph_cb.isChecked(),
                   "spec_review_enabled": self.spec_review_cb.isChecked()}
        if provider_family(self._provider) == 'opencode':
            options[SPECS[self._provider].options_field] = {'agent': self._opencode_agent.currentText(), 'variant': self._opencode_variant.currentData() or ''}
        if self._provider_permission_choices[self._provider] is not None:
            options['permission_explicit'] = True
        model = self._selected_model()
        if model:
            options["model"] = model
        if self._effort_slider.effort() and provider_family(self._provider) != 'opencode':
            options["effort"] = self._effort_slider.effort()
        preset = self._preset_combo.currentData()
        if preset and self._provider == 'claude':
            options["preset"] = preset
        thinking = self._thinking_combo.currentData()
        # 默认项 data 是 ""（跟随配置）；True/False 才是显式开关
        if thinking is not None and thinking != "" and self._provider == 'claude':
            options["thinking"] = bool(thinking)
        return options

    def _toggle_config_panel(self, checked: bool) -> None:
        """展开/收起运行配置卡"""
        self._config_frame.setVisible(checked)
        self._update_config_caption()

    @staticmethod
    def _make_run_list(object_name: str) -> QListWidget:
        view = _RunChoiceList()
        view.setObjectName(object_name)
        view.setMinimumHeight(160)
        view.setVerticalScrollMode(QListWidget.ScrollMode.ScrollPerPixel)
        return view

    @staticmethod
    def _build_run_list_page(view: QListWidget, tip_text: str) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 4, 0, 0)
        layout.setSpacing(4)
        tip = bind(QLabel(), tip_text)
        tip.setObjectName("muted")
        tip.setWordWrap(True)
        layout.addWidget(tip)
        layout.addWidget(view)
        return page

    def set_run_choices(self, skills: list[str], skills_picked: list[str],
                        tools: list[str], tools_picked: list[str]) -> None:
        """宿主推送候选清单与当前生效勾选态（填充期间不发 applied 信号）。"""
        self._loading = True
        try:
            self._fill_run_list(self._skills_list, skills, skills_picked,
                                "（本项目未启用技能——可在「⚙️ AI 配置 → 技能」页配置）")
            self._fill_run_list(self._tools_list, tools, tools_picked,
                                "（无候选工具）")
        finally:
            self._loading = False
        self._update_config_caption()

    @staticmethod
    def _fill_run_list(view: QListWidget, names: list[str], picked: list[str],
                       empty_hint: str) -> None:
        picked_set = set(picked)
        names = list(dict.fromkeys(name for name in names if name))
        # 宿主在勾选信号里同步回推：原位更新，避免销毁正在派发鼠标事件的项，
        # 并保留滚动位置与键盘焦点。
        if names and names == [view.item(i).text() for i in range(view.count())]:
            for i, name in enumerate(names):
                view.item(i).setCheckState(
                    Qt.CheckState.Checked if name in picked_set else Qt.CheckState.Unchecked)
            return
        view.clear()
        for name in names:
            item = QListWidgetItem(name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if name in picked_set else Qt.CheckState.Unchecked)
            view.addItem(item)
        if not view.count():
            placeholder = QListWidgetItem(empty_hint)
            placeholder.setFlags(Qt.ItemFlag.NoItemFlags)  # 占位行：不可选不可勾
            view.addItem(placeholder)

    @staticmethod
    def _checked_items(view: QListWidget) -> list[str]:
        """当前勾选项（保持列表原序；占位行不可勾、天然排除）。"""
        return [
            view.item(i).text()
            for i in range(view.count())
            if view.item(i).flags() & Qt.ItemFlag.ItemIsUserCheckable
            and view.item(i).checkState() == Qt.CheckState.Checked
        ]

    def _emit_run_choices(self, kind: str) -> None:
        """用户勾选/取消即时生效（程序性填充由 _loading 守卫挡住）。"""
        if self._loading:
            return
        if kind == "skills":
            self.skills_applied.emit(self._checked_items(self._skills_list))
        else:
            self.tools_applied.emit(self._checked_items(self._tools_list))
        self._update_config_caption()

    def _on_run_reset(self) -> None:
        """恢复默认：两条清单都发 None；宿主清临时态并重推配置层勾选态。"""
        self.skills_applied.emit(None)
        self.tools_applied.emit(None)

    def _retranslate_run_controls(self):
        for row, title in enumerate(('技能', '工具')):
            self._run_tabs.setTabText(row, tr(title))
        blocked = self._perm_list.blockSignals(True)
        for row, (_, label, _, tip) in enumerate(self._perm_defs):
            item = self._perm_list.item(row)
            item.setText(tr(label))
            item.setToolTip(tr(tip))
        self._perm_list.blockSignals(blocked)
        self._update_perm_caption()
        self._update_config_caption()

    def _update_config_caption(self) -> None:
        skills = f"{tr('技能')} {len(self._checked_items(self._skills_list))}"
        tools = f"{tr('工具')} {len(self._checked_items(self._tools_list))}"
        self._skills_btn.setText(skills + " ▾")
        self._tools_btn.setText(tools + " ▾")
        arrow = "⌄" if self._config_toggle_btn.isChecked() else "›"
        self._config_toggle_btn.setText(f"{tr('运行配置')}  ·  {skills} ·  {tools}  {arrow}")

    def insert_at_cursor(self, text: str) -> None:
        """在输入框光标处插入文本（长粘贴落盘后的路径行回填）。"""
        cursor = self.ai_prompt.textCursor()
        cursor.insertText(text)
        self.ai_prompt.setTextCursor(cursor)

    def get_selected_permission_mode(self) -> str:
        """返回本次运行的权限模式（默认 acceptEdits）。

        多选浮层允许同时勾选多条（用户拍板「可以多选」）：SDK 的 permission_mode
        是单值，故按 PERM_RANK 宽松度取勾选中最宽的一条；全不勾回默认。
        """
        if self._provider_permission_choices[self._provider] is None:
            return self._provider_permission_defaults[self._provider]
        checked = set(self._checked_perm_keys())
        for key in reversed(PERM_RANK):
            if key in checked:
                return key
        return "acceptEdits"

    def _on_permission_changed(self, _item):
        self._provider_permission_choices[self._provider] = self._checked_perm_keys()
        self._update_perm_caption()

    def _restore_permissions(self):
        selected = self._provider_permission_choices[self._provider]
        if selected is None:
            default = self._provider_permission_defaults[self._provider]
            selected = [{'acceptAll': 'bypassPermissions', 'rejectAll': 'plan'}.get(default, default)]
        self._perm_list.blockSignals(True)
        for index in range(self._perm_list.count()):
            item = self._perm_list.item(index)
            item.setCheckState(Qt.CheckState.Checked if item.data(Qt.ItemDataRole.UserRole) in selected else Qt.CheckState.Unchecked)
        self._perm_list.blockSignals(False)
        self._update_perm_caption()

    def _checked_perm_keys(self) -> list[str]:
        """权限浮层当前勾选的模式键（保持列表原序）。"""
        return [
            self._perm_list.item(i).data(Qt.ItemDataRole.UserRole)
            for i in range(self._perm_list.count())
            if self._perm_list.item(i).checkState() == Qt.CheckState.Checked
        ]

    def _show_perm_picker(self) -> None:
        """权限多选浮层锚在「权限」按钮下方弹出（与技能/工具浮层同款定位）。"""
        available = self.screen().availableGeometry()
        self._perm_popup.resize(min(360, available.width()), min(300, available.height()))
        anchor = self._perm_btn
        pos = anchor.mapToGlobal(anchor.rect().bottomLeft())
        x = max(available.left(), min(pos.x(), available.right() - self._perm_popup.width() + 1))
        y = pos.y()
        if y + self._perm_popup.height() > available.bottom() + 1:
            y = anchor.mapToGlobal(QPoint(0, 0)).y() - self._perm_popup.height()
        self._perm_popup.move(x, max(available.top(), y))
        self._perm_popup.show()

    def _update_perm_caption(self) -> None:
        """标签在按钮下方，按钮显示当前生效模式。"""
        key = self.get_selected_permission_mode()
        self._perm_btn.setText(tr({"default": "询问", "acceptEdits": "接受编辑", "plan": "只读规划",
                                "dontAsk": "不询问", "bypassPermissions": "全部允许",
                                "acceptAll": "全部允许", "rejectAll": "全部拒绝"}.get(key, "默认")) + " ▾")
        label = next((label for mode, label, _, _ in self._perm_defs if mode == key), "自动接受编辑")
        self._perm_btn.setToolTip(tr('权限模式') + ': ' + tr(label) + '\n' +
            tr('可多选；同时勾选多条时按权限最宽的一条生效（发送时读取，不写配置）'))

    def is_use_task(self) -> bool:
        """返回是否使用当前任务步骤作为提示词核心（默认 True）"""
        return self.use_task_cb.isChecked()

    def is_use_task_list(self) -> bool:
        """返回是否把任务列表注入提示词（默认 True）"""
        return self.use_task_list_cb.isChecked()

    def _on_close(self):
        """关闭窗口"""
        if self._floating:
            self.hide()
            self.closed.emit()

    def closeEvent(self, event):
        event.ignore()
        self._on_close()

    def _toggle_minimize(self):
        """最小化/恢复窗口"""
        if self._is_minimized:
            self.showNormal()
            self._is_minimized = False
            self.min_btn.setText("−")
            bind(self.min_btn, "最小化", 'toolTip')
        else:
            self.showMinimized()
            self._is_minimized = True
            self.min_btn.setText("□")
            bind(self.min_btn, "恢复", 'toolTip')

    def _show_help(self):
        """显示帮助信息（与 /help 命令行为一致）"""
        # 帮助不应被当作围栏的补充提示启动执行。
        self._on_close()
        self.execute_requested.emit("/help")

    def set_text(self, text: str) -> None:
        """设置输入框文本"""
        self.ai_prompt.setPlainText(text)

    def get_text(self) -> str:
        """获取输入框文本"""
        return self.ai_prompt.toPlainText()

    def _show_cmd_popup(self, current_line: str) -> None:
        """显示命令补全弹出框"""
        # 确保信号连接到命令选择（已确认的 itemClicked 信号）
        try:
            self._cmd_popup.itemClicked.disconnect()
        except Exception:
            pass
        self._cmd_popup.itemClicked.connect(self._on_cmd_selected)

        self._cmd_popup.clear()
        prefix = current_line.lower()
        matched = [cmd for cmd in self._cmd_list if cmd.lower().startswith(prefix)]
        if not matched:
            self._cmd_popup.hide()
            return
        for cmd in matched:
            QListWidgetItem(cmd, self._cmd_popup)
        self._cmd_popup.setCurrentRow(0)
        # 定位弹出框到光标下方，确保不超出屏幕边界
        cursor = self.ai_prompt.textCursor()
        cursor_rect = self.ai_prompt.cursorRect(cursor)
        global_pos = self.ai_prompt.mapToGlobal(cursor_rect.bottomLeft())
        self._adjust_popup_position(global_pos, len(matched))
        self._cmd_popup.show()

    def _adjust_popup_position(self, global_pos: QPoint, item_count: int) -> None:
        """调整弹出框位置，确保不超出屏幕边界"""
        screen = QApplication.primaryScreen()
        if not screen:
            self._cmd_popup.move(global_pos)
            return
        screen_geo = screen.availableGeometry()
        popup_w = self._cmd_popup.maximumWidth()
        popup_h = min(item_count, 8) * 24 + 4
        x = global_pos.x()
        y = global_pos.y()
        # 右侧超出 → 向左偏移
        if x + popup_w > screen_geo.right():
            x = screen_geo.right() - popup_w
        # 底部超出 → 显示在光标上方
        if y + popup_h > screen_geo.bottom():
            y = global_pos.y() - popup_h - 20
        self._cmd_popup.move(x, y)

    def _on_cmd_selected(self, item: QListWidgetItem) -> None:
        """选择命令补全项：如果是 /model 则弹出模型选择，其它命令直接执行"""
        cmd = item.text()
        self._cmd_popup.hide()

        if cmd == "/model":
            # 清空编辑框并弹出模型选项
            self.ai_prompt.clear()
            self._show_model_submenu()
        elif cmd == "/help":
            self.ai_prompt.clear()
            self.execute_requested.emit("/help")
        elif cmd == "/clear":
            self.ai_prompt.clear()
            self.execute_requested.emit("/clear")
        elif cmd == "/init":
            self.ai_prompt.clear()
            self.execute_requested.emit("/init")
        elif cmd == "/compact":
            self.ai_prompt.clear()
            self.execute_requested.emit("/compact")
        elif cmd == "/cost":
            self.ai_prompt.clear()
            self.execute_requested.emit("/cost")
        elif cmd == "/memory":
            self.ai_prompt.clear()
            self.execute_requested.emit("/memory")
        else:
            # 普通命令，填入编辑框
            self.ai_prompt.setPlainText(cmd)
            self.ai_prompt.setFocus()

    def _show_model_submenu(self) -> None:
        """显示模型选择子菜单"""
        self._cmd_popup.clear()
        choices = [(self._model_combo.itemData(i), self._model_combo.itemText(i)) for i in range(self._model_combo.count())]
        for model_id, desc in choices:
            item = QListWidgetItem(f"{model_id}  {desc}", self._cmd_popup)
            item.setData(Qt.ItemDataRole.UserRole, model_id)
        self._cmd_popup.setCurrentRow(0)
        # 定位到编辑框下方，确保不超出屏幕边界
        cursor_rect = self.ai_prompt.cursorRect(self.ai_prompt.textCursor())
        global_pos = self.ai_prompt.mapToGlobal(cursor_rect.bottomLeft())
        self._adjust_popup_position(global_pos, len(choices))
        self._cmd_popup.show()
        # 断开所有连接，再连接模型选择槽
        try:
            self._cmd_popup.itemClicked.disconnect()
        except Exception:
            pass
        self._cmd_popup.itemClicked.connect(self._on_model_selected)

    def _on_model_selected(self, item: QListWidgetItem) -> None:
        """选择模型只更新临时配置，发送时再使用。"""
        model = item.data(Qt.ItemDataRole.UserRole)
        self._cmd_popup.hide()
        # 恢复命令补全连接
        try:
            self._cmd_popup.itemClicked.disconnect()
        except Exception:
            pass
        self._cmd_popup.itemClicked.connect(self._on_cmd_selected)
        # 与输入区模型选择器共用状态，不触发额外请求。
        index = self._model_combo.findData(model)
        if index >= 0:
            self._model_combo.setCurrentIndex(index)

    def set_quick_prompts(self, prompts=QUICK_PROMPTS) -> None:
        """重建「提示词」菜单。默认是通用清单；专项页面可换成自己的清单。"""
        self._quick_prompts = tuple(prompts)
        self._prompt_menu.clear()
        groups = prompt_groups(self._quick_prompts)
        previous = None
        for prompt in self._quick_prompts:
            if prompt.group != previous:
                if previous is not None:
                    self._prompt_menu.addSeparator()
                # 只有一组时不显示分组标题
                if len(groups) > 1:
                    self._prompt_menu.addSection(prompt.group)
                previous = prompt.group
            action = self._prompt_menu.addAction(prompt.label)
            action.setData(prompt.key)
            action.setToolTip(prompt.text)  # 悬停先看全文，再决定要不要附加
            # 带数据的菜单项默认得到中性圆点图标（ui.widgets.menu_icons），这里指定各自的图标
            action.setProperty("menuIconKind", prompt.icon)

    def _on_quick_prompt(self, action) -> None:
        prompt = next((item for item in self._quick_prompts if item.key == action.data()), None)
        if prompt is not None:
            self.append_prompt(prompt.text)

    def append_prompt(self, text: str) -> None:
        """把一段固定提示词附加到输入内容末尾：已写的内容原样保留，空行隔开。

        同一条已经在输入内容里就不再重复附加；输入框为空时直接写入。
        """
        current = self.get_text()
        if text in current:
            return
        cursor = self.ai_prompt.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        if current.strip():
            # 结尾已有空行就不再补，凑够恰好一个空行
            cursor.insertText("" if current.endswith("\n\n") else "\n" if current.endswith("\n") else "\n\n")
        cursor.insertText(text)
        self.ai_prompt.setTextCursor(cursor)
        self.ai_prompt.setFocus()


class FloatingAIWindow(AIComposer):
    """Floating shell for the same composer used by embedded AI pages."""
    def __init__(self, parent=None):
        super().__init__(parent, floating=True)
