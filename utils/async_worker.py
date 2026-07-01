"""异步任务执行器 - 用 QThread 跑 asyncio 协程，避免阻塞 UI

支持两种用法：
1. 一次性：worker = AsyncWorker(coro_factory); finished -> result
2. 流式：协程接受 on_batch 回调，每批数据通过 progress 信号实时回传主线程

用法示例（流式）：
    def make_coro(on_batch):
        return async_list_merge_requests(owner, repo, token, on_batch=on_batch)
    worker = AsyncWorker(make_coro, with_progress=True)
    worker.progress.connect(on_batch_handler)  # on_batch_handler(batch_list)
    worker.finished.connect(on_done)
    worker.start()
"""

from typing import Any, Callable

from PyQt6.QtCore import QThread, pyqtSignal


class AsyncWorker(QThread):
    """在独立线程中运行 asyncio 协程，结果通过信号回主线程。"""

    finished = pyqtSignal(object)  # 协程返回值
    failed = pyqtSignal(str)       # 异常消息
    progress = pyqtSignal(object)  # 流式批次数据（通过 on_batch 回调触发）

    def __init__(self, coro_factory: Callable[..., Any], parent=None, with_progress: bool = False):
        """
        Args:
            coro_factory: 返回协程的可调用对象。
                with_progress=True 时，工厂会被传入 on_batch 回调：
                coro_factory(on_batch) → 协程
                协程内部每拿到一批数据就 await/on_batch_call(batch)。
            with_progress: 是否启用流式批次回调。
        """
        super().__init__(parent)
        self._coro_factory = coro_factory
        self._with_progress = with_progress

    def run(self) -> None:
        """线程入口：新建事件循环运行协程。"""
        from core.gitcode_api import run_async
        try:
            if self._with_progress:
                # on_batch 在 worker 线程被调用，通过 progress 信号转发到主线程
                def on_batch(batch):
                    self.progress.emit(batch)
                coro = self._coro_factory(on_batch)
            else:
                coro = self._coro_factory()
            result = run_async(coro)
            self.finished.emit(result)
        except Exception as e:
            self.failed.emit(str(e))
