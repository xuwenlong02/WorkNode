# -*- coding: utf-8 -*-
"""可用技能多选对话框 — 一次勾选/取消多个技能（本次会话临时生效）。

开始工作页右键「📋 技能列表」与项目 Tab「💻 代码」视图动作条「📚 可用技能」
按钮**共用**：
右键子菜单时代一次只能勾一个（QMenu 点完即收），用户要求改成**多选后一次
应用**。语义不变——临时覆盖 ``StartWorkPanel._temp_skills``（内存态、不落盘、
重启即恢复，唯一读取点仍是 ``_skills_for_run``），完整配置仍在
「⚙️ AI 配置 → 技能」页。

纯 UI 控件（对齐 AIAssistant 的分工）：确认结果经 ``applied`` 信号交给宿主，
业务落在 ``ui/start_work.py: _on_skills_picker_applied``。
"""

from __future__ import annotations

from typing import Callable

from PyQt6.QtCore import Qt, QSize, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QFontMetrics, QPalette
from PyQt6.QtWidgets import (
    QDialog, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton,
    QVBoxLayout, QLineEdit, QAbstractItemView, QStyledItemDelegate, QStyleOptionViewItem, QStyle,
)


class _SkillDelegate(QStyledItemDelegate):
    """保留原生复选框与键盘操作，在名称下绘制简述。"""

    def paint(self, painter, option, index):
        description = index.data(Qt.ItemDataRole.UserRole)
        if description is None:
            return super().paint(painter, option, index)
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        title = opt.text
        style = opt.widget.style()
        rect = style.subElementRect(QStyle.SubElement.SE_ItemViewItemText, opt, opt.widget)
        opt.text = ""
        style.drawControl(QStyle.ControlElement.CE_ItemViewItem, opt, painter, opt.widget)
        painter.save()
        font = QFont(opt.font)
        font.setBold(True)
        painter.setFont(font)
        metrics = QFontMetrics(font)
        title_rect = rect.adjusted(4, 5, -4, 0)
        title_rect.setHeight(metrics.height())
        selected = opt.state & QStyle.StateFlag.State_Selected
        painter.setPen(opt.palette.color(QPalette.ColorRole.HighlightedText if selected else QPalette.ColorRole.Text))
        painter.drawText(title_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
                         metrics.elidedText(title, Qt.TextElideMode.ElideRight, title_rect.width()))
        font.setBold(False)
        if font.pointSizeF() > 0:
            font.setPointSizeF(max(8, font.pointSizeF() - 1))
        else:
            font.setPixelSize(max(10, font.pixelSize() - 2))
        painter.setFont(font)
        painter.setPen(QColor("#aaaaaa") if opt.palette.color(QPalette.ColorRole.Base).lightness() < 128
                       else QColor("#777777"))
        desc_rect = rect.adjusted(4, 5 + metrics.height() + 4, -4, -3)
        painter.drawText(desc_rect, Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop,
                         QFontMetrics(font).elidedText(description, Qt.TextElideMode.ElideRight, desc_rect.width()))
        painter.restore()


