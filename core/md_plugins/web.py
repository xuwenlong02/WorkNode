"""web 围栏插件：网络请求的定义、渲染与响应排版（当前实现 http / https）。

把一次网络请求写在一处：协议、地址、方法、解析配置写在参数区，围栏正文是请求体::

    ```web { protocol: http, address: "192.168.1.10:8080/api/status", format: json }
    ```

    ```web { protocol: https, method: POST, address: "https://example.com/api/query",
             headers: ["Content-Type: application/json"], select: "$.data" }
    {"device": "camera"}
    ```

渲染成「▶ + 请求行」的可折叠块，点 ▶ 由宿主在预览内部发送（``ui/preview_web.py``），
结果块显示状态行和按解析配置排版的响应；**非 2xx 的响应体是接口对这次请求的说明，原样显示、
不按 ``select`` / ``fields`` 取值**。本模块只有纯逻辑：围栏 → :class:`WebRequest`、
HTML、:class:`WebResponse` 的排版；不发请求、不依赖 Qt。mqtt / tcp / udp 等协议留了参数位，
``protocol`` 写了会提示暂未实现。

参数（info string 的 ``{ key: value }``，语法见 params.py）：

- ``protocol``：``http`` / ``https``；省略时取地址里的协议，地址里也没写就按 ``http``
- ``address``（必填）：完整的 URL，或 ``IP:端口[/路径]``
- ``method``：GET（默认）/ POST / PUT / PATCH / DELETE / HEAD / OPTIONS
- ``headers``：请求头列表，每项 ``"名称: 值"``
- ``timeout``：超时秒数，默认 30
- ``verify``：https 是否校验证书，默认 ``true``
- ``redirects``：是否跟随跳转，默认 ``true``
- ``proxy``：是否走系统 / 环境变量里配置的代理，默认 ``false``（局域网里的设备直连更可靠）
- ``format``：响应按什么解析——``auto``（默认，看 Content-Type）/ ``json`` / ``csv`` / ``text``
- ``select``：JSONPath，只显示命中的部分（如 ``$.data``）
- ``fields``：输出字段，每项 ``"标签: JSONPath"``；取到一组记录后按 ``layout`` 排版
- ``layout``：输出字段怎么排——``table``（默认，表格）/ ``list``（逐条：一条记录一个条目，每个字段一行
  「标签: 值」，长内容不截断）/ ``custom``（按 ``template`` 排）；写了 ``template`` 就按自定义
- ``template``：条目模板，每条记录照着它输出一遍，``{{标签}}`` 引用 ``fields`` 里的标签；一行写一个
  字符串，多行写成列表（每项一行）
- ``cell_width``：表格（``layout: table``）单元最宽多少列（默认 40，汉字算 2）；``0`` = 不截断
- ``output``：把完整响应体（未解析、未截断）另存到项目内的这个文件——内容多、或者要留作产物时用
- ``name``：块标题里显示的名称
"""

from __future__ import annotations

import csv
import io
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, fields
from html import escape
from urllib.parse import urlsplit

from .plugin import PluginContext

#: 已实现的协议
PROTOCOLS = ("http", "https")
#: 参数位里预留的协议：写了得到「暂未实现」的提示，而不是「未知协议」
PLANNED_PROTOCOLS = ("mqtt", "tcp", "udp", "ws", "wss", "coap", "modbus")
METHODS = ("GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS")
FORMATS = ("auto", "json", "csv", "text")
PARAMS = ("protocol", "address", "method", "headers", "timeout", "verify", "redirects", "proxy",
          "format", "select", "fields", "layout", "template", "cell_width", "output", "name")
#: 输出版式（``fields`` 取出的记录怎么排）：表格 / 逐条 / 按条目模板
LAYOUTS = ("table", "list", "custom")
LAYOUT_LABELS = {"table": "表格", "list": "逐条", "custom": "自定义"}
#: 条目模板里的占位符：``{{标签}}``，标签是 ``fields`` 里冒号前面的那一段
_PLACEHOLDER_RE = re.compile(r"\{\{([^{}]+)\}\}")

