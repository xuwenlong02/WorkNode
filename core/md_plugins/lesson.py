"""Shared template expansion for lesson fences and legacy @LESSON references."""
import os
import re


def expand_lesson_template(content, *, lesson_file, project_path="", parameters=None):
    values = {"project": project_path, **(parameters or {})}
    values["lesson_dir"] = os.path.dirname(os.path.abspath(lesson_file))
    return re.sub(
        r"\{\{([^{}\r\n]+)\}\}|\{([^{}\r\n]+)\}",
        lambda match: str(values.get(match.group(1) or match.group(2), match.group(0))),
        content,
    )
