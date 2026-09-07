"""Markdown 围栏插件系统验证脚本（纯 Python，零 Qt/WebEngine 依赖）。

覆盖：
1. 注册表完整性：所有内置插件名 + 别名均已注册。
2. extract_plugin_fences：识别已注册围栏 → token；普通 ```python``` 原样保留。
3. restore_plugin_tokens：单次扫描还原，无 MDPLUGIN 残留，兼容 md_lib 包 <p>。
4. 各插件 render 产出含预期 class 的 HTML 片段。
5. render_markdown 端到端：混合插件围栏 + 普通 markdown，插件 HTML 嵌入、普通内容仍在。
6. 源码断言：markdown_preview._markdown_to_html 首步调 extract、末段调 restore；
   _add_execute_buttons/_CODE_BLOCK_RE/_OUT_LINE_RE 已删除。
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.md_plugins import (
    BUILTIN_PLUGINS,
    PluginContext,
    extract_plugin_fences,
    get,
    render_markdown,
    restore_plugin_tokens,
    registered_names,
)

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


def main() -> None:
    # 1. 注册表完整性
    names = set(registered_names())
    expected = {"wsl", "powershell", "ps", "pwsh", "gitbash", "git_bash", "bash",
                "tasklist", "lesson", "output", "output_show", "inout", "action"}
    check("注册表含全部插件规范名 + 别名", expected <= names,
          f"缺少 {expected - names}, 实际 {sorted(names)}")
    check("内置插件定义非空", len(BUILTIN_PLUGINS) >= 12,
          f"{len(BUILTIN_PLUGINS)}")
    check("get('lesson') 返回插件", get("lesson") is not None)

    # 2. extract_plugin_fences
    ctx = PluginContext(project_path=os.path.abspath("."))
    md_fences = (
        "```python\nprint(1)\n```\n\n"
        "```bash\necho hi\n```\n\n"
        "```wsl\ngit status\nOUT: .workbuddy/results/x.md\n```\n\n"
        "```tasklist\n清单\n- [ ] 任务\n```\n\n"
        "普通段落\n"
    )
    prose, tokens = extract_plugin_fences(md_fences, ctx)
    # python 不被提取（原样保留围栏）
    check("普通 ```python``` 原样保留", "```python\nprint(1)\n```" in prose)
    # bash + wsl + tasklist 提取为 token
    check("bash/wsl/tasklist 被提取", "```bash" not in prose and "```wsl" not in prose)
    check("token 数量正确", len(tokens) == 3, f"got {len(tokens)}")
    check("token 含 MDPLUGIN 前缀且编号连续",
          all(f"<!-- MDPLUGIN_{i} -->" == t for i, (t, _) in enumerate(tokens)))

    # 3. restore_plugin_tokens
    html = ("<p>intro</p>\n"
            "<p><!-- MDPLUGIN_0 --></p>\n"   # md_lib 包进 <p>
            "<!-- MDPLUGIN_1 -->\n"
            "<div>tail</div>\n")
    restored = restore_plugin_tokens(html, tokens)
    check("token 全部还原为插件 HTML", "MDPLUGIN" not in restored)
    check("还原后插件 HTML 嵌入", any(t_html in restored for _, t_html in tokens))
    check("非 token 的 <p> 内容保留", "<p>intro</p>" in restored and "<div>tail</div>" in restored)

    # 4. 各插件 render 产出预期 class
    cases = {
        "wsl": "collapsible-code-block",
        "powershell": "collapsible-code-block",
        "gitbash": "collapsible-code-block",
        "tasklist": "task-list-block",
        "output": "output-block",
        "output_show": "output-block",
        "inout": "inout-block",
        "action": "action-result-block",
    }
    for info, cls in cases.items():
        plugin = get(info)
        check(f"get('{info}') 存在", plugin is not None)
        if plugin is None:
            continue
        if info in ("wsl", "powershell", "gitbash"):
            content = "echo hello\n"
        elif info == "tasklist":
            content = "任务清单\n- [ ] 任务一\n"
        elif info == "output":
            content = "tests/test_markdown_full.py\n"
        elif info == "output_show":
            content = "tests/test_markdown_full.py\n"
        elif info == "inout":
            content = "标题\nIN:\na\nOUT:\nb\n"
        elif info == "action":
            content = "✅ 成功\n细节\n"
        else:
            content = ""
        html = plugin.render(content, PluginContext(project_path=os.path.abspath(".")))
        check(f"{info} render 产出 {cls}", cls in html,
              f"got prefix {html[:60]!r}")

    # 5. render_markdown 端到端
    md_all = (
        "# 标题\n\n"
        "```wsl\npwd\n```\n\n"
        "```tasklist\n任务列表\n- [ ] 任务一\n```\n\n"
        "```python\nprint('x')\n```\n\n"
        "正文段落\n"
    )
    e2e_ctx = PluginContext(project_path=os.path.abspath("."), code_blocks=[])
    e2e_html = render_markdown(md_all, e2e_ctx)
    check("端到端：exec 块嵌入", "collapsible-code-block" in e2e_html)
    check("端到端：tasklist 块嵌入", "task-list-block" in e2e_html)
    check("端到端：普通 python 代码块保留", "language-python" in e2e_html)
    check("端到端：普通正文保留", "正文段落" in e2e_html)
    check("端到端：无 MDPLUGIN 残留", "MDPLUGIN" not in e2e_html)
    check("端到端：code_blocks 登记合法",
          len(e2e_ctx.code_blocks) == 1 and e2e_ctx.code_blocks[0]["terminal"] == "wsl")
    check("端到端：标题 h1 保留", "<h1" in e2e_html)

    # 5.5 嵌套围栏（外层用更多反引号 —— 标准 Markdown 嵌套语法）
    tick = "`"
    f3, f4 = tick * 3, tick * 4
    # 外层 f4 围栏内嵌 f3 围栏：外层 body 完整包含内层，不提前截断
    nested = f4 + "lesson\nouter\n" + f3 + "action\ninner\n" + f3 + "\n" + f4 + "\n"
    n_prose, n_tokens = extract_plugin_fences(nested, PluginContext())
    check("嵌套：外层 f4 完整切分，prose 无残留围栏",
          "```" not in n_prose and len(n_tokens) == 1,
          f"prose={n_prose!r}, tokens={len(n_tokens)}")
    # 容器递归渲染：f4 tasklist 正文内嵌 f3 action → 内层被渲染成折叠块
    nested_task = (
        f4 + "tasklist\n清单\n- [ ] 任务一\n\n"
        "  " + f3 + "action\n  ✅ 成功\n  细节\n  " + f3 + "\n" + f4 + "\n"
    )
    nested_ctx = PluginContext(project_path=os.path.abspath("."), code_blocks=[])
    nested_html = render_markdown(nested_task, nested_ctx)
    check("嵌套：tasklist 正文内嵌 action 递归渲染",
          "task-list-block" in nested_html and "action-result-block" in nested_html
          and "MDPLUGIN" not in nested_html,
          f"task={('task-list-block' in nested_html)}, action={('action-result-block' in nested_html)}")
    # lesson 加载的外部 .md 内容里嵌套 action 也递归渲染（用临时 lesson 目录）
    import tempfile
    lesson_dir = tempfile.mkdtemp(prefix="wb_lesson_nest_")
    foo_md = os.path.join(lesson_dir, "nest_foo.md")
    with open(foo_md, "w", encoding="utf-8") as f:
        f.write("# 经验\n\n" + f3 + "action\n✅ 修好\n说明\n" + f3 + "\n")
    lesson_html = render_markdown(
        f3 + "lesson\nnest_foo\n" + f3 + "\n",
        PluginContext(project_path=os.path.abspath("."), lesson_path=lesson_dir),
    )
    check("嵌套：lesson 加载内容内嵌 action 递归渲染",
          "lesson-block" in lesson_html and "action-result-block" in lesson_html
          and "MDPLUGIN" not in lesson_html)

    # 6. 源码断言：markdown_preview 已接线
    repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    mp_path = os.path.join(repo_root, "ui", "markdown_preview.py")
    src = open(mp_path, encoding="utf-8").read()
    check("_markdown_to_html 首步调用 extract_plugin_fences",
          "extract_plugin_fences(" in src)
    check("_markdown_to_html 末段调用 restore_plugin_tokens",
          "restore_plugin_tokens(html, plugin_tokens)" in src)
    check("import 引入 PluginContext", "from core.md_plugins import PluginContext" in src)
    check("_add_execute_buttons 已删除", "_add_execute_buttons" not in src)
    check("_CODE_BLOCK_RE 已删除", "_CODE_BLOCK_RE" not in src)
    check("_OUT_LINE_RE 已删除", "_OUT_LINE_RE" not in src)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
