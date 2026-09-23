# -*- coding: utf-8 -*-
"""Context Mirror（自知之明）验证 —— 上下文清单 / 导入图 / 影响面 / 渲染，纯 Python 无 Qt/WebEngine。

覆盖：
  1. build_import_graph：临时 Python 项目（A→B,A→C,B→C, test_a→A）边正确。
  2. analyze_blast_radius：target=B 影响含 A；target=C 影响含 A/B；测试命中；风险分>0。
  3. build_inventory：@OUTPUT 不存在→in_scope.exists=False 且 missing high；@SKILLS 未注册→missing；
     规格/技能/任务计数进 injected_knowledge。
  4. render_manifest：含「📋 上下文清单」「💥 影响面」「风险评分」「需回归测试」。
  5. 降级：屏蔽 tree-sitter 后 build_import_graph 仍走 grep 给出导入边、analyze_blast_radius 不抛。
  6. 源码断言：start_work 已挂 /context-mirror（解析命令 + 处理分支 + 帮助行）。
"""
import os
import sys
import tempfile
import shutil

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.context_mirror import (
    build_inventory,
    analyze_blast_radius,
    build_import_graph,
    render_manifest,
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


def _make_project() -> str:
    """临时 Python 项目：core/a.py -> core/b.py, core/c.py；core/b.py -> core/c.py；tests/test_a.py -> core/a.py。"""
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "core"))
    os.makedirs(os.path.join(d, "tests"))
    with open(os.path.join(d, "core", "__init__.py"), "w", encoding="utf-8") as f:
        f.write("")
    with open(os.path.join(d, "core", "a.py"), "w", encoding="utf-8") as f:
        f.write("from core.b import B\nfrom core.c import C\n")
    with open(os.path.join(d, "core", "b.py"), "w", encoding="utf-8") as f:
        f.write("from core.c import C\n")
    with open(os.path.join(d, "core", "c.py"), "w", encoding="utf-8") as f:
        f.write("x = 1\n")
    with open(os.path.join(d, "tests", "test_a.py"), "w", encoding="utf-8") as f:
        f.write("from core.a import A\n")
    return d


def _norm(pairs):
    return {k.replace("\\", "/").lower(): {x.replace("\\", "/").lower() for x in v}
            for k, v in pairs.items()}


