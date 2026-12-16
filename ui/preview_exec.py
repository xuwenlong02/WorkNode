"""预览内部一次性命令执行（隐藏 PTY，零 WebEngine 依赖）。

markdown_preview 的 ▶ 执行按钮不再把命令发进 Dock 终端，而是经
``PreviewCommandRunner`` 在预览内部执行：每条命令独立拉一个隐藏 PTY
跑完即退——**进程退出 = 命令完成**（真实退出码，取代 Dock 终端时代的
提示符启发式），结果块渲染在预览页代码块下方（见 markdown_preview），
输出全文落盘 ``<项目>/.worknode/output/exec_*.log``。

线程模型（对齐 terminal_widget._read_loop / ai_module.client 的既有惯例）：
每作业一个 daemon ``threading.Thread``（spawn → read → 收尾），无长驻事件
循环故不用 QThread；``PreviewCommandRunner`` 是 UI 线程 QObject，信号从
工作线程 emit、Qt 自动队列回 UI 线程。队列/停止等共享状态用
``threading.Lock`` 保护（run/stop 来自 UI 线程，worker 收尾自工作线程）。

退出码语义（job_finished 第二参）：
- 进程真实退出码（bash -c / wsl 透传最后一条命令的码）；
- PowerShell ``-Command`` 仅在显式 ``exit N`` 或终止性错误时非零——
  链式命令建议显式 ``exit $LASTEXITCODE``；
- ``-1`` = 用户点 ⏹ 停止（哨兵，真实进程不会返回）；
- ``1`` = spawn 失败 / 退出码拿不到（pywinpty exitstatus 终止后才有效，
  取不到按失败处理，宁严勿漏）。

不走终端的作业（web 围栏的 HTTP 请求等）经 :meth:`PreviewCommandRunner.register_executor`
登记：排队、停止、落盘、执行事件都沿用这一套，只有「怎么执行」换成执行器自己——
``execute(job, emit) -> (输出, 退出码)``，细节见该方法说明。
"""

import os
import shutil
import tempfile
import threading
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable

from PyQt6.QtCore import QObject, pyqtSignal

from core.terminal_output import strip_terminal_output as strip_output
from core.diagnostics.problems import ProblemMatcher
from core.execution.events import publish
from core.execution.output import ControlFilter

# ──────────────────────────── 常量 ────────────────────────────

#: 每个作业统一控制台、管道输入/输出编码；环境变量让 Python 子进程
#: 在重定向输出时也使用 UTF-8。前缀同时用于 -Command 和临时 .ps1。
_PS_UTF8_PREFIX = (
    "[Console]::InputEncoding=[System.Text.UTF8Encoding]::new($false);"
    "[Console]::OutputEncoding=[System.Text.UTF8Encoding]::new($false);"
    "$OutputEncoding=[Console]::OutputEncoding;"
    "$env:PYTHONIOENCODING='utf-8';"
    "$env:PYTHONUTF8='1';"
)

#: 超过该长度走临时脚本（Windows 命令行 ~32k 上限留余量；spawn 虽收
#: 列表，ConPTY 对超长单参仍有风险）
_INLINE_CMD_LIMIT = 7000

#: 用户停止的哨兵退出码（真实进程不会返回 -1）
_STOPPED_EXIT = -1

#: 退出码拿不到时的兜底（非零 → 链按失败处理）
_UNKNOWN_EXIT = 1

#: 输出中间快照的节流间隔（≤5 次/秒，UI 不刷屏）
_EMIT_INTERVAL = 0.2

#: PTY 列宽：宽列减少输出被 80 列人为折行（落盘/显示都更干净）
_PTY_DIMENSIONS = (24, 200)


# ──────────────────────────── 纯函数 ────────────────────────────

def win_to_wsl_path(win_path: str) -> str:
    """Windows 路径 → WSL 路径（C:\\x → /mnt/c/x）。"""
    normalized = win_path.replace("\\", "/")
    if len(normalized) >= 2 and normalized[1] == ":":
        drive = normalized[0].lower()
        rest = normalized[2:].strip("/")
        return f"/mnt/{drive}/{rest}"
    return normalized


