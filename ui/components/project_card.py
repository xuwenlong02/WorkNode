"""首页项目卡片（纯展示控件，零读盘、零硬编码色）。

「项目」页改「首页」后项目列表以卡片呈现（用户需求原话「项目列表改成项目
卡片。写上名称、开始日期、结束日期、token总量、会话轮数等等」；2026-09
改版聚焦信息层级：图标差异化 + 状态徽章 + 真进度条 + 弱化数字）。数据由
``core.project.project_stats.gather_stats`` 预先聚合好传入；本控件只排版：

- 矩阵卡片固定尺寸（``CARD_WIDTH``/``CARD_HEIGHT``）：宽只保证「标题行
  30 个字不换行」（30 字 × 16px 标题字号 + 图标列 + 边距），固定常量与
  QSS 字体 polish 时机解耦（曾按 ``sizeHint`` 算行高，构造时 QSS 的 16px
  标题字体尚未生效、行高偏小，正是「标题放不下」的根因）；
- 左列：首字母图标（名称第一个字符转大写 → ``#projectCardIcon`` 徕标，固定
  宽、沿整卡高度拉伸、独占一列；**底色 = 每项目稳定渐变**
  （``theme.project_icon_stylesheet``，crc32 按项目名散列），中文等无大小
  写的字符原样作字形）；
- 右列信息四行（信息分层，数字退到背景层）：① 头行 = 标题（加粗大字）+
  右端**状态徽章**（``project_status`` 六态：运行中/报错/阻塞/进行中/
  已完成/空闲）；② 时间行「最近更新 X前」（``relative_time`` 相对时间）；
  ③ 进度行 = 真进度条（``#projectCardBar``，6px 圆角细条）+ ``d/total``
  小字（无顶级步骤时整行隐藏）；④ 统计行（token/会话/运行，muted 小字）。
- 统计行右侧可显示「子项目（数量）」入口；数量由 Picker 传入，卡片只发送打开菜单请求。
- 轻投影：``QGraphicsDropShadowEffect``（QSS 不支持 box-shadow）；颜色用
  数值 rgba，控件内**不出现任何十六进制色值**。
- ``update_state`` 供 Picker 的 5s 运行态轮询就地刷新（徽章/进度/时间），
  不重建卡片、不打回滚动。

配色全走主题 objectName（``#projectCard`` 系列，见 ui/theme.py 与 CLAUDE.md
#11）。单击整卡 = 打开项目（``clicked`` 信号由 Picker 接到
``open_project_requested``）。
"""

