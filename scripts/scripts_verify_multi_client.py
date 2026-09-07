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
    from core.ai_module.ask_user_tool import (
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
    from core.ai_module.permission_tool import (
        PermissionBridge,
        register_bridge as reg_perm,
        unregister_bridge as unreg_perm,
        resolve_any as resolve_perm_any,
        register_permission_callback,
        get_bridge as get_perm_legacy,
        _active_bridges as perm_active,
    )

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
    src = inspect.getsource(client_mod)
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
          "build_ask_user_mcp_server(ask_bridge)" in src and "ask_bridge.configure(on_ask=config.on_ask_user)" in src)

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

    stopped = []
    orig_stop = client_mod.ClaudeAIClient.stop
    client_mod.ClaudeAIClient.stop = lambda self: stopped.append(id(self)) or True
    try:
        r = stop_claude("proj_a")
        check("5d stop_claude(key) 只停对应实例",
              r is True and stopped == [id(client_mod._clients["proj_a"])], f"stopped={stopped}")

        stopped.clear()
        stop_claude(None)
        check("5e stop_claude(None) 停全部", len(stopped) == 2, f"stopped={len(stopped)}")

        stopped.clear()
        force_kill_claude(None)
        check("5f force_kill_claude(None) 全部", len(stopped) == 2)

        stopped.clear()
        removed = remove_client("proj_a")
        check("5g remove_client 停止并摘除",
              removed is True and "proj_a" not in client_mod._clients and len(stopped) == 1)
        check("5h remove_client 未知 key 返回 False", remove_client("nonexist") is False)
    finally:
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

    # ── 结果 ────────────────────────────────────────────────────────
    print(f"\n=== 多实例验证: {len(PASS)} PASS / {len(FAIL)} FAIL ===")
    if FAIL:
        for f in FAIL:
            print(f"  FAIL: {f}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