#: 执行器键：渲染时写进 code_blocks 的 ``terminal``，宿主按它找到 HTTP 执行器
EXECUTOR = "web"
DEFAULT_PROTOCOL = "http"
DEFAULT_TIMEOUT = 30.0
MAX_TIMEOUT = 600.0
#: 响应体最多显示这么多字符（落盘的也是这一份）
MAX_BODY_CHARS = 60_000
#: 表格单元最宽（终端列宽，汉字算 2）
CELL_WIDTH = 40
#: 响应头的名字里命中这些词，值就打码（令牌、口令不进日志）
SENSITIVE = ("authorization", "cookie", "token", "secret", "password", "passwd",
             "apikey", "api-key", "credential", "signature", "session")
#: 这些类型的响应体不当文字显示
BINARY_TYPES = ("image", "video", "audio", "font")
BINARY_SUBTYPES = ("octet-stream", "zip", "pdf", "x-tar", "gzip", "x-7z-compressed",
                   "x-rar-compressed", "wasm", "java-archive")
#: 非 2xx 时补在响应体后面的一句排查方向（接口自己的说明排在前面；没有列到的状态码不补）
STATUS_HINTS = {
    401: "检查请求头里的认证信息：令牌 / 账号有没有写对、有没有过期（常见写法「Authorization: Bearer 令牌」）",
    403: "认证信息被认了，但没有权限：看令牌的权限范围、仓库或资源的访问权限、IP 白名单",
    404: "检查地址里的路径和资源是否存在；有些接口对无权访问的资源也返回 404",
}
#: 这些状态码下把「这次请求带的认证头长什么样」也写进结果（只给请求头名、关键字和长度，不给值）
AUTH_STATUSES = (401, 403)

_URL_SCHEME = re.compile(r"^([A-Za-z][A-Za-z0-9+.-]*)://")
_HEADER_NAME = re.compile(r'^[^\s:]+$')
_SCHEME_WORD = re.compile(r"[A-Za-z]{1,12}$")


# ---------------------------------------------------------------- 请求


@dataclass(frozen=True)
class WebRequest:
    """围栏描述的一次请求（参数区 + 正文解析后的结果）。"""

    protocol: str
    address: str              # 用户写的地址原样（显示用）
    url: str                  # 带协议的完整地址（发送用）
    method: str = "GET"
    headers: tuple[tuple[str, str], ...] = ()
    body: str = ""
    timeout: float = DEFAULT_TIMEOUT
    verify: bool = True
    redirects: bool = True
    proxy: bool = False
    format: str = "auto"
    select: str = ""
    fields: tuple[tuple[str, str], ...] = ()
    layout: str = "table"             # table / list / custom（见 LAYOUTS）
    template: tuple[str, ...] = ()    # custom 版式的条目模板，每项一行
    cell_width: int = CELL_WIDTH    # 表格单元最宽（终端列宽）；0 = 不截断
    output: str = ""                # 完整响应体另存到项目内的这个文件（相对路径）；空 = 不另存
    name: str = ""

    @property
    def label(self) -> str:
        """块标题：``HTTP GET — 地址 · 名称``。"""
        return f"HTTP {self.method} — {self.address}" + (f" · {self.name}" if self.name else "")

    def payload(self) -> dict:
        """登记进 code_blocks 的形态，宿主的执行器用 :meth:`from_payload` 还原。"""
        return asdict(self)

    @classmethod
    def from_payload(cls, data: dict | None, body: str | None = None) -> "WebRequest":
        """从 :meth:`payload` 的形态还原；``body`` 不为空值时替换请求体（预览里改过的）。"""
        values = {item.name: (data or {}).get(item.name, item.default) for item in fields(cls)}
        values["headers"] = tuple(tuple(pair) for pair in values["headers"])
        values["fields"] = tuple((str(label), str(path)) for label, path in values["fields"])
        values["template"] = tuple(values["template"] or ())
        if body is not None:
            values["body"] = body
        return cls(**values)


def address_scheme(address: str) -> str:
    """地址开头写的协议（小写，如 ``https``）；没写协议返回空串。

    引导表单的「协议」下拉靠它跟地址走：插件要求 ``protocol`` 与地址里的写法一致，
    地址自带协议时以地址为准（表单默认 http，地址填 ``https://…`` 又没改下拉就会被判参数有误）。
    """
    found = _URL_SCHEME.match((address or "").strip())
    return found.group(1).lower() if found else ""


