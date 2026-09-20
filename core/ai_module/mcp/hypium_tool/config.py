"""hypium-tool 配置：截图目录、默认超时、hdc 路径、开关。

纯常量，不依赖 hypium；其余模块只在真正构建服务器时才 import hypium
（本配置模块在不装 hypium 的环境里也安全）。
"""

import os

# 截图输出目录（默认 <项目根>/.worknode/hypium_shots/<project_hash>/）
# 由 build_hypium_mcp_server 初始化时计算；这里给出默认回退。
_HERE = os.path.dirname(os.path.abspath(__file__))
_HYPIUM_MCP_DIR = os.path.dirname(_HERE)


def default_shot_dir() -> str:
    """默认截图目录：项目根下的 .worknode/hypium_shots/。"""
    # core/ai_module/mcp/hypium_tool/config.py → 上跳 4 级到仓库根
    repo_root = os.path.abspath(os.path.join(_HERE, "..", "..", "..", ".."))
    return os.path.join(repo_root, ".worknode", "hypium_shots")


# 顶层参数：分别用 os.environ 可被 mcp.json / 宿主机覆盖
SCREENSHOT_DIR = os.environ.get("HYPIUM_SCREENSHOT_DIR") or default_shot_dir()

# 默认等待内置安全等待的 timeout（秒）
DEFAULT_WAIT_TIMEOUT = 10
# 启动 App 后等主页控件的默认 timeout（秒）
DEFAULT_START_TIMEOUT = 40
# 输入后回读验证的 idle 等待
INPUT_IDLE_SEC = 0.5

# 一张任务最长允许的连续执行上限（秒）；超时按失败回传，避免 agent 永久挂起
TOOL_TIMEOUT_SEC = 180

# 分析/截图保存在设备侧临时路径的 basename（随步骤名变动）
DEVICE_TMP_PREFIX = "/data/local/tmp"

# 截图落盘后的压缩目标：设备原图 1260×2720（170~360KB）会被模型 Read 进会话，
# 长测试会话里多张截图 + resume 历史会触发网关 400 Prompt exceeds max length。
# 长边压到 1280（Claude 视觉上限 1568 以内，文字仍可读）+ q70 ≈ 51KB（约 3.4×）。
SHOT_MAX_EDGE = 1280
SHOT_JPEG_QUALITY = 70

# 受控看图（hypium_view_shot）每 run 限额：看图是进上下文的唯一图片入口，
# 限额防长测试会话把提示词撑爆；0 = 不限
VIEW_BUDGET_PER_RUN = 10


def ensure_shot_dir() -> str:
    """确保截图目录存在，返回路径。"""
    os.makedirs(SCREENSHOT_DIR, exist_ok=True)
    return SCREENSHOT_DIR


def default_report_dir() -> str:
    """hypium 报告目录（driver 连接日志）：默认 .worknode/hypium_reports/。"""
    repo_root = os.path.abspath(os.path.join(_HERE, "..", "..", "..", ".."))
    return os.path.join(repo_root, ".worknode", "hypium_reports")


# 连接超时 / 设备查找兜底
CONNECT_TIMEOUT_SEC = 60
