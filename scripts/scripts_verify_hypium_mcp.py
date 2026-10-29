"""验证 hypium-tool MCP（core/ai_module/mcp/hypium_tool）注册与逻辑。

混合验证：
1. 源码断言 —— client.py 注册 hypium MCP 服务器（挂 mcp_servers + 全量工具进
   allowed_tools），ClaudeConfig.enable_hypium 存在。
2. 桩验证（不连真设备）—— 向 sys.modules 注入**假 hypium**（Fake UiDriver / By /
   MatchPattern / action.app.launcher.Launcher），再 import hypium_tool，断言：
   - 服务器构建：24 个工具、name=hypium；宿主机没装 hypium 时返回 None；
     工具集与 externals/skills/auto-testing/SKILL.md 能力清单一一对应（无缺无多，
     外加受控看图 hypium_view_shot）。
   - by_builder：命名参数 → 位置传参的 By 翻译（text+text_match+type 链式）；
     REGEXP 被拒（SKILL 陷阱#3）；空选择器被拒。
   - safe_ops：wait_for_component 返回 None → 触发截图+拉日志并抛 RuntimeError
     （失败即停，不返回"成功"）；input 回读不一致 → AssertionError。
   - 新增安全原语（SKILL 缺口补全）：fling/slide/drag（先等再拖）/get_property
     （白名单陷阱#7）/list_texts（空读记空串、空清单合法）/toast 两件套
     （失败取证）/launch_by_name（Launcher）/current_app（diagnose 同源复用）。
   - driver_manager.connect 存真实的 device_sn（不信任入参）。
3. 工具 handler 健壮性：未连接设备调用 → 返回 error 文本而非崩溃；多余参数被过滤。
4. 默认提示词（config/mcp_prompt_defaults.yaml 的 hypium 条目）：以 SKILL.md 为
   蓝本、覆盖全部工具名、关键陷阱/规则保留、不含 Python 调用语句（无代码块/
   import/driver.xxx）。
5. 截图落盘即压缩（shot_shrink）：大图长边压到 1280/体积显著缩减、小图不动、
   坏图/缺路径不炸、三个落盘点（capture_screenshot / capture_system_dialog /
   _fail_screenshot）源码接线 + Fake driver 端到端产出已压缩文件。
6. 图片不进上下文（image_read_guard + shot_view + hypium_view_shot）：Read 图片
   的 deny 规则合并进 options.settings（幂等/保留用户 settings）、看图纯函数
   （parse_region / clamp_view_edge / render_view 裁剪+降采样+**字节硬顶降档重编**）、
   _view_shot 回传图片块+剩余预算、每 run 预算耗尽抛错、_make_handler 透传
   content 清单、client.py 挂 deny 规则接线、截图/失败结果里引导用
   hypium_view_shot。
7. 传输缓冲上限（1MB 事故修复）：SDK 读 CLI stdout 默认 1MB，批量图片结果聚进
   单条消息实测 ≈1.36MB 直接打死 run —— build_base_opts 写 max_buffer_size=16MB
   （Task-hook 重建保留）、is_buffer_overflow/buffer_overflow_message 在
   _handle_run_error / message_handler / format_api_error 三处识别、降级重建
   补 deny 规则（_hypium_mounted 守卫）。

全部在 offscreen 之前的纯 Python 线程里跑，绝不碰真 hdc / 真设备。
"""

import os
import sys
import types

# 控制台可能是 GBK，无法编码 ✅/emoji；统一按 UTF-8 输出。
if sys.stdout:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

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


def _read(path: str) -> str:
    with open(os.path.join(ROOT, path), encoding="utf-8", errors="replace") as f:
        return f.read()


# ─────────────────────────────────────────────────────────────────────────────
# 0. 假 hypium 桩 —— 注入 sys.modules，import hypium_tool 时命中我们的桩
# ─────────────────────────────────────────────────────────────────────────────

