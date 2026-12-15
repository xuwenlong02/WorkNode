"""上下文编辑 —— 可复用的策展控件 + 独立编辑对话框。

「开始工作」的「🧭 上下文」按钮/``/context-mirror`` 现在打开多标签的
``ui/context_mirror_dialog.py``，其「✏️ 编辑上下文」标签内嵌 ``CuratedEditorWidget``；
本文件同时保留独立的 ``ContextEditorDialog``（纯粹编辑入口，两个都可增删改上下文）。

可编辑段落：项目规格 / 技能列表 / 经验教训 / 继承结论 / 本次范围文件 / 附加清单报告。
两种生效语义：「永久保存」→ ``CuratedContext.save()`` 落盘 ``context.json``；
「本次生效(临时)」→ 仅存会话内存。均发出 ``applied(ctx, permanent)``。

纯 QtWidgets，零 WebEngine。
"""

from __future__ import annotations

from ui.i18n import tr
from ui.widgets.qt import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QLineEdit, QListWidget, QPushButton, QCheckBox, QScrollArea, QWidget,
)
from PyQt6.QtCore import pyqtSignal

from core.context_mirror.curated import CuratedContext


class _StringListGroup(QWidget):
    """一条可增、可删、可清空的字符串列表编辑行（以 QListWidget 为唯一真源）。"""

    def __init__(self, title: str, placeholder: str = "", parent=None):
        super().__init__(parent)

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(4)

        self._title = QLabel(title)
        self._title.setStyleSheet("font-weight: bold;")
        lay.addWidget(self._title)

        self._list = QListWidget()
        self._list.setMaximumHeight(96)
        lay.addWidget(self._list)

        row = QHBoxLayout()
        row.setSpacing(4)
        self._edit = QLineEdit()
        self._edit.setPlaceholderText(placeholder)
        row.addWidget(self._edit)

        add_btn = QPushButton("＋")
        add_btn.setToolTip(tr("添加"))
        add_btn.setFixedWidth(32)
        add_btn.clicked.connect(self._on_add)
        row.addWidget(add_btn)

        del_btn = QPushButton("－")
        del_btn.setToolTip(tr("删除选中"))
        del_btn.setFixedWidth(32)
        del_btn.clicked.connect(self._on_del)
        row.addWidget(del_btn)

        clear_btn = QPushButton(tr("清空"))
        clear_btn.setFixedWidth(48)
        clear_btn.clicked.connect(self._list.clear)
        row.addWidget(clear_btn)

        lay.addLayout(row)

    def _on_add(self) -> None:
        text = self._edit.text().strip()
        if not text:
            return
        existing = {self._list.item(i).text() for i in range(self._list.count())}
        if text not in existing:
            self._list.addItem(text)
        self._edit.clear()

    def _on_del(self) -> None:
        for item in self._list.selectedItems():
            self._list.takeItem(self._list.row(item))

    def set_items(self, items: list[str]) -> None:
        self._list.clear()
        for it in items or []:
            self._list.addItem(it)

    def value(self) -> list[str]:
        return [
            self._list.item(i).text().strip()
            for i in range(self._list.count())
            if self._list.item(i).text().strip()
        ]


