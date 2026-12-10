"""文档体检：把「啰嗦 / 重复 / 图表过多过大」量化成能核对的事实。

「同一信息只讲一次」「一张图只表达一个意思」这类要求写进提示词后，模型对自己刚写出来的
内容仍然常常看不出来——它不数节点、也记不清哪句话说过。这里用纯文本分析替它数：
每张图有几个节点几条线、有没有互不相连的几段流程、哪些段落原样重复、哪些套话出现了几次、
哪张表只有两行。结果附在修改文档的提示词里当线索（见 :func:`format_report`），
不改动文档本身。

只做确定得了的判断，判断不了的不报（宁可漏报）：不评价内容对不对、好不好懂。
纯逻辑、零 Qt、零模型调用。图的上限只有一份：:data:`core.documents.doc_style.LIMITS`。
"""
from dataclasses import dataclass
from pathlib import Path
import re

from core.documents.doc_style import LIMITS

#: 体检结果列进提示词时最多列几条（长文档别把提示词撑大）
MAX_LISTED = 12
#: 段落 / 句子短于这个长度不参与重复判断（短句重复多半是格式需要）
PARAGRAPH_CHARS, SENTENCE_CHARS = 40, 18

#: 常见的套话（按原样匹配；命中只说明「出现了」，由模型判断是否该删）
FILLERS = (
    "综上所述", "总的来说", "总而言之", "值得注意的是", "需要注意的是", "众所周知",
    "毫无疑问", "至关重要", "不可或缺", "在实际应用中", "奠定了坚实基础", "提供了有力支撑",
    "在本节中", "下面我们将", "本文将介绍",
)
_FILLER_PATTERNS = (
    (re.compile(r"随着[^。，；\n]{0,16}的(?:不断)?发展"), "随着…的发展"),
    (re.compile(r"不仅[^。，；\n]{1,20}而且"), "不仅…而且…"),
)

MARKDOWN_SUFFIXES = (".md", ".markdown")


@dataclass(frozen=True)
class Finding:
    """一条体检发现。``line`` 是它所在位置（1 起），``detail`` 是给读者看的一句话。"""
    kind: str
    line: int
    detail: str


@dataclass(frozen=True)
class DocumentReport:
    lines: int
    chars: int
    headings: int
    tables: int
    diagrams: int
    findings: tuple[Finding, ...]

    @property
    def ok(self) -> bool:
        return not self.findings


def is_markdown(path) -> bool:
    return str(path).lower().endswith(MARKDOWN_SUFFIXES)


def inspect_file(path) -> DocumentReport | None:
    """体检一个 Markdown 文件；不是 Markdown、读不到或为空返回 None。"""
    if not is_markdown(path):
        return None
    try:
        text = Path(path).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    return inspect_markdown(text) if text.strip() else None


def _lines_of(places):
    return "L" + "、L".join(map(str, places))


# ---------------------------------------------------------------- 围栏与表格


_FENCE_OPEN = re.compile(r"^\s{0,3}(`{3,}|~{3,})\s*([^\s`]*)")
_TABLE_ROW = re.compile(r"^\s*\|")
_TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?\s*$")
_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")


def _fences(lines):
    """逐个产出围栏 ``(语言, 起始行, 结束行)``；行号从 1 起，未闭合的结束行是行数 + 1。"""
    index = 0
    while index < len(lines):
        match = _FENCE_OPEN.match(lines[index])
        if not match:
            index += 1
            continue
        mark, language = match.group(1), match.group(2).lower()
        closing = re.compile(r"^\s{0,3}" + re.escape(mark[0]) + "{" + str(len(mark)) + r",}\s*$")
        end = index + 1
        while end < len(lines) and not closing.match(lines[end]):
            end += 1
        yield language, index + 1, end + 1
        index = end + 1


def _tables(lines, covered):
    """产出表格 ``(标题行号, 数据行数)``，并把表格各行标进 ``covered``（不再当正文）。"""
    index = 0
    while index + 1 < len(lines):
        if not covered[index] and _TABLE_ROW.match(lines[index]) and _TABLE_RULE.match(lines[index + 1]):
            rows, end = 0, index + 2
            while end < len(lines) and _TABLE_ROW.match(lines[end]):
                rows += 1
                end += 1
            for offset in range(index, end):
                covered[offset] = True
            yield index + 1, rows
            index = end
        else:
            index += 1