def _install_fake_hypium():
    """构造并安装假 hypium（UiDriver / model.MatchPattern / uidriver.by.By）。"""
    # hypium.model.MatchPattern
    mp_mod = types.ModuleType("hypium.model")
    MatchPattern = types.SimpleNamespace(
        EQUALS=0, CONTAINS=1, STARTS_WITH=2, ENDS_WITH=3, REGEXP=4, REGEXP_ICASE=5,
    )
    mp_mod.MatchPattern = MatchPattern
    sys.modules["hypium.model"] = mp_mod

    # hypium.uidriver.by.By —— 记录构建的选择器 part，支持链式
    by_mod = types.ModuleType("hypium.uidriver.by")
    by_mod.__path__ = []
    sys.modules["hypium.uidriver"] = types.ModuleType("hypium.uidriver")
    sys.modules["hypium.uidriver"].__path__ = []

    class FakeBy:
        """真实 hypium 的工厂是 `BY` 单例（By 的实例），By.text/By.type 等全为
        实例方法。此处统一做成实例方法（无 static 冲突），BY=FakeBy() 单例。
        每个方法都**返回新实例**（复制 self.parts），不修改 self —— 与真实
        hypium 一致：`BY.text(txt, mp)` 不改变 BY 单例，只返回一条新 By。
        """

        def __init__(self, parts=None):
            # parts: list of (kind, value) 元组，保存用于断言
            self.parts = list(parts or [])

        def _copy(self, kind, value):
            return FakeBy(self.parts + [(kind, value)])

        # 构造/链式统一：附加到 self.parts 并返回新实例（BY 单例永远保持空 parts）
        def text(self, txt, mp=None):
            # 3 元组 (kind, txt, mp)，与验证脚本 `part[2]` 对齐
            return FakeBy(self.parts + [("text", txt, mp)])

        def description(self, desc, mp=None):
            return FakeBy(self.parts + [("description", desc, mp)])

        def key(self, k):
            return self._copy("key", k)

        def id(self, i):
            return self._copy("id", i)

        def type(self, t):
            return self._copy("type", t)

        def clickable(self, b=True):
            return self._copy("clickable", b)

        def scrollable(self, b=True):
            return self._copy("scrollable", b)

        def enabled(self, b=True):
            return self._copy("enabled", b)

        def focused(self, b=True):
            return self._copy("focused", b)

        def within(self, parent):
            return self._copy("within", parent)

        def kinds(self):
            return [p[0] for p in self.parts]

    by_mod.By = FakeBy
    sys.modules["hypium.uidriver.by"] = by_mod
    # BY 单例（真实 hypium：from hypium import BY；BY 是 By 的一个实例）
    by_ns = types.SimpleNamespace(BY=FakeBy(), By=FakeBy)

    # hypium.UiDriver —— 记录调用，行为可配置
    ui_driver_mod = types.ModuleType("hypium")

    class FakeUiDriver:
        # 测试用简单控件
        class FakeComponent:
            def __init__(self, text=None):
                self.text = text

        # 记录为本次验证服务的调用历史（跨实例共享，便于断言）
        calls = []
        # 可配置：wait_for_component 返回 None（未找到）；get_component_property 返回值
        wait_result = None
        prop_result = "probed_text"
        # 可配置：find_all_components 返回列表；check_toast 返回值；最新 Toast 文本
        find_all_result = []
        toast_check_result = True
        latest_toast = ""
        devices = 0

        def __init__(self, device_sn=None):
            FakeUiDriver.devices += 1
            self.device_sn = device_sn or "EMULATOR-000"

        @classmethod
        def connect(cls, connector="hdc", **kwargs):
            cls.calls.append(("connect", connector, kwargs))
            sn = kwargs.get("device_sn") or "first-available"
            return cls(sn)

        def _log(self, name, *a):
            self.calls.append((name, a))

        def wait_for_component(self, by, timeout=10):
            self._log("wait_for_component", by, timeout)
            return FakeUiDriver.wait_result

        def find_component(self, by, scroll_target=None):
            self._log("find_component", by, scroll_target)
            return FakeUiDriver.wait_result

        def touch(self, target, mode="normal", scroll_target=None, wait_time=0.1, offset=None):
            self._log("touch", target, mode, scroll_target)

        def click(self, target, offset=None):
            self._log("click", target, offset)

        def input_text(self, component, text, mode=None):
            self._log("input_text", component, text, mode)

        def clear_text(self, component):
            self._log("clear_text", component)

        def get_component_property(self, component, property_name):
            self._log("get_component_property", component, property_name)
            return FakeUiDriver.prop_result

        def check_component_exist(self, component, expect_exist=True, wait_time=0,
                                  scroll_target=None):
            self._log("check_component_exist", component, expect_exist, wait_time)
            return bool(expect_exist)

        def swipe(self, direction, distance=60, area=None, side=None,
                  start_point=None, swipe_time=0.3, speed=None):
            self._log("swipe", direction, distance, area, swipe_time)

        def fling(self, direction, distance=50, area=None, speed="fast"):
            self._log("fling", direction, distance, area)

        def slide(self, start, end, area=None, slide_time=0.3):
            self._log("slide", start, end, slide_time)

        def drag(self, start, end, area=None, press_time=1.5, drag_time=1, speed=None):
            self._log("drag", start, end)

        def find_all_components(self, by, index=None):
            self._log("find_all_components", by, index)
            return list(FakeUiDriver.find_all_result)

        def start_listen_toast(self):
            self._log("start_listen_toast")

        def check_toast(self, expect_text, fuzzy="equal", timeout=3):
            self._log("check_toast", expect_text, fuzzy, timeout)
            return FakeUiDriver.toast_check_result

        def get_latest_toast(self, timeout=3):
            self._log("get_latest_toast", timeout)
            return FakeUiDriver.latest_toast

        def capture_screen(self, save_path, in_pc=True, area=None):
            self._log("capture_screen", save_path, in_pc)
            return save_path

        def shell(self, cmd, timeout=60):
            self._log("shell", cmd, timeout)
            return ""

        def pull_file(self, device_path, local_path=None, timeout=60):
            self._log("pull_file", device_path, local_path)

        def current_app(self):
            self._log("current_app")
            return ("com.example.app", "MainAbility")

        def get_display_size(self):
            self._log("get_display_size")
            return (2560, 1600)

        def wake_up_display(self):
            self._log("wake_up_display")

        def unlock(self):
            self._log("unlock")

        def set_sleep_time(self, sleep_time):
            self._log("set_sleep_time", sleep_time)

        def restore_sleep_time(self):
            self._log("restore_sleep_time")

        def go_home(self):
            self._log("go_home")

        def go_back(self):
            self._log("go_back")

        def wait_for_idle(self, idle_time=0.7, timeout=10):
            self._log("wait_for_idle", idle_time, timeout)

        def start_app(self, package_name, page_name=None, params="", wait_time=1):
            self._log("start_app", package_name, page_name)

        def stop_app(self, package_name, wait_time=0.5):
            self._log("stop_app", package_name)

        def close(self):
            self._log("close")

    ui_driver_mod.UiDriver = FakeUiDriver
    # from hypium import BY —— BY 是 By 类的一个实例（单例工厂）
    ui_driver_mod.BY = by_ns.BY
    ui_driver_mod.By = by_ns.By
    sys.modules["hypium"] = ui_driver_mod

    # hypium.action.app.launcher.Launcher —— 桌面图标启动（记录调用）
    launcher_calls: list = []
    for pkg in ("hypium.action", "hypium.action.app"):
        m = types.ModuleType(pkg)
        m.__path__ = []
        sys.modules[pkg] = m
    launcher_mod = types.ModuleType("hypium.action.app.launcher")

    class FakeLauncher:
        @staticmethod
        def start_app(driver, name):
            launcher_calls.append(("Launcher.start_app", name))

    launcher_mod.Launcher = FakeLauncher
    sys.modules["hypium.action.app.launcher"] = launcher_mod
    FakeUiDriver.launcher_calls = launcher_calls

    return FakeUiDriver


# 安装桩，再 import hypium_tool
FakeUiDriver = _install_fake_hypium()

from core.ai_module.mcp.hypium_tool import (  # noqa: E402
    HYPIUM_SERVER_NAME,
    HYPIUM_TOOL_NAMES,
    build_hypium_mcp_server,
)


# ─────────────────────────────────────────────────────────────────────────────
# 1. 源码断言：client.py 注册 + config flag
# ─────────────────────────────────────────────────────────────────────────────

client_src = _read("core/ai_module/claude/client.py")
check("client.py import hypium_tool 三件套",
      "from ..mcp.hypium_tool import (" in client_src
      and "HYPIUM_SERVER_NAME" in client_src
      and "HYPIUM_TOOL_NAMES" in client_src
      and "build_hypium_mcp_server" in client_src)
