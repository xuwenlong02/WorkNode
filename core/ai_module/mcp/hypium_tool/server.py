"""hypium-tool 进程内 MCP 服务器。

把「连接设备 / 启应用 / 等控件 / 点按输入 / 滑动拖拽 / 截图 / 断言 / 属性读取 /
Toast 校验 / 诊断」封装成 SDK 工具（``mcp__hypium__<name>``），SKILL 的
「防瞎跑 / safe_wait / 失败即停 / finally 释放」全部写进 safe_ops / driver_manager，
agent 只管拼测试流程。工具清单与 ``externals/skills/auto-testing/SKILL.md`` 的
能力一一对应（Python 调用语句在工具侧的等价物，默认提示词即据此改写）。

与 ask_user_tool / actions 同款：``tool(name, desc, schema)`` 装饰器 +
``create_sdk_mcp_server(name, version, tools)`` 进程内发布，不进外部 stdio。
全部工具运行在 ``asyncio.to_thread`` worker 线程（避免阻塞 SDK 事件循环），
且包一层超时（TOOL_TIMEOUT_SEC），超时/异常都按失败文本回传，agent 可据此
调整策略而非整轮中断。
"""

from __future__ import annotations

import asyncio
import base64
import inspect
import json
import os
from threading import Event
from typing import Any, Callable, Dict, Optional

from claude_agent_sdk import create_sdk_mcp_server, tool

from . import safe_ops, diagnostics
from .config import (
    DEFAULT_START_TIMEOUT,
    DEFAULT_WAIT_TIMEOUT,
    TOOL_TIMEOUT_SEC,
    VIEW_BUDGET_PER_RUN,
)
from .driver_manager import get_driver_manager
from .devices import list_devices
from .shot_view import clamp_view_edge, parse_region, render_view

# MCP 服务器与工具命名
HYPIUM_SERVER_NAME = "hypium"

# ───────────── 工具同步实现（薄 API 包装，schema 与函数参数一一对应） ─────────────

def _connect(device_sn: Optional[str] = None, log_level: str = "info") -> dict:
    """连接设备（幂等）。device_sn 为空时连第一台可用设备。"""
    mgr = get_driver_manager()
    mgr.connect(device_sn=device_sn, log_level=log_level)
    return {"connected": True, "device_sn": mgr.device_sn}


def _prepare(wake: bool = True, unlock: bool = True, sleep_minutes: int = 10,
             go_home: bool = True) -> dict:
    """唤醒/解锁/延长休眠/回桌面 —— 测试前置（无密码锁屏；有密码先人工处理）。"""
    drv = get_driver_manager().driver
    if wake:
        drv.wake_up_display()
    if unlock:
        drv.unlock()
    drv.set_sleep_time(float(sleep_minutes * 60))
    if go_home:
        drv.go_home()
    drv.wait_for_idle(idle_time=0.5, timeout=10)
    return {"prepared": True, "sleep_minutes": sleep_minutes}


def _start_app(package_name: str, page_name: Optional[str] = None,
               wait_text: Optional[str] = None,
               timeout: int = DEFAULT_START_TIMEOUT) -> dict:
    """启动 App（bundle/ability），可选等主页控件出现再返回。"""
    drv = get_driver_manager().driver
    if page_name:
        drv.start_app(package_name, page_name)
    else:
        drv.start_app(package_name)
    if wait_text:
        safe_ops.safe_wait(text=wait_text, timeout=timeout, step_desc="start_app")
    return {"started": package_name, "page": page_name}


def _launch_by_name(app_name="", wait_text=None, timeout=DEFAULT_WAIT_TIMEOUT) -> dict:
    """按应用显示名从桌面图标启动（Launcher，仅手机；模拟器报错——陷阱#11）。"""
    safe_ops.launch_by_name(app_name=app_name, wait_text=wait_text, timeout=timeout,
                            step_desc="launch")
    return {"launched": app_name}


def _stop_app(package_name: str) -> dict:
    """停止应用（冷启动恢复初始态：@State 计数断言/输入焦点复位前先 stop 再 start）。"""
    get_driver_manager().driver.stop_app(package_name)
    return {"stopped": package_name}