# ---------------------------------------------------------------- 流程图


#: 形状开括号 → 闭括号；两字符的排在前面，匹配时先试长的
_SHAPES = {"[[": "]]", "[(": ")]", "((": "))", "([": "])", "{{": "}}", "[": "]", "(": ")", "{": "}"}
# 节点 id 可以是中文（``解码["解码线程"]``）；\w 在 Python 3 里本来就认汉字，别退回成只认 ASCII——
# 那样中文 id 的节点和连线都数不到， oversized 的图就漏报了。
_NODE_HEAD = re.compile(
    r"(?<![\w\-])([^\W\d][\w\-]*)\s*(?:@\{[^}\n]*\})?\s*(\[\(|\[|\(\(|\(\[|\(|\{\{|\{|>)")
#: 箭头，长的在前：``--->`` 要先于 ``---``，带文字的 ``-- 文字 -->`` 要先于裸箭头
_ARROWS = re.compile(
    r"(?:--|==|-\.)-+>"
    r"|(?:--|==|-\.)[^-=.\n>][^>\n]*?(?:-->|==>|-\.->)"
    r"|<\.\.-\.->|<\.\.-|\.\.-|-\.-|-\.\.->|<-\.\.-"
    r"|o--o|x--x|o--|--o|x--|--x"
    r"|<==>|<-->|<==|==>|-->|<--|--->|---|==|->|~~~")
_IDENTIFIER = re.compile(r"[^\W\d][\w\-]*")
#: 与节点 / 连线无关的行
_SKIP_LINES = re.compile(
    r"^\s*(?:%%|subgraph\b|end\b|direction\b|classDef\b|class\b|style\b|linkStyle\b|click\b"
    r"|accTitle|accDescr|title\b)")


def _opener_at(text, index):
    """``text[index:]`` 处是不是形状开括号；是就返回它（``A>"x"]`` 的开括号记作 ``>``）。"""
    return next((candidate for candidate in _SHAPES if text.startswith(candidate, index)), None) \
        or (">" if text[index] == ">" else None)


def _shape_end(text, start):
    """``text[start:]`` 以形状开括号起头：返回配对闭括号的下标（认引号字符串），找不到返回 -1。"""
    opener = _opener_at(text, start)
    if opener is None:
        return -1
    closer, depth, index = _SHAPES.get(opener, "]"), 0, start
    while index < len(text):
        if text[index] == '"':
            end_quote = text.find('"', index + 1)
            if end_quote < 0:
                return -1
            index = end_quote + 1
        elif text.startswith(opener, index):
            depth, index = depth + 1, index + len(opener)
        elif text.startswith(closer, index):
            depth -= 1
            if depth == 0:
                return index
            index += len(closer)
        else:
            index += 1
    return -1


def _strip_shapes(text):
    """把 ``A[文字]`` 这类形状替换成只剩 id；返回 (骨架, [(id, 文字)])。"""
    labels, pieces, position = [], [], 0
    while match := _NODE_HEAD.search(text, position):
        begin = match.end() - 1
        if text[begin] == ">":                      # A>"文字"] 的闭括号固定是 ]
            end = text.find("]", begin)
            width = 1
        else:
            end = _shape_end(text, begin)
            width = 2 if _opener_at(text, begin) in ("[[", "[(", "((", "([", "{{") else 1
        if end < 0:
            break
        inner = re.sub(r"^[\[\(\{]+|[\]\)\}]+$", "", text[begin + width:end].strip()).strip('"')
        labels.append((match.group(1), inner))
        pieces += [text[position:match.start()], match.group(1)]
        position = end + 1
    pieces.append(text[position:])
    return "".join(pieces), labels


def _label_length(label):
    plain = re.sub(r"<br\s*/?>", "", label).replace("&nbsp;", " ")
    return len(re.sub(r"\s+", "", plain))


