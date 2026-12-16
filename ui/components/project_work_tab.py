"""项目 Tab 内容容器（ProjectWorkTab）——在笔记、文件和插件页面之间切换。

「代码开发」独立页合并进「开始工作」后，每个项目 Tab 的内容 = 本容器：
顶部复用任务页项目栏：扫描项目、AI 配置与任务/代码切换同一行 + QStackedWidget
（page 0 = StartWorkPanel 任务视图；page 1 = EditorPanel 代码视图——编辑器
仍由 MainWindow 惰性创建后经 set_editor 挂入，构造时只是占位 QWidget）。
其余页面由项目栏插件提供，首次打开才构建内容。

纯 UI 零业务（勿越界）：
- 不碰输出 Dock 门控——任务/代码两视图输出区都可见（门控只看
  「开始工作页 ∧ 项目 Tab」，见 MainWindow._output_area_visible）；
- 不碰 workspace 激活——Tab 切换仍由 MainWindow._on_tab_changed 驱动，
  本容器只是内容承载（`_workspace` 属性由 MainWindow 注入）。
样式走 theme.py 的 #workViewBar / #workViewPill 选择器。
"""

from ui.i18n import bind
from PyQt6.QtCore import pyqtSignal
from ui.widgets.qt import (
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
    """共享项目栏与页栈，默认显示笔记。"""

    view_changed = pyqtSignal(str)

    def __init__(self, task_widget: QWidget, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._task_widget = task_widget
        self._editor: QWidget | None = None
        self._editor_placeholder: QWidget | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 复用任务页的项目栏，让项目操作和视图切换在两种模式下始终同一行。
        bar = getattr(task_widget, "project_header", None)
        if bar is not None:
            original_parent = bar.parentWidget()
            if original_parent is not None and original_parent.layout() is not None:
                original_parent.layout().removeWidget(bar)
            bar.setParent(self)
            bar_layout = bar.layout()
        else:
            # 独立构造时（例如轻量测试）仍提供完整的切换栏。
            bar = QWidget(self)
            bar.setObjectName("workViewBar")
            bar_layout = QHBoxLayout(bar)
            bar_layout.setContentsMargins(8, 2, 8, 2)
            bar_layout.addStretch(1)
        self._switch_btn = QPushButton(self)
        self._switch_btn.setObjectName("workViewPill")
        self._switch_btn.clicked.connect(self._toggle_view)
        bar_layout.addWidget(self._switch_btn)
        self._bar_layout = bar_layout
        self._plugin_pages = {}
        self._return_view = VIEW_TASK

        # ---- 双页 stack：0 = 任务（构造即有）；1 = 代码（编辑器惰性挂入）----
        self._stack = QStackedWidget()
        self._stack.addWidget(self._task_widget)
        self._editor_placeholder = QWidget()
        self._stack.addWidget(self._editor_placeholder)

        # 默认任务视图；按钮显示可切换到的目标视图。
        self._stack.setCurrentIndex(0)
        self._update_switch_button()

        layout.addWidget(bar)
        layout.addWidget(self._stack, 1)
        plugins = getattr(task_widget, 'project_plugins', None)
        if plugins is not None:
            plugins.attach_views(self)

    # ---- 对外 API ----

    def set_plugin_pages(self, pages):
        """Keep installed pages and their drafts alive across unrelated plugin changes."""
        wanted = {'plugin:' + page.spec.id: page for page in pages}
        for key, (page, button) in list(self._plugin_pages.items()):
            if wanted.get(key) is page:
                continue
            if self._stack.currentWidget() is page:
                self.set_view(self._return_view)
            self._stack.removeWidget(page)
            self._bar_layout.removeWidget(button)
            button.hide()
            button.deleteLater()
            del self._plugin_pages[key]
        for key, page in wanted.items():
            if key not in self._plugin_pages:
                button = bind(QPushButton(), page.spec.icon + ' ' + page.spec.name)
                button.setObjectName('workViewPill')
                button.setProperty('worknodePluginId', page.spec.id)
                button.setCheckable(True)
                bind(button, page.spec.description, 'toolTip')
                button.clicked.connect(lambda checked, target=key: self.set_view(target if checked else self._return_view))
                self._stack.addWidget(page)
                self._plugin_pages[key] = page, button
            self._bar_layout.addWidget(self._plugin_pages[key][1])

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
        self._stack.insertWidget(1, editor)
        if was_code:
            self._stack.setCurrentWidget(editor)

    def editor(self) -> QWidget | None:
        return self._editor

    def task_widget(self) -> QWidget:
        return self._task_widget

    def set_view(self, view: str) -> None:
        """Switch by stable view ID, independently of translated button captions."""
        current = self.view()
        if view == current or (view not in _VIEWS and view not in self._plugin_pages):
            return
        if current in self._plugin_pages:
            self._plugin_pages[current][0].on_leave()
        else:
            self._return_view = current
        if view in _VIEWS:
            self._stack.setCurrentIndex(_VIEWS.index(view))
        else:
            page, _ = self._plugin_pages[view]
            self._stack.setCurrentWidget(page)
            page.on_show()
        for key, (_, button) in self._plugin_pages.items():
            button.setChecked(key == view)
        self._update_switch_button()
        self.view_changed.emit(view)

    def view(self) -> str:
        page = self._stack.currentWidget()
        if page is self._task_widget:
            return VIEW_TASK
        if page is self._editor or page is self._editor_placeholder:
            return VIEW_CODE
        return 'plugin:' + page.spec.id

    # ---- 内部 ----

    def _toggle_view(self) -> None:
        self.set_view(VIEW_CODE if self.view() == VIEW_TASK else VIEW_TASK)

    def _update_switch_button(self) -> None:
        if self.view() == VIEW_TASK:
            bind(self._switch_btn, "📂 文件")
            bind(self._switch_btn, "浏览和编辑当前工作空间的文件", 'toolTip')
        else:
            bind(self._switch_btn, "📝 笔记")
            bind(self._switch_btn, "回到笔记、任务与可执行经验", 'toolTip')
