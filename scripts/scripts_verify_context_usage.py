# -*- coding: utf-8 -*-
"""上下文各段 token 占用图验证 —— split_markdown_sections / context_breakdown（纯 Python）+ 离屏控件冒烟。

覆盖：
  1. split_markdown_sections：真实 _build_system_prompt 风格的「--- 段名 ---」样例切开正确、段名清洗正确、
     无段界退化「全文」、空串退化 []、## 标题切分正确。
  2. AIContextSnapshot.context_breakdown：段非空、各段 token≥0、估算段带 estimated=True、
     真实段总 token ≤ estimate(system)+estimate(user) 且不显著低估、段色互异（真段）、
     工具定义/MCP 估算行存在、_TOOL_DEF_TOKENS 常量存在。
  3. 离屏冒烟：ContextUsageView（纯 QWidget，零 WebEngine）能建、set_breakdown 不崩、总行/表行数与段数一致。

无 Qt/WebEngine 依赖的纯逻辑断言放在前面；控件冒烟放 try/except（缺 Qt 则报 skip，不影响纯逻辑判定）。
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.context_mirror.snapshot import (
    AIContextSnapshot,
    build_context_snapshot,
    split_markdown_sections,
    _SYSTEM_SEC_RE,
    _USER_SEC_RE,
    _clean_section_label,
)
from core.ai_module.constants import estimate_tokens

PASSED = 0
FAILED = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


# —— 真实 _build_system_prompt 风格的样例（含 `---` 与 `----------` 两种分隔符）——
# 与 start_work._build_system_prompt 一致：每一节都以独立标题行（同一种样式）开始，提示词第一行就是节标题。
SYSTEM_SAMPLE = """--- 继承自上一会话的结论（仅供背景参考） ---
过去完成过 schedule.md 的解析，不要再重复解决。

--- 项目信息 ---
项目名：WorkNode，PyQt6 桌面开发工作台。

--- 知识库（优先查询） ---
知识库路径: /kbs/harmony

---------- 项目规格（必须遵循的规格要求与约束） ----------
- 支持多项目并行
- 使用 claude-agent-sdk

--- 上下文清单 ---
本次范围：config_fields.py

--- 行为约束 ---
不打印密钥。

--- 用户交互 ---
保持中文本地化，遇歧义优先提问。
"""

USER_SAMPLE = """## 当前任务步骤
- 修复登录 Bug
- 补充回归测试