def _wait(text=None, type=None, key=None, id=None, description=None,
          text_match="EQUALS", timeout=DEFAULT_WAIT_TIMEOUT, scroll_type=None,
          step_desc="wait") -> dict:
    """等待控件出现；找不到 → 截图+拉日志+抛错（失败即停）。"""
    safe_ops.safe_wait(text=text, type=type, key=key, id=id, description=description,
                       text_match=text_match, timeout=timeout, scroll_type=scroll_type,
                       step_desc=step_desc)
    return {"ok": True, "found": text or type or key or id}


def _touch(text=None, type=None, key=None, id=None, mode="normal",
           scroll_type=None, step_desc="touch", timeout=DEFAULT_WAIT_TIMEOUT) -> dict:
    """先 wait 再 touch；绝不盲点。mode 默认 normal，可换 long_click 等。"""
    safe_ops.touch_by(text=text, type=type, key=key, id=id, mode=mode,
                      scroll_type=scroll_type, step_desc=step_desc, timeout=timeout)
    return {"ok": True, "touched": text or type or key or id}


def _input(type="TextInput", text="", step_desc="input", timeout=5, clear=True) -> dict:
    """输入文本并回读校验（verify），防「输入没进去」。"""
    actual = safe_ops.input_text(type=type, text=text, step_desc=step_desc,
                                 timeout=timeout, clear=clear)
    return {"ok": True, "input_verified": actual}


def _swipe(direction="UP", distance=40, area_type=None, swipe_time=0.3,
           fling=False) -> dict:
    """按方向百分比滑动（UP/DOWN/LEFT/RIGHT）；fling=True 抛滑（惯性快速滚）。"""
    safe_ops.swipe_dir(direction=direction, distance=distance, area_type=area_type,
                       swipe_time=swipe_time, fling=fling)
    return {"ok": True, "direction": direction, "fling": fling}


def _slide(start_x=0, start_y=0, end_x=0, end_y=0, slide_time=0.3) -> dict:
    """按坐标精准滑动：从 (start_x, start_y) 滑到 (end_x, end_y)。"""
    safe_ops.slide_xy(start_x=start_x, start_y=start_y, end_x=end_x, end_y=end_y,
                      slide_time=slide_time)
    return {"ok": True, "from": [start_x, start_y], "to": [end_x, end_y]}


def _drag(start_text=None, start_type=None, end_text=None, end_type=None,
          step_desc="drag", timeout=DEFAULT_WAIT_TIMEOUT) -> dict:
    """把控件 A 拖到控件 B（两端都先 wait 到再拖，防瞎跑）。"""
    safe_ops.drag_between(start_text=start_text, start_type=start_type,
                          end_text=end_text, end_type=end_type,
                          step_desc=step_desc, timeout=timeout)
    return {"ok": True, "dragged": f"{start_text or start_type} -> {end_text or end_type}"}


def _select(combo_type="ComboBox", option_text="", option_type="ListItem",
            timeout=5, step_desc="select") -> dict:
    """下拉选择：点开 ComboBox → 选选项 → 读回校验。"""
    actual = safe_ops.select_dropdown(combo_type=combo_type, option_text=option_text,
                                      option_type=option_type, timeout=timeout,
                                      step_desc=step_desc)
    return {"ok": True, "selected": actual}


def _get_property(property="text", text=None, type=None, key=None, id=None,
                  description=None, timeout=DEFAULT_WAIT_TIMEOUT,
                  step_desc="get_prop") -> dict:
    """安全读控件属性：先 wait 到控件再读；属性名白名单校验（陷阱#7）。"""
    value = safe_ops.get_property(property=property, text=text, type=type, key=key,
                                  id=id, description=description, timeout=timeout,
                                  step_desc=step_desc)
    return {"ok": True, "property": property, "value": value}


def _list_texts(text=None, type=None, key=None, id=None, description=None,
                text_match="EQUALS", limit=50) -> dict:
    """列出匹配控件的 text 清单（REGEXP 失效的替代：拉回清单本地过滤）。"""
    texts = safe_ops.list_texts(text=text, type=type, key=key, id=id,
                                description=description, text_match=text_match,
                                limit=limit)
    return {"count": len(texts), "texts": texts}


def _current_app() -> dict:
    """读当前前台应用与页面（多窗口/跨应用跳转验证）。"""
    return diagnostics.current_app()


