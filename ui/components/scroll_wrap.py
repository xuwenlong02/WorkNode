"""可复用「内容包进垂直滚动区」：窗口过小出垂直滚动条，控件高度不被动拉伸/压扁。

屏幕/对话框的 ``_setup_ui``/``_init_ui`` 里，把原本直接铺在 ``self`` 上的
``QVBoxLayout(self)`` 改为建到 ``content``，最后用本模块包一层滚动区：

    content = QWidget()
    layout = QVBoxLayout(content)
    # ...原有控件/布局照搬，控件 objectName、信号不变...
    outer = QVBoxLayout(self)
    outer.setContentsMargins(0, 0, 0, 0)
    outer.addWidget(wrap_scroll(content), 1)

窗口够大 → 内容填满视口（承托项照常展开）；窗口过小 → 控件保持固有最小高度，
出现垂直滚动条，不再把负空间压到每一个控件上变形。水平滚动条关闭，只出垂直。
"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QScrollArea, QWidget, QVBoxLayout


def wrap_scroll(content: QWidget, *,
                vbar: Qt.ScrollBarPolicy = Qt.ScrollBarPolicy.ScrollBarAsNeeded) -> QScrollArea:
    """把内容 widget 包进垂直滚动区，返回可直接 ``addWidget(x, 1)`` 的 QScrollArea。"""
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)          # 内容宽高跟随视口（够大时填满）
    scroll.setWidget(content)
    scroll.setVerticalScrollBarPolicy(vbar)  # 过小自动出垂直滚动条
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
    scroll.setFrameShape(QScrollArea.Shape.NoFrame)
    return scroll


def scrolled_panel(content: QWidget) -> QWidget:
    """把内容 widget 包进滚动区，再套一层 QWidget，便于直接作为屏幕 self 的内容。"""
    outer = QWidget()
    ov = QVBoxLayout(outer)
    ov.setContentsMargins(0, 0, 0, 0)
    ov.addWidget(wrap_scroll(content), 1)
    return outer
