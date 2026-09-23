# -*- coding: utf-8 -*-
"""项目代码结构摘要（build_code_context）验证 —— 纯 Python，零 Qt / WebEngine。

覆盖 `core/context_mirror/code_context.py`：
  1. 输出非空且含「代码结构」「关键类」「关键函数/方法」「调用链示例」等段头（有相应符号时）。
  2. 总 token ≤ max_tokens（clip_to_tokens 截尾）。
  3. 确定性：两次调用输出一致（可缓存/可重算稳定）。
  4. 传入预建图（symbol_graph/import_graph）与不传结果一致（复用缓存图不重复建）。
  5. 空 / 非目录项目 → 返回空串（不炸系统提示词）。
"""
import os
import sys
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.context_mirror.code_context import build_code_context  # noqa: E402
from core.context_mirror.symbol_graph import build_symbol_graph  # noqa: E402
from core.context_mirror.graph import build_import_graph  # noqa: E402
from core.ai_module.constants import estimate_tokens  # noqa: E402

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


def main():
    proj = tempfile.mkdtemp(prefix="code_ctx_")
    try:
        os.makedirs(os.path.join(proj, "core"))
        os.makedirs(os.path.join(proj, "ui"))
        with open(os.path.join(proj, "core", "svc.py"), "w", encoding="utf-8") as f:
            f.write('''\
def helper(x):
    return x + 1

class Base:
    def greet(self):
        return "hi"

class Svc(Base):
    def run(self):
        return self.greet() + str(helper(1))

def main():
    return Svc().run()
''')
        with open(os.path.join(proj, "ui", "app.py"), "w", encoding="utf-8") as f:
            f.write('''\
from core.svc import main

def launch():
    return main()
''')

        # 1. 基本语义段
        txt = build_code_context(proj, max_tokens=6_000)
        check("输出非空", bool(txt), f"len={len(txt)}")
        for header in ("源码文件", "关键类", "关键函数/方法", "调用链示例"):
            check(f"含段头『{header}』",
                  header in txt, f"missing={header} in {txt[:120]!r}")
        check("含顶层模块概览（core/ui）", ("core" in txt and "ui" in txt))

        # 2. token 预算
        tok = estimate_tokens(txt)
        check(f"总 token ≤ 6000（实测 {tok}）", tok <= 6_000, f"tok={tok}")

        # 3. 确定性
        check("两次调用输出一致", build_code_context(proj, max_tokens=6_000) == txt)

        # 4. 传预建图 == 不传
        sg = build_symbol_graph(proj)
        ig = build_import_graph(proj)
        txt2 = build_code_context(proj, max_tokens=6_000, symbol_graph=sg, import_graph=ig)
        check("传预建图结果一致", txt2 == txt)

        # 5. 空/非目录
        check("空项目返回空串", build_code_context("", max_tokens=6_000) == "")
        check("非目录返回空串", build_code_context(os.path.join(proj, "nope"), max_tokens=6_000) == "")
        empty_dir = tempfile.mkdtemp(prefix="code_ctx_empty_")
        try:
            check("无源码项目返回空串",
                  build_code_context(empty_dir, max_tokens=6_000) == "")
        finally:
            shutil.rmtree(empty_dir, ignore_errors=True)
    finally:
        shutil.rmtree(proj, ignore_errors=True)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
