"""工作产出提示词：明确任务尊重用户指定范围，未指定任务时使用各页生成规则。

纯函数，零 Qt。设计页附带需求参考；默认生成按 archify 就绪状态选择绘图规则。
怎么写（行文、不重复、配图）的规则来自 ``core.documents.doc_style``（默认文本在
config/doc_style.yaml，项目可覆盖），各页共用。
"""

import os

from core.ai_module.constants import clip_to_tokens
from core.documents.doc_style import prompt_sections
from core.documents.file_tasks import document_checks
from core.project.product_documents import legacy_documents_dir, product_documents_dir
from core.markdown.diagram_examples import DIAGRAM_GUIDANCE

KIND_TITLES = {
    "requirements": "需求概要设计",
    "design": "开发设计文档",
    "artifacts": "开发产物文档",
}
DESIGN_FILENAME = "开发设计文档.md"

# 围栏示例（含字面大括号，放普通常量避免 f-string 双写踩坑）
_ARCHIFY_FENCE = '```archify { path: ".worknode/diagrams/<图名>.html", title: "<图名>" }```'
_OUTPUT_FENCE = '```output { path: ".worknode/output/<文件名>" }```'

# 设计页需求注入预算（对齐 #13 源头裁剪：需求正文是设计页的核心输入；
# 超预算按文件均摊截断，截断标记带原路径供模型自行 Read 补全）
_REQUIREMENTS_TOKEN_BUDGET = 10_000
_REQUIREMENTS_MAX_FILES = 12


def _footer(kind: str) -> str:
    document_rule = (
        f"- 只生成一份 {DESIGN_FILENAME}；所有设计主题都作为该文档的章节，禁止拆成多篇。\n"
        "- 文档提供目录，内容完整优先；通过章节和简洁表述控制篇幅，不因行数拆分。"
        if kind == "design" else
        "- 每篇文档 ≤500 行，宁可拆成多篇，不写超长文档。\n"
        "- 文件名 = 中文短标题.md。"
    )
    return f"""## 通用约束

{document_rule}
- 首行一级标题（# 标题），正文使用二级及以下标题。
- 用 Markdown 标题层级、表格、围栏代码块组织内容；不写内联 HTML 标签。"""


def _header(kind: str, project_dir: str, project_name: str,
            docs_dir: str, diagrams_dir: str) -> str:
    title = KIND_TITLES.get(kind, kind)
    name = project_name or (os.path.basename(project_dir) if project_dir else "未命名项目")
    destination = (os.path.join(docs_dir, DESIGN_FILENAME) if kind == "design" else docs_dir)
    target_label = "唯一目标文档" if kind == "design" else "目标目录（文档唯一可写位置）"
    return f"""为项目「{name}」生成《{title}》。

## 目标与可写范围

- {target_label}：{destination}
- 配图目录（可写）：{diagrams_dir}
- 除上述文档位置和配图目录外，不改动任何其他文件。"""


def _materials(kind: str, project_dir: str, docs_dir: str) -> str:
    if kind == "artifacts":
        return f"""## 素材收集（只读，不执行任何写操作）

1. 在项目根执行 Bash(git log --oneline -30) 了解最近改动。
2. 对关键提交执行 Bash(git show --stat <hash>) 看影响文件清单。
3. Read {project_dir}/.worknode/schedule.md（含 @OUTPUT 产出标记与任务状态）。
4. Glob {docs_dir}/*.md 列出既有产物文档并逐篇 Read。"""
    parts = [f"""## 素材收集（先读再写）

1. Read {project_dir}/CLAUDE.md（项目说明，不存在则跳过）。
2. Read {project_dir}/.worknode/schedule.md 了解当前计划与进度。
3. Glob {docs_dir}/*.md 列出既有文档并逐篇 Read。
4. 先阅读并保留既有有效内容，在目标文档内增量完善（Edit 局部修改）。"""]
    legacy = legacy_documents_dir(project_dir, kind)
    if os.path.isdir(legacy) and os.path.normcase(legacy) != os.path.normcase(docs_dir):
        parts.append(f"""   旧位置 {legacy}/ 里如有以前生成的文档，也读一遍作为参考；
   新内容只写进 {docs_dir}/，不要改旧位置里的文件。""")
    if kind == "design":
        parts.append(f"""   只写 {DESIGN_FILENAME}，架构、接口、数据模型、时序、错误处理均在该文件内；
   目录为空时创建该文件，不按主题新建其他 Markdown 文件。""")
        parts.append("""5. 设计以需求为输入：需求正文已由宿主直接注入下方「需求输入」段
   （勿重复整目录 Read）；仅标注「超预算截断」的文件按需 Read 全文补全，
   设计内容必须与需求逐条对得上。""")
    return "\n".join(parts)


