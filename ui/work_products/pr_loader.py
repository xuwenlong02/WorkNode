"""PR 数据装载器（自 ui/work_products.py 整段搬移，行为不变）。

``PrLoader`` 把旧面板 ``_on_project_selected`` 的 PR 分支 + ``_fetch_pr_details_async``
+ ``_fetch_gitcode_prs_async`` 三段抓取链集中为一个 QObject：

- ``start(project_name, schedule_path)``：解析 schedule.md 的 PR 清单并开始抓取；
- ``prs_ready(list[PRInfo])``：数据更新（含「无 PR」时的空列表），宿主刷新表格/检视面板；
- ``status_changed(str)``：状态行文本（找 N 个 PR / 未找到 / 失败提示）；
- ``log_signal(str)``：日志上抛（宿主接 Log Dock）。

AsyncWorker parent 挂本对象，宿主页面析构时线程不悬挂。
"""

from PyQt6.QtCore import QObject, pyqtSignal

from core.project.schedule_parser import extract_prs_from_schedule, PRInfo
from core.integrations.gitcode_api import list_merge_requests
from config.settings import load_settings
from utils.async_worker import AsyncWorker


class PrLoader(QObject):
    """PR 清单解析 + GitCode 详情异步抓取"""

    log_signal = pyqtSignal(str)
    status_changed = pyqtSignal(str)
    prs_ready = pyqtSignal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._prs: list[PRInfo] = []
        self._current_project = ""

    @property
    def prs(self) -> list[PRInfo]:
        return self._prs

    @property
    def current_project(self) -> str:
        return self._current_project

    # ------------------------------------------------------------------
    # 入口
    # ------------------------------------------------------------------
    def start(self, project_name: str, schedule_path: str) -> None:
        """解析 schedule.md 中的 PR 清单并启动详情抓取"""
        self._current_project = project_name
        try:
            self._prs = extract_prs_from_schedule(schedule_path)
        except Exception as e:
            # 读取失败：保留上次表格数据不动，只报状态
            self.status_changed.emit(f"读取 schedule.md 失败: {e}")
            self.log_signal.emit(f"读取 schedule.md 失败: {e}\n")
            return

        if not self._prs:
            self.status_changed.emit(f"项目 '{project_name}' 的 schedule.md 中未找到 PR")
            self.prs_ready.emit([])
            return

        self.status_changed.emit(f"项目 '{project_name}' 共找到 {len(self._prs)} 个 PR，正在获取详细信息...")
        self._fetch_pr_details_async()

    # ------------------------------------------------------------------
    # 详情抓取（原 _fetch_pr_details_async 整段搬移）
    # ------------------------------------------------------------------
    def _fetch_pr_details_async(self) -> None:
        """根据 PR 类型获取详细信息"""
        gitcode_prs = [p for p in self._prs if p.is_gitcode]
        non_gitcode_prs = [p for p in self._prs if not p.is_gitcode]

        # 非 GitCode PR 直接使用原始行
        for pr in non_gitcode_prs:
            pr.title = pr.raw_line

        if not gitcode_prs:
            # 全部是非 GitCode PR，直接显示
            self.prs_ready.emit(self._prs)
            self._update_status()
            return

        # 有 GitCode PR，尝试获取详细信息
        settings = load_settings()
        token = settings.gitcode_token
        if not token:
            # 没有 Token，直接显示基本信息并提示
            for pr in gitcode_prs:
                pr.error = "未配置 GitCode Token，无法获取详情"
            self.prs_ready.emit(self._prs)
            self._update_status()
            return

        # 先显示基本信息（标题用 raw_line 占位），再异步获取详情
        self.prs_ready.emit(self._prs)
        self._fetch_gitcode_prs_async(gitcode_prs, token)

    def _fetch_gitcode_prs_async(self, prs: list[PRInfo], token: str) -> None:
        """异步获取 GitCode PR 详细信息"""

        def _fetch():
            # 按 (owner, repo) 分组批量查询
            repo_groups: dict[tuple[str, str], list[PRInfo]] = {}
            for pr in prs:
                key = (pr.owner, pr.repo)
                if key not in repo_groups:
                    repo_groups[key] = []
                repo_groups[key].append(pr)

            results = []
            for (owner, repo), group_prs in repo_groups.items():
                try:
                    mrs = list_merge_requests(owner, repo, token, state="all", days=365)
                    mr_map = {mr.iid: mr for mr in mrs}
                    for pr in group_prs:
                        mr = mr_map.get(pr.number)
                        if mr:
                            pr.title = mr.title
                            pr.author = mr.author_name
                            pr.state = mr.state
                            pr.created_at = mr.created_at
                            pr.merged_at = mr.merged_at
                            pr.url = mr.url
                            pr.mergeable = mr.mergeable
                        else:
                            pr.error = "在 GitCode 上未找到该 PR"
                        results.append(pr)
                except Exception as e:
                    for pr in group_prs:
                        pr.error = f"API 查询失败: {e}"
                        results.append(pr)
            return results

        # AsyncWorker parent 挂本对象：宿主页面析构时线程不悬挂
        self._worker = AsyncWorker(_fetch, self)
        self._worker.finished.connect(self._on_gitcode_prs_fetched)
        self._worker.failed.connect(self._on_fetch_failed)
        self._worker.start()

    def _on_gitcode_prs_fetched(self, _result: list) -> None:
        """GitCode 详情抓取完成"""
        self.prs_ready.emit(self._prs)
        self._update_status()

    def _on_fetch_failed(self, msg: str) -> None:
        """抓取失败"""
        self.log_signal.emit(f"获取 PR 详情失败: {msg}\n")
        self.status_changed.emit(f"获取 PR 详情失败: {msg}")

    def _update_status(self) -> None:
        """更新状态栏（原文案整段保留）"""
        gitcode_count = sum(1 for pr in self._prs if pr.is_gitcode)
        non_gitcode_count = len(self._prs) - gitcode_count
        self.status_changed.emit(
            f"项目 '{self._current_project}' 共 {len(self._prs)} 个 PR "
            f"(GitCode: {gitcode_count}, 其他: {non_gitcode_count})"
        )
