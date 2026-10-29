"""archify 技能与 Node 环境检测（只检测，绝不自动安装）。

archify（github.com/tt-a1i/archify）= agent skill（用户全局安装到
``~/.claude/skills/archify/``）+ Node CLI（``node <skill>/bin/archify.mjs
doctor|guide|validate|deliver``）。应用侧不做任何安装动作，只做就绪检测：

- 工作产出 AI 生成提示词按就绪态二选一（archify IR 出图 / Mermaid 降级）；
- AI 配置「技能」页展示三态提示（就绪 / 已装但 Node 缺或过旧 / 未装）。

⚠️ 首查含子进程（``node --version``），勿在 UI 线程盲调：调用方经
``run_cpu(archify_status, ...)`` 后台预热本模块缓存，生成路径只读
``cached_status()``——未预热返回 None，消费方按「未就绪」降级，绝不阻塞。
"""

import os
import re
import shutil
import subprocess

# archify 是用户级全局技能（npx skills add tt-a1i/archify -g → ~/.claude/skills/archify/）
ARCHIFY_DIR = os.path.join(os.path.expanduser("~"), ".claude", "skills", "archify")
ARCHIFY_SKILL_MD = os.path.join(ARCHIFY_DIR, "SKILL.md")
ARCHIFY_CLI = os.path.join(ARCHIFY_DIR, "bin", "archify.mjs")
ARCHIFY_MIN_NODE = 18  # archify 要求 Node ≥18（比 codegraph 的 ≥20 宽）
INSTALL_HINT = "npx skills add tt-a1i/archify -g"

# 模块级缓存：后台线程写、UI 线程读（dict 赋值原子，无锁安全）
_cache: dict | None = None


def _node_major() -> tuple[str | None, int]:
    """检测 node 可执行文件与其主版本号；缺失/失败返回 (None, 0)。"""
    node = shutil.which("node")
    if not node:
        return None, 0
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(
            [node, "--version"], stdin=subprocess.DEVNULL,
            capture_output=True, text=True, timeout=10, creationflags=flags,
        )
    except (OSError, subprocess.SubprocessError):
        return None, 0
    if proc.returncode != 0:
        return None, 0
    m = re.match(r"v?(\d+)", proc.stdout.strip())
    if not m:
        return None, 0
    return node, int(m.group(1))


def archify_status(force: bool = False) -> dict:
    """检测 archify 就绪态（带模块级缓存；force=True 重查）。

    返回 dict：installed / skill_md / cli / node_path / node_major / ok /
    message（三态中文提示，可直接上配置页）。
    """
    global _cache
    if _cache is not None and not force:
        return _cache
    installed = os.path.isfile(ARCHIFY_SKILL_MD)
    node_path, node_major = _node_major()
    node_ok = bool(node_path) and node_major >= ARCHIFY_MIN_NODE
    if not installed:
        message = f"未安装 archify（可选技能）。安装：{INSTALL_HINT}"
    elif not node_ok:
        got = f"Node {node_major}" if node_path else "未检测到 Node"
        message = f"已安装 archify，但需要 Node ≥{ARCHIFY_MIN_NODE}（当前：{got}）"
    else:
        message = f"archify 就绪（Node {node_major}）"
    status = {
        "installed": installed,
        "skill_md": ARCHIFY_SKILL_MD if installed else "",
        "cli": ARCHIFY_CLI if installed else "",
        "node_path": node_path or "",
        "node_major": node_major,
        "ok": installed and node_ok,
        "message": message,
    }
    _cache = status
    return status


def cached_status() -> dict | None:
    """窥视缓存（绝不触发检测）；未预热返回 None，消费方按未就绪降级。"""
    return _cache
