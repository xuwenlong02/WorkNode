"""user 进程内 MCP 服务器：AI ↔ 用户互动工具集（首件：非阻塞确认 ``confirm``）。

背景（用户原话）：任务书里写「通过填上 PASS，不通过输入原因，两种情况都要通过
非阻塞 AskUserQuestion 的方式进行确认」，模型却忽视这种指示、不去调用非阻塞提问。
对策是给它一个**名字直白、语义单一**的专用工具 ``mcp__user__confirm``——登记确认
卡片、立即返回、绝不等待——而不是靠提示词劝它正确使用带 ``blocking`` 参数的
AskUserQuestion。后续其它用户互动工具（通知、收集反馈等）继续加在本服务器下。

实现要点：

- **复用非阻塞卡片全链路**：payload 与 AskUserQuestion 非阻塞模式同构
  （``_blocking: False`` + ``questions`` + 可选 ``_images``），经同一 ``on_ask_user``
  回调进 ``MainWindow._handle_pending_question`` → 落盘 ``pending_questions.json``
  → 「待确认卡片」窗口；用户的答复走既有的「随下次运行注入 / ▶ 立即处理」链路，
  本模块零新增 UI/落盘代码。
- **工具描述（模型唯一能看到的说明书）不写死**：真实默认值在
  ``config/mcp_prompt_defaults.yaml``（``user.prompt``），每项目可在
  「AI 配置 → MCP」页覆写（settings.yaml 的 ``mcp_prompts``）；两者皆空时才用
  :data:`FALLBACK_CONFIRM_DESCRIPTION` 兜底（仅防配置文件缺失，勿当作默认提示词维护）。
- 与 ask_user_tool / hypium_tool 同款：``create_sdk_mcp_server`` 进程内发布，
  handler 闭包绑定**本 run 的** AskUserBridge（多项目/并发 run 各归各）。
"""

from __future__ import annotations

import json
import uuid
from typing import Any, Optional

from claude_agent_sdk import create_sdk_mcp_server, tool

from core.bridge.ask_user import AskUserBridge
from ..logger import logger

# MCP 服务器与工具命名
USER_SERVER_NAME = "user"
USER_CONFIRM_TOOL_NAME = "confirm"
# SDK 中 MCP 工具的完整调用名
USER_CONFIRM_FULL_NAME = f"mcp__{USER_SERVER_NAME}__{USER_CONFIRM_TOOL_NAME}"

# 兜底工具描述：仅当 config/mcp_prompt_defaults.yaml 缺失/损坏且无每项目覆写时使用。
# 真正的默认提示词在配置文件里（勿搬回代码），见模块 docstring。
FALLBACK_CONFIRM_DESCRIPTION = (
    "向用户登记一张非阻塞确认卡片后立即返回（不等待）：写清楚要用户确认/验收的事项，"
    "用户会在方便时处理（通过=PASS、不通过=填写原因），答复随之后的运行回传给你。"
)

# 卡片上固定提供的判定选项（通过=PASS；不通过 → 用户在自由文本框填原因，填写后优先采用）
_PASS_OPTION = {"label": "通过（PASS）", "description": "确认通过"}
_FAIL_OPTION = {"label": "不通过", "description": "选此项后请在下方输入框填写原因"}

# 工具回执里追加的说明：告诉模型答复以什么形式回来（与 AskUserQuestion 非阻塞回执互补）
_CONFIRM_RECEIPT_NOTE = (
    " 用户将按「通过=PASS / 不通过=原因」作答，答复会随之后的运行回传，不要重复登记。"
)

# ── 工具输入 schema（statement 必填；images 与 AskUserQuestion 同款语义）──
_USER_CONFIRM_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "statement": {
            "type": "string",
            "description": (
                "要用户确认的事项：你**无法自行确认、需要人来确认**的事实"
                "（如截图里某控件的状态是否正常、某网页里的链接是否可达）。"
                "一两句话写清「我无法确认什么」，不要把修复报告/工作总结塞进来"
                "（那些写在对话输出里）。支持 markdown；实在无法复现场景时"
                "才用较长的文字把场景描述清楚。"
            ),
        },
        "header": {
            "type": "string",
            "description": "短标签（≤12 字符），如「登录测试」，显示在卡片标题旁",
        },
        "repro": {
            "type": "string",
            "description": (
                "复现指令（强烈建议）：用户点卡片上的「🔄 复现」时，它会作为提示词"
                "发回给你，指挥你把该场景重新呈现出来（重新打开页面/重新截图/"
                "把设备操作到该状态）。写操作步骤，不写结论；实在无法复现场景时省略。"
            ),
        },
        "images": {
            "type": "array",
            "description": (
                "截图/产物证据（可选）。元素是图片文件路径（相对项目根或绝对路径）"
                "或 ``data:image/png;base64,...`` 内联图片，显示在确认卡片上。"
            ),
            "items": {"type": "string"},
        },
        "test_case": {
            "type": "object",
            "description": "逐步截图的人工测试验收；截图仅在用户卡片展示，不给 AI 看。复现指令由这些步骤生成。",
            "properties": {
                "title": {"type": "string"},
                "preconditions": {"type": "string"},
                "final_check": {"type": "string"},
                "steps": {"type": "array", "minItems": 1, "maxItems": 100,
                          "items": {"type": "object", "properties": {
                              "description": {"type": "string"}, "check": {"type": "string"},
                              "image": {"type": "string", "description": "本地截图路径，不传 base64"},
                              "action": {"type": "string"}, "args": {"type": "object"},
                              "screenshot": {"type": "string", "enum": ["app", "system", "none"]},
                              "status": {"type": "string"}, "error": {"type": "string"},
                          }, "required": ["description", "check"]}},
            }, "required": ["title", "final_check", "steps"],
        },
    },
    "required": ["statement"],
}


