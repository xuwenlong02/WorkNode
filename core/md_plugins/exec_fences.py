"""exec 命令围栏（```` ```gitbash ```` / ```` ```wsl ```` / ```` ```powershell ```` 等别名）的提取与剥净。

纯逻辑模块，零 Qt / WebEngine 依赖。**别名 → 终端类型的映射唯一事实源在本模块**
（此前在 md_plugins 注册表与 ``flowchart_ai._EXEC_FENCE_RE`` 各有一份拷贝，
本地执行按钮是第三个消费方——再造一份拷贝必漂移）。

判界规则由共享扫描器统一处理：容器中的围栏按层配对，命令正文保持字面内容。
"""

from __future__ import annotations

from .fences import iter_fences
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

# 盘符开头的绝对 Windows 路径（``E:\a\b`` / ``e:/a/b``）。盘符前不能紧挨字母、数字、
# 路径分隔符：``https://x`` 里的 ``s:``、``file:///E:/x`` 里的 ``E:`` 都不是盘符路径。
_DRIVE_PATH_RE = re.compile(r"(?<![A-Za-z0-9_$.\-/\\])([A-Za-z]):[\\/]")


def to_wsl_paths(text: str) -> str:
    """文本里的绝对 Windows 路径换成 WSL 路径（``E:\\a\\b`` → ``/mnt/e/a/b``）。

    盘符 → ``/mnt/<小写盘符>/``，与 ``ui.preview_exec.win_to_wsl_path``、
    ``TerminalWidget._win_to_wsl_path`` 是同一映射；其余反斜杠一并换成斜杠——
    bash 里 ``\\`` 是转义符不是分隔符。UNC（``\\\\srv\\share``）变成 ``//srv/share``，
    WSL 可直接访问；相对路径和已经是 POSIX 形态的路径只归一分隔符。URL、时间等
    文本里的 ``字母:`` 不是路径，原样保留。
    """
    return _DRIVE_PATH_RE.sub(lambda match: f"/mnt/{match.group(1).lower()}/", text).replace("\\", "/")

# `OUT: 路径` 行（预期产物标注，不当作命令执行）——与 builtins._exec_internal
# 既有语义一致：只剥「带内容」的 OUT: 行，剥后把 3+ 连续空行压成一个。
_OUT_LINE_RE = re.compile(r"^[ \t]*OUT:[ \t]*(.+?)[ \t]*$", re.MULTILINE)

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
    out: list[tuple[str, str]] = []
    for block in iter_fences(md):
        if not block['mark'].startswith('`'):
            continue
        terminal = EXEC_TERMINAL_ALIASES.get(block['info'], "")
        if terminal:
            from .params import parse_info_rest
            try:
                parse_info_rest(block['args'])
            except ValueError:
                continue
            code = "\n".join(block['body'].splitlines())
            if code.strip() and not _OUT_LINE_RE.search(code):
                out.append((terminal, code))
    return out
