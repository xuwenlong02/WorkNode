"""Python-Markdown rendering without repeatedly copying a large fenced document.

带前缀的围栏（列表项、任务正文里的 ``` 代码块）Python-Markdown 不认：上游
``fenced_code`` 的正则要求围栏顶格，带缩进的 ``` 会被当成行内代码的起止符，整块代码
变成一段行内文字——mermaid 图「渲染失败」的根因就在这里，和图的语法无关。
:class:`_BatchedFences` 在把文本交给上游之前先把这类围栏抬出来：内容按容器前缀
去掉缩进后交给上游生成占位符，占位符行保留原前缀，代码块留在原来的列表项里。
"""
import re
from typing import Optional

import markdown
from markdown.extensions import Extension
from markdown.extensions.attr_list import get_attrs_and_remainder
from markdown.extensions.fenced_code import FencedBlockPreprocessor

_TAB = 4
#: 列表条目行：内容缩进 = 条目文字的起始列。
_LIST_ITEM_RE = re.compile(r'^(?P<lead>[ \t]*)(?P<marker>[-*+]|\d{1,9}[.)])(?P<gap>[ \t]+)')
#: 顶层围栏开行（原样留给上游）。
_TOP_FENCE_RE = re.compile(r'^(`{3,}|~{3,})')
#: 带前缀的围栏开行：缩进，或引用标记（`>`、`> >`，前后空白随意）加缩进。
_PREFIXED_FENCE_RE = re.compile(
    r'^(?P<prefix>(?:[ \t]*>[ \t]?)+[ \t]*|[ \t]+)(?P<fence>`{3,}|~{3,})(?P<info>[^\n]*)$')
_QUOTE_PREFIX_RE = re.compile(r'(?:[ \t]*>[ \t]?)*')
_COMMENT_LINE = re.compile(r'^[ \t]*<!--.*-->[ \t]*$')


def _lead_width(line: str) -> int:
    """行首空白折算成的列数（制表符按 4 计）。"""
    stripped = line.lstrip(' \t')
    return len(line[:len(line) - len(stripped)].expandtabs(_TAB))


def _list_content_indent(line: str) -> Optional[int]:
    """列表条目行的内容缩进；不是条目行返回 None。"""
    match = _LIST_ITEM_RE.match(line)
    if not match:
        return None
    return (len(match['lead'].expandtabs(_TAB)) + len(match['marker'])
            + len(match['gap'].expandtabs(_TAB)))


def _list_context(lines, index: int, indent: int):
    """缩进为 ``indent`` 的围栏行与上方列表条目的关系。

    顶格缩进 ≥ 4 的围栏在 Markdown 里是「缩进代码块」里的字面量，不是围栏；只有落在
    某个条目正文的缩进上时才是围栏。向上找到第一个缩进小于 ``indent`` 的非空行，它必须
    正是那个条目的条目行。返回：

    - ``"nested"``：围栏仍在条目里；
    - ``"detached"``：条目和围栏之间隔着整行注释——就地编辑插的分界注释就在顶格，
      解析到它时列表已经结束，围栏不再属于任何条目；
    - ``None``：不在列表条目里。
    """
    comment_seen = False
    for line in reversed(lines[:index]):
        if _COMMENT_LINE.match(line):
            comment_seen = True
            continue
        if not line.strip():
            continue
        if line.lstrip(' \t').startswith('>'):
            return None
        if _lead_width(line) < indent:
            if _list_content_indent(line) != indent:
                return None
            return 'detached' if comment_seen else 'nested'
    return None


def _drop_indent(text: str, indent: int) -> str:
    """去掉 ``text`` 开头至多 ``indent`` 列的空白，多出的缩进留给代码本身。"""
    kept, used = [], 0
    for char in text:
        if used < indent and char in ' \t':
            used += _TAB if char == '\t' else 1
            continue
        kept.append(char)
    return ''.join(kept)


