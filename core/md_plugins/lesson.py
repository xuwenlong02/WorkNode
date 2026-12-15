"""Shared template expansion for lesson fences and legacy @LESSON references.

经验库按「一个经验一个文件夹」组织：经验名 = 文件夹名，入口是与文件夹同名的 ``.md``，
该经验自己的配套脚本放在一起；多个经验共用的脚本和材料放在经验库根目录::

    <经验库>/
      _tools/                      公共脚本（多个经验共用）
      sec-binary-check/            经验名
        sec-binary-check.md        入口
        sec_binary_check.py        该经验自己的配套脚本

入口由 :func:`lesson_entry` 定位；平铺在库根目录的 ``<经验名>.md`` 是旧写法，仍然可用。

经验文件可以用开头的 YAML front matter 声明自己，宿主不必为每个经验写死参数::

    ---
    description: 选择器里显示的一句话简介
    parameters:
      binaries: { label: 二进制文件, multiline: true, required: true }
      config_mode: { label: 配置模式, choices: [cmake, configure], default: cmake }
    ---

``parameters`` 的每个键对应正文里的一个模板变量：``label`` / ``placeholder`` 是
右键「插件设置」里的显示文字，``multiline`` 画多行输入框（每行一项，渲染时逐行
拼接），``choices`` 画下拉框（``labels`` 给选项配显示名），``default`` 是未填写时
的取值（带 ``choices`` 时即默认项），``required`` 让设置对话框保存前必须填写。
表单与渲染共用这一份声明（:class:`LessonParameter`）；没有 front matter 的存量
经验沿用 :data:`BUILTIN_PARAMETERS`。

参数涉及路径就不能原样替换：值的形态跟着占位符落在哪里走（:func:`_expand_lesson_body`）。
落在 ``wsl`` 围栏命令正文里的，盘符开头的绝对 Windows 路径换成 WSL 路径
（``E:\\a`` → ``/mnt/e/a``，:func:`core.md_plugins.exec_fences.to_wsl_paths`）；只做
分隔符归一时 ``E:/a`` 在 WSL 里是相对路径，当前目录下会凭空多出一个 ``E:``
（2026-12-01 真机：交付件经验的 PRODUCT_DIR）。其余位置——正文、powershell /
gitbash 围栏、围栏行上的 tag——只把反斜杠归一成斜杠。

唯一例外是显式交给 ``wslpath`` 的占位符（``$(wslpath -a '{{lesson_dir}}')``）：宿主
保持通用值、留给 ``wslpath`` 运行时转换。wslpath 把 ``/mnt/…`` 开头的输入当相对
路径再拼一层，已经转过形态的值不能再进它。
"""
from dataclasses import dataclass
import os
import re

from core.markdown.prose import prose_spans
from .exec_fences import EXEC_TERMINAL_ALIASES, to_wsl_paths
from .fences import allows_nesting, iter_fences


# ${NAME}（shell 风格，常见于命令正文）与 {{NAME}}、{NAME} 三种写法都是模板变量。
# ${NAME} 必须整体消费（含 $）：只匹配 {NAME} 会留下悬空 "$"，替换后的
# "$值" 在 bash 双引号里又被 shell 当变量展开成空串——用户输入
# PROJECT_DIR=openharmony_tpc_samples\ohos_rive 后路径识别错乱的根源。
_TEMPLATE_VARIABLE = re.compile(r"\$\{([^{}\r\n]+)\}|\{\{([^{}\r\n]+)\}\}|\{([^{}\r\n]+)\}")
# 显式交给 wslpath 的占位符：wslpath [-选项…] '{{x}}' / "$(wslpath -a '{{x}}')…"。
_WSLPATH_ARGUMENT = re.compile(
    r"(\bwslpath\b[ \t]*(?:-\w+[ \t]*)*)(['\"])(\$\{[^{}\r\n]+\}|\{\{[^{}\r\n]+\}\}|\{[^{}\r\n]+\})\2")
_BACKSLASH = "\\"

