"""PR 检视界面 - 显示 PR 评论，支持 AI 批量解决

功能：
1. 顶部 AI 提示词输入框
2. 下方一行：左侧 PR 下拉框，右侧"批量解决"按钮
3. 下方 MarkdownPreview 显示 PR 评论
4. 评论状态判断：cpf-manager 的评论，如果有用户回复表示已解决，没有则表示未解决
"""

from ui.i18n import tr
import os
import threading
from typing import Optional

from PyQt6.QtCore import Qt, pyqtSignal
from ui.widgets.combo_box import ChoiceBox
from ui.widgets.qt import (
    QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QTextEdit, QMessageBox,
)

from config.settings import load_settings, save_settings
from ui.widgets.markdown_preview import MarkdownPreview
from ui.document_links import bind_preview_links
from core.integrations.gitcode_api import _get_client
from core.ai_module import run_claude
from core.ai_module.config import ClaudeConfig


class PRReviewPanel(QWidget):
    """PR 检视面板"""

    log_signal = pyqtSignal(str)
    ai_question_signal = pyqtSignal(str, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_project: str = ""
        self._pr_list: list[dict] = []  # PR 列表
        self._comments: list[dict] = []  # 当前 PR 的评论
        self._spec_review_enabled = True
        from ui.components.specification_card import SpecificationCards
        self._specification_cards = SpecificationCards(self)
        self.ai_question_signal.connect(self._specification_cards.show_question)
        self._setup_ui()

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _setup_ui(self) -> None:
        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setSpacing(12)
        layout.setContentsMargins(12, 12, 12, 12)

        # ---- 1. AI 提示词输入框 ----
        layout.addWidget(QLabel(tr("AI 提示词:")))
        self.ai_prompt = QTextEdit()
        self.ai_prompt.setPlaceholderText(
            tr("请输入 AI 提示词，用于批量解决 PR 评论...")
        )
        self.ai_prompt.setMaximumHeight(80)
        # 加载保存的提示词
        self._load_prompt()
        # 文本变化时保存
        self.ai_prompt.textChanged.connect(self._save_prompt)
        layout.addWidget(self.ai_prompt)

        # ---- 2. PR 选择 + 批量解决按钮 ----
        action_layout = QHBoxLayout()
        action_layout.setSpacing(8)

        action_layout.addWidget(QLabel(tr("选择 PR:")))
        self.pr_combo = ChoiceBox()
        self.pr_combo.setMinimumWidth(300)
        self.pr_combo.setPlaceholderText(tr("选择要检视的 PR..."))
        self.pr_combo.currentIndexChanged.connect(self._on_pr_selected)
        action_layout.addWidget(self.pr_combo, 1)

        self.refresh_pr_btn = QPushButton(tr("🔄 更新"))
        self.refresh_pr_btn.setToolTip(tr("重新加载 PR 列表"))
        self.refresh_pr_btn.clicked.connect(self._on_refresh_pr)
        action_layout.addWidget(self.refresh_pr_btn)

        self.batch_solve_btn = QPushButton(tr("🤖 批量解决"))
        self.batch_solve_btn.setToolTip(tr("使用 AI 批量解决未回复的评论"))
        self.batch_solve_btn.clicked.connect(self._on_batch_solve)
        action_layout.addWidget(self.batch_solve_btn)
        from ui.components.specification_card import specification_checkbox
        self.spec_review_cb = specification_checkbox(self)
        self.spec_review_cb.toggled.connect(lambda value: setattr(self, '_spec_review_enabled', value))
        action_layout.addWidget(self.spec_review_cb)

        layout.addLayout(action_layout)

        # ---- 3. 状态标签 ----
        self.status_label = QLabel(tr("请选择项目并选择 PR"))
        self.status_label.setStyleSheet("color: #7f8c8d;")
        layout.addWidget(self.status_label)

        # ---- 4. MarkdownPreview 显示评论 ----
        layout.addWidget(QLabel(tr("PR 评论:")))
        self.comment_preview = MarkdownPreview()
        bind_preview_links(self.comment_preview)
        self.comment_preview.set_project_path("")
        layout.addWidget(self.comment_preview, 1)

        # 窗口过小/过宽时包进垂直滚动区：控件高度不被动拉伸/压扁，过小出垂直滚动条
        from ui.widgets.scroll_wrap import wrap_scroll
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(wrap_scroll(content), 1)

    # ------------------------------------------------------------------
    # 公共接口
    # ------------------------------------------------------------------
    def set_project_path(self, path: str) -> None:
        """Resolve relative links in comments against the selected project."""
        self.comment_preview.set_project_path(path)

    def set_project(self, project_name: str, prs: list[dict]) -> None:
        """设置当前项目和 PR 列表"""
        self._current_project = project_name
        self._pr_list = prs
        self.pr_combo.clear()
        for pr in prs:
            display = f"#{pr.get('number', '?')} - {pr.get('title', '未知')}"
            self.pr_combo.addItem(display, pr)
        if prs:
            self.status_label.setText(f"项目 '{project_name}' 共 {len(prs)} 个 PR")
        else:
            self.status_label.setText(f"项目 '{project_name}' 暂无 PR")

    def clear(self) -> None:
        """清空面板"""
        self._current_project = ""
        self._pr_list = []
        self._comments = []
        self.pr_combo.clear()
        self.comment_preview.set_markdown("*请选择 PR 查看评论*")
        self.status_label.setText(tr("请选择项目并选择 PR"))

    def _on_refresh_pr(self) -> None:
        """刷新 PR 列表"""
        if not self._current_project:
            self.status_label.setText(tr("请先选择项目"))
            return
        # 发出信号通知外部重新加载 PR 列表
        self.log_signal.emit(f"刷新项目 '{self._current_project}' 的 PR 列表\n")
        # 这里可以通过信号通知 WorkProductsPanel 重新加载
        # 暂时先清空，等待外部重新设置
        self.pr_combo.clear()
        self.status_label.setText(tr("PR 列表已刷新，请重新选择项目"))

    def _load_prompt(self) -> None:
        """从配置文件加载 AI 提示词"""
        try:
            settings = load_settings()
            self.ai_prompt.setPlainText(settings.pr_review_prompt)
        except Exception:
            pass

    def _save_prompt(self) -> None:
        """保存 AI 提示词到配置文件"""
        try:
            settings = load_settings()
            settings.pr_review_prompt = self.ai_prompt.toPlainText()
            save_settings(settings)
        except Exception:
            pass

    # ------------------------------------------------------------------
    # 事件处理
    # ------------------------------------------------------------------
    def _on_pr_selected(self, index: int) -> None:
        """选择 PR 后加载评论"""
        if index < 0:
            return
        pr_data = self.pr_combo.itemData(index)
        if not pr_data:
            return

        self.status_label.setText(f"正在加载 PR #{pr_data.get('number')} 的评论...")
        self._fetch_comments_async(pr_data)

    def _fetch_comments_async(self, pr_data: dict) -> None:
        """异步获取 PR 评论"""
        import logging
        logger = logging.getLogger(__name__)

        def _fetch():
            # 调用 GitCode API 获取评论
            settings = load_settings()
            token = settings.gitcode_token
            if not token:
                raise ValueError("未配置 GitCode Token")

            owner = pr_data.get("owner")
            repo = pr_data.get("repo")
            number = pr_data.get("number")

            if not all([owner, repo, number]):
                raise ValueError("PR 信息不完整，无法获取评论")

            logger.info(f"获取 PR #{number} 的评论 (owner={owner}, repo={repo})")

            try:
                client = _get_client(token, owner=owner, repo=repo)
                comments = client.pulls.list_comments(number=number, per_page=100)
                logger.info(f"获取到 {len(comments)} 条评论")
            except Exception as e:
                logger.error(f"获取评论失败: {e}")
                raise

            result = []
            for c in comments:
                # 获取评论者信息
                user = getattr(c, "user", None)
                reviewer = getattr(user, "login", "") or getattr(user, "name", "未知")

                # 获取评论内容
                body = getattr(c, "body", "") or ""

                # 获取文件路径和位置
                path = getattr(c, "path", "")
                position = getattr(c, "position", "")

                # 获取回复（通过 list_comments 的回复字段判断）
                # 注意：GitCode API 没有 list_discussions 方法
                # 评论是否已解决，通过后续是否有人工回复来判断
                replies = []

                result.append({
                    "id": getattr(c, "id", 0),
                    "reviewer": reviewer,
                    "body": body,
                    "path": path,
                    "position": position,
                    "replies": replies,
                })

            logger.info(f"处理完成，共 {len(result)} 条评论")
            return result

        # 使用普通线程执行（_fetch 是同步函数，不是协程）
        def _run_in_thread():
            try:
                result = _fetch()
                self._on_comments_loaded(result)
            except Exception as e:
                logger.error(f"获取评论失败: {e}")
                self._on_fetch_failed(str(e))

        thread = threading.Thread(target=_run_in_thread, daemon=True)
        thread.start()

    def _on_comments_loaded(self, comments: list[dict]) -> None:
        """评论加载完成"""
        self._comments = comments
        self._render_comments()
        unresolved = sum(1 for c in comments if not c.get("replies"))
        self.status_label.setText(
            f"共 {len(comments)} 条评论，未解决: {unresolved} 条"
        )

    def _on_fetch_failed(self, msg: str) -> None:
        """获取失败"""
        self.log_signal.emit(f"获取 PR 评论失败: {msg}\n")
        self.status_label.setText(f"获取评论失败: {msg}")

    def _render_comments(self) -> None:
        """渲染评论到 MarkdownPreview"""
        if not self._comments:
            self.comment_preview.set_markdown("*暂无评论*")
            return

        lines = []
        for comment in self._comments:
            is_resolved = bool(comment.get("replies"))
            status_icon = "✅" if is_resolved else "❌"
            reviewer = comment.get("reviewer", "未知")
            body = comment.get("body", "")
            path = comment.get("path", "")
            position = comment.get("position", "")

            lines.append(f"### {status_icon} {reviewer}")
            lines.append(f"**文件:** `{path}`  **行:** {position}")
            lines.append(f"**评论:** {body}")

            if is_resolved:
                replies = comment.get("replies", [])
                for reply in replies:
                    lines.append(f"> 💬 **{reply.get('user', '未知')}:** {reply.get('body', '')}")
            else:
                lines.append("> ⚠️ **未解决** - 暂无回复")

            lines.append("---")

        self.comment_preview.set_markdown("\n".join(lines))

    def _on_batch_solve(self) -> None:
        """批量解决未解决的评论"""
        if not self._comments:
            QMessageBox.information(self, tr("提示"), tr("当前没有评论需要解决"))
            return

        unresolved = [c for c in self._comments if not c.get("replies")]
        if not unresolved:
            QMessageBox.information(self, tr("提示"), tr("所有评论都已解决"))
            return

        prompt = self.ai_prompt.toPlainText().strip()
        if not prompt:
            QMessageBox.information(self, tr("提示"), tr("请输入 AI 提示词"))
            return

        # 获取当前选中的 PR
        pr_data = self.pr_combo.currentData()
        if not pr_data:
            QMessageBox.information(self, tr("提示"), tr("请先选择 PR"))
            return

        self.log_signal.emit(f"开始批量解决 {len(unresolved)} 条未解决评论...\n")

        # 在线程中执行
        def _solve_in_thread():
            try:
                self._solve_comments(pr_data, unresolved, prompt)
            except Exception as e:
                self.log_signal.emit(f"批量解决失败: {e}\n")

        thread = threading.Thread(target=_solve_in_thread, daemon=True)
        thread.start()

    def _solve_comments(self, pr_data: dict, comments: list[dict], prompt: str) -> None:
        """解决评论的完整流程"""
        import logging
        logger = logging.getLogger(__name__)

        settings = load_settings()
        token = settings.gitcode_token
        if not token:
            raise ValueError("未配置 GitCode Token")

        owner = pr_data.get("owner")
        repo = pr_data.get("repo")
        number = pr_data.get("number")

        client = _get_client(token, owner=owner, repo=repo)

        for comment in comments:
            path = comment.get("path")
            position = comment.get("position")
            body = comment.get("body")

            logger.info(f"处理评论: {path}:{position} - {body}")

            # 1. 获取文件内容
            try:
                file_content = client.repo_contents.get(path=path, owner=owner, repo=repo)
                content_text = getattr(file_content, "content", "")
                logger.info(f"获取到文件内容: {len(content_text)} 字符")
            except Exception as e:
                logger.warning(f"获取文件内容失败: {e}")
                content_text = ""

            # 2. AI 分析并修改代码
            full_prompt = (
                f"{prompt}\n\n"
                f"文件路径: {path}\n"
                f"评论位置: 第 {position} 行\n"
                f"评论内容: {body}\n\n"
                f"当前文件内容:\n```\n{content_text}\n```\n\n"
                f"请修改代码以解决评论中的问题，并返回修改后的完整代码。"
            )

            # 使用 AI 修改代码
            ai_result = self._call_ai_for_code(full_prompt)
            if ai_result:
                logger.info(f"AI 修改完成: {len(ai_result)} 字符")

                # 3. 提交修改
                try:
                    # 获取当前文件的 SHA
                    current_file = client.repo_contents.get(path=path, owner=owner, repo=repo)
                    sha = getattr(current_file, "sha", "")

                    # 提交修改
                    client.repo_contents.update(
                        path=path,
                        content=ai_result,
                        message=f"fix: 解决 PR #{number} 的评论问题",
                        sha=sha,
                        owner=owner,
                        repo=repo,
                    )
                    logger.info(f"代码修改已提交: {path}")
                except Exception as e:
                    logger.error(f"提交代码修改失败: {e}")

            # 4. 回复评论
            try:
                client.pulls.create_comment(
                    number=number,
                    body=f"已按评论修改代码。\n\n{ai_result[:200]}..." if ai_result else "已修改代码",
                    owner=owner,
                    repo=repo,
                    path=path,
                    position=position,
                )
                logger.info(f"评论已回复: {path}:{position}")
            except Exception as e:
                logger.error(f"回复评论失败: {e}")

        self.log_signal.emit("批量解决完成\n")

    def _call_ai_for_code(self, prompt: str) -> str:
        """调用 AI 修改代码"""
        import queue

        result_queue = queue.Queue()

        def on_output(text: str, subtype: str = "") -> None:
            if subtype == 'success':
                result_queue.put(text)  # Only complete results, never model/status diagnostics.

        def on_error(text: str) -> None:
            if text:
                result_queue.put(f"ERROR:{text}")

        from core.ai_module.ai_config import load_config
        project_dir = os.path.join(load_settings().workspace_dir, self._current_project)
        project_config = load_config(project_dir)
        config = ClaudeConfig(
            spec_review_enabled=self._spec_review_enabled,
            on_ask_user=lambda question_id, payload: self.ai_question_signal.emit(question_id, payload),
            enable_ask_user=False, enable_user_tool=False,
            system_prompt="你是一个代码审查助手，帮助开发者解决 PR 评论中的问题。请直接返回修改后的代码，不要添加解释。",
            model=project_config.model,
            cwd=project_dir,
            env_vars=project_config.env_vars,
            fallback_model=project_config.fallback_model or None,
        )

        from uuid import uuid4
        from core.ai_module.client import remove_client
        client_key = 'pr-review:' + uuid4().hex
        try:
            run_claude(
                user_prompt=prompt,
                config=config,
                on_output=on_output,
                on_error=on_error,
                on_finished=lambda _code: result_queue.put(''),
                client_key=client_key,
            )
            # Review can legitimately wait beyond the old 60-second limit.
            result = result_queue.get()
            if result.startswith("ERROR:"):
                return ""
            return result
        finally:
            remove_client(client_key)
