"""验证：自定义 SessionStore 往返 + ClaudeAgentOptions 集成。"""
import asyncio
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_module.session_store import WorkNodeSessionStore, build_session_store, session_store_root_for

KEY = {"project_key": "e--worknode", "session_id": "sess-001"}


def make_entry(uuid=None, **extra):
    e = {"type": "user", "timestamp": "2026-08-25T10:00:00Z"}
    if uuid:
        e["uuid"] = uuid
    e.update(extra)
    return e


async def main():
    with tempfile.TemporaryDirectory() as tmp:
        store = WorkNodeSessionStore(os.path.join(tmp, "sessions"))
        # 1. append + load 往返
        await store.append(KEY, [make_entry("u1", message={"role": "user", "content": "hi"})])
        await store.append(KEY, [make_entry("u1")])  # 重复 uuid 应去重
        await store.append(KEY, [make_entry(None, isMeta=True)])  # 无 uuid 应追加
        loaded = await store.load(KEY)
        assert loaded is not None and len(loaded) == 2, f"期望 2 条（u1 去重 + 无 uuid 追加），实际 {len(loaded) if loaded else 0}"
        assert loaded[0]["message"]["content"] == "hi"
        print("[OK] append/load 往返 + uuid 去重")

        # 2. 缺失返回 None
        assert await store.load({"project_key": "x", "session_id": "none"}) is None
        print("[OK] 缺失 session 返回 None")

        # 3. list_sessions（mtime > 0）
        sessions = await store.list_sessions("e--worknode")
        assert len(sessions) == 1 and sessions[0]["session_id"] == "sess-001", sessions
        assert sessions[0]["mtime"] > 0, sessions
        # 只统计顶层主转录：子代理不混入
        await store.append({"project_key": "e--worknode", "session_id": "sess-001", "subpath": "subagents/agent-1"},
                           [make_entry("u2")])
        sessions2 = await store.list_sessions("e--worknode")
        assert len(sessions2) == 1, sessions2
        subkeys = await store.list_subkeys({"project_key": "e--worknode", "session_id": "sess-001"})
        assert subkeys == ["subagents/agent-1"], subkeys
        print("[OK] list_sessions 只统计主转录 + list_subkeys 列子代理")

        # 4. 摘要 sidecar
        summaries = await store.list_session_summaries("e--worknode")
        assert len(summaries) == 1 and summaries[0]["session_id"] == "sess-001", summaries
        assert summaries[0]["mtime"] > 0, summaries
        print("[OK] 摘要 sidecar 增量维护")

        # 5. delete：级联删除主转录 + 子代理 + 摘要
        await store.delete({"project_key": "e--worknode", "session_id": "sess-001"})
        assert await store.load(KEY) is None
        assert await store.list_sessions("e--worknode") == []
        assert await store.list_session_summaries("e--worknode") == []
        print("[OK] delete 级联删除")

    # 6. ClaudeAgentOptions 集成
    from claude_agent_sdk import ClaudeAgentOptions
    with tempfile.TemporaryDirectory() as tmp:
        proj = os.path.join(tmp, "proj")
        store2 = build_session_store(proj)
        assert session_store_root_for(proj).endswith(".worknode" + os.sep + "sessions")
        opts = ClaudeAgentOptions(
            allowed_tools=["Read"],
            permission_mode="bypassPermissions",
            cwd=proj,
            session_store=store2,
            session_store_flush="batched",
        )
        assert opts.session_store is store2
        assert opts.session_store_flush == "batched"
        print("[OK] ClaudeAgentOptions 接受 session_store + session_store_flush")

    # 7. build_options 集成（apply_session_store 挂载）
    from core.ai_module.config import ClaudeConfig
    from core.ai_module.options_builder import build_options
    with tempfile.TemporaryDirectory() as tmp:
        proj = os.path.join(tmp, "proj")
        os.mkdir(proj)
        cfg = ClaudeConfig(cwd=proj, resume=False, session_id=None)
        opts = build_options(cfg, None)
        assert opts.session_store is not None
        assert opts.session_store_flush == "batched"
        print("[OK] build_options 自动挂载 SessionStore")

    # 8. check_session_exists：store 命中时返回 True（async）
    from core.ai_module.options_builder import check_session_exists
    from core.ai_module.config import ClaudeConfig
    import core.ai_module.session_store as ss
    orig = ss.build_session_store

    class FakeStoreSess:
        def __init__(self, sid):
            self.session_id = sid

    async def fake_store_sessions(*a, **k):
        return [FakeStoreSess("store-only-id")]

    with tempfile.TemporaryDirectory() as tmp:
        proj = os.path.join(tmp, "proj")
        # 本地无该 session，store 命中（注入带 message 的真实形态条目，lite-parse 才可提炼摘要）
        from claude_agent_sdk._internal.sessions import project_key_for_directory
        pk = project_key_for_directory(proj)
        store2 = ss.WorkNodeSessionStore(session_store_root_for(proj))
        await store2.append(
            {"project_key": pk, "session_id": "store-only-id"},
            [make_entry("s1", message={"role": "user", "content": "hi"})],
        )
        cfg = ClaudeConfig(cwd=proj, resume=True, session_id="store-only-id")
        exists, _ = await check_session_exists(cfg, None)
        assert exists is True, f"store 命中应返回 True，实际 {exists}"
        print("[OK] check_session_exists 在 SessionStore 命中时返回 True")


asyncio.run(main())
print("\n=== ALL VERIFICATIONS PASSED ===")