def _list_requirements(project_dir: str) -> list[str]:
    """列 requirements 目录下全部 ``.md``（文件名升序）；无目录返回空表。

    ``_requirements_section``（正文注入）与 ``requirements_summary``（对话框
    状态行）共用同一份目录事实，勿在别处手抄第二份扫描。
    """
    req_dir = product_documents_dir(project_dir, "requirements")
    if not os.path.isdir(req_dir):
        return []
    return sorted(n for n in os.listdir(req_dir) if n.endswith(".md"))


def requirements_summary(project_dir: str) -> str:
    """生成对话框的需求注入状态行（设计页用，告诉用户还要不要指路）。

    有需求 → 「已自动注入 N 篇」（用户不必重复指路）；空目录 → 提示在
    说明里告诉 AI 需求在哪或先去需求页生成。纯目录事实，不读文件内容。
    """
    names = _list_requirements(project_dir)
    if not names:
        return ("requirements 目录暂无需求文档——可在下方说明里告诉 AI 需求"
                "文档在哪里（或先去「需求概要设计」页生成）")
    if len(names) > _REQUIREMENTS_MAX_FILES:
        return (f"已自动注入 requirements 目录前 {_REQUIREMENTS_MAX_FILES} 篇"
                f"需求文档（共 {len(names)} 篇，其余已列名由 AI 自行 Read）")
    return f"已自动注入 requirements 目录 {len(names)} 篇需求文档正文（无需再指路）"