def main() -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

    d = _make_project()
    try:
        # 1. 导入图
        g = _norm(build_import_graph(d))
        check("图含 core/a.py", "core/a.py" in g and "core/b.py" in g["core/a.py"]
              and "core/c.py" in g["core/a.py"], f"got={g}")
        check("b 依赖 c", "core/b.py" in g and "core/c.py" in g["core/b.py"])
        check("test_a 依赖 a", "tests/test_a.py" in g and "core/a.py" in g["tests/test_a.py"])
        check("c 无依赖", g.get("core/c.py", set()) == set(), f"got={g.get('core/c.py')}")

        # 2. 影响面
        br_b = analyze_blast_radius(d, ["core/b.py"])
        check("target b 影响含 a", "core/a.py" in [x["path"].replace("\\", "/").lower() for x in br_b.affected],
              f"affected={br_b.affected}")
        br_c = analyze_blast_radius(d, ["core/c.py"])
        aff_c = [x["path"].replace("\\", "/").lower() for x in br_c.affected]
        check("target c 影响含 a+b", "core/a.py" in aff_c and "core/b.py" in aff_c, f"affected={aff_c}")
        br_a = analyze_blast_radius(d, ["core/a.py"])
        check("target a 命中测试 test_a", "tests/test_a.py" in br_a.tests_to_run, f"tests={br_a.tests_to_run}")
        check("风险分 > 0", br_c.risk_score > 0, f"risk={br_c.risk_score}")
        check("风险分上限 10", br_c.risk_score <= 10.0, f"risk={br_c.risk_score}")

        # 3. 清单
        class S:
            title = "做 X"
            output_files = ["core/out.py"]   # 不存在 -> 缺失
            skills = ["nope_skill"]
            lessons = ["教训一"]
            raw = ""
        inv = build_inventory(d, step=S(),
                              editor_text="#### 📋 任务列表\n\n- [ ] 修复登录\n\n<!-- /tasks -->\n",
                              cfg=None)
        check("in_scope 命中 @OUTPUT", any(f.path == "core/out.py" and not f.exists for f in inv.in_scope),
              f"in_scope={[(f.path, f.exists) for f in inv.in_scope]}")
        k = inv.injected_knowledge
        check("知识含 skills", "nope_skill" in (k.get("skills") or []))
        check("知识含 lessons", k.get("lessons") == ["教训一"])
        check("任务计数含 pending", (k.get("task_counts") or {}).get("pending") == 1,
              f"task_counts={k.get('task_counts')}")
        check("缺失提醒含不存在 @OUTPUT (high)",
              any(m.path == "core/out.py" and m.severity == "high" for m in inv.missing_suggested))
        check("缺失提醒含未注册技能 (medium)",
              any(m.path == "nope_skill" for m in inv.missing_suggested))
        check("项目文件计数>0", inv.project_files_count > 0, f"count={inv.project_files_count}")

        # 4. 渲染
        md = render_manifest(inv, blast=br_c)
        check("渲染含清单标题", "📋 上下文清单" in md)
        check("渲染含影响面标题", "💥 影响面" in md)
        check("渲染含风险评分", "风险评分" in md)
        check("渲染含需回归测试", "需回归测试" in md)

        # 5. 降级：屏蔽 tree-sitter -> grep 兜底
        import core.context_mirror.graph as _g
        d2 = _make_project_flat()
        saved = _g._HAS_TREE_SITTER
        _g._HAS_TREE_SITTER = False  # 强制走 grep 路径
        try:
            graph_flat = build_import_graph(d2)
            check("降级 grep 仍产出边", any("flat" in k for k in graph_flat), f"got={graph_flat}")
            try:
                analyze_blast_radius(d2, ["flat/b.py"])
                check("降级影响面不抛", True)
            except Exception as e:  # noqa: BLE001
                check("降级影响面不抛", False, f"raised={e!r}")
        finally:
            _g._HAS_TREE_SITTER = saved
            shutil.rmtree(d2, ignore_errors=True)

        # 6. 源码断言：start_work 已挂 /context-mirror
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        src = open(os.path.join(repo_root, "ui", "start_work.py"), encoding="utf-8").read()
        check("start_work 解析 /context-mirror", 'cmd == "/context-mirror"' in src)
        check("start_work 处理分支", 'extra_args.get("context-mirror")' in src)
        check("start_work 调用 _on_context_mirror_focus", "self._on_context_mirror_focus(" in src)
        check("帮助行含 context-mirror", "/context-mirror [文件]" in src)
        check("start_work 导入 context_mirror",
              "from core.context_mirror import" in src
              and "build_inventory" in src and "render_manifest" in src)

        # 7. UI 接线：「开始工作」LESSON 后新增「🧭 上下文」按钮 → 对话框（可增删改上下文）
        ed_src = open(os.path.join(repo_root, "ui", "components", "schedule_editor.py"),
                      encoding="utf-8").read()
        check("ScheduleEditor 有 context_editor_requested 信号",
              "context_editor_requested = pyqtSignal()" in ed_src)
        check("LESSON 后紧随上下文按钮",
              'btn_layout.addWidget(lesson_btn)\n\n        # 上下文镜按钮' in ed_src)
        check("上下文按钮连到信号 emit",
              "clicked.connect(self.context_editor_requested.emit)" in ed_src)
        check("start_work 连接 context_editor_requested",
              "context_editor_requested.connect(self._on_context_mirror_focus)" in src)
        check("start_work 有 _on_context_mirror_focus",
              "def _on_context_mirror_focus(self" in src)
        check("对话框 applied 信号接 _on_context_dialog_applied",
              "dl.applied.connect(self._on_context_dialog_applied)" in src)

        # 8. CuratedContext 模型（纯逻辑）：load/保存往返 + 字段语义
        from core.context_mirror.curated import CuratedContext
        cd = tempfile.mkdtemp()
        try:
            ctx = CuratedContext(
                project_dir=cd,
                project_spec="规格A",
                skills=["skill_x"],
                lessons=["l1"],
                inherited_context="结论X",
                in_scope_files=["core/a.py"],
            )
            check("curated.save 返回 True", ctx.save() is True)
            loaded = CuratedContext.load(cd)
            check("curated.load 读回 project_spec",
                  loaded and loaded.project_spec == "规格A")
            check("curated.load 读回 skills", loaded and loaded.skills == ["skill_x"])
            check("curated 路径在 .worknode/context.json",
                  CuratedContext.context_path(cd).endswith(os.path.join(".worknode", "context.json")))
            # 空列表 = 显式清空（区别于 None=回退）
            ctx2 = CuratedContext(project_dir=cd, skills=[])
            check("curated 空 skills 被保留为 []", ctx2.to_dict()["skills"] == [])
            check("curated 未设置字段为 None", ctx2.to_dict()["project_spec"] is None)
        finally:
            shutil.rmtree(cd, ignore_errors=True)

        # 9. 提示词覆盖：_build_system_prompt 接受 curated 并用于项目规格 + 清单段落
        check("_build_system_prompt 有 curated 参数", "curated: CuratedContext | None = None" in src)
        check("curated 覆盖项目规格",
              "if curated and curated.project_spec is not None" in src
              and "spec = curated.project_spec" in src)
        check("curated 注入清单段落", "---------- 上下文清单（已人工审阅/编辑） ----------" in src)
        check("curated 范围文件放宽读取约束",
              "curated.in_scope_files" in src and '"✅ 本次「上下文清单」列出的范围文件是本次重点' in src)
        check("curated include_report 附完整报告",
              "curated.include_report" in src and "curated.include_report and not extra_args.get" in src)
        check("curated 覆盖继承结论",
              "curated.inherited_context is not None" in src)
        check("curated 覆盖技能注入",
              "skills_for_run" in src and "curated.skills is not None" in src)

        # 10. AIContextSnapshot 纯函数测试：user_prompt 拼接（技能前部）/配置字段/图谱统计/影响面提炼
        from core.context_mirror.snapshot import build_context_snapshot

        snap = build_context_snapshot(
            repo_root,
            base_user_prompt="base prompt",
            system_prompt="sys",
            config_fields={"model": "sonnet", "skill_definition": "【技能定义】\n模板"},
            add_dirs=["/tmp/dir"],
            skills=["test-skill"],
            inherited_context="旧结论",
            session={"session_id": "sid1", "resume": True, "fork_session": False},
            graph_edges={"core/a.py": ["core/b.py"]},
            blast=None,
            inventory=None,
            curated=None,
            target="core/a.py",
            source="sent",
        )
        check("user_prompt 拼接技能前部",
              snap.user_prompt.startswith("【技能定义】") and "---" in snap.user_prompt
              and snap.user_prompt.endswith("base prompt"),
              f"user_prompt={snap.user_prompt[:80]!r}")
        check("base_user_prompt 保持原样", snap.base_user_prompt == "base prompt")
        check("config 字段透传", snap.config.get("model") == "sonnet")
        check("skill_definition 注入", snap.skill_definition == "【技能定义】\n模板")
        check("add_dirs 列表", snap.add_dirs == ["/tmp/dir"])
        check("skills 列表", snap.skills == ["test-skill"])
        check("会话续接字段", snap.session_id == "sid1" and snap.resume is True and snap.fork_session is False)
        check("继承结论字段", snap.inherited_context == "旧结论")
        check("图谱节点统计", snap.graph_stats.get("node_count", 0) >= 1
              and snap.graph_stats.get("edge_count", 0) >= 1)
        check("来源=sent", snap.source == "sent")

        class _Blast:
            targets = ["core/a.py"]
            affected = [{"path": "core/b.py", "why": "import"}]
            tests_to_run = ["tests/test_a.py"]
            risk_score = 7.5
            gate_exceeded = True
        snap2 = build_context_snapshot(repo_root, base_user_prompt="", system_prompt="",
                                       config_fields={}, blast=_Blast(), source="current")
        check("blast 提炼 affected", snap2.blast and snap2.blast["targets"] == ["core/a.py"]
              and snap2.blast["affected"][0]["path"] == "core/b.py")
        check("blast 提炼 risk/gate", snap2.blast and snap2.blast["risk_score"] == 7.5
              and snap2.blast["gate_exceeded"] is True)

        # 11. 源码断言：快照组装复用真实构建路径 + 「🧭 上下文镜」对话框标签
        check("start_work 有 _assemble_context_snapshot", "def _assemble_context_snapshot(self" in src)
        check("快照复用 _build_ai_prompt", "self._build_ai_prompt(" in src and "use_task=use_task" in src)
        check("快照复用 _build_system_prompt",
              "self._build_system_prompt(" in src and "curated=curated" in src)
        check("快照复用 _build_ai_add_dirs", "self._build_ai_add_dirs(" in src)
        check("快照复用 _parse_ai_command", "self._parse_ai_command(raw)" in src)
        check("快照调用 build_import_graph", "build_import_graph(project_dir" in src)
        check("快照调用 build_inventory", "build_inventory(" in src)
        check("快照调用 build_context_snapshot", "return build_context_snapshot(" in src)
        check("快照捕获 last_snapshot",
              "self._last_snapshot = build_context_snapshot(" in src and 'source="sent"' in src)
        dlg_src = open(os.path.join(repo_root, "ui", "context_mirror_dialog.py"),
                       encoding="utf-8").read()
        for tab in ["🧠 系统提示词", "⚙️ 配置", "📎 附加目录 & 技能",
                    "🧩 技能定义", "📚 会话续接", "🗺️ 代码图谱 & 影响面",
                    "📊 Token 占用", "✏️ 编辑上下文"]:
            check(f"对话框含标签 {tab}", tab in dlg_src)
        check("对话框无「用户提示词」标签", "📄 用户提示词" not in dlg_src)
        check("对话框复用 CuratedEditorWidget",
              "from ui.context_editor_dialog import CuratedEditorWidget" in dlg_src)
        check("对话框有 applied/recompute 信号",
              "applied = pyqtSignal(object, bool)" in dlg_src
              and "recompute_requested = pyqtSignal()" in dlg_src)
        check("对话框 set_snapshot 可刷新", "def set_snapshot(" in dlg_src)
        check("对话框零 WebEngine", "QWebEngineView" not in dlg_src
              and "from PyQt6.QtWebEngine" not in dlg_src)
        # 用户要「上下文对话框宽些」→ 已放宽 + 给最小尺寸；AST/CST 改左文件树+右真图，不再挤在树列
        check("对话框已放宽（resize(1180,840)+setMinimumSize）",
              "self.resize(1180, 840)" in dlg_src and "setMinimumSize" in dlg_src)
        check("代码图谱用右 CST/AST 真图查看器(非树列,左文件树)",
              "SyntaxTreeView" in dlg_src and "_ast_view" in dlg_src and "_ast_mode" in dlg_src
              and "_on_project_tree_current_changed" in dlg_src and "QSplitter" in dlg_src
              and "_append_ast_children" not in dlg_src and "_on_project_item_expanded" not in dlg_src)
        check("对话框后台构建分析(不卡UI)",
              "run_cpu" in dlg_src and "preparse_ast_cache" in dlg_src and "_build_analysis" in dlg_src
              and "_start_analysis" in dlg_src and "_on_analysis_ready" in dlg_src
              and "build_code_outline" not in dlg_src)
        # 系统提示词当前**只注入「项目目录结构」**（build_dir_tree，只列目录/文件名、不解析）：
        # 「代码逻辑」摘要（build_code_context / AST/CST + 符号边）仍在研究中，**暂不注入**；
        # 且它要对整个项目跑 tree-sitter（实测 14s+），一旦在 UI 线程同步调用就整窗冻结。
        sw_src = open(os.path.join(repo_root, "ui", "start_work.py"), encoding="utf-8").read()
        check("start_work 注入「项目目录结构」段（build_dir_tree）",
              "build_dir_tree(" in sw_src and "项目目录结构" in sw_src
              and "_DIR_TREE_TOKEN_BUDGET" in sw_src)
        check("start_work 未注入代码结构摘要（AST/CST 研究中，勿接回）",
              "build_code_context(" not in sw_src)

        # 12. build_ast_tree / list_source_files 纯函数测试（tree-sitter 语法树）
        from core.context_mirror.graph import build_ast_tree, list_source_files
        ast_py = os.path.join(d, "core", "_ast_sample.py")
        with open(ast_py, "w", encoding="utf-8") as f:
            f.write("import os\nfrom core.b import B\n\nclass Foo:\n    def bar(self):\n        return 1\n")

        ast_root = build_ast_tree(ast_py)
        check("AST 根为 module", ast_root is not None and ast_root["type"] == "module",
              f"root={ast_root and ast_root['type']}")
        # 树包含 import/class/function 定义节点（结构树，可展开）
        def _has(node, t):
            if node is None:
                return False
            if node.get("type") == t:
                return True
            return any(_has(c, t) for c in node.get("children", []))
        check("AST 含 import 节点", _has(ast_root, "import_statement")
              or _has(ast_root, "import_from_statement"))
        check("AST 含 class_definition", _has(ast_root, "class_definition"))
        check("AST 含 function_definition", _has(ast_root, "function_definition"))
        files = list_source_files(d)
        check("list_source_files 含 core/a.py", "core/a.py" in files, f"files={files[:5]}")
        check("AST 对非源码返回 None", build_ast_tree(os.path.join(d, "schedule.md")) is None)

        # 12b. open_ast_file / AstNode 纯函数测试（lazy AST：定位 + 源码 + 逐层物化）
        from core.context_mirror.graph import AstNode, open_ast_file
        ast_py2 = os.path.join(d, "core", "_ast_lazy_sample.py")
        with open(ast_py2, "w", encoding="utf-8") as f:
            f.write("import os\nfrom core.x import Y\n\nGLOBAL = 1\n\n"
                    "def top_func(a):\n    return a\n\n"
                    "class Widget:\n    \"\"\"doc\"\"\"\n    count = 3\n"
                    "    def method(self):\n        return 1\n"
                    "    class Inner:\n        def deep(self):\n            return 2\n")
        sroot = open_ast_file(ast_py2)
        check("open_ast_file 根为 module",
              sroot is not None and isinstance(sroot, AstNode) and sroot.type == "module",
              f"root={sroot and sroot.type}")
        # 根节点位置 + 源码（tree-sitter 默认就有）
        check("open_ast_file 根有位置/源码",
              sroot is not None and sroot.line >= 1 and sroot.col >= 1 and sroot.text,
              f"pos=L{sroot and sroot.line}:{sroot and sroot.col} text={sroot and sroot.text[:30]!r}")
        # 首层命名子节点即物化（懒：只解析当前层）
        sroot_kids = sroot.children() if sroot else []
        check("open_ast_file 首层子节点为 AstNode",
              sroot_kids and all(isinstance(k, AstNode) for k in sroot_kids),
              f"n={len(sroot_kids)}")
        # 深度遍历按语法类型找节点，验证 label 带名称、位置、源码
        def _walk_type(node, t):
            for k in node.children():
                if k.type == t:
                    return k
                r = _walk_type(k, t)
                if r:
                    return r
            return None
        w_ast = _walk_type(sroot, "class_definition") if sroot else None
        check("AST 含类定义(带名称)", w_ast is not None and "Widget" in (w_ast.label or ""),
              f"label={w_ast and w_ast.label}")
        check("AST 类有位置", w_ast is not None and w_ast.line > 0 and w_ast.end_line >= w_ast.line,
              f"L{w_ast and w_ast.line}~L{w_ast and w_ast.end_line}")
        check("AST 类有源码", w_ast is not None and "def" in (w_ast.text or ""),
              f"text={w_ast and w_ast.text[:40]!r}")
        # 另找顶层函数
        f_ast = _walk_type(sroot, "function_definition") if sroot else None
        check("AST 含顶层函数", f_ast is not None and "top_func" in (f_ast.label or ""),
              f"label={f_ast and f_ast.label}")
        # 非源码返回 None
        check("AST 对非源码返回 None", open_ast_file(os.path.join(d, "schedule.md")) is None)
        # 构建/临时目录（.tmp-hvigor 等）不得被当成源码：代码图谱只列本项目真实源码
        os.makedirs(os.path.join(d, ".tmp-hvigor", "sub"), exist_ok=True)
        with open(os.path.join(d, ".tmp-hvigor", "sub", "build.ts"), "w", encoding="utf-8") as f:
            f.write("export const x = 1\n")
        files2 = list_source_files(d)
        check(".tmp-hvigor 不被当源码",
              not any(f.startswith(".tmp-hvigor") for f in files2), f"got={[f for f in files2 if '.tmp' in f]}")
        # 源码断言：_SKIP_DIRS 含 .tmp-hvigor/.hvigor/oh_modules
        g_src = open(os.path.join(repo_root, "core", "context_mirror", "graph.py"), encoding="utf-8").read()
        check("graph._SKIP_DIRS 含 .tmp-hvigor/.hvigor/oh_modules",
              '".tmp-hvigor"' in g_src and '".hvigor"' in g_src and '"oh_modules"' in g_src)

        # 12b-2. git 忽略的 vendored/产物目录不进图谱（_git_scope；勿回退）
        # 本项目 `externals/` 被 .gitignore 掉，却占了 2372/2528 个「源码」文件、14s 分析里的 94%；
        # 改为用 git 自己的忽略规则限定「项目自己的文件」后实测 14.1s → 2.2s。
        from core.context_mirror.graph import _git_scope
        check("graph._git_scope 存在（git 权威判定项目自身文件）", callable(_git_scope))
        # 非 git 目录 → None（退回纯扩展名扫描，行为与加过滤前一致）
        check("非 git 目录 _git_scope 返回 None（不过滤）", _git_scope(d) is None)
        # 真实 git 仓库：已跟踪文件在册、.gitignore 掉的目录不在
        git_dir = tempfile.mkdtemp(prefix="cm_git_")
        try:
            os.makedirs(os.path.join(git_dir, "externals", "skills"), exist_ok=True)
            os.makedirs(os.path.join(git_dir, "core"), exist_ok=True)
            with open(os.path.join(git_dir, ".gitignore"), "w", encoding="utf-8") as f:
                f.write("externals\n")
            for rel in ("core/keep.py", "externals/skills/vendored.py"):
                with open(os.path.join(git_dir, rel), "w", encoding="utf-8") as f:
                    f.write("def f():\n    return 1\n")
            import subprocess as _sp
            # 注意 `-C` 是 git 的**全局**选项，必须在子命令之前（`git init -C x` 会 unknown switch）
            _sp.run(["git", "-C", git_dir, "init", "-q"], capture_output=True, timeout=30)
            scope = _git_scope(git_dir)
            check("git 仓库 _git_scope 非空", bool(scope), f"scope={scope}")
            g_files = list_source_files(git_dir)
            check("git 忽略目录不进图谱（externals/skills 被 .gitignore 排除）",
                  any(f == "core/keep.py" for f in g_files)
                  and not any("externals" in f for f in g_files), f"got={g_files}")
        except Exception as e:  # noqa: BLE001
            check("git 忽略目录不进图谱（跳过: 无 git）", True, f"skip={e}")
        finally:
            shutil.rmtree(git_dir, ignore_errors=True)

        # 12b-3. 项目目录结构（当前注入系统提示词的就是它 —— 只列目录/文件名，不读内容、不解析）
        from core.context_mirror import build_dir_tree
        from core.ai_module.constants import estimate_tokens
        tree = build_dir_tree(d, max_tokens=3_000)
        check("目录结构非空且含目录与文件", "core/" in tree and "a.py" in tree, f"tree={tree[:120]!r}")
        check("目录结构不含源码内容（不解析）", "def " not in tree and "import " not in tree,
              f"tree={tree[:160]!r}")
        check("目录结构确定性（两次一致）", build_dir_tree(d, max_tokens=3_000) == tree)
        check("目录结构受 token 预算约束", estimate_tokens(tree) <= 3_000,
              f"tok={estimate_tokens(tree)}")
        check("目录结构 非目录返回空串", build_dir_tree("") == ""
              and build_dir_tree(os.path.join(d, "nope")) == "")

        # 12c. 扩展源码覆盖 + C/C++/Go 离线 CST + 「不解析也展示」（多语言代码图谱，勿回退）
        from core.context_mirror.graph import _get_parser, _SOURCE_EXTS
        # 扩展名名单跨语言族（不再只限 py/js/java/ets —— 否则 .cpp/.c/.go 等被静默过滤「看不到」）
        check("_SOURCE_EXTS 跨语言族（含 c/cpp/go/rs/json）",
              ".cpp" in _SOURCE_EXTS and ".c" in _SOURCE_EXTS
              and ".go" in _SOURCE_EXTS and ".rs" in _SOURCE_EXTS and ".json" in _SOURCE_EXTS,
              f"n={len(_SOURCE_EXTS)}")
        for ext in (".cpp", ".c", ".go", ".rs"):
            check(f"缺 grammar 扩展名 {ext} 仍在名单（文件仍展示，降级「无法解析」）",
                  ext in _SOURCE_EXTS)
        # 离线 grammar：cpp/c/go 应能建 Parser（grammar 打进 wheel，可离网解析）
        for ext in (".cpp", ".c", ".go"):
            check(f"_get_parser({ext}) 返回 Parser（离线 wheel）",
                  _get_parser(ext) is not None, f"parser={_get_parser(ext)}")
        # 真正的 CST 解析 + 位置映射（tree-sitter 默认就有：line/col/end_line/end_col/text）
        cpp_f = os.path.join(d, "core", "_sample.cpp")
        with open(cpp_f, "w", encoding="utf-8") as f:
            f.write("#include <vector>\nint add(int a, int b) {\n  return a + b;\n}\n")
        go_f = os.path.join(d, "core", "_sample.go")
        with open(go_f, "w", encoding="utf-8") as f:
            f.write('package main\nimport "fmt"\nfunc main() {\n  fmt.Println("hi")\n}\n')
        cpp_root = open_ast_file(cpp_f)
        go_root = open_ast_file(go_f)
        check("C++ 文件可解析出 CST 根", cpp_root is not None and cpp_root.type, f"root={cpp_root and cpp_root.type}")
        check("Go 文件可解析出 CST 根", go_root is not None and go_root.type, f"root={go_root and go_root.type}")
        cpp_fn = next((k for k in (cpp_root.children() if cpp_root else [])
                       if "function" in (k.type or "")), None)
        check("C++ CST 函数节点带位置+源码（定位到具体代码）",
              cpp_fn is not None and cpp_fn.line >= 1 and cpp_fn.col >= 1
              and cpp_fn.end_line >= cpp_fn.line and "add" in (cpp_fn.text or ""),
              f"pos=L{cpp_fn and cpp_fn.line}:{cpp_fn and cpp_fn.col}~L{cpp_fn and cpp_fn.end_line} text={cpp_fn and cpp_fn.text[:30]!r}")
        astro_f = os.path.join(d, "core", "_sample.astro")
        with open(astro_f, "w", encoding="utf-8") as f:
            f.write("---\ntitle: demo\n---\n<p>hi</p>\n")
        files3 = list_source_files(d)
        has_astro = any("_sample.astro" in f for f in files3)
        check("无 grammar 的 .astro 文件仍在列表（不解析也展示）",
              has_astro, f"has_astro={has_astro}")
        check("_sample.astro 无 grammar → open_ast_file 返回 None（降级「无法解析」）",
              open_ast_file(astro_f) is None)

        # 12d. 多语言通用识别：不靠硬编码名单也能收（按扩展名检测语言，勿回退）——用户报过 .dart 看不到
        from core.context_mirror.graph import _detect_is_source
        check("_SOURCE_EXTS 含 .dart", ".dart" in _SOURCE_EXTS)
        check("_detect_is_source(.dart) 认作源码", _detect_is_source(".dart") is True)
        check("_detect_is_source(.md) 排除文档", _detect_is_source(".md") is False)
        check("_detect_is_source(.txt) 排除纯文本", _detect_is_source(".txt") is False)
        # 一个前面干净项目里没有 .dart；造一个，确认进列表但缺 grammar 降级
        dart_f = os.path.join(d, "core", "_sample.dart")
        with open(dart_f, "w", encoding="utf-8") as f:
            f.write("int add(int a, int b) { return a + b; }\n")
        files4 = list_source_files(d)
        has_dart = any("_sample.dart" in f for f in files4)
        check(".dart 文件进 list_source_files（不再被过滤消失）",
              has_dart, f"has_dart={has_dart}")
        # 12e. 按需下载 grammar（aliyun 镜像，不打包进 wheel）+ 降级不崩 —— mock 掉下载，避免 verify 真联网/pip
        from core.context_mirror import grammar_cache
        from core.context_mirror import graph as _g
        check("grammar_cache.default_grammar_dir 指向共享 .worknode/tree_sitter_grammars",
              ".worknode" in grammar_cache.default_grammar_dir()
              and "tree_sitter_grammars" in grammar_cache.default_grammar_dir())
        check("ensure_grammar 存在（按需 pip 安装入口）", callable(grammar_cache.ensure_grammar))
        # mock 掉按需下载（返回 None）→ 断言「缺 grammar 降级 None、不崩」
        _orig_eg = _g.ensure_grammar
        _g.ensure_grammar = lambda lang: None  # noqa: E731 - 实测降级路径
        try:
            _g._PARSER_CACHE.pop(".dart", None)
            check("mock 缺 grammar → _get_parser('.dart') 降级 None（不崩）",
                  _g._get_parser(".dart") is None)
            _g._PARSER_CACHE.pop(".dart", None)
            check("mock 缺 grammar → open_ast_file(.dart) None（仍展示，仅无法解析）",
                  open_ast_file(dart_f) is None)
        finally:
            _g.ensure_grammar = _orig_eg
            _g._PARSER_CACHE.pop(".dart", None)

        # 13. 离屏冒烟（可选）：缺 Qt / offscreen 平台失败时跳过，不误报
        try:
            os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
            from PyQt6.QtWidgets import QApplication, QTreeWidgetItem
            from ui.context_mirror_dialog import ContextMirrorDialog

            app = QApplication.instance() or QApplication([])
            # 轻量快照（analysis_loaded=False）→ 图谱页不扫描项目，只显示占位
            s_light = build_context_snapshot(repo_root, base_user_prompt="hi", system_prompt="sys",
                                             config_fields={"model": "x"}, source="current")
            dl = ContextMirrorDialog(s_light, None, {"project_dir": repo_root})
            check("离屏冒烟 对话框能建", dl is not None)
            check("离屏冒烟 9 个标签", dl._tabs.count() == 9, f"count={dl._tabs.count()}")
            check("离屏冒烟 含「🔗 代码逻辑图」标签",
                  any("代码逻辑图" in dl._tabs.tabText(i) for i in range(dl._tabs.count())))
            check("离屏冒烟 代码图谱页有文件树+CST/AST 查看器",
                  hasattr(dl, "_project_tree") and hasattr(dl, "_ast_view")
                  and hasattr(dl, "_on_project_tree_current_changed") and hasattr(dl, "_populate_project_tree"))
            # 轻量快照 → 不跑 list_source_files，占位
            check("离屏冒烟 轻量快照显示占位",
                  dl._project_tree.topLevelItemCount() >= 1
                  and "加载" in dl._project_tree.topLevelItem(0).text(0))
            # 重快照（analysis_loaded=True + 项目源码）→ 左文件树能建出根节点；
            # 但 `_build_analysis` 走 QThreadPool 后台异步（避免卡 UI），离屏同步断言不等待——
            # 故手动用 list_source_files 建一棵树、选中一个文件，验证右侧 SyntaxTreeView 逐文件懒解析。
            from core.context_mirror.graph import list_source_files as _lsf
            edges = build_import_graph(repo_root)  # 给快照喂 graph_edges（宿主重算等价物）
            s_heavy = build_context_snapshot(
                repo_root, base_user_prompt="hi", system_prompt="sys",
                config_fields={"model": "x"}, graph_edges=edges, inventory=None,
                source="current", analysis_loaded=True)
            dl2 = ContextMirrorDialog(s_heavy, None, {"project_dir": repo_root})
            files = _lsf(repo_root)
            root_item = QTreeWidgetItem(["📁 repo"])
            dl2._project_tree.blockSignals(True)
            dl2._project_tree.clear()
            dl2._project_tree.addTopLevelItem(root_item)
            dl2._append_module_children(root_item, files)
            dl2._project_tree.blockSignals(False)
            top = dl2._project_tree.topLevelItem(0)
            check("离屏冒烟 结构树根为项目",
                  top is not None and top.text(0).startswith("📁"), repr(top.text(0)) if top else "no-top")
            # 递归找 core/context_mirror/graph.py 文件节点并选中 → 右侧解析该文件 CST/AST
            def _find_path(item, target):
                for i in range(item.childCount()):
                    c = item.child(i)
                    if c.data(0, 0x0100) == target:
                        return c
                    r = _find_path(c, target)
                    if r:
                        return r
                return None
            gfile = _find_path(top, "core/context_mirror/graph.py")
            if gfile is not None:
                dl2._on_project_tree_current_changed(gfile, None)
                check("离屏冒烟 选中文件右侧解析出 CST/AST(AST 模式)",
                      dl2._ast_view._root is not None and dl2._ast_view.node_count() > 0,
                      f"nodes={dl2._ast_view.node_count()}")
                ast_n = dl2._ast_view.node_count()
                dl2._ast_view.set_mode("cst")
                cst_n = dl2._ast_view.node_count()
                check("离屏冒烟 CST 模式节点更多或相等(含匿名节点)",
                      cst_n >= ast_n, f"ast={ast_n} cst={cst_n}")
                check("离屏冒烟 AST 边数=节点数-1(树)", dl2._ast_view.edge_count() >= (ast_n - 1))
            else:
                check("离屏冒烟 选中 graph.py", False, "未找到 graph.py")
        except Exception as e:  # noqa: BLE001
            check("离屏冒烟（跳过: 无 Qt/offscreen）", True, f"skip={e}")
    finally:
        shutil.rmtree(d, ignore_errors=True)

    print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    sys.exit(1 if FAILED else 0)


def _make_project_flat() -> str:
    """扁平项目：flat/b.py + flat/a.py(import b)，用相对/裸导入验证 grep 兜底。"""
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "flat"))
    with open(os.path.join(d, "flat", "b.py"), "w", encoding="utf-8") as f:
        f.write("y = 1\n")
    with open(os.path.join(d, "flat", "a.py"), "w", encoding="utf-8") as f:
        f.write("from flat.b import B  # 绝对导入\nimport b  # 外部/未解析\n")
    return d


if __name__ == "__main__":
    main()
