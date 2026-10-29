# -*- coding: utf-8 -*-
"""多项目并行 Phase 1 验证：core/ai_module 多实例（客户端注册表 + 双桥隔离）。

纯逻辑验证，不实例化任何 Qt 控件（WebEngine 在 Bash 沙箱必崩），也绝不
真跑 SDK（run_claude 的 client.run 打桩）。协程用后台线程 spawn + 轮询
就绪 + resolve 后 join 收结果（阻塞式 join 会在 resolve 前超时，必败）。

  1. AskUser 双桥：各自挂起问题，resolve_any 按 uuid 只唤醒持有者
  2. Permission 双桥：同构 + register_permission_callback(bridge=...) 绑定
  3. cancel_all 隔离：A 桥 cancel 不误伤 B 桥挂起/后续请求
  4. 注册表生命周期：register 幂等 / unregister 摘除 / client 源码断言
  5. _clients 注册表：run_claude 按 key 取或建、stop_claude(key)/None、
     is_claude_running(key)/None、remove_client
  6. legacy 兜底：resolve_any 未命中活跃桥时回落全局单例
  7. TaskQueue 实例自持：两个 client 的队列互不串台
"""
import asyncio
import os
import inspect
import sys
import threading
import time

PASS = []
FAIL = []


def check(name, cond, detail=""):
    tag = "PASS" if cond else "FAIL"
    (PASS if cond else FAIL).append(name)
    print(f"[{tag}] {name}" + (f" — {detail}" if detail and not cond else ""))


def spawn(coro):
    """在后台线程事件循环里启动协程，立即返回 (thread, holder)。

    holder 收 "value"/"error"；协程挂起等 resolve 时线程阻塞在
    run_until_complete，主线程轮询回调副作用判就绪。
    """
    holder = {}

    def _worker():
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            holder["value"] = loop.run_until_complete(coro)
        except Exception as e:  # noqa: BLE001
            holder["error"] = e
        finally:
            loop.close()

    t = threading.Thread(target=_worker, daemon=True)
    t.start()
    return t, holder


def wait_until(cond, timeout=5.0, interval=0.02):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if cond():
            return True
        time.sleep(interval)
    return cond()


def join_ok(t, holder, timeout=5.0):
    t.join(timeout=timeout)
    return "value" in holder, holder


