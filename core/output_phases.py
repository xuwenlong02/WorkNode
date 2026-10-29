"""AI 输出阶段的持久化标记；分析与开发可以反复交替。"""
import re

PHASE_TITLES = {"analysis": "思考与分析", "development": "", "summary": "总结"}
PHASE_RE = re.compile(r'(?:<p>\s*)?<!-- AI_PHASE:(analysis|development|summary|plain) -->(?:\s*</p>)?\s*')


def phase_marker(phase):
    if phase not in (*PHASE_TITLES, "plain"):
        raise ValueError(phase)
    return f"\n\n<!-- AI_PHASE:{phase} -->\n\n"


def fenced_output(text, language=""):
    """工具正文与 diff 按字面存档，正文中的围栏不能提前结束代码块。"""
    fence = '`' * max(3, 1 + max((len(m[0]) for m in re.finditer(r'`+', text)), default=0))
    return f"\n{fence}{language}\n{text}\n{fence}\n"


def phase_for_change(record):
    """仅明确说明为临时分析脚本的新文件归分析，其余修改完整展示。"""
    reason = str(record.get("reason") or "")
    temporary = re.search(r"临时[^。\n]{0,20}(?:分析|诊断|排查|探测)[^。\n]{0,10}脚本|temporary (?:analysis|diagnostic|investigation|probe) script", reason, re.I)
    if record.get("existed_before") is False and temporary:
        return "analysis"
    return "development"


def phase_open(phase):
    if phase == "analysis":
        return '<details class="ai-phase ai-phase-analysis"><summary>思考与分析</summary><div class="ai-phase-body">'
    heading = f'<h3>{PHASE_TITLES[phase]}</h3>' if PHASE_TITLES[phase] else ''
    return f'<section class="ai-phase ai-phase-{phase}">{heading}<div class="ai-phase-body">'


def wrap_output_phases(html):
    """仅处理阶段标记；由调用方先按 run 分开，避免并发输出串段。"""
    out, phase, pos = [], "plain", 0
    for match in PHASE_RE.finditer(html):
        out.append(html[pos:match.start()])
        next_phase = match.group(1)
        if next_phase != phase:
            if phase != "plain":
                out.append('</div></details>' if phase == "analysis" else '</div></section>')
            if next_phase != "plain":
                out.append(phase_open(next_phase))
            phase = next_phase
        pos = match.end()
    out.append(html[pos:])
    if phase != "plain":
        out.append('</div></details>' if phase == "analysis" else '</div></section>')
    return ''.join(out)
