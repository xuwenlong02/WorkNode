# -*- coding: utf-8 -*-
"""技能工作台 — 列表/草稿 + 源码编辑 + 检测决策 + 一键测试的编排层。

本面板只做编排与落盘接线；展示组件在 ``ui/components/skill_*``，纯逻辑在
``core/skill_*``，串行执行在 ``ui/skill_test_runner``。AI 输出自带独立的
``skill_ai_output``（``workspace_key='_skill'``，只读工具面），不进「开始工作」
的 AI 输出 Dock、不写 ai_out.md。

四页职责：
- 📝 源码/渲染：``SkillSourceView`` 编辑 SKILL.md（脏守卫在切条目时确认丢弃）。
- 🔍 检测：本地静态 + 外部工具 + AI 审查 → ``SkillIssueBoard`` 逐条决策 →
  ``apply_patches``（git 冲突式锚点补丁）→ 经 ``apply_draft`` 落盘（备份/回滚免费）。
- 🧪 测试：``SkillTestLab`` 用例编辑 + 成本闸门 + ``SkillTestRunner`` 每用例
  「真实执行 run → AI 评审 run」串行整批。
- 💬 AI 活动：本面板全部 AI run 的输出页。
"""
from ui.i18n import tr
import json
import os
import re
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from uuid import uuid4

from PyQt6.QtCore import Qt
from ui.widgets.buttons import set_primary
from ui.widgets.qt import (
    QDialog, QFileDialog, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMenu, QMessageBox, QProgressBar, QPushButton, QSplitter,
    QTabWidget, QToolButton, QVBoxLayout, QWidget,
)

from core import skill_testing as st
from core.ai_module.skill_manager import load_skill_list
from core.skill_authoring import (
    Draft, apply_draft, authoring_prompt, skill_target, snapshot,
    validate_draft, _walk_attachments,
)
from core.skill_external_tools import (
    TOOLS as EXT_TOOLS, detect_tools, pip_install, run_tool,
)
from core.skill_issues import (
    SEVERITY_RANK, apply_patches, build_health, findings_to_issues,
    health_badge, issues_from_payload, load_health, load_latest_review_run,
    new_review_run, parse_review_issues, save_health, save_review_run,
    static_issues_with_checked,
)
from core.skill_prompts import (
    case_run_prompt, case_supplement_prompt, estimate_run_cost, judge_prompt,
    review_issues_prompt,
)
from config.settings import load_settings
from ui.widgets.scroll_wrap import wrap_scroll
from ui.components.skill_issue_board import SkillIssueBoard
from ui.components.skill_source_view import SkillSourceView
from ui.components.skill_test_lab import SkillTestLab
from ui.widgets.markdown_preview import MarkdownPreview
from ui.skill_test_runner import SkillTestRunner
from utils.async_worker import run_cpu

_BADGE_EMOJI = {'red': '🔴', 'orange': '🟠', 'green': '🟢', 'grey': '⚪'}

# 技能面板 AI run 的统一工具面：只读分析，不写不执行（产出以文本返回）
_AI_ALLOWED_TOOLS = ['Read', 'Glob', 'Grep']
_AI_DISALLOWED_TOOLS = ['Write', 'Edit', 'Bash', 'NotebookEdit', 'Agent', 'Task',
                        'Skill', 'WebFetch', 'WebSearch']

# 健康徽章的计数字段（_save_health_for 按此逐字段「sha 匹配才沿用旧值」）
_HEALTH_FIELDS = ('static_errors', 'static_warnings', 'review_high', 'review_medium',
                  'external_high', 'test_total', 'test_failed')


def _sha_text(text: str) -> str:
    return sha256((text or '').encode('utf-8')).hexdigest()


def _renumber_issues(issues):
    """合并多来源问题后重编号（严重度序）——各来源各自 ISS-001 起编，直接合并会撞 id。"""
    merged = sorted(issues or [], key=lambda i: SEVERITY_RANK.get(i.severity, 1))
    return [replace(issue, issue_id=f'ISS-{index + 1:03d}') for index, issue in enumerate(merged)]


def _counts_from_issues(issues):
    """Issue 列表 → 健康徽章计数（static/ai/external 三来源分开）。"""
    counts = {'static_errors': 0, 'static_warnings': 0, 'review_high': 0,
              'review_medium': 0, 'external_high': 0}
    for issue in issues or []:
        if issue.source == 'static':
            if issue.severity == 'high':
                counts['static_errors'] += 1
            else:
                counts['static_warnings'] += 1
        elif issue.source == 'ai':
            if issue.severity == 'high':
                counts['review_high'] += 1
            elif issue.severity == 'medium':
                counts['review_medium'] += 1
        elif str(issue.source).startswith('external:') and issue.severity == 'high':
            counts['external_high'] += 1
    return counts


