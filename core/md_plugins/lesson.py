"""Shared template expansion for lesson fences and legacy @LESSON references."""
import os
import re
from core.markdown.prose import prose_spans


# ${NAME}（shell 风格，常见于命令正文）与 {{NAME}}、{NAME} 三种写法都是模板变量。
# ${NAME} 必须整体消费（含 $）：只匹配 {NAME} 会留下悬空 "$"，替换后的
# "$值" 在 bash 双引号里又被 shell 当变量展开成空串——用户输入
# PROJECT_DIR=openharmony_tpc_samples\ohos_rive 后路径识别错乱的根源。
_TEMPLATE_VARIABLE = re.compile(r"\$\{([^{}\r\n]+)\}|\{\{([^{}\r\n]+)\}\}|\{([^{}\r\n]+)\}")

# 用户参数按路径语义使用（目录/仓库名/工具路径）：统一路径分隔符，
# wsl/gitbash 命令里 \ 不是分隔符而是字面量。宿主自供的 project/lesson_dir
# 保持原样（绝对 Windows 路径，既有测试按逐字断言）。
_BACKSLASH = "\\"


def _normalize_parameter(value):
    if isinstance(value, str):
        return value.replace(_BACKSLASH, "/")
    if isinstance(value, (list, tuple)):
        return [v.replace(_BACKSLASH, "/") if isinstance(v, str) else v for v in value]
    return value


BUILD_MODES = ('debug', 'release')
DEFAULT_BUILD_MODE = 'debug'


def lesson_variables(content: str) -> tuple[str, ...]:
    """List editable template variables once, in their order of appearance."""
    variables = {}
    for match in _TEMPLATE_VARIABLE.finditer(content):
        name = match[1] or match[2] or match[3]
        # Only names representable by the fence parameter syntax are inputs.
        # lesson_dir is always supplied by the host, never by the user.
        if name != 'lesson_dir' and re.fullmatch(r'[A-Za-z_][\w-]*', name):
            variables.setdefault(name, None)
    return tuple(variables)


def lesson_description(content: str) -> str:
    """Use explicit metadata, then prose, then a heading for the picker preview."""
    content = content.lstrip("\ufeff")
    metadata = re.match(r"\A---\s*\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", content, re.DOTALL)
    if metadata:
        import yaml
        try:
            value = yaml.safe_load(metadata[1])
            description = value.get("description", "") if isinstance(value, dict) else ""
            if isinstance(description, str) and description.strip():
                return " ".join(description.split())
        except yaml.YAMLError:
            pass
        content = content[metadata.end():]
    heading = ""
    for start, end in prose_spans(content):
        paragraph = []
        for raw in content[start:end].splitlines():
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


def expand_lesson_template(content, *, lesson_file, project_path="", parameters=None):
    # 用户参数先归一路径分隔符（\→/）；宿主自供的 project 默认值与 lesson_dir
    # 保持原样（绝对 Windows 路径，既有测试按逐字断言）。
    values = {"project": project_path}
    for key, value in (parameters or {}).items():
        values[key] = _normalize_parameter(value)
    if 'build_mode' in lesson_variables(content):
        mode = str(values.get('build_mode') or DEFAULT_BUILD_MODE).strip().lower() or DEFAULT_BUILD_MODE
        if mode not in BUILD_MODES:
            raise ValueError('编译模式 build_mode 必须是 debug 或 release')
        values['build_mode'] = mode
    if 'device' in lesson_variables(content):
        # 设备参数（HDC 连接标识 / Flutter 设备 ID）：多设备时由用户指定，缺省空串 =
        # 自动选择唯一设备（启动器的 -Device 对空值不转发，单设备行为不变）。
        values['device'] = str(values.get('device') or '').strip()
    values["lesson_dir"] = os.path.dirname(os.path.abspath(lesson_file))
    return _TEMPLATE_VARIABLE.sub(
        lambda match: str(values.get(
            match.group(1) or match.group(2) or match.group(3), match.group(0))),
        content,
    )