def _toast_listen() -> dict:
    """开启 Toast 监听（必须在触发 Toast 的操作之前调用）。"""
    safe_ops.start_toast_listen()
    return {"listening": True}


def _toast_check(expect_text="", fuzzy="equal", timeout=3, step_desc="toast") -> dict:
    """校验最新 Toast 内容；不符 → 截图+拉日志+报错（失败即停）。"""
    return safe_ops.check_toast(expect_text=expect_text, fuzzy=fuzzy,
                                timeout=timeout, step_desc=step_desc)


def _screenshot(step_desc="shot", in_pc=True) -> dict:
    """应用层窗口截图（.jpeg），返回路径与分辨率。"""
    return diagnostics.capture_screenshot(step_desc=step_desc, in_pc=in_pc)


def _system_dialog_screenshot(step_desc="dialog") -> dict:
    """系统/弹窗级截图（snapshot_display，整屏），应用层 capture_screen 拍不到。"""
    return diagnostics.capture_system_dialog(step_desc=step_desc)


# 受控看图的每 run 计数（build_hypium_mcp_server 每次构建即每 run 时复位）
_VIEW_STATE = {"views": 0}


def _reset_view_budget() -> None:
    _VIEW_STATE["views"] = 0


def _view_shot(path: str, region: Optional[str] = None, max_edge=None) -> dict:
    """受控看图（唯一入口）：预算 → 裁剪/降采样 → 图片块 + 剩余预算文本。

    Read 图片被权限层 deny 规则拒绝后，模型经此看图：任何本地图片都压到
    max_edge 内（几十 KB 级）才进会话，region 可像素级裁剪局部细看。
    """
    budget = VIEW_BUDGET_PER_RUN
    if budget and _VIEW_STATE["views"] >= budget:
        raise RuntimeError(
            f"本 run 看图预算已用完（{budget} 次）：请依据控件树/hilog/属性等文字"
            "证据继续；确需人眼判定请联系用户直接看图确认"
        )
    reg = parse_region(region) if region else None
    data, size = render_view(path, region=reg, max_edge=clamp_view_edge(max_edge))
    _VIEW_STATE["views"] += 1
    left = (budget - _VIEW_STATE["views"]) if budget else -1
    return {
        "content": [
            {
                "type": "image",
                "data": base64.b64encode(data).decode("ascii"),
                "mimeType": "image/jpeg",
            },
            {
                "type": "text",
                "text": json.dumps(
                    {"success": True, "size": size,
                     "budget_left": left if left >= 0 else "不限"},
                    ensure_ascii=False,
                ),
            },
        ]
    }


def _assert_exist(text=None, type=None, expect=True, timeout=3) -> dict:
    """断言控件存在（expect=True）或不存在（expect=False）；不符 → 失败即停。"""
    drv = get_driver_manager().driver
    from .by_builder import build_by
    by = build_by(text=text, type=type)
    exists = bool(drv.check_component_exist(by, expect_exist=expect, wait_time=timeout))
    if exists != bool(expect):
        raise AssertionError(
            f"hypium assert_exist 失败: expect={'存在' if expect else '不存在'} 实际存在={exists} by={by}"
        )
    return {"assert_pass": True, "expect": expect, "actual_exists": exists}


def _diagnose(text=None, type=None, step_desc="diagnose") -> dict:
    """标准超时诊断：截图 + 前台 App/页 + hilog + 控件是否存在。"""
    return diagnostics.diagnose(text=text, type=type, step_desc=step_desc)


def _lock_state() -> dict:
    """查询屏幕锁屏状态（hidumper 行解析，best-effort）。"""
    return diagnostics.lock_state()


def _disconnect() -> dict:
    """恢复休眠并关闭驱动，释放设备（测试结束必调 —— finally 语义）。"""
    get_driver_manager().close()
    return {"disconnected": True}


# ───────────── 工具 Schema（写清参数含义，指导模型用法，杜绝瞎跑） ─────────────

def _obj(properties: dict, required: Optional[list] = None) -> dict:
    schema: Dict[str, Any] = {"type": "object", "properties": properties}
    if required:
        schema["required"] = required
    return schema


def _p(type_: str, desc: str, enum: Optional[list] = None, default=None) -> dict:
    p: Dict[str, Any] = {"type": type_, "description": desc}
    if enum is not None:
        p["enum"] = enum
    if default is not None:
        p["default"] = default
    return p