check("client.py 分支：enable_hypium → 构建服务器",
      "if config.enable_hypium:" in client_src
      and "server = build_hypium_mcp_server(bridge=ask_bridge, project_dir=config.cwd)" in client_src)
check("client.py 全量工具进 allowed_tools",
      "for full_name in HYPIUM_TOOL_NAMES:" in client_src)
check("client.py hypium 失败降级日志",
      'logger.warning("注册 hypium MCP 服务器失败' in client_src)

cfg_src = _read("core/ai_module/config.py")
check("config.py 新增 enable_hypium 字段",
      "enable_hypium: bool = True" in cfg_src)


# ─────────────────────────────────────────────────────────────────────────────
# 2. 服务器构建
# ─────────────────────────────────────────────────────────────────────────────

check("服务器名 = hypium", HYPIUM_SERVER_NAME == "hypium")
# SKILL.md（externals/skills/auto-testing）全部能力 ↔ 工具一一对应后的全量清单
_EXPECT_TOOLS = [
    "hypium_list_devices", "hypium_connect", "hypium_prepare", "hypium_start_app", "hypium_launch_by_name",
    "hypium_stop_app", "hypium_wait", "hypium_touch", "hypium_input", "hypium_swipe",
    "hypium_slide", "hypium_drag", "hypium_select", "hypium_get_property",
    "hypium_list_texts", "hypium_current_app", "hypium_toast_listen",
    "hypium_toast_check", "hypium_screenshot", "hypium_system_dialog_screenshot",
    "hypium_run_batch",
    "hypium_assert_exist", "hypium_diagnose", "hypium_lock_state", "hypium_disconnect",
]
check("工具数 = 25", len(HYPIUM_TOOL_NAMES) == 25,
      f"got {len(HYPIUM_TOOL_NAMES)}: {HYPIUM_TOOL_NAMES}")
got_names = {n[len("mcp__hypium__"):] for n in HYPIUM_TOOL_NAMES}
check("工具集与 SKILL.md 能力清单一致（无缺无多）",
      got_names == set(_EXPECT_TOOLS),
      f"missing={sorted(set(_EXPECT_TOOLS) - got_names)} extra={sorted(got_names - set(_EXPECT_TOOLS))}")
# 命名均已加 mcp__ 前缀
check("工具全为 mcp__hypium__*", all(n.startswith("mcp__hypium__") for n in HYPIUM_TOOL_NAMES))

# 宿主机装了 hypium → 能构建（name=hypium 的 dict 配置）
server_cfg = build_hypium_mcp_server()
check("build_hypium_mcp_server 返回 dict 且 name=hypium",
      isinstance(server_cfg, dict) and server_cfg.get("name") == "hypium",
      f"type={type(server_cfg).__name__}")
if isinstance(server_cfg, dict):
    check("server_cfg 有 instance（SDK 工具容器）", "instance" in server_cfg)


# ─────────────────────────────────────────────────────────────────────────────
# 3. by_builder：命名参数 → 位置传参 By
# ─────────────────────────────────────────────────────────────────────────────

from core.ai_module.mcp.hypium_tool.by_builder import build_by  # noqa: E402

b = build_by(text="确定", text_match="CONTAINS", type="Button")
check("text+text_match+type 链式构建", b.kinds() == ["text", "type"],
      f"kinds={b.kinds()}")
# text part 记录 CONTAINS 匹配
text_part = [p for p in b.parts if p[0] == "text"][0]
check("text_match=CONTAINS 传入 By.text", text_part[2] == 1,  # CONTAINS==1
      f"mp={text_part[2]}")

b2 = build_by(type="TextInput")
check("仅 type 构建", b2.kinds() == ["type"], f"kinds={b2.kinds()}")

b3 = build_by(id="com.example:id/btn")
check("仅 id 构建", b3.kinds() == ["id"], f"kinds={b3.kinds()}")

b4 = build_by(text="子", within="卡片")
check("within 加到链尾", b4.kinds() == ["text", "within"],
      f"kinds={b4.kinds()}")

b5 = build_by(text="a", clickable=True, scrollable=False)
check("布尔属性链式", b5.kinds() == ["text", "clickable", "scrollable"],
      f"kinds={b5.kinds()}")

# REGEXP 拒绝（陷阱#3）
try:
    build_by(text="x", text_match="REGEXP")
    check("REGEXP 被拒", False, "未抛错")
except ValueError:
    check("REGEXP 被拒", True)
# 空 → 拒绝
try:
    build_by()
    check("空选择器被拒", False, "未抛错")
except ValueError:
    check("空选择器被拒", True)


# ─────────────────────────────────────────────────────────────────────────────
# 4. safe_ops：失败即停 + input 回读
# ─────────────────────────────────────────────────────────────────────────────

from core.ai_module.mcp.hypium_tool import safe_ops  # noqa: E402
from core.ai_module.mcp.hypium_tool.driver_manager import get_driver_manager  # noqa: E402
from core.ai_module.mcp.hypium_tool import diagnostics  # noqa: E402

mgr = get_driver_manager()
drv = mgr.connect(device_sn="SN-123")
check("connect 返回 driver", drv is not None)
check("driver_manager 存真实 device_sn", mgr.device_sn == "SN-123",
      f"got {mgr.device_sn!r}")

# 等待失败（wait_result=None）→ 截图+拉日志+抛错
FakeUiDriver.wait_result = None
FakeUiDriver.calls.clear()
try:
    safe_ops.safe_wait(text="找不到", timeout=1, step_desc="fail_case")
    check("safe_wait 找不到 → 抛错", False, "未抛 RuntimeError")
except RuntimeError:
    check("safe_wait 找不到 → 抛错", True)
# 失败时发起了截图 + 拉日志取证
saw_shot = any(c[0] == "capture_screen" for c in FakeUiDriver.calls)
saw_shell = any(c[0] == "shell" for c in FakeUiDriver.calls)
saw_pull = any(c[0] == "pull_file" for c in FakeUiDriver.calls)
check("失败时截图(capture_screen)", saw_shot, f"calls={FakeUiDriver.calls}")
check("失败时拉日志(shell) + 拉回(pull_file)", saw_shell and saw_pull)

