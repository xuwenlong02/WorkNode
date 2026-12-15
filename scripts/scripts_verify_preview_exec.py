# -*- coding: utf-8 -*-
"""预览内部一次性执行验证（ui/preview_exec.py + markdown_preview 接线）。

契约（勿回退）：
  ① compose_argv 各类型 argv 组装（PowerShell UTF8 前缀 / wsl --cd / gitbash
     -lc / 超长走临时脚本 / 未知 key 抛 ValueError）；
  ② PreviewCommandRunner FIFO 串行队列（前一作业 EOF 先于后一作业 spawn，
     完成顺序 = 提交序、每 job 恰一次 job_finished）；
  ③ 退出码契约：真实码透传 / exitstatus 拿不到 → 1 / stop_current → -1 /
     spawn 失败收敛 code=1 + "[错误]" 文本；
  ④ 输出剥 ANSI + CRLF 归一；快照累计单调（不回缩）；
  ⑤ 落盘：文件名 / 头部元信息 / 目录自建 / 写失败静默 None；空 cwd 路径 ""；
  ⑥ 临时脚本：.ps1 带 BOM / .sh 无 BOM 带 shebang，作业结束即删；
  ⑦ markdown_preview._clip_for_display 尾部截断；
  ⑧ 源码漂移守卫（run_exec_internal / execute_command 信号删除 / gen 守卫）。

环境：纯逻辑 + 注入假 PTY（绝不拉真 winpty/真 shell）；信号经
Qt.DirectConnection 直连记录（不经事件循环，offscreen 勿 processEvents）。
"""
import os
import shutil
import sys
import tempfile
import threading
import time

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PASSED = 0
FAILED = 0


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def wait_until(cond, timeout=8.0, interval=0.02):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if cond():
            return True
        time.sleep(interval)
    return cond()


