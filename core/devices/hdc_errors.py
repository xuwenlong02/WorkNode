"""HDC can reject a request before any device shell or transfer starts."""
import re


class SandboxUnavailableError(RuntimeError):
    def __init__(self, bundle, detail):
        self.bundle = bundle
        super().__init__('应用调试沙箱尚不可用（' + bundle + '）：' + detail)


def check_hdc_rejection(output, bundle='', label='HDC 命令被拒绝'):
    failure = re.search(r'^\s*\[fail\].*$', output, re.IGNORECASE | re.MULTILINE)
    if not failure:
        return
    detail = failure.group().strip()
    if bundle:
        scoped = re.fullmatch(r'\[fail\]\[E003001\]\s*(?:Invalid bundle name:\s*' + re.escape(bundle)
            + r'|The specified bundle name "' + re.escape(bundle)
            + r'" is not a debug application or the debug application path does not exist)', detail, re.IGNORECASE)
        if scoped:
            raise SandboxUnavailableError(bundle, detail)
    raise RuntimeError(label + '：' + detail)
