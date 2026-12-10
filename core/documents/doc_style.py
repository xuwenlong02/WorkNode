"""工作产出文档的「写作与配图规范」：提示词里注入的规则文本从这里取。

用户报过（2026-12-02）：工作产出页生成、修改出来的文档「讲解太宽泛、太罗嗦；图很松垮、
意思表达乱；一张图能说清的事非要好几张图、好几张表，内容重复；思路不连贯，这里一下
那里一下」。根因之一是这些 run 的提示词只交代了「写哪些章节、文件放哪」，没有一个字
说怎么写——模型按默认习惯铺开。

2026-12-08 用户再报「每次绘图要么不够紧凑，要么太宽泛」，要求按 diagram-design 规范绘图：
配图那一段按该技能（MIT）的做法重写——先做减法、密度宁低勿高、单图 9 个节点 12 条连线，
超过拆成「总览 + 细节」，强调色只给 1–2 个节点；:data:`LIMITS` 同步收紧。

规则文本不写死在代码里（同 MCP 提示词的做法）：

- 软件默认：``config/doc_style.yaml``，三个段 ``writing`` / ``editing`` / ``tighten``；
- 项目覆盖：``<项目>/.worknode/doc_style.yaml`` 里的同名段整段替换；
- 改完即生效（按文件修改时间缓存）；文件缺失、损坏或某段不是字符串时退回内置文本，
  段留空（空串）= 不注入这一段。

图的数量上限只有一份（:data:`LIMITS`）：提示词文字里的说法和 :mod:`core.documents.doc_quality`
的统计都以它为准。零 Qt、零模型调用。
"""
from pathlib import Path
import threading

import yaml

from config.runtime_paths import APP_ROOT

SECTIONS = ("writing", "editing", "tighten")
DEFAULTS_FILE = APP_ROOT / "config" / "doc_style.yaml"
PROJECT_FILE = Path(".worknode") / "doc_style.yaml"

#: 一张图的上限（流程图 / 时序图 / 状态图），以及一份文档里图的数量上限。
#: 2026-12-08 按 diagram-design（MIT）的复杂度预算收紧（用户原话「每次绘图要么不够紧凑，要么太宽泛」）：
#: 通用预算 9 个节点 / 12 条连线，时序图最多 5 条生命线；超过就拆成「总览 + 细节」。
LIMITS = {
    "diagram_nodes": 9,         # 单张流程图的节点数
    "diagram_edges": 12,        # 单张流程图的连线数
    "diagram_label_chars": 12,  # 节点文字的字数
    "sequence_participants": 5,
    "sequence_messages": 12,
    "states": 9,
    "document_diagrams": 4,     # 超过这个数才提醒「通常 1–3 张」
}

#: 用户要求里带这些词，说明这次是要给文档「瘦身」：提示词里追加 ``tighten`` 那份修订清单
TIGHTENING_CUES = ("精简", "瘦身", "去重", "删除重复", "太啰嗦", "太罗嗦", "太冗余", "冗余")

#: 文件缺失 / 损坏时的内置兜底（比默认文件短，只留最要紧的几条）
BUILTIN = {
    "writing": "\n".join([
        "### 写作与配图（最要紧的几条）",
        "- 动笔前先定：读者是谁、要解决什么问题、一句话结论是什么；先列提纲再写正文，"
        "顺序一般是 问题 → 原因 → 方案 → 验证。",
        "- 结论先行：每一节第一句先给结论。一段只讲一件事，一个概念只用一个叫法。",
        "- 只写这个项目的事实，删掉泛泛之谈和套话；同一信息只讲一次、只用一种形式，"
        "不再用表格、图或「总结」复述。",
        "- 一张图只表达一个意思：单张流程图节点不超过 9 个、连线不超过 12 条，节点文字不超过 12 个字；"
        "写项目里具体的内容，不写「其他」「相关处理」这类宽泛的说法；一句话或一张表能说清的不画图。",
    ]),
    "editing": "\n".join([
        "### 修改既有文档",
        "- 修改以替换、删减、合并为主；新增前先查文中是否已有同类内容。",
        "- 改完后文档不能比改前更啰嗦，图和表的数量不能因为本次修改而增加，除非用户明确要求。",
    ]),
    "tighten": "精简这份文档：删除重复和空话，合并说了同一件事的段落、表格和图；"
               "节点过多（超过 9 个）的图拆开或改成表格；只改表达方式，不改事实、数据和结论。",
}

