"""SKILL 管理界面"""

import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget,
    QListWidgetItem, QLabel, QSplitter, QMessageBox,
)
from PyQt6.QtCore import Qt

from models.data_models import SkillInfo
from core.ai_module.skill_manager import (
    load_skill_list, save_skill_list, get_skill_content,
    find_skill_by_name,
)
from config.settings import load_settings
from ui.markdown_preview import MarkdownPreview


class SkillManagerPanel(QWidget):
    """SKILL 管理界面

    AI 输出独立于「开始工作」的 AI 输出：本面板自带底部 AI 输出区
    （self.skill_ai_output），AI 分析流式输出直接进这里，不经过主窗口的
    AI 输出 Dock，也不写入任何项目的 ai_out.md。
    """

    def __init__(self, parent=None, main_window=None):
        super().__init__(parent)
        self._skills: list[SkillInfo] = []
        self._current_skill: SkillInfo | None = None
        # MainWindow 由构造注入（多项目并行后不再用 activeWindow() 爬取——
        # 悬浮 AI 窗口激活时 activeWindow() 会拿错窗口）
        self._main_window = main_window
        self._setup_ui()

    def _setup_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)

        # 顶部工具栏
        top_layout = QHBoxLayout()

        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self._refresh_skills)
        top_layout.addWidget(refresh_btn)

        self.analyze_btn = QPushButton("🤖 AI 分析")
        self.analyze_btn.clicked.connect(self._ai_analyze)
        top_layout.addWidget(self.analyze_btn)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # 垂直分割器：上方 = 现有「SKILL 列表 | 详情预览」，下方 = 独立 AI 输出区
        main_splitter = QSplitter(Qt.Orientation.Vertical)

        # 中间分割器（列表 + 详情）
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # 左侧 SKILL 列表
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.addWidget(QLabel("SKILL 列表（子目录名 = 技能名）"))

        self.skill_list = QListWidget()
        self.skill_list.currentRowChanged.connect(self._on_skill_selected)
        left_layout.addWidget(self.skill_list)
        splitter.addWidget(left_widget)

        # 右侧详情 - 使用 MarkdownPreview 显示 AI 分析结果
        self.skill_detail_preview = MarkdownPreview()
        self.skill_detail_preview.setMinimumHeight(400)
        splitter.addWidget(self.skill_detail_preview)

        splitter.setSizes([250, 500])
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 1)
        main_splitter.addWidget(splitter)

        # 下方：本面板独立的 AI 流式输出区
        self.skill_ai_output = MarkdownPreview()
        self.skill_ai_output.setMinimumHeight(200)
        self.skill_ai_output.set_markdown("*AI 分析输出将显示在这里（与开始工作的 AI 输出独立）*")
        main_splitter.addWidget(self.skill_ai_output)

        main_splitter.setSizes([600, 300])
        main_splitter.setStretchFactor(0, 3)
        main_splitter.setStretchFactor(1, 1)
        layout.addWidget(main_splitter, 1)  # stretch factor = 1

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.components.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    def on_show(self) -> None:
        self._refresh_skills()

    def _get_skill_dir(self) -> str:
        """获取 SKILL 目录（从设置中读取）"""
        settings = load_settings()
        if settings.skill_path:
            return settings.skill_path
        # fallback: workspace_dir/skills
        return os.path.join(settings.workspace_dir, "skills")

    def _get_worknode_dir(self) -> str:
        """获取 .worknode 共享配置目录"""
        return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".worknode")

    def _get_skill_analysis_path(self, skill_name: str) -> str:
        """获取某个技能的AI分析结果文件路径"""
        return os.path.join(self._get_worknode_dir(), "skills", f"{skill_name}.md")

    def _load_skill_analysis(self, skill_name: str) -> str:
        """从 .worknode/skills/ 读取已保存的AI分析结果（Markdown 格式）"""
        path = self._get_skill_analysis_path(skill_name)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return f.read()
            except IOError:
                pass
        return ""

    def _save_skill_analysis(self, skill_name: str, content: str) -> None:
        """保存AI分析结果到 .worknode/skills/（Markdown 格式）"""
        path = self._get_skill_analysis_path(skill_name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)

    def _get_list_file(self) -> str:
        """获取 skill_list.json 路径"""
        return os.path.join(self._get_skill_dir(), "skill_list.json")

    def _refresh_skills(self) -> None:
        """刷新 SKILL 列表"""
        skill_dir = self._get_skill_dir()
        list_file = self._get_list_file()
        self._skills = load_skill_list(skill_dir, list_file)

        self.skill_list.clear()
        for s in self._skills:
            item = QListWidgetItem(s.name)
            item.setData(Qt.ItemDataRole.UserRole, s)
            self.skill_list.addItem(item)

        self.skill_ai_output.append_markdown(f"已加载 {len(self._skills)} 个 SKILL\n")

    def _on_skill_selected(self, index: int) -> None:
        """选择 SKILL"""
        if index < 0 or index >= len(self._skills):
            return
        self._current_skill = self._skills[index]

        # 尝试加载已保存的AI分析结果
        analysis = self._load_skill_analysis(self._current_skill.name)
        if analysis:
            self.skill_detail_preview.set_markdown(analysis)
        else:
            self.skill_detail_preview.set_markdown("*尚未进行 AI 分析*")

    def _ai_analyze(self) -> None:
        """AI 分析 SKILL 生成介绍"""
        if not self._current_skill:
            QMessageBox.warning(self, "提示", "请先选择一个 SKILL")
            return

        # 构建提示词：要求 AI 分析技能并输出 Markdown 格式
        prompt = (
            f"请分析 {self._current_skill.path}/SKILL.md 文件的内容，弄清楚这个技能的功能、如何使用，参数、用法，生成结构化的分析结果。\n\n"
            f"当前分析的文件路径是: {self._current_skill.path}\n"
            f"该文件就是 SKILL 技能文件本身，请直接分析这个文件的内容。\n\n"
            f"按照下面的格式输出结果，不要额外标题：\n"
            f"- ## 基本信息 \n描述述该技能的基本信息\n"
            f"- ## 用法 \n 该技能的使用方法和调用方式\n"
            f"- ## 参数 \n参数列表及说明\n"
            f"- ## 示例 \n使用示例\n\n"
        )

        self.skill_ai_output.append_markdown(f"\n=== AI 分析 SKILL: {self._current_skill.name} ===\n")

        # 更新按钮为停止状态
        self._set_analyze_button(True)

        def _on_result(full_output: str) -> None:
            """AI 分析完成后的回调"""
            # 保存并显示
            self._save_skill_analysis(self._current_skill.name, full_output)
            self.skill_detail_preview.set_markdown(full_output)
            # 恢复按钮状态
            self._set_analyze_button(False)

        # 获取 MainWindow 实例并调用 run_ai（构造注入优先，兼容旧父链查找）
        main_window = self._main_window
        if main_window is None:
            from PyQt6.QtWidgets import QApplication
            app = QApplication.instance()
            main_window = app.activeWindow() if app else None
        if hasattr(main_window, 'run_ai'):
            main_window.run_ai(
                user_prompt=prompt,
                cwd=self._current_skill.path,
                add_dirs=[self._current_skill.path],
                allowed_tools=["Read", "Glob", "Grep"],
                on_result=_on_result,
                max_turns=3,
                output_widget=self.skill_ai_output,
                workspace_key="_skill",
            )
        else:
            QMessageBox.warning(self, "错误", "无法获取 MainWindow 实例")
            self._set_analyze_button(False)

    def _set_analyze_button(self, running: bool) -> None:
        """设置分析按钮状态：running=True 显示停止按钮，running=False 显示分析按钮"""
        if running:
            self.analyze_btn.setText("⏹️ 停止 AI")
            self.analyze_btn.setStyleSheet(
                "background-color: #dc3545; color: white; font-weight: bold;"
            )
        else:
            self.analyze_btn.setText("🤖 AI 分析")
            self.analyze_btn.setStyleSheet("")