def main() -> int:
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    try:  # Windows 控制台默认 GBK，Git Bash 按 UTF-8 读
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    # ── 1. AskUser 双桥路由 ──────────────────────────────────────────
    from core.bridge.ask_user import (
        AskUserBridge,
        register_bridge as reg_ask,
        unregister_bridge as unreg_ask,
        resolve_any as resolve_ask_any,
        get_bridge as get_ask_legacy,
        _active_bridges as ask_active,
    )

    ba, bb = AskUserBridge(), AskUserBridge()
    reg_ask(ba)
    reg_ask(bb)
    reg_ask(ba)  # 幂等
    check("1a ask 注册表幂等（重复 register 不重复登记）",
          ask_active.count(ba) == 1 and ba in ask_active and bb in ask_active)

    captured = {}

    def _on_ask_a(qid, payload):
        captured.setdefault("a", []).append(qid)

    def _on_ask_b(qid, payload):
        captured.setdefault("b", []).append(qid)

    ba.configure(on_ask=_on_ask_a)
    bb.configure(on_ask=_on_ask_b)

    ta, ha = spawn(ba.ask({"_question_id": "qa1", "questions": [{"question": "A?", "options": []}]}))
    tb, hb = spawn(bb.ask({"_question_id": "qb1", "questions": [{"question": "B?", "options": []}]}))
    check("1b 双桥各自挂起并推送问题", wait_until(lambda: captured.get("a") and captured.get("b")))
    qa_id, qb_id = captured["a"][0], captured["b"][0]
    check("1c 两个问题 id 唯一", qa_id != qb_id)

    # resolve_any(qb_id) 只应唤醒 bb
    ok_b = resolve_ask_any(qb_id, {"answered": True, "choice": "B选"})
    got_b, hv_b = join_ok(tb, hb)
    check("1d resolve_any 唤醒持有者 B",
          ok_b and got_b and hb["value"] == {"answered": True, "choice": "B选"}, f"hb={hb}")

    ok_a = resolve_ask_any(qa_id, {"answered": True, "choice": "A选"})
    got_a, _ = join_ok(ta, ha)
    check("1e resolve_any 唤醒持有者 A",
          ok_a and got_a and ha["value"] == {"answered": True, "choice": "A选"}, f"ha={ha}")

    check("1f 已完成请求再 resolve 返回 False", resolve_ask_any(qa_id, {"answered": True}) is False)

    # ── 2. Permission 双桥 + register_permission_callback(bridge=) ──
    from core.bridge.permission import (
        PermissionBridge,
        register_bridge as reg_perm,
        unregister_bridge as unreg_perm,
        resolve_any as resolve_perm_any,
        get_bridge as get_perm_legacy,
        _active_bridges as perm_active,
    )
    from core.ai_module.permission_tool import register_permission_callback

    pa, pb = PermissionBridge(), PermissionBridge()
    reg_perm(pa)
    reg_perm(pb)
    check("2a perm 注册表登记", pa in perm_active and pb in perm_active)

    perm_seen = {"a": None, "b": None}

    def _on_req_a(rid, payload):
        perm_seen["a"] = rid

    def _on_req_b(rid, payload):
        perm_seen["b"] = rid

    pa.configure(on_request=_on_req_a)
    pb.configure(on_request=_on_req_b)

    class _FakeCtx:
        title = display_name = description = blocked_path = decision_reason = None

    tpa, hpa = spawn(pa.ask("Bash", {"command": "hdc list targets"}, _FakeCtx()))
    tpb, hpb = spawn(pb.ask("Bash", {"command": "npm test"}, _FakeCtx()))
    check("2b 双权限桥各自挂起并推送请求",
          wait_until(lambda: perm_seen["a"] and perm_seen["b"]))
    ra_id, rb_id = perm_seen["a"], perm_seen["b"]
    check("2c 两个权限请求 id 唯一", ra_id != rb_id)

    ok_pb = resolve_perm_any(rb_id, {"allow": True, "always": False})
    got_pb, _ = join_ok(tpb, hpb)
    check("2d resolve_any 唤醒权限桥 B（Allow）",
          ok_pb and got_pb and type(hpb["value"]).__name__ == "PermissionResultAllow", f"hpb={hpb}")

    # register_permission_callback 带 bridge 绑定到该实例
    from claude_agent_sdk import ClaudeAgentOptions

    class _Cfg:
        on_permission_request = staticmethod(lambda *a, **k: None)

    opts = ClaudeAgentOptions()
    register_permission_callback(opts, _Cfg(), bridge=pb)
    check("2e register_permission_callback(bridge=pb) 绑定 pb",
          getattr(opts.can_use_tool, "__self__", None) is pb,
          f"__self__={getattr(opts.can_use_tool, '__self__', None)!r}")

    opts2 = ClaudeAgentOptions()
    register_permission_callback(opts2, _Cfg(), bridge=None)
    check("2f register_permission_callback(bridge=None) 走 legacy 单例",
          getattr(opts2.can_use_tool, "__self__", None) is get_perm_legacy())

    # ── 3. cancel_all 隔离 ──────────────────────────────────────────
    pa.cancel_all()
    got_pa, _ = join_ok(tpa, hpa)
    check("3a cancel_all 后挂起请求按拒绝返回",
          got_pa and type(hpa["value"]).__name__ == "PermissionResultDeny", f"hpa={hpa}")

    # A 桥 cancel 后 B 桥仍能正常挂起+放行（不误伤）
    pb.configure(on_request=lambda rid, p: perm_seen.update(b3=rid))
    tpb3, hpb3 = spawn(pb.ask("Bash", {"command": "echo again"}, _FakeCtx()))
    check("3b A 桥 cancel 不影响 B 桥继续挂起", wait_until(lambda: perm_seen.get("b3")))
    ok_b3 = resolve_perm_any(perm_seen["b3"], {"allow": True})
    got_b3, _ = join_ok(tpb3, hpb3)
    check("3c B 桥后续请求正常放行",
          ok_b3 and got_b3 and type(hpb3["value"]).__name__ == "PermissionResultAllow",
          f"hpb3={hpb3}")

    # ── 4. 注册表生命周期 + client 源码断言 ─────────────────────────
    unreg_ask(ba)
    unreg_ask(bb)
    unreg_perm(pa)
    unreg_perm(pb)
    check("4a unregister 摘除后注册表不含实例",
          ba not in ask_active and bb not in ask_active and pa not in perm_active and pb not in perm_active)

    from core.ai_module import client as client_mod
    from core.ai_module import runtime as runtime_mod
    from core.ai_module.claude import client as claude_mod
    src = inspect.getsource(client_mod) + inspect.getsource(runtime_mod) + inspect.getsource(claude_mod)
    check("4b client._run_async finally 统一摘除（源码断言）",
          "_unreg_ask(run_ask_bridge)" in src and "_unreg_perm(run_perm_bridge)" in src)
    check("4c run() 闭包捕获本轮桥而非重读实例字段（源码断言）",
          "run_ask_bridge = self._ask_bridge" in src and "run_perm_bridge = self._perm_bridge" in src)
    check("4d stop() 只取消自身桥（源码断言：无全局 get_bridge().cancel_all）",
          "get_bridge().cancel_all()" not in src and "self._ask_bridge.cancel_all()" in src
          and "self._perm_bridge.cancel_all()" in src)
    check("4e 权限注册主/降级两路径都带 bridge（源码断言）",
          "register_permission_callback(options, config, bridge=perm_bridge)" in src)
    check("4f AskUser 走 per-run bridge（源码断言）",
          "build_ask_user_mcp_server(ask_bridge)" in src and "ask_bridge.configure(on_ask=config.on_ask_user, on_stop=self._request_user_stop)" in src)

    # ── 4.5 会话冲突检测辅助（Session ID already in use → 降级新会话）──
    from core.ai_module.client import _error_text, _is_session_conflict

    def _fake_err(stderr: str, msg: str = "Command failed with exit code 1"):
        return type("E", (), {"stderr": stderr, "__str__": lambda self, _m=msg: _m})()

    # CLI 把真实原因写 stderr（SDK ProcessError.stderr），str(error) 只有壳，
    # 必须合并 stderr 才能判出 "already in use"。
    in_use = _fake_err("Error: Session ID 56bd9cfb is already in use.")
    check("4.5 会话占用错误（stderr 含 already in use）被识别为冲突",
          _is_session_conflict(_error_text(in_use)))
    in_use2 = _fake_err("Error: session abc is in use by another process")
    check("4.5 会话占用错误（stderr 含 'in use'+session）被识别为冲突",
          _is_session_conflict(_error_text(in_use2)))
    plain = _fake_err("", "Network timeout after 5s")
    check("4.5 非会话错误（仅 str 无 stderr）不被误判为冲突",
          not _is_session_conflict(_error_text(plain)))
    check("4.5 _error_text 合并 stderr 到小写文本（源码含 .stderr）",
          "(getattr(error, \"stderr\", \"\") or \"\")" in inspect.getsource(_error_text))

    # ── 5. _clients 注册表（run 打桩，绝不真跑 SDK）─────────────────
    from core.ai_module import (
        run_claude, stop_claude, force_kill_claude, is_claude_running, remove_client,
    )
    from core.ai_module.config import ClaudeConfig

    check("5a 模块级无全局单例 _client 字段",
          not hasattr(client_mod, "_client") and isinstance(client_mod._clients, dict))

    ran = []
    orig_run = client_mod.ClaudeAIClient.run
    client_mod.ClaudeAIClient.run = lambda self, *a, **k: ran.append(id(self))
    try:
        run_claude("p1", ClaudeConfig(), client_key="proj_a")
        run_claude("p2", ClaudeConfig(), client_key="proj_a")  # 复用
        run_claude("p3", ClaudeConfig(), client_key="proj_b")
    finally:
        client_mod.ClaudeAIClient.run = orig_run
    check("5b run_claude 按 key 取或建（proj_a 复用同一实例）",
          len(ran) == 3 and ran[0] == ran[1] != ran[2]
          and "proj_a" in client_mod._clients and "proj_b" in client_mod._clients,
          f"ran={ran}")

    check("5c is_claude_running(key) 精确路由（未跑过都是 False）",
          is_claude_running("proj_a") is False and is_claude_running("nonexist") is False
          and is_claude_running(None) is False)

    stopped, killed = [], []
    orig_stop = client_mod.ClaudeAIClient.stop
    orig_fk = client_mod.ClaudeAIClient.force_kill
    client_mod.ClaudeAIClient.stop = lambda self: stopped.append(id(self)) or True
    # force_kill 已与 stop 分家（跳过 interrupt 直连强断，见 §8），单独打桩
    client_mod.ClaudeAIClient.force_kill = lambda self: killed.append(id(self)) or True
    try:
        r = stop_claude("proj_a")
        check("5d stop_claude(key) 只停对应实例",
              r is True and stopped == [id(client_mod._clients["proj_a"])], f"stopped={stopped}")

        stopped.clear()
        stop_claude(None)
        check("5e stop_claude(None) 停全部", len(stopped) == 2, f"stopped={len(stopped)}")

        killed.clear()
        force_kill_claude(None)
        check("5f force_kill_claude(None) 全部", len(killed) == 2)

        stopped.clear()
        removed = remove_client("proj_a")
        check("5g remove_client 停止并摘除",
              removed is True and "proj_a" not in client_mod._clients and len(stopped) == 1)
        check("5h remove_client 未知 key 返回 False", remove_client("nonexist") is False)

        # ── 5i-5q. run 级 key 前缀匹配（同项目并发 run 的地基，勿回退）──
        from core.ai_module.client import _match_keys, run_client_key

        check("5i run_client_key 形如 <workspace key>::<run_id>",
              run_client_key("proj_a", "run1") == "proj_a::run1")

        client_mod._clients.clear()
        ws_a1 = run_client_key("proj_a", "run1")
        ws_a2 = run_client_key("proj_a", "run2")
        ws_a3 = run_client_key("proj_a2", "run1")   # 前缀近似但不同 workspace
        ws_b1 = run_client_key("proj_b", "run1")
        for _k in (ws_a1, ws_a2, ws_a3, ws_b1):
            run_claude("p", ClaudeConfig(), client_key=_k)

        check("5j 同一 workspace 的两个 run key → 两个独立 client 实例",
              id(client_mod._clients[ws_a1]) != id(client_mod._clients[ws_a2]),
              "同 key 会复用，跨 run key 必须独立（否则第二个 run 会 stop 掉第一个）")
        check("5k _match_keys 精确命中该项目的两个 run，不越界",
              sorted(_match_keys("proj_a")) == sorted([ws_a1, ws_a2]),
              f"got={sorted(_match_keys('proj_a'))}")
        check("5l 前缀不误伤近似 workspace（proj_a 不吃 proj_a2::run1）",
              ws_a3 not in _match_keys("proj_a") and ws_b1 not in _match_keys("proj_a"),
              "「::」收尾是关键字——去掉它会误命中 proj_a2")
        check("5m _match_keys(None) 取全部",
              sorted(_match_keys(None)) == sorted([ws_a1, ws_a2, ws_a3, ws_b1]))
        check("5n _match_keys 未命中返回空表", _match_keys("nonexist") == [])

        orig_running = client_mod.ClaudeAIClient.is_running
        client_mod.ClaudeAIClient.is_running = lambda self: True
        try:
            check("5o is_claude_running(ws) 覆盖该 ws 的全部 run",
                  is_claude_running("proj_a") is True)
            check("5p is_claude_running 精确路由（未命中不误报）",
                  is_claude_running("nonexist") is False
                  and is_claude_running("proj_a2") is True)
            check("5q is_claude_running(None) 任一在跑即 True",
                  is_claude_running(None) is True)

            stopped.clear()
            stop_claude("proj_a")
            check("5r stop_claude(ws) 停掉该项目全部 run，不动其它 workspace",
                  sorted(stopped) == sorted([id(client_mod._clients[ws_a1]),
                                             id(client_mod._clients[ws_a2])]),
                  f"stopped={stopped}")

            stopped.clear()
            killed.clear()
            force_kill_claude("proj_a")
            check("5s force_kill_claude(ws) 同样按前缀覆盖全部 run",
                  len(killed) == 2 and not stopped,
                  f"killed={len(killed)} stopped={stopped}（强杀不得绕走 stop）")

            stopped.clear()
            removed = remove_client("proj_a")
            check("5t remove_client(ws) 摘掉该项目全部 run key，保留其它 workspace",
                  removed is True and ws_a1 not in client_mod._clients
                  and ws_a2 not in client_mod._clients
                  and ws_a3 in client_mod._clients and ws_b1 in client_mod._clients
                  and len(stopped) == 2, f"stopped={stopped}")
        finally:
            client_mod.ClaudeAIClient.is_running = orig_running

        # 每个 run 一个 client 之后 _clients 会按 run 增长 → run 收尾必须 remove_client
        check("5u remove_client(未知前缀) 返回 False", remove_client("zzz") is False)
        check("5v run() 的自停只作用于自身实例（源码守卫）",
              "if self.is_running():" in inspect.getsource(client_mod.ClaudeAIClient.run)
              and "self.stop()" in inspect.getsource(client_mod.ClaudeAIClient.run))
        client_mod._clients.clear()
    finally:
        client_mod.ClaudeAIClient.force_kill = orig_fk
        client_mod.ClaudeAIClient.stop = orig_stop
        client_mod._clients.pop("proj_b", None)
        client_mod._clients.pop("proj_a", None)

    # ── 6. legacy 兜底 ──────────────────────────────────────────────
    legacy = get_ask_legacy()
    lseen = []
    legacy.configure(on_ask=lambda qid, p: lseen.append(qid))
    tl, hl = spawn(legacy.ask({"_question_id": "qleg", "questions": []}))
    check("6a legacy 单例挂起", wait_until(lambda: lseen))
    ok_leg = resolve_ask_any(lseen[0], {"answered": True, "via": "legacy"})
    got_leg, _ = join_ok(tl, hl)
    check("6b resolve_any 未命中活跃桥时回落 legacy 单例",
          ok_leg and got_leg and hl["value"] == {"answered": True, "via": "legacy"}, f"hl={hl}")

    # ── 7. TaskQueue 实例自持 ───────────────────────────────────────
    from core.ai_module.task_queue import get_task_queue

    c1 = client_mod.ClaudeAIClient()
    c2 = client_mod.ClaudeAIClient()
    check("7a client 实例自持 TaskQueue（非模块单例）",
          c1._task_queue is not c2._task_queue and c1._task_queue is not get_task_queue())

    snap1, snap2 = [], []
    c1._task_queue.set_callback(lambda items: snap1.append(items))
    c2._task_queue.set_callback(lambda items: snap2.append(items))
    c1._task_queue.handle_event("TaskCreate", {"id": "t1", "subject": "A任务"}, {})
    c2._task_queue.handle_event("TaskCreate", {"id": "t1", "subject": "B任务"}, {})
    check("7b 两队列互不串台",
          len(snap1) == 1 and len(snap2) == 1
          and snap1[0][0].get("subject") == "A任务" and snap2[0][0].get("subject") == "B任务",
          f"snap1={snap1} snap2={snap2}")

    check("7c Task hook 走 self._task_queue 且每 run 清空（源码断言）",
          "task_queue = self._task_queue" in src and "task_queue.clear()" in src
          and "get_task_queue()" not in src)

    # ── 8. 💀 force_kill 真升级（勿回退成 stop() 换皮）────────────────
    # 用户报的 bug：流水线停止卡死。stop() = interrupt → join(5) → 强断 →
    # join(5)，最坏 ~10s 冻住调用方；后台任务保持会话的 receive_messages 停在
    # wait_for 里 interrupt 唤不醒，必吃满等待。force_kill 必须跳过 interrupt、
    # 直连 _force_disconnect（断传输杀 CLI 子进程）才是「唤不醒」场景的解药。
    from core.ai_module.client import ClaudeAIClient

    fk = ClaudeAIClient.__new__(ClaudeAIClient)   # 不跑 __init__（不建线程/循环）
    fk._cancelled = False
    fk._ask_bridge = None
    fk._perm_bridge = None
    fk._thread = None
    fk_calls = []
    fk._schedule_interrupt = lambda: fk_calls.append("interrupt") or True
    fk._force_disconnect = lambda: fk_calls.append("disconnect") or True
    check("8a force_kill 跳过 interrupt、直连 _force_disconnect",
          fk.force_kill() is True and fk_calls == ["disconnect"], f"calls={fk_calls}")
    check("8b force_kill 先置 _cancelled（强断触发的流异常静默返回）",
          fk._cancelled is True)

    class _FakeBridge:
        def __init__(self):
            self.cancelled = False

        def cancel_all(self):
            self.cancelled = True

    fk2 = ClaudeAIClient.__new__(ClaudeAIClient)
    fk2._cancelled = False
    fk2._ask_bridge, fk2._perm_bridge = _FakeBridge(), _FakeBridge()
    fk2._thread = None
    fk2._force_disconnect = lambda: False
    check("8c force_kill 双桥 cancel_all（挂起 Future 按取消/拒绝放行）",
          fk2.force_kill() is False
          and fk2._ask_bridge.cancelled and fk2._perm_bridge.cancelled)

    # _force_disconnect 返回值：client/loop 不在 → False（无进程可杀）
    fd = ClaudeAIClient.__new__(ClaudeAIClient)
    fd._lock = threading.Lock()
    fd._client, fd._loop = None, None
    check("8d _force_disconnect 无 client/loop → False", fd._force_disconnect() is False)

    class _DeadLoop:
        def is_closed(self):
            return True

    fd._client, fd._loop = object(), _DeadLoop()
    check("8e _force_disconnect 循环已关 → False", fd._force_disconnect() is False)

    # 成功路径：真事件循环 + 假 SDK client，断连协程真被调度执行
    class _FakeSDKClient:
        def __init__(self):
            self.disconnected = False

        async def disconnect(self):
            self.disconnected = True

    live = asyncio.new_event_loop()
    lt = threading.Thread(target=live.run_forever, daemon=True)
    lt.start()
    try:
        fd._client, fd._loop = _FakeSDKClient(), live
        ok_sched = fd._force_disconnect()
        check("8f _force_disconnect 成功调度 → True", ok_sched is True)
        check("8g disconnect 协程真被执行（传输真的断了）",
              wait_until(lambda: fd._client.disconnected))
    finally:
        live.call_soon_threadsafe(live.stop)
        lt.join(timeout=2)
        live.close()

    # ── 9. stop/force_kill 并发竞态：_thread 局部快照（勿回退成直接解引用）──
    # 真机崩溃：用户点 ⏹️（后台线程 stop_claude）与 run 收尾 remove_client
    # （另一线程 stop）同时进入同一 client —— 一边在 join(5) 等待期间，另一边
    # 已把 self._thread 置 None，醒来再解引用 → NoneType.is_alive() 崩溃。
    # 修法：_thread 先快照进局部变量再判活/join，join 期间被置 None 也不炸。
    class _RacyThread:
        """join() 被调用的瞬间模拟并发线程把 client._thread 置 None。"""

        def __init__(self, owner):
            self._owner = owner
            self._alive = True

        def is_alive(self):
            return self._alive

        def join(self, timeout=None):
            self._owner._thread = None   # 并发 stop()/force_kill() 的收尾行
            self._alive = False          # run 线程同时死掉

    fd2_calls = []

    def _mk_racy():
        c = ClaudeAIClient.__new__(ClaudeAIClient)
        c._cancelled = False
        c._ask_bridge = None
        c._perm_bridge = None
        c._lock = threading.Lock()
        c._schedule_interrupt = lambda: False
        c._force_disconnect = lambda: fd2_calls.append("disconnect") or True
        c._thread = _RacyThread(c)
        return c

    rc = _mk_racy()
    try:
        ret_stop = rc.stop()
    except AttributeError as e:
        ret_stop = f"AttributeError: {e}"
    check("9a stop() 在 join 期间 _thread 被并发置 None 不崩",
          ret_stop is False, f"ret={ret_stop!r}")
    check("9b join 后线程已死 → 不触发强断", fd2_calls == [], f"calls={fd2_calls}")
    check("9c stop() 收尾仍把 _thread 归位 None", rc._thread is None)
    check("9d stop() 幂等（_thread 已 None 再调不崩）", rc.stop() is False)

    rk = _mk_racy()
    try:
        ret_fk = rk.force_kill()
    except AttributeError as e:
        ret_fk = f"AttributeError: {e}"
    check("9e force_kill 同款竞态不崩（返回强断调度结果）",
          ret_fk is True, f"ret={ret_fk!r}")

    ir = ClaudeAIClient.__new__(ClaudeAIClient)
    ir._thread = None
    check("9f is_running() None 安全", ir.is_running() is False)
    ir._thread = _RacyThread(ir)
    check("9g is_running() 活线程 → True", ir.is_running() is True)

    # 源码守卫：四个触点全部经局部快照，不允许 self._thread 直接解引用
    for _mname in ("run", "stop", "force_kill", "is_running"):
        _msrc = inspect.getsource(getattr(ClaudeAIClient, _mname))
        check(f"9h {_mname} 经局部快照解引用（无 self._thread.is_alive/join）",
              "self._thread.is_alive" not in _msrc
              and "self._thread.join" not in _msrc)

    # 收尾 remove_client 走后台 daemon 线程（UI 线程零 join）
    mw_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                           "ui", "main_window.py")
    mw_src = open(mw_path, encoding="utf-8").read()
    check("9i _handle_ai_finished 收尾 remove_client 在后台线程",
          "target=remove_client" in mw_src
          and "remove_client(run_client_key" not in mw_src
          and "daemon=True" in mw_src)

    # ── §10 退出收尾：loop.close() 前 shutdown_asyncgens（勿删）─────────────
    # 事故：SDK 的 receive_messages 生成器常未被耗尽（后台任务保持会话时停在
    # wait_for 里），run 线程 finally 直接 loop.close() → GC 终接它时把
    # aclose/athrow 任务排进已关的 loop → 应用退出刷 "Task was destroyed but
    # it is pending!" + "aclose never awaited"。对照组先证明本测试能复现，
    # 再证明 shutdown_asyncgens 消除，最后源码断言生产代码真带这一步。
    import gc
    import warnings

    def _suspended_agen_exit(use_shutdown):
        """复刻 _run_async 时序：协程留下悬挂 asyncgen 后 run 完 → close。"""
        msgs = []

        async def agen():
            while True:
                yield 1
                await asyncio.sleep(3600)   # 永不返回 = 悬挂

        async def main():
            _g = agen()
            await _g.__anext__()            # 启动即悬挂；main 返回时只剩 GC 可达

        loop = asyncio.new_event_loop()
        loop.call_exception_handler = lambda ctx: msgs.append(ctx.get("message", ""))
        loop.run_until_complete(main())     # run_forever 装了 asyncgen 终接钩子
        with warnings.catch_warnings(record=True) as wlist:
            warnings.simplefilter("always")
            if use_shutdown:
                loop.run_until_complete(loop.shutdown_asyncgens())
            loop.close()
            gc.collect()                    # 触发终接任务/未 await 协程的销毁告警
        return msgs, [str(w.message) for w in wlist]

    _bad_msgs, _bad_warns = _suspended_agen_exit(use_shutdown=False)
    check("10a 对照组：悬挂 asyncgen + 直接 close 复现 destroyed-pending/未 await",
          any("Task was destroyed" in m for m in _bad_msgs)
          and any("never awaited" in w for w in _bad_warns),
          (_bad_msgs, _bad_warns))
    _ok_msgs, _ok_warns = _suspended_agen_exit(use_shutdown=True)
    check("10b shutdown_asyncgens 后干净（无 destroyed 任务/未 await 警告）",
          not _ok_msgs
          and not [w for w in _ok_warns if "never awaited" in w],
          (_ok_msgs, _ok_warns))
    cli_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            "core", "ai_module", "claude", "client.py")
    cli_src = open(cli_path, encoding="utf-8").read()
    check("10c 生产线程使用标准异步退出流程并显式关闭消息流（源码守卫）",
          "asyncio.run(" in inspect.getsource(ClaudeAIClient.run)
          and "loop.close()" not in inspect.getsource(ClaudeAIClient.run)
          and "async with aclosing(client.receive_messages())" in cli_src)

    # ── 结果 ────────────────────────────────────────────────────────
    print(f"\n=== 多实例验证: {len(PASS)} PASS / {len(FAIL)} FAIL ===")
    if FAIL:
        for f in FAIL:
            print(f"  FAIL: {f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