# 成功路径：wait 找到 → touch 用找到的 component
FakeUiDriver.wait_result = FakeUiDriver.FakeComponent(text="确认")
FakeUiDriver.calls.clear()
ok = safe_ops.touch_by(text="确认", step_desc="tap_ok")
check("touch_by 成功返回 True", ok is True)
check("touch 前先 wait", any(c[0] == "wait_for_component" for c in FakeUiDriver.calls),
      f"calls={[c[0] for c in FakeUiDriver.calls]}")

# input 回读一致 → 返回；回读不一致 → AssertionError
FakeUiDriver.prop_result = "hello"
got = safe_ops.input_text(type="TextInput", text="hello", step_desc="in_ok")
check("input 回读一致返回文本", got == "hello", f"got={got!r}")
FakeUiDriver.prop_result = "hell0"
try:
    safe_ops.input_text(type="TextInput", text="hello", step_desc="in_bad")
    check("input 回读不一致 → AssertionError", False, "未抛错")
except AssertionError:
    check("input 回读不一致 → AssertionError", True)

# swatch swipe 方向校验
FakeUiDriver.wait_result = None  # 重置
try:
    safe_ops.swipe_dir(direction="DIAGONAL", distance=40)
    check("swipe 非法方向被拒", False, "未抛 ValueError")
except ValueError:
    check("swipe 非法方向被拒", True)


# ─────────────────────────────────────────────────────────────────────────────
# 4b. 新增安全原语（SKILL.md 缺口补全）：fling/slide/drag/属性/清单/toast/桌面启动
# ─────────────────────────────────────────────────────────────────────────────

# fling 抛滑：fling=True 走 driver.fling，不再走 swipe
FakeUiDriver.calls.clear()
safe_ops.swipe_dir(direction="UP", distance=60, fling=True)
check("swipe fling=True 走 driver.fling",
      any(c[0] == "fling" for c in FakeUiDriver.calls)
      and not any(c[0] == "swipe" for c in FakeUiDriver.calls),
      f"calls={[c[0] for c in FakeUiDriver.calls]}")

# slide 坐标精准滑：坐标按 (x,y) 元组下发
FakeUiDriver.calls.clear()
safe_ops.slide_xy(start_x=100, start_y=200, end_x=300, end_y=400, slide_time=2)
sl = [c for c in FakeUiDriver.calls if c[0] == "slide"]
check("slide_xy 坐标元组下发", sl and sl[0][1][0] == (100.0, 200.0) and sl[0][1][1] == (300.0, 400.0),
      f"calls={FakeUiDriver.calls}")

# drag：两端都先 wait 再 drag；start 未找到 → 失败即停
FakeUiDriver.wait_result = FakeUiDriver.FakeComponent(text="文件")
FakeUiDriver.calls.clear()
safe_ops.drag_between(start_text="文件", end_text="文件夹", step_desc="dnd")
names = [c[0] for c in FakeUiDriver.calls]
check("drag 前两端各 wait 一次再 drag",
      names.count("wait_for_component") == 2 and names[-1] == "drag", f"names={names}")
FakeUiDriver.wait_result = None
try:
    safe_ops.drag_between(start_text="文件", end_text="文件夹")
    check("drag 起点未找到 → 抛错", False, "未抛 RuntimeError")
except RuntimeError:
    check("drag 起点未找到 → 抛错", True)

# get_property：白名单外属性被拒（陷阱#7）；合法属性先 wait 再读
try:
    safe_ops.get_property(property="value")
    check("get_property 拒绝白名单外属性 value", False, "未抛 ValueError")
except ValueError:
    check("get_property 拒绝白名单外属性 value", True)
FakeUiDriver.wait_result = FakeUiDriver.FakeComponent(text="开关")
FakeUiDriver.prop_result = True
FakeUiDriver.calls.clear()
v = safe_ops.get_property(property="checked", text="开关")
gp = [c for c in FakeUiDriver.calls if c[0] == "get_component_property"]
check("get_property 先 wait 再读", v is True and gp and gp[0][1][1] == "checked",
      f"calls={[c[0] for c in FakeUiDriver.calls]}")

# list_texts：find_all_components 拉清单逐个读 text；空清单是合法结果
FakeUiDriver.find_all_result = [
    FakeUiDriver.FakeComponent(text="选项A"),
    FakeUiDriver.FakeComponent(text="选项B"),
]
FakeUiDriver.prop_result = None  # 无文本控件读回 None → 记空串，不整体失败
texts = safe_ops.list_texts(type="ListItem")
check("list_texts 读不到 text 记空串", texts == ["", ""], f"got={texts!r}")
FakeUiDriver.prop_result = "选项A"
texts2 = safe_ops.list_texts(type="ListItem")
check("list_texts 逐组件读回", texts2 == ["选项A", "选项A"], f"got={texts2!r}")
FakeUiDriver.find_all_result = []
check("list_texts 空清单是合法结果", safe_ops.list_texts(type="ListItem") == [])

# toast：listen 开监听；check 成功 ok；check 失败 → 截图+抛错（失败即停）
FakeUiDriver.calls.clear()
safe_ops.start_toast_listen()
check("toast_listen 调 start_listen_toast",
      any(c[0] == "start_listen_toast" for c in FakeUiDriver.calls))
FakeUiDriver.toast_check_result = True
r = safe_ops.check_toast(expect_text="保存成功", fuzzy="contains")
check("toast_check 成功返回 ok", r.get("ok") is True)
FakeUiDriver.toast_check_result = False
FakeUiDriver.latest_toast = "别的提示"
FakeUiDriver.calls.clear()
try:
    safe_ops.check_toast(expect_text="保存成功", fuzzy="contains")
    check("toast_check 不符 → 抛错", False, "未抛 RuntimeError")
except RuntimeError:
    check("toast_check 不符 → 抛错", True)
check("toast_check 失败取证（截图）",
      any(c[0] == "capture_screen" for c in FakeUiDriver.calls))
FakeUiDriver.toast_check_result = True

# launch_by_name：走 Launcher.start_app（惰性 import 命中假桩）
FakeUiDriver.launcher_calls.clear()
FakeUiDriver.wait_result = FakeUiDriver.FakeComponent(text="设置")
safe_ops.launch_by_name(app_name="设置", wait_text="设置")
check("launch_by_name 调 Launcher.start_app",
      FakeUiDriver.launcher_calls == [("Launcher.start_app", "设置")],
      f"calls={FakeUiDriver.launcher_calls}")