# 经验文件开头的 YAML front matter。只有解析成映射且含已知键时才算元数据：
# 以「--- 分隔线」开头的正文不能被当成元数据从渲染结果里剥掉。
_FRONT_MATTER = re.compile(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", re.DOTALL)
_FRONT_MATTER_KEYS = frozenset(("description", "parameters"))
_VARIABLE_NAME = re.compile(r"[A-Za-z_][\w-]*")
# 宿主自己提供的变量，不能在 front matter 里声明。
_RESERVED_VARIABLES = ("project", "lesson_dir", "library_dir")
# 其中两个目录变量完全由宿主填写，不作为用户输入出现：
# lesson_dir = 本经验所在的文件夹（自己的配套脚本），library_dir = 经验库根目录（公共脚本、材料）。
_HOST_DIR_VARIABLES = ("lesson_dir", "library_dir")
_PARAMETER_SPECS = ("label", "placeholder", "multiline", "required", "choices", "labels", "default")

BUILD_MODES = ("debug", "release")
DEFAULT_BUILD_MODE = "debug"


def _normalize_parameter(value):
    # 用户参数按路径语义使用（目录/仓库名/工具路径）：统一路径分隔符，
    # wsl/gitbash 命令里 \ 不是分隔符而是字面量。宿主自供的 project/lesson_dir
    # 在这里保持原样（绝对 Windows 路径，既有测试按逐字断言）；落进 wsl 围栏的
    # 值另按 WSL 路径形态取（_wsl_form）。
    if isinstance(value, str):
        return value.replace(_BACKSLASH, "/")
    if isinstance(value, (list, tuple)):
        return [v.replace(_BACKSLASH, "/") if isinstance(v, str) else v for v in value]
    return value


@dataclass(frozen=True)
class LessonParameter:
    """模板变量的输入声明。

    输入属性（key/label/placeholder/choices/required/multiline/choice_labels）与
    ``PluginEditDialog.ParameterField`` 同名同义——设置对话框直接拿它画表单；
    ``default`` 只在渲染期使用（下拉框首项「默认（…）」= 不写该参数）。
    """

    key: str
    label: str = ""
    placeholder: str = ""
    choices: tuple = ()
    required: bool = False
    multiline: bool = False
    choice_labels: tuple = ()
    default: object = None

    def resolve(self, value):
        """渲染期取值：未填写回落 ``default``；下拉项归一大小写并校验。"""
        if self.choices:
            text = "" if value is None or value == "" else str(value)
            text = text.strip().lower() or str(self.default).strip().lower()
            for choice in self.choices:
                if str(choice).lower() == text:
                    return choice
            options = " 或 ".join(str(choice) for choice in self.choices)
            raise ValueError(f"{self.label or self.key} {self.key} 必须是 {options}")
        if isinstance(value, (list, tuple)):
            return [item.strip() if isinstance(item, str) else item for item in value if str(item).strip()]
        if value is None or value == "":
            return self.default
        return value.strip() if isinstance(value, str) else value


# 未声明 front matter 的存量经验（flutter_test / deveco 等）沿用的内置声明。
BUILTIN_PARAMETERS = {
    "build_mode": LessonParameter(
        "build_mode", "编译模式", "默认（debug）", BUILD_MODES, default=DEFAULT_BUILD_MODE),
    "device": LessonParameter(
        "device", "目标设备",
        "默认（自动选择唯一设备）；安装/签名为 HDC 连接标识，运行/集成测试为 flutter devices 的设备 ID",
        default=""),
}


def _load_yaml(text: str):
    import yaml

    try:
        return yaml.safe_load(text)
    except yaml.YAMLError:
        return None


def split_front_matter(content: str) -> tuple[dict, str]:
    """经验文件 → (front matter 映射, 其后的正文)；没有可识别的元数据时映射为空。"""
    text = content.lstrip("﻿")
    match = _FRONT_MATTER.match(text)
    if match is None:
        return {}, content
    metadata = _load_yaml(match[1])
    if not isinstance(metadata, dict) or not _FRONT_MATTER_KEYS & metadata.keys():
        return {}, content
    return metadata, text[match.end():]


def _declared_parameter(key, spec) -> LessonParameter:
    key = str(key)
    if not _VARIABLE_NAME.fullmatch(key):
        raise ValueError(f"经验参数名不合法：{key!r}（字母或下划线开头，可含数字和连字符）")
    if key in _RESERVED_VARIABLES:
        raise ValueError(f"经验参数 {key} 是宿主保留名称，不能声明")
    if not isinstance(spec, dict):
        raise ValueError(f"经验参数 {key} 的声明必须是映射，例如 {key}: {{ label: 名称 }}")
    unknown = sorted(str(name) for name in spec if name not in _PARAMETER_SPECS)
    if unknown:
        raise ValueError(f"经验参数 {key} 含未知字段：{', '.join(unknown)}")
    choices = spec.get("choices") or ()
    if not isinstance(choices, (list, tuple)) or not all(isinstance(c, str) for c in choices):
        raise ValueError(f"经验参数 {key} 的 choices 必须是字符串列表")
    labels = spec.get("labels") or {}
    if not isinstance(labels, dict):
        raise ValueError(f"经验参数 {key} 的 labels 必须是映射（选项: 显示名）")
    stray_labels = sorted(str(choice) for choice in labels if choice not in choices)
    if stray_labels:
        raise ValueError(f"经验参数 {key} 的 labels 引用了 choices 之外的选项：{', '.join(stray_labels)}")
    default = spec.get("default")
    if choices:
        if default is not None and default not in choices:
            raise ValueError(f"经验参数 {key} 的 default 必须是 choices 之一")
    elif default is not None and not isinstance(default, (str, list, tuple)):
        raise ValueError(f"经验参数 {key} 的 default 必须是字符串或列表")
    multiline = bool(spec.get("multiline", False))
    if multiline and default is None:
        default = []
    placeholder = str(spec.get("placeholder") or "")
    if choices and not placeholder and default is not None:
        placeholder = f"默认（{default}）"
    return LessonParameter(
        key, str(spec.get("label") or key), placeholder, tuple(choices),
        bool(spec.get("required", False)), multiline,
        tuple((str(choice), str(text)) for choice, text in labels.items()), default)


def declared_parameters(metadata: dict) -> dict[str, LessonParameter]:
    """front matter 的 ``parameters`` → 声明表；写错时抛 ValueError 并指出是哪个参数。"""
    spec = metadata.get("parameters") or {}
    if not isinstance(spec, dict):
        raise ValueError("经验 front matter 的 parameters 必须是映射（参数名: 声明）")
    return {str(key): _declared_parameter(key, value) for key, value in spec.items()}


def lesson_parameters(content: str) -> dict[str, LessonParameter]:
    """经验声明的模板参数（front matter 覆盖同名内置声明）。"""
    metadata, _body = split_front_matter(content)
    return {**BUILTIN_PARAMETERS, **declared_parameters(metadata)}


def lesson_variables(content: str) -> tuple[str, ...]:
    """List editable template variables once, in their order of appearance."""
    _metadata, body = split_front_matter(content)
    variables = {}
    for match in _TEMPLATE_VARIABLE.finditer(body):
        name = match[1] or match[2] or match[3]
        # Only names representable by the fence parameter syntax are inputs.
        # The directory variables are always supplied by the host, never by the user.
        if name not in _HOST_DIR_VARIABLES and _VARIABLE_NAME.fullmatch(name):
            variables.setdefault(name, None)
    return tuple(variables)


def lesson_description(content: str) -> str:
    """Use explicit metadata, then prose, then a heading for the picker preview."""
    text = content.lstrip("﻿")
    match = _FRONT_MATTER.match(text)
    if match:
        metadata = _load_yaml(match[1])
        description = metadata.get("description", "") if isinstance(metadata, dict) else ""
        if isinstance(description, str) and description.strip():
            return " ".join(description.split())
        text = text[match.end():]
    heading = ""
    for start, end in prose_spans(text):
        paragraph = []
        for raw in text[start:end].splitlines():
            line = raw.strip()
            if not line:
                if paragraph:
                    return " ".join(paragraph)
                continue
            if re.match(r"^#{1,6}\s", line):
                heading = heading or re.sub(r"^#+\s+|\s+#+$", "", line)
                continue
            if line.startswith(("@", "|", "<")) or re.fullmatch(r"[-*_\s]{3,}", line):
                continue
            line = re.sub(r"^>\s*|^(?:[-+*]|\d+[.)])\s+", "", line)
            line = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", line)
            line = re.sub(r"<[^>]+>|[*`~]", "", line).strip()
            if line:
                paragraph.append(line)
        if paragraph:
            return " ".join(paragraph)
    return heading or "暂无描述"


LESSON_SUFFIX = ".md"
#: 找不到经验时给用户的提示：经验库里怎么放一个经验。
LESSON_ENTRY_HINT = "一个经验一个文件夹，入口是「经验名/经验名.md」；平铺在库根目录的「经验名.md」也仍然可用"


def lesson_entry(lesson_path: str, name: str) -> str:
    """经验 ``name`` 的入口文件路径。

    文件夹写法 ``<经验库>/<name>/<name>.md`` 优先，其次平铺的 ``<经验库>/<name>.md``；
    两处都没有时返回文件夹写法的路径——错误提示指向推荐位置。
    """
    in_folder = os.path.join(lesson_path, name, name + LESSON_SUFFIX)
    if (os.path.isfile(os.path.join(lesson_path, name, '.disabled')) or
            os.path.isfile(os.path.join(lesson_path, name + '.disabled'))):
        return os.path.join(lesson_path, '.disabled-lessons', name + LESSON_SUFFIX)
    if os.path.isfile(in_folder):
        return in_folder
    flat = os.path.join(lesson_path, name + LESSON_SUFFIX)
    return flat if os.path.isfile(flat) else in_folder


def list_lessons(lesson_path: str) -> list:
    """经验库里的全部经验 → ``[(经验名, 入口文件)]``，按经验名排序。

    文件夹里的经验和平铺的 ``.md`` 都列出，同名时文件夹里的优先；没有入口文件的
    文件夹（公共脚本、密钥材料等）不算经验。
    """
    if not os.path.isdir(lesson_path):
        return []
    entries = {}
    with os.scandir(lesson_path) as items:
        for item in items:
            if item.name.startswith(('.', '_')) or item.is_symlink():
                continue
            if item.is_dir():
                if os.path.isfile(os.path.join(item.path, '.disabled')):
                    continue
                entry = os.path.join(item.path, item.name + LESSON_SUFFIX)
                if os.path.isfile(entry):
                    entries[item.name] = entry
            elif item.is_file() and item.name.endswith(LESSON_SUFFIX) and item.name != LESSON_SUFFIX:
                if os.path.isfile(os.path.join(lesson_path, item.name[:-len(LESSON_SUFFIX)] + '.disabled')):
                    continue
                entries.setdefault(item.name[:-len(LESSON_SUFFIX)], item.path)
    return sorted(entries.items())


def expand_lesson_template(content, *, lesson_file, lesson_path="", project_path="", parameters=None):
    # 用户参数先归一路径分隔符（\→/）；宿主自供的 project 默认值与两个目录变量
    # 保持原样（绝对 Windows 路径，既有测试按逐字断言）。
    metadata, body = split_front_matter(content)
    values = {"project": project_path}
    for key, value in (parameters or {}).items():
        values[key] = _normalize_parameter(value)
    declared = {**BUILTIN_PARAMETERS, **declared_parameters(metadata)}
    for key in lesson_variables(body):
        if key in declared:
            values[key] = declared[key].resolve(values.get(key))
    lesson_file = os.path.abspath(lesson_file)
    values["lesson_dir"] = os.path.dirname(lesson_file)
    # 经验库根目录；没给 lesson_path 时按平铺经验库处理（入口文件就在库根目录）。
    values["library_dir"] = os.path.abspath(lesson_path or os.path.dirname(lesson_file))
    return _expand_lesson_body(body, values, {key: _wsl_form(value) for key, value in values.items()})


def _render_value(value, placeholder: str) -> str:
    # 多行参数（每行一项）按行拼接进命令正文；未提供的变量保持占位符原样。
    if isinstance(value, (list, tuple)):
        return "\n".join(str(item) for item in value)
    return str(value) if value is not None else placeholder


def _wsl_form(value):
    # 落进 wsl 围栏命令正文的取值：盘符绝对路径换成 /mnt/<盘>/…，反斜杠不再当分隔符
    if isinstance(value, str):
        return to_wsl_paths(value)
    if isinstance(value, (list, tuple)):
        return [to_wsl_paths(item) if isinstance(item, str) else item for item in value]
    return value


def _substitute(text, values):
    return _TEMPLATE_VARIABLE.sub(
        lambda match: _render_value(values.get(
            match.group(1) or match.group(2) or match.group(3)), match.group(0)),
        text,
    )


def _substitute_wsl(text, values, wsl_values):
    # wsl 围栏命令正文按 WSL 形态取值；显式交给 wslpath 的占位符保持通用值
    parts, cursor = [], 0
    for match in _WSLPATH_ARGUMENT.finditer(text):
        parts.extend((_substitute(text[cursor:match.start(3)], wsl_values),
                      _substitute(match.group(3), values)))
        cursor = match.end(3)
    parts.append(_substitute(text[cursor:], wsl_values))
    return ''.join(parts)


def _expand_lesson_body(text, values, wsl_values):
    """按围栏替换模板变量：同一个值在 wsl 围栏的命令正文里按 WSL 路径形态取，其余位置按通用值取。"""
    parts, cursor = [], 0
    for block in iter_fences(text):
        parts.append(_substitute(text[cursor:block.start()], values))
        cursor = block.end()
        whole = text[block.start():block.end()]
        if block['mark'].startswith('`') and EXEC_TERMINAL_ALIASES.get(block['info']) == 'wsl':
            # 只有命令正文按 WSL 形态取值；围栏行上的 tag 是显示文字，仍用通用值
            parts.extend((_substitute(text[block.start():block.start('body')], values),
                          _substitute_wsl(block['body'], values, wsl_values),
                          _substitute(text[block.end('body'):block.end()], values)))
        elif allows_nesting(whole):
            # 容器插件（tasklist / loop / action…）里的围栏属于别的任务或节点：
            # 逐层进去，各按各的终端取值
            parts.extend((_substitute(text[block.start():block.start('body')], values),
                          _expand_lesson_body(block['body'], values, wsl_values),
                          _substitute(text[block.end('body'):block.end()], values)))
        else:
            # 正文、普通代码块、其余插件围栏、powershell / gitbash 围栏：通用值
            parts.append(_substitute(whole, values))
    parts.append(_substitute(text[cursor:], values))
    return ''.join(parts)
