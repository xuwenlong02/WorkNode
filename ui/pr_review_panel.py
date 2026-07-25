"""PR 检视界面 - 显示 PR Review（审阅），支持 AI 批量解决

功能：
1. 顶部 AI 提示词输入框
2. 下方一行：左侧 PR 下拉框，右侧"批量解决"按钮
3. 下方 MarkdownPreview 显示 PR Review（审阅）
4. 审阅状态判断：通过 list_reviews 获取，包括 approved / changes_requested / commented / pending
"""

import os
import threading
import base64
import re
from typing import Optional, Callable

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox,
    QPushButton, QLabel, QTextEdit, QMessageBox,
)

from config.settings import load_settings, save_settings
from ui.markdown_preview import MarkdownPreview
from core.gitcode_api import _get_client
from core.ai_module.config import ClaudeConfig


class PRReviewPanel(QWidget):
    """PR 检视面板"""

    log_signal = pyqtSignal(str)
    comments_loaded_signal = pyqtSignal(list)   # 跨线程：评论加载完成
    fetch_failed_signal = pyqtSignal(str)        # 跨线程：获取失败

    def __init__(self, parent=None, ai_runner: Callable | None = None):
        super().__init__(parent)
        self._current_project: str = ""
        self._pr_list: list[dict] = []  # PR 列表
        self._comments: list[dict] = []  # 当前 PR 的评论
        self._ai_runner: Callable | None = ai_runner  # 外部注入的统一 AI 调用接口
        self._setup_ui()
        # 连接跨线程信号到主线程槽
        self.comments_loaded_signal.connect(self._on_comments_loaded)
        self.fetch_failed_signal.connect(self._on_fetch_failed)

    # ------------------------------------------------------------------
    # UI 构建
    # ------------------------------------------------------------------
    def _setup_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setSpacing(12)
        layout.setContentsMargins(12, 12, 12, 12)

        # ---- 1. AI 提示词输入框 ----
        layout.addWidget(QLabel("AI 提示词:"))
        self.ai_prompt = QTextEdit()
        self.ai_prompt.setPlaceholderText(
            "请输入 AI 提示词，用于批量解决 PR 评论..."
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

        action_layout.addWidget(QLabel("选择 PR:"))
        self.pr_combo = QComboBox()
        self.pr_combo.setMinimumWidth(300)
        self.pr_combo.setPlaceholderText("选择要检视的 PR...")
        self.pr_combo.currentIndexChanged.connect(self._on_pr_selected)
        action_layout.addWidget(self.pr_combo, 1)

        self.refresh_pr_btn = QPushButton("🔄 更新")
        self.refresh_pr_btn.setToolTip("重新加载 PR 列表")
        self.refresh_pr_btn.clicked.connect(self._on_refresh_pr)
        action_layout.addWidget(self.refresh_pr_btn)

        self.batch_solve_btn = QPushButton("🤖 批量解决")
        self.batch_solve_btn.setToolTip("使用 AI 批量解决未回复的评论")
        self.batch_solve_btn.clicked.connect(self._on_batch_solve)
        action_layout.addWidget(self.batch_solve_btn)

        layout.addLayout(action_layout)

        # ---- 3. 状态标签 ----
        self.status_label = QLabel("请选择项目并选择 PR")
        self.status_label.setStyleSheet("color: #7f8c8d;")
        layout.addWidget(self.status_label)

        # ---- 4. MarkdownPreview 显示审阅 ----
        layout.addWidget(QLabel("PR 审阅:"))
        self.comment_preview = MarkdownPreview()
        self.comment_preview.set_project_path("")
        layout.addWidget(self.comment_preview, 1)

    # ------------------------------------------------------------------
    # 公共接口
    # ------------------------------------------------------------------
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
        self.comment_preview.set_markdown("*请选择 PR 查看审阅*")
        self.status_label.setText("请选择项目并选择 PR")

    def _on_refresh_pr(self) -> None:
        """刷新 PR 列表"""
        if not self._current_project:
            self.status_label.setText("请先选择项目")
            return
        # 发出信号通知外部重新加载 PR 列表
        self.log_signal.emit(f"刷新项目 '{self._current_project}' 的 PR 列表\n")
        # 这里可以通过信号通知 WorkProductsPanel 重新加载
        # 暂时先清空，等待外部重新设置
        self.pr_combo.clear()
        self.status_label.setText("PR 列表已刷新，请重新选择项目")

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
        """选择 PR 后加载审阅"""
        if index < 0:
            return
        pr_data = self.pr_combo.itemData(index)
        if not pr_data:
            return

        self.status_label.setText(f"正在加载 PR #{pr_data.get('number')} 的审阅...")
        self._fetch_reviews_async(pr_data)

    def _fetch_reviews_async(self, pr_data: dict) -> None:
        """异步获取 PR 审阅（reviews）"""
        import logging
        logger = logging.getLogger(__name__)

        def _fetch():
            # 调用 GitCode API 获取审阅
            settings = load_settings()
            token = settings.gitcode_token
            if not token:
                raise ValueError("未配置 GitCode Token")

            owner = pr_data.get("owner")
            repo = pr_data.get("repo")
            number = pr_data.get("number")

            if not all([owner, repo, number]):
                raise ValueError("PR 信息不完整，无法获取审阅")

            logger.info(f"获取 PR #{number} 的审阅 (owner={owner}, repo={repo})")

            try:
                client = _get_client(token, owner=owner, repo=repo)
                reviews = client.pulls.list_reviews(number=number, per_page=100)
                logger.info(f"获取到 {len(reviews)} 条审阅")
            except Exception as e:
                logger.error(f"获取审阅失败: {e}")
                self.fetch_failed_signal.emit(str(e))
                return

            result = []
            for r in reviews:
                # 获取审阅者信息
                user = getattr(r, "user", None)
                reviewer = getattr(user, "login", "") or getattr(user, "name", "未知")

                # 审阅状态: approved / changes_requested / commented / pending
                state = getattr(r, "state", "") or ""
                state_map = {
                    "approved": "✅ 通过",
                    "changes_requested": "🔴 请求修改",
                    "commented": "💬 评论",
                    "pending": "⏳ 待审核",
                }
                state_display = state_map.get(state, state)

                # 审阅正文
                body = getattr(r, "body", "") or ""

                result.append({
                    "id": getattr(r, "id", 0),
                    "reviewer": reviewer,
                    "state": state,
                    "state_display": state_display,
                    "body": body,
                    "type": "review",
                })

            logger.info(f"处理完成，共 {len(result)} 条审阅")
            self.comments_loaded_signal.emit(result)

        # 使用普通线程执行（_fetch 是同步函数，不是协程）
        def _run_in_thread():
            try:
                _fetch()
            except Exception as e:
                logger.error(f"获取审阅线程异常: {e}")
                self.fetch_failed_signal.emit(str(e))

        thread = threading.Thread(target=_run_in_thread, daemon=True)
        thread.start()

    def _on_comments_loaded(self, comments: list[dict]) -> None:
        """审阅/评论加载完成（主线程槽函数）"""
        self._comments = comments
        self._render_comments()
        # 统计请求修改的审阅数量
        changes_requested = sum(1 for c in comments if c.get("state") == "changes_requested")
        self.status_label.setText(
            f"共 {len(comments)} 条审阅，请求修改: {changes_requested} 条"
        )

    def _on_fetch_failed(self, msg: str) -> None:
        """获取失败（主线程槽函数）"""
        self.log_signal.emit(f"获取 PR 审阅失败: {msg}\n")
        self.status_label.setText(f"获取审阅失败: {msg}")

    def _render_comments(self) -> None:
        """渲染审阅到 MarkdownPreview（主线程调用）"""
        if not self._comments:
            self.comment_preview.set_markdown("*暂无审阅*")
            return

        lines = []
        for review in self._comments:
            state_display = review.get("state_display", "")
            reviewer = review.get("reviewer", "未知")
            body = review.get("body", "")

            lines.append(f"### {state_display} | {reviewer}")
            if body:
                lines.append(f"**审阅意见:** {body}")
            else:
                lines.append("*无文字评语*")
            lines.append("---")

        self.comment_preview.set_markdown("\n".join(lines))

    def _on_batch_solve(self) -> None:
        """批量解决请求修改的审阅"""
        if not self._comments:
            QMessageBox.information(self, "提示", "当前没有审阅需要解决")
            return

        # 只处理 state == "changes_requested" 的审阅
        unresolved = [c for c in self._comments if c.get("state") == "changes_requested"]
        if not unresolved:
            QMessageBox.information(self, "提示", "没有请求修改的审阅")
            return

        prompt = self.ai_prompt.toPlainText().strip()
        if not prompt:
            QMessageBox.information(self, "提示", "请输入 AI 提示词")
            return

        # 获取当前选中的 PR
        pr_data = self.pr_combo.currentData()
        if not pr_data:
            QMessageBox.information(self, "提示", "请先选择 PR")
            return

        self.log_signal.emit(f"开始批量解决 {len(unresolved)} 条请求修改的审阅...\n")

        # 在线程中执行
        def _solve_in_thread():
            try:
                self._solve_reviews(pr_data, unresolved, prompt)
            except Exception as e:
                self.log_signal.emit(f"批量解决失败: {e}\n")

        thread = threading.Thread(target=_solve_in_thread, daemon=True)
        thread.start()

    def _solve_reviews(self, pr_data: dict, reviews: list[dict], prompt: str) -> None:
        """解决请求修改的审阅的完整流程"""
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

        # 获取 PR head sha 用于行内评论（提前获取，避免循环内重复请求）
        head_sha = None
        try:
            pr_detail = client.pulls.get(number=number, owner=owner, repo=repo)
            head_sha = getattr(getattr(pr_detail, "head", None), "sha", None)
        except Exception as e:
            logger.warning(f"获取 PR head sha 失败: {e}")

        for review in reviews:
            reviewer = review.get("reviewer", "未知")
            body = review.get("body", "")

            logger.info(f"处理审阅: {reviewer} - {body}")
            self.log_signal.emit(f"  处理 {reviewer} 的审阅 ...\n")

            # 1. 获取 PR 中所有被修改的文件列表
            try:
                files = client.pulls.list_files(number=number, per_page=100)
                file_paths = [getattr(f, "filename", "") for f in files if getattr(f, "filename", "")]
                logger.info(f"PR 涉及文件: {file_paths}")
            except Exception as e:
                logger.warning(f"获取 PR 文件列表失败: {e}")
                file_paths = []

            if not file_paths:
                self.log_signal.emit(f"  ✗ PR #{number} 无文件可处理\n")
                continue

            # 2. 逐个文件获取内容并尝试 AI 修改
            for path in file_paths:
                try:
                    file_content = client.contents.get(path=path, owner=owner, repo=repo)
                    content_text = getattr(file_content, "content", "") or ""
                    try:
                        content_text = base64.b64decode(content_text).decode("utf-8")
                    except Exception:
                        pass
                    sha = getattr(file_content, "sha", "")
                except Exception as e:
                    logger.warning(f"获取文件内容失败 {path}: {e}")
                    continue

                # 3. AI 分析并修改代码
                full_prompt = (
                    f"{prompt}\n\n"
                    f"文件路径: {path}\n"
                    f"审阅者: {reviewer}\n"
                    f"审阅意见: {body}\n\n"
                    f"当前文件内容:\n```\n{content_text}\n```\n\n"
                    f"请只返回修改后的完整代码，不要解释，不要 markdown 围栏。"
                )

                ai_result = self._call_ai_for_code(full_prompt)
                if not ai_result:
                    self.log_signal.emit(f"  ✗ AI 未返回结果，跳过 {path}\n")
                    continue

                logger.info(f"AI 修改完成: {len(ai_result)} 字符")
                ai_result = self._extract_code(ai_result)

                # 4. 提交修改
                try:
                    client.contents.update(
                        path=path,
                        content=base64.b64encode(ai_result.encode("utf-8")).decode("ascii"),
                        message=f"fix: 解决 PR #{number} 的审阅问题",
                        sha=sha,
                        owner=owner,
                        repo=repo,
                    )
                    logger.info(f"代码修改已提交: {path}")
                    self.log_signal.emit(f"  ✓ 已提交 {path}\n")
                except Exception as e:
                    logger.error(f"提交代码修改失败: {e}")
                    self.log_signal.emit(f"  ✗ 提交失败 {path}: {e}\n")
                    continue

            # 5. 回复审阅（通过 create_comment 在 PR 中回复）
            try:
                client.pulls.create_comment(
                    number=number,
                    body=f"已按审阅意见修改代码。\n\n审阅者: {reviewer}\n意见: {body[:200]}..." if body else "已修改代码",
                    owner=owner,
                    repo=repo,
                    path=file_paths[0] if file_paths else "",
                    position=1,
                    commit_id=head_sha,
                )
                logger.info(f"审阅已回复: {reviewer}")
            except Exception as e:
                logger.error(f"回复审阅失败: {e}")
                self.log_signal.emit(f"  ✗ 回复审阅失败: {e}\n")

        self.log_signal.emit("批量解决完成\n")
        # 刷新审阅列表
        self._fetch_reviews_async(pr_data)

    def _call_ai_for_code(self, prompt: str) -> str:
        """调用 AI 修改代码。

        优先使用外部注入的统一 AI 调用接口（如 MainWindow.run_ai），
        保持与"开始工作"界面完全一致的 AI 调用方式。
        若未注入，则回退到直接调用 run_claude。
        """
        import queue

        result_queue = queue.Queue()

        def _on_result(text: str) -> None:
            """收集 AI 最终结果"""
            result_queue.put(text)

        # 如果外部注入了统一 AI 接口，使用它（与"开始工作"界面一致）
        if self._ai_runner is not None:
            self._ai_runner(
                user_prompt=prompt,
                system_prompt="你是一个代码审查助手，帮助开发者解决 PR 审阅中的问题。请直接返回修改后的代码，不要添加解释。",
                on_result=_on_result,
            )
        else:
            # 回退：直接调用底层 run_claude（保持向后兼容）
            from core.ai_module import run_claude

            def on_output(text: str, subtype: str = "") -> None:
                if subtype == "success":
                    result_queue.put(text)

            def on_error(text: str) -> None:
                if text:
                    result_queue.put(f"ERROR:{text}")

            config = ClaudeConfig(
                system_prompt="你是一个代码审查助手，帮助开发者解决 PR 审阅中的问题。请直接返回修改后的代码，不要添加解释。",
            )

            run_claude(
                user_prompt=prompt,
                config=config,
                on_output=on_output,
                on_error=on_error,
            )

        # 等待结果
        try:
            result = result_queue.get(timeout=120)
            if result.startswith("ERROR:"):
                return ""
            return result
        except queue.Empty:
            return ""

    @staticmethod
    def _extract_code(text: str) -> str:
        """从 AI 返回中提取纯代码（去掉 markdown 围栏）"""
        # 匹配 ```lang\n...\n``` 或 ```\n...\n```
        fence = re.search(r"```(?:\w+)?\n(.*?)```", text, re.DOTALL)
        if fence:
            return fence.group(1).strip()
        return text.strip()
