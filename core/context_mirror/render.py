"""把 ContextManifest / BlastRadiusReport 渲染成 Markdown（供 AI 输出面板展示）。"""

from __future__ import annotations


def render_manifest(ctx_manifest, blast=None, *, for_ai=False) -> str:
    """渲染上下文清单 + 可选影响面到 Markdown 字符串。"""
    lines: list[str] = []

    lines.append("## 📋 上下文清单（Context Mirror）")
    lines.append(f"- 项目: `{ctx_manifest.project_dir}`")
    lines.append(f"- 生成于: {ctx_manifest.generated_at}")
    if ctx_manifest.task_title:
        lines.append(f"- 任务: {ctx_manifest.task_title}")
    lines.append(
        f"- 项目源码: {ctx_manifest.project_files_count} 个文件 · "
        + " ".join(f"`{ext}`×{n}" for ext, n in ctx_manifest.lang_counts.items())
        or "- 项目源码: 0 个源码文件"
    )

    # AI 将拥有的项目知识
    knowledge: dict = ctx_manifest.injected_knowledge or {}
    lines.append("\n### 🧠 AI 将拥有的项目知识")
    if knowledge.get("model"):
        lines.append(f"- 模型: `{knowledge['model']}`")
    lines.append(
        f"- 项目规格: " + (f"有（{knowledge.get('project_spec_chars', 0)} 字符）" if knowledge.get("has_project_spec") else "**无**")
    )
    skills = knowledge.get("skills") or []
    lines.append(f"- 技能: " + (", ".join(f"`{s}`" for s in skills) if skills else "无"))
    if not for_ai:
        lessons = knowledge.get("lessons") or []
        lines.append(f"- 本地教训/经验（不发送给 AI）: " + (f"{len(lessons)} 条" if lessons else "无"))
    task_counts = knowledge.get("task_counts") or {}
    if task_counts:
        tasks_str = " · ".join(f"{k} {v}" for k, v in task_counts.items())
        lines.append(f"- 任务: {tasks_str}")
    else:
        lines.append("- 任务: 无")
    lines.append(f"- 继承结论: " + ("有（新会话将携带旧结论）" if knowledge.get("has_inherited_context") else "无"))

    if ctx_manifest.in_scope:
        lines.append("\n### 🎯 本次范围内文件")
        for f in ctx_manifest.in_scope:
            mark = "✅" if f.exists else "⚠️ 不存在"
            lines.append(f"- `{f.path}` — {f.reason} ({mark})")

    if ctx_manifest.missing_suggested:
        lines.append("\n### ⚠️ 可能缺失但相关的文件/技能")
        for m in ctx_manifest.missing_suggested:
            sev = {"high": "高", "medium": "中"}.get(m.severity, "中")
            lines.append(f"- `{m.path}` — {m.reason}（严重度: {sev}）")

    # —— 影响面 ——
    if blast is not None:
        lines.append("\n## 💥 影响面（Blast Radius）")
        lines.append("- 目标: " + ", ".join(f"`{t}`" for t in (blast.targets or [])))
        if blast.affected:
            lines.append(f"- 将受影响: {len(blast.affected)} 个文件")
            for a in blast.affected:
                lines.append(f"  - `{a.get('path')}` — {a.get('why')}")
        else:
            lines.append("- 将受影响: 无直接 import 依赖")
        if blast.tests_to_run:
            lines.append(f"- 需回归测试: {len(blast.tests_to_run)} 个")
            for t in blast.tests_to_run:
                lines.append(f"  - `{t}`")
        else:
            lines.append("- 需回归测试: 无命中测试文件")
        lines.append(f"- 风险评分: **{blast.risk_score}/10**")
        if blast.gate_exceeded:
            lines.append("  > ⚠️ 风险 > 6.0，建议先人工确认影响面再改。")

    return "\n".join(lines) + "\n"
