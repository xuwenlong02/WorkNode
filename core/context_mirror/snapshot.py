"""完整上下文载荷快照（AIContextSnapshot）—— 一次 AI 调用真正喂给模型的全部内容。

纯逻辑、零 Qt / WebEngine。把「提示词层 + 配置层 + tree-sitter 图谱/影响面 + 清单/人工编辑」
一次全部结构化抓出来，供 ``ui/context_mirror_dialog.py`` 分标签展示（透明的「上下文镜」）。

**和 inventory.py 的区别**：inventory 只覆盖「用户手工设置/自动推导的**知识**」；
snapshot 覆盖**每一次运行实际构造/传入的每一层**（最终 user_prompt 含技能定义、
system_prompt、完整 ClaudeConfig 字段、add_dirs、会话续接、以及 tree-sitter 分析结果）。

``build_context_snapshot`` 是**纯函数**：接收已由 start_work.py 用真实构建方法
算好的字符串/字段填充，保证「所见即所发」，且可单独单测。
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field, asdict
from datetime import datetime

from .inventory import ContextManifest
from .curated import CuratedContext
from core.ai_module.constants import DEFAULT_CONTEXT_WINDOW, DEFAULT_AUTO_HANDOFF_TOKENS


# —— 「上下文各段 token 占用」拆分 ——
# 《上下文镜》「📊 Token 占用」标签页：把真正喂给模型的字符串按「段标题行」切段，
# 各段实测估算 token 数（段与段不重叠），另加两条明确的「估算」行。
# 只对 _build_system_prompt / _build_ai_prompt 产出的固定标题行切，无段界时退化为单段。
_SYSTEM_SEC_RE = re.compile(r"^---+[^\n]*---+\s*$", re.MULTILINE)   # --- 段名 --- / ---------- 段名 ----------
_USER_SEC_RE = re.compile(r"^#{2,4}[^\n]*$", re.MULTILINE)          # ## 标题 / #### 标题
_SECTION_COLOR_CYCLE = [
    "#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F", "#EDC948",
    "#AF7AA1", "#FF9DA7", "#9C755F", "#BAB0AC", "#86BCB6", "#D37295",
]
_ESTIMATE_COLOR = "#8A8A9A"   # 估算段统一灰色

# —— 「上下文各段 token 占用」来源标注 ——
# 按清洗后的段名前缀映射来源文件/载体（_clean_section_label 已把 --- / ## 剥掉）；
# 未命中或 key 为 tools/mcp 估算段则走特判/回退空串（UI 显示「—」）。
_SECTION_NOTES: list[tuple[str, str]] = [
    ("继承自上一会话的结论", ".worknode/inherited_context.md"),
    ("项目信息", "项目目录元数据"),
    ("知识库（优先查询）", "settings.json 的 knowledge/skill/lesson 路径"),
    ("项目规格", "<项目>/.worknode/context.json 或每项目 AI 配置"),
    ("上下文清单", "<项目>/.worknode/context.json 或自动推导"),
    ("行为约束", "内置固定内容"),
    ("用户交互", "内置固定内容"),
    ("当前任务步骤", "<项目>/.worknode/schedule.md 当前步骤"),
    ("任务列表", "<项目>/.worknode/schedule.md 任务章节"),
    (
        "用户已确认的待确认卡片",
        "<项目>/.worknode/pending_questions.json 里用户已确认、尚未提交的答复"
        "（一次性注入，发出后标记 consumed）",
    ),
    ("用户请求", "用户输入"),
    ("针对上述任务的补充要求", "用户输入"),
    ("技能定义", "技能库 <skill>/SKILL.md"),
    (
        "内建 MCP 使用注意事项",
        "config/mcp_prompt_defaults.yaml + 每项目 AI 配置「MCP」页覆写"
        "（user 的提示词作为 confirm 工具描述，不在此段）",
    ),
    ("项目目录结构", "自动生成（`build_dir_tree`，仅目录与源码文件名）"),
    ("会话续接", "有效消息链估算；最终输入由 CLI 管理"),
]


def _section_note(label: str, key: str = "") -> str:
    """按段名/键前缀返回来源备注；工具/MCP 估算段特判。"""
    if key == "tools":
        return "工具定义：已知 Schema 文本估算，未知部分另行标注"
    if key == "mcp":
        return "user / hypium 进程内 / AskUserQuestion / 配置的 mcp_servers"
    for prefix, note in _SECTION_NOTES:
        if label.startswith(prefix):
            return note
    return ""


def _clean_section_label(line: str) -> str:
    """把「--- 项目信息 ---」/「---------- 项目规格... ----------」/「## 当前任务步骤」清洗成段名。"""
    label = re.sub(r"^\s*-+\s*", "", line)
    label = re.sub(r"\s*-+\s*$", "", label)
    label = re.sub(r"^\s*#{1,4}\s*", "", label)
    return label.strip() or "（段）"