def win_to_gitbash_path(win_path: str) -> str:
    """Windows 路径 → Git Bash 路径（C:\\x → /c/x，区别于 WSL 的 /mnt/c）。"""
    normalized = win_path.replace("\\", "/")
    if len(normalized) >= 2 and normalized[1] == ":":
        drive = normalized[0].lower()
        rest = normalized[2:].strip("/")
        return f"/{drive}/{rest}"
    return normalized


def compose_argv(terminal_key: str, command: str, cwd: str = "",
                 script_path: str = "") -> list[str]:
    """按终端类型组一次性执行的 argv。

    terminal_key ∈ powershell/wsl/gitbash（core.md_plugins.exec_fences.EXEC_TERMINAL_ALIASES
    的归一值）；未知 key 抛 ``ValueError``（调用方 ``run()`` 捕获后拒绝受理）。
    多行命令经 ``-Command`` / ``bash -c`` 的**单 argv 直传**（PtyProcess.spawn
    收列表，无引号拆分问题）；仅超长命令由 ``write_temp_script`` 落脚本后
    以 ``script_path`` 传入换 -File / bash 脚本模式。
    """
    key = (terminal_key or "").strip().lower()
    if key == "powershell":
        argv = ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive"]
        if script_path:
            # 脚本模式：UTF8 前缀已写进 .ps1 头部（见 write_temp_script）
            return argv + ["-File", script_path]
        return argv + ["-Command", _PS_UTF8_PREFIX + command]
    if key == "wsl":
        argv = ["wsl.exe"]
        if cwd:
            argv += ["--cd", cwd]
        if script_path:
            return argv + ["bash", win_to_wsl_path(script_path)]
        return argv + ["bash", "-c", command]
    if key == "gitbash":
        from ui.terminal_widget import find_git_bash
        bash = find_git_bash()
        if script_path:
            return [bash, "-lc", win_to_gitbash_path(script_path)]
        return [bash, "-lc", command]
    raise ValueError(f"未知的终端类型: {terminal_key}")


def write_temp_script(terminal_key: str, command: str) -> str:
    """超长命令兜底：写临时脚本并返回路径（.ps1 带 BOM / .sh 带 shebang）。

    PowerShell 5.1 无 BOM 会按 ANSI 读 UTF-8 中文；bash 相反，BOM 会进
    首行命令故必须无 BOM。调用方在作业结束后负责删除。
    """
    key = (terminal_key or "").strip().lower()
    suffix = ".ps1" if key == "powershell" else ".sh"
    fd, path = tempfile.mkstemp(suffix=suffix, prefix="wb_exec_")
    os.close(fd)
    encoding = "utf-8-sig" if key == "powershell" else "utf-8"
    with open(path, "w", encoding=encoding, newline="\n") as f:
        if key == "powershell":
            f.write(_PS_UTF8_PREFIX + "\n")
        else:
            f.write("#!/usr/bin/env bash\n")
        f.write(command)
    return path


def exec_log_filename(seq: int, terminal_key: str, timestamp: str) -> str:
    """输出落盘文件名：``exec_<时间戳>_<序号>_<类型>.log``。"""
    return f"exec_{timestamp}_{seq:03d}_{terminal_key}.log"


def write_exec_log(project_dir: str, filename: str, terminal_key: str,
                   command: str, output: str, exit_code: int, *,
                   subject: str = "", command_label: str = "命令") -> str | None:
    """完整输出落盘 ``<project_dir>/.worknode/output/<filename>``。

    头部 4 行元信息（时间/终端/退出码/命令）+ 分隔线 + 输出全文（ANSI 已剥）。
    ``subject`` / ``command_label`` 给不走终端的作业换掉第 2、4 行的说法
    （如「请求: POST https://…」「请求体:」），空值 = 终端命令的原样。
    失败静默返回 None（对齐 core/ai_module/ai_output.py 风格，绝不影响执行流程）。
    """
    try:
        out_dir = os.path.join(project_dir, ".worknode", "output")
        os.makedirs(out_dir, exist_ok=True)
        path = os.path.join(out_dir, filename)
        header = (
            f"时间: {time.strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"{subject or f'终端: {terminal_key}'}\n"
            f"退出码: {exit_code}\n"
            f"{command_label}: {command.strip() or '(空)'}\n"
            f"{'─' * 60}\n"
        )
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(header + output)
        return path
    except OSError:
        return None