def main() -> int:
    from PyQt6.QtCore import QCoreApplication, Qt

    import ui.preview_exec as pe
    from ui.preview_exec import (
        _PS_UTF8_PREFIX,
        PreviewCommandRunner,
        compose_argv,
        exec_log_filename,
        strip_output,
        win_to_gitbash_path,
        win_to_wsl_path,
        write_exec_log,
        write_temp_script,
    )

    QCoreApplication([])

    # ══════════════════ 1. 纯函数 ══════════════════
    check("1a win_to_wsl_path 盘符转换",
          win_to_wsl_path("C:\\Users\\x") == "/mnt/c/Users/x",
          win_to_wsl_path("C:\\Users\\x"))
    check("1b win_to_wsl_path 根目录尾反斜杠",
          win_to_wsl_path("C:\\") == "/mnt/c/", win_to_wsl_path("C:\\"))
    check("1c win_to_wsl_path 无盘符原样归一",
          win_to_wsl_path("rel\\sub") == "rel/sub")
    check("1d win_to_gitbash_path /c 前缀（区别于 /mnt/c）",
          win_to_gitbash_path("C:\\x\\y") == "/c/x/y",
          win_to_gitbash_path("C:\\x\\y"))

    # —— compose_argv：powershell ——
    argv = compose_argv("powershell", "echo hi")
    check("1e powershell 基础旗标",
          argv[:4] == ["powershell.exe", "-NoLogo", "-NoProfile", "-NonInteractive"],
          argv[:4])
    check("1f powershell -Command 单 argv 直传",
          argv[4] == "-Command" and argv[5] == _PS_UTF8_PREFIX + "echo hi")
    check("1g powershell UTF8 前缀内容",
          "InputEncoding=[System.Text.UTF8Encoding]::new($false)" in argv[5]
          and "OutputEncoding=[System.Text.UTF8Encoding]::new($false)" in argv[5]
          and "$OutputEncoding=[Console]::OutputEncoding" in argv[5]
          and "$env:PYTHONIOENCODING='utf-8'" in argv[5])
    multi = "line1\nline2\r\nline3"
    check("1h 多行命令单 argv 逐字保留",
          compose_argv("powershell", multi)[5] == _PS_UTF8_PREFIX + multi)
    argv_f = compose_argv("powershell", "ignored", script_path="C:/tmp/s.ps1")
    check("1i powershell 脚本模式 -File（无 -Command）",
          argv_f[4:] == ["-File", "C:/tmp/s.ps1"] and "-Command" not in argv_f)

    # —— compose_argv：wsl ——
    check("1j wsl 无 cwd",
          compose_argv("wsl", "ls") == ["wsl.exe", "bash", "-c", "ls"])
    check("1k wsl 有 cwd --cd",
          compose_argv("wsl", "ls", cwd="/mnt/c/x") ==
          ["wsl.exe", "--cd", "/mnt/c/x", "bash", "-c", "ls"])
    argv_ws = compose_argv("wsl", "ignored", cwd="/mnt/c/x",
                           script_path="C:/tmp/s.sh")
    check("1l wsl 脚本路径转 /mnt/c",
          argv_ws == ["wsl.exe", "--cd", "/mnt/c/x", "bash", "/mnt/c/tmp/s.sh"])

    # —— compose_argv：gitbash ——
    import ui.terminal_widget as tw
    orig_fgb = tw.find_git_bash
    tw.find_git_bash = lambda: "C:/fake/bin/bash.exe"
    try:
        check("1m gitbash -lc",
              compose_argv("gitbash", "ls") == ["C:/fake/bin/bash.exe", "-lc", "ls"])
        check("1n gitbash 脚本路径转 /c",
              compose_argv("gitbash", "ignored", script_path="C:/tmp/s.sh") ==
              ["C:/fake/bin/bash.exe", "-lc", "/c/tmp/s.sh"])
    finally:
        tw.find_git_bash = orig_fgb

    # —— compose_argv：未知 key / 大小写 ——
    try:
        compose_argv("cmd", "dir")
        check("1o 未知 key 抛 ValueError", False)
    except ValueError:
        check("1o 未知 key 抛 ValueError", True)
    check("1p key 大小写不敏感",
          compose_argv("PowerShell", "x")[0] == "powershell.exe")
    check("1q key 带空白", compose_argv(" wsl ", "x")[0] == "wsl.exe")

    # —— strip_output ——
    check("1r strip_output ANSI+CRLF",
          strip_output("\x1b[32mok\x1b[0m\r\n") == "ok\n",
          repr(strip_output("\x1b[32mok\x1b[0m\r\n")))
    check("1s strip_output 裸 CR 覆盖进度行", strip_output("a\rb") == "b")
    progress = ("Cloning into 'repo'...\r\n"
                "remote: Counting objects:   0% (1/17629)\r"
                "remote: Counting objects:   1% (177/17629)\r"
                "remote: Counting objects: 100% (17629/17629), done.\r\n"
                "remote: Compressing objects: 10%\r"
                "remote: Compressing objects: 100%, done.\n"
                "fatal: test error\n")
    compact = strip_output(progress)
    check("1s1 Git 阶段进度只保留最新行，普通日志和错误保留",
          compact == ("Cloning into 'repo'...\n"
                      "remote: Counting objects: 100% (17629/17629), done.\n"
                      "remote: Compressing objects: 100%, done.\n"
                      "fatal: test error\n"))
    check("1s2 输出快照末尾 CR 不清空进度",
          strip_output("log\nprogress 1%\rprogress 2%\r") == "log\nprogress 2%")
    check("1s3 普通重复日志与空行原样保留",
          strip_output("log\nlog\n\n") == "log\nlog\n\n")

    # —— exec_log_filename / write_exec_log ——
    check("1t 落盘文件名（序号 3 位补零）",
          exec_log_filename(3, "powershell", "20260914_101500") ==
          "exec_20260914_101500_003_powershell.log")
    tmp = tempfile.mkdtemp(prefix="wb_exec_verify_")
    try:
        path = write_exec_log(tmp, "exec_x.log", "gitbash", "echo hi", "out\n", 7)
        expected_dir = os.path.join(tmp, ".worknode", "output")
        check("1u 目录自动创建 + 返回路径",
              path == os.path.join(expected_dir, "exec_x.log") and os.path.isfile(path))
        with open(path, "r", encoding="utf-8") as f:
            content = f.read()
        check("1v 头部元信息 4 行 + 分隔线 + 输出",
              content.startswith("时间: ") and "终端: gitbash\n" in content
              and "退出码: 7\n" in content and "命令: echo hi\n" in content
              and "─" * 60 in content and content.endswith("out\n"))
        # 写失败静默：把 .worknode 变成普通文件 → makedirs 抛 OSError → None
        tmp2 = tempfile.mkdtemp(prefix="wb_exec_verify2_")
        with open(os.path.join(tmp2, ".worknode"), "w") as f:
            f.write("not a dir")
        check("1w 写失败静默返回 None",
              write_exec_log(tmp2, "x.log", "wsl", "c", "o", 0) is None)
        shutil.rmtree(tmp2, ignore_errors=True)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # —— write_temp_script ——
    ps1 = write_temp_script("powershell", "echo 中文")
    sh = write_temp_script("gitbash", "echo hi")
    try:
        with open(ps1, "rb") as f:
            ps1_bytes = f.read()
        check("1x .ps1 带 BOM + UTF8 前缀行",
              ps1.endswith(".ps1") and ps1_bytes.startswith(b"\xef\xbb\xbf")
              and ps1_bytes.decode("utf-8-sig").startswith(_PS_UTF8_PREFIX + "\n"))
        with open(sh, "rb") as f:
            sh_bytes = f.read()
        check("1y .sh 无 BOM + shebang",
              sh.endswith(".sh") and not sh_bytes.startswith(b"\xef\xbb\xbf")
              and sh_bytes.startswith(b"#!/usr/bin/env bash\n"))
    finally:
        os.remove(ps1)
        os.remove(sh)

    # ══════════════════ 2. Runner 契约（假 PTY） ══════════════════

    class FakeProc:
        """假 PTY：chunks 逐块吐，吐完 read 抛 EOFError；exitstatus 可控。"""

        def __init__(self, chunks=(), code=0, chunk_delay=0.0):
            self._chunks = list(chunks)
            self._delay = chunk_delay
            self.exitstatus = code
            self.closed = False

        def read(self, n):
            if self._delay:
                time.sleep(self._delay)
            if self.closed:
                raise OSError("closed")
            if not self._chunks:
                raise EOFError()
            return self._chunks.pop(0)

        def close(self, force=False):
            self.closed = True

    def make_runner(cwd="", spawn=None):
        r = PreviewCommandRunner(cwd=cwd, pty_spawn=spawn)
        outs, fins = [], []
        r.job_output.connect(lambda j, t: outs.append((j, t)),
                             Qt.ConnectionType.DirectConnection)
        r.job_finished.connect(lambda j, c, p: fins.append((j, c, p)),
                               Qt.ConnectionType.DirectConnection)
        return r, outs, fins

    def must_not_spawn(argv, cwd, **kw):
        raise AssertionError("rejected job must not spawn")

    # —— 2a 拒绝受理 ——
    r0, _, _ = make_runner(spawn=must_not_spawn)
    check("2a 空命令/空白/未知 key 拒绝（返回空串）",
          r0.run("wsl", "") == "" and r0.run("wsl", "   ") == ""
          and r0.run("badkey", "x") == "" and not r0.is_busy()
          and r0.pending_count() == 0)
    del r0

    # —— 2b FIFO 串行 + 恰一次 + 顺序 = 提交序 + 真实码透传 ——
    events = []            # (monotonic 时刻, 标记) —— 串行性的时间线证据
    ev_lock = threading.Lock()

    def log_event(tag):
        with ev_lock:
            events.append((time.monotonic(), tag))

    class FifoProc(FakeProc):
        def read(self, n):
            try:
                return super().read(n)
            except EOFError:
                log_event(f"eof:{self.exitstatus // 3}")
                raise

    def fifo_spawn(argv, cwd, **kw):
        idx = int(str(argv[-1]))
        log_event(f"spawn:{idx}")
        return FifoProc(chunks=[f"out{idx}\n"], code=idx * 3, chunk_delay=0.02)

    rb, outs_b, fins_b = make_runner(cwd="", spawn=fifo_spawn)
    ids = [rb.run("wsl", str(i)) for i in range(3)]
    check("2b job_id 前缀递增",
          all(ids[i].startswith(f"exec-{i+1:04d}-") for i in range(3)), ids)
    check("2c 三作业全部完成（顺序=提交序）",
          wait_until(lambda: [j for j, _, _ in fins_b] == ids), fins_b)
    check("2d 退出码真实透传（0/3/6）",
          [c for _, c, _ in fins_b] == [0, 3, 6], fins_b)
    check("2e 每作业恰一次 job_finished", len(fins_b) == 3, fins_b)
    order = [tag for _, tag in events]
    check("2f FIFO 严格串行（spawn→eof→spawn→…）",
          order == ["spawn:0", "eof:0", "spawn:1", "eof:1", "spawn:2", "eof:2"],
          order)
    check("2g 完成后队列清空", not rb.is_busy() and rb.pending_count() == 0)
    del rb

    # —— 2h exitstatus 一直拿不到 → 兜底 1 ——
    class NoStatusProc:
        def __init__(self):
            self.exitstatus = None   # 永远 None（终止前查询的仿真）

        def read(self, n):
            raise EOFError()

    rh, _, fins_h = make_runner(spawn=lambda a, c, **kw: NoStatusProc())
    rh.run("wsl", "x")
    check("2h exitstatus None → 1（宁严勿漏）",
          wait_until(lambda: fins_h and fins_h[0][1] == 1), fins_h)
    del rh

    # —— 2i stop_current → -1 + close(force=True)；空闲 → False ——
    class GatedProc:
        def __init__(self):
            self.exitstatus = None
            self.close_calls = []

        def read(self, n):
            time.sleep(0.05)          # 读阻塞仿真（stop 靠强断解除）
            raise OSError("force closed")

        def close(self, force=False):
            self.close_calls.append(force)

    gated = {"proc": None}

    def gated_spawn(argv, cwd, **kw):
        gated["proc"] = GatedProc()
        return gated["proc"]

    rs, _, fins_s = make_runner(cwd="", spawn=gated_spawn)
    jid_s = rs.run("wsl", "sleep")
    wait_until(lambda: gated["proc"] is not None)   # 等 worker 完成 spawn
    check("2i busy 时 stop_current 返回 True", rs.stop_current() is True)
    check("2j 停止路径：close(force=True) + 哨兵码 -1",
          wait_until(lambda: fins_s and fins_s[0][1] == pe._STOPPED_EXIT
                     and gated["proc"].close_calls == [True]),
          (fins_s, gated["proc"].close_calls))
    check("2k 停止后空闲 + 再 stop 返回 False",
          wait_until(lambda: not rs.is_busy()) and rs.stop_current() is False)
    del rs

    # —— 2l spawn 失败收敛 ——
    def boom_spawn(argv, cwd, **kw):
        raise RuntimeError("no such program")

    rf, outs_f, fins_f = make_runner(cwd="", spawn=boom_spawn)
    rf.run("gitbash", "x")
    check("2l spawn 失败 → code 1 + [错误] 文本",
          wait_until(lambda: fins_f and fins_f[0][1] == 1
                     and "[错误]" in outs_f[-1][1]), fins_f)
    del rf

    # —— 2m 落盘 + 快照累计单调 + ANSI 剥净 ——
    logdir = tempfile.mkdtemp(prefix="wb_exec_log_")
    try:
        rl, outs_l, fins_l = make_runner(
            cwd=logdir, spawn=lambda a, c, **kw: FakeProc(
                chunks=["a\x1b[31m", "b\r\n", "c"], code=0, chunk_delay=0.03))
        jid_l = rl.run("powershell", "echo multi")
        check("2m cwd 有值 → 路径非空",
              wait_until(lambda: fins_l and fins_l[0][2].endswith(".log")
                         and os.path.isfile(fins_l[0][2])), fins_l)
        out_dir = os.path.join(logdir, ".worknode", "output")
        files = os.listdir(out_dir)
        check("2n 落盘文件名契约",
              len(files) == 2 and any(name.startswith("exec_") and name.endswith("_001_powershell.log") for name in files)
              and any(name.endswith(".raw.log") for name in files), files)
        with open(os.path.join(out_dir, jid_l + ".raw.log"), "r", encoding="utf-8", newline="") as raw:
            check("2n1 原始日志逐字保留，渲染日志仍保持控制符清理", raw.read() == "a\x1b[31mb\r\nc")
        snaps = [t for j, t in outs_l if j == jid_l]
        mono = all(snaps[i].startswith(snaps[i - 1])
                   for i in range(1, len(snaps)))
        check("2o 快照累计单调（不回缩）", bool(snaps) and mono,
              snaps[-3:] if snaps else [])
        check("2p 最终输出 ANSI 剥净 + CRLF 归一",
              "\x1b[" not in snaps[-1] and "\r" not in snaps[-1],
              repr(snaps[-1]))
        with open(fins_l[0][2], "r", encoding="utf-8") as f:
            disk = f.read()
        check("2q 盘上内容 = 剥净输出",
              disk.endswith("ab\nc") and "\x1b[" not in disk, repr(disk[-20:]))
        del rl
        rp, outs_p, fins_p = make_runner(
            cwd=logdir, spawn=lambda a, c, **kw: FakeProc(
                chunks=["Cloning...\r", "\nCounting: 1%\r", "Counting: 100%, done.\r",
                        "\nfatal: test error\n"], code=1, chunk_delay=0.03))
        rp.run("gitbash", "git clone test")
        completed = wait_until(lambda: bool(fins_p))
        expected = "Cloning...\nCounting: 100%, done.\nfatal: test error\n"
        check("2q1 跨 PTY 分块的进度覆盖正确，保留失败退出码",
              completed and fins_p[0][1] == 1 and outs_p[-1][1] == expected)
        if completed:
            with open(fins_p[0][2], encoding="utf-8") as f:
                progress_log = f.read()
            check("2q2 预览和落盘都保留最终进度与错误，不重复历史百分比",
                  progress_log.endswith(expected) and "Counting: 1%" not in progress_log)
        del rp
    finally:
        shutil.rmtree(logdir, ignore_errors=True)

    # —— 2r 空 cwd 不落盘（skill 面板等无项目预览）——
    re_, _, fins_e = make_runner(
        cwd="", spawn=lambda a, c, **kw: FakeProc(chunks=["x"], code=0))
    re_.run("wsl", "y")
    check("2r 空 cwd → 路径空串",
          wait_until(lambda: fins_e and fins_e[0][2] == ""), fins_e)
    del re_

    # —— 2s 超长命令走临时脚本（spawn 时刻文件在、收尾即删）——
    long_cmd = "echo " + "z" * 7500
    script_seen = {"path": None, "existed": False}

    def script_spawn(argv, cwd, **kw):
        if "-File" in argv:
            p = argv[argv.index("-File") + 1]
            script_seen["path"] = p
            script_seen["existed"] = os.path.isfile(p)
        return FakeProc(chunks=["big"], code=0)

    rr, _, fins_r = make_runner(cwd="", spawn=script_spawn)
    rr.run("powershell", long_cmd)
    check("2s 超长命令走 -File 临时脚本（spawn 时在、收尾删）",
          wait_until(lambda: fins_r and script_seen["path"] is not None
                     and script_seen["existed"]
                     and not os.path.exists(script_seen["path"])),
          script_seen)
    del rr

    # —— 2t 队列排队（busy 时入队不抢占）——
    gate2 = threading.Event()

    class GateProc:
        def __init__(self):
            self.exitstatus = 0

        def read(self, n):
            gate2.wait(5)
            raise EOFError()

    rq, _, fins_q = make_runner(spawn=lambda a, c, **kw: GateProc())
    q1 = rq.run("wsl", "first")
    q2 = rq.run("wsl", "second")
    check("2t 第二作业入队不抢占",
          rq.pending_count() == 1 and rq.current_job_id() == q1)
    gate2.set()
    check("2u 队列按序清空",
          wait_until(lambda: [j for j, _, _ in fins_q] == [q1, q2]), fins_q)
    del rq

    # ══════════════════ 3. _clip_for_display ══════════════════
    from ui.widgets.markdown_preview import _EXEC_DISPLAY_LIMIT, _clip_for_display

    check("3a 限额内原样返回", _clip_for_display("short") == "short")
    big = "x" * (_EXEC_DISPLAY_LIMIT + 500)
    clipped = _clip_for_display(big)
    check("3b 超限保尾部 + 截断标记",
          clipped.startswith("…（前文截断，完整输出见落盘文件）\n")
          and clipped.endswith("x" * _EXEC_DISPLAY_LIMIT)
          and len(clipped) == _EXEC_DISPLAY_LIMIT
          + len("…（前文截断，完整输出见落盘文件）\n"))

    # ══════════════════ 4. 源码漂移守卫 ══════════════════
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def read_src(rel):
        with open(os.path.join(root, rel), "r", encoding="utf-8") as f:
            return f.read()

    mp = read_src("ui/widgets/markdown_preview.py")
    exec_js = read_src("ui/markdown_assets/exec_results.js")
    check("4a markdown_preview: run_exec_internal 存在",
          "def run_exec_internal(" in mp)
    check("4b markdown_preview: execute_command 信号已删",
          "execute_command = pyqtSignal" not in mp
          and "append_command_result" not in mp)
    check("4c markdown_preview: 停止桥 + runner 装配",
          "exec_stop_requested = pyqtSignal" in mp
          and "PreviewCommandRunner(" in mp
          and "onExecStopClick" in exec_js and "wbExecResult" in exec_js
          and '@@EXEC_RESULTS_JS@@' in mp)

    sw = read_src("ui/start_work.py")
    check("4d start_work: 本地链走 run_exec_internal",
          "run_exec_internal(" in sw and "_on_preview_execute_command" not in sw
          and "def _on_command_finished" not in sw)
    check("4e start_work: gen 守卫（重启链旧回调作废）",
          "gen: int = -1" in sw and "gen != run.gen" in sw
          and "gen=self._local_task_seq" in sw and "run.gen" in sw)

    mw = read_src("ui/main_window.py")
    check("4f main_window: 终端路由已删",
          "route_command_to_terminal" not in mw
          and "def _ensure_terminal(" not in mw
          and "_on_direct_command_finished" not in mw)
    check("4g ai_output_tabs: relay 不再含 execute_command",
          "execute_command" not in read_src("ui/components/ai_output_tabs.py"))
    check("4h exec_results.js: 展开的 lesson 结果留在块内（折叠才外移）",
          # wbExecResult 的 lesson 外移循环必须先查 <details> 的 open 态：
          # 展开的 lesson 里执行（含点代码块自身 ▶）结果落在块旁 lesson 体内；
          # 只有折叠态（summary 里 tag 快捷按钮触发）才外移到 lesson 外。
          # 外移判定每次输出 tick 重跑，运行中展开/折叠会自动纠正位置。
          ":scope > details" in exec_js and "details.open" in exec_js
          and "if (details && details.open) break;" in exec_js)
    check("4i exec_results.js: 结果块的「📋 复制输出」（复制块里显示的全文，经宿主 onCopyText 进剪贴板）",
          "function onExecCopyClick(btn)" in exec_js and "bridge.onCopyText(code.textContent || '', finish)" in exec_js
          and 'class="exec-copy-btn" title="复制输出"' in exec_js
          and ".exec-result .exec-copy-btn" in mp and "@pyqtSlot(str, result=bool)" in mp
          and "def onCopyText(self, text):" in mp)

    print(f"\n=== preview_exec: {PASSED} passed, {FAILED} failed ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