def parse_web(content: str, args: dict | None) -> WebRequest:
    """围栏正文 + 参数区 → :class:`WebRequest`；写错了抛 ValueError（预览显示红色错误块）。"""
    args = args or {}
    unknown = sorted(set(args) - set(PARAMS))
    if unknown:
        raise ValueError(f"web 围栏的未知参数：{'、'.join(unknown)}（可用：{'、'.join(PARAMS)}）")
    address = _text(args.get("address"))
    if not address:
        raise ValueError("web 围栏需要 address（完整的 URL，或 IP:端口/路径）")
    given = _text(args.get("protocol")).lower()
    scheme = address_scheme(address)
    if scheme and scheme not in PROTOCOLS:
        raise _unsupported(scheme)
    if scheme and given and given != scheme:
        raise ValueError(f"protocol 写的是 {given}，地址里却是 {scheme}://，两者要一致")
    protocol = scheme or given or DEFAULT_PROTOCOL
    if protocol not in PROTOCOLS:
        raise _unsupported(protocol)
    url = address if scheme else f"{protocol}://{address}"
    parts = urlsplit(url)
    if not parts.netloc or any(char.isspace() for char in address):
        raise ValueError(f"address 不像地址：{address}（应写成 https://主机/路径 或 IP:端口/路径）")
    try:
        parts.port
    except ValueError:
        raise ValueError(f"address 的端口无效：{address}") from None

    method = (_text(args.get("method")) or "GET").upper()
    if method not in METHODS:
        raise ValueError(f"method 无效：{method}（可用：{' / '.join(METHODS)}）")
    headers = tuple(_pairs(args.get("headers"), "请求头"))
    _check_credentials(headers)
    kind = (_text(args.get("format")) or "auto").lower()
    if kind not in FORMATS:
        raise ValueError(f"format 无效：{kind}（可用：{' / '.join(FORMATS)}）")
    select = _text(args.get("select"))
    if select:
        _check_path(select, "select")
    table = tuple(_pairs(args.get("fields"), "fields"))
    for label, path in table:
        if not path:
            raise ValueError(f"fields 要写成「列名: JSONPath」：{label}")
        _check_path(path, f"fields 的「{label}」")
    layout = _layout(args, table)
    return WebRequest(
        protocol=protocol, address=address, url=url, method=method, headers=headers,
        body=(content or "").replace("\r\n", "\n").strip("\n"),
        timeout=_seconds(args.get("timeout")), verify=_flag(args.get("verify"), "verify", True),
        redirects=_flag(args.get("redirects"), "redirects", True), proxy=_flag(args.get("proxy"), "proxy", False),
        format=kind, select=select, fields=table, layout=layout,
        template=_template_lines(args.get("template"), table, layout),
        cell_width=_count(args.get("cell_width"), "cell_width", CELL_WIDTH),
        output=_output_path(args.get("output")), name=_text(args.get("name")))


# ---------------------------------------------------------------- 渲染


def render_web(content: str, ctx: PluginContext) -> str:
    """web 围栏 → 可折叠请求块；请求规格登记进 ctx.code_blocks 供宿主执行。"""
    request = parse_web(content, ctx.args)
    index = len(ctx.code_blocks)
    ctx.code_blocks.append({
        "code": request.body, "lang": "web", "terminal": EXECUTOR,
        "payload": {"label": f"围栏 · HTTP {request.method}", "request": request.payload()},
    })
    return build_web_html(request, index)


def build_web_html(request: WebRequest, index: int) -> str:
    """请求块 HTML：结构同 exec 的可折叠代码块（结果块靠 ``code-<index>`` 找到落点）。"""
    meta = []
    if request.headers:
        meta.append(("请求头", "\n".join(f"{name}: {value}" for name, value in request.headers)))
    parse = [text for text in (
        {"auto": "", "json": "按 JSON", "csv": "按 CSV 表格", "text": "按纯文本"}[request.format],
        _fields_note(request) if request.fields else "",
        _cell_width_note(request.cell_width) if request.fields and request.layout == "table" else "",
        f"只取 {request.select}" if request.select else "") if text]
    if parse:
        meta.append(("解析", "；".join(parse)))
    if request.output:
        meta.append(("另存", request.output))
    options = f"超时 {request.timeout:g} 秒"
    if request.protocol == "https":
        options += "，校验证书" if request.verify else "，不校验证书"
    options += "，跟随跳转" if request.redirects else "，不跟随跳转"
    if request.proxy:
        options += "，走系统代理"
    meta.append(("选项", options))
    rows = "".join(
        f'<div class="web-meta-row"><span class="web-meta-key">{_esc(key)}</span>'
        f'<pre class="web-meta-value">{_esc(value)}</pre></div>'
        for key, value in meta)
    return (
        '<div class="collapsible-code-block web-block">\n<details>\n<summary>\n<div class="exec-bar">\n'
        f'<button class="exec-btn exec-btn-web" title="{_esc(f"发送请求（HTTP {request.method} {request.url}）")}" '
        f'onclick="event.stopPropagation(); onExecClicked({index}, \'{EXECUTOR}\')">▶</button>\n'
        f'<span class="exec-label" title="{_esc(request.url)}">{_esc(request.label)}</span>\n'
        '</div>\n</summary>\n'
        + (f'<div class="web-meta">\n{rows}</div>\n' if rows else '')
        + '<div class="web-body-label">请求体</div>\n'
        f'<pre class="web-body"><code id="code-{index}" class="language-{_body_lang(request.body)}" '
        f'contenteditable="plaintext-only" spellcheck="false">{_esc(request.body)}</code></pre>\n'
        '</details>\n</div>\n'
    )


