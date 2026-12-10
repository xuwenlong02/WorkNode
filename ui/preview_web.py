"""web 围栏的 HTTP 作业：PreviewCommandRunner 登记的执行器之一。

请求规格、响应排版都在 ``core.md_plugins.web``（纯逻辑，不联网）；这里只做 I/O——把请求发出去，
把拿回的结果排好版交回 runner，结果块、落盘日志、执行事件都沿用命令执行那一套。

- 预览里改过的请求体优先（runner 放在 ``job.command``），其余取围栏渲染时登记的规格；
- 用户点 ⏹ 时 runner 调 ``job.interrupt``：取消正在等的那次异步请求，等待立刻结束。
  每个作业在自己的线程里跑一个私有的 asyncio 事件循环——同步客户端从别的线程关连接池
  叫不醒卡在接收上的线程（实测要等对端自己断开）；
- 响应体最多读 ``MAX_BODY_BYTES``，超大的文件只取前面一部分并注明。
- 响应对象留在 ``job.response``（连接失败 / 超时 / 被取消时没有）：「添加插件」的测试面板靠它
  在「按解析显示」和「原始响应」之间切换，不用重发。
- 围栏写了 ``output`` 时，收到的响应体原样另存到项目内的这个文件（:func:`save_response_body`）——
  结果块里显示的那份最多 6 万字符，要完整的内容走这条路。
"""

import asyncio
import contextlib
import os
import time

import httpx

from core.md_plugins.web import (
    EXECUTOR,
    WebRequest,
    WebResponse,
    human_size,
    is_binary_type,
    looks_binary,
)
from ui.preview_exec import _STOPPED_EXIT

#: 响应体最多读这么多字节
MAX_BODY_BYTES = 20 * 1024 * 1024
#: 类型不明（没有 Content-Type 或 octet-stream）时再看内容像不像二进制
_UNTYPED = ("", "application/octet-stream", "binary/octet-stream")


def execute_web(job, emit) -> tuple[str, int]:
    """runner 的执行器入口：``job.payload["request"]`` 是围栏的请求规格，``job.command`` 是请求体。

    发完把响应对象留在 ``job.response``（没拿到响应——失败 / 超时 / 取消——时为 None），
    状态行写进 ``job.status_text``。
    """
    request = WebRequest.from_payload((job.payload or {}).get("request"), body=job.command)
    job.response = None                 # 没拿到响应（失败 / 超时 / 取消）时就保持 None
    job.subject = f"请求: {request.method} {request.url}"
    job.command_label = "请求体"
    started = time.perf_counter()
    try:
        reply, raw, truncated = asyncio.run(_exchange(request, job))
    except asyncio.CancelledError:
        return "⏹ 请求已停止", _STOPPED_EXIT
    except httpx.TimeoutException:
        return _failed(job, f"请求超时：{request.timeout:g} 秒内没有拿到完整响应\n{request.method} {request.url}")
    except httpx.HTTPError as exc:
        return _failed(job, f"请求失败：{request.method} {request.url}\n{type(exc).__name__}: {exc}\n"
                            "检查地址和端口、网络连接；默认不走系统代理，需要代理时在围栏里加 proxy: true")
    kind = reply.headers.get("content-type", "")
    binary = (is_binary_type(kind) if kind not in _UNTYPED else looks_binary(raw)) and bool(raw)
    response = WebResponse(
        status=reply.status_code, reason=reply.reason_phrase,
        # raw 保留响应头原来的大小写（httpx 的 Headers 会统一成小写）
        headers=tuple((name.decode("latin-1"), value.decode("latin-1")) for name, value in reply.headers.raw),
        content_type=kind,
        text="" if binary else raw.decode(reply.charset_encoding or "utf-8", errors="replace"),
        size=len(raw), elapsed=time.perf_counter() - started, binary=binary, truncated=truncated)
    job.response = response
    job.status_text = response.status_text()
    # output 参数：完整响应体（未解析、未截断）另存一份；说明行排在最前，长响应里也一眼看得到
    saved = save_response_body(job, request, raw, truncated) if request.output else ""
    body = response.render(request)
    return f"{saved}\n{body}" if saved else body, response.exit_code()


def save_response_body(job, request: WebRequest, raw: bytes, truncated: bool = False) -> str:
    """``output`` 参数：把收到的响应体原样（未解析、未截断）写进项目内的这个文件，返回写进结果的说明行。

    只写项目目录之内（``job.cwd`` 是预览绑定的项目根）；没有项目目录（「添加插件」/「插件设置」的
    测试请求）就不写、如实说明。失败只影响这一行，不改请求本身的退出码。
    """
    note = f"响应体已另存: {request.output}（{human_size(len(raw))}）"
    if truncated:
        note += "，响应体超过上限、只读到前面一部分"
    root = getattr(job, "cwd", "") or ""
    if not root:
        return f"响应体另存: 测试请求不写文件——在预览里点 ▶ 执行时才写入 {request.output}"
    base = os.path.normcase(os.path.realpath(root))
    target = os.path.normcase(os.path.realpath(os.path.join(root, request.output)))
    if not target.startswith(base.rstrip(os.sep) + os.sep):
        return f"[错误] 响应体没有另存：output 必须是项目内的相对路径（{request.output}）"
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "wb") as handle:
            handle.write(raw)
    except OSError as exc:
        return f"[错误] 响应体另存失败：{exc}"
    return note


async def _exchange(request: WebRequest, job) -> tuple:
    """发一次请求并读完响应体，返回 (响应, 正文字节, 是否没读完)。被取消时抛 CancelledError。"""
    # 默认不走系统 / 环境变量里的代理：局域网设备直连才通；要代理时围栏里写 proxy: true
    async with httpx.AsyncClient(timeout=request.timeout, verify=request.verify,
                                 follow_redirects=request.redirects, trust_env=request.proxy) as client:
        loop, task = asyncio.get_running_loop(), asyncio.current_task()

        def interrupt():
            # runner 在 UI 线程调它：把取消排进这个事件循环，卡在网络等待上的协程立刻醒来
            with contextlib.suppress(RuntimeError):     # 事件循环已经收尾
                loop.call_soon_threadsafe(task.cancel)

        job.interrupt = interrupt
        if job.cancelled.is_set():        # 点 ⏹ 早于这次登记：登记完立刻取消
            task.cancel()
        try:
            async with client.stream(request.method, request.url, headers=list(request.headers),
                                     content=request.body.encode("utf-8") or None) as reply:
                raw, truncated = await _read_body(reply)
        finally:
            job.interrupt = None
    return reply, raw, truncated


async def _read_body(reply) -> tuple[bytes, bool]:
    """读完响应体，超过上限就停在原地：返回 (内容, 是否没读完)。"""
    chunks, received, truncated = [], 0, False
    async for chunk in reply.aiter_bytes():
        room = MAX_BODY_BYTES - received
        if len(chunk) > room:
            chunks.append(chunk[:room])
            truncated = True
            break
        chunks.append(chunk)
        received += len(chunk)
    return b"".join(chunks), truncated


def _failed(job, text: str) -> tuple[str, int]:
    job.status_text = "❌ " + text.splitlines()[0]
    return text, 1


__all__ = ["EXECUTOR", "MAX_BODY_BYTES", "execute_web", "save_response_body"]
