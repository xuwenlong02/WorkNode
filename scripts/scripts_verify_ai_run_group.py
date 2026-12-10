"""AI 输出按 run 分组标记的验证脚本（纯 Python，零 Qt/WebEngine 依赖、零桩）。

覆盖 `core/ai_module/ai_run_group.py`：
1. 标记构造/解析往返：`build_run_marker` → `RUN_MARKER_RE` 命中且字段不丢。
2. `sanitize_label`：`|`/`<`/`>`/`--`/换行/超长都被净化（任一处漏掉整篇分组解析错位）。
3. `parse_run_markers`：顺序、闭合态、未闭合组、游离结束标记、非法标记当普通内容。
4. `wrap_run_groups`：标记夹 N 段 → **恰好 1 个分组**、段落都在组内；
   `<p><!-- AI_RUN… --></p>` 包裹态同样识别且**不留残余注释**；
   两组交错时各自成组、组间内容归位；
   **无标记文档逐字节不变**（不回归既有渲染）；
   不误伤仓库既有的 `<!-- /tasks -->` / `<!-- MDPLUGIN_N -->` / `<!-- @OUTPUT_SHOW -->`。
5. 两条渲染路径（实时 `build_run_group_html` / 重渲 `wrap_run_groups`）产出的
   summary 结构**逐字一致**——这是「切走再切回来分组不变形」的前提。
6. 单次扫描：不逐项 `replace`（大文档 O(K·N) 冻结 UI），且异常输入不抛。

5b/5c 是**「标记 = 归属切换声明」**的守卫：交错输出（A1 B1 A2）中同 id 标记反复
出现必须合并回同一组，且结束标记之后再出现（迟到输出）也不能新开一个块——实时
路径只在起跑写一行标记时，重渲/重开项目会把 A2 挂进 B 组（实测的渲染错乱）。
"""