def _fields_note(request: WebRequest) -> str:
    """请求块「解析」行里对输出字段的说明：取哪几个字段、按什么版式排（表格是默认值，也写出来）。"""
    labels = "、".join(label for label, _ in request.fields)
    return f"{LAYOUT_LABELS[request.layout]}显示（{labels}）"


def _cell_width_note(cell_width: int) -> str:
    """请求块「解析」行里对表格单元宽度的说明（默认宽度不提）。"""
    if cell_width == CELL_WIDTH:
        return ""
    return "表格单元不截断" if cell_width == 0 else f"表格单元最宽 {cell_width} 列"


# ---------------------------------------------------------------- 取值（JSONPath）


def select_json(data, path: str) -> list:
    """JSONPath 取值，返回全部命中；表达式无效抛 ValueError。"""
    import jsonpath_ng.ext
    from jsonpath_ng.exceptions import JSONPathError

    expression = path.strip()
    if not expression.startswith("$"):
        expression = "$." + expression.lstrip(".")
    try:
        return [match.value for match in jsonpath_ng.ext.parse(expression).find(data)]
    except JSONPathError as exc:
        raise ValueError(f"JSONPath 无效：{path}（{_first_line(exc)}）") from exc


def _check_path(path: str, what: str) -> None:
    try:
        select_json({}, path)
    except ValueError as exc:
        raise ValueError(f"{what}：{exc}") from None
    except ImportError:
        raise ValueError(f"{what} 用到 JSONPath，本机缺少 jsonpath-ng：执行 pip install -r requirements.txt 补上") from None


# ---------------------------------------------------------------- 响应排版


@dataclass(frozen=True)
class WebResponse:
    """一次请求拿回的结果，宿主的执行器填好后交给 :meth:`render` 排版。"""

    status: int
    reason: str = ""
    headers: tuple[tuple[str, str], ...] = ()
    content_type: str = ""
    text: str = ""            # 已解码的响应体（二进制内容为空）
    size: int = 0             # 收到的字节数
    elapsed: float = 0.0      # 秒
    binary: bool = False
    truncated: bool = False   # 超过上限，没有读完

    def ok(self) -> bool:
        return 200 <= self.status < 300

    def status_text(self) -> str:
        """结果块的状态行，如 ``✅ HTTP 200 OK · 0.32 秒``。"""
        mark = "✅" if self.ok() else "⚠️" if 300 <= self.status < 400 else "❌"
        reason = f" {self.reason}" if self.reason else ""
        return f"{mark} HTTP {self.status}{reason} · {self.elapsed:.2f} 秒"

    def exit_code(self) -> int:
        """落进执行器约定的退出码：2xx 算成功，其余状态码都算失败。"""
        return 0 if self.ok() else 1

    def render(self, request: WebRequest) -> str:
        head = f"HTTP {self.status}{(' ' + self.reason) if self.reason else ''}"
        head += f" · {self.elapsed:.2f} 秒 · {human_size(self.size)}"
        if self.content_type:
            head += f" · {self.content_type}"
        listing = [f"  {name}: {mask_header(name, value)}" for name, value in self.headers]
        return "\n".join([head, "响应头:", *listing]) + "\n\n" + render_body(request, self)