# ──────────────────────────── Runner ────────────────────────────

@dataclass
class _ExecJob:
    """一个待执行/在执行的命令作业。"""
    job_id: str
    terminal_key: str
    command: str
    script_path: str = field(default="")   # 超长命令的临时脚本（worker 填，收尾删）
    raw_log_path: str = ""
    # 以下几项只有登记的执行器（非终端作业，如 web 围栏的 HTTP 请求）用得到
    payload: dict = field(default_factory=dict)   # 执行器自己的参数
    label: str = ""                               # 执行事件里的任务名（空 = 围栏 · 类型）
    interrupt: Callable | None = None             # 用户点 ⏹ 时从 UI 线程调用，打断等待
    cancelled: threading.Event = field(default_factory=threading.Event)   # 点过 ⏹（早于 interrupt 登记也算）
    status_text: str = ""                         # 结果块的状态行（空 = 按退出码显示 exit N）
    subject: str = ""                             # 落盘文件第 2 行（空 = 终端: 类型）
    command_label: str = "命令"                    # 落盘文件第 4 行的标签
    cwd: str = ""                                 # 执行器自己落文件时用的项目根（空 = 没有项目目录）


def _default_spawn(argv: list[str], cwd: str, *, environment=None):
    """默认 PTY 拉起：环境与 Dock 终端同源（注册表 Machine+User 合并）。"""
    from winpty import PtyProcess
    from ui.terminal_widget import _build_full_environment
    env = _build_full_environment()
    if environment is not None:
        env.update(environment)
        if os.path.basename(argv[0]).lower() == 'wsl.exe':
            # A second shell would expand $WN_* into command source before bash -c.
            index = argv.index('bash')
            argv = [*argv[:index], '--exec', *argv[index:]]
            env['WSLENV'] = ':'.join(filter(None, [env.get('WSLENV'), *environment]))
    return PtyProcess.spawn(
        argv, cwd=cwd or None, env=env,
        dimensions=_PTY_DIMENSIONS,
    )