def split_markdown_sections(text: str, header_re: "re.Pattern[str]") -> list[tuple[str, str]]:
    """把文本按「独立标题行」切成 ``[(段名, 正文)]``，段与段不重叠。

    标题行本身作段名（清洗后），标题行之后、下一个标题行之前为正文；
    无任何标题行时退化为 ``[("全文", text)]``。
    """
    if not text or not text.strip():
        return []
    lines = text.splitlines()
    heads = [i for i, ln in enumerate(lines) if header_re.match(ln)]
    if not heads:
        return [("全文", text)]
    out: list[tuple[str, str]] = []
    for k, start in enumerate(heads):
        end = heads[k + 1] if k + 1 < len(heads) else len(lines)
        body = "\n".join(lines[start + 1:end]).strip()
        out.append((_clean_section_label(lines[start]), body))
    return out


def _estimate_session_tokens(project_dir: str, session_id: str) -> int:
    """按有效消息链内容估算，不使用文件字节数。"""
    from core.ai_module.session_handoff import session_estimate
    return session_estimate(project_dir, session_id)['tokens']



@dataclass
class AIContextSnapshot:
    """一次 AI 调用的完整上下文载荷。"""

    project_dir: str = ""
    generated_at: str = ""

    # —— 提示词层 ——
    base_user_prompt: str = ""       # _build_ai_prompt 输出（尚未含技能定义）
    skill_definition: str = ""       # get_skill_registry().build_prompt(skills) 输出
    user_prompt: str = ""            # 最终 = skill_definition + '\n\n---\n\n' + base_user_prompt（技能非空时）
    system_prompt: str = ""          # _build_system_prompt 输出

    # —— 配置层 ——
    config: dict = field(default_factory=dict)   # model/allow(_disallow)ed_tools/max_turns/permission 等
    add_dirs: list[str] = field(default_factory=list)
    skills: list[str] = field(default_factory=list)
    context_window: int = DEFAULT_CONTEXT_WINDOW  # 「📊 Token 占用」横条比例分母（模型上下文窗口）

    # —— 会话续接 ——
    session_id: str = ""
    resume: bool = False
    fork_session: bool = False
    inherited_context: str = ""
    # 历史展示与 token 估算分离，展示可能截短，不作为输入占用依据。
    session_full_text: str = ""
    session_message_count: int = 0
    # 有效消息链去重后的文本估算；不含 JSON 元数据与二进制负载。
    session_estimated_tokens: int = 0
    session_estimate_details: dict = field(default_factory=dict)

    # —— tree-sitter / 影响面（未进提示词，但属「分析结果」）——
    graph_edges: dict[str, list[str]] = field(default_factory=dict)  # file -> [imported]，cap 200
    graph_stats: dict = field(default_factory=dict)                  # node_count/edge_count/lang_counts
    blast: dict | None = None                                        # targets/affected/tests/risk/gate

    # —— 清单 / 人工编辑 ——
    inventory: ContextManifest | None = None
    curated: CuratedContext | None = None

    # 供 UI 顶栏标注：数据来自「刚发送」还是「当前状态重新计算」
    source: str = "current"  # "sent" | "current"
    target: str = ""         # 影响面目标（空=未指定）

    # tree-sitter 图谱/影响面/清单是否已分析。打开对话框默认**不**跑这些重分析
    #（只需 prompt/config/会话等字符串，快），由用户点「加载」才算，否则大项目点击秒级卡顿。
    analysis_loaded: bool = False

    # ———— 派生 ——
    def token_counts(self) -> dict[str, int]:
        """各层 token 估算（给 UI 顶栏直观展示「这次会花多少」）。"""
        from .render import render_manifest
        from core.ai_module.constants import estimate_tokens

        inv = self.inventory
        report = render_manifest(inv, blast=None) if inv is not None else ""
        # 会话接续按有效消息链估算，与是否加载显示文本无关。
        sess_tok = 0
        if self.resume or self.fork_session:
            sess_tok = self.session_estimated_tokens
        return {
            "user_prompt": estimate_tokens(self.user_prompt),
            "system_prompt": estimate_tokens(self.system_prompt),
            "skill_definition": estimate_tokens(self.skill_definition),
            "inventory_report": estimate_tokens(report),
            "session_continue": sess_tok,
        }

    def context_breakdown(self) -> list[dict]:
        """上下文各段 token 占用（非重叠，实测估算 + 明确的估算行）。

        返回排序后的 ``[{key, label, tokens, color, estimated}]``：
        真实字符串（系统提示词子段 / 技能定义 / 用户提示词子段）逐段实测估算；
        内置 MCP 按本地描述和 schema 估算；CLI 和外部工具缺失定义时标为未知。
        估算行标 ``estimated=True``。段色固定功能色（不随主题），估算段统一灰色。
        """
        from core.ai_module.constants import estimate_tokens

        rows: list[dict] = []
        ci = 0

        def _push(key: str, label: str, tokens: int, *, estimated: bool = False) -> None:
            nonlocal ci
            color = _ESTIMATE_COLOR if estimated else _SECTION_COLOR_CYCLE[ci % len(_SECTION_COLOR_CYCLE)]
            ci += 1
            rows.append({
                "key": key, "label": label, "tokens": max(0, int(tokens)),
                "color": color, "estimated": bool(estimated),
                "note": _section_note(label, key),
            })

        # 系统提示词：按段标题行拆成真实子段
        for label, body in split_markdown_sections(self.system_prompt, _SYSTEM_SEC_RE):
            _push(f"sys:{label}", label, estimate_tokens(body))
        # 用户提示词：技能定义 + 基础任务子段
        if self.skill_definition:
            _push("usr:skills", "技能定义", estimate_tokens(self.skill_definition))
        for label, body in split_markdown_sections(self.base_user_prompt, _USER_SEC_RE):
            _push(f"usr:{label}", label, estimate_tokens(body))

        # 历史内容估算与最近请求用量分别展示；请求用量仅供参考，不累加。
        if (self.resume or self.fork_session) and self.session_id:
            _push("sess:full", "会话接续（有效历史估算）", self.session_estimated_tokens, estimated=True)
            details = self.session_estimate_details
            rows[-1]['note'] = details.get('note', '未取得有效历史估算，不以展示文本长度替代')
            rows[-1]['unknown'] = not bool(self.session_estimated_tokens)
            rows[-1]['partial'] = bool(details.get('partial'))
            if details.get('last_request_tokens'):
                _push('sess:request', '上次模型请求输入（参考，不叠加）', details['last_request_tokens'], estimated=False)
                rows[-1].update(included=False, note='API 报告 input + cache_read + cache_creation；含当次历史/系统/工具，不是纯会话历史，也不是下次请求预测')
        from .tool_estimates import tool_rows
        rows.extend(tool_rows(self.config or {}, self.project_dir))

        # Planning margins, not measured confidence intervals or billing predictions.
        import math
        for row in rows:
            if row.get('unknown') or not row.get('included', True):
                continue
            history = row['key'] == 'sess:full'
            low, high = (0.65, 1.5) if history else (0.75, 1.35)
            row['range_min'] = math.floor(row['tokens'] * low)
            row['range_max'] = None if row.get('partial') else math.ceil(row['tokens'] * high)
            row['estimated'] = True
            margin = '历史 ×0.65–1.50，假设下次未再次压缩' if history else '文本/schema ×0.75–1.35，假设内容及挂载不变'
            row['note'] += '；规划范围：' + margin + '，非统计置信区间'
            if row.get('partial'):
                row['note'] += '；历史不完整，上限未知'

        threshold = (self.config or {}).get('auto_handoff_tokens', DEFAULT_AUTO_HANDOFF_TOKENS)
        measured = self.session_estimate_details.get('last_request_tokens') or self.session_estimated_tokens
        if self.resume and not self.fork_session and threshold > 0 and measured >= threshold:
            for row in rows:
                if row['key'] == 'sess:full':
                    row.update(included=False, label='当前历史（自动交接前，参考不叠加）')
            rows.append(dict(key='sess:auto_handoff', label='自动交接摘要（尚未生成，预算上限）',
                             tokens=6000, color=_ESTIMATE_COLOR, estimated=True,
                             range_min=0, range_max=6000,
                             note='发送前围绕当前请求生成摘要后开启新会话；0–6,000 是预算范围，非已生成摘要的实测值。'
                                  '摘要生成另有模型用量；失败或超时将保留原会话并继续发送，届时仍包含原历史。'))
        return rows

    def to_dict(self) -> dict:
        """JSON 友好（含调用方约定的非 dataclass 字段展开）。"""
        d = asdict(self)
        if self.inventory is not None:
            d["inventory"] = {
                "project_files_count": self.inventory.project_files_count,
                "lang_counts": self.inventory.lang_counts,
                "in_scope": [f.path for f in self.inventory.in_scope],
                "missing": [m.path for m in self.inventory.missing_suggested],
                "injected_knowledge": self.inventory.injected_knowledge,
            }
        return d

    def short_summary(self) -> str:
        """一行摘要：给对话框标题/状态栏。"""
        t = self.token_counts()
        s = (
            f"user {t['user_prompt']} tok · system {t['system_prompt']} tok · "
            f"技能 {len(self.skills)} 个"
        )
        if t.get("session_continue"):
            s += f" · 续接 {t['session_continue']} tok"
        s += f" · 节点 {self.graph_stats.get('node_count', 0)} 边 {self.graph_stats.get('edge_count', 0)}"
        return s


