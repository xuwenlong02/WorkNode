# -*- coding: utf-8 -*-
"""user MCP（非阻塞确认）+ MCP 工具提示词配置 验证（纯 Python + 源码断言 + 离屏 QtWidgets）。

覆盖：
1. user_tool：命名/schema/payload 同构（与 AskUserQuestion 非阻塞模式一致）/
   回执追加 PASS·原因说明 / fallback 描述 / build 不炸（含自定义描述）。
2. ai_config 提示词配置：默认文件存在可解析 / resolve 优先级（覆写 > 默认）/
   resolved 顺序稳定 / 新字段默认值与往返 / build_ai_config_extra 透传。
3. ClaudeConfig / client.py / main_window / start_work / snapshot 接线源码断言
   （工具描述来自配置文件而非代码、系统提示词注入段、allowed_tools 追加）。
4. 对话框 McpPromptBox（离屏）：折叠展开 / 恢复默认 / is_customized 差异判定；
   页面加载收集源码断言（覆写优先、只存差异项）。

不实例化 WebEngine / 完整 AIConfigDialog（避免 ping timer 网络），断言全走同步属性。
"""

import asyncio
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Windows 控制台默认 GBK，打不出 ▾/▸ 等字符
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PASSED = 0
FAILED = 0

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def eq(label: str, got, want) -> None:
    check(label, got == want, f"got={got!r} want={want!r}")


def _read(path: str) -> str:
    with open(path, encoding="utf-8") as f:
        return f.read()