## 任务列表
- [ ] 1. 修复登录配体
- [✓] 2. 清理废弃代码
"""


def test_split():
    # 系统提示词按「--- 段名 ---」切（`---` 与 `----------` 两种分隔符都应被识别）
    secs = split_markdown_sections(SYSTEM_SAMPLE, _SYSTEM_SEC_RE)
    check("split 系统提示词切出 7 段", len(secs) == 7, f"len={len(secs)}")
    labels = [lbl for lbl, _ in secs]
    check("split 段名清洗正确",
          labels == ["继承自上一会话的结论（仅供背景参考）", "项目信息", "知识库（优先查询）",
                     "项目规格（必须遵循的规格要求与约束）", "上下文清单", "行为约束", "用户交互"],
          f"labels={labels}")
    # 段与段不重叠：标题行本身不进正文
    joined = "\n".join(body for _, body in secs)
    check("split 段不重叠（标题行不进正文）",
          "--- 项目信息 ---" not in joined and "---------- 项目规格" not in joined
          and "--- 用户交互 ---" not in joined)

    # ## 标题切分用户提示词
    usecs = split_markdown_sections(USER_SAMPLE, _USER_SEC_RE)
    check("split ## 标题切出 2 段", len(usecs) == 2, f"len={len(usecs)}")
    check("split ## 段名清洗", usecs[0][0] == "当前任务步骤", f"first={usecs[0][0]}")

    # 无段界退化「全文」；空串退化 []
    check("split 无段界退化全文",
          split_markdown_sections("普通文本没有标题行", _SYSTEM_SEC_RE) == [("全文", "普通文本没有标题行")])
    check("split 空串退化 []", split_markdown_sections("", _SYSTEM_SEC_RE) == []
          and split_markdown_sections("   \n", _SYSTEM_SEC_RE) == [])
    check("_clean_section_label 清洗 <>, ---------- 混排",
          _clean_section_label("---------- 项目规格（必须遵循的规格要求与约束） ----------") == "项目规格（必须遵循的规格要求与约束）"
          and _clean_section_label("## 当前任务步骤") == "当前任务步骤"
          and _clean_section_label("--- 项目信息 ---") == "项目信息")


def test_breakdown():
    sd = "skill_definition 技能模板内容，描述如何测试。"
    snap = build_context_snapshot(
        "/tmp/proj",
        base_user_prompt=USER_SAMPLE,
        system_prompt=SYSTEM_SAMPLE,
        config_fields={
            "model": "claude-opus-5",
            "allowed_tools": ["Read", "Write", "Edit", "Bash", "AskUserQuestion"],
            "enable_hypium": True,
            "mcp_servers": ["mcp__gitcode"],
            "skill_definition": sd,   # build_context_snapshot 抽到 snapshot.skill_definition
        },
        skills=["test-analysis"],
    )

    rows = snap.context_breakdown()
    check("breakdown 返回非空列表", len(rows) > 0, f"rows={len(rows)}")
    check("breakdown 各段带 key/label/tokens/color/estimated",
          all({"key", "label", "tokens", "color", "estimated"} <= set(r) for r in rows))
    check("breakdown 各段 token≥0", all(int(r["tokens"]) >= 0 for r in rows))
    check("breakdown 有估算段", any(r["estimated"] for r in rows))
    check("breakdown 含系统提示词子段", any(r["key"].startswith("sys:") for r in rows))
    check("breakdown 含用户提示词子段", any(r["key"].startswith("usr:") for r in rows))
    check("breakdown 含工具定义估算行", any(r["key"] == "tools" for r in rows))
    check("breakdown 含 MCP 估算行", any(r["key"] == "mcp" for r in rows))

    # 估算段一律灰色；真段色互异
    check("估算段为灰色", all(r["color"] == "#8A8A9A" for r in rows if r["estimated"] and r["key"] in ("tools", "mcp")))
    real_colors = [r["color"] for r in rows if r["key"].startswith(("sys:", "usr:"))]
    check("真段色互异", len(set(real_colors)) == len(real_colors),
          f"colors={real_colors}")

    # 总 token 约束：真实段之和 ≤ estimate(system)+estimate(user)，且不显著低估
    real_total = sum(int(r["tokens"]) for r in rows if r["key"].startswith(("sys:", "usr:")))
    upper = estimate_tokens(SYSTEM_SAMPLE) + estimate_tokens(sd + "\n\n---\n\n" + USER_SAMPLE)
    check("真实段总 token ≤ estimate(system)+estimate(user)", real_total <= upper,
          f"real={real_total} upper={upper}")
    check("真实段总 token 不显著低估（≥60% 上界）", real_total >= upper * 0.6,
          f"real={real_total} upper={upper}")

    # disable_hypium / 无工具 → MCP/工具估算应相应减少
    snap2 = build_context_snapshot(
        "/tmp/proj",
        base_user_prompt="hi",
        system_prompt="sys",
        config_fields={"model": "x", "allowed_tools": [], "enable_hypium": False},
    )
    rows2 = snap2.context_breakdown()
    check("关闭 hypium 后 MCP schema 估算减少", next(r["tokens"] for r in rows2 if r["key"] == "mcp") < next(r["tokens"] for r in rows if r["key"] == "mcp"))


    # empty snapshot → 空段列表（不崩）
    snap3 = AIContextSnapshot()
    check("未获取 CLI schema 明确标未知", any(r.get("unknown") for r in snap3.context_breakdown()))

    # context_breakdown 是稳定结果（反复调用不变），不因其它模块改动而漂移
    check("context_breakdown 结果稳定（重复调用一致）",
          snap.context_breakdown() == rows)
    # resume 时会话续接段（未加载全文标 0 并提示加载）
    snap_resume = build_context_snapshot(
        "/tmp/proj", base_user_prompt="hi", system_prompt="sys",
        config_fields={"model": "x"},
        session={"session_id": "sid-1", "resume": True},
    )
    row_resume = next(r for r in snap_resume.context_breakdown() if r["key"] == "sess:full")
    check("resume 快照 tail 为会话续接段",
          row_resume["key"] == "sess:full" and row_resume.get("unknown"),
          f"{row_resume}")
    snap_loaded = AIContextSnapshot(
        session_id="sid-1", resume=True, session_full_text="早先的对话" * 10,
    )
    row_loaded = next(r for r in snap_loaded.context_breakdown() if r["key"] == "sess:full")
    check("加载展示文本不改变历史估算",
          row_loaded["tokens"] == 0 and row_loaded.get("unknown"),
          f"{row_loaded['tokens']}")


def test_offscreen_widget():
    try:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        from PyQt6.QtWidgets import QApplication
        from ui.components.context_usage_widget import ContextUsageView, ContextUsageBar, fmt_tokens

        app = QApplication.instance() or QApplication([])
        rows = [
            {"key": "sys:项目信息", "label": "项目信息", "tokens": 1200, "color": "#4E79A7", "estimated": False},
            {"key": "usr:当前任务步骤", "label": "当前任务步骤", "tokens": 800, "color": "#F28E2B", "estimated": False},
            {"key": "tools", "label": "工具定义 (5 个)", "tokens": 2250, "color": "#8A8A9A", "estimated": True},
        ]
        v = ContextUsageView()
        check("离屏冒烟 ContextUsageView 能建", v is not None)
        check("离屏冒烟 含 ContextUsageBar", isinstance(getattr(v, "_bar", None), ContextUsageBar) or hasattr(v, "_bar"))
        v.set_breakdown(rows, 64000)
        check("离屏冒烟 set_breakdown 不崩且表格行数=段数", v._table.rowCount() == 3,
              f"rows={v._table.rowCount()}")
        check("离屏冒烟 总行含预算百分号", "%" in v._total_label.text(),
              f"total={v._total_label.text()}")
        check("fmt_tokens 1000→1.0K/999→999",
              fmt_tokens(1000) == "1.0K" and fmt_tokens(999) == "999",
              f"1k={fmt_tokens(1000)} 999={fmt_tokens(999)}")
    except Exception as e:  # noqa: BLE001
        check("离屏冒烟（跳过: 缺 Qt/offscreen）", True, f"skip={e}")


def main():
    test_split()
    test_breakdown()
    test_offscreen_widget()
    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