def render_body(request: WebRequest, response: WebResponse) -> str:
    """响应体正文：二进制 / 空 / 超限给说明；非 2xx 时响应体是接口对这次请求的说明，原样给出、
    不按 ``select`` / ``fields`` 取值（否则错误信息被「没有匹配的数据」盖住，只剩一句状态码），
    末尾另给一句排查方向、认证被拒时带出这次请求的认证头写法；其余按 ``format`` 解析排版。"""
    notes = []
    if response.truncated:
        notes.append(f"响应体超过 {human_size(response.size)}，只读取了前面一部分")
    ok = response.ok()
    tail = []
    if not ok:
        hint = STATUS_HINTS.get(response.status, "")
        if hint:
            tail.append(f"提示：{hint}")
        if response.status in AUTH_STATUSES:
            # 认证被拒最常见的原因是请求头没带、带错了写法：把这次的写法摆出来（不给值本身）
            tail.append(f"本次请求的认证头：{describe_auth_headers(request)}")
    if response.binary:
        kind = f"，类型 {response.content_type}" if response.content_type else ""
        notes.append(f"（二进制内容：{human_size(response.size)}{kind}，不显示）")
        return "\n".join([*notes, *tail])
    if not response.text.strip():
        return "\n".join([*notes, "（空响应体）", *tail])
    if ok:
        kind = request.format
        if kind == "auto":
            kind = sniff_format(response.content_type)
    else:
        # 显式 format: text 仍按原文；其余看响应体像不像 JSON（csv 表格对一段错误说明没有意义）
        kind = "text" if request.format == "text" or sniff_format(response.content_type) != "json" else "json"
        notes.append("（接口返回的是错误：响应体原样显示，不按 select / fields 取值）")
    if kind == "json":
        rendered = _render_json(request, response.text, pick=ok)
    elif kind == "csv":
        rendered = render_table_rows(list(csv.reader(io.StringIO(response.text))), request.cell_width)
    else:
        rendered = response.text
    return "\n".join([*notes, _clip("\n".join([rendered.rstrip("\n"), *tail]))])


def describe_auth_headers(request: WebRequest) -> str:
    """请求里认证类请求头的写法，如 ``Authorization: Bearer <24 字符>``——只给请求头名、
    关键字和长度，不输出值本身（结果会落日志）。没有认证类请求头时如实说明。"""
    found = []
    for name, value in request.headers:
        if mask_header(name, value) == value:
            continue                       # 不涉及认证的请求头不提
        scheme, credential = _split_auth_value(value)
        found.append(f"{name}: {scheme + ' ' if scheme else ''}{_credential_shape(credential)}")
    return "；".join(found) or "没有带认证相关的请求头"


def _split_auth_value(value: str) -> tuple[str, str]:
    """认证类请求头的值拆成 (关键字, 凭证)：``Bearer abc`` → ``("Bearer", "abc")``；
    第一段不像关键字（太长 / 带数字）或没有空格时，凭证就是整个值、关键字为空串。"""
    scheme, space, secret = value.partition(" ")
    return (scheme, secret) if space and _SCHEME_WORD.match(scheme) else ("", value)


def _credential_wrapper(credential: str) -> str:
    """凭证两头多包了一层什么（没有返回空串）：``尖括号``（示例占位符的写法）或 ``引号``（抄写时带上的）。"""
    if credential.startswith("<") and credential.endswith(">") and len(credential) >= 2:
        return "尖括号"
    if len(credential) >= 2 and credential[0] == credential[-1] and credential[0] in "\"'":
        return "引号"
    return ""


_WRAPPER_MARKS = {"尖括号": "< >", "引号": "\" 或 '"}


def _credential_shape(secret: str) -> str:
    """凭证在结果里的样子：长度 + 一眼能看出的抄写问题（引号、尖括号是连占位符一起抄进来的）。"""
    wrapper = _credential_wrapper(secret)
    return f"<{len(secret)} 字符" + (f"，两头带着{wrapper}" if wrapper else "") + ">"


def _check_credentials(headers: list[tuple[str, str]]) -> None:
    """认证类请求头的值两头包着尖括号 / 引号 = 示例里的占位符写法被原样抄了进来，直接判参数有误。

    真机（2026-12-04）：示例写的是 ``Authorization: Bearer <令牌>``，用户换成真实令牌时只换了里面的字、
    尖括号没去，服务端只回一句 401、看不出原因。发出去之前就在本地说清楚，比让接口报 401 强。
    只查认证类的头（名字命中 SENSITIVE）：``From`` / ``Referer`` 里的尖括号是合法写法。"""
    for name, value in headers:
        if mask_header(name, value) == value:
            continue
        wrapper = _credential_wrapper(_split_auth_value(value)[1])
        if wrapper:
            raise ValueError(
                f"请求头 {name} 的值两头包着一层{wrapper}（{_WRAPPER_MARKS[wrapper]}）：这是示例里占位符的写法"
                f"（如 Bearer <令牌>），换成真实的令牌 / 账号时要把{wrapper}一起去掉")


