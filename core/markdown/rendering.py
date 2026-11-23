"""Python-Markdown rendering without repeatedly copying a large fenced document."""
import markdown
from markdown.extensions import Extension
from markdown.extensions.attr_list import get_attrs_and_remainder
from markdown.extensions.fenced_code import FencedBlockPreprocessor


class _BatchedFences(FencedBlockPreprocessor):
    def run(self, lines):
        text = '\n'.join(lines)
        matches = list(self.FENCED_BLOCK_RE.finditer(text))
        # Invalid attributes use upstream's recovery, which can rescan inside a fence.
        if any(match['attrs'] and get_attrs_and_remainder(match['attrs'])[1] for match in matches):
            return super().run(lines)
        parts, cursor = [], 0
        for match in matches:
            parts.append(text[cursor:match.start()])
            # Reuse the upstream renderer, escaping, attributes and HTML stash.
            # It now copies only this fence, rather than the entire remaining document.
            parts.append('\n'.join(super().run(match.group(0).split('\n'))))
            cursor = match.end()
        parts.append(text[cursor:])
        return ''.join(parts).split('\n')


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