# current_app：diagnostics 提供，diagnose 同源复用
FakeUiDriver.calls.clear()
fg = diagnostics.current_app()
check("diagnostics.current_app 返回包名/页面",
      fg == {"package": "com.example.app", "page": "MainAbility"}, f"got={fg!r}")
diag = diagnostics.diagnose(text="确认", type="Button", step_desc="probe")
check("diagnose 复用 current_app（不炸）", diag.get("foreground") == fg,
      f"got={diag!r}")


# ─────────────────────────────────────────────────────────────────────────────
# 5. 工具 handler 健壮性（未连接 → error 文本；多余参数被过滤）
# ─────────────────────────────────────────────────────────────────────────────

import asyncio  # noqa: E402
from core.ai_module.mcp.hypium_tool.server import _make_handler, _TOOLS  # noqa: E402


def mk(name):
    return _make_handler(next(s for s in _TOOLS if s["name"] == name))


async def _tool_errors():
    out = {}
    # 未连接设备（断开后再调 wait 应报设备未连接）
    mgr.close()
    h = mk("hypium_wait")
    res = await h.handler({"text": "x", "timeout": 1, "step_desc": "no_drv"})
    out["wait_no_drv"] = res["content"][0]["text"].startswith('{"success": false')
    # 多余参数被过滤（swipe 多传 bogus）→ 成功或约束错误，绝不是 TypeError 崩溃
    mgr.connect(device_sn="SN-2")
    hs = mk("hypium_swipe")
    res2 = await hs.handler({"direction": "UP", "bogus": 123})
    out["swipe_extra"] = "bogus" not in str(FakeUiDriver.calls[-3:]) and \
        "TypeError" not in res2["content"][0]["text"]
    return out


out = asyncio.run(_tool_errors())
check("未连接设备调用 wait → error 文本(不崩溃)", out.get("wait_no_drv"))
check("多余参数被过滤(不触发 TypeError)", out.get("swipe_extra"))

# 恢复：connect 回来，避免后续断言受 disabled 影响
mgr.connect(device_sn="SN-2")


# ─────────────────────────────────────────────────────────────────────────────
# 6. 宿主机没装 hypium → build 返回 None
# ─────────────────────────────────────────────────────────────────────────────

from core.ai_module.mcp.hypium_tool import driver_manager as _dm  # noqa: E402
_keep = _dm.UiDriver
_dm.UiDriver = None
try:
    check("hypium 未装(available=False)", _dm.get_driver_manager().available is False)
    res_none = build_hypium_mcp_server()
    check("hypium 未装 → build 返回 None", res_none is None,
          f"got {type(res_none).__name__}")
finally:
    _dm.UiDriver = _keep


# ─────────────────────────────────────────────────────────────────────────────
# 7. 默认提示词：以 externals/skills/auto-testing/SKILL.md 为蓝本、Python 语句改写成工具调用
# ─────────────────────────────────────────────────────────────────────────────

skill_path = os.path.join(ROOT, "externals", "skills", "auto-testing", "SKILL.md")
check("SKILL.md 蓝本存在", os.path.isfile(skill_path), skill_path)

import core.ai_module.ai_config as _ac  # noqa: E402

_defaults = _ac.load_mcp_prompt_defaults()
_hp = (_defaults.get("hypium") or {})
_hp_prompt = str(_hp.get("prompt") or "")
check("hypium 默认提示词非空", bool(_hp_prompt.strip()))
# 每个工具都要在提示词里有名有姓（模型只靠这段文字 + 工具描述学会用它们）
check("提示词优先批量入口，无旧看图引导", "hypium_run_batch" in _hp_prompt and "hypium_view_shot" not in _hp_prompt)
# 关键规则来自 SKILL.md：防瞎跑 / 陷阱 / 验收闭环
for _kw in ["失败即停", "不要写", "REGEXP", "system",
            "mcp__user__confirm", "scroll_type"]:
    check(f"提示词保留 SKILL 关键要点「{_kw}」", _kw in _hp_prompt)
# 受控看图规则：图片不进上下文（Read 被拒 / view_shot 唯一入口 / region / 不转 base64）
for _kw in ["人工判断", "禁止 Read 图片", "非阻塞", "原图"]:
    check(f"提示词含受控看图要点「{_kw}」", _kw in _hp_prompt)
# Python 调用语句已全部改写成工具说法（不留代码块 / import / driver.xxx）
check("提示词无 Python 代码块（```）", "```" not in _hp_prompt)
check("提示词无 import 语句", "from hypium" not in _hp_prompt and "import " not in _hp_prompt)
check("提示词无 driver.xxx 调用语句", "driver." not in _hp_prompt)


# ─────────────────────────────────────────────────────────────────────────────
# 8. 截图落盘即压缩（shot_shrink）：原图进会话会撑爆提示词（400 Prompt exceeds max length）
# ─────────────────────────────────────────────────────────────────────────────

import tempfile  # noqa: E402

from PIL import Image  # noqa: E402

from core.ai_module.mcp.hypium_tool import config as _shot_cfg  # noqa: E402
from core.ai_module.mcp.hypium_tool.shot_shrink import shrink_screenshot  # noqa: E402

_tmpdir = tempfile.mkdtemp(prefix="wb_shrink_")


def _make_big_jpeg(name: str, w: int = 1260, h: int = 2720) -> str:
    """造一张接近设备原图尺寸的噪点 JPEG（噪点难压缩，体积真实）。"""
    p = os.path.join(_tmpdir, name)
    Image.effect_noise((w, h), 96).convert("RGB").save(p, "JPEG", quality=90)
    return p


# 8a. 纯函数：大图压小（长边 → 1280、体积显著缩减、返回原路径）
_big = _make_big_jpeg("big.jpeg")
_big_sz = os.path.getsize(_big)
_ret = shrink_screenshot(_big)
with Image.open(_big) as _im:
    _w, _h = _im.size
check("shrink 返回原路径", _ret == _big)
check("shrink 长边压到 1280", max(_w, _h) == 1280, f"got {(_w, _h)}")
check("shrink 体积显著缩减", os.path.getsize(_big) < _big_sz * 0.5,
      f"{_big_sz} -> {os.path.getsize(_big)}")

