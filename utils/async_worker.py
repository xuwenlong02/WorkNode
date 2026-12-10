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

import asyncio
from typing import Any, Callable

from PyQt6.QtCore import QThread, QThreadPool, QRunnable, QObject, pyqtSignal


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
        # 自己建循环，不借 core.integrations.gitcode_api.run_async：那是 GitCode 集成里的辅助函数，
        # 工具层不该反过来依赖业务集成（独立投屏包带着本模块，却不带那个集成和它的第三方库）。
        loop = asyncio.new_event_loop()
        try:
            if self._with_progress:
                # on_batch 在 worker 线程被调用，通过 progress 信号转发到主线程
                def on_batch(batch):
                    self.progress.emit(batch)
                coro = self._coro_factory(on_batch)
            else:
                coro = self._coro_factory()
            result = loop.run_until_complete(coro)
            self.finished.emit(result)
        except Exception as e:
            self.failed.emit(str(e))
        finally:
            loop.close()


# ———— 纯 CPU 绑定函数的「异步」执行（QThreadPool） ————
# AsyncWorker 是给 asyncio 协程（I/O 等待）用的；tree-sitter 解析 / 符号图构建这类
# **CPU 绑定**纯 Python 函数没有事件循环可 await，得放到 QThreadPool 跑，否则 UI 卡死。
# 这些函数经 *同一 QThreadPool 池* 并发执行，信号把结果/错误回主线程（offscreen 安全）。

class _CpuSignals(QObject):
    """CPU worker 的信号载体（QObject 必须有）；调用方须持有它，勿让 GC 提前回收。"""
    finished = pyqtSignal(object)
    failed = pyqtSignal(str)


class _CpuRunnable(QRunnable):
    """在池某线程上执行一个同步 callable，结果经信号回主线程。"""

    def __init__(self, fn, args, kwargs, signals):
        super().__init__()
        self._fn = fn
        self._args = args
        self._kwargs = kwargs
        self._signals = signals

    def run(self) -> None:
        try:
            result = self._fn(*self._args, **self._kwargs)
        except Exception as e:  # noqa: BLE001
            self._signals.failed.emit(f"{type(e).__name__}: {e}")
        else:
            self._signals.finished.emit(result)


def run_cpu(fn: Callable, on_result: Callable[[Any], None], on_error: Callable[[str], None] | None = None,
            args: tuple = (), kwargs: dict | None = None) -> _CpuSignals:
    """在 ``QThreadPool`` 上运行 CPU 绑定函数，完成后经信号回主线程。

    返回值是 ``_CpuSignals`` —— 调用方务必持有它（失败被回收则信号丢）；绝不在
    offscreen 沙箱里调 ``processEvents``（原生崩溃，见 memory）。签名不变——函数原型
    ``fn(*args, **kwargs)``，默认在全局线程池上排队执行。
    """
    signals = _CpuSignals()
    signals.finished.connect(on_result)
    if on_error is not None:
        signals.failed.connect(on_error)
    runnable = _CpuRunnable(fn, args, kwargs or {}, signals)
    QThreadPool.globalInstance().start(runnable)
    return signals