def _inspect_flow(body, line):
    """流程图：节点数、连线数、互不相连的流程段数、过长的节点文字。"""
    kept = [text for text in body if not _SKIP_LINES.match(text)]
    skeleton, labels = _strip_shapes("\n".join(kept))
    # 节点上的类名（:::changed）和图标元数据（@{ icon: … }）不是节点 id，数连线前先拿掉
    skeleton = re.sub(r":::[\w-]+|@\{[^}\n]*\}", "", skeleton)
    nodes, edges = set(), []
    for statement in re.split(r"[\n;]", skeleton):
        for arrow in _ARROWS.finditer(statement):
            left = None
            for identifier in _IDENTIFIER.finditer(statement[:arrow.start()]):
                left = identifier.group(0)
            rest = re.sub(r"^\s*\|[^|]*\|", "", statement[arrow.end():]).lstrip(" |")
            right = _IDENTIFIER.match(rest)
            if left is None or right is None:
                continue
            nodes.update((left, right.group(0)))
            edges.append((left, right.group(0)))
    nodes.update(identifier for identifier, _ in labels)
    parent = {node: node for node in nodes}

    def root(node):
        while parent[node] != node:
            node = parent[node]
        return node

    for left, right in edges:
        parent[root(left)] = root(right)
    linked = {node for edge in edges for node in edge}
    parts = {root(node) for node in linked}
    findings = []
    if len(nodes) > LIMITS["diagram_nodes"]:
        findings.append(Finding("diagram_nodes", line, f"{len(nodes)} 个节点（上限 {LIMITS['diagram_nodes']}）"))
    if len(edges) > LIMITS["diagram_edges"]:
        findings.append(Finding("diagram_edges", line, f"{len(edges)} 条连线（上限 {LIMITS['diagram_edges']}）"))
    # 「修改前 / 修改后」这种两条并列的对比是合理的分法，从三段起才提示拆图
    if len(parts) >= 3:
        findings.append(Finding("diagram_parts", line, f"有 {len(parts)} 段互不相连的流程画在同一张图里 → 拆成 {len(parts)} 张图"))
    long_labels = [label for _, label in labels if _label_length(label) > LIMITS["diagram_label_chars"]]
    if long_labels:
        shown = "、".join(f"「{label[:14]}」" for label in long_labels[:3])
        findings.append(Finding(
            "diagram_label", line,
            f"{len(long_labels)} 个节点的文字超过 {LIMITS['diagram_label_chars']} 个字（{shown}）→ 缩成短语，细节写进正文"))
    # diagram-design：每个节点代表一个独立的意思。「其他」「相关处理」这类宽泛的说法说明这个节点
    # 没想清楚要画什么——写成项目里具体的模块 / 动作，或者删掉。
    vague = [label for _, label in labels if _is_vague_label(label)]
    if vague:
        shown = "、".join(f"「{label[:10]}」" for label in vague[:3])
        findings.append(Finding(
            "diagram_vague", line,
            f"{len(vague)} 个节点的文字太宽泛（{shown}）→ 写成项目里具体的模块或动作，或删掉这个节点"))
    duplicated = len(edges) - len(set(edges))
    if duplicated:
        findings.append(Finding("diagram_duplicate_edges", line,
                                f"{duplicated} 条重复的连线 → 两个节点之间只留一条"))
    return findings


#: 节点文字里出现这些说法 = 宽泛（「太宽泛」的直接信号）；只认这些确定的词，不做语义猜测。
#: 后一组要整段文字完全相等才算（「缓存模块」「解码处理」是具体内容，不报）。
_VAGUE_WORDS = ("其他", "其它", "更多", "等等", "相关", "各种", "若干", "…", "...")
_VAGUE_LABELS = ("处理", "逻辑处理", "业务处理", "数据处理", "业务逻辑", "其他功能", "其它功能", "各种处理")


def _is_vague_label(label):
    plain = re.sub(r"\s+", "", re.sub(r"<br\s*/?>", "", label))
    return any(word in plain for word in _VAGUE_WORDS) or plain in _VAGUE_LABELS


#: 时序图里不是消息的关键字行（Note / alt / loop …）
_SEQUENCE_WORDS = {"note", "alt", "else", "loop", "opt", "par", "break", "critical", "rect", "end",
                   "activate", "deactivate", "autonumber", "box", "participant", "actor", "title"}
_SEQUENCE_DECLARATION = re.compile(r"^\s*(?:participant|actor)\s+([^\s:]+)")
_SEQUENCE_MESSAGE = re.compile(r"^\s*([^\s:]+)\s*(?:->>|-->>|-\)|--\)|->|-->)[+\-\*\)\s]*([^\s:]+)?")