def sniff_format(content_type: str) -> str:
    """没写 ``format`` 时按 Content-Type 猜：JSON / CSV，其余都当纯文本。"""
    main = content_type.split(";")[0].strip().lower()
    if main.endswith(("json", "+json")):
        return "json"
    if main.endswith(("csv", "comma-separated-values")):
        return "csv"
    return "text"


def is_binary_type(content_type: str) -> bool:
    main, _, sub = content_type.split(";")[0].strip().lower().partition("/")
    return main in BINARY_TYPES or sub in BINARY_SUBTYPES


def looks_binary(data: bytes) -> bool:
    """没有类型可参考时的判断：前 4 KB 里控制字符（制表、换行、回车除外）过一成就当二进制。"""
    sample = data[:4096]
    if not sample:
        return False
    control = sum(1 for byte in sample if byte < 32 and byte not in (9, 10, 13))
    return control > len(sample) / 10


def mask_header(name: str, value: str) -> str:
    lowered = name.lower()
    return "****" if any(word in lowered for word in SENSITIVE) else value


def human_size(size: int) -> str:
    value = float(size)
    for unit in ("B", "KB", "MB", "GB"):
        if value < 1024 or unit == "GB":
            return f"{value:.0f} {unit}" if unit == "B" else f"{value:.1f} {unit}"
        value /= 1024
    return f"{value:.1f} GB"


def render_table_rows(rows: list[list], width: int = CELL_WIDTH) -> str:
    """二维文字 → 对齐的表格（第一行是表头）；不足两行时逐行列出。``width`` = 单元最宽列数，0 = 不截断。"""
    if not rows:
        return "（没有数据）"
    if len(rows) < 2:
        return "\n".join(", ".join(str(cell) for cell in row) for row in rows)
    return render_table([str(cell) for cell in rows[0]], rows[1:], width)


def render_table(headers: list[str], rows: list[list], width: int = CELL_WIDTH) -> str:
    """表头 + 数据行 → 等宽对齐的文本表格（汉字占两列，超过 ``width`` 的单元截断加 …，空值留白；
    ``width`` 为 0 不截断——表格会按最长单元撑宽）。"""
    table = [[_cell(cell) for cell in row] + [""] * (len(headers) - len(row)) for row in rows]
    sizes = [_display_width(cell) for cell in headers]
    for row in table:
        sizes = [max(size, _display_width(cell)) for size, cell in zip(sizes, row)]
    if width:
        sizes = [min(size, width) for size in sizes]

    def line(cells):
        return "  ".join(_pad(_cut(cell, size), size) for cell, size in zip(cells, sizes)).rstrip()

    return "\n".join([line(headers), "-" * (sum(sizes) + 2 * (len(headers) - 1)), *(line(row) for row in table)])


def _render_json(request: WebRequest, text: str, pick: bool = True) -> str:
    """响应体按 JSON 排版；``pick`` 为真时先按 ``select`` / ``fields`` 取值（错误响应不取，见 render_body）。"""
    try:
        data = json.loads(text)
    except ValueError:
        return "（响应体不是合法 JSON，按原文显示）\n" + text
    try:
        if pick and request.fields:
            return _render_fields(data, request.fields, request.cell_width, request.layout, request.template)
        if pick and request.select:
            return render_values(select_json(data, request.select), request.cell_width)
    except ValueError as exc:
        return f"（{_first_line(exc)}，改为显示整个响应体）\n" + _pretty(data)
    return _pretty(data)


def _render_fields(data, fields: tuple[tuple[str, str], ...], width: int = CELL_WIDTH,
                   layout: str = "table", template: tuple[str, ...] = ()) -> str:
    """``fields`` 取出的记录按 ``layout`` 排版；没有取到记录时三种版式都只给一句说明。"""
    columns = [select_json(data, path) for _, path in fields]
    notes = [f"列「{label}」没有取到值" for (label, _), found in zip(fields, columns) if not found]
    height = max((len(found) for found in columns), default=0)
    if not height:
        return "\n".join(["（没有匹配的数据）", *notes])
    rows = []
    for index in range(height):
        # 只命中一值的列每行重复；这一行没有对应值的留白（见 render_table）
        rows.append([found[0] if len(found) == 1 else found[index] if index < len(found) else None for found in columns])
    labels = [label for label, _ in fields]
    if layout == "list":
        body = _render_list(labels, rows)
    elif layout == "custom":
        body = _render_template(labels, rows, template)
    else:
        body = render_table(labels, rows, width)
    return "\n".join([body, *notes])


