"""安全操作原语 —— 把 SKILL 的「防瞎跑规则」写进工具内部。

原则（勿回退）：
- **禁 time.sleep**：所有等待只走 ``wait_for_component`` / ``find_component``
  （时间由工具参数控制，不写死 sleep）。
- **先 wait 再 touch/input**：任何点按/输入前必须先确认控件在，绝不盲点。
- **失败即停**：找不到控件 → 截图 + 拉 hilog + 抛异常，让后续步骤停止，
  而不是返回「成功」给 agent 继续瞎跑。
- **输入后回读验证**：input 后读回控件 text 校验，防「输入没进去」。
- **finally 释放**：设备资源由 DriverManager 统一恢复/关闭。

本模块只在工具被调用（宿主已 connect、driver 已就绪）时运行；所有设备操作
都在 ``asyncio.to_thread`` 的 worker 线程里，经 DriverManager.lock 串行。
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from .by_builder import build_by
from .config import DEVICE_TMP_PREFIX, INPUT_IDLE_SEC, SCREENSHOT_DIR, ensure_shot_dir
from .driver_manager import get_driver_manager

# 文本匹配在布局里的合法属性名（input 回读用；不同控件可能叫 text/hint）
_TEXT_PROP = "text"


# ───── 失败快照（截图 .jpeg + 拉 hilog）—— 失败即停的前置取证 ─────
def _fail_screenshot(step_desc: str) -> str:
    """失败时截图到 SCREENSHOT_DIR（强制 .jpeg 后缀），返回路径或空串。"""
    try:
        ensure_shot_dir()
        path = os.path.join(SCREENSHOT_DIR, f"fail_{step_desc}.jpeg")
        get_driver_manager().driver.capture_screen(path, in_pc=True)
        return path
    except Exception:  # noqa: BLE001 - 截图失败不影响报错本身
        return ""


def _pull_hilog(step_desc: str) -> str:
    """把设备侧最近 hilog（约 1000 行）拉到本地，返回本地路径或空串。"""
    try:
        ensure_shot_dir()
        drv = get_driver_manager().driver
        dev = os.path.join(DEVICE_TMP_PREFIX, f"last_hilog_{step_desc}.txt")
        drv.shell(f"hilog -t 1000 > {dev}", timeout=5)
        local = os.path.join(SCREENSHOT_DIR, f"last_hilog_{step_desc}.txt")
        drv.pull_file(dev, local, timeout=30)
        return local
    except Exception:  # noqa: BLE001
        return ""


def _fail(step_desc: str, reason: str) -> None:
    """失败即停：截图 + hilog + 抛 RuntimeError 终止本轮（不回「成功」）。"""
    shot = _fail_screenshot(step_desc)
    log = _pull_hilog(step_desc)
    extra = ""
    if shot:
        extra += f" 截图={shot}（仅供人工确认，禁止 AI 看图）"
    if log:
        extra += f" hilog={log}"
    raise RuntimeError(f"hypium {step_desc} 失败: {reason} (已截图+拉日志){extra}")


def _scrolled(get_comp, by, scroll_target: Optional[object], timeout: float):
    """等待控件；若给了 scroll_target（滚动容器），走 find_component 滚动查找。"""
    if scroll_target is None:
        return get_comp(by, timeout=timeout)
    return get_comp(by, scroll_target=scroll_target)


def safe_wait(text=None, type=None, key=None, id=None, description=None,
              text_match="EQUALS", timeout=10, scroll_type=None,
              step_desc="wait") -> object:
    """安全等待控件出现；找不到 → 截图+拉日志+抛异常（不返回成功）。

    scroll_type: 滚动容器类型（如 Scroll / List），找不到时在其内部滚动查找。
    """
    drv = get_driver_manager().driver
    by = build_by(text=text, type=type, key=key, id=id,
                  description=description, text_match=text_match)
    scroll_target = build_by(type=scroll_type) if scroll_type else None
    # wait_for_component 无 scroll_target 参数；find_component 有且自动滚动
    if scroll_target is None:
        comp = drv.wait_for_component(by, timeout=timeout)
    else:
        comp = drv.find_component(by, scroll_target=scroll_target)
    if comp is None:
        _fail(step_desc, f"控件未出现 by={by} timeout={timeout}s")
    return comp


def touch_by(text=None, type=None, key=None, id=None, mode="normal",
             scroll_type=None, step_desc="touch", timeout=10) -> bool:
    """先 wait 再 touch；绝不盲点（SKILL 强制）。scroll_type 支持在容器内滚动找到。"""
    drv = get_driver_manager().driver
    by = build_by(text=text, type=type, key=key, id=id)
    scroll_target = build_by(type=scroll_type) if scroll_type else None
    comp = _scrolled(drv.wait_for_component, by, scroll_target, timeout) if scroll_type \
        else drv.wait_for_component(by, timeout=timeout)
    if comp is None:
        _fail(step_desc, f"touch 目标未出现 by={by} timeout={timeout}s")
    # 滚动容器内用 scroll_target 让 touch 先滚到位（传 By 容器亦可）
    if scroll_target is not None:
        drv.touch(comp, mode=mode, scroll_target=scroll_target)
    else:
        drv.touch(comp, mode=mode)
    return True


def input_text(type="TextInput", text="", step_desc="input", timeout=5,
               clear=True) -> str:
    """输入文本并回读验证。

    只传默认 InputTextMode（API17 默认输入，避免 mode 要求 API>=20——SKILL 陷阱 #4）。
    嵌套滚动前不要先输入（SKILL 陷阱 #5）——本工具只定位当前可视输入框，需要
    滚动场景先调 swipe/find 定位到位再输入。
    """
    drv = get_driver_manager().driver
    by = build_by(type=type)
    comp = drv.wait_for_component(by, timeout=timeout)
    if comp is None:
        _fail(step_desc, f"输入框未出现 type={type} timeout={timeout}s")
    if clear:
        drv.clear_text(comp)
    drv.input_text(comp, text)  # mode=None 默认
    drv.wait_for_idle(idle_time=INPUT_IDLE_SEC, timeout=5)
    actual = drv.get_component_property(comp, _TEXT_PROP)
    if actual != text:
        raise AssertionError(
            f"hypium input 回读不一致: expect={text!r} actual={actual!r}"
            f"（可能未输入成功/被联想改写）step={step_desc}"
        )
    return actual


def swipe_dir(direction="UP", distance=40, area_type=None, swipe_time=0.3,
              fling=False) -> bool:
    """按方向百分比滑动；direction: UP/DOWN/LEFT/RIGHT（字符串，非 UiParam 枚举）。

    area_type: 滑动区域控件类型（可选，只在该区域内滑）。fling=True 走抛滑
    （惯性快速滚动，适合长列表），对应 ``driver.fling``。
    """
    drv = get_driver_manager().driver
    d = (direction or "UP").upper()
    if d not in {"UP", "DOWN", "LEFT", "RIGHT"}:
        raise ValueError(f"direction 只支持 UP/DOWN/LEFT/RIGHT，got {direction!r}")
    area = build_by(type=area_type) if area_type else None
    if fling:
        drv.fling(d, distance=distance, area=area, speed="fast")
    else:
        drv.swipe(d, distance=distance, area=area, swipe_time=swipe_time)
    return True


def slide_xy(start_x=0, start_y=0, end_x=0, end_y=0, slide_time=0.3) -> bool:
    """按坐标精准滑动：从 (start_x, start_y) 滑到 (end_x, end_y)。"""
    drv = get_driver_manager().driver
    drv.slide((float(start_x), float(start_y)), (float(end_x), float(end_y)),
              slide_time=slide_time)
    return True


def drag_between(start_text=None, start_type=None, end_text=None, end_type=None,
                 step_desc="drag", timeout=10) -> bool:
    """把控件 A 拖到控件 B（如文件拖进文件夹）：两端都先 wait 到（防瞎跑）再 drag。"""
    drv = get_driver_manager().driver
    start = safe_wait(text=start_text, type=start_type, timeout=timeout,
                      step_desc=f"{step_desc}.start")
    end = safe_wait(text=end_text, type=end_type, timeout=timeout,
                    step_desc=f"{step_desc}.end")
    drv.drag(start, end)
    return True


def select_dropdown(combo_type="ComboBox", option_text="", option_type="ListItem",
                    timeout=5, step_desc="select") -> str:
    """下拉选择：点开 ComboBox → 选目标项 → 读回校验。

    顺序（SKILL 场景）：先 wait 到 ComboBox，点开，wait 到选项，点选项，
    再从 ComboBox 读回 text 判断是否选中成功。任一环节缺失都失败即停。
    """
    drv = get_driver_manager().driver
    combo_by = build_by(type=combo_type)
    combo = drv.wait_for_component(combo_by, timeout=timeout)
    if combo is None:
        _fail(step_desc, f"下拉框未出现 type={combo_type} timeout={timeout}s")
    drv.touch(combo)
    # 展开后等选项
    opt_by = build_by(text=option_text, type=option_type)
    opt = drv.wait_for_component(opt_by, timeout=timeout)
    if opt is None:
        _fail(step_desc, f"下拉选项未出现 text={option_text!r} type={option_type}")
    drv.touch(opt)
    actual = drv.get_component_property(combo_by, _TEXT_PROP)
    actual_str = str(actual) if actual is not None else ""
    if actual_str != option_text:
        raise AssertionError(
            f"hypium 下拉选择失败: expect={option_text!r} actual={actual_str!r} step={step_desc}"
        )
    return actual_str


# 控件属性白名单（SKILL 陷阱 #7：get_component_property 没有 value 等属性，
# 有效属性仅这些；下拉框当前值读 text、开关读 checked）
_VALID_PROPS = {"id", "text", "key", "type", "enabled", "focused", "clickable",
                "scrollable", "checked", "checkable", "description", "selected",
                "bounds"}


def get_property(property="text", text=None, type=None, key=None, id=None,
                 description=None, timeout=10, step_desc="get_prop") -> object:
    """安全读取控件属性：先 wait 到控件（防瞎跑）再读；属性名不在白名单直接拒绝。"""
    prop = (property or "text").strip()
    if prop not in _VALID_PROPS:
        raise ValueError(
            f"property 只支持 {sorted(_VALID_PROPS)}（没有 value：下拉框当前值读 text、"
            f"开关读 checked）：got {property!r}"
        )
    comp = safe_wait(text=text, type=type, key=key, id=id, description=description,
                     timeout=timeout, step_desc=step_desc)
    return get_driver_manager().driver.get_component_property(comp, prop)


def list_texts(text=None, type=None, key=None, id=None, description=None,
               text_match="EQUALS", limit=50) -> list:
    """列出匹配控件的 text 清单（REGEXP 在设备端失效的替代路径：拉回本地过滤）。

    空列表是合法结果（控件确实不在当前页面），不按失败处理；「必须存在」的
    断言语义用 assert_exist。也用于枚举下拉选项、核对列表内容。
    """
    drv = get_driver_manager().driver
    by = build_by(text=text, type=type, key=key, id=id,
                  description=description, text_match=text_match)
    comps = drv.find_all_components(by) or []
    cap = int(limit) if limit and int(limit) > 0 else 50
    texts: list = []
    for comp in comps[:cap]:
        try:
            val = drv.get_component_property(comp, _TEXT_PROP)
            texts.append(str(val) if val is not None else "")
        except Exception:  # noqa: BLE001 - 个别控件读不出不影响整份清单
            texts.append("")
    return texts


def start_toast_listen() -> bool:
    """开启 Toast 监听（必须在触发 Toast 的操作**之前**调用，晚了听不到）。"""
    get_driver_manager().driver.start_listen_toast()
    return True


def check_toast(expect_text="", fuzzy="equal", timeout=3,
                step_desc="toast") -> dict:
    """校验最新 Toast 内容；不符 → 截图+拉日志+报错（失败即停，SKILL 场景4）。"""
    drv = get_driver_manager().driver
    try:
        ok = drv.check_toast(expect_text, fuzzy=fuzzy, timeout=timeout)
    except Exception as e:  # noqa: BLE001 - check_toast 失败可能直接抛错
        _fail(step_desc, f"Toast 校验异常: {e}")
        return {}  # 不可达（_fail 必抛），仅为类型完整
    if not ok:
        latest = None
        try:
            latest = drv.get_latest_toast(timeout=1)
        except Exception:  # noqa: BLE001
            latest = None
        _fail(step_desc, f"Toast 校验失败: expect={expect_text!r} fuzzy={fuzzy} "
                         f"latest={latest!r}")
    return {"ok": True, "expect": expect_text, "fuzzy": fuzzy}


def launch_by_name(app_name="", wait_text=None, timeout=10,
                   step_desc="launch") -> bool:
    """按应用显示名从桌面图标启动（Launcher，仅手机；模拟器报 No such app —— 陷阱#11）。"""
    from hypium.action.app.launcher import Launcher  # 惰性 import（hypium_tool 惯例）
    drv = get_driver_manager().driver
    Launcher.start_app(drv, app_name)
    if wait_text:
        safe_wait(text=wait_text, timeout=timeout, step_desc=step_desc)
    return True