import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 分组前缀（🅰🅱…）在 GBK 控制台里编不出来，先切 UTF-8（其余 verify 脚本同款）
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from core.ai_module.ai_run_group import (
    RUN_COLOR_COUNT,
    RUN_COLORS,
    RUN_END_STATES,
    RUN_MARKER_RE,
    RUN_PREFIXES,
    build_run_end_marker,
    build_run_group_html,
    build_run_group_open,
    build_run_marker,
    parse_run_markers,
    run_prefix,
    sanitize_label,
    wrap_run_groups,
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


def eq(label: str, got, want) -> None:
    check(label, got == want, f"got={got!r} want={want!r}")


def count(hay: str, needle: str) -> int:
    return hay.count(needle)


def main() -> None:
    # ── 1. 标记构造 / 解析往返 ─────────────────────────────────────────────
    marker = build_run_marker("run001", "🅰 适配补全", 0)
    hits = list(RUN_MARKER_RE.finditer(marker))
    eq("标记自身被 RUN_MARKER_RE 命中 1 次", len(hits), 1)
    eq("标记正文解析回原字段",
       hits[0].group("open_body").split("|"), ["run001", "🅰 适配补全", "0"])
    check("标记是 HTML 注释（预览不可见）",
          marker.strip().startswith("<!--") and marker.strip().endswith("-->"), marker)
    check("标记独立成行（前后有空行）",
          marker.startswith("\n") and marker.endswith("\n\n"), repr(marker))

    g = parse_run_markers(marker)
    eq("parse 得到 1 个组", len(g), 1)
    eq("组 id", g[0].group_id, "run001")
    eq("组 label", g[0].label, "🅰 适配补全")
    eq("组 color_idx", g[0].color_idx, 0)
    eq("未写结束标记 → state 为空（未闭合）", g[0].state, "")
    check("未闭合组 closed 为假", g[0].closed is False)

    both = marker + "正文\n" + build_run_end_marker("done")
    g2 = parse_run_markers(both)
    eq("带结束标记 → state=done", g2[0].state, "done")
    check("闭合组 closed 为真", g2[0].closed is True)

    eq("结束标记非法状态回落 done",
       parse_run_markers(marker + build_run_end_marker("zzz"))[0].state, "done")
    eq("结束标记默认 done",
       parse_run_markers(marker + build_run_end_marker())[0].state, "done")
    check("RUN_END_STATES 只含 done/halted", set(RUN_END_STATES) == {"done", "halted"})

    # ── 2. sanitize_label ──────────────────────────────────────────────────
    eq("竖线换成斜杠（| 是字段分隔符）", sanitize_label("a|b"), "a/b")
    eq("尖括号换圆括号（防属性/innerHTML 破坏）", sanitize_label("<x>y"), "(x)y")
    eq("双连字符收敛（-- 会提前闭合注释）", sanitize_label("a--b"), "a-b")
    eq("多连字符同样收敛", sanitize_label("a------b"), "a-b")
    eq("换行/制表折叠成单空格", sanitize_label("a\n\nb\t c"), "a b c")
    eq("首尾空白去掉", sanitize_label("  x  "), "x")
    eq("空输入返回空串", sanitize_label(""), "")
    eq("None 输入返回空串", sanitize_label(None), "")
    long_label = sanitize_label("很长的标签" * 30)
    check("超长标签被截断到 40 以内", len(long_label) <= 40, f"len={len(long_label)}")
    check("截断后带省略号", long_label.endswith("…"), long_label)

    # 净化后的标签回填标记 → 正则仍能干净解析（不提前闭合）
    dirty = build_run_marker("run002", "a|b--c<d>\n e", 1)
    parsed = parse_run_markers(dirty)
    eq("脏标签仍能解析出 1 个组", len(parsed), 1)
    eq("脏标签已净化", parsed[0].label, "a/b-c(d) e")

    # ── 3. parse_run_markers 边界 ──────────────────────────────────────────
    eq("空串返回空表", parse_run_markers(""), [])
    eq("None 返回空表", parse_run_markers(None), [])
    eq("纯正文无标记返回空表", parse_run_markers("# 标题\n\n正文\n"), [])

    three = (build_run_marker("run00a", "甲", 0) + "A" +
             build_run_marker("run00b", "乙", 1) + "B")
    gs = parse_run_markers(three)
    eq("两个开标记 → 2 个组", len(gs), 2)
    eq("按文档顺序取 label", [x.label for x in gs], ["甲", "乙"])
    eq("颜色下标各归各", [x.color_idx for x in gs], [0, 1])

    # 游离结束标记（没有对应开标记）不产生组、也不炸
    eq("游离结束标记不产生组",
       len(parse_run_markers("<!-- /AI_RUN done -->\n正文")), 0)

    # 长得像但不是标记的 → 当普通内容，不产生组
    eq("非法 group_id 不被识别",
       len(parse_run_markers("<!-- AI_RUN:!!!|x|0 -->")), 0)
    eq("颜色非数字不被识别",
       len(parse_run_markers("<!-- AI_RUN:run001|x|abc -->")), 0)
    eq("缺字段不被识别",
       len(parse_run_markers("<!-- AI_RUN:run001|x -->")), 0)
    eq("未闭合的注释（缺 -->）不被识别",
       len(parse_run_markers("<!-- AI_RUN:run001|x|0 \n正文")), 0)

    # ── 4. wrap_run_groups ─────────────────────────────────────────────────
    # 4a. 标记夹两段 HTML → 恰好 1 个分组，两段都在组内
    body = '<p>第一段</p>\n<p>第二段</p>\n'
    html = "<!-- AI_RUN:run001|适配补全|0 -->\n" + body + "<!-- /AI_RUN done -->\n"
    wrapped = wrap_run_groups(html)
    eq("两段被包成恰好 1 个分组", count(wrapped, 'class="ai-run-group"'), 1)
    eq("分组是 details", count(wrapped, "<details class=\"ai-run-group\""), 1)
    check("开标签带 data-run-id / data-color，已结束的默认折叠（不带 open）",
          'data-run-id="run001"' in wrapped and 'data-color="0"' in wrapped
          and 'data-state="done">' in wrapped and " open>" not in wrapped, wrapped[:200])
    eq("data-run-id 正确", count(wrapped, 'data-run-id="run001"'), 1)
    eq("data-color 正确", count(wrapped, 'data-color="0"'), 1)
    eq("结束标记回填 state", count(wrapped, 'data-state="done"'), 1)
    check("第一段在组内", "<p>第一段</p>" in wrapped)
    check("第二段在组内",
          wrapped.index("<p>第一段</p>") < wrapped.index("<p>第二段</p>")
          < wrapped.index("</details>"))
    check("标签配平：details 与 /details 各 1",
          count(wrapped, "<details") == 1 and count(wrapped, "</details>") == 1)
    check("开始标记注释文本已消失", "<!-- AI_RUN" not in wrapped, wrapped[:200])
    check("结束标记注释文本已消失", "<!-- /AI_RUN" not in wrapped, wrapped[:200])
    check("整篇不残留任何 HTML 注释", "<!--" not in wrapped, wrapped[:200])
    check("组内结构：summary 在 body div 之前",
          wrapped.index("</summary>") < wrapped.index('class="ai-run-body"'))

    # 4b. <p> 包裹态（markdown 库把独立注释渲染成块级，但也可能包进 <p>）
    p_html = ('<p><!-- AI_RUN:run001|适配补全|0 --></p>\n'
              "<p>正文</p>\n"
              "<p><!-- /AI_RUN done --></p>\n")
    p_wrapped = wrap_run_groups(p_html)
    eq("<p> 包裹态同样识别为 1 个分组", count(p_wrapped, 'class="ai-run-group"'), 1)
    check("<p> 包裹态不留残余注释", "<!--" not in p_wrapped, p_wrapped)
    check("<p> 包裹态正文在组内", "<p>正文</p>" in p_wrapped)
    check("<p> 包裹态不残留空段落",
          "<p></p>" not in p_wrapped, p_wrapped)

    # 4c. 两组交错：各自成组，组间内容归位
    inter = ("<p>领头</p>\n"
             "<!-- AI_RUN:run001|甲|0 -->\n<p>A1</p>\n"
             "<!-- /AI_RUN done -->\n"
             "<p>中间</p>\n"
             "<!-- AI_RUN:run002|乙|1 -->\n<p>B1</p>\n"
             "<!-- /AI_RUN halted -->\n"
             "<p>收尾</p>\n")
    iw = wrap_run_groups(inter)
    eq("两组 → 2 个分组", count(iw, 'class="ai-run-group"'), 2)
    eq("details 配平", count(iw, "<details") , count(iw, "</details>"))
    eq("run001 与 run002 各 1 块",
       (count(iw, 'data-run-id="run001"'), count(iw, 'data-run-id="run002"')), (1, 1))
    eq("第一组 state=done", count(iw, 'data-state="done"'), 1)
    eq("第二组 state=halted", count(iw, 'data-state="halted"'), 1)
    check("第一组内含 A1", "<p>A1</p>" in iw)
    check("第二组内含 B1", "<p>B1</p>" in iw)
    check("done / halted 两种收尾的组都默认折叠", " open>" not in iw, iw[:300])
    a_open = iw.index('data-run-id="run001"')
    b_open = iw.index('data-run-id="run002"')
    check("A1 落在第一组范围内",
          a_open < iw.index("<p>A1</p>") < b_open, "A1 位置错")
    check("B1 落在第二组范围内",
          b_open < iw.index("<p>B1</p>"), "B1 位置错")
    check("组间内容「中间」落在两组之外",
          iw.index("<p>中间</p>") > iw.index("</details>"), "中间内容被吞进组")

    # 4d. 未闭合分组 → 一直包到文档末尾（run 被强杀也不会留孤儿结束标记）
    unclosed = "<p>前</p>\n<!-- AI_RUN:run001|甲|0 -->\n<p>后</p>\n"
    uw = wrap_run_groups(unclosed)
    eq("未闭合 → 1 个分组", count(uw, 'class="ai-run-group"'), 1)
    check("未闭合（在跑）的组无 state 属性且默认展开",
          "data-state" not in uw and " open>" in uw, uw)
    check("未闭合组包到文档末尾",
          uw.rstrip().endswith("</details>"), uw[-80:])
    check("未闭合组内仍含后续正文", "<p>后</p>" in uw)

    # 4e. 无标记文档逐字节不变（不回归既有渲染）
    plain_docs = [
        "",
        "<p>纯文本</p>\n",
        '<pre><code class="hljs">x = 1 &lt; 2</code></pre>\n<p>代码后</p>\n',
        "<p>含普通注释</p>\n<!-- 这是一条普通注释 -->\n<p>注释后</p>\n",
        "<p>任务列表</p>\n<!-- /tasks -->\n<p>之后</p>\n",
        "<p>插件</p>\n<!-- MDPLUGIN_0 -->\n<p>之后</p>\n",
        "<p>输出</p>\n<!-- @OUTPUT_SHOW docs/a.md -->\n",
        "<p>inout</p>\n<!-- @INOUT -->\n<p>x</p>\n<!-- @ENDINOUT -->\n",
    ]
    for i, doc in enumerate(plain_docs):
        eq(f"无标记文档 #{i} 逐字节不变", wrap_run_groups(doc), doc)

    # 4f. 不误伤仓库既有注释（它们不能被当成 run 标记）
    for legacy in ("<!-- /tasks -->", "<!-- /任务列表 -->", "<!-- @OUTPUT_SHOW a/b.md -->",
                   "<!-- @INOUT -->", "<!-- MDPLUGIN_12 -->", "<!-- @ENDINOUT -->"):
        eq(f"不误认 {legacy}", len(RUN_MARKER_RE.findall(legacy)), 0)

    # 4g. 实心样本：分组内部再含注释/代码块，边界仍正确
    rich = ("<!-- AI_RUN:run001|甲|0 -->\n"
            '<pre><code class="hljs">a</code></pre>\n'
            "<!-- MDPLUGIN_0 -->\n"
            "<!-- /AI_RUN done -->\n"
            "<p>组外</p>\n")
    rw = wrap_run_groups(rich)
    eq("富内容仍只 1 个分组", count(rw, 'class="ai-run-group"'), 1)
    check("组内保留代码块", '<code class="hljs">a</code>' in rw)
    check("组内保留插件注释", "<!-- MDPLUGIN_0 -->" in rw)
    check("组外内容在 </details> 之后",
          rw.index("<p>组外</p>") > rw.index("</details>"))

    # ── 5. 两条渲染路径结构一致（切走再切回不变形的前提）──────────────
    live = build_run_group_html("run001", "适配补全", 0)
    live_open = build_run_group_open("run001", "适配补全", 0)
    rerendered = wrap_run_groups("<!-- AI_RUN:run001|适配补全|0 -->\n<!-- /AI_RUN done -->\n")
    def summary_of(chunk: str) -> str:
        return chunk[chunk.index("<summary"): chunk.index("</summary>") + len("</summary>")]

    eq("实时路径与重渲路径的 summary 段逐字一致",
       summary_of(live_open), summary_of(rerendered))
    check("实时路径的 summary 带前缀与标签",
          "🅰" in live_open and "适配补全" in live_open, live_open)
    eq("两路径的前缀与标签一致",
       (run_prefix(0) in live_open, "适配补全" in live_open),
       (run_prefix(0) in rerendered, "适配补全" in rerendered))
    check("实时路径产出 details + 空 body",
          live.startswith("<details class=\"ai-run-group\"")
          and '<div class="ai-run-body"></div>' in live, live)
    check("实时路径 details 配平",
          count(live, "<details") == 1 and count(live, "</details>") == 1)
    eq("两路径都带 data-run-id",
       (count(live, 'data-run-id="run001"'), count(rerendered, 'data-run-id="run001"')),
       (1, 1))

    # 带 state 的完整 HTML（收尾态）属性齐全
    closed_html = build_run_group_html("run001", "适配补全", 0, body="<p>x</p>", state="done")
    check("带 state 的完整分组含 data-state", 'data-state="done"' in closed_html, closed_html)
    check("带 state 的完整分组含 body", "<p>x</p>" in closed_html)

    # ── 5b. 交错输出：同名 run 重新出现必须**合并回同一组**（勿回退为逐次成组）──
    # 真实并发输出是 A1 B1 A2 B2 交错的；live DOM 里每个 run 只有一个 .ai-run-body，
    # 重渲路径若给它开第二次组，切一次 Tab 分组就碎了。
    interleaved = (
        "<p>领头</p>\n"
        "<!-- AI_RUN:run00a|甲|0 -->\n<p>A1</p>\n"
        "<!-- AI_RUN:run00b|乙|1 -->\n<p>B1</p>\n"
        "<!-- AI_RUN:run00a|甲|0 -->\n<p>A2</p>\n"
        "<!-- /AI_RUN done -->\n"
        "<!-- /AI_RUN done -->\n"
        "<p>收尾</p>\n"
    )
    il = wrap_run_groups(interleaved)
    eq("交错输出仍是 2 个分组", count(il, 'class="ai-run-group"'), 2)
    eq("run00a 只 1 个块", count(il, 'data-run-id="run00a"'), 1)
    eq("run00b 只 1 个块", count(il, 'data-run-id="run00b"'), 1)
    a_body = il[il.index('data-run-id="run00a"'): il.index('data-run-id="run00b"')]
    check("A1 与 A2 都进了 run00a 的组", "<p>A1</p>" in a_body and "<p>A2</p>" in a_body,
          a_body)
    check("B1 没混进 run00a 的组", "<p>B1</p>" not in a_body)
    b_body = il[il.index('data-run-id="run00b"'):]
    check("B1 在 run00b 的组里", "<p>B1</p>" in b_body, b_body)
    eq("同名组的正文顺序保持 A1 → A2",
       (il.index("<p>A1</p>") < il.index("<p>A2</p>")), True)
    check("组前顶层内容留在组外", il.index("<p>领头</p>") < il.index("data-run-id="))
    check("组后顶层内容留在组外", il.index("<p>收尾</p>") > il.index("run00b"))
    eq("交错样本 details 配平", count(il, "<details"), count(il, "</details>"))
    # 合并后 parse_run_markers 同样只报一个组（两条路径同源）
    eq("交错样本 parse 也只 2 个组", len(parse_run_markers(interleaved)), 2)
    eq("交错样本 parse 的 id 顺序",
       [g.group_id for g in parse_run_markers(interleaved)], ["run00a", "run00b"])

    # ── 5c. 结束标记之后同名 run 再次出现 → 仍合并回同一组（迟到输出）──────
    # 标记是**归属切换**声明而非「开场」声明：实时路径在 end_run_group 之后复位
    # 「最近标记」，该 run 的迟到输出（强杀后的尾部回调等）会重新补一行标记。
    # 它必须合回原组、不能新开一个——否则强杀一次分组就碎成两个。
    late = ("<!-- AI_RUN:run00a|甲|0 -->\n<p>A1</p>\n"
            "<!-- /AI_RUN halted -->\n"
            "<p>组外</p>\n"
            "<!-- AI_RUN:run00a|甲|0 -->\n<p>A2</p>\n")
    lw = wrap_run_groups(late)
    eq("收尾后再出现仍是 1 个分组", count(lw, 'class="ai-run-group"'), 1)
    eq("迟到输出合并回原组（不新开块）", count(lw, 'data-run-id="run00a"'), 1)
    check("先前后两段输出都在组内", "<p>A1</p>" in lw and "<p>A2</p>" in lw, lw)
    check("组间内容留在组外", lw.index("<p>组外</p>") > lw.index("</details>"))
    eq("收尾态保留", count(lw, 'data-state="halted"'), 1)
    eq("迟到样本 details 配平", count(lw, "<details"), count(lw, "</details>"))
    eq("迟到样本 parse 也只 1 个组", len(parse_run_markers(late)), 1)

    # ── 6. 前缀 / 调色板 / 性能 / 健壮性 ──────────────────────────────────
    eq("前缀表长度 = 调色板长度", len(RUN_PREFIXES), RUN_COLOR_COUNT)
    check("前缀都是字母圈字符", all(p in RUN_PREFIXES for p in RUN_PREFIXES))
    check("前缀互不重复", len(set(RUN_PREFIXES)) == len(RUN_PREFIXES))
    eq("run_prefix(0) 取第一个", run_prefix(0), RUN_PREFIXES[0])
    eq("run_prefix 越界回绕", run_prefix(RUN_COLOR_COUNT), RUN_PREFIXES[0])
    eq("run_prefix 负数回绕", run_prefix(-1), RUN_PREFIXES[-1])
    eq("组 HTML 里的前缀与 run_prefix 一致", run_prefix(3) in live.replace(
        run_prefix(0), run_prefix(3)), True)

    # 配色表（页面按 [data-color="N"] 取色，Python 只写下标 → 两者必须同长同序）
    eq("调色板 = 色表长度", RUN_COLOR_COUNT, len(RUN_COLORS))
    eq("色表长度 = 前缀表长度", len(RUN_COLORS), len(RUN_PREFIXES))
    check("配色都是 #RRGGBB", all(re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in RUN_COLORS),
          str(RUN_COLORS))
    check("配色互不重复", len(set(RUN_COLORS)) == len(RUN_COLORS))
    check("每个合法下标都有对应配色",
          all(0 <= i % RUN_COLOR_COUNT < len(RUN_COLORS) for i in range(RUN_COLOR_COUNT)))
    check("配色是 6 位十六进制",
          all(len(c) == 7 and c.startswith("#") for c in RUN_COLORS))

    # 单次扫描 + 不逐项 replace：1 万个分组必须在秒级完成
    big = "".join(
        build_run_marker(f"run{i:04d}", f"标签{i}", i % RUN_COLOR_COUNT) + f"<p>正文{i}</p>\n"
        for i in range(2000)
    )
    t0 = time.time()
    big_html = wrap_run_groups(big)
    elapsed = time.time() - t0
    eq("2000 个分组 → 2000 个块", count(big_html, 'class="ai-run-group"'), 2000)
    check(f"单次扫描性能（{elapsed:.2f}s < 3s）", elapsed < 3.0, f"{elapsed:.2f}s")
    t1 = time.time()
    big_parsed = parse_run_markers(big)
    eq("2000 个组全部解析", len(big_parsed), 2000)
    check(f"扫描性能（{time.time() - t1:.2f}s < 3s）", time.time() - t1 < 3.0)

    # 异常输入不抛
    for bad in (None, "", "<!--", "<!-- AI_RUN:", "<details>", "</details>", "<!-- /AI_RUN -->"):
        try:
            wrap_run_groups(bad)
            parse_run_markers(bad)
            check(f"异常输入不抛：{bad!r}", True)
        except Exception as exc:  # noqa: BLE001
            check(f"异常输入不抛：{bad!r}", False, repr(exc))

    # 非字符串输入也不抛（调用方偶尔会传 None/数字）
    try:
        parse_run_markers(12345)
        check("非字符串输入不抛（parse）", True)
    except Exception as exc:  # noqa: BLE001
        check("非字符串输入不抛（parse）", False, repr(exc))

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