def _render_list(labels: list[str], rows: list[list]) -> str:
    """逐条：一条记录一个条目，每个输出字段一行「标签: 值」。

    长内容不截断；值里的换行保留，续行对齐到值的那一列。排法本身就是 Markdown 列表，
    复制进文档能直接当列表用。
    """
    width = max((_display_width(label) for label in labels), default=0)
    blocks = []
    for row in rows:
        lines = []
        for label, value in zip(labels, row):
            head = f"{_pad(label, width)}: "
            lines.append(head + _cell(value).replace("\n", "\n  " + " " * _display_width(head)))
        blocks.append("- " + "\n  ".join(lines))
    return "\n".join(blocks)


def _render_template(labels: list[str], rows: list[list], template: tuple[str, ...]) -> str:
    """自定义：每条记录照条目模板输出一遍，``{{标签}}`` 换成这条记录里该字段的值（没有的留空）。"""
    return "\n".join(_expand_template(template, dict(zip(labels, row))) for row in rows)


def _expand_template(template: tuple[str, ...], values: dict) -> str:
    return "\n".join(
        _PLACEHOLDER_RE.sub(lambda match: _cell(values.get(match.group(1).strip())), line)
        for line in template)


def render_values(values: list, width: int = CELL_WIDTH) -> str:
    """``select`` 命中的值：单个值原样显示（JSON）；字典列表 → 表格；标量 → 逐行。"""
    if not values:
        return "（没有匹配的数据）"
    if len(values) == 1 and isinstance(values[0], (dict, list)):
        return _pretty(values[0])
    if all(isinstance(value, dict) for value in values):
        keys = list(dict.fromkeys(key for value in values for key in value))
        return render_table(keys, [[value.get(key) for key in keys] for value in values], width)
    if any(isinstance(value, dict) for value in values):
        return _pretty(values)
    return "\n".join(_cell(value) for value in values)


# ---------------------------------------------------------------- 内部工具


def _unsupported(protocol: str) -> ValueError:
    supported = " / ".join(PROTOCOLS)
    if protocol in PLANNED_PROTOCOLS:
        return ValueError(f"协议 {protocol} 暂未实现：目前支持 {supported}")
    return ValueError(f"未知协议：{protocol}（目前支持 {supported}）")


def _text(value) -> str:
    return "" if value is None else str(value).strip()


def _pairs(value, what: str) -> list[tuple[str, str]]:
    """``["名称: 值", …]``（单个字符串也行）→ ``[(名称, 值), …]``。"""
    items = value if isinstance(value, list) else [value]
    pairs = []
    for item in items:
        text = _text(item)
        if not text:
            continue
        name, sep, rest = text.partition(":")
        name = name.strip()
        if not sep or not _HEADER_NAME.match(name):
            raise ValueError(f"{what} 要写成「名称: 值」：{text}")
        pairs.append((name, rest.strip()))
    return pairs


def _flag(value, key: str, default: bool) -> bool:
    if value is None:
        return default
    if isinstance(value, bool):
        return value
    raise ValueError(f"{key} 要写 true 或 false")


def _seconds(value) -> float:
    if value is None or value == "":
        return DEFAULT_TIMEOUT
    try:
        seconds = float(str(value).strip())
    except ValueError:
        raise ValueError(f"timeout 要是秒数：{value}") from None
    if not 0 < seconds <= MAX_TIMEOUT:
        raise ValueError(f"timeout 要在 0 到 {MAX_TIMEOUT:g} 秒之间：{value}")
    return seconds


def _count(value, key: str, default: int) -> int:
    """非负整数参数（没写取默认值）；``0`` 的含义由各参数自己定（``cell_width`` = 不截断）。"""
    if value is None or value == "":
        return default
    if isinstance(value, bool):
        raise ValueError(f"{key} 要是 0 或正整数：{value}")
    try:
        number = int(str(value).strip())
    except ValueError:
        raise ValueError(f"{key} 要是 0 或正整数：{value}") from None
    if number < 0:
        raise ValueError(f"{key} 要是 0 或正整数：{value}")
    return number