from PyQt6.QtCore import QPoint, Qt, pyqtSignal
from PyQt6.QtGui import QColor
from PyQt6.QtWidgets import (
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QSizePolicy,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from core.project.project_stats import ProjectStats, humanize_tokens, project_status, relative_time
from ui.theme import project_icon_stylesheet

# 卡片固定尺寸（Picker 的 gridSize / item sizeHint 用同构常量，见
# ui/project_picker.py）：
# - 宽 = 矩阵优先（用户拍板「要矩阵排列，不要列表」）：2 列 + 列间隙 12
#   必须塞进 1440 宽窗口的首页视口（左导航 300 + 边距后 ≈1100px）——
#   2×520+12=1052 稳容；标题行容 ~26 字（520-100 图标列/边距 = 420px ÷16，
#   超长截断）。原 588 宽在 1440 窗口只容一列、矩阵退化成列表（用户报过
#   「第二列一个都没显示」）；
# - 高 = 头行(标题+徽章) + 时间行 + 进度行 + 统计行 + 边距（改版四行
#   内容 ≈128px，150 容得下且留呼吸感）。
CARD_WIDTH = 520
CARD_HEIGHT = 150

# 状态徽章文案 / QSS 属性值（st 属性分流配色，色值在 ui/theme.py）
BADGE_TEXT = {
    "running": "🟢 运行中",
    "error": "🟠 报错",
    "blocked": "⛔ 阻塞",
    "in_progress": "🔵 进行中",
    "done": "🟢 已完成",
    "idle": "⚪ 空闲",
}
BADGE_ST = {
    "running": "ok",
    "error": "err",
    "blocked": "warn",
    "in_progress": "info",
    "done": "ok",
    "idle": "idle",
}


class ProjectCard(QWidget):
    """矩阵卡片（挂在 QListWidget IconMode 网格的 itemWidget 上）。"""

    # 单击整卡打开项目（Picker 侧闭包携带项目名）
    clicked = pyqtSignal()
    subprojects_requested = pyqtSignal(QPoint)

    def __init__(
        self,
        name: str,
        stats: ProjectStats,
        running: bool = False,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self._name = str(name or "")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        # 让 QSS :hover 对普通 QWidget 可靠触发重绘
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setObjectName("projectCard")
        # 矩阵卡片固定尺寸（用户拍板）：宽只保证标题行 30 字不换行——固定
        # 常量不随 QSS 字体 polish 时机漂移，标题行不再被挤
        self.setFixedWidth(CARD_WIDTH)
        self.setMinimumHeight(CARD_HEIGHT)

        # 轻投影（QSS 不支持 box-shadow）：低模糊 + 近似贴地偏移，数十张卡
        # 的开销可接受；暗色主题下近不可见、层次由 card_border 承担
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(20)
        shadow.setOffset(0, 2)
        shadow.setColor(QColor(0, 0, 0, 30))
        self.setGraphicsEffect(shadow)

        root = QHBoxLayout(self)
        root.setContentsMargins(16, 18, 16, 18)
        root.setSpacing(12)

        # 左列：首字母图标独占一列，固定宽、沿整卡高度拉伸；底色 = 每项目
        # 稳定渐变（内联样式，色值在 theme.project_icon_stylesheet）
        icon = QLabel(self._name[:1].upper() or "·")
        icon.setObjectName("projectCardIcon")
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setFixedWidth(56)
        icon.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Expanding)
        icon.setStyleSheet(project_icon_stylesheet(self._name))
        root.addWidget(icon)

        # 右列四行：头行(标题+徽章) / 时间 / 进度 / 统计（数字弱化到 muted）
        body = QVBoxLayout()
        body.setSpacing(6)

        # ① 头行：标题加粗大字（stretch）+ 右端状态徽章 pill
        head = QHBoxLayout()
        title = QLabel(self._name)
        title.setObjectName("projectCardTitle")
        head.addWidget(title, 1)
        self._badge = QLabel("")
        self._badge.setObjectName("projectCardBadge")
        head.addWidget(self._badge)
        body.addLayout(head)

        # ② 时间行：最近更新 X前（相对时间；usage 与 last_run 取新者）
        self._time = QLabel("")
        self._time.setObjectName("projectCardStats")
        body.addWidget(self._time)

        # ③ 进度行：真进度条（6px 细条）+ d/total 小字；无顶级步骤整行隐藏
        self._progress_row = QWidget()
        progress_layout = QHBoxLayout(self._progress_row)
        progress_layout.setContentsMargins(0, 0, 0, 0)
        progress_layout.setSpacing(8)
        self._bar = QProgressBar()
        self._bar.setObjectName("projectCardBar")
        self._bar.setTextVisible(False)
        self._bar.setFixedHeight(6)
        progress_layout.addWidget(self._bar, 1)
        self._progress = QLabel("")
        self._progress.setObjectName("projectCardProgress")
        progress_layout.addWidget(self._progress)
        body.addWidget(self._progress_row)

        # ④ 统计行（token / 会话 / 运行；muted 小字，数字退到背景层）
        self._nums = QLabel(
            f"💰 {humanize_tokens(stats.total_tokens)} tokens"
            f" · 🧵 会话 {stats.sessions}"
            f" · ▶ 运行 {stats.runs}"
        )
        self._nums.setObjectName("projectCardStats")
        footer = QHBoxLayout()
        footer.addWidget(self._nums, 1)
        self._subprojects_button = QToolButton()
        self._subprojects_button.setObjectName("projectSubprojects")
        self._subprojects_button.setCursor(Qt.CursorShape.PointingHandCursor)
        self._subprojects_button.setToolTip("直接打开子项目，无需先进入主项目")
        self._subprojects_button.clicked.connect(self._request_subprojects)
        footer.addWidget(self._subprojects_button)
        body.addLayout(footer)
        self.set_subproject_count(0)

        root.addLayout(body, 1)

        self.update_state(stats, running)

    def set_subproject_count(self, count: int, *, failed: bool = False) -> None:
        self._subprojects_button.setText(f"子项目（{count}） ▾" if not failed else "子项目（读取失败） ▾")
        self._subprojects_button.setVisible(count > 0 or failed)

    def _request_subprojects(self) -> None:
        button = self._subprojects_button
        self.subprojects_requested.emit(button.mapToGlobal(QPoint(0, button.height())))

    def update_state(self, stats: ProjectStats, running: bool = False) -> None:
        """就地刷新徽章/进度/时间（Picker 的 5s 运行态轮询调用）。

        只改既有控件的文本与属性，不重建卡片、不打回滚动位置；徽章配色走
        QSS 的 ``[st="…"]`` 属性选择器，属性变了要 unpolish/polish 才重染。
        """
        st = project_status(stats, running)
        self._badge.setText(BADGE_TEXT[st])
        self._badge.setProperty("st", BADGE_ST[st])
        self._badge.style().unpolish(self._badge)
        self._badge.style().polish(self._badge)

        total = int(stats.steps_total)
        self._progress_row.setVisible(total > 0)
        self._bar.setRange(0, max(total, 1))
        self._bar.setValue(int(stats.steps_done))
        self._progress.setText(f"{stats.steps_done}/{total}")

        # usage 落盘与 last_run 落盘同为定长时间串，字典序即时间序
        latest = max(filter(None, (stats.last_ts, stats.last_run_ts)), default="")
        self._time.setText(f"最近更新 {relative_time(latest)}")

        self._nums.setText(
            f"💰 {humanize_tokens(stats.total_tokens)} tokens"
            f" · 🧵 会话 {stats.sessions}"
            f" · ▶ 运行 {stats.runs}"
        )

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802（Qt 命名）
        """左键松开在卡内 → 整卡单击打开（对齐「单击直接打开」的拍板）。"""
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.pos()):
            self.clicked.emit()
        super().mouseReleaseEvent(event)
