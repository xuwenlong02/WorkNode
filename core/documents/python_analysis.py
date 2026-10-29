"""Cheap versioned diagnostics/outline for a single unsaved Python buffer."""
import ast

from core.diagnostics.problems import Problem


def analyze_python(uri: str, text: str, version: int):
    problems, outline = [], []
    try:
        tree = ast.parse(text, filename=uri)
        def visit(node, prefix=""):
            for child in ast.iter_child_nodes(node):
                if isinstance(child, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                    name = prefix + child.name
                    outline.append((name, child.lineno, child.col_offset + 1))
                    visit(child, name + ".")
                else:
                    visit(child, prefix)
        visit(tree)
    except SyntaxError as exc:
        problems.append(Problem(uri, exc.lineno or 1, exc.offset or 1, "error", exc.msg,
                                "Python 语法（本机）", version=version))
    except (ValueError, RecursionError) as exc:
        problems.append(Problem(uri, 1, 1, "error", str(exc), "Python 语法（本机）", version=version))
    return uri, version, problems, outline
