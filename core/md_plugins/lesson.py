"""Shared template expansion for lesson fences and legacy @LESSON references."""
import os
import re
from core.markdown.prose import prose_spans


_TEMPLATE_VARIABLE = re.compile(r"\{\{([^{}\r\n]+)\}\}|\{([^{}\r\n]+)\}")
BUILD_MODES = ('debug', 'release')
DEFAULT_BUILD_MODE = 'debug'


def lesson_variables(content: str) -> tuple[str, ...]:
    """List editable template variables once, in their order of appearance."""
    variables = {}
    for match in _TEMPLATE_VARIABLE.finditer(content):
        name = match[1] or match[2]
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
    values = {"project": project_path, **(parameters or {})}
    if 'build_mode' in lesson_variables(content):
        mode = str(values.get('build_mode') or DEFAULT_BUILD_MODE).strip().lower() or DEFAULT_BUILD_MODE
        if mode not in BUILD_MODES:
            raise ValueError('编译模式 build_mode 必须是 debug 或 release')
        values['build_mode'] = mode
    values["lesson_dir"] = os.path.dirname(os.path.abspath(lesson_file))
    return _TEMPLATE_VARIABLE.sub(
        lambda match: str(values.get(match.group(1) or match.group(2), match.group(0))),
        content,
    )
