"""Bounded declaration facts from already parsed nodes; never infer missing types."""
import ast
import inspect
import re


MAX_DECLARATIONS = 8
_COMMENT_TYPES = {'comment', 'line_comment', 'block_comment'}
_WRAPPERS = {'decorated_definition', 'export_statement', 'lexical_declaration',
             'variable_declaration', 'type_declaration'}


def _field(node, *names):
    return next((child for name in names
                 if (child := node.child_by_field_name(name)) is not None), None)


def _text(source, node):
    return source[node.start_byte:node.end_byte].decode('utf-8', 'replace') if node is not None else ''


def _declarator(node):
    """Find the callable declarator through C/C++ pointer/reference wrappers."""
    current = node
    while current is not None:
        if current.type == 'function_declarator':
            return current
        current = _field(current, 'declarator')
    return node


def _leading_comments(node, source):
    anchor = node
    while anchor.parent is not None and anchor.parent.type in _WRAPPERS:
        anchor = anchor.parent
    comments = []
    previous = anchor.prev_named_sibling
    while previous is not None and previous.type in _COMMENT_TYPES:
        # A trailing comment belongs to the preceding statement, not this definition.
        preceding = previous.prev_named_sibling
        if preceding is not None and preceding.end_point[0] == previous.start_point[0]:
            break
        if anchor.start_point[0] - previous.end_point[0] > 1:
            break
        comments.append(_text(source, previous))
        anchor, previous = previous, previous.prev_named_sibling
    lines = []
    for comment in reversed(comments):
        comment = re.sub(r'^/\*+|\*/$', '', comment.strip())
        lines.extend(re.sub(r'^\s*(?://+|#+|\*)\s?', '', line).rstrip()
                     for line in comment.splitlines())
    return '\n'.join(lines)


def _documentation(node, source, language):
    if language == 'python':
        body = _field(node, 'body')
        children = [child for child in body.named_children if child.type not in _COMMENT_TYPES] if body else []
        if children and children[0].type == 'expression_statement':
            expression = children[0].named_children
            if expression and expression[0].type in ('string', 'concatenated_string'):
                try:
                    value = ast.literal_eval(_text(source, expression[0]))
                    if isinstance(value, str):
                        return inspect.cleandoc(value)
                except (ValueError, SyntaxError):
                    pass
    return _leading_comments(node, source)


def declaration_metadata(node, source, language, kind):
    """Extract signatures and two nonempty documentation lines without reading bodies."""
    truncated = []

    def bounded(value, field, maximum):
        if len(value) > maximum:
            truncated.append(field)
        return value[:maximum]

    callable_node = node
    value = _field(node, 'value')
    if value is not None and value.type in ('arrow_function', 'function_expression'):
        callable_node = value
    declarator = _declarator(callable_node) if language in ('c', 'cpp') else callable_node
    parameters = _field(declarator, 'parameters', 'parameter')
    params = []
    if kind in ('function', 'method', 'constructor', 'field', 'operator', 'destructor') and parameters is not None:
        children = parameters.named_children if parameters.type != 'identifier' else [parameters]
        children = [child for child in children if child.type not in _COMMENT_TYPES]
        if len(children) > 64:
            truncated.append('params')
        params = [bounded(_text(source, child).strip(), 'params', 256) for child in children[:64]]
    returns = _field(callable_node, 'return_type', 'result')
    if returns is None and language == 'java' and kind == 'method':
        returns = _field(callable_node, 'type')
    return_text = _text(source, returns).strip().removeprefix(':').strip()
    if language in ('c', 'cpp') and declarator.type == 'function_declarator':
        trailing = next((child for child in declarator.named_children if child.type == 'trailing_return_type'), None)
        return_text = (_text(source, trailing).removeprefix('->').strip() if trailing is not None else
                       source[node.start_byte:declarator.start_byte].decode('utf-8', 'replace').strip())
        return_text = re.sub(r'\b(?:static|extern|inline|constexpr|consteval|friend|virtual|explicit)\b\s*', '', return_text).strip()
    body = _field(callable_node, 'body')
    if body is None:
        body = next((child for child in callable_node.named_children
                     if child.type in ('block', 'class_body', 'compound_statement', 'field_declaration_list')), None)
    end = body.start_byte if body is not None else node.end_byte
    header = source[node.start_byte:end].decode('utf-8', 'replace').strip().rstrip(':;').rstrip()
    header = header.removesuffix('=>').rstrip()
    documentation = _documentation(node, source, language)
    lines = [line.strip() for line in documentation.splitlines() if line.strip()]
    if len(lines) > 2:
        truncated.append('doc')
    return dict(signature=bounded(header, 'signature', 1500), params=params,
                returns=bounded(return_text, 'returns', 500),
                doc=bounded('\n'.join(lines[:2]), 'doc', 600),
                metadata_truncated=sorted(set(truncated)))