class PreviewCommandRunner(QObject):
    """预览内部命令执行器：FIFO 串行队列 + 每作业一个 daemon 线程。

    每个 MarkdownPreview 持有一个实例；用户 ▶ 按钮与本地任务链共用同一
    队列（串行保证任务链命令顺序，用户命令可能排在链命令之后——接受，
    语义写明即可）。不走终端的作业（web 围栏）经 :meth:`register_executor`
    登记后走同一个队列。
    """

    #: 中间输出快照（累计全文，UI 直接覆盖 textContent；节流 ≤5 次/秒）
    job_output = pyqtSignal(str, str)
    #: 作业完成：(job_id, 退出码, 输出文件路径)。每 job 恰好一次（finally
    #: 保证），顺序 = 提交序；路径 "" = 未落盘（无项目目录/写失败）
    job_finished = pyqtSignal(str, int, str)
    #: 执行器给出的状态行：(job_id, 文字)，如「✅ HTTP 200 OK · 0.32 秒」。
    #: 在 job_finished 之前发出，结果块收尾时沿用它而不是「exit N」
    job_outcome = pyqtSignal(str, str)

    def __init__(self, cwd: str = "", pty_spawn: Callable | None = None,
                 parent: QObject | None = None) -> None:
        super().__init__(parent)
        self._cwd = cwd
        self._pty_spawn = pty_spawn or _default_spawn
        self._executors: dict[str, Callable] = {}
        self._queue: list[_ExecJob] = []
        self._current: _ExecJob | None = None
        self._current_proc = None
        self._stop_flag = False
        self._lock = threading.Lock()
        self._seq = 0
        self._log_seq = 0
        self._closed = False
        if parent is not None:
            parent.destroyed.connect(self.shutdown)

    # ---- 配置 / 查询 ----

    def set_cwd(self, path: str) -> None:
        """设置执行工作目录（= 项目根；落盘目录由它派生 .worknode/output/）。"""
        self._cwd = path

    def register_executor(self, key: str, execute: Callable) -> None:
        """登记一种不走终端的作业（如 web 围栏的 HTTP 请求），``key`` 即 run() 的终端类型。

        ``execute(job, emit)`` 在工作线程里跑：``emit(text)`` 发一次输出快照，
        返回 ``(最终输出, 退出码)``。可以给 ``job`` 设这几项，runner 负责使用：

        - ``status_text``：结果块的状态行（如「✅ HTTP 200」），空 = 按退出码显示 exit N；
        - ``subject`` / ``command_label``：落盘文件第 2、4 行的说法（默认「终端: 类型」「命令:」）；
        - ``interrupt``：用户点 ⏹ 时从 UI 线程调用的函数，用来打断等待；点 ⏹ 早于这里的
          登记时 ``interrupt`` 不会被调到，所以登记完要看一眼 ``job.cancelled``；
        - ``cancelled``：点过 ⏹ 的标记（``threading.Event``）。
        - ``payload`` / ``command``：run() 传进来的执行器参数和正文（run 的实参原样保留）。
        - ``cwd``：项目根目录（空 = 预览没有绑定项目），执行器要自己落文件时用。
        """
        self._executors[(key or "").strip().lower()] = execute

    def is_busy(self) -> bool:
        """是否有作业在执行（不含排队中的）。"""
        with self._lock:
            return self._current is not None

    def pending_count(self) -> int:
        """排队中的作业数（不含在执行的）。"""
        with self._lock:
            return len(self._queue)

    def current_job_id(self) -> str:
        """在执行作业的 job_id（空闲返回空串）。"""
        with self._lock:
            return self._current.job_id if self._current is not None else ""

    # ---- 执行 / 停止 ----

    def run(self, terminal_key: str, command: str, payload: dict | None = None) -> str:
        """受理一条命令（FIFO 排队，串行执行）。返回受理作业的 job_id。

        空串 = 拒绝（未知类型 / 空命令）；受理后调用方**立即**拿 job_id 登记
        UI 侧映射（信号经队列回 UI 线程，最早也要等本调用返回、事件循环
        再入后才投递，登记无竞态）。spawn 异步在工作线程发生（UI 永不阻塞），
        spawn 失败经 ``job_finished(code=1, 错误文本在输出里)`` 上报。

        ``terminal_key`` 登记过执行器时走执行器：``payload`` 原样交给它，
        ``command`` 可以是空的（没有请求体的 GET）。
        """
        key = (terminal_key or "").strip().lower()
        if key not in self._executors:
            if not command or not command.strip():
                return ""
            try:
                compose_argv(terminal_key, command)   # 未知 key 在这抛 ValueError
            except ValueError:
                return ""
        with self._lock:
            if self._closed:
                return ""
            self._seq += 1
            job = _ExecJob(
                job_id=f"exec-{self._seq:04d}-{uuid.uuid4().hex[:6]}",
                terminal_key=key,
                command=command,
                payload=dict(payload or {}),
            )
            job.label = str(job.payload.get("label") or "")
            job.cwd = self._cwd or ""
            if self._current is not None:
                self._queue.append(job)
                return job.job_id
            self._current = job
        threading.Thread(target=self._worker, args=(job,), daemon=True).start()
        return job.job_id

    def stop_current(self) -> bool:
        """停止在执行的作业（强断 PTY 解除 read 阻塞 → 退出码 -1）。

        登记了执行器的作业没有进程可断：先记下「已停止」（执行器晚一步才登记打断函数时，
        登记完自己看得到），再调用它登记的 ``interrupt`` 打断等待。
        排队中的作业不删（用户只看得见当前块上的 ⏹）。
        """
        with self._lock:
            if self._current is None:
                return False
            self._stop_flag = True
            proc = self._current_proc
            interrupt = self._current.interrupt
            self._current.cancelled.set()
        if proc is not None:
            try:
                proc.close(force=True)
            except Exception:  # noqa: BLE001 - 已死进程的 close 不影响收尾
                pass
        if interrupt is not None:
            try:
                interrupt()
            except Exception:  # noqa: BLE001 - 打断手段失效时作业会在超时后自己结束
                pass
        return True

    # ---- 工作线程 ----

    def shutdown(self):
        """Do not start queued commands after the owning preview is destroyed."""
        with self._lock:
            self._closed = True
            queued, self._queue = self._queue, []
        self.stop_current()
        for job in queued:
            try:
                self.job_finished.emit(job.job_id, _STOPPED_EXIT, "")
            except RuntimeError:
                pass

    def _worker(self, job: _ExecJob) -> None:
        """单作业线程主体：spawn → 读循环 → 收尾（发信号 + 起下一条）。

        ``job_finished`` 在 finally 里发（每 job 恰一次）；下一条链式起跑
        也在 finally 里（工作线程直接起，不经 UI 线程，无死锁）。
        """
        code = _UNKNOWN_EXIT
        output = ""
        publish(self._cwd, dict(kind="task_started", run_id=job.job_id, task_id=job.job_id,
                               label=job.label or f"围栏 · {job.terminal_key}", log_path="",
                               cancel=lambda: self.stop_current() if self.current_job_id() == job.job_id else False,
                               shutdown=self.shutdown))
        executor = self._executors.get(job.terminal_key)
        try:
            if executor is not None:
                output, code = self._run_executor(job, executor)
            else:
                try:
                    if len(job.command) > _INLINE_CMD_LIMIT:
                        job.script_path = write_temp_script(job.terminal_key, job.command)
                    argv = compose_argv(job.terminal_key, job.command,
                                        self._cwd, job.script_path)
                    proc = self._spawn_safely(argv)
                    with self._lock:
                        self._current_proc = proc
                        stopped_before_spawn = self._stop_flag or self._closed
                    if stopped_before_spawn:
                        proc.close(force=True)
                    output, code = self._read_all(job, proc)
                except Exception as e:  # noqa: BLE001 - spawn/读循环任何异常都收敛成失败作业
                    output = f"[错误] 命令启动失败: {e}"
                    code = _UNKNOWN_EXIT
        finally:
            with self._lock:
                self._stop_flag = False
                self._current_proc = None
            job.interrupt = None
            if job.script_path:
                try:
                    os.remove(job.script_path)
                except OSError:
                    pass
            # 落盘（best-effort；无项目目录 / 写失败 → 路径空）
            path = self._write_log(job, output, code) or "" if self._cwd else ""
            publish(self._cwd, dict(kind="output", run_id=job.job_id, task_id=job.job_id, tail=output[-131072:]))
            publish(self._cwd, dict(kind="task_finished", run_id=job.job_id, task_id=job.job_id,
                                   exit_code=code, log_path=job.raw_log_path or path))
            publish(self._cwd, dict(kind="finished", run_id=job.job_id, exit_code=code,
                                   state="cancelled" if code == _STOPPED_EXIT else "succeeded" if code == 0 else "failed"))
            try:
                # 次序：最终输出 → 执行器状态行 → 完成。中间输出会把状态行复位成「运行中」，
                # 所以状态行要排在最后一次输出之后、完成之前
                self.job_output.emit(job.job_id, output)
                if job.status_text:
                    self.job_outcome.emit(job.job_id, job.status_text)
                self.job_finished.emit(job.job_id, code, path)
            except RuntimeError:
                pass  # owning preview/QObject was destroyed during process exit
            finally:
                self._advance_queue()

    def _run_executor(self, job: _ExecJob, executor: Callable) -> tuple[str, int]:
        """登记的执行器作业：执行器抛的任何异常都收敛成失败作业；用户点过 ⏹ 就按停止收尾。"""
        try:
            output, code = executor(job, lambda text: self.job_output.emit(job.job_id, text))
        except Exception as e:  # noqa: BLE001
            output, code = f"[错误] 执行失败: {e}", _UNKNOWN_EXIT
        with self._lock:
            stopped = self._stop_flag
        return output, _STOPPED_EXIT if stopped else code

    def _spawn_safely(self, argv: list[str]):
        """拉起 PTY（异常上抛给 _worker 统一收敛）。"""
        program = shutil.which(argv[0]) or argv[0]
        argv = [program] + argv[1:]
        return self._pty_spawn(argv, self._cwd)

    def _read_all(self, job: _ExecJob, proc) -> tuple[str, int]:
        """读循环：读到 EOF/异常为止，返回 (累计输出, 退出码)。"""
        chunks: list[str] = []
        matcher = ProblemMatcher(self._cwd or os.getcwd(), f"围栏 · {job.terminal_key}")
        controls = ControlFilter()
        retained = 0
        raw_log = None
        if self._cwd:
            try:
                directory = os.path.join(self._cwd, ".worknode", "output")
                os.makedirs(directory, exist_ok=True)
                job.raw_log_path = os.path.join(directory, f"{job.job_id}.raw.log")
                raw_log = open(job.raw_log_path, "w", encoding="utf-8", newline="")
            except OSError:
                job.raw_log_path = ""
        last_emit = 0.0
        while True:
            try:
                data = proc.read(4096)
            except Exception:  # noqa: BLE001 - EOF=正常退出；stop 强断/管道错一律收流
                break
            if not data:
                continue
            if raw_log is not None:
                try:
                    raw_log.write(data)
                except OSError:
                    raw_log.close()
                    raw_log = None
                    job.raw_log_path = ""
            cleaned = controls.feed(data)
            if cleaned:
                chunks.append(cleaned)
            retained += len(cleaned)
            while retained > 131072 and chunks:
                excess = retained - 131072
                if len(chunks[0]) <= excess:
                    retained -= len(chunks.pop(0))
                else:
                    chunks[0] = chunks[0][excess:]
                    retained -= excess
            problems = matcher.feed(data)
            if problems:
                publish(self._cwd, dict(kind="problems", run_id=job.job_id, task_id=job.job_id, problems=problems))
            now = time.monotonic()
            if now - last_emit >= _EMIT_INTERVAL:
                last_emit = now
                self.job_output.emit(job.job_id, strip_output("".join(chunks)))
                publish(self._cwd, dict(kind="output", run_id=job.job_id, task_id=job.job_id, tail=strip_output("".join(chunks))))
        if raw_log is not None:
            raw_log.close()
        problems = matcher.feed("", final=True)
        if problems:
            publish(self._cwd, dict(kind="problems", run_id=job.job_id, task_id=job.job_id, problems=problems))
        with self._lock:
            stopped = self._stop_flag
            self._stop_flag = False
        if stopped:
            return strip_output("".join(chunks)), _STOPPED_EXIT
        # exitstatus 在进程终止后才有效：EOF 与状态就绪之间可能有毫秒级竞态，
        # 短暂等一档；仍拿不到按失败处理（宁严勿漏）
        code = getattr(proc, "exitstatus", None)
        for _ in range(10):
            if isinstance(code, int):
                break
            time.sleep(0.05)
            code = getattr(proc, "exitstatus", None)
        if not isinstance(code, int):
            code = _UNKNOWN_EXIT
        return strip_output("".join(chunks)), code

    def _write_log(self, job: _ExecJob, output: str, code: int) -> str | None:
        """落盘（序号自增在锁内，避免多线程时间戳撞名）。"""
        with self._lock:
            self._log_seq += 1
            seq = self._log_seq
        ts = time.strftime("%Y%m%d_%H%M%S")
        if job.raw_log_path:
            output = f"完整原始输出（含终端控制符）: {job.raw_log_path}\n\n" + output
        return write_exec_log(
            self._cwd, exec_log_filename(seq, job.terminal_key, ts),
            job.terminal_key, job.command, output, code,
            subject=job.subject, command_label=job.command_label,
        )

    def _advance_queue(self) -> None:
        """收尾后起下一条（无则置空闲）。"""
        with self._lock:
            self._current = None
            nxt = self._queue.pop(0) if self._queue else None
            if nxt is not None:
                self._current = nxt
        if nxt is not None:
            threading.Thread(target=self._worker, args=(nxt,), daemon=True).start()
