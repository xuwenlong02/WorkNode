"""@FLOW 流水线会话持久化 store 验证（纯 Python，零 Qt/WebEngine 依赖）。

覆盖 `core/ai_module/flow_run_store.py` + `ui/start_work.py` 接线源码断言：
1. `flow_run_hash`：稳定、strip 归一、(流水线名, 任务标题) 组合区分、空键不炸；
   **站点第三维**（散文 ""-键运行按引用所在步骤分文件夹；两参哈希与旧版逐位
   一致——带任务标题的存量文件夹不孤儿）。
2. `ensure_run_state`：首跑返 "" 并建齐布局；同指纹保留会话；指纹失配 → 只重置
   会话、**结论保留**、指纹覆写；meta.json 可读（含 site 字段）；**站点隔离端到端**
   （#7/#8 两个步骤的散文引用各开各的文件夹，会话/结论/指纹互不串台——真机报过
   「8 用的也是 7 的会话 ID，导致 7 无法执行」）。
3. session 读写删：往返、reset 幂等、project_dir 为空安全。
4. 节点结论：往返、中文 id、含 `/ \\ : *` 的 id（quote 后文件名安全）、缺失 → ""、
   空值守卫。
5. IO 安全：flow_runs 位置被文件占位 → 全部安全值，绝不抛。
5b. 会话标题（任务标题作为会话标签显示名，**纯展示不进任何键**）：ensure_run_state
   带 `session_title` 随 meta.json 落盘、改名重跑覆写 meta 同文件夹（标题不进哈希
   键）；`session_titles()` 聚合全部文件夹 → {会话 id: 标题}（无会话/空标题/坏
   meta 跳过、无 flow_runs 根 → {}），重开项目时据此复原会话标签名。
6. start_work 接线源码断言：PipelineRun 换 `session_id` 字段（无 holds_session）、
   `_dispatch_ai_run` 第三会话模式（session_resume_id/session_sink）、
   `_pipeline_launch` 传参、`_pipeline_session_started` 落盘、
   `_pipeline_node_result` 落结论、`_on_flow_run_requested` ensure + seed +
   不再判主线/不再消费一次性文件、`_on_pipeline_finished` 失败提示带哈希路径；
   **站点维度接线**（store_site 计算只对 ""-键运行取当前步骤标题、四类 store 调用
   全带 site、PipelineRun.store_site 字段）；**会话标题接线**（起跑算
   `resolve_pipeline_session_title`、ensure_run_state/PipelineRun/_dispatch_ai_run/
   _pipeline_launch 全链透传 + main_window 装载（session_titles → load_sessions）/
   绑定槽（set_session_title）+ project_workspace begin_run 预注册）。
"""

import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core.ai_module.flow_run_store as frs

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


def _func_src(src: str, name: str) -> str:
    """截取 start_work.py 里某个方法的源码切片（到下一个类级 def 为止）。"""
    i = src.index(f"def {name}(")
    j = src.index("\n    def ", i + 10)
    return src[i:j]