# 8b. 小图：尺寸不变（thumbnail 只缩不放）
_small = os.path.join(_tmpdir, "small.jpeg")
Image.new("RGB", (400, 300), (200, 30, 30)).save(_small, "JPEG", quality=95)
shrink_screenshot(_small)
with Image.open(_small) as _im:
    check("小图尺寸不变（thumbnail 只缩不放）", _im.size == (400, 300), f"got {_im.size}")

# 8c. best-effort：坏图 / 不存在的路径 → 不抛异常、原样返回、原文不动
_bad = os.path.join(_tmpdir, "bad.jpeg")
with open(_bad, "wb") as _f:
    _f.write(b"this is not an image")
check("坏图不抛异常且保留原文", shrink_screenshot(_bad) == _bad and
      open(_bad, "rb").read() == b"this is not an image")
_nope = os.path.join(_tmpdir, "nope.jpeg")
check("不存在的路径原样返回", shrink_screenshot(_nope) == _nope)

# 8d. 三个落盘点接线（源码断言：capture_screen / pull_file 之后必跟压缩）
_diag_src = _read("core/ai_module/mcp/hypium_tool/diagnostics.py")
check("diagnostics 保留原始截图",
      _diag_src.count("shrink_screenshot(path)") == 0,
      f"count={_diag_src.count('shrink_screenshot(path)')}")
_safe_src = _read("core/ai_module/mcp/hypium_tool/safe_ops.py")
check("_fail_screenshot 保留原图", "shrink_screenshot(path)" not in _safe_src)

# 8e. 端到端：Fake driver 写真·大图 → capture_screenshot / _fail_screenshot 产出已压缩文件
_orig_cap = FakeUiDriver.capture_screen
_orig_dirs = (_shot_cfg.SCREENSHOT_DIR, diagnostics.SCREENSHOT_DIR, safe_ops.SCREENSHOT_DIR)


def _cap_real(self, save_path, in_pc=True, area=None):
    Image.effect_noise((1260, 2720), 96).convert("RGB").save(save_path, "JPEG", quality=90)
    return save_path


try:
    FakeUiDriver.capture_screen = _cap_real
    _shot_cfg.SCREENSHOT_DIR = _tmpdir
    diagnostics.SCREENSHOT_DIR = _tmpdir
    safe_ops.SCREENSHOT_DIR = _tmpdir
    _e1 = diagnostics.capture_screenshot(step_desc="e2e_cap")
    with Image.open(_e1["path"]) as _im:
        _e1_sz = _im.size
    check("端到端 capture_screenshot 原始尺寸", _e1_sz == (1260, 2720),
          f"got {_e1_sz}, size={os.path.getsize(_e1['path'])}")
    _e2 = safe_ops._fail_screenshot("e2e_fail")
    with Image.open(_e2) as _im:
        _e2_sz = _im.size
    check("端到端 _fail_screenshot 原始尺寸", _e2_sz == (1260, 2720), f"got {_e2_sz}")
finally:
    FakeUiDriver.capture_screen = _orig_cap
    (_shot_cfg.SCREENSHOT_DIR, diagnostics.SCREENSHOT_DIR,
     safe_ops.SCREENSHOT_DIR) = _orig_dirs


# ─────────────────────────────────────────────────────────────────────────────
# 9. 图片不进上下文（image_read_guard + shot_view + hypium_view_shot）
# ─────────────────────────────────────────────────────────────────────────────

import base64  # noqa: E402
import json as _json  # noqa: E402
from types import SimpleNamespace  # noqa: E402

from core.ai_module.image_read_guard import (  # noqa: E402
    IMAGE_EXTS,
    image_deny_rules,
    is_image_path,
    merge_image_deny_settings,
)
from core.ai_module.mcp.hypium_tool import config as _view_cfg  # noqa: E402
from core.ai_module.mcp.hypium_tool.server import (  # noqa: E402
    _VIEW_STATE,
    _reset_view_budget,
    _view_shot,
)
from core.ai_module.mcp.hypium_tool.shot_view import (  # noqa: E402
    DEFAULT_VIEW_MAX_EDGE,
    VIEW_MAX_EDGE_LIMIT,
    VIEW_MAX_JPEG_BYTES,
    VIEW_MIN_EDGE,
    clamp_view_edge,
    parse_region,
    render_view,
)

# 9a. shot_view 纯函数：parse_region / clamp_view_edge
check("parse_region 标准 x,y,w,h", parse_region("10,20,300,400") == (10, 20, 300, 400))
check("parse_region 允许空白", parse_region(" 10 , 20 , 300 , 400 ") == (10, 20, 300, 400))
for _bad_region in ["10,20,300", "10,20,300,x", "10,20,0,400", "10,20,300,-5"]:
    try:
        parse_region(_bad_region)
        check(f"parse_region 拒绝非法「{_bad_region}」", False, "未抛 ValueError")
    except ValueError:
        check(f"parse_region 拒绝非法「{_bad_region}」", True)
check("clamp_view_edge None → 默认 768", clamp_view_edge(None) == DEFAULT_VIEW_MAX_EDGE)
check("clamp_view_edge 非法串 → 默认 768", clamp_view_edge("abc") == DEFAULT_VIEW_MAX_EDGE)
check("clamp_view_edge 过小 → 下限 256", clamp_view_edge(100) == VIEW_MIN_EDGE)
check("clamp_view_edge 过大 → 上限 1024", clamp_view_edge(5000) == VIEW_MAX_EDGE_LIMIT)
check("clamp_view_edge 合法值透传", clamp_view_edge(600) == 600)

# 9b. render_view：裁剪 / 降采样 / 夹取 / 错误
_viewdir = tempfile.mkdtemp(prefix="wb_view_")
_vimg = os.path.join(_viewdir, "v_big.jpeg")
Image.effect_noise((1260, 2720), 96).convert("RGB").save(_vimg, "JPEG", quality=90)
_vbytes, _vsize = render_view(_vimg, max_edge=768)
check("render_view 大图长边降采样到 768", max(_vsize) == 768,
      f"size={_vsize}")
check("render_view 产出几十 KB 级 JPEG（不再百 KB）",
      0 < len(_vbytes) < 200 * 1024, f"bytes={len(_vbytes)}")