# 每种工具的 schema（模型侧即 JSON Schema，docstring 之外的关键指引）
_TOOLS: list[dict] = [
    {
        "name": "hypium_list_devices",
        "description": "自动获取已连接的 HDC 设备 SN，无需先连接。仅一台直接使用；多台时让用户从列表选择，不要求手工输入 SN。空列表时提示连接设备。",
        "schema": _obj({}),
        "func": list_devices,
    },
    {
        "name": "hypium_connect",
        "description": "连接 HarmonyOS 设备（hypium UiDriver）。调用其它工具前必须先连接。"
                       "device_sn 为空连第一台可用设备；log_level 可选 info/debug。",
        "schema": _obj({
            "device_sn": _p("string", "设备 SN；空则用 hdc 找到的第一台设备"),
            "log_level": _p("string", "日志级别 info/debug", ["info", "debug"], "info"),
        }),
        "func": _connect,
    },
    {
        "name": "hypium_prepare",
        "description": "测试前置：唤醒屏幕 / 解锁（无密码屏）/ 延长休眠多久不黑屏 / 回桌面。"
                       "有密码锁屏请先人工解锁，勿指望此工具（陷阱#12）。",
        "schema": _obj({
            "wake": _p("boolean", "是否唤醒屏幕", None, True),
            "unlock": _p("boolean", "是否上滑解锁", None, True),
            "sleep_minutes": _p("integer", "延长休眠多少分钟", None, 10),
            "go_home": _p("boolean", "是否回桌面", None, True),
        }),
        "func": _prepare,
    },
    {
        "name": "hypium_start_app",
        "description": "按 bundle/ability 启动 App；可选 wait_text 等首页控件出现再返回"
                       "（用真实等待而非 sleep）。",
        "schema": _obj({
            "package_name": _p("string", "应用包名"),
            "page_name": _p("string", "入口 Ability 页名（可选）"),
            "wait_text": _p("string", "主页要等待的场景控件文本（可选）"),
            "timeout": _p("integer", "等待超时秒数", None, DEFAULT_START_TIMEOUT),
        }, ["package_name"]),
        "func": _start_app,
    },
    {
        "name": "hypium_launch_by_name",
        "description": "按应用显示名（如「设置」）从桌面图标启动（Launcher，仅手机；"
                       "模拟器报 No such app——陷阱#11，模拟器改用 hypium_start_app 包名启动）。"
                       "wait_text 等首页标志控件出现再返回，确认启动成功。",
        "schema": _obj({
            "app_name": _p("string", "应用显示名（桌面图标下的名字）"),
            "wait_text": _p("string", "主页要等待的标志控件文本（可选）"),
            "timeout": _p("integer", "等待超时秒数", None, DEFAULT_WAIT_TIMEOUT),
        }, ["app_name"]),
        "func": _launch_by_name,
    },
    {
        "name": "hypium_stop_app",
        "description": "停止应用。热启动会保留页面 @State 状态：断言计数/验证初始态前"
                       "先 stop 再 start（冷启动）；输入留下的永久焦点也只有 stop_app 能复位"
                       "（陷阱#5/#9）。",
        "schema": _obj({
            "package_name": _p("string", "应用包名"),
        }, ["package_name"]),
        "func": _stop_app,
    },
    {
        "name": "hypium_wait",
        "description": "安全等待控件出现。找不到会截图+拉 hilog 并报错（失败即停），"
                       "不要靠 time.sleep 盲等。scroll_type 传入滚动容器可在其内部滚动查找。",
        "schema": _obj({
            "text": _p("string", "控件文本"),
            "type": _p("string", "控件类型（TextInput/ComboBox/ListItem/Button 等）"),
            "key": _p("string", "资源 key"),
            "id": _p("string", "资源 id"),
            "description": _p("string", "可访问性描述"),
            "text_match": _p("string", "文本匹配方式", ["EQUALS", "CONTAINS", "STARTS_WITH", "ENDS_WITH"], "EQUALS"),
            "timeout": _p("integer", "超时秒数", None, DEFAULT_WAIT_TIMEOUT),
            "scroll_type": _p("string", "滚动容器类型（如 Scroll/List），可选"),
            "step_desc": _p("string", "本次步骤名（用于失败截图命名）", None, "wait"),
        }),
        "func": _wait,
    },
    {
        "name": "hypium_touch",
        "description": "先 wait 到目标再点按，绝不盲点。mode 默认 normal，可换 long_click/double_click。"
                       "scroll_type 传入滚动容器则在容器内滚动到目标再点。",
        "schema": _obj({
            "text": _p("string", "控件文本"),
            "type": _p("string", "控件类型"),
            "key": _p("string", "资源 key"),
            "id": _p("string", "资源 id"),
            "mode": _p("string", "点按模式", ["normal", "long_click", "double_click"], "normal"),
            "scroll_type": _p("string", "滚动容器类型（可选）"),
            "step_desc": _p("string", "步骤名", None, "touch"),
            "timeout": _p("integer", "等待超时秒数", None, DEFAULT_WAIT_TIMEOUT),
        }),
        "func": _touch,
    },
    {
        "name": "hypium_input",
        "description": "在输入框输入文本并回读验证。只输默认模式（API17 默认），避免 mode 要求 API>=20。"
                       "嵌套滚动场景先定位到位（swipe/find）再输入，别先输入破坏滚动焦点（陷阱#5）。",
        "schema": _obj({
            "type": _p("string", "输入框类型", None, "TextInput"),
            "text": _p("string", "要输入的文本"),
            "step_desc": _p("string", "步骤名", None, "input"),
            "timeout": _p("integer", "等待超时秒数", None, 5),
            "clear": _p("boolean", "输入前是否清空", None, True),
        }, ["text"]),
        "func": _input,
    },
    {
        "name": "hypium_swipe",
        "description": "按方向百分比在屏幕上/区域内滑动。direction 为 UP/DOWN/LEFT/RIGHT。"
                       "fling=true 抛滑（惯性快速滚动，适合长列表）。",
        "schema": _obj({
            "direction": _p("string", "滑动方向", ["UP", "DOWN", "LEFT", "RIGHT"], "UP"),
            "distance": _p("integer", "滑动距离（占总屏百分比 1-100）", None, 40),
            "area_type": _p("string", "滑动区域控件类型（可选，只在该区域内滑）"),
            "swipe_time": _p("number", "滑动时长秒", None, 0.3),
            "fling": _p("boolean", "抛滑（惯性快速滚动）", None, False),
        }),
        "func": _swipe,
    },
    {
        "name": "hypium_slide",
        "description": "按坐标精准滑动：从 (start_x, start_y) 滑到 (end_x, end_y)，"
                       "适合需要精确手势轨迹的场景（如滑动解锁条）。",
        "schema": _obj({
            "start_x": _p("integer", "起点 x 坐标", None, 0),
            "start_y": _p("integer", "起点 y 坐标", None, 0),
            "end_x": _p("integer", "终点 x 坐标", None, 0),
            "end_y": _p("integer", "终点 y 坐标", None, 0),
            "slide_time": _p("number", "滑动时长秒", None, 0.3),
        }),
        "func": _slide,
    },
    {
        "name": "hypium_drag",
        "description": "把控件 A 拖到控件 B（如文件拖进文件夹、滑块拖到指定档位）。"
                       "两端都先等待出现再拖（防瞎跑）。",
        "schema": _obj({
            "start_text": _p("string", "被拖控件文本"),
            "start_type": _p("string", "被拖控件类型（可选）"),
            "end_text": _p("string", "目标控件文本"),
            "end_type": _p("string", "目标控件类型（可选）"),
            "step_desc": _p("string", "步骤名", None, "drag"),
            "timeout": _p("integer", "等待超时秒数", None, DEFAULT_WAIT_TIMEOUT),
        }),
        "func": _drag,
    },
    {
        "name": "hypium_select",
        "description": "下拉选择：点开 ComboBox → 等待并点击选项 → 读回选中文本校验，"
                       "不符合则报错（避免选了没选中）。",
        "schema": _obj({
            "combo_type": _p("string", "下拉框类型", None, "ComboBox"),
            "option_text": _p("string", "要选的选项文本"),
            "option_type": _p("string", "选项类型", None, "ListItem"),
            "timeout": _p("integer", "等待超时秒数", None, 5),
            "step_desc": _p("string", "步骤名", None, "select"),
        }, ["option_text"]),
        "func": _select,
    },
    {
        "name": "hypium_get_property",
        "description": "安全读控件属性：先等控件出现再读。有效属性只有 "
                       "id/text/key/type/enabled/focused/clickable/scrollable/checked/"
                       "checkable/description/selected/bounds（没有 value——下拉框当前值"
                       "读 text，开关读 checked，陷阱#7）。",
        "schema": _obj({
            "property": _p("string", "要读的属性名", None, "text"),
            "text": _p("string", "控件文本"),
            "type": _p("string", "控件类型"),
            "key": _p("string", "资源 key"),
            "id": _p("string", "资源 id"),
            "description": _p("string", "可访问性描述"),
            "timeout": _p("integer", "等待超时秒数", None, DEFAULT_WAIT_TIMEOUT),
            "step_desc": _p("string", "步骤名（失败截图命名用）", None, "get_prop"),
        }, ["property"]),
        "func": _get_property,
    },
    {
        "name": "hypium_list_texts",
        "description": "列出匹配控件的 text 清单（上限 limit 条）。REGEXP 匹配在设备端失效"
                       "（陷阱#3），需要模糊/模式查找时用它拉回清单后自己过滤；也用于枚举下拉"
                       "选项、核对列表内容。空清单=当前页面确实没有匹配（不是失败）。",
        "schema": _obj({
            "text": _p("string", "控件文本（可配合 text_match 模糊）"),
            "type": _p("string", "控件类型"),
            "key": _p("string", "资源 key"),
            "id": _p("string", "资源 id"),
            "description": _p("string", "可访问性描述"),
            "text_match": _p("string", "文本匹配方式", ["EQUALS", "CONTAINS", "STARTS_WITH", "ENDS_WITH"], "EQUALS"),
            "limit": _p("integer", "最多返回几条", None, 50),
        }),
        "func": _list_texts,
    },
    {
        "name": "hypium_current_app",
        "description": "读当前前台应用包名与页面（多窗口/跨应用跳转验证：启动应用 B 后"
                       "核对前台确实是 B）。",
        "schema": _obj({}),
        "func": _current_app,
    },
    {
        "name": "hypium_toast_listen",
        "description": "开启 Toast 监听。必须在触发 Toast 的操作**之前**调用（点保存按钮前），"
                       "晚了监听不到；一次监听可校验多条 Toast。",
        "schema": _obj({}),
        "func": _toast_listen,
    },
    {
        "name": "hypium_toast_check",
        "description": "校验最新 Toast 内容（fuzzy=equal 全等 / contains 包含）。不符 → "
                       "截图+拉日志+报错（失败即停，不要假通过）。",
        "schema": _obj({
            "expect_text": _p("string", "期望的 Toast 文本"),
            "fuzzy": _p("string", "匹配方式", ["equal", "contains"], "contains"),
            "timeout": _p("integer", "等待 Toast 出现的秒数", None, 3),
            "step_desc": _p("string", "步骤名（失败截图命名用）", None, "toast"),
        }, ["expect_text"]),
        "func": _toast_check,
    },
    {
        "name": "hypium_screenshot",
        "description": "应用层窗口截图（强制 .jpeg 后缀——陷阱#1），返回路径与分辨率。"
                       "拍不到系统弹窗；系统弹窗用 hypium_system_dialog_screenshot（陷阱#13）。",
        "schema": _obj({
            "step_desc": _p("string", "截图名", None, "shot"),
            "in_pc": _p("boolean", "是否保存到主机端", None, True),
        }),
        "func": _screenshot,
    },
    {
        "name": "hypium_system_dialog_screenshot",
        "description": "系统/弹窗级截图（snapshot_display 拍整屏）。应用层 capture_screen 拍不到"
                       "权限弹窗/系统通知等，这类场景用它（陷阱#13）。",
        "schema": _obj({
            "step_desc": _p("string", "截图名", None, "dialog"),
        }),
        "func": _system_dialog_screenshot,
    },
    {
        "name": "hypium_view_shot",
        "description": "看图唯一入口：Read 图片会被权限规则直接拒绝。按路径读取本地图片"
                       "（截图/裁剪产物），可选 region=\"x,y,w,h\"（像素）只看局部，"
                       "自动降采样成小图回传。每 run 有限额——优先控件树/hilog/属性等"
                       "文字证据，确需人眼级判定才看图。",
        "schema": _obj({
            "path": _p("string", "本地图片文件路径"),
            "region": _p("string", '裁剪区域 "x,y,w,h"（像素，可选；小字区域可裁出来细看）'),
            "max_edge": _p("integer", "回传图长边上限 px（256-1024，默认 768）", None, 768),
        }, ["path"]),
        "func": _view_shot,
    },
    {
        "name": "hypium_assert_exist",
        "description": "断言控件存在（expect=True）或不存在（expect=False）。断言不成立 → 抛错停止"
                       "（AssertionError），不要假通过继续跑。",
        "schema": _obj({
            "text": _p("string", "控件文本"),
            "type": _p("string", "控件类型"),
            "expect": _p("boolean", "期待存在则 true", None, True),
            "timeout": _p("integer", "等待秒数", None, 3),
        }),
        "func": _assert_exist,
    },
    {
        "name": "hypium_diagnose",
        "description": "标准超时诊断：截图 + 前台 App/页 + hilog 路径 + 控件是否存在。"
                       "某步超时先调它取证，判断是启动失败/页面未跳/定位错误/系统弹窗拦截。",
        "schema": _obj({
            "text": _p("string", "未出现的控件文本（可选）"),
            "type": _p("string", "控件类型（可选）"),
            "step_desc": _p("string", "步骤名", None, "diagnose"),
        }),
        "func": _diagnose,
    },
    {
        "name": "hypium_lock_state",
        "description": "查询屏幕锁屏状态（hidumper 行解析 best-effort，返回 locked 布尔 + 原文）。"
                       "不用 is_display_locked（API 无此方法——陷阱#12）。",
        "schema": _obj({}),
        "func": _lock_state,
    },
    {
        "name": "hypium_disconnect",
        "description": "恢复休眠并关闭驱动、释放设备资源（测试流程最后必调，finally 语义）。",
        "schema": _obj({}),
        "func": _disconnect,
    },
]

