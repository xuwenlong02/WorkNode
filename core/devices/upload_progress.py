"""Observe the destination while the owned HDC/ADB upload client is running."""
from pathlib import Path


_PROBE = '''p=$1
if [ -d "$p" ]; then p="${p%/}/$2"; fi
if [ -f "$p" ]; then stat -c '%s %y %i' "$p" 2>/dev/null; fi
exit 0'''


def push_with_progress(service, device, source, target, progress=None):
    if progress is None:
        return service.push(device, source, target)
    source = Path(source)
    total = source.stat().st_size
    transferred = 0
    def report(value, phase='sending'):
        progress(dict(transferred=value, total=total, phase=phase))
    def probe(timeout):
        try:
            output = service.shell(device, ['sh', '-c', _PROBE,
                'worknode-upload-progress', str(target), source.name], timeout=timeout)
            size, separator, signature = output.strip().partition(' ')
            if separator and size.isdecimal() and signature:
                return (int(size), signature)
        except (RuntimeError, OSError):
            pass  # A write-only destination must still accept an upload.
        return None
    report(0)
    baseline = probe(2)
    changed = baseline is None
    def tick(remaining):
        nonlocal transferred, changed
        current = probe(min(2, remaining))
        if current is None:
            report(None)
            return
        changed = changed or current != baseline
        if not changed:
            report(None)  # Do not mistake an existing destination for new data.
            return
        transferred = max(transferred, min(total, current[0]))
        report(transferred)
    # Large uploads can legitimately exceed the short command timeout.
    output = service.push(device, source, target, timeout=3600, on_tick=tick)
    report(total, 'verifying')
    return output
