# -*- coding: utf-8 -*-
"""提示词长度（令牌感知）验证脚本。

网关按 **token** 限长（CI 内是 "400 Prompt exceeds max length"），字符级 262144
太宽松：中文每字≈1 token，再加 CLI 工具定义 + resume 会话历史必超窗。本验证覆盖：

  1. estimate_tokens：CJK 每字≈1 token、ASCII 按 ~4 字符/token、空串=0
  2. clip_to_tokens：短文本原样 / 长文本截尾 + 标记 / 单调（预算越小结果越短）/ 预算内
  3. check_input_length：字符超限 / token 超限 / 正常（双门槛）
  4. is_prompt_too_long + prompt_too_long_message：识别并给出可执行提示
  4b. is_stream_stalled + stream_stalled_message：识别「流式响应中断」瞬时错误
  5. 源码断言：options_builder 令牌感知；start_work 各注入段裁剪接线；
     message_handler/client 对 400 max-length 识别
  5b. 源码断言：message_handler/client/utils 三处接线 stream-stalled 识别
     （client 侧须位于会话降级之前，防瞬时网络错误被误判成会话问题）
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_module.constants import (
    MAX_INPUT_LENGTH,
    MAX_INPUT_TOKENS,
    clip_to_tokens,
    estimate_tokens,
    is_prompt_too_long,
    is_stream_stalled,
    prompt_too_long_message,
    stream_stalled_message,
)
from core.ai_module.options_builder import check_input_length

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


def main() -> int:
    try:  # Windows 控制台默认 GBK，Git Bash 按 UTF-8 读
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    # 1. estimate_tokens
    check("estimate_tokens 空串为 0", estimate_tokens("") == 0)
    check("estimate_tokens 纯 ASCII ~4 字符/token",
          estimate_tokens("a" * 400) == 101, f"got {estimate_tokens('a'*400)}")
    check("estimate_tokens 中文每字≈1 token",
          estimate_tokens("中文" * 100) == 201, f"got {estimate_tokens('中文'*100)}")
    check("estimate_tokens 中英混合非负且有界",
          estimate_tokens("你好 world 123!") >= 5)
    check("estimate_tokens 单调（串越长 token 越多）",
          estimate_tokens("a" * 100) < estimate_tokens("a" * 200))

    # 2. clip_to_tokens
    short = "abcdefghij" * 10
    check("clip_to_tokens 短文本（预算内）原样返回",
          clip_to_tokens(short, 1000) == short)
    long_zh = "字" * 1000  # ~1000 token
    clipped = clip_to_tokens(long_zh, 500)
    check("clip_to_tokens 长文本截尾（长度减小）", len(clipped) < len(long_zh))
    check("clip_to_tokens 带截断标记", "截断" in clipped)
    body = clipped.rstrip("（内容过长已按篇幅截断，必要时分次提问）").rstrip("…").strip()
    check("clip_to_tokens 截断后正文在预算内", estimate_tokens(body) <= 500)
    check("clip_to_tokens 单调（预算越小结果越短）",
          len(clip_to_tokens(long_zh, 100)) < len(clip_to_tokens(long_zh, 500)))
    check("clip_to_tokens 确定（同输入同输出）",
          clip_to_tokens(long_zh, 500) == clip_to_tokens(long_zh, 500))

    # 3. check_input_length（双门槛）
    ok, msg = check_input_length("hi", "yo")
    check("check_input_length 小输入通过", ok and msg == "")
    ok2, msg2 = check_input_length("字" * 40_000, "字" * 40_000)
    check("check_input_length token 超预算拒绝", not ok2 and "token" in msg2,
          f"msg={msg2[:60]!r}")
    ok3, msg3 = check_input_length("a" * 300_000, "")
    check("check_input_length 字符超限拒绝", not ok3 and "字符" in msg3)

    # 4. is_prompt_too_long / prompt_too_long_message
    check("is_prompt_too_long 命中 'exceeds max length'",
          is_prompt_too_long("API Error: 400 Prompt exceeds max length"))
    check("is_prompt_too_long 命中 'max length'+prompt",
          is_prompt_too_long("Prompt is too long (max length)"))
    check("is_prompt_too_long 拒绝无关错误",
          not is_prompt_too_long("Network timeout after 5s")
          and not is_prompt_too_long("Session ID is already in use"))
    hm = prompt_too_long_message()
    check("prompt_too_long_message 含可执行建议",
          "新会话" in hm and "任务列表" in hm)

    # 4b. is_stream_stalled / stream_stalled_message
    check("is_stream_stalled 命中真实报错原文",
          is_stream_stalled(
              "API Error: Response stalled mid-stream. The response above may be incomplete."))
    check("is_stream_stalled 命中 'response stalled' 变体（大小写不敏感）",
          is_stream_stalled("response STALLED, retry later")
          and is_stream_stalled("Stream stalled mid-stream"))
    check("is_stream_stalled 拒绝无关错误（勿误伤会话占用/超时）",
          not is_stream_stalled("Network timeout after 5s")
          and not is_stream_stalled("Session ID is already in use")
          and not is_stream_stalled(""))
    sm = stream_stalled_message()
    check("stream_stalled_message 含重试与续跑指引",
          "重试" in sm and "流水线" in sm and "会话" in sm)
    check("stream_stalled_message 说明是瞬时问题（非代码错误）",
          "瞬时" in sm)

    # 5. 源码断言
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src_ob = open(os.path.join(repo_root, "core", "ai_module", "claude", "options_builder.py"), encoding="utf-8").read()
    check("options_builder 令牌感知（estimate_tokens 参与 check_input_length）",
          "estimate_tokens(user_prompt) + estimate_tokens(system_prompt)" in src_ob
          and "MAX_INPUT_TOKENS" in src_ob)

    src_sw = open(os.path.join(repo_root, "ui", "start_work.py"), encoding="utf-8").read()
    check("start_work 任务列表段裁剪接线", "clip_to_tokens(tasks_section, _TASKS_SECTION_TOKEN_BUDGET)" in src_sw)
    check("start_work 步骤内容段裁剪接线", "clip_to_tokens(processed, _STEP_CONTENT_TOKEN_BUDGET)" in src_sw)
    check("start_work 继承结论段裁剪接线", "clip_to_tokens(inherited_context, _INHERITED_CONTEXT_TOKEN_BUDGET)" in src_sw)
    check("start_work 项目规格段裁剪接线", "clip_to_tokens(spec, _PROJECT_SPEC_TOKEN_BUDGET)" in src_sw)

    src_mh = open(os.path.join(repo_root, "core", "ai_module", "claude", "message_handler.py"), encoding="utf-8").read()
    check("message_handler 识别 max-length 错误",
          "is_prompt_too_long(result)" in src_mh and "prompt_too_long_message()" in src_mh)

    src_cl = open(os.path.join(repo_root, "core", "ai_module", "claude", "client.py"), encoding="utf-8").read()
    check("client._handle_run_error 识别 max-length 错误",
          "is_prompt_too_long(error_text)" in src_cl)

    src_cn = open(os.path.join(repo_root, "core", "ai_module", "constants.py"), encoding="utf-8").read()
    check("constants 定义 MAX_INPUT_TOKENS / estimate_tokens / clip_to_tokens",
          "MAX_INPUT_TOKENS = 64_000" in src_cn and "def estimate_tokens" in src_cn
          and "def clip_to_tokens" in src_cn)

    # 5b. 源码断言：stream-stalled 三处接线（对齐 400 max-length 识别模式）
    check("message_handler 识别 stream-stalled 错误",
          "is_stream_stalled(result)" in src_mh and "stream_stalled_message()" in src_mh)
    check("client._handle_run_error 识别 stream-stalled 错误",
          "is_stream_stalled(error_text)" in src_cl and "stream_stalled_message()" in src_cl)
    # client 侧必须在会话降级（resume 降级换新会话）**之前**识别：瞬时网络错误
    # 被误判成会话问题会白白丢掉中断前的上下文。取调用点而非函数定义定位。
    idx_stall = src_cl.find("is_stream_stalled(error_text)")
    idx_degrade = src_cl.find("_is_session_conflict(error_text)")
    check("client stream-stalled 识别位于会话降级之前",
          idx_stall != -1 and idx_degrade != -1 and idx_stall < idx_degrade,
          f"stall@{idx_stall} degrade@{idx_degrade}")
    src_ut = open(os.path.join(repo_root, "core", "ai_module", "utils.py"), encoding="utf-8").read()
    check("utils.format_api_error 识别 stream-stalled 错误",
          "is_stream_stalled(error_str)" in src_ut)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