def make_confirm_payload(args: dict[str, Any]) -> dict[str, Any]:
    """从工具入参组装推给 UI 的 payload（与 AskUserQuestion 非阻塞模式同构）。

    ``_blocking=False`` 让宿主走「落盘待确认卡片」分支；``_question_id`` 全局唯一。
    """
    statement = str(args.get("statement") or "").strip() or "（AI 未填写确认事项）"
    header = str(args.get("header") or "").strip() or "非阻塞确认"
    question: dict[str, Any] = {
        "question": statement,
        "header": header[:12],
        "options": [_PASS_OPTION, _FAIL_OPTION],
    }
    # 复现指令：用户点「🔄 复现」时宿主把它作为提示词发回该卡片所在会话。
    # 非空才放键（老记录结构零差异；store 对 questions 泛化透传，落盘/读回免改）。
    repro = str(args.get("repro") or "").strip()
    if repro:
        question["repro"] = repro
    case = args.get("test_case")
    if isinstance(case, dict):
        from core.testing.test_evidence import replay_prompt
        if not case.get("title") or not case.get("final_check") or not isinstance(case.get("steps"), list) or not 1 <= len(case["steps"]) <= 100:
            raise ValueError("test_case 需要标题、最终检测点及 1～100 个步骤")
        if any(not isinstance(s, dict) or not s.get("description") or not s.get("check") for s in case["steps"]):
            raise ValueError("每一步需要操作内容与检测点")
        if any(not isinstance(s.get("image", ""), str) or s.get("image", "").lower().startswith(("data:", "http:", "https:")) for s in case["steps"]):
            raise ValueError("测试截图只接受本地文件路径，不接受 base64 或远程图片")
        question["test_case"] = json.loads(json.dumps(case, ensure_ascii=False))
        question["repro"] = replay_prompt(case)
        question["human_review"] = True
        if case.get("execution_status") in ("failed", "cancelled") or any(
            s.get("status") in ("failed", "not_run") or (s.get("screenshot", "app") != "none" and not s.get("image")) for s in case["steps"]
        ):
            question["options"] = [
                {"label": "确认失败", "description": "步骤未完整执行或截图缺失，不能判 PASS"},
                {"label": "需要重测", "description": "在真机重新执行后验收"},
            ]
    payload: dict[str, Any] = {
        "_question_id": str(uuid.uuid4()),
        "_blocking": False,
        "questions": [question],
    }
    images = args.get("images")
    if isinstance(images, list) and images:
        payload["_images"] = [str(x) for x in images]
    return payload


def _receipt_with_note(answer: Any) -> dict:
    """在 AskUserQuestion 非阻塞回执上追加 confirm 特有的回传说明（拷贝，不改入参）。"""
    if not isinstance(answer, dict):
        return {"answered": False, "pending": True, "reason": _CONFIRM_RECEIPT_NOTE.strip()}
    out = dict(answer)
    out["reason"] = str(answer.get("reason") or "") + _CONFIRM_RECEIPT_NOTE
    return out


def build_user_mcp_server(
    bridge: Optional[AskUserBridge] = None,
    confirm_description: str = "",
):
    """构建 user 互动工具集的进程内 MCP 服务器配置。

    Args:
        bridge: 本 run 专属 AskUserBridge（与 AskUserQuestion 共用同一个 run 桥，
            复用其 on_ask_user 推送链路）；None 时走 ask_user_tool 的全局单例
            （tests/旧调用方兼容）。
        confirm_description: 工具描述（来自 config/mcp_prompt_defaults.yaml 或每项目
            覆写）；空串时用 :data:`FALLBACK_CONFIRM_DESCRIPTION` 兜底。
    """
    from core.bridge.ask_user import get_bridge

    desc = (confirm_description or "").strip() or FALLBACK_CONFIRM_DESCRIPTION
    target_bridge = bridge if bridge is not None else get_bridge()

    @tool(USER_CONFIRM_TOOL_NAME, desc, _USER_CONFIRM_SCHEMA)
    async def _confirm(args: dict[str, Any]) -> dict[str, Any]:
        payload = make_confirm_payload(args)
        logger.info("user.confirm 非阻塞登记: id=%s", payload["_question_id"])
        # blocking=False：只登记不等待，AskUserBridge.ask 的早退分支立即返回回执
        answer = _receipt_with_note(await target_bridge.ask(payload, blocking=False))
        # MCP 工具结果格式：{"content": [{"type": "text", "text": "..."}]}
        return {"content": [{"type": "text", "text": json.dumps(answer, ensure_ascii=False)}]}

    return create_sdk_mcp_server(
        name=USER_SERVER_NAME,
        version="1.0.0",
        tools=[_confirm],
    )