def _output_path(value) -> str:
    """``output``：完整响应体另存的位置——只收项目内的相对路径（盘符 / 开头斜杠 / ``..`` 都不要）。"""
    path = _text(value)
    if not path:
        return ""
    replaced = path.replace("\\", "/")
    if replaced.startswith("/") or re.match(r"^[A-Za-z]:", replaced) or ".." in replaced.split("/"):
        raise ValueError(f"output 要是项目内的相对路径（如 .worknode/output/comments.json）：{path}")
    return path


def _layout(args: dict, table: tuple[tuple[str, str], ...]) -> str:
    """``layout``：table（默认）/ list / custom。写了 ``template`` 就按自定义——用户不必再记着把版式也改掉。

    版式和模板都是给 ``fields``（输出字段）排版用的，没有输出字段时写了就是写错了，当场说清楚。
    """
    given = (_text(args.get("layout")) or "").lower()
    if given and given not in LAYOUTS:
        raise ValueError(
            f"layout 无效：{given}（可用：table 表格 / list 逐条 / custom 自定义）")
    if args.get("template"):
        if given == "list":
            raise ValueError("layout 是 list（逐条）时就不用再写 template 了；要自己排就把 layout 改成 custom")
        layout = "custom"
    else:
        layout = given or "table"
    if layout != "table" and not table:
        raise ValueError("layout / template 要和 fields（输出字段，每项「标签: JSONPath」）一起用")
    return layout


def _template_lines(value, table: tuple[tuple[str, str], ...], layout: str) -> tuple[str, ...]:
    """``template``：一行写一个字符串，多行写成列表（每项一行）。占位符 ``{{标签}}`` 必须是 fields 里的标签。

    行首的缩进原样保留（Markdown 的续行靠缩进），只去行尾空白、丢掉空行。
    """
    items = value if isinstance(value, list) else ([] if value is None else [value])
    lines = tuple(text for text in (item.rstrip() if isinstance(item, str) else _text(item) for item in items)
                  if text.strip())
    if layout != "custom":
        return ()
    if not lines:
        raise ValueError(
            'layout 是 custom（自定义版式）时要写 template，例如 template: "- {{标签}}: {{内容}}"（多行写成列表）')
    unknown = sorted({name.strip() for name in _PLACEHOLDER_RE.findall("\n".join(lines))}
                     - {label for label, _ in table})
    if unknown:
        raise ValueError("template 里的 " + "、".join(f"{{{{{name}}}}}" for name in unknown)
                         + " 不是 fields 里定义的标签（标签是每项冒号前面的那一段）")
    return lines


def _body_lang(body: str) -> str:
    head = body.lstrip()
    if head.startswith(("{", "[")):
        return "json"
    if head.startswith("<"):
        return "xml"
    return "text"


def _esc(text: str) -> str:
    return escape(str(text), quote=True)


def _first_line(exc) -> str:
    return str(exc).strip().splitlines()[0] if str(exc).strip() else type(exc).__name__


def _pretty(data) -> str:
    return json.dumps(data, ensure_ascii=False, indent=2)


def _scalar(value) -> str:
    return value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _cell(value) -> str:
    """表格 / 清单里的一个值：空值留白，标量按原样（数字、布尔用 JSON 写法），其余压成一行 JSON。"""
    if value is None:
        return ""
    if isinstance(value, (str, int, float, bool)):
        return _scalar(value)
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def _display_width(text: str) -> int:
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in text)


def _cut(text: str, limit: int) -> str:
    if _display_width(text) <= limit:
        return text
    kept, width = [], 0
    for char in text:
        size = 2 if unicodedata.east_asian_width(char) in "WF" else 1
        if width + size > limit - 1:
            break
        kept.append(char)
        width += size
    return "".join(kept) + "…"


def _pad(text: str, width: int) -> str:
    return text + " " * max(0, width - _display_width(text))


def _clip(text: str) -> str:
    """响应体排版结果超过 ``MAX_BODY_CHARS`` 只留前面一部分——结果块和落盘日志里都是这一份；
    要完整的在参数区写 ``output`` 另存（那条路不截断）。"""
    if len(text) <= MAX_BODY_CHARS:
        return text
    return (text[:MAX_BODY_CHARS] + f"\n…（共 {len(text)} 字符，只显示前 {MAX_BODY_CHARS} 个；"
            "要完整的内容，在参数区加 output: \"文件路径\" 把响应体另存成文件）")
