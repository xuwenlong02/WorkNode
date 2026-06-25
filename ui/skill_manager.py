"""SKILL 管理界面"""

import json
import os

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QListWidget,
    QListWidgetItem, QTextEdit, QLabel, QSplitter, QMessageBox,
    QFileDialog, QGroupBox, QTableWidget, QTableWidgetItem, QHeaderView,
)
from PyQt6.QtCore import Qt, pyqtSignal

from models.data_models import SkillInfo
from core.skill_manager import (
    load_skill_list, save_skill_list, get_skill_content,
    find_skill_by_name,
)
from core.ai_module import run_claude
from config.settings import load_settings


class SkillManagerPanel(QWidget):
    """SKILL 管理界面"""

    ai_output_signal = pyqtSignal(str)
    log_signal = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._skills: list[SkillInfo] = []
        self._current_skill: SkillInfo | None = None
        self._setup_ui()

    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)

        # 顶部工具栏
        top_layout = QHBoxLayout()

        refresh_btn = QPushButton("🔄 刷新")
        refresh_btn.clicked.connect(self._refresh_skills)
        top_layout.addWidget(refresh_btn)

        analyze_btn = QPushButton("🤖 AI 分析当前技能")
        analyze_btn.clicked.connect(self._ai_analyze)
        top_layout.addWidget(analyze_btn)

        top_layout.addStretch()
        layout.addLayout(top_layout)

        # 中间分割器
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

        # 右侧详情
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 4, 4, 4)

        # 基本信息
        info_group = QGroupBox("SKILL 信息")
        info_layout = QVBoxLayout(info_group)

        self.name_label = QLabel("名称: -")
        info_layout.addWidget(self.name_label)
        self.path_label = QLabel("路径: -")
        info_layout.addWidget(self.path_label)
        self.desc_label = QLabel("描述: -")
        self.desc_label.setWordWrap(True)
        info_layout.addWidget(self.desc_label)
        self.usage_label = QLabel("用法: -")
        self.usage_label.setWordWrap(True)
        info_layout.addWidget(self.usage_label)

        right_layout.addWidget(info_group)

        # 参数表格
        right_layout.addWidget(QLabel("参数列表:"))
        self.params_table = QTableWidget()
        self.params_table.setColumnCount(1)
        self.params_table.setHorizontalHeaderLabels(["参数名"])
        self.params_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.params_table.setMaximumHeight(120)
        right_layout.addWidget(self.params_table)

        # 内容预览
        right_layout.addWidget(QLabel("内容预览:"))
        self.content_preview = QTextEdit()
        self.content_preview.setReadOnly(True)
        right_layout.addWidget(self.content_preview)

        right_layout.addStretch()
        splitter.addWidget(right_widget)

        splitter.setSizes([250, 500])
        layout.addWidget(splitter)

    def on_show(self) -> None:
        self._refresh_skills()

    def _get_skill_dir(self) -> str:
        """获取 SKILL 目录（从设置中读取）"""
        settings = load_settings()
        if settings.skill_path:
            return settings.skill_path
        # fallback: workspace_dir/skills
        return os.path.join(settings.workspace_dir, "skills")

    def _get_workbuddy_dir(self) -> str:
        """获取 .workbuddy 共享配置目录"""
        return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".workbuddy")

    def _get_skill_analysis_path(self, skill_name: str) -> str:
        """获取某个技能的AI分析结果文件路径"""
        return os.path.join(self._get_workbuddy_dir(), "skills", f"{skill_name}.json")

    def _load_skill_analysis(self, skill_name: str) -> dict | None:
        """从 .workbuddy/skills/ 读取已保存的AI分析结果"""
        path = self._get_skill_analysis_path(skill_name)
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass
        return None

    def _save_skill_analysis(self, skill_name: str, analysis: dict) -> None:
        """保存AI分析结果到 .workbuddy/skills/"""
        path = self._get_skill_analysis_path(skill_name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(analysis, f, ensure_ascii=False, indent=2)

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

        self.log_signal.emit(f"已加载 {len(self._skills)} 个 SKILL\n")

    def _on_skill_selected(self, index: int) -> None:
        """选择 SKILL"""
        if index < 0 or index >= len(self._skills):
            return
        self._current_skill = self._skills[index]
        self.name_label.setText(f"名称: {self._current_skill.name}")
        self.path_label.setText(f"路径: {self._current_skill.path}")

        # 尝试加载已保存的AI分析结果
        analysis = self._load_skill_analysis(self._current_skill.name)
        if analysis:
            self.desc_label.setText(f"描述: {analysis.get('description', '无')}")
            self.usage_label.setText(f"用法: {analysis.get('usage', '无')}")
            params = analysis.get("parameters", [])
            self.params_table.setRowCount(len(params))
            for i, param in enumerate(params):
                self.params_table.setItem(i, 0, QTableWidgetItem(param))
        else:
            self.desc_label.setText("描述: （尚未AI分析）")
            self.usage_label.setText("用法: （尚未AI分析）")
            self.params_table.setRowCount(0)

        content = get_skill_content(self._current_skill.path)
        self.content_preview.setText(content or "（无法读取文件内容）")

    def _ai_analyze(self) -> None:
        """AI 分析 SKILL 生成介绍"""
        if not self._current_skill:
            QMessageBox.warning(self, "提示", "请先选择一个 SKILL")
            return

        content = get_skill_content(self._current_skill.path)
        if not content:
            QMessageBox.warning(self, "提示", "无法读取 SKILL 文件内容")
            return

        prompt = (
            f"请分析以下 SKILL 的内容，生成结构化的分析结果。"
            f"请严格按照以下JSON格式输出（不要添加markdown代码块标记）：\n"
            f'{{"description": "一句话描述该技能的作用", '
            f'"usage": "该技能的使用方法和调用方式", '
            f'"parameters": ["参数1", "参数2", ...]}}\n\n'
            f"SKILL 内容:\n{content[:3000]}"
        )

        self.ai_output_signal.emit(f"\n=== AI 分析 SKILL: {self._current_skill.name} ===\n")

        analysis_result = []

        def on_output(text: str) -> None:
            analysis_result.append(text)
            self.ai_output_signal.emit(text)

        def on_error(text: str) -> None:
            self.ai_output_signal.emit(f"[错误] {text}")

        def on_finished(code: int) -> None:
            self.ai_output_signal.emit(f"\n=== 分析完成 ===\n")
            # 解析AI输出并保存
            self._parse_and_save_analysis("".join(analysis_result))

        run_claude(prompt, on_output=on_output, on_error=on_error, on_finished=on_finished)

    def _parse_and_save_analysis(self, raw_output: str) -> None:
        """解析AI分析结果并保存"""
        import re

        # 尝试从输出中提取JSON
        try:
            # 先尝试直接解析整个输出
            analysis = json.loads(raw_output.strip())
        except json.JSONDecodeError:
            # 尝试从文本中提取JSON部分
            match = re.search(r'\{.*\}', raw_output, re.DOTALL)
            if match:
                try:
                    analysis = json.loads(match.group())
                except json.JSONDecodeError:
                    analysis = None
            else:
                analysis = None

        if not analysis:
            self.log_signal.emit(f"AI分析结果解析失败，原始输出:\n{raw_output[:500]}\n")
            return

        # 确保字段存在
        description = analysis.get("description", "")
        usage = analysis.get("usage", "")
        parameters = analysis.get("parameters", [])
        if isinstance(parameters, str):
            parameters = [p.strip() for p in parameters.split(",") if p.strip()]

        # 保存到 .workbuddy/skills/
        save_data = {
            "name": self._current_skill.name,
            "description": description,
            "usage": usage,
            "parameters": parameters,
        }
        self._save_skill_analysis(self._current_skill.name, save_data)

        # 更新当前技能的内存数据
        self._current_skill.description = description
        self._current_skill.usage = usage
        self._current_skill.parameters = parameters

        # 更新界面显示
        self.desc_label.setText(f"描述: {description}")
        self.usage_label.setText(f"用法: {usage}")
        self.params_table.setRowCount(len(parameters))
        for i, param in enumerate(parameters):
            self.params_table.setItem(i, 0, QTableWidgetItem(param))

        self.log_signal.emit(f"SKILL '{self._current_skill.name}' 的AI分析结果已保存\n")
