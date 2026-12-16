# -*- coding: utf-8 -*-
"""技能源码页 — 源码/渲染双模式 + 脏标记 + 保存/应用。

对齐 ``plugin_insert_dialog`` 的双预览惯例：源码页是可编辑 QPlainTextEdit
（默认页，构造零 WebEngine），渲染页是真正的 ``MarkdownPreview``、经
``preview_factory`` 注入点**惰性创建**（离屏测试传 Fake 工厂防 WebEngine）。
切换按钮显示**目标视图**；渲染页只在可见时才喂内容（源码模式逐键不重渲）。

信号：
- ``edited(str)``：源码被用户改动（``set_source`` 装载时不发）；str = 当前全文。
- ``save_requested()``：「💾 保存」——面板落盘成功后调 ``mark_saved()`` 清脏。
- ``apply_requested()``：「✅ 应用」——草稿条目才有意义，面板控制可见性。
"""
from ui.i18n import tr
from PyQt6.QtCore import pyqtSignal
from ui.widgets.buttons import set_primary
from ui.widgets.qt import (
    QHBoxLayout, QLabel, QPlainTextEdit, QPushButton, QStackedWidget,
    QVBoxLayout, QWidget,
)

_BTN_MIN_H = 32


def _default_preview():
    """真渲染页的默认工厂（惰性 import：模块加载零 WebEngine 依赖）。"""
    from ui.widgets.markdown_preview import MarkdownPreview
    return MarkdownPreview()


class SkillSourceView(QWidget):
    """技能源码的编辑/渲染双模式视图（纯展示组件，落盘归面板）。"""

    edited = pyqtSignal(str)
    save_requested = pyqtSignal()
    apply_requested = pyqtSignal()

    def __init__(self, parent=None, preview_factory=None):
        super().__init__(parent)
        self._preview_factory = preview_factory or _default_preview
        self._render_page = None          # 惰性：首次切渲染页才经工厂创建
        self._render_placeholder = QWidget()
        self._loading = False
        self._baseline = ''               # 最近一次装载/保存的文本（脏判定基准）
        self._document_path = ''

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(8)

        head = QHBoxLayout()
        self.dirty_label = QLabel('')
        self.dirty_label.setStyleSheet('color: #d97706;')
        head.addWidget(self.dirty_label)
        head.addStretch()
        self.toggle_btn = QPushButton(tr('👁 渲染'))
        self.toggle_btn.setMinimumHeight(_BTN_MIN_H)
        self.toggle_btn.setToolTip(tr('在源码与渲染视图之间切换'))
        self.toggle_btn.clicked.connect(self._toggle_mode)
        head.addWidget(self.toggle_btn)
        self.apply_btn = QPushButton(tr('✅ 应用'))
        self.apply_btn.setMinimumHeight(_BTN_MIN_H)
        self.apply_btn.setVisible(False)
        self.apply_btn.clicked.connect(self.apply_requested.emit)
        head.addWidget(self.apply_btn)
        self.save_btn = QPushButton(tr('💾 保存'))
        self.save_btn.setMinimumHeight(_BTN_MIN_H)
        set_primary(self.save_btn)
        self.save_btn.clicked.connect(self.save_requested.emit)
        head.addWidget(self.save_btn)
        root.addLayout(head)

        # 双页：0 = 源码（可编辑，构造零 WebEngine）/ 1 = 渲染（惰性创建）
        self.stack = QStackedWidget()
        self.source_edit = QPlainTextEdit()
        self.source_edit.setStyleSheet('font-family: Consolas, monospace;')
        self.source_edit.textChanged.connect(self._on_text_changed)
        self.stack.addWidget(self.source_edit)
        self.stack.addWidget(self._render_placeholder)
        root.addWidget(self.stack, 1)

    # ---- 公共接口 ----

    def set_source(self, text: str) -> None:
        """装载技能文本（清脏标记；不触发 edited）。"""
        self._loading = True
        self._baseline = text or ''
        self.source_edit.setPlainText(self._baseline)
        self._loading = False
        self._refresh_dirty()
        self._push_render()

    def source_text(self) -> str:
        """当前源码全文（含未保存改动）。"""
        return self.source_edit.toPlainText()

    def set_document_path(self, path):
        self._document_path = path
        if self._render_page is not None:
            from ui.document_links import set_preview_document
            set_preview_document(self._render_page, path)

    def is_dirty(self) -> bool:
        return self.source_edit.toPlainText() != self._baseline

    def mark_saved(self) -> None:
        """面板落盘成功后调用：把基准推进到当前文本、清脏标记。"""
        self._baseline = self.source_edit.toPlainText()
        self._refresh_dirty()

    def set_apply_visible(self, visible: bool) -> None:
        """「✅ 应用」按钮（草稿条目 = 应用草稿建目录；已存在技能隐藏）。"""
        self.apply_btn.setVisible(visible)

    # ---- 内部 ----

    def _on_text_changed(self) -> None:
        if self._loading:
            return
        self._refresh_dirty()
        self.edited.emit(self.source_edit.toPlainText())

    def _refresh_dirty(self) -> None:
        self.dirty_label.setText(tr('● 未保存') if self.is_dirty() else '')

    def _toggle_mode(self) -> None:
        """源码 ↔ 渲染切换（渲染页**惰性**创建：首次切过去才经工厂建真件）。"""
        if self.stack.currentIndex() == 0:
            self._ensure_render_page()
            # 先切页再喂内容——_push_render 以「渲染页可见」为前提
            self.stack.setCurrentIndex(1)
            self._push_render()
            self.toggle_btn.setText(tr('📝 源码'))
        else:
            self.stack.setCurrentIndex(0)
            self.toggle_btn.setText(tr('👁 渲染'))

    def _ensure_render_page(self) -> None:
        """把占位页换成真渲染页（MarkdownPreview）；已建过则复用不重建。"""
        if self._render_page is not None:
            return
        page = self._preview_factory()
        from ui.document_links import bind_preview_links
        bind_preview_links(page)
        from ui.document_links import set_preview_document
        set_preview_document(page, self._document_path)
        idx = self.stack.indexOf(self._render_placeholder)
        self.stack.removeWidget(self._render_placeholder)
        self._render_placeholder.deleteLater()
        self._render_placeholder = None
        self.stack.insertWidget(idx, page)
        self._render_page = page

    def _push_render(self) -> None:
        """把当前源码喂给渲染页（仅渲染页可见时才喂，源码模式逐键不重渲）。"""
        if self._render_page is None or self.stack.currentIndex() != 1:
            return
        self._render_page.set_markdown(self.source_edit.toPlainText())
