"""项目 Tab 内容容器（ProjectWorkTab）——每项目 Tab 内「📋 任务 / 💻 代码」切换。

「代码开发」独立页合并进「开始工作」后，每个项目 Tab 的内容 = 本容器：
顶部细条右对齐两颗互斥胶囊按钮（任务/代码，默认任务）+ QStackedWidget
（page 0 = StartWorkPanel 任务视图；page 1 = EditorPanel 代码视图——编辑器
仍由 MainWindow 惰性创建后经 set_editor 挂入，构造时只是占位 QWidget）。

纯 UI 零业务（勿越界）：
- 不碰输出 Dock 门控——任务/代码两视图输出区都可见（门控只看
  「开始工作页 ∧ 项目 Tab」，见 MainWindow._output_area_visible）；
- 不碰 workspace 激活——Tab 切换仍由 MainWindow._on_tab_changed 驱动，
  本容器只是内容承载（`_workspace` 属性由 MainWindow 注入）。
样式走 theme.py 的 #workViewBar / #workViewPill 选择器。
"""

from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

VIEW_TASK = "task"
VIEW_CODE = "code"
_VIEWS = (VIEW_TASK, VIEW_CODE)


class ProjectWorkTab(QWidget):
    """项目 Tab 容器：任务/代码切换条 + 双页 stack（默认任务视图）。"""

    view_changed = pyqtSignal(str)

    def __init__(self, task_widget: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._task_widget = task_widget
        self._editor: QWidget | None = None
        self._editor_placeholder: QWidget | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # ---- 顶部切换条：右对齐两颗互斥胶囊 ----
        bar = QWidget()
        bar.setObjectName("workViewBar")
        bar_layout = QHBoxLayout(bar)
        bar_layout.setContentsMargins(8, 2, 8, 2)
        bar_layout.addStretch(1)
        self._task_btn = QPushButton("📋 任务")
        self._task_btn.setObjectName("workViewPill")
        self._task_btn.setCheckable(True)
        self._task_btn.setToolTip("任务视图（工作计划 / 步骤 / AI 协助）")
        self._code_btn = QPushButton("💻 代码")
        self._code_btn.setObjectName("workViewPill")
        self._code_btn.setCheckable(True)
        self._code_btn.setToolTip("代码视图（本项目文件树 + 编辑器）")
        group = QButtonGroup(self)
        group.setExclusive(True)
        group.addButton(self._task_btn, 0)
        group.addButton(self._code_btn, 1)
        bar_layout.addWidget(self._task_btn)
        bar_layout.addWidget(self._code_btn)

        # ---- 双页 stack：0 = 任务（构造即有）；1 = 代码（编辑器惰性挂入）----
        self._stack = QStackedWidget()
        self._stack.addWidget(self._task_widget)
        self._editor_placeholder = QWidget()
        self._stack.addWidget(self._editor_placeholder)

        # 默认任务视图；切换（用户点选或 set_view 编程化）统一走 _task_btn
        # 的 toggled——单一驱动路径，两条来源行为一致
        self._task_btn.setChecked(True)
        self._stack.setCurrentIndex(0)
        self._task_btn.toggled.connect(self._on_task_toggled)

        layout.addWidget(bar)
        layout.addWidget(self._stack, 1)

    # ---- 对外 API ----

    def set_editor(self, editor: QWidget) -> None:
        """挂入代码编辑器（替换占位页；重复挂同一编辑器是幂等 no-op）。"""
        if editor is None or editor is self._editor:
            return
        was_code = self._stack.currentIndex() == 1
        if self._editor_placeholder is not None:
            self._stack.removeWidget(self._editor_placeholder)
            self._editor_placeholder.deleteLater()
            self._editor_placeholder = None
        self._editor = editor
        self._stack.addWidget(editor)
        if was_code:
            self._stack.setCurrentWidget(editor)

    def editor(self) -> QWidget | None:
        return self._editor

    def task_widget(self) -> QWidget:
        return self._task_widget

    def set_view(self, view: str) -> None:
        """切换视图（"task" | "code"）；未知值忽略。编程化切换同样发 view_changed。

        驱动**目标侧**按钮 setChecked(True)：互斥组里已选中按钮的
        setChecked(False) 会被 Qt 静默拒绝（exclusive 语义——组内必须有一颗
        选中），翻面必须从目标侧「选中」发起，组自动取消另一颗 →
        _on_task_toggled 单一驱动点照常生效（编程切换与用户点选同源）。
        """
        if view not in _VIEWS:
            return
        (self._task_btn if view == VIEW_TASK else self._code_btn).setChecked(True)

    def view(self) -> str:
        return VIEW_TASK if self._stack.currentIndex() == 0 else VIEW_CODE

    # ---- 内部 ----

    def _on_task_toggled(self, checked: bool) -> None:
        """互斥组唯一驱动点：任务按钮选中态决定 stack 页与 view_changed。"""
        if checked:
            self._stack.setCurrentIndex(0)
            self.view_changed.emit(VIEW_TASK)
        else:
            self._stack.setCurrentIndex(1)
            self.view_changed.emit(VIEW_CODE)