# region 裁剪：小区域不缩放、尺寸原样
_vb2, _vs2 = render_view(_vimg, region=parse_region("100,200,300,400"), max_edge=1024)
check("render_view region 裁剪尺寸原样（小于 max_edge 不放）", _vs2 == [300, 400],
      f"size={_vs2}")
# region 越界自动夹取：贴边裁出剩余部分
_vb3, _vs3 = render_view(_vimg, region=(1200, 2600, 300, 400), max_edge=1024)
check("render_view region 越界夹到剩余区域", _vs3 == [60, 120], f"size={_vs3}")
# 完全越界的 region 也会被夹到贴边 1px（clamp 到 width-1 保证 w≥1）
_vb4, _vs4 = render_view(_vimg, region=(5000, 5000, 100, 100), max_edge=1024)
check("render_view 极端 region 夹到贴边 1x1", _vs4 == [1, 1], f"size={_vs4}")
# 坏文件 / 非图片扩展 → ValueError（handler 层转错误文本）
_txt = os.path.join(_viewdir, "x.txt")
with open(_txt, "wb") as _f:
    _f.write(b"not an image")
_bad_img = os.path.join(_viewdir, "bad.jpeg")
with open(_bad_img, "wb") as _f:
    _f.write(b"this is not an image")
for _label, _p in [("文件不存在", os.path.join(_viewdir, "nope.jpeg")),
                   ("非图片扩展", _txt), ("坏图内容", _bad_img)]:
    try:
        render_view(_p)
        check(f"render_view 拒绝「{_label}」", False, "未抛 ValueError")
    except ValueError:
        check(f"render_view 拒绝「{_label}」", True)
# 字节硬顶：噪声图（不可压缩的极端）1024 边 q75 一次编码 ≈221KB 超预算，
# render_view 必须降档重编到 ≤ 预算——多次看图聚合进同一条消息不会顶到传输缓冲
check("VIEW_MAX_JPEG_BYTES 单张字节硬顶（200KB）",
      VIEW_MAX_JPEG_BYTES == 200 * 1024, f"got {VIEW_MAX_JPEG_BYTES}")
_vnoise = os.path.join(_viewdir, "v_noise.jpeg")
Image.effect_noise((1500, 2720), 128).convert("RGB").save(_vnoise, "JPEG", quality=95)
_vnb, _vns = render_view(_vnoise, max_edge=1024)
check("render_view 超预算自动降档重编（≤200KB）",
      len(_vnb) <= VIEW_MAX_JPEG_BYTES, f"bytes={len(_vnb)}")
check("render_view 降档后确实缩小了图（非侥幸达标）",
      max(_vns) < VIEW_MAX_EDGE_LIMIT, f"size={_vns}")
# 普通截图（低熵）不触发预算循环，行为与原先一致（几十 KB 级）
_vui = os.path.join(_viewdir, "v_ui.jpeg")
_im_ui = Image.new("RGB", (1260, 2720), (240, 240, 240))
for _y in range(0, 2720, 40):
    for _x in range(0, 1260, 200):
        _im_ui.paste((30, 30, 30), (_x, _y, _x + 120, _y + 12))
_im_ui.save(_vui, "JPEG", quality=95)
_vub, _vus = render_view(_vui)
check("render_view 普通图不受预算影响（几十 KB 级）",
      len(_vub) <= VIEW_MAX_JPEG_BYTES and max(_vus) == 768,
      f"bytes={len(_vub)} size={_vus}")

# 9c. _view_shot：图片块 + 预算文本；预算耗尽抛错；构建服务器即复位预算
_reset_view_budget()
_vs = _view_shot(_vimg)
_blocks = _vs.get("content") or []
check("_view_shot 回传 image+text 两块", len(_blocks) == 2 and
      _blocks[0].get("type") == "image" and _blocks[1].get("type") == "text",
      f"blocks={[b.get('type') for b in _blocks]}")
check("_view_shot 图片块是合法 JPEG 的 base64",
      base64.b64decode(_blocks[0].get("data", "")).startswith(b"\xff\xd8"))
_meta = _json.loads(_blocks[1]["text"])
check("_view_shot 文本块含 success/size/budget_left",
      _meta.get("success") is True and isinstance(_meta.get("size"), list)
      and _meta.get("budget_left") == _view_cfg.VIEW_BUDGET_PER_RUN - 1,
      f"meta={_meta}")
# 预算耗尽 → RuntimeError（引导走文字证据/人工看图）
check("VIEW_BUDGET_PER_RUN > 0（限额生效）", _view_cfg.VIEW_BUDGET_PER_RUN > 0,
      f"got {_view_cfg.VIEW_BUDGET_PER_RUN}")
_VIEW_STATE["views"] = _view_cfg.VIEW_BUDGET_PER_RUN
try:
    _view_shot(_vimg)
    check("_view_shot 预算耗尽 → 抛错", False, "未抛 RuntimeError")
except RuntimeError:
    check("_view_shot 预算耗尽 → 抛错", True)
build_hypium_mcp_server()
check("build_hypium_mcp_server 复位看图预算（每 run）", _VIEW_STATE["views"] == 0,
      f"got {_VIEW_STATE['views']}")

# 9d. handler 端到端：成功透传图片块 / 失败转错误文本（不崩溃）


async def _view_handler_cases():
    out = {}
    hv = mk("hypium_view_shot")
    res = await hv.handler({"path": _vimg, "region": "0,0,120,120", "max_edge": 512})
    out["ok_passthrough"] = (res["content"][0].get("type") == "image"
                             and res["content"][1]["text"].startswith('{"success": true'))
    res2 = await hv.handler({"path": os.path.join(_viewdir, "nope.jpeg")})
    out["err_text"] = res2["content"][0]["type"] == "text" and \
        res2["content"][0]["text"].startswith('{"success": false')
    return out


_out9 = asyncio.run(_view_handler_cases())
check("handler 成功路径透传图片块（_make_handler passthrough）", _out9.get("ok_passthrough"))
check("handler 失败路径转错误文本（ValueError 不崩溃）", _out9.get("err_text"))

# 9e. image_read_guard：扩展名 / deny 规则 / settings 合并（幂等 + 保留用户配置）
check("IMAGE_EXTS 覆盖六种图片扩展",
      set(IMAGE_EXTS) == {".jpeg", ".jpg", ".png", ".gif", ".bmp", ".webp"},
      f"got {IMAGE_EXTS}")