def _graph_stats(graph_edges: dict[str, list[str]]) -> dict:
    """由边表统计节点/边/语言。"""
    if not graph_edges:
        return {"node_count": 0, "edge_count": 0, "lang_counts": {}}
    lang_counts: dict[str, int] = {}
    for f in graph_edges:
        ext = os.path.splitext(f)[1].lower() or "(none)"
        lang_counts[ext] = lang_counts.get(ext, 0) + 1
    nodes = set(graph_edges)
    edges = 0
    for lst in graph_edges.values():
        nodes.update(lst)
        edges += len(lst)
    return {"node_count": len(nodes), "edge_count": edges,
            "lang_counts": {k: v for k, v in sorted(lang_counts.items())}}


def _blast_dict(report) -> dict | None:
    """把 BlastRadiusReport 提炼成可展示 dict；None 输入返回 None。"""
    if report is None:
        return None
    return {
        "targets": list(getattr(report, "targets", []) or []),
        "affected": [{"path": a.get("path"), "why": a.get("why")} for a in (report.affected or [])],
        "tests_to_run": list(getattr(report, "tests_to_run", []) or []),
        "risk_score": getattr(report, "risk_score", 0.0),
        "gate_exceeded": getattr(report, "gate_exceeded", False),
    }


def build_context_snapshot(
    project_dir: str,
    *,
    base_user_prompt: str,
    system_prompt: str,
    config_fields: dict,
    add_dirs: list[str] | None = None,
    skills: list[str] | None = None,
    inherited_context: str = "",
    session: dict | None = None,
    graph_edges: dict[str, list[str]] | None = None,
    blast=None,
    inventory: ContextManifest | None = None,
    curated: CuratedContext | None = None,
    target: str = "",
    source: str = "current",
    analysis_loaded: bool = False,
) -> AIContextSnapshot:
    """纯函数：由已算好的各层内容组装完整快照。

    - ``base_user_prompt``：``_build_ai_prompt`` 输出（未含技能定义）。
    - ``skill_definition``：从 ``config_fields["skill_definition"]`` 取；非空则拼 front 段。
    - ``config_fields``：模型/工具/权限/预算等（见 ``AIContextSnapshot.config``）。
    - ``session``：``{"session_id","resume","fork_session"}``。
    - ``graph_edges``：``build_import_graph`` 前向边（内部 cap 200 条）。
    """
    skills = list(skills or [])
    skill_def = (config_fields or {}).get("skill_definition", "") or ""
    if skill_def and base_user_prompt:
        user_prompt = f"{skill_def}\n\n---\n\n{base_user_prompt}"
    else:
        user_prompt = base_user_prompt or ""

    edges = graph_edges or {}
    capped: dict[str, list[str]] = {}
    total = 0
    for k, lst in edges.items():
        capped[k] = list(lst)
        total += len(lst)
        if total >= 200:
            break
    if total >= 200 or sum(len(v) for v in edges.values()) > 200:
        capped["<_truncated_>"] = []  # 标注截断

    s = session or {}
    # 有界读取有效历史；读取结果按文件修改时间和大小缓存。
    sess_est = 0
    sess_details = {}
    if (s.get("resume") or s.get("fork_session")) and (s.get("session_id") or ""):
        from core.ai_module.session_handoff import session_estimate
        sess_details = session_estimate(project_dir, s.get("session_id", ""))
        sess_est = sess_details["tokens"]
    return AIContextSnapshot(
        project_dir=project_dir,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        base_user_prompt=base_user_prompt,
        skill_definition=skill_def,
        user_prompt=user_prompt,
        system_prompt=system_prompt,
        config=config_fields or {},
        add_dirs=list(add_dirs or []),
        skills=skills,
        session_id=s.get("session_id", "") or "",
        resume=bool(s.get("resume", False)),
        fork_session=bool(s.get("fork_session", False)),
        inherited_context=inherited_context or "",
        session_estimated_tokens=sess_est,
        session_estimate_details=sess_details,
        context_window=int((config_fields or {}).get("context_window") or DEFAULT_CONTEXT_WINDOW),
        graph_edges=capped,
        graph_stats=_graph_stats(capped),
        blast=_blast_dict(blast),
        inventory=inventory,
        curated=curated,
        source=source,
        target=target or "",
        analysis_loaded=analysis_loaded,
    )
