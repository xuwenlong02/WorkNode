"""Deterministic batch execution; every attempted step produces human evidence."""

import inspect
import json
import os
import time
import uuid
from threading import Event

from core.testing.test_evidence import case_question
from .driver_manager import get_driver_manager

MAX_CASES = 20
MAX_STEPS = 100


def validate_cases(cases, operations):
    if not isinstance(cases, list) or not 1 <= len(cases) <= MAX_CASES:
        raise ValueError("cases 必须包含 1～20 个用例")
    for case in cases:
        if not isinstance(case, dict) or not str(case.get("title", "")).strip() or not str(case.get("final_check", "")).strip():
            raise ValueError("每个用例必须提供 title 和 final_check")
        steps = case.get("steps")
        if not isinstance(steps, list) or not 1 <= len(steps) <= MAX_STEPS:
            raise ValueError("每个用例必须包含 1～100 个步骤")
        for step in steps:
            if not isinstance(step, dict) or step.get("action") not in operations:
                raise ValueError(f"不支持的批量操作：{step.get('action') if isinstance(step, dict) else step}")
            if not str(step.get("description", "")).strip() or not str(step.get("check", "")).strip():
                raise ValueError("每步必须填写 description（操作内容）和 check（人工检测点）")
            args = step.get("args", {})
            if not isinstance(args, dict):
                raise ValueError("步骤 args 必须是对象")
            inspect.signature(operations[step["action"]]).bind(**args)
            if step.get("screenshot", "app") not in ("app", "system", "none"):
                raise ValueError("screenshot 仅支持 app/system/none")


def execute_batch(cases, device_sn, project_dir, operations, cancelled: Event,
                  on_case=None):
    """Hold the device lock over the batch; no arbitrary Python/shell input.

    Worker cancellation is cooperative: an in-flight RPC may finish, but no
    following action starts. Evidence is persisted before publishing a card.
    """
    validate_cases(cases, operations)
    if not str(device_sn or "").strip():
        raise ValueError("必须明确指定 device_sn，不能默认操作第一台设备")
    run_id = uuid.uuid4().hex
    root = os.path.join(os.path.abspath(project_dir), ".worknode", "hypium_runs", run_id)
    os.makedirs(root, exist_ok=True)
    manager = get_driver_manager()
    started = time.monotonic()
    records = []
    with manager.lock:
        if cancelled.is_set():
            return {"run_id": run_id, "cancelled": True, "cases": []}
        if manager.device_sn and manager.device_sn != device_sn:
            raise RuntimeError("当前已连接其他设备；请先断开，不能静默切换或复用错误设备")
        driver = manager.connect(device_sn=device_sn)
        try:
            for ci, original in enumerate(cases, 1):
                if cancelled.is_set():
                    break
                case = json.loads(json.dumps(original, ensure_ascii=False))
                case.update(device_sn=device_sn, run_id=run_id, execution_status="completed",
                            verdict="pending_human", case_id=f"{run_id}-{ci}")
                case_dir = os.path.join(root, str(ci))
                os.makedirs(case_dir, exist_ok=True)
                failed = False
                for si, step in enumerate(case["steps"], 1):
                    step.update(status="not_run", image="", error="")
                    if failed or cancelled.is_set():
                        case["execution_status"] = "cancelled" if cancelled.is_set() else "failed"
                        continue
                    step_start = time.monotonic()
                    try:
                        operations[step["action"]](**step.get("args", {}))
                        step["status"] = "executed"
                    except Exception as exc:
                        step.update(status="failed", error=f"{type(exc).__name__}: {exc}")
                        failed = True
                    if step.get("screenshot", "app") != "none":
                        path = os.path.join(case_dir, f"{si:03d}.jpeg")
                        try:
                            if step.get("screenshot", "app") == "system":
                                remote = f"/data/local/tmp/wb_{run_id}_{ci}_{si}.jpeg"
                                driver.shell(f"snapshot_display -f {remote}", timeout=10)
                                driver.pull_file(remote, path, timeout=30)
                            else:
                                driver.capture_screen(path, in_pc=True)
                            if not os.path.isfile(path) or not os.path.getsize(path):
                                raise RuntimeError("截图文件不存在或为空")
                            step["image"] = path  # original image: never shrink in place
                        except Exception as exc:
                            step["error"] += f" 截图失败：{exc}"
                            step["status"] = "failed"
                            failed = True
                    step["duration_ms"] = round((time.monotonic() - step_start) * 1000)
                    if failed:
                        case["execution_status"] = "failed"
                manifest = os.path.join(case_dir, "evidence.json")
                with open(manifest, "w", encoding="utf-8") as stream:
                    json.dump(case, stream, ensure_ascii=False, indent=2)
                record = {"case_id": case["case_id"], "title": case["title"],
                          "execution_status": case["execution_status"], "verdict": "pending_human",
                          "evidence": manifest, "steps": len(case["steps"]),
                          "screenshots": sum(bool(s["image"]) for s in case["steps"])}
                records.append(record)
                if on_case is not None:
                    try:
                        on_case(case_question(case), record)
                    except Exception as exc:
                        record["confirmation_error"] = str(exc)
                        break  # 保留已落盘证据，避免继续生成无法送达的卡片
        finally:
            manager.close()
    result = {"run_id": run_id, "cases": records, "cancelled": cancelled.is_set(),
              "duration_ms": round((time.monotonic() - started) * 1000),
              "ai_image_calls": 0, "review": "human_only"}
    with open(os.path.join(root, "summary.json"), "w", encoding="utf-8") as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
    return result