# SDK 完整调用名列表（预置字符串，不依赖 hypium 可 import）
_BATCH_OPERATIONS = {t["name"]: t["func"] for t in _TOOLS if t["name"] not in {
    "hypium_list_devices", "hypium_connect", "hypium_disconnect", "hypium_view_shot", "hypium_screenshot",
    "hypium_system_dialog_screenshot", "hypium_diagnose",
}}
_BATCH_OPERATIONS["observe"] = lambda: None
_BATCH_SCHEMA = _obj({
    "device_sn": _p("string", "明确的目标设备 SN；不得默认选择其他设备"),
    "cases": {"type": "array", "minItems": 1, "maxItems": 20, "items": _obj({
        "title": _p("string", "用例名称"),
        "preconditions": _p("string", "前置条件；需要设备操作的前置条件也必须放进 steps"),
        "final_check": _p("string", "最后由人工确认的预期结果"),
        "steps": {"type": "array", "minItems": 1, "maxItems": 100, "items": _obj({
            "description": _p("string", "本步骤具体操作内容，显示在截图下方"),
            "check": _p("string", "本步骤需要人工检查的检测点"),
            "action": _p("string", "本地执行的操作；observe 只截图", list(_BATCH_OPERATIONS)),
            "args": {"type": "object", "description": "对应工具的参数，不支持任意 Python 或 shell"},
            "screenshot": _p("string", "app=应用截图，system=系统弹窗截图，none=不截图。冷启动/进入页面等准备动作必须用 none，除非本身是用例验证点", ["app", "system", "none"], "app"),
        }, ["description", "check", "action"])},
    }, ["title", "final_check", "steps"])},
}, ["device_sn", "cases"])