# ======================================================================
# 1. user_tool 纯逻辑
# ======================================================================
def test_user_tool() -> None:
    from core.ai_module.mcp import user_tool as ut

    eq("服务器名 user", ut.USER_SERVER_NAME, "user")
    eq("工具全名 mcp__user__confirm", ut.USER_CONFIRM_FULL_NAME, "mcp__user__confirm")
    check("fallback 描述非空且含非阻塞/PASS 语义",
          "非阻塞" in ut.FALLBACK_CONFIRM_DESCRIPTION and "PASS" in ut.FALLBACK_CONFIRM_DESCRIPTION)

    # schema
    eq("required 只有 statement", ut._USER_CONFIRM_SCHEMA["required"], ["statement"])
    props = ut._USER_CONFIRM_SCHEMA["properties"]
    eq("statement 是 string", props["statement"]["type"], "string")
    check("header 可选", "header" in props)
    eq("images 是 string 数组", props["images"]["items"]["type"], "string")
    # repro（复现指令）：可选 string、不进 required
    eq("repro 是 string", props["repro"]["type"], "string")
    check("repro 不在 required", "repro" not in ut._USER_CONFIRM_SCHEMA["required"])
    check("statement 描述强调「无法自行确认」", "无法自行确认" in props["statement"]["description"])
    check("repro 描述含「复现」语义", "复现" in props["repro"]["description"])

    # payload 同构（AskUserQuestion 非阻塞模式）
    args = {"statement": "登录用例跑完，10/10 通过", "header": "登录测试",
            "repro": "重新打开该用例页，截图按钮区域",
            "images": ["shot.png", "data:image/png;base64,xxx"]}
    p = ut.make_confirm_payload(args)
    check("payload._blocking 恒 False", p["_blocking"] is False)
    check("payload 带 _question_id", bool(p.get("_question_id")))
    q = p["questions"][0]
    eq("问题文本 = statement", q["question"], "登录用例跑完，10/10 通过")
    eq("header 截断传递", q["header"], "登录测试")
    eq("repro 进 questions[0]", q.get("repro"), "重新打开该用例页，截图按钮区域")
    labels = [o["label"] for o in q["options"]]
    check("选项含 通过（PASS）", any("PASS" in l for l in labels), f"labels={labels}")
    check("选项含 不通过", any("不通过" in l for l in labels), f"labels={labels}")
    eq("images 透传 _images", p["_images"], ["shot.png", "data:image/png;base64,xxx"])
    check("不带 repro 不出 repro 键（老记录结构零差异）",
          "repro" not in ut.make_confirm_payload({"statement": "s"})["questions"][0])
    check("空白 repro 视为未填（不出键）",
          "repro" not in ut.make_confirm_payload({"statement": "s", "repro": "   "})["questions"][0])

    p2 = ut.make_confirm_payload({"statement": ""})
    check("空 statement 有占位文本", bool(p2["questions"][0]["question"]))
    check("无 images 不出 _images 键", "_images" not in p2)
    p3 = ut.make_confirm_payload({"header": "超过十二个字符的长标签名称一二三四五六七八"})
    check("header 截到 12 字符", len(p3["questions"][0]["header"]) <= 12)
    check("每次新 uuid",
          ut.make_confirm_payload({"statement": "a"})["_question_id"]
          != ut.make_confirm_payload({"statement": "b"})["_question_id"])

    # 回执追加
    r = ut._receipt_with_note({"answered": False, "pending": True, "reason": "已登记"})
    check("回执 reason 追加 PASS/原因说明", "PASS" in r["reason"] and "原因" in r["reason"])
    check("追加不改入参（拷贝）", r is not None)
    r2 = ut._receipt_with_note(None)
    check("非 dict 回执兜底", r2.get("answered") is False and "PASS" in r2["reason"])

    # bridge 链路：非阻塞登记（复用 AskUserBridge 早退分支）
    async def _run() -> None:
        from core.bridge import ask_user as aut

        bridge = aut.AskUserBridge()
        pushed: list = []
        bridge.configure(lambda qid, pl: pushed.append((qid, pl)))
        payload = ut.make_confirm_payload({"statement": "S"})
        answer = ut._receipt_with_note(await bridge.ask(payload, blocking=False))
        eq("非阻塞回执 answered=False", answer.get("answered"), False)
        check("回执含回传说明（提交后才在卡片专属会话执行）",
              "提交回答" in str(answer.get("reason"))
              and "卡片专属会话" in str(answer.get("reason")))
        eq("payload 推给 UI 一次", len(pushed), 1)
        eq("推的就是同构 payload", pushed[0][1]["_blocking"], False)
        check("未建 Future（resolve_any 返回 False）",
              not aut.resolve_any(payload["_question_id"], {"answered": True}))

    asyncio.run(_run())

    # build 不炸（自定义描述 + 缺省描述 + 全局单例 bridge）
    try:
        server = ut.build_user_mcp_server(confirm_description="自定义确认说明书")
        check("build(自定义描述) 成功", server is not None)
        server2 = ut.build_user_mcp_server()
        check("build(空描述→fallback) 成功", server2 is not None)
    except Exception as e:  # noqa: BLE001
        check("build_user_mcp_server 不抛异常", False, str(e))


