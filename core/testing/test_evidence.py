"""Shared test evidence and replay contract for MCP and human review cards."""

import json


def replay_prompt(case: dict, device_sn: str = "") -> str:
    """The displayed steps and replay instructions come from the same case."""
    plan = {key: case.get(key) for key in ("title", "preconditions", "final_check")}
    plan["steps"] = [
        {**{key: step.get(key) for key in ("description", "check", "action")},
         "args": step.get("args") or {}, "screenshot": step.get("screenshot") or "app"}
        for step in case.get("steps", [])
    ]
    target = (f"本次已确定的目标设备 SN：{device_sn}。必须使用此 SN，不得换设备或再次询问 SN。"
              if device_sn else "先调用 hypium_list_devices 自动获取设备；仅一台直接使用，多台时让用户从设备列表选择。"
              "没有设备时提示连接设备，不要求用户手工输入 SN，不默认沿用原设备。")
    return (
        "在真实手机复现以下测试场景。" + target + "\n"
        "严格执行前置条件和逐步操作，不改测试用例。使用 hypium_run_batch 执行下面的用例。"
        "仅对测试用例中需要验证的步骤截图。冷启动、唤醒、进入页面等准备动作使用 screenshot=none，除非它们本身就是用例验证点。保留操作与检测点记录，任何失败停止该用例后续步骤。"
        "所有截图由人工判定，禁止调用看图工具或视觉模型；不要自行给出 PASS。"
        "批量工具自动登记新的非阻塞人工确认卡片，不要重复登记，返回即可，不等待人工作答。"
        "缺失应用安装包、账号或前置条件时登记阻塞原因，不得臆造。\n\n"
        "以下内容与确认卡片的步骤内容同源：\n"
        + json.dumps(plan, ensure_ascii=False, indent=2)
    )


def case_question(case: dict) -> dict:
    """Build confirm arguments; evidence paths never become model image blocks."""
    return {
        "statement": f"请逐步检查「{case['title']}」的截图和检测点，并确认最终结果：\n{case['final_check']}",
        "header": "测试人工验收",
        "test_case": case,
        "repro": replay_prompt(case),
    }