_lock = threading.Lock()
_cache: dict[str, tuple[tuple[int, int], dict]] = {}


def defaults_path() -> Path:
    return DEFAULTS_FILE


def project_style_path(project_dir) -> Path | None:
    """项目的覆盖文件路径；没有项目目录返回 None（不检查文件是否存在）。"""
    if not project_dir:
        return None
    return Path(project_dir) / PROJECT_FILE


def _read_sections(path) -> dict:
    """读一个 YAML 文件里的文本段。读不到、不是映射、某段不是字符串 → 当作没有这一段。"""
    path = Path(path)
    try:
        stat = path.stat()
    except OSError:
        return {}
    key = (stat.st_mtime_ns, stat.st_size)
    with _lock:
        cached = _cache.get(str(path))
    if cached is not None and cached[0] == key:
        return cached[1]
    try:
        with open(path, "r", encoding="utf-8") as handle:
            data = yaml.safe_load(handle)
    except (OSError, ValueError, yaml.YAMLError):
        data = None
    sections = {name: data[name].strip() for name in SECTIONS
                if isinstance(data, dict) and isinstance(data.get(name), str)}
    with _lock:
        _cache[str(path)] = (key, sections)
    return sections


def load_doc_style(project_dir="") -> dict[str, str]:
    """生效的三段文本：软件默认 ← 项目覆盖（同名段整段替换）。

    两处都没有的段用 :data:`BUILTIN` 兜底，所以返回值恒含 :data:`SECTIONS` 的全部键。
    文件里显式留空的段（``writing: ""``）保持为空串——这是「不注入」的明确意愿，
    不能被内置文本顶回去。
    """
    merged = dict(BUILTIN)
    for path in (defaults_path(), project_style_path(project_dir)):
        if path is not None:
            merged.update(_read_sections(path))
    return merged


def writing_rules(project_dir="") -> str:
    """生成文档时注入的规范（留空 = 不注入）。"""
    return load_doc_style(project_dir)["writing"]


def editing_rules(project_dir="") -> str:
    """修改既有文档时，在写作规范之外追加的要求（留空 = 不追加）。"""
    return load_doc_style(project_dir)["editing"]


def tighten_rules(project_dir="") -> str:
    """「精简文档」这类任务的修订清单（留空 = 不追加）。"""
    return load_doc_style(project_dir)["tighten"]


def looks_like_tightening(instruction: str) -> bool:
    """用户的要求是不是「给文档瘦身」。只用来决定要不要追加 ``tighten`` 清单，判错的代价很小。"""
    text = (instruction or "").replace(" ", "").replace("啰", "罗")
    return any(cue.replace("啰", "罗") in text for cue in TIGHTENING_CUES)


def prompt_sections(project_dir="", *, editing=False, tightening=False) -> list[str]:
    """拼好、可以直接放进提示词的规范段；没有内容的段不返回。

    ``editing``：修改既有文档——写作规范之后追加「修改既有文档」那几条；
    ``tightening``：追加「精简」的修订清单。
    """
    style = load_doc_style(project_dir)
    parts = [style["writing"], style["editing"] if editing else "", style["tighten"] if tightening else ""]
    body = "\n\n".join(part.strip() for part in parts if part.strip())
    return [f"## 写作与配图规范（本次写入的内容都要照此执行）\n\n{body}"] if body else []