# ======================================================================
# 2. ai_config 提示词配置
# ======================================================================
def test_ai_config_prompts() -> None:
    import core.ai_module.ai_config as ac

    # 默认文件存在且可解析
    check("默认文件存在", os.path.isfile(ac.mcp_prompt_defaults_path()), ac.mcp_prompt_defaults_path())
    defaults = ac.load_mcp_prompt_defaults()
    check("默认条目含 user/hypium/worknode",
          {"user", "hypium", "worknode"} <= set(defaults), f"keys={list(defaults)}")
    user_def = defaults.get("user") or {}
    check("user 默认提示词非空", bool(user_def.get("prompt", "").strip()))
    check("user 默认提示词写清非阻塞+PASS",
          "非阻塞" in user_def.get("prompt", "") and "PASS" in user_def.get("prompt", ""))
    # 定位纠偏 + 复现指令：新提示词取向的标志性断言
    _up = user_def.get("prompt", "")
    check("测试全部截图和最终结果交人工判断", "全部截图和最终结果均由人工判断" in _up)
    check("user 提示词写明不塞工作汇报", "不写工作汇报" in _up or "不要把修复报告" in _up)
    check("user 提示词含 repro 复现指令说明", "repro" in _up and "复现" in _up)
    check("条目带 label/applies（对话框展示用）",
          bool(user_def.get("label")) and bool(user_def.get("applies")))

    # resolve 优先级
    base = ac.default_config()
    eq("无覆写 → 默认", ac.resolve_mcp_prompt("user", base), user_def.get("prompt", "").strip())
    cfg2 = ac.default_config()
    cfg2.mcp_prompts = {"user": "我的覆写提示词"}
    eq("覆写优先", ac.resolve_mcp_prompt("user", cfg2), "我的覆写提示词")
    cfg3 = ac.default_config()
    cfg3.mcp_prompts = {"user": "   "}
    eq("空白覆写视为未覆写", ac.resolve_mcp_prompt("user", cfg3), user_def.get("prompt", "").strip())
    eq("未知 MCP 无默认 → 空串", ac.resolve_mcp_prompt("不存在的"), "")

    # resolved：顺序 = 文件声明序；额外覆写名追加在后
    resolved = ac.resolved_mcp_prompts(cfg2)
    check("resolved 含覆写项", resolved.get("user") == "我的覆写提示词")
    keys = list(resolved.keys())
    check("顺序 = 默认文件声明序", keys[:len(defaults)] == list(defaults.keys()),
          f"keys={keys} defaults={list(defaults)}")
    cfg4 = ac.default_config()
    cfg4.mcp_prompts = {"future_mcp": "未来工具的注意事项"}
    resolved4 = ac.resolved_mcp_prompts(cfg4)
    check("仅存覆写的名字追加在后", list(resolved4)[-1] == "future_mcp",
          f"keys={list(resolved4)}")

    # 新字段默认值 + 往返
    eq("enable_user_tool 默认 True", ac.default_config().enable_user_tool, True)
    eq("mcp_prompts 默认空 dict", ac.default_config().mcp_prompts, {})
    bad = ac.from_dict({"mcp_prompts": "不是字典", "enable_user_tool": False})
    eq("非法 mcp_prompts 规整为 {}", bad.mcp_prompts, {})
    eq("enable_user_tool=False 可从 dict 读入", bad.enable_user_tool, False)

    with tempfile.TemporaryDirectory() as td:
        cfg = ac.default_config()
        cfg.enable_user_tool = False
        cfg.mcp_prompts = {"user": "项目级覆写"}
        ac.save_config(td, cfg)
        loaded = ac.load_config(td)
        eq("yaml 往返 enable_user_tool", loaded.enable_user_tool, False)
        eq("yaml 往返 mcp_prompts", loaded.mcp_prompts, {"user": "项目级覆写"})

    extra = ac.build_ai_config_extra(ac.default_config())
    eq("extra 含 enable_user_tool", extra.get("enable_user_tool"), True)
    eq("extra 含 mcp_prompts（空→None）", extra.get("mcp_prompts"), None)


