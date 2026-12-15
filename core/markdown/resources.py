"""Optional read boundary for document hosts that share rendered local resources."""
from contextlib import contextmanager
from contextvars import ContextVar

_guard = ContextVar('markdown_resource_guard', default=None)


@contextmanager
def document_resource_scope(guard):
    token = _guard.set(guard)
    try:
        yield
    finally:
        _guard.reset(token)


def check_document_resource(path):
    guard = _guard.get()
    if guard is not None and not guard(path):
        raise ValueError('文件不在共享文档范围内，或超过预览大小限制')
