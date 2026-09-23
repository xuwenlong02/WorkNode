"""Nested Markdown fence scanner."""
import re

_FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})")


class FenceState:
    """追踪是否处于代码围栏内，避免把代码块里的 `####`/`- [ ]` 误当章节/任务。

    **嵌套感知（勿回退）**：记住开启的那一串反引号/波浪号，只有「裸的、等长的、同种」
    围栏行才算关闭。朴素的「见围栏行就翻转」在嵌套时是错的——外层 4 反引号里装一个
    3 反引号的块（任务卡片里的 `flow_status` 状态清单正是这种）会被内层的开/闭各翻转
    一次，于是块内的 `- [ ]` 被当成任务、任务正文被提前切断。

    精确等长与 ``core/md_plugins/process._PLUGIN_FENCE_RE``、``flowchart_ai._find_fences``
    三处是同一条规则。3 个套 3 个在 Markdown 语法层无法区分，不为其加特例。
    """

    def __init__(self) -> None:
        self._mark = ""  # "" = 不在围栏内；否则为开启的那一串

    @property
    def in_fence(self) -> bool:
        return bool(self._mark)

    def update(self, line: str) -> bool:
        """根据当前行更新围栏状态，返回进入/退出围栏那一行是否为围栏线。"""
        stripped = line.strip()
        if not self._mark:
            m = _FENCE_OPEN_RE.match(stripped)
            if m is None:
                return False
            self._mark = m.group(1)  # 开启（允许带 info string）
            return True
        # 关闭：与**开启那一串**逐字相同（比当前行的串长则不算——那是内层围栏）
        if stripped == self._mark:
            self._mark = ""
            return True
        return False