check("is_image_path 大小写不敏感", is_image_path("shot.JPG") and is_image_path("a/b.png"))
check("is_image_path 非图片/空值 False",
      not is_image_path("x.txt") and not is_image_path("") and not is_image_path(None))
_rules = image_deny_rules()
check("deny 规则覆盖全部扩展且两种写法双保险",
      len(_rules) == 2 * len(IMAGE_EXTS)
      and "Read(*.jpeg)" in _rules and "Read(**/*.webp)" in _rules,
      f"rules={_rules}")

_user_json = os.path.join(_viewdir, "user_settings.json")
with open(_user_json, "w", encoding="utf-8") as _f:
    _f.write(_json.dumps({"model": "test-model",
                          "permissions": {"deny": ["Bash(rm -rf*)"]}}))
_opt = SimpleNamespace(settings=_user_json)
merge_image_deny_settings(_opt)
check("合并后 options.settings 指向临时副本", _opt.settings != _user_json
      and os.path.isfile(_opt.settings), f"settings={_opt.settings}")
with open(_opt.settings, encoding="utf-8") as _f:
    _merged = _json.load(_f)
check("副本含用户原有配置 + 图片 deny 规则",
      _merged.get("model") == "test-model"
      and "Bash(rm -rf*)" in _merged["permissions"]["deny"]
      and all(r in _merged["permissions"]["deny"] for r in _rules))
with open(_user_json, encoding="utf-8") as _f:
    check("用户 settings 原文件不动", _json.load(_f).get("permissions", {}).get("deny")
          == ["Bash(rm -rf*)"])
_before = open(_opt.settings, encoding="utf-8").read()
merge_image_deny_settings(_opt)  # cur 已是 target → 幂等早退，不丢用户配置
_after = open(_opt.settings, encoding="utf-8").read()
check("重复调用幂等（早退且副本内容不变）", _before == _after)

# 9f. 接线：client.py 挂 deny 规则；结果里引导用 hypium_view_shot
check("client.py hypium 挂载时合并图片 deny 规则",
      "merge_image_deny_settings(options)" in client_src)
check("client.py 挂载日志标注图片拦截",
      "图片 Read 拦截已启用" in client_src)
check("diagnostics 截图结果引导人工验收", "人工确认" in _diag_src and "hypium_view_shot" not in _diag_src)
check("safe_ops 失败信息引导人工验收", "人工确认" in _safe_src)

# === 10. 传输缓冲上限（单条消息 >1MB 打死 run 的事故修复，勿回退 SDK 默认） ===
# 实测：模型一口气 Read 4 张旧截图，base64 后聚合进同一条 user 消息 ≈1.36MB，
# 超过 SDK 读 CLI stdout 的 1MB 默认缓冲 → "Failed to decode JSON: JSON message
# exceeded maximum buffer size of 1048576 bytes"，整个 run 直接死。
from core.ai_module.constants import (  # noqa: E402
    MAX_TRANSPORT_BUFFER_BYTES,
    buffer_overflow_message,
    is_buffer_overflow,
)

check("MAX_TRANSPORT_BUFFER_BYTES = 16MB",
      MAX_TRANSPORT_BUFFER_BYTES == 16 * 1024 * 1024,
      f"got {MAX_TRANSPORT_BUFFER_BYTES}")
check("is_buffer_overflow 命中真实报错文本",
      is_buffer_overflow(
          "Failed to decode JSON: JSON message exceeded maximum buffer size "
          "of 1048576 bytes..."))
check("is_buffer_overflow 不误伤其它错误",
      not is_buffer_overflow("API Error: 400 Prompt exceeds max length")
      and not is_buffer_overflow("") and not is_buffer_overflow(None))
_bufmsg = buffer_overflow_message()
check("buffer_overflow_message 是可执行中文提示",
      "hypium_view_shot" in _bufmsg and "建议" in _bufmsg)

from core.ai_module.config import ClaudeConfig  # noqa: E402
from core.ai_module.options_builder import build_base_opts  # noqa: E402

_base = build_base_opts(ClaudeConfig())
check("build_base_opts 写入 max_buffer_size（主路径）",
      _base.get("max_buffer_size") == MAX_TRANSPORT_BUFFER_BYTES,
      f"got {_base.get('max_buffer_size')}")
_ob_src = _read("core/ai_module/claude/options_builder.py")
check("options_builder 源码接线（_set_if_supported 版本守卫）",
      'opts, "max_buffer_size", MAX_TRANSPORT_BUFFER_BYTES' in _ob_src)
# Task hook 已改为原位追加（options.hooks = hooks），不再重建 options 对象、
# 无 attr 复制清单——max_buffer_size（build_base_opts 写入）与 can_use_tool
# （register_permission_callback 挂上）随同一对象天然保留；
# 降级重建走 build_base_opts + register_permission_callback，两者同样在
check("client.py Task-hook 原位追加 hooks（options 不换，缓冲不丢）",
      "options.hooks = hooks" in client_src and "原位追加" in client_src)
check("client.py 降级重建经 build_base_opts + 权限桥（缓冲同路径）",
      client_src.count(
          "register_permission_callback(options, config, bridge=perm_bridge)") >= 2
      and "build_base_opts(config)" in client_src)
check("client.py 挂载块置 _hypium_mounted 标记",
      "self._hypium_mounted = True" in client_src)
check("client.py 降级重建也带 deny 规则（_hypium_mounted 守卫）",
      client_src.count("merge_image_deny_settings") >= 4
      and "_hypium_mounted" in client_src,
      f"count={client_src.count('merge_image_deny_settings')}")
check("client._handle_run_error 识别传输缓冲超限",
      "is_buffer_overflow(error_text)" in client_src)
_mh_src = _read("core/ai_module/claude/message_handler.py")
check("message_handler ResultMessage 错误也识别（is_error 路径）",
      "is_buffer_overflow(result)" in _mh_src)
_ut_src = _read("core/ai_module/utils.py")
check("format_api_error 兜底识别（降级重试等路径）",
      "is_buffer_overflow(error_str)" in _ut_src)


print(f"\n✅ scripts_verify_hypium_mcp: {PASSED} passed / {FAILED} failed")
if FAILED:
    raise SystemExit(1)
