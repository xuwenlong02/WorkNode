"""tree-sitter grammar 按需下载/缓存 —— 动态拉取缺失语法，不打包进 wheel。

背景：``tree_sitter_language_pack`` v1.16.2 是**运行时从 GitHub 下载** grammar
（国内/离线必超时，CLAUDE.md 已注明 ``get_parser`` 会卡死），且其下载 URL 硬编码在
Rust ``_native.pyd``，Python 侧没有换源/env 参数。而各语言的官方 ``tree-sitter-<lang>``
wheel 在 **aliyun PyPI 镜像**上有预编译 abi3 包（Windows、cp38-cp39-abi3 通用、
Python 3.14 可用、单个 ~100-300KB），根本不用碰 GitHub。

所以本模块：检测到某语言缺 grammar 时，用 ``sys.executable -m pip install --target
<共享缓存> tree-sitter-<lang>`` 从 aliyun 镜像**按需**装一次（带超时 + 失败降级），
装到项目根 ``.worknode/tree_sitter_grammars/`` 共享目录（跨项目复用、不膨胀），
再把缓存目录插 ``sys.path`` 以便 ``import tree_sitter_<lang>``。装不上 → 返回 None，
由 graph 降级「无法解析」，命令永不因缺语法崩。
"""

from __future__ import annotations

import os
import subprocess
import sys
import threading

# PyPI 镜像源（可用环境变量覆盖；默认 aliyun，国内快、全量官方镜像、不碰 GitHub）
PYPI_INDEX = os.environ.get("TREE_SITTER_PYPI_INDEX") or "https://mirrors.aliyun.com/pypi/simple/"

# 动态安装超时秒数；超时按失败回退（降级「无法解析」），绝不让 get_parser 卡死
_INSTALL_TIMEOUT_SEC = 60

_HERE = os.path.dirname(os.path.abspath(__file__))
# core/context_mirror/grammar_cache.py(深度: 仓库根/core/context_mirror) → 上跳 2 级到仓库根
_REPO_ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))

_cache_dir: str | None = None
_def_lock = threading.Lock()  # 默认目录初始化串行
_install_lock = threading.Lock()  # 同一 grammar 的并发安装串行
_installed: set[str] = set()  # 本次进程已成功可用的模块名
_failed: set[str] = set()  # 本次进程已失败（不再反复重试）


def default_grammar_dir() -> str:
    """共享 grammar 缓存目录：项目根 ``.worknode/tree_sitter_grammars/``。"""
    global _cache_dir
    if _cache_dir is None:
        with _def_lock:
            if _cache_dir is None:
                _cache_dir = os.path.join(_REPO_ROOT, ".worknode", "tree_sitter_grammars")
    return _cache_dir


def set_grammar_dir(path: str) -> None:
    """覆盖缓存目录（测试 / 自定义用）。"""
    global _cache_dir
    _cache_dir = os.path.abspath(path)


def _pkg_module(lang: str) -> str:
    """语言名 → import 模块名：'dart'→'dart'、'c-sharp'→'c_sharp'。"""
    return f"tree_sitter_{lang.replace('-', '_')}"


def _is_importable(module: str) -> bool:
    """模块在缓存目录可 import（缓存目录已在 sys.path 时）。"""
    try:
        __import__(module)
        return True
    except Exception:  # noqa: BLE001
        return False


def _ensure_path() -> str:
    """确保缓存目录存在且已插 sys.path，返回路径。"""
    d = default_grammar_dir()
    os.makedirs(d, exist_ok=True)
    if d not in sys.path:
        sys.path.insert(0, d)
    return d


def ensure_grammar(lang: str) -> str | None:
    """确保某语言 grammar 可用（按需从 PyPI 镜像动态安装一次）。

    Returns:
        模块名（如 ``tree_sitter_dart``）—— 已装或刚装成功；失败返回 ``None``
        （调用方降级「无法解析」，命令不崩）。
    """
    module = _pkg_module(lang)
    if module in _installed:
        return module
    if module in _failed:
        return None
    with _install_lock:  # 同语言并发安装串行
        if module in _installed:
            return module
        if module in _failed:
            return None
        _ensure_path()
        if _is_importable(module):  # 缓存已存活 → 直接用，不重复 pip
            _installed.add(module)
            return module
        # 从 aliyun 镜像按需装一次（--no-deps，只拉该 grammar；不进托管环境）
        pkg = f"tree-sitter-{lang}"
        try:
            r = subprocess.run(
                [sys.executable, "-m", "pip", "install",
                 "--target", default_grammar_dir(), "--no-deps", "--quiet",
                 "--index-url", PYPI_INDEX, pkg],
                capture_output=True, text=True, timeout=_INSTALL_TIMEOUT_SEC,
            )
        except Exception:  # noqa: BLE001 - 超时/进程异常 → 降级
            _failed.add(module)
            return None
        if r.returncode != 0:  # 网络失败/无 wheel/平台不匹配 → 降级
            _failed.add(module)
            return None
        if _is_importable(module):  # 装完再 import（缓存目录已在 sys.path）
            _installed.add(module)
            return module
        _failed.add(module)
        return None
