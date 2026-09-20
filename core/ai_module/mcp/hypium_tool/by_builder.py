"""BY 选择器构建 —— 把工具命名参数翻译成 hypium 的位置传参 `By` 选择器。

SKILL 强制要求 hypium 按位置传参（禁 `key=value`，否则低级语法错误）。MCP 工具
对外用命名参数（模型友好），本模块内部一律转成 `By` 的位置调用，避免模型直接
生成 `BY.text(x, mp=y)` 这类错误。

注意：**工厂是 `hypium.BY` 这个 `By` 实例**（`from hypium import BY`），不是
`By` 类——`By.text`/`By.type` 都是**实例方法**（绑定到 BY 单例），在类上调用会
把第一个参数当作 self 出错。`BY.text(txt, mp)` 返回一个 `By` 实例，其上
`.type()`/`.clickable()` 等同样是实例方法，可链式组合。

同时落实 SKILL 陷阱 #3：**REGEXP 不支持** —— 文本匹配只暴露
EQUALS / CONTAINS / STARTS_WITH / ENDS_WITH，复杂正则让模型先拉组件列表本地过滤。
"""

from __future__ import annotations

from typing import Optional

# hypium 惰性保护：宿主没装 hypium 时本模块仍可 import（build_by 只在服务已确认
# available 后才被调用，届时 BY/MatchPattern 均已就位）。`from __future__ import
# annotations` 使 `By` 类型注解不会被求值，不会因 BY=None 而崩。
try:
    from hypium import BY
    from hypium.model import MatchPattern
    from hypium.uidriver.by import By
except Exception:  # noqa: BLE001 - hypium 未装 / 缺 hdc 依赖，仍可 import 本模块
    BY = None  # type: ignore[assignment,misc]
    MatchPattern = None  # type: ignore[assignment,misc]
    By = None  # type: ignore[assignment,misc]

# 允许的文本匹配方式（REGEXP / REGEXP_ICASE 故意不收）
_ALLOWED_TEXT_MATCH = {"EQUALS", "CONTAINS", "STARTS_WITH", "ENDS_WITH"}


def _require_hypium() -> None:
    """确认 hypium 可用（BY / MatchPattern 非 None），不可用抛清晰错误。"""
    if BY is None or MatchPattern is None or By is None:
        raise RuntimeError(
            "hypium 未安装或依赖缺失，无法构建 By 选择器：先 `pip install hypium` "
            "并确保 hdc（HarmonyOS Device Connector）可执行。"
        )


def _to_match_pattern(name: str) -> MatchPattern:
    """文本匹配名 → MatchPattern 枚举；不支持 REGEXP。"""
    _require_hypium()
    key = (name or "EQUALS").upper()
    if key not in _ALLOWED_TEXT_MATCH:
        raise ValueError(
            f"text_match 只支持 {sorted(_ALLOWED_TEXT_MATCH)}（REGEXP 不支持，"
            f"复杂匹配请先拉组件列表本地过滤）：got {name!r}"
        )
    return {"EQUALS": MatchPattern.EQUALS,
            "CONTAINS": MatchPattern.CONTAINS,
            "STARTS_WITH": MatchPattern.STARTS_WITH,
            "ENDS_WITH": MatchPattern.ENDS_WITH}[key]


def build_by(
    text: Optional[str] = None,
    text_match: str = "EQUALS",
    key: Optional[str] = None,
    id: Optional[str] = None,
    type: Optional[str] = None,
    description: Optional[str] = None,
    clickable: Optional[bool] = None,
    scrollable: Optional[bool] = None,
    enabled: Optional[bool] = None,
    focused: Optional[bool] = None,
    within: Optional[str] = None,
) -> By:
    """按命名参数构建一条 `By` 选择器（链式组合，全部按位置传给 hypium）。

    Args:
        text: 控件文本，配合 text_match 匹配。
        text_match: EQUALS / CONTAINS / STARTS_WITH / ENDS_WITH。
        key / id / type: 资源 id / 类型（如 TextInput、ComboBox、ListItem）。
        description: 可访问性描述（映射 accessibilityDescription）。
        clickable / scrollable / enabled / focused: 布尔属性过滤。
        within: 父控件文本 —— 只在「该父控件内」查找，用于嵌套场景。

    Returns:
        hypium `By` 选择器。至少需要一个匹配条件，否则抛错。
    """
    _require_hypium()
    by = _start_selector(text=text, text_match=text_match, key=key, id=id,
                         type=type, description=description)
    # 布尔属性链式追加
    if clickable is not None:
        by = by.clickable(clickable)
    if scrollable is not None:
        by = by.scrollable(scrollable)
    if enabled is not None:
        by = by.enabled(enabled)
    if focused is not None:
        by = by.focused(focused)
    if within:
        # 范围限定：只在 by 匹配到的父控件内再找本次选择器
        parent = _start_selector(text=within, text_match="EQUALS")
        by = by.within(parent)
    return by


def _start_selector(text=None, text_match="EQUALS", key=None, id=None,
                    type=None, description=None) -> By:
    """用第一个非空主匹配条件起头，其余链式拼到同一条 By 上。"""
    sel = None
    if text is not None:
        sel = BY.text(text, _to_match_pattern(text_match))
    elif description is not None:
        sel = BY.description(description, MatchPattern.EQUALS)
    elif key is not None:
        sel = BY.key(key)
    elif id is not None:
        sel = BY.id(id)
    elif type is not None:
        sel = BY.type(type)

    if sel is None:
        raise ValueError("build_by: 至少需要一个匹配条件（text/description/key/id/type）")
    # 次要条件链式追加，避免覆盖首个条件
    if text is not None:
        if type is not None:
            sel = sel.type(type)
        if key is not None:
            sel = sel.key(key)
        if id is not None:
            sel = sel.id(id)
        if description is not None:
            sel = sel.description(description, MatchPattern.EQUALS)
    elif description is not None:
        if type is not None:
            sel = sel.type(type)
    return sel