def _inspect_sequence(body, line):
    """时序图：参与方与消息数量。"""
    actors, messages = set(), 0
    for text in body:
        declared = _SEQUENCE_DECLARATION.match(text)
        if declared:
            actors.add(declared.group(1))
            continue
        message = _SEQUENCE_MESSAGE.match(text)
        if message and message.group(1).lower() not in _SEQUENCE_WORDS:
            messages += 1
            actors.add(message.group(1))
            if message.group(2):
                actors.add(message.group(2))
    findings = []
    if len(actors) > LIMITS["sequence_participants"]:
        findings.append(Finding("sequence_actors", line, f"{len(actors)} 个参与方（上限 {LIMITS['sequence_participants']}）"))
    if messages > LIMITS["sequence_messages"]:
        findings.append(Finding("sequence_messages", line, f"{messages} 条消息（上限 {LIMITS['sequence_messages']}）"))
    return findings


_STATE_TRANSITION = re.compile(r"^\s*([^\s:{}]+)\s*-->\s*([^\s:{}]+)")
_STATE_DEFINITION = re.compile(r"^\s*state\s+([^\s{}]+)")


def _inspect_state(body, line):
    """状态图：转移两端与 ``state X`` 定义里出现过的状态数。"""
    states = set()
    for text in body:
        transition = _STATE_TRANSITION.match(text)
        if transition:
            states.update(name for name in transition.groups() if name != "[*]")
        definition = _STATE_DEFINITION.match(text)
        if definition:
            states.add(definition.group(1))
    if len(states) > LIMITS["states"]:
        return [Finding("states", line, f"{len(states)} 个状态（上限 {LIMITS['states']}）")]
    return []


_INSPECTORS = {"flowchart": _inspect_flow, "graph": _inspect_flow,
               "sequencediagram": _inspect_sequence, "statediagram": _inspect_state}
_MERMAID_HEAD = re.compile(r"(flowchart|graph|sequenceDiagram|stateDiagram)\b", re.I)


def _diagram_findings(body, line):
    """按第一行判断图的类型并体检；返回 (类别, 发现)。"""
    first = next((text.strip() for text in body if text.strip()), "")
    head = _MERMAID_HEAD.match(first)
    kind = head.group(1).lower() if head else "other"
    inspector = _INSPECTORS.get(kind)
    return kind, inspector(body, line) if inspector else []


# ---------------------------------------------------------------- 正文


_NUMBERED = re.compile(r"^\s*(?:\d+(?:\.\d+)*\.?|[（(]\d+[)）])\s*")
_BULLET = re.compile(r"^\s*[-*+]\s+")


def _normalise(block_lines):
    """段落正文归一化：去掉列表符号、编号、强调标记和全部空白，便于判断是否原样重复。"""
    return "".join(re.sub(r"[\s*_`>]+", "", _NUMBERED.sub("", _BULLET.sub("", text))) for text in block_lines)