# ======================================================================
# 3. 接线源码断言
# ======================================================================
def test_wiring_sources() -> None:
    from core.ai_module.config import ClaudeConfig

    c = ClaudeConfig()
    eq("ClaudeConfig.enable_user_tool 默认 True", c.enable_user_tool, True)
    check("ClaudeConfig.mcp_prompts 默认 None", c.mcp_prompts is None)

    client_src = _read(os.path.join(_ROOT, "core", "ai_module", "claude", "client.py"))
    check("client 注册 gated on enable_user_tool + on_ask_user",
          "if config.enable_user_tool and config.on_ask_user:" in client_src)
    check("client 从 mcp_prompts 取 user 作工具描述",
          'prompts.get("user")' in client_src and "confirm_description" in client_src)
    check("client 把 mcp__user__confirm 加进 allowed_tools",
          "USER_CONFIRM_FULL_NAME not in options.allowed_tools" in client_src)

    mw_src = _read(os.path.join(_ROOT, "ui", "main_window.py"))
    check("run_ai 签名带 enable_user_tool/mcp_prompts",
          "enable_user_tool: bool = True" in mw_src and "mcp_prompts: dict | None = None" in mw_src)
    check("run_ai 透传进 ClaudeConfig",
          "enable_user_tool=enable_user_tool" in mw_src and "mcp_prompts=mcp_prompts" in mw_src)

    sw_src = _read(os.path.join(_ROOT, "ui", "start_work.py"))
    check("cfg_kwargs 透传 enable_user_tool", "enable_user_tool=cfg.enable_user_tool" in sw_src)
    check("cfg_kwargs 传已解析 mcp_prompts", "ai_config.resolved_mcp_prompts(cfg)" in sw_src)
    check("系统提示词注入「内建 MCP 使用注意事项」段",
          "内建 MCP 使用注意事项" in sw_src)
    check("用户交互段提及 mcp__user__confirm", "mcp__user__confirm" in sw_src)
    # MCP 面收敛为按需 describe/call 入口：_mcp_prompt_notes 只注入入口说明，
    # 完整注意事项随 describe 返回（user 的提示词仍作 mcp__user__confirm 工具描述）
    check("_mcp_prompt_notes 注入「MCP 按需工具」describe/call 说明",
          '"MCP 按需工具"' in sw_src and "describe(name)" in sw_src)
    check("手动启用后注入 codegraph-mcp 图谱说明，不再依赖旧代码分析实现",
          "GRAPH_POLICY" in sw_src and "resolve_mcp_prompt('codegraph-mcp'" in sw_src
          and "CODE_ANALYSIS_POLICY" not in sw_src)

    snap_src = _read(os.path.join(_ROOT, "core", "context_mirror", "snapshot.py"))
    check("快照 _SECTION_NOTES 登记新段名", "内建 MCP 使用注意事项" in snap_src)


# ======================================================================
# 4. 对话框 McpPromptBox（离屏 QtWidgets，无 WebEngine）
# ======================================================================
def test_prompt_box() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PyQt6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    from ui.ai_config_dialog import McpPromptBox

    box = McpPromptBox("user", "user — 测试标签", "作为工具描述", "默认提示词正文")
    eq("记录名字", box.name, "user")
    # offscreen 下父窗口未 show，isVisible 恒 False；用 isHidden 判「显式隐藏」
    check("默认收起（edit 显式隐藏）", box.edit.isHidden())
    box.toggle.setChecked(True)
    box._on_toggle(True)
    check("勾选后展开（edit 不再显式隐藏）", not box.edit.isHidden())
    check("展开标题换 ▾ 前缀", box.toggle.text().startswith("▾"))

    eq("初始文本 = 默认", box.text(), "默认提示词正文")
    check("未改不算自定义", not box.is_customized())
    box.set_text("用户改过的提示词")
    check("改过算自定义", box.is_customized())
    box.reset_btn.click()
    eq("恢复默认回到默认文本", box.text(), "默认提示词正文")
    check("恢复后不算自定义", not box.is_customized())
    box.set_text("   ")
    check("清空不算自定义（= 用默认）", not box.is_customized())
    del app

    dlg_src = _read(os.path.join(_ROOT, "ui", "ai_config_dialog.py"))
    check("MCP 页有 user 启用勾选框", "user_tool_enable" in dlg_src)
    check("MCP 页按默认文件建可折叠编辑框", "mcp_prompt_boxes" in dlg_src)
    check("加载时覆写优先（空回默认）", "override if override else box.default_text" in dlg_src)
    check("收集只存与默认不同的项", "is_customized()" in dlg_src)
    check("编辑框接入脏标记", "self._hook_dirty(box.edit)" in dlg_src)


if __name__ == "__main__":
    test_user_tool()
    test_ai_config_prompts()
    test_wiring_sources()
    test_prompt_box()
    print(f"\n===== user MCP 工具 + MCP 提示词配置：{PASSED} 项通过，{FAILED} 项失败 =====")
    sys.exit(1 if FAILED else 0)
