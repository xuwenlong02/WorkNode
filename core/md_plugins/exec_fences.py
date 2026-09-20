"""exec 命令围栏（```` ```gitbash ```` / ```` ```wsl ```` / ```` ```powershell ```` 等别名）的提取与剥净。

纯逻辑模块，零 Qt / WebEngine 依赖。**别名 → 终端类型的映射唯一事实源在本模块**
（此前在 md_plugins 注册表与 ``flowchart_ai._EXEC_FENCE_RE`` 各有一份拷贝，
本地执行按钮是第三个消费方——再造一份拷贝必漂移）。

判界规则与 ``task_list._FenceState`` / ``md_plugins.process._PLUGIN_FENCE_RE``
同源：**裸的、等长的、同种**反引号行才算关闭——外层 4 反引号载体里嵌套的
3 反引号块（tasklist 任务正文里的 exec 围栏）不会被误切。
"""

from __future__ import annotations

import re

# 别名（围栏 info string）→ 终端类型（preview_exec.compose_argv 的取值）。
# dict 保序：BUILTIN_PLUGINS 按此序注册 exec 插件（wsl/powershell/ps/pwsh/
# gitbash/git_bash/bash），勿随意调整；新增别名三处（渲染按钮/流水线本地节点/
# 本地执行按钮）自动同步生效。
EXEC_TERMINAL_ALIASES: dict[str, str] = {
    "wsl": "wsl",
    "powershell": "powershell",
    "ps": "powershell",
    "pwsh": "powershell",
    "gitbash": "gitbash",
    "git_bash": "gitbash",
    "bash": "gitbash",  # bash 归 gitbash 终端（旧行为一致）
}

# `OUT: 路径` 行（预期产物标注，不当作命令执行）——与 builtins._exec_internal
# 既有语义一致：只剥「带内容」的 OUT: 行，剥后把 3+ 连续空行压成一个。
_OUT_LINE_RE = re.compile(r"^[ \t]*OUT:[ \t]*(.+?)[ \t]*$", re.MULTILINE)

# 围栏开行：````` ```lang `````（反引号一串 + 可选 info 单 token + 可选 ``{...}``
# 参数区——新语法 `` ```wsl { output: "p" } `` 与渲染插件同一形态，不认参数区
# 会漏提取命令、本地执行按钮消失）；波浪号围栏不是插件系统的载体
# （process._PLUGIN_FENCE_RE 只认反引号），这里保持一致。
_FENCE_OPEN_SCAN_RE = re.compile(
    r"^[ \t]*(?P<mark>`{3,})[ \t]*(?P<info>[A-Za-z0-9_]+)?"
    r"(?P<args>[^\r\n]*)$"
)


def strip_out_lines(code: str) -> str:
    """剥掉命令文本里的 ``OUT: 路径`` 行（直发 shell 会语法报错）。

    无 OUT: 行时原样返回（不触碰其余空白）；剥除后 3+ 连续空行压成一个、
    首尾空白去掉。与渲染按钮共用同一份语义。
    """
    if not code or not _OUT_LINE_RE.search(code):
        return code
    code = _OUT_LINE_RE.sub("", code)
    return re.sub(r"\n{3,}", "\n\n", code).strip()


def extract_exec_fences(md: str) -> list[tuple[str, str]]:
    """按出现顺序提取**顶层** exec 围栏 → ``[(终端类型, 命令全文), ...]``。

    - 只有 info string 命中 :data:`EXEC_TERMINAL_ALIASES` 的围栏才提取；
      命令经 :func:`strip_out_lines` 剥掉 OUT: 行，剥后为空（纯标注围栏）跳过。
    - **非 exec 开行的围栏（tasklist 载体 / flowchart_ai 定义 / 普通代码块等）
      整段跳过**——里面嵌套的 exec 属于别的任务/节点，不算本段（4 反引号
      tasklist 载体里的 ```gitbash 属于该任务的本地执行按钮，不属于外层文档）。
    - 未闭合围栏取到文件末尾（与 ``task_list.extract_tasklist_fences`` 一致）。
    """
    lines = md.splitlines()
    out: list[tuple[str, str]] = []
    i = 0
    n = len(lines)
    while i < n:
        m = _FENCE_OPEN_SCAN_RE.match(lines[i])
        if m is None:
            i += 1
            continue
        mark = m.group("mark")
        info = m.group("info") or ""
        j = i + 1
        while j < n and lines[j].strip() != mark:
            j += 1
        terminal = EXEC_TERMINAL_ALIASES.get(info, "")
        if terminal:
            from .params import parse_info_rest
            try:
                parse_info_rest(m.group('args'))
            except ValueError:
                i = j + 1
                continue
            code = "\n".join(lines[i + 1:j])
            if code.strip() and not _OUT_LINE_RE.search(code):
                out.append((terminal, code))
        i = j + 1
    return out