class _BatchedFences(FencedBlockPreprocessor):
    def run(self, lines):
        text = '\n'.join(lines)
        text = self._lift_prefixed_fences(text)
        matches = list(self.FENCED_BLOCK_RE.finditer(text))
        # Invalid attributes use upstream's recovery, which can rescan inside a fence.
        # 抬出来的围栏此时已是占位符行，不含反引号，上游的重扫碰不到它们。
        if any(match['attrs'] and get_attrs_and_remainder(match['attrs'])[1] for match in matches):
            return super().run(text.split('\n'))
        parts, cursor = [], 0
        for match in matches:
            parts.append(text[cursor:match.start()])
            # Reuse the upstream renderer, escaping, attributes and HTML stash.
            # It now copies only this fence, rather than the entire remaining document.
            parts.append('\n'.join(super().run(match.group(0).split('\n'))))
            cursor = match.end()
        parts.append(text[cursor:])
        return ''.join(parts).split('\n')

    def _stash(self, fence_lines) -> str:
        """把一个顶格的围栏交给上游渲染，返回它存进 htmlStash 的占位符。

        上游没认出这个围栏时会把围栏行原样返回，此时返回空串，由调用方保持原文。
        """
        rendered = super().run(fence_lines)
        return next((line for line in rendered if line.strip() and not _TOP_FENCE_RE.match(line)), '')

    def _lift_prefixed_fences(self, text: str) -> str:
        """带前缀的围栏 → 空行 + 前缀+占位符 + 空行；顶层围栏整块原样留给上游。"""
        lines = text.split('\n')
        out, index = [], 0
        while index < len(lines):
            line = lines[index]
            top = _TOP_FENCE_RE.match(line)
            if top:
                # 顶层围栏：按上游的闭合规则整块跳过，内容里的缩进 ``` 不是围栏。
                closing = re.compile(r'^' + re.escape(top.group(1)) + r'[ \t]*$')
                end = index + 1
                while end < len(lines) and not closing.match(lines[end]):
                    end += 1
                if end < len(lines):
                    out.extend(lines[index:end + 1])
                    index = end + 1
                    continue
                # 上游找不到顶格闭行时，按 Markdown 的规则再找一次缩进 ≤ 3 格的闭行，并把它
                # 顶格化。任务正文的首行被去掉了缩进、后面的行还带着缩进，就是这种形态：
                # ```mermaid / 「  stateDiagram-v2」/「  ```」。此前上游不认，整块退化成行内代码。
                relaxed = re.compile(r'^ {0,3}' + re.escape(top.group(1)) + r'[ \t]*$')
                end = next((at for at in range(index + 1, len(lines)) if relaxed.match(lines[at])), None)
                if end is None:
                    out.extend(lines[index:])
                    break
                out.extend(lines[index:end] + [lines[end].lstrip()])
                index = end + 1
                continue
            prefixed = _PREFIXED_FENCE_RE.match(line)
            if prefixed:
                indent = self._fence_indent(prefixed['prefix'])
                quoted = '>' in prefixed['prefix']
                context = None if quoted else _list_context(lines, index, indent)
                split = None
                if quoted or context or indent < _TAB:
                    split = self._split_prefixed(lines, index, prefixed, indent)
                if split is not None:
                    end, code = split
                    placeholder = self._stash(
                        [prefixed['fence'] + prefixed['info'], *code, prefixed['fence']])
                    if placeholder:
                        # Python-Markdown 只把缩进 ≥ 4 格的后续块归进上一个列表条目：
                        # 条目正文的缩进更小时，占位符行改用 4 格缩进，代码块才能留在条目里。
                        if context == 'nested':
                            width = max(indent, _TAB)
                        elif context == 'detached':
                            width = 0  # 列表已被中间的注释截断：当普通代码块放在列表之后
                        else:
                            width = indent
                        markers = re.sub(r'[ \t]+$', '', prefixed['prefix']) if quoted else ''
                        out.extend(['', markers + ' ' * width + placeholder, ''])
                        index = end + 1
                        continue
            out.append(line)
            index += 1
        return '\n'.join(out)

    @staticmethod
    def _fence_indent(prefix: str) -> int:
        """围栏相对所在容器的缩进。

        引用前缀（``> ``）里紧跟 ``>`` 的那个空白是标记自带的分隔符，不算缩进。
        """
        tail = prefix.rpartition('>')[2]
        if '>' in prefix:
            return max(0, len(tail.expandtabs(_TAB)) - (1 if tail else 0))
        return len(tail.expandtabs(_TAB))

    def _split_prefixed(self, lines, index, opener, indent):
        """围栏正文各行去掉容器前缀。

        返回 ``(闭行下标, 代码行)``；没找到闭行、或正文里出现了缩进回落到容器之外的
        非空行（这个围栏其实没有闭合），返回 None——保持与上游一致，不当成代码块。
        闭行相对容器最多再缩进 3 格（Markdown 的闭合规则）。
        """
        quoted = '>' in opener['prefix']
        closing = re.compile(r' {0,3}' + re.escape(opener['fence'][0])
                            + '{%d,}[ \t]*$' % len(opener['fence']))
        code = []
        for at in range(index + 1, len(lines)):
            line = lines[at]
            if not line.strip():
                code.append('')
                continue
            if quoted:
                rest = _drop_indent(line[len(_QUOTE_PREFIX_RE.match(line).group(0)):], indent)
            else:
                if _lead_width(line) < indent:
                    return None
                rest = _drop_indent(line, indent)
            if closing.fullmatch(rest):
                return at, code
            code.append(rest)
        return None


class _BatchFencedCode(Extension):
    def extendMarkdown(self, md):
        try:
            processor = md.preprocessors['fenced_code_block']
        except KeyError:
            return
        # Leave third-party processors (including their subclasses) untouched.
        if type(processor) is FencedBlockPreprocessor:
            md.preprocessors.register(_BatchedFences(md, processor.config), 'fenced_code_block', 25)


def markdown_to_html(text, *, extensions=(), **options):
    return markdown.markdown(text, extensions=[*(extensions or ()), _BatchFencedCode()], **options)