def _requirements_section(project_dir: str) -> str:
    """设计页需求输入段：宿主代读 requirements 目录，正文直接注入提示词。

    用户拍板「生成开发设计文档，至少要告诉它需求是什么，让他自己找不行」
    ——只给 Glob/Read 指令，模型可能漏读/跳读/空读，设计就跑偏。全部 .md
    按文件名排序注入；超预算按文件均摊截断（保留各自开头，截断标记带
    原路径）；超过篇数上限的文件列名提示自行 Read；目录为空/不存在时给
    警示段（先去需求页生成 / 基于 schedule.md 列明假设），绝不静默吞掉。
    """
    names = _list_requirements(project_dir)
    req_dir = product_documents_dir(project_dir, "requirements")
    entries: list[tuple[str, str]] = []
    for name in names[:_REQUIREMENTS_MAX_FILES]:
        try:
            with open(os.path.join(req_dir, name), "r",
                      encoding="utf-8", errors="replace") as f:
                text = f.read().strip()
        except OSError:
            continue
        if text:
            entries.append((name, text))
    source = f"需求来源目录：{req_dir}"
    if not entries:
        return f"""## 需求输入

⚠️ {source} 为空或不存在——本次设计没有需求输入。二选一：
先去「需求概要设计」页生成需求文档，再回来生成设计；或本次设计基于
schedule.md 的任务目标，并在文档开头「设计依据与假设」小节明确列出
所依据的假设（需求落定后回补对齐）。"""
    per_file = max(1, _REQUIREMENTS_TOKEN_BUDGET // len(entries))
    parts = ["## 需求输入（设计必须与以下需求逐条对得上）\n", source]
    for name, text in entries:
        full = os.path.join(req_dir, name)
        clipped = clip_to_tokens(text, per_file)
        if clipped == text:
            parts.append(f"### {name}\n\n{text}\n")
        else:
            parts.append(f"### {name}（超预算截断，全文 {full}）\n\n{clipped}\n")
    if len(names) > _REQUIREMENTS_MAX_FILES:
        rest = "、".join(names[_REQUIREMENTS_MAX_FILES:])
        parts.append(f"（另有 {len(names) - _REQUIREMENTS_MAX_FILES} 篇未注入：{rest}；"
                     f"需要时自行 Read）")
    return "\n".join(parts)


def _diagram_rules(archify, diagrams_dir: str) -> str:
    if archify and archify.get("ok"):
        skill_md = archify.get("skill_md") or ""
        return DIAGRAM_GUIDANCE+'\n\n'+f"""## 绘图规则（archify 就绪）

正式图（架构图/时序图/流程图/状态图/ER 图等）一律走 archify 三步：

1. 先 Read {skill_md}——IR 规范与 CLI 用法以该文档为准，不要凭空猜格式。
2. 把图的 IR JSON 写入 {diagrams_dir}/<图名>.ir.json（图名用英文短名，如 login-flow）。
3. 按 SKILL.md 的用法用 node 执行 CLI（doctor/validate/deliver）生成自包含
   HTML 到 {diagrams_dir}/<图名>.html。
4. 文档正文用围栏引用，围栏正文保持为空：

{_ARCHIFY_FENCE}

5. 小型示意图（≤8 节点）可直接用 Mermaid 内联（```mermaid 围栏）。

画哪些图、每张画多大，按下方「写作与配图规范」：一张图只表达一个意思，不为凑数配图。"""
    from core.documents.doc_style import LIMITS
    return DIAGRAM_GUIDANCE+'\n\n'+f"""## 绘图规则（archify 未就绪，全部图用 Mermaid 表达）

- 图直接写在文档正文的 ```mermaid 围栏里（flowchart / sequenceDiagram /
  stateDiagram-v2 / erDiagram 等，按图型选语法）。
- 单图节点 ≤{LIMITS['diagram_nodes']}、连线 ≤{LIMITS['diagram_edges']}；超出拆成「总览 + 细节」，不硬塞进一张图。
- 画哪些图、每张画多大，按下方「写作与配图规范」：一张图只表达一个意思，不为凑数配图。
- 语法必须可渲染：节点 id 用 ASCII，中文标签放进方括号或引号。"""


def _kind_rules(kind: str) -> str:
    if kind == "requirements":
        return """## 本页内容要求

- 需求概览与背景（为什么做、给谁用）
- 目标与范围（含明确的「不做什么」边界）
- 用户故事（Given-When-Then 格式）
- 功能规格表（功能 · 输入 · 处理 · 输出 · 优先级）
- 非功能需求（可度量的指标）
- 术语表
- 业务主流程用一张业务流程图表达；有状态流转时再加一张状态图，不为凑数配图"""
    if kind == "design":
        return """## 本页内容要求

- 模块划分与依赖关系（一张架构总览图；各模块的细节用文字，不再各画一张）
- 接口契约（参数、返回值、异常）
- 数据模型（实体多且有关联时用一张 ER 图，否则用表或列表）
- 关键链路时序图（主流程一张；其它链路确有必要再各一张）
- 错误处理与降级策略
- 部署视图（如适用）"""
    return f"""## 本页内容要求

- 必产 changes.md：修改/新增清单，每项含 文件路径 · 目的 · 影响面，按主题分组。
- 主题复杂时再拆详情文档（每主题一篇）。
- 引用运行产物用围栏（只引用、不复制内容；.worknode/output/ 是 @OUTPUT 的
  地盘，不要向它写入任何文件）：

{_OUTPUT_FENCE}

- 至少一张改动影响面图（模块 → 受影响模块）。"""


def build_doc_prompt(kind: str, project_dir: str, project_name: str = "",
                     archify: dict | None = None, user_note: str = "", current_file: str = "") -> str:
    """装配三页共用的生成提示词。

    archify = ``archify_status()`` 结果 dict（ok=True 注入 archify 段）；
    None 或 ok=False 降级为纯 Mermaid 段。user_note 非空时采用通用文件任务，
    用户点名的文件优先于本页默认输出规则。
    """
    docs_dir = product_documents_dir(project_dir, kind)
    diagrams_dir = os.path.join(project_dir, ".worknode", "diagrams")
    if user_note.strip():
        from core.documents.file_tasks import build_file_task_prompt
        target = os.path.join(docs_dir, DESIGN_FILENAME) if kind == 'design' else docs_dir
        task = build_file_task_prompt(project_dir, user_note, current_file=current_file, default_output=target)
        if kind == 'design':
            task += '\n\n以下需求仅作设计相关任务的参考，不扩大用户指定的修改范围。\n' + _requirements_section(project_dir)
        return task
    sections = [
        _header(kind, project_dir, project_name, docs_dir, diagrams_dir),
    ]
    sections.append(_materials(kind, project_dir, docs_dir))
    if kind == "design":
        # 需求正文注入（用户拍板「至少要告诉它需求是什么」）——材料段之后、
        # 绘图规则之前，模型先见需求再画图
        sections.append(_requirements_section(project_dir))
    sections += [
        _diagram_rules(archify, diagrams_dir),
        _kind_rules(kind),
        _footer(kind),
    ]
    # 怎么写放在最后（交付前逐条自查）：前面的段只交代写哪些章节、文件放哪，
    # 不说怎么写——模型就按默认习惯铺开（2026-12-02 用户报：太宽泛、太啰嗦、图多而乱）
    sections += prompt_sections(project_dir)
    sections.append(_existing_document_check(kind, docs_dir))
    return "\n\n".join(s for s in sections if s)


def _existing_document_check(kind: str, docs_dir: str) -> str:
    """目标文档已经存在时，附上它的「文档体检」——增量完善时先看见已有的重复和超限的图。"""
    if kind != "design":
        return ""
    return document_checks([os.path.join(docs_dir, DESIGN_FILENAME)],
                           heading="## 现有文档体检（增量完善时一并处理；宿主自动统计）")