class CuratedEditorWidget(QWidget):
    """可嵌入任意父容器的上下文策展表单（不含确定/取消按钮）。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._curated: CuratedContext | None = None
        self._defaults: dict = {}

        form = QVBoxLayout(self)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(10)

        # 项目规格
        form.addWidget(QLabel(tr("📐 本次补充规格（不能放宽 AI 配置中的项目固定约束）")))
        self._spec_edit = QTextEdit()
        self._spec_edit.setAcceptRichText(False)
        self._spec_edit.setStyleSheet("font-family: Consolas, monospace; font-size: 13px;")
        self._spec_edit.setMinimumHeight(72)
        form.addWidget(self._spec_edit)

        # 技能
        self._skills = _StringListGroup("🛠️ 技能（注入的【技能定义】）", "技能名，如 test-analysis")
        form.addWidget(self._skills)

        # 经验教训
        self._lessons = _StringListGroup("📚 本地经验教训（不发送给 AI）", "仅供本地 lesson 插件使用")
        self._lessons.setEnabled(False)
        form.addWidget(self._lessons)

        # 继承结论
        form.addWidget(QLabel(tr("📄 继承结论（新会话携带的旧结论，仅供背景参考）")))
        self._inherit_edit = QTextEdit()
        self._inherit_edit.setAcceptRichText(False)
        self._inherit_edit.setStyleSheet("font-family: Consolas, monospace; font-size: 13px;")
        self._inherit_edit.setMinimumHeight(72)
        form.addWidget(self._inherit_edit)

        # 本次范围文件
        self._in_scope = _StringListGroup(
            "🎯 本次范围文件（AI 应重点读取的源码，相对项目路径）",
            "如 core/ai_module/config.py",
        )
        form.addWidget(self._in_scope)

        # 附加清单报告
        self._include_report = QCheckBox(tr("把「上下文清单」报告附在 AI 系统提示词里"))
        self._include_report.setChecked(True)
        form.addWidget(self._include_report)

        form.addStretch()

    def set_context(self, curated: CuratedContext | None, defaults: dict) -> None:
        """用现有 curated（非 None 字段优先）或自动推导 defaults 预填。"""
        self._curated = curated
        self._defaults = defaults
        self._spec_edit.setPlainText(self._pick("project_spec", ""))
        self._skills.set_items(self._pick("skills", []) or [])
        self._lessons.set_items(self._pick("lessons", []) or [])
        self._inherit_edit.setPlainText(self._pick("inherited_context", ""))
        self._in_scope.set_items(self._pick("in_scope_files", []) or [])
        self._include_report.setChecked(bool(self._pick("include_report", True)))

    def reset_from_source(self) -> None:
        """丢弃现有 curated，完全用自动推导 defaults。"""
        self._curated = None
        self.set_context(None, self._defaults)

    def collect(self) -> CuratedContext:
        project_dir = self._defaults.get("project_dir", "")
        return CuratedContext(
            project_dir=project_dir,
            project_spec=self._spec_edit.toPlainText().strip(),
            skills=self._skills.value(),
            lessons=self._lessons.value(),
            inherited_context=self._inherit_edit.toPlainText().strip(),
            in_scope_files=self._in_scope.value(),
            include_report=self._include_report.isChecked(),
        )

    def _pick(self, key: str, default):
        if self._curated is not None:
            val = getattr(self._curated, key, None)
        else:
            val = None
        if val is None:
            val = self._defaults.get(key, default)
        return val


class ContextEditorDialog(QDialog):
    """独立的上下文编辑对话框。"""

    applied = pyqtSignal(object, bool)  # (CuratedContext, permanent)

    def __init__(self, curated: CuratedContext | None, defaults: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle(tr("🧭 上下文清单编辑（自行之明）"))
        self.resize(620, 680)

        self._edited: CuratedContext | None = curated
        self._permanent: bool = False

        root = QVBoxLayout(self)

        hint = QLabel(
            tr("这里显示「本次 AI 将拥有的上下文」。修改后：\n"
            "· 【本次生效】只影响本次会话（重启丢失）\n"
            "· 【永久保存】写入 <项目>/.worknode/context.json（AI 每次都会优先读它）\n"
            "留空 = 从源码重新推导；删空 = 注入时不带该项。")
        )
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #666; font-size: 12px;")
        root.addWidget(hint)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self._form = CuratedEditorWidget()
        scroll.setWidget(self._form)
        root.addWidget(scroll, 1)

        # 底部按钮
        btn_row = QHBoxLayout()
        btn_row.setSpacing(8)

        reset_btn = QPushButton(tr("🔄 从源重新提取"))
        reset_btn.setToolTip(tr("丢弃当前编辑，重新用自动推导值填充"))
        reset_btn.clicked.connect(self._form.reset_from_source)
        btn_row.addWidget(reset_btn)

        btn_row.addStretch()

        cancel_btn = QPushButton(tr("关闭"))
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(cancel_btn)

        temp_btn = QPushButton(tr("▶ 本次生效(临时)"))
        temp_btn.setToolTip(tr("只影响本次会话，不落盘"))
        temp_btn.clicked.connect(lambda: self._finish(False))
        btn_row.addWidget(temp_btn)

        save_btn = QPushButton(tr("💾 永久保存"))
        save_btn.setStyleSheet("background-color: #3498db; color: white; padding: 4px 12px;")
        save_btn.clicked.connect(lambda: self._finish(True))
        btn_row.addWidget(save_btn)

        root.addLayout(btn_row)

        self._form.set_context(curated, defaults)

    def _finish(self, permanent: bool) -> None:
        self._edited = self._form.collect()
        self._permanent = permanent
        self.applied.emit(self._edited, permanent)
        self.accept()

    def result_context(self) -> CuratedContext | None:
        return self._edited