def _prose_findings(lines, covered):
    """段落原样重复、同一句话多次出现、套话、「总结」类章节、章节编号重复。"""
    findings, blocks, current = [], [], []
    for index, text in enumerate(lines):
        if covered[index] or not text.strip() or _HEADING.match(text):
            if current:
                blocks.append(current)
            current = []
        else:
            current.append((index + 1, text))
    if current:
        blocks.append(current)

    blocks = [([line for line, _ in block], _normalise([text for _, text in block])) for block in blocks]
    paragraphs = {}
    for places, normalised in blocks:
        if len(normalised) >= PARAGRAPH_CHARS:
            paragraphs.setdefault(normalised, []).append(places[0])
    duplicated = sorted((normalised for normalised, places in paragraphs.items() if len(places) > 1),
                        key=lambda normalised: paragraphs[normalised][1])
    for normalised in duplicated:
        places = paragraphs[normalised]
        findings.append(Finding("duplicate_paragraph", places[1],
                                f"段落原样重复（共 {len(places)} 处，首次在 L{places[0]}）：「{normalised[:24]}…」"))
    sentences = {}
    for places, normalised in blocks:
        if normalised in duplicated:
            continue  # 整段都重复的上面已经报过，不再逐句再报
        for sentence in re.split(r"[。！？；!?;]", normalised):
            if len(sentence) >= SENTENCE_CHARS:
                sentences.setdefault(sentence, set()).update(places)
    repeated = sorted(((places, sentence) for sentence, places in sentences.items() if len(places) > 1),
                      key=lambda item: -len(item[1]))
    for places, sentence in repeated[:4]:
        ordered = sorted(places)
        findings.append(Finding("repeated_sentence", ordered[1],
                                f"同一句话出现 {len(ordered)} 次（{_lines_of(ordered[:4])}）：「{sentence[:24]}…」"))

    def hits(pattern):
        """(出现的总次数, 出现它的行号)；围栏和表格里的不算。"""
        places = [(index + 1, len(pattern.findall(text))) for index, text in enumerate(lines)
                  if not covered[index] and pattern.search(text)]
        return sum(count for _, count in places), [line for line, _ in places]

    cues = [(re.compile(re.escape(phrase)), phrase, '「{}」') for phrase in FILLERS]
    cues += [(pattern, label, '「{}」这类句式') for pattern, label in _FILLER_PATTERNS]
    for pattern, label, wording in cues:
        count, places = hits(pattern)
        if count:
            findings.append(Finding("filler", places[0],
                                    f"{wording.format(label)}出现 {count} 次（{_lines_of(places[:5])}）"))

    numbers = {}
    for index, text in enumerate(lines):
        if covered[index]:
            continue
        heading = _HEADING.match(text)
        if not heading:
            continue
        title = heading.group(2)
        if re.search(r"总结|小结|结语|回顾", title):
            findings.append(Finding("summary_section", index + 1, f"「{title[:16]}」一节：确认它给出了正文没有的结论，否则删除"))
        number = re.match(r"(\d+(?:\.\d+)*)[\.、\s]", title)
        if number:
            numbers.setdefault(number.group(1), []).append(index + 1)
    for number, places in numbers.items():
        if len(places) > 1:
            findings.append(Finding("heading_number", places[1], f"章节编号 {number} 出现 {len(places)} 次（{_lines_of(places)}）"))
    return findings


# ---------------------------------------------------------------- 入口


def inspect_markdown(text) -> DocumentReport:
    """体检一份 Markdown 文本：数量统计 + 发现清单（按行号排序）。"""
    lines = text.splitlines()
    covered = [False] * len(lines)          # 围栏与表格里的行：不当正文分析
    fences = list(_fences(lines))
    for _, start, end in fences:
        for index in range(start - 1, min(end, len(lines))):
            covered[index] = True
    findings, diagrams = [], 0
    for language, start, end in fences:
        body = lines[start:end - 1]
        if language == "mermaid" or (not language and body and _MERMAID_HEAD.match(body[0].strip())):
            _, found = _diagram_findings(body, start)
            diagrams += 1
            findings.extend(found)
    tables = list(_tables(lines, covered))
    if diagrams > LIMITS["document_diagrams"]:
        findings.append(Finding("diagram_count", 1, f"全文 {diagrams} 张图（通常 1–3 张）：检查有没有可以用一句话或一张表代替的"))
    for line, rows in tables:
        if rows < 3:
            findings.append(Finding("table_small", line, f"表格只有 {rows} 行数据：可以写成一句话或列表"))
    findings.extend(_prose_findings(lines, covered))
    findings.sort(key=lambda finding: finding.line)
    headings = sum(1 for index, line in enumerate(lines) if not covered[index] and _HEADING.match(line))
    return DocumentReport(len(lines), len(text), headings, len(tables), diagrams, tuple(findings))


def format_report(report, name="") -> str:
    """体检结果 → 提示词里的一段。没有发现时只给一行统计；不是 Markdown（None）返回空串。"""
    if report is None:
        return ""
    stats = (f"{name}：{report.lines} 行 / {report.chars} 字，标题 {report.headings} 个，"
             f"表格 {report.tables} 个，图 {report.diagrams} 张。")
    if not report.findings:
        return stats + "没有发现重复或超限的图表。"
    listed = [f"- L{finding.line} {finding.detail}" for finding in report.findings[:MAX_LISTED]]
    hidden = len(report.findings) - MAX_LISTED
    if hidden > 0:
        listed.append(f"- （另有 {hidden} 条，处理时按同样标准检查全文）")
    return stats + "按规则数出来的线索（判断后再改，不要求全部处理）：\n" + "\n".join(listed)
