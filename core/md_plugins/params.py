"""围栏 info string 参数区（``{key: value}``）的解析与格式化。

语法（docs/Markdown围栏插件系统.md §3.1，类 YAML）：

    ```flowchart { name: "发布流程", direction: "TD" }
    ```

- 参数区 = 插件名之后、同一行内的 ``{...}``；``}`` 后到行尾只允许空白。
- 条目 ``key: value`` 逗号分隔（引号感知：引号内的逗号不分隔）。
- value：裸字符串 / 单双引号字符串 / ``true``/``false`` → bool /
  ``["a", "b"]`` → list[str]。**不做数字强转**（路径 ``"123"`` 保持字符串）。
- 含空格/逗号/引号/花括号的值必须加引号；其余可裸写。
- 非法参数抛出 ValueError，由预览渲染为红色错误块。

本模块纯 stdlib、零 Qt，是参数区的**唯一**解析/格式化事实源：框架
（process.extract_plugin_fences）、识别正则后处理（flowchart_ai）与
生成端（build_flow_state_fence / 插入对话框 build_fence）全部经它，
勿在别处再抄一份解析。

**包内叶子，勿外移（用户指令：围栏插件代码一律放 core\\md_plugins 下）**。
它被 `core.md_plugins.task_list` / `core.md_plugins.flowchart_ai` 复用，而 md_plugins 包的
`__init__` 拉起 builtins、builtins 又 import 这两个模块——成环。解法是
这两个模块**在函数体内惰性 import**（`from core.md_plugins.params
import ...`），不在模块顶层：params 本身零第三方依赖，惰性导入时
包必然已初始化完成，任意 import 顺序都不炸。
"""

import re

# 合法键名：字母/下划线开头，后续字母数字下划线连字符
_KEY_RE = re.compile(r"^[A-Za-z_][\w\-]*$")

# 引号字符集合
_QUOTES = ("'", '"', '`')


def parse_params(body: str) -> dict:
    """解析参数区内部文本（不含外层花括号）为 dict。

    坏条目、重复键、未闭合括号或引号抛出 ValueError。
    """
    out: dict = {}
    for item in _split_items(body):
        item = item.strip()
        if not item:
            continue
        if ":" not in item:
            raise ValueError(f'参数缺少冒号：{item}')
        key, _, value = item.partition(":")
        key = key.strip()
        if not _KEY_RE.match(key):
            raise ValueError(f'参数名不合法：{key}')
        if key in out:
            raise ValueError(f'参数重复：{key}')
        parsed = _parse_value(value.strip())
        if parsed is None:
            continue
        out[key] = parsed
    return out


def parse_info_rest(rest: str) -> tuple[dict, str]:
    """只接受空参数或 { key: value }，非法语法抛出 ValueError。

    返回 (params, "")；第二项保留为调用接口占位，不再接受裸参数。
    """
    text = (rest or "").strip()
    if not text:
        return {}, ""
    if len(text) >= 2 and text.startswith("{") and text.endswith("}"):
        return parse_params(text[1:-1]), ""
    raise ValueError('不支持旧裸参数语法，请使用 { key: value } 参数区，例如 { name: "名称" }')


def format_params(params: dict) -> str:
    """dict → 参数区内部文本（不含外层花括号），与 parse_params 互逆。

    值需要引号时转义反斜杠和双引号，保证名称、路径等逐字往返。
    """
    parts = []
    for key, value in params.items():
        if value is None:
            continue
        parts.append(f"{key}: {_format_value(value)}")
    return ", ".join(parts)


def format_fence_info(name: str, params: dict) -> str:
    """插件名 + 参数区 → 完整 info string（``flow_status { name: "X" }``）。

    params 为空时只返回插件名（无参数可省略 ``{}``，§3.1 规则 3）。
    """
    body = format_params(params)
    if not body:
        return name
    return f"{name} {{ {body} }}"


# ———— 内部工具 ————


def _split_items(body: str) -> list[str]:
    """只按配对括号和引号外的逗号切分；反引号按等长字符组配对。"""
    items: list[str] = []
    buf: list[str] = []
    quote = ""
    stack: list[str] = []
    pairs = {'[': ']', '{': '}', '(': ')'}
    i = 0
    while i < len(body):
        ch = body[i]
        i += 1
        if ch == '\\' and i < len(body) and body[i] in "\\\"'`,":
            buf.extend((ch, body[i]))
            i += 1
            continue
        if ch == '`' and (not quote or quote.startswith('`')):
            end = i
            while end < len(body) and body[end] == '`':
                end += 1
            mark = body[i - 1:end]
            buf.append(mark)
            i = end
            if not quote:
                quote = mark
            elif quote == mark:
                quote = ''
            continue
        if quote:
            buf.append(ch)
            if ch == quote:
                quote = ""
            continue
        if ch in _QUOTES:
            quote = ch
            buf.append(ch)
            continue
        if ch in pairs:
            stack.append(pairs[ch])
        elif stack and ch == stack[-1]:
            stack.pop()
        elif ch in pairs.values():
            raise ValueError(f'括号不匹配：{ch}')
        if ch == "," and not stack:
            items.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    if quote:
        raise ValueError(f'引号未闭合：{quote}')
    if stack:
        raise ValueError(f'括号未闭合，缺少：{stack[-1]}')
    items.append("".join(buf))
    return items


def _parse_value(text: str):
    """单个 value 文本 → str / bool / list[str]；解析失败返回 None（条目跳过）。"""
    if not text:
        raise ValueError('参数值不能为空；空字符串请写 ""')
    if text[0] in ("'", '"'):
        pattern = re.escape(text[0]) + r'(?:\\.|[^\\' + re.escape(text[0]) + r'])*' + re.escape(text[0])
        if re.fullmatch(pattern, text) is None:
            raise ValueError('引号值之后存在多余内容，参数之间请使用逗号')
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1]
        values = []
        for item in _split_items(inner):
            item = item.strip()
            if not item:
                continue
            values.append(_unquote(item))
        return values
    if text in ("true", "false"):
        return text == "true"
    return _unquote(text)


def _unquote(text: str) -> str:
    """剥掉成对引号；仅解码引号和反斜杠转义，不解释路径中的 \\n/\\t。"""
    if text.startswith('`'):
        mark = re.match(r'`+', text).group(0)
        if len(text) >= len(mark) * 2 and text.endswith(mark):
            return text[len(mark):-len(mark)]
    if len(text) >= 2 and text[0] in _QUOTES and text[-1] == text[0]:
        quote = text[0]
        return re.sub(r'\\([\\' + re.escape(quote) + r'])', r'\1', text[1:-1])
    return text


def _needs_quote(text: str) -> bool:
    return (
        not text
        or any(ch in text for ch in ',"\'`{}[]()')
        or any(ch.isspace() for ch in text)  # 含空格（含内部空格）必须引号，§3.1 规则 2
        or text in ("true", "false")
    )


def _format_value(value) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(_format_value(v) for v in value) + "]"
    text = str(value)
    if _needs_quote(text):
        return '"' + text.replace('\\', '\\\\').replace('"', '\\"') + '"'
    return text