class SkillManagerPanel(QWidget):
    """技能工作台（编排层）：条目选择 → 源码/检测/测试三页 → AI 活动。"""

    def __init__(self, parent=None, main_window=None, preview_factory=None):
        super().__init__(parent)
        self._entries = []            # [{'kind': 'skill'|'draft', 'name', 'skill', 'draft'}]
        self._last_loaded = None      # (kind, name)：最近一次装载进详情的条目键
        self._current_skill = None
        self._current_draft = None
        self._review_payload = None   # 当前条目最近一次审查 run（检测完成时装载）
        self._main_window = main_window
        self._preview_factory = preview_factory or MarkdownPreview
        self._run_id = ''             # 在飞 AI run（停止用）
        self._request_id = None       # 单飞令牌：生成/AI 审查/AI 补充/整轮测试共占
        self._cancelled = False
        self._tool_busy = False       # 本地检测/安装的门（与 _request_id 互不阻塞）
        self._tool_worker = None      # run_cpu 的 signals 对象（防 GC）
        self._install_worker = None
        self._stop_worker = None
        self._installing = set()
        self._tool_versions = {}
        self._test_runner = None
        self._test_token = ''
        self._setup_ui()
        self._refresh_tool_status_async()

    # ---------------------------------------------------------------- 界面
    def _setup_ui(self):
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(16)
        layout.addLayout(self._build_header())
        layout.addWidget(self._build_splitter(), 1)
        layout.addLayout(self._build_footer())

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    def _build_header(self):
        row = QHBoxLayout()
        heading = QVBoxLayout()
        title = QLabel(tr('技能工作台'))
        title.setStyleSheet('font-size: 22px; font-weight: 600;')
        heading.addWidget(title)
        heading.addWidget(QLabel(tr('生成 · 检测 · 逐条决策 · 真实测试，一屏完成技能的持续优化')))
        row.addLayout(heading)
        row.addStretch()
        self.create_btn = QPushButton(tr('➕ 新建技能'))
        set_primary(self.create_btn)
        self.create_btn.setMinimumHeight(36)
        self.create_btn.clicked.connect(self._request_authoring)
        row.addWidget(self.create_btn)
        self.more_btn = QToolButton()
        self.more_btn.setText(tr('更多 ⋯'))
        self.more_btn.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        menu = QMenu(self.more_btn)
        act_drafts = menu.addAction(tr('打开草稿…'))
        act_drafts.triggered.connect(self._open_draft)
        menu.addSeparator()
        act_refresh = menu.addAction(tr('刷新技能库'))
        act_refresh.triggered.connect(self._refresh_skills)
        act_help = menu.addAction(tr('使用帮助'))
        act_help.triggered.connect(self.show_help)
        self.more_btn.setMenu(menu)
        self._busy_actions = [act_drafts, act_refresh, act_help]
        row.addWidget(self.more_btn)
        return row

    def _build_splitter(self):
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._build_left())
        splitter.addWidget(self._build_detail())
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([240, 760])
        return splitter

    def _build_left(self):
        left = QWidget()
        left.setMinimumWidth(180)
        box = QVBoxLayout(left)
        box.setContentsMargins(0, 0, 8, 0)
        box.setSpacing(8)
        self.library_count = QLabel(tr('技能 · 0'))
        box.addWidget(self.library_count)
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr('搜索技能 / 草稿…'))
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumHeight(34)
        self.search.textChanged.connect(self._filter_skills)
        box.addWidget(self.search)
        self.skill_list = QListWidget()
        self.skill_list.setProperty('widgetRole', 'borderless')
        self.skill_list.currentRowChanged.connect(self._on_entry_selected)
        box.addWidget(self.skill_list, 1)
        self.list_hint = QLabel(tr('还没有技能，点击右上角新建。'))
        self.list_hint.setWordWrap(True)
        self.list_hint.setStyleSheet('color: #6b7280;')
        self.list_hint.setVisible(False)
        box.addWidget(self.list_hint)
        return left

    def _build_detail(self):
        detail = QWidget()
        box = QVBoxLayout(detail)
        box.setContentsMargins(8, 0, 0, 0)
        box.setSpacing(8)
        self.skill_heading = QLabel(tr('选择一个技能或草稿'))
        self.skill_heading.setStyleSheet('font-size: 17px; font-weight: 600;')
        box.addWidget(self.skill_heading)
        self.detail_tabs = QTabWidget()
        self.source_view = SkillSourceView(preview_factory=self._preview_factory)
        self.source_view.save_requested.connect(self._on_save_source)
        self.source_view.apply_requested.connect(self._on_apply_draft_entry)
        self.detail_tabs.addTab(self.source_view, tr('📝 源码/渲染'))
        self.issue_board = SkillIssueBoard()
        self.issue_board.run_detection.connect(self._on_run_detection)
        self.issue_board.apply_requested.connect(self._on_apply_decisions)
        self.issue_board.install_requested.connect(self._on_install_tool)
        self.detail_tabs.addTab(self.issue_board, tr('🔍 检测'))
        self.test_lab = SkillTestLab()
        self.test_lab.run_tests.connect(self._on_run_tests)
        self.test_lab.stop_requested.connect(self._stop_operation)
        self.test_lab.supplement.connect(self._on_supplement_cases)
        self.test_lab.cases_changed.connect(lambda: self._persist_cases(self.test_lab.cases()))
        self.test_lab.history_selected.connect(self._on_history_selected)
        self.detail_tabs.addTab(self.test_lab, tr('🧪 测试'))
        self.skill_ai_output = self._preview_factory()
        from ui.document_links import bind_preview_links
        bind_preview_links(self.skill_ai_output, self.detail_tabs)
        self.skill_ai_output.setMinimumHeight(240)
        self.skill_ai_output.set_markdown('尚无 AI 活动。生成、检测、补充用例与测试的输出都会显示在这里。')
        self.detail_tabs.addTab(self.skill_ai_output, tr('💬 AI 活动'))
        box.addWidget(self.detail_tabs, 1)
        return detail

    def _build_footer(self):
        row = QHBoxLayout()
        row.setSpacing(10)
        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedSize(64, 5)
        self.progress.setTextVisible(False)
        self.progress.setVisible(False)
        row.addWidget(self.progress)
        self.status_label = QLabel(tr('就绪'))
        self.status_label.setWordWrap(True)
        row.addWidget(self.status_label, 1)
        self.stop_btn = QPushButton(tr('⏹ 停止'))
        self.stop_btn.setMinimumHeight(32)
        self.stop_btn.setVisible(False)
        self.stop_btn.clicked.connect(self._stop_operation)
        row.addWidget(self.stop_btn)
        return row

    # ---------------------------------------------------------------- 公共
    def on_show(self):
        self._refresh_skills()
        self._refresh_tool_status_async()

    def show_help(self):
        from ui.components.skill_authoring_dialog import SkillHelpDialog
        self._help_dialog = SkillHelpDialog(self)
        self._help_dialog.show()

    # ---------------------------------------------------------------- 路径
    def _get_skill_dir(self) -> str:
        settings = load_settings()
        if settings.skill_path:
            return settings.skill_path
        return os.path.join(settings.workspace_dir, "skills")

    def _get_worknode_dir(self) -> str:
        from config.runtime_paths import state_dir
        return str(state_dir())

    def _get_list_file(self) -> str:
        return os.path.join(self._get_skill_dir(), "skill_list.json")

    def _drafts_dir(self) -> Path:
        return Path(self._get_worknode_dir()) / 'skill-drafts'

    # ---------------------------------------------------------------- 条目
    def _entry_at(self, index):
        if isinstance(index, int) and 0 <= index < len(self._entries):
            return self._entries[index]
        return None

    def _current_entry(self):
        return self._entry_at(self.skill_list.currentRow())

    def _select_entry(self, name, kind='skill'):
        for row, entry in enumerate(self._entries):
            if entry['name'] == name and entry['kind'] == kind:
                self.skill_list.setCurrentRow(row)
                return

    def _reselect(self, key):
        """守卫拒绝切换后把列表选回原条目（blockSignals：内容本来就还在）。"""
        for row, entry in enumerate(self._entries):
            if (entry['kind'], entry['name']) == key:
                self.skill_list.blockSignals(True)
                self.skill_list.setCurrentRow(row)
                self.skill_list.blockSignals(False)
                return

    def _on_entry_selected(self, index):
        entry = self._entry_at(index)
        if entry is None:
            return
        key = (entry['kind'], entry['name'])
        previous = self._last_loaded
        if key == previous and self.source_view.is_dirty():
            return  # 同条目重复选中（刷新/过滤回跳）：保留编辑
        if previous is not None and previous != key and self.source_view.is_dirty():
            answer = QMessageBox.question(
                self, tr('未保存的修改'),
                f'「{previous[1]}」有未保存的修改，切换会丢弃这些修改。确定丢弃？',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                self._reselect(previous)
                return
        self._load_entry(entry)

    def _load_entry(self, entry):
        name = entry['name']
        self._last_loaded = (entry['kind'], name)
        self._current_skill = entry['skill'] if entry['kind'] == 'skill' else None
        self._current_draft = entry['draft']
        self._review_payload = None
        if entry['kind'] == 'draft':
            payload = entry['draft']['payload']
            skill_md = str(payload.get('skill_md', '') or '')
            cases = st.normalize_cases(payload.get('test_cases') or [])
            self.source_view.set_apply_visible(True)
        else:
            folder = Path(entry['skill'].path)
            try:
                skill_md = (folder / 'SKILL.md').read_text(encoding='utf-8')
            except (OSError, UnicodeError):
                skill_md = ''
            try:
                raw_cases = (json.loads((folder / 'skill-tests.json').read_text(encoding='utf-8'))
                             if (folder / 'skill-tests.json').is_file() else [])
            except (OSError, ValueError):
                raw_cases = []
            cases = st.normalize_cases(raw_cases)
            self.source_view.set_apply_visible(False)
        self.skill_heading.setText(name + ('（草稿）' if entry['kind'] == 'draft' else ''))
        self.source_view.set_document_path(str(Path(entry['skill'].path) / 'SKILL.md') if entry['kind'] == 'skill' else '')
        self.source_view.set_source(skill_md)
        self.issue_board.set_source(skill_md, str(Path(entry['skill'].path) / 'SKILL.md')
                                    if entry['kind'] == 'skill' else f'草稿/{name}/SKILL.md')
        self.test_lab.set_cases(cases)
        self._load_history(name)
        self._restore_review(name, skill_md)
        self.status_label.setText(f'已选择：{name}')

    # ---------------------------------------------------------------- 列表/徽章
    def _refresh_skills(self):
        skill_dir = self._get_skill_dir()
        previous = self._current_entry()
        previous_key = (previous['kind'], previous['name']) if previous else None
        skills = sorted((s for s in load_skill_list(skill_dir, self._get_list_file())
                         if Path(s.path, 'SKILL.md').is_file()), key=lambda s: s.name.casefold())
        self._entries = [{'kind': 'skill', 'name': s.name, 'skill': s, 'draft': None} for s in skills]
        self._entries += self._load_draft_entries()
        self.skill_list.blockSignals(True)
        self.skill_list.clear()
        for entry in self._entries:
            self.skill_list.addItem(QListWidgetItem(entry['name']))
        self.skill_list.blockSignals(False)
        if previous_key is not None:
            for row, entry in enumerate(self._entries):
                if (entry['kind'], entry['name']) == previous_key:
                    self.skill_list.setCurrentRow(row)  # 同键 + 脏 → 守卫保留编辑
                    break
        self._refresh_badges()
        self._filter_skills(self.search.text())
        if not self._request_id:
            drafts = sum(1 for e in self._entries if e['kind'] == 'draft')
            self.status_label.setText(f'{len(skills)} 个技能' + (f' · {drafts} 份草稿' if drafts else ''))

    def _load_draft_entries(self):
        entries = []
        folder = self._drafts_dir()
        if not folder.is_dir():
            return entries
        for path in sorted(folder.glob('*.json')):
            try:
                payload = json.loads(path.read_text(encoding='utf-8'))
                if not isinstance(payload, dict):
                    continue
                name = payload['name']
                if not isinstance(payload.get('skill_md'), str) or not isinstance(payload.get('test_cases'), list):
                    continue
                payload.setdefault('root', str(Path(self._get_skill_dir()).resolve()))
                payload.setdefault('expected', None)
            except (OSError, ValueError, KeyError, TypeError):
                continue
            entries.append({'kind': 'draft', 'name': name, 'skill': None,
                            'draft': {'payload': payload, 'path': path}})
        return entries

    def _filter_skills(self, text):
        needle = (text or '').casefold()
        visible = []
        for row, entry in enumerate(self._entries):
            hidden = needle not in entry['name'].casefold()
            item = self.skill_list.item(row)
            if item is not None:
                item.setHidden(hidden)
            if not hidden:
                visible.append(row)
        current_row = self.skill_list.currentRow()
        current_item = self.skill_list.item(current_row) if current_row >= 0 else None
        if current_item is None or current_item.isHidden():
            self.skill_list.setCurrentRow(visible[0] if visible else -1)
        self.library_count.setText(f'技能 · {len(visible)} / {len(self._entries)}' if self._entries else tr('技能 · 0'))
        self.list_hint.setText(tr('没有匹配的技能，试试其他关键词。') if self._entries else tr('还没有技能，点击右上角新建。'))
        self.list_hint.setVisible(not visible)

    def _refresh_badges(self):
        """列表徽章 = health_badge(健康文件, 盘上/草稿文本)；无文本或过期 → ⚪ 未检。"""
        worknode = self._get_worknode_dir()
        for row, entry in enumerate(self._entries):
            item = self.skill_list.item(row)
            if item is None:
                continue
            if entry['kind'] == 'skill':
                try:
                    md = (Path(entry['skill'].path) / 'SKILL.md').read_text(encoding='utf-8')
                except (OSError, UnicodeError):
                    md = ''
            else:
                md = str(entry['draft']['payload'].get('skill_md', '') or '')
            color = health_badge(load_health(worknode, entry['name']), md) if md else 'grey'
            label = f'{_BADGE_EMOJI.get(color, "⚪")} {entry["name"]}'
            item.setText(label + ('（草稿）' if entry['kind'] == 'draft' else ''))

    def _update_detect_tab(self):
        count = len(self.issue_board.issues())
        index = self.detail_tabs.indexOf(self.issue_board)
        self.detail_tabs.setTabText(index, f'🔍 检测 ({count})' if count else tr('🔍 检测'))

    # ---------------------------------------------------------------- 检测
    def _on_run_detection(self, payload):
        entry = self._current_entry()
        if entry is None:
            QMessageBox.information(self, tr('运行检测'), tr('请先在左侧选择一个技能或草稿。'))
            return
        skill_md = self.source_view.source_text()
        if not skill_md.strip():
            QMessageBox.information(self, tr('运行检测'), tr('技能文本为空，先在源码页写点内容。'))
            return
        want_ai = bool(payload.get('ai'))
        want_static = bool(payload.get('static'))
        want_external = bool(payload.get('external'))
        if want_ai and self._request_id:
            QMessageBox.information(self, tr('正在运行'), tr('另一个 AI 操作正在进行，请等它结束或点停止。'))
            return
        if (want_static or want_external) and self._tool_busy:
            QMessageBox.information(self, tr('正在运行'), tr('本地检测/安装正在进行，请稍候。'))
            return
        folder = Path(entry['skill'].path) if entry['kind'] == 'skill' else None
        ctx = {'key': (entry['kind'], entry['name']), 'name': entry['name'], 'skill_md': skill_md,
               'requirement': str(payload.get('requirement', '') or ''), 'folder': folder,
               'cases': self.test_lab.cases(), 'ai': want_ai}
        self.issue_board.set_running(True)
        self.status_label.setText(tr('检测运行中…'))
        if want_static or want_external:
            self._run_local_detection(ctx, want_static, want_external)
        else:
            self._start_ai_review(ctx, [], '')

    def _run_local_detection(self, ctx, want_static, want_external):
        """本地静态 + 外部工具（后台线程，结果回 UI 线程后并入 AI 链或直接发布）。"""
        self._tool_busy = True
        name, skill_md, folder = ctx['name'], ctx['skill_md'], ctx['folder']
        cases = ctx['cases']

        def job():
            issues, notes = [], []
            if want_static:
                found, _checked = static_issues_with_checked(name, folder, Draft(name, skill_md, cases))
                issues.extend(found)
            if want_external:
                if folder is None:
                    notes.append('草稿没有技能目录，外部工具检查已跳过')
                else:
                    for key in EXT_TOOLS:
                        findings, note = run_tool(key, folder)
                        issues.extend(findings_to_issues(findings, key))
                        if note:
                            notes.append(note)
            return issues, notes

        def done(result):
            self._tool_busy = False
            try:
                found, notes = result
            except (TypeError, ValueError):
                found, notes = [], ['本地检测失败：返回值异常']
            note_text = '\n'.join(notes)
            if ctx['ai']:
                self._start_ai_review(ctx, found, note_text)
            else:
                count = self._publish_issues(ctx, found, note_text)
                self.status_label.setText(f'{ctx["name"]} 检测完成：{count} 个问题' if count
                                          else f'{ctx["name"]} 检测完成：未发现问题 ✅')

        def on_error(text):
            self._tool_busy = False
            if ctx['ai']:
                self._start_ai_review(ctx, [], f'本地检测失败：{text}')
            else:
                self.issue_board.set_running(False)
                self.status_label.setText('检测失败：' + text)

        self._tool_worker = run_cpu(job, done, on_error)

    def _start_ai_review(self, ctx, pre_issues, pre_note):
        name, skill_md, folder = ctx['name'], ctx['skill_md'], ctx['folder']
        if not self._main_window or not hasattr(self._main_window, 'run_ai'):
            self.issue_board.set_running(False)
            self.status_label.setText(tr('AI 入口不可用（未接入主窗口）'))
            return
        listing = ''
        if folder is not None:
            try:
                listing = '\n'.join(str(p.relative_to(folder)) for p in _walk_attachments(folder))
            except (OSError, ValueError):
                listing = ''
        try:
            prompt = review_issues_prompt(name, skill_md, requirement=ctx['requirement'],
                                          attachment_listing=listing,
                                          source_path=str(folder / 'SKILL.md') if folder else f'草稿/{name}/SKILL.md')
        except ValueError as exc:
            self.issue_board.set_running(False)
            self.status_label.setText('AI 审查未启动：' + str(exc))
            return
        token = uuid4().hex
        self._request_id, self._cancelled = token, False
        self._set_busy(True, f'AI 审查：{name}')
        self.detail_tabs.setCurrentWidget(self.skill_ai_output)
        result = []

        def finished(code, error):
            if self._request_id != token:
                return
            cancelled = self._cancelled
            self._request_id = None
            self._run_id = ''
            self._set_busy(False)
            text = ''.join(result)
            issues, note = list(pre_issues), pre_note
            if cancelled:
                note = '\n'.join(x for x in (note, 'AI 审查被停止，以下为本地检测结果') if x)
            elif code != 0 or not text.strip():
                note = '\n'.join(x for x in (note, f'AI 审查未完成：{error or f"退出码 {code}"}') if x)
            else:
                ai_issues, ai_note = parse_review_issues(text, skill_md,
                    source_path=str(folder / 'SKILL.md') if folder else f'草稿/{name}/SKILL.md')
                issues = issues + ai_issues
                note = '\n'.join(x for x in (note, ai_note) if x)
            count = self._publish_issues(ctx, issues, note)
            self.status_label.setText(f'{name} 检测完成：{count} 个问题' if count
                                      else f'{name} 检测完成：未发现问题 ✅')

        run_id = self._panel_ai_run(prompt=prompt, run_label=f'🔍 检测 · {name}',
                                    cwd=self._get_skill_dir(), max_turns=6,
                                    on_result=result.append, on_finished=finished)
        if self._request_id == token:
            self._run_id = run_id or ''
            if not run_id:
                finished(1, 'AI 未启动')

    def _publish_issues(self, ctx, issues, note):
        """合并重编号 → 审查 run 落盘 → 健康 → 徽章；看板只在仍选该条目时更新。"""
        name, skill_md = ctx['name'], ctx['skill_md']
        merged = _renumber_issues(issues)
        payload = new_review_run(name, skill_md, requirement=str(ctx.get('requirement', '') or ''),
                                 issues=merged, note=note)
        self._save_health_for(name, skill_md, **_counts_from_issues(merged))
        try:
            save_review_run(self._get_worknode_dir(), name, payload)
        except OSError:
            pass
        self._refresh_badges()
        self.issue_board.set_running(False)
        if self._last_loaded == ctx.get('key'):
            self._review_payload = payload
            self.issue_board.set_source(skill_md, str(ctx['folder'] / 'SKILL.md')
                                        if ctx.get('folder') else f'草稿/{name}/SKILL.md')
            self.issue_board.set_issues(merged, note)
            self.detail_tabs.setCurrentWidget(self.issue_board)
            self._update_detect_tab()
        return len(merged)

    def _restore_review(self, name, skill_md):
        """装载条目时回放最近一次审查 run；sha 不匹配 = 针对旧文本，决策不回填。"""
        self._review_payload = None
        payload, _path = load_latest_review_run(self._get_worknode_dir(), name)
        if payload is None:
            self.issue_board.set_issues([], '')
            self._update_detect_tab()
            return
        stale = payload.get('skill_md_sha256') != _sha_text(skill_md)
        review_source = payload.get('source_text', skill_md)
        if not isinstance(review_source, str):
            review_source = skill_md
        self.issue_board.set_source(review_source, self.issue_board._source_path)
        issues = issues_from_payload(payload, review_source)
        note = ('最近一次检测针对旧版文本；重新运行检测获取最新结果。' if stale
                else str(payload.get('note', '') or ''))
        self.issue_board.set_issues(issues, note, stale=stale)
        if not stale:
            self.issue_board.restore_decisions(payload.get('decisions') or {})
            self._review_payload = payload
        self._update_detect_tab()

    # ---------------------------------------------------------------- 应用决策/草稿
    def _on_apply_decisions(self):
        entry = self._current_entry()
        if entry is None:
            return
        new_md, applied, conflicts = apply_patches(self.source_view.source_text(),
                                                   self.issue_board.issues(),
                                                   self.issue_board.decisions())
        if conflicts:
            answer = QMessageBox.question(
                self, tr('存在冲突'),
                '以下修改未能应用：\n\n' + '\n'.join(conflicts) + '\n\n仅应用其余无冲突的修改？',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No)
            if answer != QMessageBox.StandardButton.Yes:
                return
        if not applied:
            QMessageBox.information(self, tr('应用修改'),
                                    tr('没有可应用的修改——先在卡片上选择「✅ 采用」或「✏️ 采用并修改」。'))
            return
        if entry['kind'] == 'skill':
            self._apply_patches_to_skill(entry, new_md, applied)
        else:
            self._apply_patches_to_draft(entry, new_md, applied)
        self._save_review_state(applied)

    def _apply_patches_to_skill(self, entry, new_md, applied):
        name = entry['name']
        folder = Path(entry['skill'].path)
        cases = self.test_lab.cases()
        try:
            errors, _ = validate_draft(Draft(name, new_md, cases), folder)
            if errors:
                raise ValueError('\n'.join(errors))
            expected = snapshot(folder)
            target, backup = apply_draft(folder.parent, Draft(name, new_md, cases), expected)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr('应用失败'), '修改未写入：\n' + str(exc))
            return
        self._register_skill_file(target, name)
        self.source_view.set_source(new_md)
        self._refresh_badges()
        # 不写健康：sha 已变 → 徽章自动回落 ⚪（未检），如实反映「改过还没复检」
        self.status_label.setText(f'已应用 {len(applied)} 项修改' + (f'（备份：{backup.name}）' if backup else ''))

    def _apply_patches_to_draft(self, entry, new_md, applied):
        data = entry['draft']
        data['payload']['skill_md'] = new_md
        data['payload']['test_cases'] = self.test_lab.cases()
        try:
            self._write_json(data['path'], data['payload'])
        except OSError as exc:
            QMessageBox.warning(self, tr('保存草稿失败'), str(exc))
            return
        self.source_view.set_source(new_md)
        self.status_label.setText(f'草稿已应用 {len(applied)} 项修改')

    def _save_review_state(self, applied_ids=None):
        """把当前决策（与应用记录）追加落盘为最新审查 run。"""
        payload = self._review_payload
        if not isinstance(payload, dict):
            return
        payload['decisions'] = self.issue_board.decisions()
        if applied_ids:
            payload['applied'] = list(dict.fromkeys([*(payload.get('applied') or []), *applied_ids]))
        try:
            save_review_run(self._get_worknode_dir(), payload.get('name', ''), payload)
        except OSError:
            pass

    def _on_apply_draft_entry(self):
        """草稿「✅ 应用」：apply_draft 创建/更新技能目录 → 注册 → 删草稿 → 切条目。"""
        entry = self._current_entry()
        if entry is None or entry['kind'] != 'draft':
            return
        if self._request_id:
            QMessageBox.information(self, tr('正在运行'), tr('AI 操作正在进行，请等它结束或点停止。'))
            return
        data = entry['draft']
        payload = data['payload']
        name = payload['name']
        try:
            root = Path(payload['root'])
            if root.resolve() != Path(self._get_skill_dir()).resolve():
                raise ValueError('草稿属于其他技能目录，请先在设置中切换技能目录')
            draft = Draft(name, self.source_view.source_text(), self.test_lab.cases())
            target, _backup = apply_draft(root, draft, payload.get('expected'))
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr('应用失败'), '草稿未应用：\n' + str(exc))
            return
        self._register_skill_file(target, name)
        try:
            data['path'].unlink()
        except OSError:
            pass
        self._review_payload = None
        self._refresh_skills()
        self._select_entry(name, kind='skill')
        self.status_label.setText(f'✅ 技能「{name}」已写入技能库')
        QMessageBox.information(self, tr('应用成功'), f'技能「{name}」已创建/更新到技能库。')

    def _register_skill_file(self, target, name):
        """落盘后把 SKILL.md 登记进技能注册表（build_prompt 才能取到模板）。"""
        try:
            from core.ai_module.skills import get_skill_registry
            get_skill_registry().register_file(Path(target) / 'SKILL.md', name=name)
        except Exception:  # 注册失败不影响落盘结果
            pass

    # ---------------------------------------------------------------- 保存/用例
    def _on_save_source(self):
        entry = self._current_entry()
        if entry is None:
            return
        text = self.source_view.source_text()
        if entry['kind'] == 'draft':
            data = entry['draft']
            data['payload']['skill_md'] = text
            try:
                self._write_json(data['path'], data['payload'])
            except OSError as exc:
                QMessageBox.warning(self, tr('保存失败'), str(exc))
                return
            self.source_view.mark_saved()
            self.status_label.setText(tr('草稿已保存'))
            return
        name = entry['name']
        folder = Path(entry['skill'].path)
        cases = self.test_lab.cases()
        try:
            errors, _ = validate_draft(Draft(name, text, cases), folder)
            if errors:
                raise ValueError('\n'.join(errors))
            expected = snapshot(folder)
            target, _backup = apply_draft(folder.parent, Draft(name, text, cases), expected)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr('保存失败'), '未写入：\n' + str(exc))
            return
        self._register_skill_file(target, name)
        self.source_view.mark_saved()
        self._refresh_badges()
        self.status_label.setText(f'💾 {name} 已保存')

    def _persist_cases(self, cases):
        entry = self._current_entry()
        if entry is None:
            return
        if entry['kind'] == 'draft':
            data = entry['draft']
            data['payload']['test_cases'] = cases
            try:
                self._write_json(data['path'], data['payload'])
            except OSError:
                pass
            return
        try:
            self._write_json(Path(entry['skill'].path) / 'skill-tests.json', cases)
        except OSError as exc:
            self.status_label.setText('⚠ 用例保存失败：' + str(exc))
        else:
            self.status_label.setText(f'💾 用例已保存（{len(cases)} 条）')

    def _load_history(self, name):
        try:
            run_dirs = st.list_reports(self._get_worknode_dir(), name)
        except OSError:
            run_dirs = []
        self.test_lab.set_history(run_dirs)

    def _on_history_selected(self, run_dir):
        report = st.load_report(run_dir)
        if report is None:
            QMessageBox.information(self, tr('历史报告'), tr('该报告无法读取。'))
            return
        self.test_lab.set_verdicts(report)
        counts = st.summary_counts(report)
        self.status_label.setText(
            f"历史报告 {run_dir.name}：✅ {counts['pass']} · ❌ {counts['fail']} · "
            f"⚠️ {counts['error']} · ❓ {counts['inconclusive']} · 待跑 {counts['pending']}"
            + ('（已中止）' if report.get('stopped') else ''))

    # ---------------------------------------------------------------- 测试
    def _on_run_tests(self):
        entry = self._current_entry()
        if entry is None:
            QMessageBox.information(self, tr('运行测试'), tr('请先在左侧选择一个技能或草稿。'))
            return
        if self._request_id:
            QMessageBox.information(self, tr('正在运行'), tr('另一个 AI 操作正在进行，请等它结束或点停止。'))
            return
        if not self._main_window or not hasattr(self._main_window, 'run_ai'):
            QMessageBox.warning(self, tr('运行测试'), tr('AI 入口不可用（未接入主窗口）。'))
            return
        name = entry['name']
        skill_md = self.source_view.source_text()
        cases = self.test_lab.cases()
        if not cases:
            QMessageBox.information(self, tr('运行测试'), tr('没有测试用例——先手动添加或用「🎲 AI 补充用例」。'))
            return
        cost = estimate_run_cost(cases, skill_md)
        answer = QMessageBox.question(
            self, tr('运行测试'),
            f'将发起约 {cost["runs"]} 次 AI 运行（每条用例 1 次执行 + 1 次评审）。\n'
            f'估算输入 ≈ {cost["est_input_tokens"]:,} token。\n\n继续？',
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            return
        run_dir = st.new_run_dir(self._get_worknode_dir(), name)
        token = uuid4().hex
        self._request_id = token
        self._test_token = token
        self._cancelled = False
        self._set_busy(True, f'测试运行中：{name}')
        self.test_lab.set_running(True)
        self.detail_tabs.setCurrentWidget(self.skill_ai_output)
        self._test_runner = SkillTestRunner(
            name, cases, run_dir,
            compose_exec=lambda case: case_run_prompt(skill_md, case),
            compose_judge=lambda case, output: judge_prompt(skill_md, case, output),
            launch=self._launch_test_step,
            on_case_result=self._on_case_result,
            log=lambda text: self.status_label.setText(text),
            progress=lambda done, total, case_id: self.status_label.setText(f'测试进度：{done}/{total}'),
            finished=self._on_tests_finished,
            parent=self)
        self._test_runner.start()

    def _launch_test_step(self, kind, case, prompt, on_done):
        """执行器注入的 launch：起一次面板 AI run（只读工具面、沙箱 cwd）。"""
        case_id = str(case.get('id', ''))
        cwd = st.sandbox_dir(self._test_runner.run_dir, case_id)
        parts = []

        def finished(code, error):
            on_done(code, error or '', ''.join(parts))

        run_id = self._panel_ai_run(
            prompt=prompt,
            run_label=f'🧪 {case_id} · ' + ('执行' if kind == 'exec' else '评审'),
            cwd=cwd, max_turns=8 if kind == 'exec' else 3,
            on_result=parts.append, on_finished=finished)
        self._run_id = run_id or ''
        if not run_id:
            finished(1, 'AI 未启动')  # 执行器支持内联 on_done（同步自完成）
        return run_id or ''

    def _on_case_result(self, report, case_id):
        for item in (report or {}).get('cases') or []:
            if item.get('id') == case_id:
                self.test_lab.update_verdict(case_id, str(item.get('verdict', '') or ''),
                                             str(item.get('reason', '') or ''))
                break

    def _on_tests_finished(self, summary, stopped):
        runner = self._test_runner
        self._test_runner = None
        self._test_token = ''
        self._request_id = None
        self._run_id = ''
        self._set_busy(False)
        self.test_lab.set_running(False)
        entry = self._current_entry()
        if entry is not None and runner is not None:
            self._load_history(entry['name'])
            report = st.load_report(runner.run_dir)
            if report is not None:
                counts = st.summary_counts(report)
                self._save_health_for(entry['name'], self.source_view.source_text(),
                                      test_total=counts['total'],
                                      test_failed=counts['fail'] + counts['error'])
                self._refresh_badges()
        self.status_label.setText(('⏹ ' if stopped else '✅ ') + (summary or '测试结束'))

    # ---------------------------------------------------------------- 补充用例
    def _on_supplement_cases(self):
        entry = self._current_entry()
        if entry is None:
            QMessageBox.information(self, tr('AI 补充用例'), tr('请先在左侧选择一个技能或草稿。'))
            return
        if self._request_id:
            QMessageBox.information(self, tr('正在运行'), tr('另一个 AI 操作正在进行，请等它结束或点停止。'))
            return
        if not self._main_window or not hasattr(self._main_window, 'run_ai'):
            QMessageBox.warning(self, tr('AI 补充用例'), tr('AI 入口不可用（未接入主窗口）。'))
            return
        name = entry['name']
        skill_md = self.source_view.source_text()
        existing = self.test_lab.cases()
        prompt = case_supplement_prompt(name, skill_md, existing)
        token = uuid4().hex
        self._request_id, self._cancelled = token, False
        self._set_busy(True, f'AI 补充用例：{name}')
        self.detail_tabs.setCurrentWidget(self.skill_ai_output)
        result = []

        def finished(code, error):
            if self._request_id != token:
                return
            cancelled = self._cancelled
            self._request_id = None
            self._run_id = ''
            self._set_busy(False)
            text = ''.join(result)
            if cancelled:
                self.status_label.setText(tr('已停止，用例未修改'))
                return
            if code != 0 or not text.strip():
                self.status_label.setText('补充未完成：' + (error or f'退出码 {code}'))
                return
            added = self._parse_supplement_cases(text)
            if not added:
                self.status_label.setText(tr('AI 未返回可识别的用例（需要 JSON 数组），用例未修改'))
                return
            merged = st.normalize_cases(existing + added)
            self.test_lab.set_cases(merged)
            self._persist_cases(merged)
            self.status_label.setText(f'🎲 补充了 {len(added)} 条用例（现共 {len(merged)} 条）')

        run_id = self._panel_ai_run(prompt=prompt, run_label=f'🎲 补充用例 · {name}',
                                    cwd=self._get_skill_dir(), max_turns=4,
                                    on_result=result.append, on_finished=finished)
        if self._request_id == token:
            self._run_id = run_id or ''
            if not run_id:
                finished(1, 'AI 未启动')

    @staticmethod
    def _parse_supplement_cases(text):
        """AI 输出 → 用例数组：剥围栏 → 取首 [ 到尾 ] 的子串 → json.loads；坏输出返回 []。"""
        raw = (text or '').strip()
        match = re.fullmatch(r'```(?:json)?\s*\n([\s\S]*?)\n```', raw)
        if match:
            raw = match.group(1)
        start, end = raw.find('['), raw.rfind(']')
        candidate = raw if not (start >= 0 and end > start) else raw[start:end + 1]
        try:
            value = json.loads(candidate)
        except ValueError:
            return []
        return value if isinstance(value, list) else []

    # ---------------------------------------------------------------- 生成
    def _request_authoring(self):
        from ui.components.skill_authoring_dialog import SkillRequestDialog
        dialog = SkillRequestDialog('generate', parent=self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self._start_generation(dialog.name_edit.text().strip(), dialog.goal_edit.toPlainText().strip())

    def _start_generation(self, name, goal):
        if self._request_id:
            QMessageBox.information(self, tr('正在运行'), tr('另一个 AI 操作正在进行，请等它结束或点停止。'))
            return
        if not self._main_window or not hasattr(self._main_window, 'run_ai'):
            QMessageBox.warning(self, tr('新建技能'), tr('AI 入口不可用（未接入主窗口）。'))
            return
        if not name or not goal:
            QMessageBox.information(self, tr('新建技能'), tr('请填写技能名与目标。'))
            return
        try:
            root = Path(self._get_skill_dir()).resolve()
            if skill_target(root, name).exists():
                raise ValueError(f'技能「{name}」已存在，请换名或去源码页修改')
            root.mkdir(parents=True, exist_ok=True)
            prompt = authoring_prompt('generate', name, goal, '')
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, tr('无法启动'), str(exc))
            return
        token = uuid4().hex
        self._request_id, self._cancelled = token, False
        self._set_busy(True, f'生成技能：{name}')
        self.detail_tabs.setCurrentWidget(self.skill_ai_output)
        result = []

        def finished(code, error):
            if self._request_id != token:
                return
            cancelled = self._cancelled
            self._request_id = None
            self._run_id = ''
            self._set_busy(False)
            text = ''.join(result)
            if cancelled:
                self.status_label.setText(tr('已停止，未生成草稿'))
                return
            if code != 0 or not text.strip():
                self.status_label.setText('未生成有效结果：' + (error or f'退出码 {code}'))
                return
            try:
                from core.skill_authoring import parse_draft
                draft = parse_draft(text, name)
                payload = dict(name=name, root=str(root), original='', expected=None,
                               skill_md=draft.skill_md, test_cases=draft.cases, report=draft.report)
                self._drafts_dir().mkdir(parents=True, exist_ok=True)
                self._write_json(self._drafts_dir() / f'{name}-{token}.json', payload)
            except (OSError, ValueError) as exc:
                self.status_label.setText('草稿保存失败：' + str(exc))
                return
            self._refresh_skills()
            self._select_entry(name, kind='draft')
            self.status_label.setText(f'草稿已生成：{name}（检测/测试通过后点「✅ 应用」）')

        run_id = self._panel_ai_run(prompt=prompt, run_label=f'✨ 生成技能 · {name}',
                                    cwd=root, max_turns=6,
                                    on_result=result.append, on_finished=finished)
        if self._request_id == token:
            self._run_id = run_id or ''
            if not run_id:
                finished(1, 'AI 未启动')

    # ---------------------------------------------------------------- AI run/停止
    def _panel_ai_run(self, *, prompt, run_label, cwd, max_turns, on_result, on_finished):
        """面板 AI run 的唯一出口：统一只读工具面 + 独立输出页 + '_skill' 工作区。"""
        if not self._main_window or not hasattr(self._main_window, 'run_ai'):
            return None
        return self._main_window.run_ai(
            user_prompt=prompt, cwd=str(cwd),
            allowed_tools=list(_AI_ALLOWED_TOOLS), disallowed_tools=list(_AI_DISALLOWED_TOOLS),
            enable_hypium=False, enable_user_tool=False, enable_code_analysis=False,
            enable_ask_user=False, enable_history=False, enable_actions=False,
            mcp_servers=[],
            on_result=on_result, on_finished=on_finished, max_turns=max_turns,
            output_widget=self.skill_ai_output, workspace_key='_skill', run_label=run_label)

    def _stop_operation(self):
        self._cancelled = True
        self.stop_btn.setEnabled(False)
        runner = self._test_runner
        # 先取在飞 run id 再 notify_stop：notify_stop 会同步收尾（_finish 清
        # current_run_id、_on_tests_finished 清 _run_id），后取就永远停不到真 run
        run_id = self._run_id or (runner.current_run_id if runner is not None else '')
        if runner is not None and runner.is_active:
            runner.notify_stop('用户已停止')
        if run_id:
            from core.ai_module.client import run_client_key, stop_claude
            key = run_client_key('_skill', run_id)
            self._stop_worker = run_cpu(lambda: stop_claude(key), lambda _ok: None,
                                        lambda text: self.status_label.setText('停止失败：' + str(text)))
        else:
            self.status_label.setText(tr('正在停止…'))

    def _set_busy(self, running, text=''):
        self.progress.setVisible(running)
        self.stop_btn.setVisible(running)
        self.stop_btn.setEnabled(running)
        self.create_btn.setEnabled(not running)
        for action in self._busy_actions:
            action.setEnabled(not running)
        if text:
            self.status_label.setText(text)

    # ---------------------------------------------------------------- 外部工具
    def _refresh_tool_status_async(self):
        self._detect_worker = run_cpu(detect_tools, self.issue_board.set_tool_status,
                                      lambda _text: None)

    def _on_install_tool(self, key):
        spec = EXT_TOOLS.get(key)
        if spec is None:
            return
        if not spec.pip_package:
            QMessageBox.information(self, tr('安装指引'), spec.install_hint)
            return
        if key in self._installing:
            return
        self._installing.add(key)
        self.issue_board.set_install_enabled(key, False)
        self.status_label.setText(f'正在安装 {spec.display}（aliyun 镜像）…')

        def done(install_result):
            self._installing.discard(key)
            self.issue_board.set_install_enabled(key, True)
            ok, tail = install_result if isinstance(install_result, tuple) else (False, '')
            if ok:
                self._refresh_tool_status_async()
                self.status_label.setText(f'✅ {spec.display} 安装完成')
            else:
                self.status_label.setText(f'{spec.display} 安装失败')
                QMessageBox.warning(self, tr('安装失败'), tail or 'pip 安装失败，请查看输出。')

        def on_error(text):
            self._installing.discard(key)
            self.issue_board.set_install_enabled(key, True)
            self.status_label.setText('安装失败：' + str(text))

        self._install_worker = run_cpu(lambda: pip_install(spec.pip_package), done, on_error)

    # ---------------------------------------------------------------- 健康/草稿文件
    def _save_health_for(self, name, skill_md, **counts):
        """写健康徽章数据：未给出的字段在「sha 未变」时沿用旧值（不同维度的检查互不清零）。"""
        prev = load_health(self._get_worknode_dir(), name)
        carry = prev is not None and prev.get('skill_md_sha256') == _sha_text(skill_md)
        for field_name in _HEALTH_FIELDS:
            counts.setdefault(field_name, int(prev.get(field_name, 0) or 0) if carry else 0)
        try:
            save_health(self._get_worknode_dir(), name, build_health(skill_md=skill_md, **counts))
        except OSError:
            pass

    @staticmethod
    def _write_json(path, data):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(path.suffix + '.tmp')
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
        os.replace(tmp, path)

    # ---------------------------------------------------------------- 打开草稿
    def _open_draft(self):
        path_str, _ = QFileDialog.getOpenFileName(self, tr('打开技能草稿'), str(self._drafts_dir()),
                                                  'JSON (*.json)')
        if not path_str:
            return
        path = Path(path_str)
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
            if not isinstance(payload, dict):
                raise ValueError('草稿必须是 JSON 对象')
            name = payload['name']
            if (not isinstance(payload.get('skill_md'), str)
                    or not isinstance(payload.get('test_cases'), list)):
                raise ValueError('草稿缺少 skill_md 文本或 test_cases 数组')
            if payload.get('expected') is not None and not isinstance(payload['expected'], dict):
                raise ValueError('草稿文件摘要格式无效')
            if Path(str(payload.get('root', ''))).resolve() != Path(self._get_skill_dir()).resolve():
                raise ValueError('草稿属于其他技能目录，请先在设置中切换技能目录')
            skill_target(payload['root'], name)
            payload.setdefault('expected', None)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            QMessageBox.warning(self, tr('无法打开草稿'), str(exc))
            return
        if path.parent != self._drafts_dir():
            target = self._drafts_dir() / path.name
            try:
                self._drafts_dir().mkdir(parents=True, exist_ok=True)
                self._write_json(target, payload)
                path = target
            except OSError as exc:
                QMessageBox.warning(self, tr('导入草稿失败'), str(exc))
                return
        self._refresh_skills()
        self._select_entry(str(payload['name']), kind='draft')