class SkillsPickerDialog(QDialog):
    """勾选本次会话要注入的技能（可一次勾选/取消多个）。

    Args:
        skills: 候选清单（本项目已配置技能；刚取消勾选的仍在列表里可再勾回）。
        picked: 当前实际生效的技能（决定初始勾选态 = ``_skills_for_run()``）。
        on_edit: 「⚙️ 在 AI 配置中编辑…」回调（跳 AI 配置技能页）；None 置灰。

    Signals:
        applied: 「确定」发 ``list[str]``（勾选项，保持列表原序）；
        「♻ 恢复默认」发 ``None``（清除临时覆盖，回到配置层）；
        「取消」/ Esc 不发。
    """

    applied = pyqtSignal(object)

    def __init__(self, parent, skills: list[str], picked: list[str],
                 on_edit: Callable[[], None] | None = None,
                 descriptions: dict[str, str] | None = None):
        super().__init__(parent)
        self.setWindowTitle("可用技能（本次会话临时选择）")
        self.setMinimumSize(560, 440)
        self.resize(680, 580)
        self.setSizeGripEnabled(True)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)

        title = QLabel("选择本次会话的技能")
        title.setStyleSheet("font-size: 20px; font-weight: 600;")
        layout.addWidget(title)

        tip = QLabel(
            "从已配置的技能中选择，应用后用于本次会话的后续 AI 调用。\n"
            "不会修改 AI 配置或步骤正文，重启后恢复默认。")
        tip.setWordWrap(True)
        layout.addWidget(tip)

        self._search = QLineEdit()
        self._search.setPlaceholderText("搜索技能名称…")
        self._search.setClearButtonEnabled(True)
        self._search.setMinimumHeight(36)
        layout.addWidget(self._search)

        # 工具行：全选/全不选（多选的核心诉求）+ 跳 AI 配置（对齐旧子菜单首项）
        tools = QHBoxLayout()
        tools.setSpacing(8)
        select_all_btn = QPushButton("全选")
        select_all_btn.setToolTip("勾选列表里的全部技能")
        select_all_btn.clicked.connect(lambda: self._set_all_checked(True))
        tools.addWidget(select_all_btn)
        select_none_btn = QPushButton("全不选")
        select_none_btn.setToolTip("清空勾选（本次运行不注入任何技能）")
        select_none_btn.clicked.connect(lambda: self._set_all_checked(False))
        tools.addWidget(select_none_btn)
        tools.addStretch()
        edit_btn = QPushButton("⚙️ 在 AI 配置中编辑…")
        edit_btn.setToolTip("打开 AI 配置的技能页（永久配置，区别于本对话框的临时选择）")
        if on_edit is None:
            edit_btn.setEnabled(False)
        else:
            # 零参语义：clicked 会带 checked，默认参数吃掉它
            def edit_config():
                self.reject()
                on_edit()
            edit_btn.clicked.connect(edit_config)
        tools.addWidget(edit_btn)
        layout.addLayout(tools)

        self._list = QListWidget()
        self._list.setObjectName("sessionSkillsList")
        from ui.components.skill_copy import attach_skill_list_copy
        attach_skill_list_copy(self._list)
        self._list.setItemDelegate(_SkillDelegate(self._list))
        self._list.setSpacing(5)
        self._list.setUniformItemSizes(True)
        self._list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self._list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self._list.setStyleSheet(
            "QListWidget#sessionSkillsList { padding: 6px; border-radius: 8px; }"
            "QListWidget#sessionSkillsList::item { padding: 8px 12px; border-radius: 6px; }"
            "QListWidget#sessionSkillsList::indicator { width: 18px; height: 18px; }"
        )
        picked_set = set(picked)
        for name in dict.fromkeys(skills):
            item = QListWidgetItem(name)
            description = " ".join(str((descriptions or {}).get(name) or "暂无描述").split())
            item.setData(Qt.ItemDataRole.UserRole, description)
            item.setSizeHint(QSize(0, max(72, self._list.fontMetrics().height() * 2 + 32)))
            item.setToolTip(f"{name}\n{description}")
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked if name in picked_set
                else Qt.CheckState.Unchecked)
            self._list.addItem(item)
        if not skills:
            empty = QListWidgetItem("（本项目未启用技能——可在「⚙️ AI 配置 → 技能」页配置）")
            empty.setFlags(Qt.ItemFlag.NoItemFlags)  # 占位行：不可选不可勾
            self._list.addItem(empty)
        layout.addWidget(self._list, 1)
        self._summary = QLabel()
        layout.addWidget(self._summary)
        self._search.textChanged.connect(self._filter_skills)
        self._list.itemChanged.connect(self._update_summary)
        self._update_summary()

        # 底部按钮行：恢复默认 | 取消/确定（确定 = 默认按钮，Enter 直接应用）
        btns = QHBoxLayout()
        reset_btn = QPushButton("♻ 恢复默认")
        reset_btn.setToolTip("清除临时选择，回到项目配置/上下文清单里的技能列表")
        reset_btn.clicked.connect(self._on_reset)
        btns.addWidget(reset_btn)
        btns.addStretch()
        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(self.reject)
        btns.addWidget(cancel_btn)
        ok_btn = QPushButton("确定")
        ok_btn.setObjectName("primary")
        ok_btn.setDefault(True)
        ok_btn.clicked.connect(self._on_ok)
        btns.addWidget(ok_btn)
        layout.addLayout(btns)
        for button in self.findChildren(QPushButton):
            button.setMinimumHeight(32)
            button.setAutoDefault(False)
        ok_btn.setDefault(True)

    # ---- 公共接口 ----

    def checked_skills(self) -> list[str]:
        """当前勾选的技能名（保持列表原序）。"""
        return [
            self._list.item(i).text()
            for i in range(self._list.count())
            if self._list.item(i).checkState() == Qt.CheckState.Checked
        ]

    # ---- 内部 ----

    def _filter_skills(self, query: str) -> None:
        query = query.strip().casefold()
        for i in range(self._list.count()):
            item = self._list.item(i)
            item.setHidden(bool(query) and query not in item.text().casefold())
        self._update_summary()

    def _update_summary(self) -> None:
        items = [self._list.item(i) for i in range(self._list.count())
                 if self._list.item(i).flags() & Qt.ItemFlag.ItemIsUserCheckable]
        visible = sum(not item.isHidden() for item in items)
        self._summary.setText(
            f"已选 {len(self.checked_skills())} / {len(items)} 项"
            + (f"　·　匹配 {visible} 项" if self._search.text().strip() else "")
        )

    def _set_all_checked(self, checked: bool) -> None:
        """全选/全不选（只动可勾选行，占位行不动）。"""
        state = Qt.CheckState.Checked if checked else Qt.CheckState.Unchecked
        self._list.blockSignals(True)
        for i in range(self._list.count()):
            item = self._list.item(i)
            if item.flags() & Qt.ItemFlag.ItemIsUserCheckable:
                item.setCheckState(state)
        self._list.blockSignals(False)
        self._update_summary()

    def _on_ok(self) -> None:
        """确定：发勾选清单（一次应用全部改动）。"""
        self.applied.emit(self.checked_skills())
        self.accept()

    def _on_reset(self) -> None:
        """恢复默认：发 None（清除临时覆盖，宿主回退配置层）。"""
        self.applied.emit(None)
        self.accept()