# Human review is the default: model-facing tools never include view_shot.
HYPIUM_TOOL_NAMES: list[str] = [f"mcp__{HYPIUM_SERVER_NAME}__{t['name']}" for t in _TOOLS
                               if t["name"] != "hypium_view_shot"] + ["mcp__hypium__hypium_run_batch"]


# ───────────── 通用 handler：同步工具 → to_thread + 超时 + 序列化 ─────────────

def _serialize_result(result: Any) -> str:
    if isinstance(result, (dict, list)):
        return json.dumps(result, ensure_ascii=False, default=str)
    if result is None:
        return "null"
    return str(result)


def _filter_args(func: Callable, args: dict) -> dict:
    """按函数签名过滤模型传入的参数，避免多余参数触发 TypeError。"""
    try:
        sig = inspect.signature(func)
        valid = sig.parameters
    except (TypeError, ValueError):
        return dict(args)
    return {k: v for k, v in args.items() if k in valid}


def _make_handler(spec: dict) -> Callable:
    """为单个工具生成 @tool 装饰器加工的异步 handler。"""
    func: Callable = spec["func"]

    @tool(spec["name"], spec["description"], spec["schema"])
    async def _handler(args: Dict[str, Any]) -> Dict[str, Any]:
        cancelled = Event()
        def invoke():
            with get_driver_manager().lock:
                if cancelled.is_set():
                    raise RuntimeError("操作已取消，未执行")
                return func(**_filter_args(func, dict(args or {})))
        try:
            result = await asyncio.wait_for(
                asyncio.to_thread(invoke),
                timeout=TOOL_TIMEOUT_SEC,
            )
            if isinstance(result, dict) and isinstance(result.get("content"), list):
                # 已是 MCP 内容块清单（如 hypium_view_shot 的图片块），原样透传
                return result
            text = _serialize_result(result)
        except asyncio.TimeoutError:
            cancelled.set()
            text = json.dumps(
                {"success": False, "error": f"hypium 工具 {spec['name']} 超时(>{TOOL_TIMEOUT_SEC}s)"},
                ensure_ascii=False,
            )
        except asyncio.CancelledError:
            cancelled.set()
            raise
        except Exception as e:  # noqa: BLE001 - 失败回传文本，agent 据实调整
            text = json.dumps(
                {"success": False, "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False,
            )
        return {"content": [{"type": "text", "text": text}]}

    return _handler


def build_hypium_mcp_server(bridge=None, project_dir=None):
    """构建 hypium 进程内 MCP 服务器配置；hypium 未装（连不了设备）时返回 None。"""
    mgr = get_driver_manager()
    if not mgr.available:
        # 不注册：宿主没装 hypium / 缺 hdc，挂上也调不通
        return None
    _reset_view_budget()  # 每次构建 = 每 run 开始，看图预算归零
    handlers = [_make_handler(spec) for spec in _TOOLS if spec["name"] != "hypium_view_shot"]

    @tool("hypium_run_batch", "批量执行测试用例，只在用例要求验证的步骤截图；准备动作设置 screenshot=none，保留操作记录；每个用例自动登记一张"
          "非阻塞人工验收卡片。操作失败停止该用例，其余独立用例继续。最终结论一律待人工确认，"
          "禁止 AI 看图判 PASS；模型只接收精简摘要和证据路径。执行前确保每个用例自带完整前置步骤。", _BATCH_SCHEMA)
    async def run_batch(args):
        from .batch import execute_batch
        from ..user_tool import make_confirm_payload
        if bridge is None or not getattr(bridge, "_on_ask", None):
            return {"isError": True, "content": [{"type": "text", "text": "人工确认通道未配置，未执行测试"}]}
        cancelled = Event()
        loop = asyncio.get_running_loop()

        async def publish(arguments, record):
            payload = make_confirm_payload(arguments)
            receipt = await bridge.ask(payload, blocking=False)
            if not receipt.get("pending"):
                raise RuntimeError(receipt.get("reason") or "人工确认卡片未登记")
            record["confirmation_id"] = payload["_question_id"]

        def on_case(arguments, record):
            asyncio.run_coroutine_threadsafe(publish(arguments, record), loop).result(timeout=15)

        try:
            result = await asyncio.to_thread(
                execute_batch, args.get("cases"), args.get("device_sn"),
                project_dir or os.getcwd(), _BATCH_OPERATIONS, cancelled, on_case,
            )
            return {"content": [{"type": "text", "text": _serialize_result(result)}]}
        except asyncio.CancelledError:
            cancelled.set()
            raise
        except Exception as exc:
            return {"isError": True, "content": [{"type": "text", "text": f"批量测试未完成：{exc}"}]}

    handlers.append(run_batch)
    return create_sdk_mcp_server(
        name=HYPIUM_SERVER_NAME,
        version="1.0.0",
        tools=handlers,
    )
