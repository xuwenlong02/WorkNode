"""项目目录结构摘要（系统提示词注入）—— 只列目录与源码文件名，不读内容、不解析。

纯逻辑、零 Qt / WebEngine / AI 调用。产出紧凑的文本目录树，可作**系统提示词固定段**，
让 AI 知道「项目有哪些目录 / 文件在哪」，而不必先 `ls`/`find` 扫项目
（系统提示词里本就禁止漫游扫描源码目录）。

**为什么只到目录结构**：把「代码逻辑」（AST/CST、符号调用/继承边）喂给模型仍在研究中
（`code_context.build_code_context`，暂不注入）。本模块只做路径枚举——**不读源码内容、
不建语法树**，因此既快（os.walk + git 一次）又不含任何实验性的分析结论。

范围规则与「代码图谱」完全一致（复用 `graph._iter_source_files`）：
`_SKIP_DIRS` + 项目自己 `.gitignore` 掉的文件（vendored / 构建产物目录）都不列。
"""
from __future__ import annotations

import os

from .graph import _iter_source_files
from core.ai_module.constants import clip_to_tokens

# 目录树默认 token 预算：结构是「导航用」的辅助信息，不该挤占核心任务内容。
DEFAULT_MAX_TOKENS = 3_000
# 行数硬上限（先按行截断，再按 token 截尾）：极深/极宽的项目不至于刷屏
_MAX_LINES = 1_200


def _to_rel_paths(project_dir: str) -> list[str]:
    """项目内源码文件的相对 posix 路径列表（排除 git 忽略的目录，规则同代码图谱）。"""
    rels: list[str] = []
    for abs_path in _iter_source_files(project_dir):
        rel = os.path.relpath(abs_path, project_dir).replace("\\", "/")
        if not rel.startswith(".."):
            rels.append(rel)
    return rels


def _build_tree(rels: list[str]) -> dict:
    """相对路径列表 → 嵌套 dict：目录是 ``{名字: 子树}``，文件是叶子 ``{}``。"""
    root: dict = {}
    for rel in rels:
        node = root
        for seg in rel.split("/"):
            node = node.setdefault(seg, {})
    return root


def _render(node: dict, depth: int, out: list[str]) -> None:
    """嵌套 dict → 缩进文本行（目录名带 ``/``；同层目录在前、各自按名排序 → 确定性）。"""
    indent = "  " * depth
    for name in sorted(node, key=lambda n: (not node[n], n)):
        children = node[name]
        if children:
            out.append(f"{indent}{name}/")
            _render(children, depth + 1, out)
        else:
            out.append(f"{indent}{name}")


def build_dir_tree(project_dir: str, *, max_tokens: int = DEFAULT_MAX_TOKENS) -> str:
    """项目目录结构文本（确定性；无源码 / 非目录 → 空串）。

    ``max_tokens`` 超限时先按行截断（保留顶部主干目录）再 ``clip_to_tokens`` 截尾。
    """
    if not project_dir or not os.path.isdir(project_dir):
        return ""
    try:
        rels = _to_rel_paths(project_dir)
    except Exception:  # noqa: BLE001  扫描失败（权限/坏盘）→ 不注入，不伤提示词
        return ""
    if not rels:
        return ""

    lines: list[str] = []
    _render(_build_tree(rels), 0, lines)
    if len(lines) > _MAX_LINES:
        lines = lines[:_MAX_LINES] + [f"…（目录过多，仅列前 {_MAX_LINES} 行）"]
    return clip_to_tokens("\n".join(lines), max_tokens)