def main() -> None:
    tmp = tempfile.mkdtemp(prefix="wb_flowruns_")
    try:
        # ── 1. 哈希键 ──
        h1 = frs.flow_run_hash("适配补全流程", "按流程完成flutter_2d_amap")
        eq("哈希稳定", frs.flow_run_hash("适配补全流程", "按流程完成flutter_2d_amap"), h1)
        eq("strip 归一（前后空白不影响键）",
           frs.flow_run_hash("  适配补全流程  ", " 按流程完成flutter_2d_amap "), h1)
        ne = (frs.flow_run_hash("A", "T1") != frs.flow_run_hash("A", "T2")
              and frs.flow_run_hash("A", "T") != frs.flow_run_hash("B", "T"))
        check("组合区分（换名/换标题 = 新文件夹）", ne)
        eq("空键不炸", len(frs.flow_run_hash("", "")), 12)
        check("哈希是 12 位十六进制",
              all(c in "0123456789abcdef" for c in h1) and len(h1) == 12)
        check("run_folder 在 flow_runs 下", frs.run_folder(tmp, "A", "T")
              .replace("\\", "/").endswith(f"/.worknode/flow_runs/{frs.flow_run_hash('A', 'T')}"))

        # ── 1b. 站点第三维（散文 ""-键运行按步骤分文件夹）──
        import hashlib as _hl
        eq("两参哈希与旧版逐位一致（存量文件夹不孤儿）",
           frs.flow_run_hash("适配测试流程", ""),
           _hl.sha1("适配测试流程\n".encode("utf-8")).hexdigest()[:12])
        eq("site='' 与两参一致", frs.flow_run_hash("A", "", ""), frs.flow_run_hash("A", ""))
        eq("site strip 归一", frs.flow_run_hash("A", "", " # 7. 蓝牙 "),
           frs.flow_run_hash("A", "", "# 7. 蓝牙"))
        check("站点区分（#7/#8 两个步骤 = 两个文件夹）",
              frs.flow_run_hash("A", "", "# 7. x") != frs.flow_run_hash("A", "", "# 8. y"))
        # 哈希对非空 site 一律生效；「带任务标题的运行 site 恒 ""」由 start_work 侧
        # 保证（见 §6 接线断言），不在此假装 store 会替它挡。
        eq("带任务标题 + 空 site 与两参一致",
           frs.flow_run_hash("A", "任务T", ""), frs.flow_run_hash("A", "任务T"))

        # ── 2. ensure_run_state ──
        eq("首跑：无会话（新建）", frs.ensure_run_state(tmp, "A", "T", "fp-1"), "")
        folder = frs.run_folder(tmp, "A", "T")
        for sub in ("", "nodes"):
            p = os.path.join(folder, sub)
            check(f"布局已建：{'根' if not sub else 'nodes/'}", os.path.isdir(p))
        check("fingerprint.txt 已写", frs.read_session_id(tmp, "A", "T") == ""
              and open(os.path.join(folder, "fingerprint.txt"), encoding="utf-8").read() == "fp-1")
        meta = json.loads(open(os.path.join(folder, "meta.json"), encoding="utf-8").read())
        eq("meta.json 记录归属", (meta.get("chart_name"), meta.get("task_title")), ("A", "T"))

        check("save_session_id 往返", frs.save_session_id(tmp, "A", "T", "sess-abc123"))
        eq("ensure 同指纹 → 保留会话", frs.ensure_run_state(tmp, "A", "T", "fp-1"), "sess-abc123")
        check("结论在指纹失配前先落一盘", frs.save_node_conclusion(tmp, "A", "T", "n1", "结论一"))
        eq("指纹失配 → 会话重置", frs.ensure_run_state(tmp, "A", "T", "fp-2"), "")
        eq("指纹失配 → 结论保留", frs.read_node_conclusion(tmp, "A", "T", "n1"), "结论一")
        eq("指纹已覆写为新值",
           open(os.path.join(folder, "fingerprint.txt"), encoding="utf-8").read(), "fp-2")
        eq("重置后再 ensure（新指纹已存）→ 仍无会话",
           frs.ensure_run_state(tmp, "A", "T", "fp-2"), "")
        check("reset_session 幂等（无文件也 True）", frs.reset_session(tmp, "A", "T"))

        # ── 2b. 站点隔离端到端（真机 bug：#7/#8 两个步骤的散文引用共用 (名,"") 键，
        #         后跑的 resume 先跑的会话「8 用的也是 7 的会话 ID」）──
        S7, S8 = "# 7. bluetooth_low_energy", "# 8. audio_adapter"
        eq("#7 首跑：新建会话", frs.ensure_run_state(tmp, "适配测试流程", "", "fpZ", S7), "")
        check("#7 落会话", frs.save_session_id(tmp, "适配测试流程", "", "SID-7", S7))
        eq("#8 首跑：拿到空会话（不 resume #7 的 SID-7）★核心",
           frs.ensure_run_state(tmp, "适配测试流程", "", "fpZ", S8), "")
        eq("#7 的会话仍在自己文件夹",
           frs.read_session_id(tmp, "适配测试流程", "", S7), "SID-7")
        check("#7 结论落自己站点",
              frs.save_node_conclusion(tmp, "适配测试流程", "", "适配补全", "七步结论", S7))
        eq("#8 读不到 #7 的节点结论",
           frs.read_node_conclusion(tmp, "适配测试流程", "", "适配补全", S8), "")
        eq("#7 自己的结论可读",
           frs.read_node_conclusion(tmp, "适配测试流程", "", "适配补全", S7), "七步结论")
        eq("同步骤重跑：照常续接自己的会话",
           frs.ensure_run_state(tmp, "适配测试流程", "", "fpZ", S7), "SID-7")
        m8 = json.loads(open(os.path.join(
            frs.run_folder(tmp, "适配测试流程", "", S8), "meta.json"),
            encoding="utf-8").read())
        eq("meta.json 记录 site", (m8.get("site"), m8.get("task_title")), (S8, ""))
        check("reset 只清自己站点",
              frs.reset_session(tmp, "适配测试流程", "", S7)
              and frs.read_session_id(tmp, "适配测试流程", "", S7) == ""
              and frs.save_session_id(tmp, "适配测试流程", "", "SID-8", S8)
              and frs.read_session_id(tmp, "适配测试流程", "", S8) == "SID-8")

        # ── 2c. 会话标题（任务标题作为会话标签显示名；纯展示、不进任何键）──
        # 随 meta.json 落盘，重开项目时 session_titles() 据此复原标签名。
        eq("带标题首跑：新建", frs.ensure_run_state(
            tmp, "标题流程", "修复登录", "fpT", session_title="修复登录"), "")
        t_folder = frs.run_folder(tmp, "标题流程", "修复登录")
        t_meta = json.loads(open(os.path.join(t_folder, "meta.json"),
                                 encoding="utf-8").read())
        eq("meta.json 记录 session_title", t_meta.get("session_title"), "修复登录")
        check("sink 落会话（save 不带标题，meta 已先行）",
              frs.save_session_id(tmp, "标题流程", "修复登录", "SID-T"))
        eq("同指纹重 ensure：会话保留", frs.ensure_run_state(
            tmp, "标题流程", "修复登录", "fpT", session_title="修复登录2.0"), "SID-T")
        t_meta2 = json.loads(open(os.path.join(t_folder, "meta.json"),
                                  encoding="utf-8").read())
        check("改名重跑 → meta 覆写、同文件夹（标题不进哈希键）★",
              t_meta2.get("session_title") == "修复登录2.0"
              and frs.run_folder(tmp, "标题流程", "修复登录") == t_folder)
        # 散文站点同款：site 维度与标题并存
        eq("散文站点带标题 ensure：新建", frs.ensure_run_state(
            tmp, "标题流程", "", "fpP", "# 9. prose", session_title="九步适配"), "")
        check("散文站点落会话", frs.save_session_id(
            tmp, "标题流程", "", "SID-P", "# 9. prose"))

        # session_titles()：多文件夹聚合；无会话/空标题/坏 meta 跳过
        # ① 只 ensure 不 save（有标题无会话）→ 跳过
        frs.ensure_run_state(tmp, "空会话流程", "T", "fpE", session_title="有题无会话")
        # ② 有会话但标题为空（老文件夹/未传标题，含 §2b 的 S8 站点）→ 跳过
        frs.ensure_run_state(tmp, "空标题流程", "T", "fpN")
        frs.save_session_id(tmp, "空标题流程", "T", "SID-N")
        # ③ 坏 meta.json（手改坏）→ 跳过、不抛
        frs.ensure_run_state(tmp, "坏元数据流程", "T", "fpB", session_title="坏")
        frs.save_session_id(tmp, "坏元数据流程", "T", "SID-B")
        with open(os.path.join(frs.run_folder(tmp, "坏元数据流程", "T"),
                               "meta.json"), "w", encoding="utf-8") as f:
            f.write("{not json")
        eq("session_titles 聚合（无会话/空标题/坏 meta 跳过）★",
           frs.session_titles(tmp),
           {"SID-T": "修复登录2.0", "SID-P": "九步适配"})
        eq("session_titles：无 flow_runs 根 → {}", frs.session_titles(
            os.path.join(tmp, "不存在")), {})

        # ── 3. session 细节 ──
        eq("project_dir 为空：read 安全", frs.read_session_id("", "A", "T"), "")
        check("project_dir 为空：save 拒绝", not frs.save_session_id("", "A", "T", "s"))
        check("空 session_id：save 拒绝", not frs.save_session_id(tmp, "A", "T", ""))
        eq("另一组合互不串", frs.read_session_id(tmp, "A", "T2"), "")

        # ── 4. 节点结论 ──
        eq("结论往返", frs.read_node_conclusion(tmp, "A", "T", "n1"), "结论一")
        check("中文 id 往返", frs.save_node_conclusion(tmp, "A", "T", "适配补全", "中文结论")
              and frs.read_node_conclusion(tmp, "A", "T", "适配补全") == "中文结论")
        tricky = r'a/b\c:d*e?f"g<h>i|j'
        check("含保留字符的 id：quote 后文件名安全且可往返",
              frs.save_node_conclusion(tmp, "A", "T", tricky, " tricky ")
              and frs.read_node_conclusion(tmp, "A", "T", tricky) == "tricky")
        for fname in os.listdir(os.path.join(folder, "nodes")):
            check(f"nodes 文件名 {fname!r} 无保留字符",
                  not any(c in fname for c in '\\/:*?"<>|'))
        eq("缺失结论 → 空串", frs.read_node_conclusion(tmp, "A", "T", "不存在"), "")
        eq("空 node_id → 空串", frs.read_node_conclusion(tmp, "A", "T", ""), "")
        check("空文本不落盘", not frs.save_node_conclusion(tmp, "A", "T", "n2", ""))

        # ── 5. IO 安全 ──
        bad = os.path.join(tmp, "badproj")
        os.makedirs(os.path.join(bad, ".worknode"))
        # flow_runs 位置被普通文件占住 → makedirs 必败
        open(os.path.join(bad, ".worknode", "flow_runs"), "w").close()
        eq("IO 失败：ensure 降级空会话", frs.ensure_run_state(bad, "A", "T", "fp"), "")
        check("IO 失败：save 不抛且报失败", not frs.save_session_id(bad, "A", "T", "s"))
        eq("IO 失败：read 安全", frs.read_session_id(bad, "A", "T"), "")

        # ── 6. start_work 接线源码断言 ──
        sw_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "ui", "start_work.py")
        sw = open(sw_path, encoding="utf-8").read()
        _ci = sw.index("class PipelineRun")
        cls = sw[_ci:sw.index("\nclass ", _ci + 5)]
        check("PipelineRun 有 session_id 字段", 'session_id: str = ""' in cls)
        check("PipelineRun 已无 holds_session 字段", "holds_session" not in cls)
        check("PipelineRun 有 store_site 字段（站点第三维）",
              'store_site: str = ""' in cls)
        check("PipelineRun 有 session_title 字段（纯展示、不进键）",
              'session_title: str = ""' in cls)

        d_sig = sw[sw.index("def _dispatch_ai_run"):sw.index('"""', sw.index("def _dispatch_ai_run"))]
        check("_dispatch_ai_run 签名含 session_resume_id",
              "session_resume_id: str = \"\"" in d_sig)
        check("_dispatch_ai_run 签名含 session_sink", "session_sink=None" in d_sig)
        d_body = _func_src(sw, "_dispatch_ai_run")
        check("第三模式优先于 holds_session 判定",
              d_body.index("if session_sink is not None:") < d_body.index("if holds_session is None:"))
        check("第三模式：sink 收 init 回传的 id",
              "session_sink(new_sid)" in d_body)

        l_body = _func_src(sw, "_pipeline_launch")
        check("_pipeline_launch 传 session_resume_id=pr.session_id",
              "session_resume_id=pr.session_id" in l_body)
        check("_pipeline_launch 传 session_sink（partial 绑定 pr）",
              "session_sink=functools.partial(self._pipeline_session_started, pr)" in l_body)
        check("_pipeline_launch 已不传 holds_session", "holds_session" not in l_body)

        s_body = _func_src(sw, "_pipeline_session_started")
        check("_pipeline_session_started 更新链上会话", "pr.session_id = session_id" in s_body)
        check("_pipeline_session_started 落盘文件夹", "flow_run_store.save_session_id(" in s_body)
        check("_pipeline_session_started 落盘带站点（pr.store_site）",
              "pr.store_site" in s_body)
        check("同 id 回传不刷日志", "session_id == pr.session_id" in s_body)

        r_body = _func_src(sw, "_pipeline_session_reset")
        check("_pipeline_session_reset 重置带站点（pr.store_site）", "pr.store_site" in r_body)

        n_body = _func_src(sw, "_pipeline_node_result")
        check("_pipeline_node_result 落盘结论", "flow_run_store.save_node_conclusion(" in n_body)
        check("_pipeline_node_result 落盘带站点（pr.store_site）", "pr.store_site" in n_body)

        f_body = _func_src(sw, "_on_flow_run_requested")
        check("起跑调 ensure_run_state", "flow_run_store.ensure_run_state(" in f_body)
        check("起跑做指纹比对（整份定义文档，勿回退成 editor_text 裸取）",
              "flow_fence_fingerprint(project_definition_document(self.editor.document_text()" in f_body)
        check("起跑 seed 前序结论", "self._seed_prev_result(" in f_body)
        check("PipelineRun 带会话与 seed", "prev_result=prev_seed" in f_body
              and "session_id=session_id" in f_body)
        check('站点只对 ""-键运行生效（带任务标题 = ""）',
              "if not task_title_key:" in f_body and "self.editor.current_step" in f_body)
        check("起跑 read/ensure/seed/log 四处 store 调用全带 store_site",
              "task_title_key, store_site" in f_body
              and "chart_name_key, task_title_key, chart, store_site" in f_body
              and "flow_run_hash(chart_name_key, task_title_key, store_site)" in f_body)
        check("PipelineRun 构造带 store_site", "store_site=store_site" in f_body)
        check("流水线起跑不再判主线", "holds_session" not in f_body)
        check("流水线起跑不再消费一次性继承文件", "consume_inherited_context" not in f_body)
        check("继承上下文固定走只读分支提炼",
              "inherited_context = self._branch_inherited_context()" in f_body)
        # 会话标题链（任务标题作为会话标题，纯展示）：起跑算一次 → meta 落盘 +
        # PipelineRun 持有 → 每个节点 run 带出命名会话标签
        check("起跑算会话标题 resolve_pipeline_session_title",
              "resolve_pipeline_session_title(" in f_body)
        check("ensure_run_state 带 session_title（随 meta.json 落盘）",
              "session_title=session_title" in f_body)
        check("PipelineRun 构造带 session_title",
              f_body.count("session_title=session_title") >= 2)

        check("_dispatch_ai_run 签名含 session_title",
              "session_title: str = \"\"" in d_sig)
        check("_dispatch_ai_run 透传 run_ai(session_title=)",
              "session_title=session_title" in d_body)
        check("_pipeline_launch 带出会话标题（每个节点 run 命名会话标签）",
              "session_title=pr.session_title" in l_body)

        seed_body = _func_src(sw, "_seed_prev_result")
        check("seed 用 build_node_plan（跳过判定单一真源）", "build_node_plan(chart)" in seed_body)
        check("seed 读结论文件", "flow_run_store.read_node_conclusion(" in seed_body)
        check("seed 签名带 site 且读结论透传",
              "chart, site: str = \"\"" in seed_body
              and "node_id, site)" in seed_body)

        fin_body = _func_src(sw, "_on_pipeline_finished")
        # 400 会话过长已由 session_reset 自动重置重跑（见 scripts_verify_two_pipelines
        # §7）；失败提示只指路「断点续跑 + 精简内容」，**不再教用户手删 session.txt**
        # （那是本次修掉的 bug 的旧逃生口）。
        check("失败提示指路断点续跑、不再教手删 session.txt",
              "断点续跑" in fin_body and "session.txt" not in fin_body
              and "flow_run_store.flow_run_hash(" not in fin_body)

        # ── 6b. main_window / project_workspace 会话标题接线 ──
        ui_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        mw = open(os.path.join(ui_dir, "ui", "main_window.py"), encoding="utf-8").read()
        mw_bind = _func_src(mw, "_bind_workspace_project")
        check("main_window 导入 flow_run_store",
              "import core.ai_module.flow_run_store as flow_run_store" in mw)
        check("装载接线：session_titles 进 load_sessions（重开项目复原标签名）",
              "flow_run_store.session_titles(" in mw_bind
              and "titles=titles" in mw_bind)
        mw_bound = _func_src(mw, "_handle_session_bound")
        check("绑定槽：新会话路径注册会话标题（bind 改键前）",
              "set_session_title(session_id, rs.session_title)" in mw_bound
              and mw_bound.index("set_session_title(")
              < mw_bound.index("bind_run_session("))
        mw_run = _func_src(mw, "run_ai")
        check("run_ai 签名带 session_title",
              'session_title: str = ""' in mw_run)
        check("run_ai → begin_run 透传 session_title",
              mw_run.count("session_title=session_title") >= 1)

        pw = open(os.path.join(ui_dir, "ui", "project_workspace.py"),
                  encoding="utf-8").read()
        _pw_ci = pw.index("class RunState")
        rcls = pw[_pw_ci:pw.index("\nclass ", _pw_ci + 5)]
        check("RunState 有 session_title 字段（纯展示、不进键）",
              'session_title: str = ""' in rcls)
        pw_begin = _func_src(pw, "begin_run")
        check("begin_run 预注册会话标题（resume 起跑即绑，先于 ensure_run_view）",
              "set_session_title" in pw_begin
              and pw_begin.index("set_session_title(")
              < pw_begin.index("ensure_run_view("))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    print(f"\n共 {PASSED} 项，失败 {FAILED} 项")
    if FAILED:
        sys.exit(1)
    print("\n=== ALL VERIFICATIONS PASSED ===")


if __name__ == "__main__":
    main()
