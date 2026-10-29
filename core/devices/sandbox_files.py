"""An immutable file transport scoped to one HDC debug application's mount."""
import base64
import re
import shlex
import threading

from .hdc_errors import SandboxUnavailableError
from .sandbox_lifecycle import ensure_debug_sandbox


def checked_bundle(device, bundle):
    if (device.platform != 'harmony' or not isinstance(bundle, str) or len(bundle) > 255
            or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z0-9_]+)+', bundle)):
        raise ValueError('应用沙箱需要有效的 Harmony 调试应用包名')
    return bundle


class SandboxFileService:
    def __init__(self, service, bundle):
        self.base = service
        self.bundle = bundle
        self._recovery_lock = threading.Lock()

    def _call(self, method, device, *args, **kwargs):
        try:
            return method(device, *args, bundle=self.bundle, **kwargs)
        except SandboxUnavailableError as exc:
            if exc.bundle != self.bundle:
                raise
        # Only a verified HDC pre-execution rejection can trigger this retry.
        # Timeouts, cancellations and errors from an executed command propagate.
        with self._recovery_lock:
            ensure_debug_sandbox(self.base, device, self.bundle)
        return method(device, *args, bundle=self.bundle, **kwargs)

    @staticmethod
    def _path(path):
        # The debug mount is the shell's working directory, not a filesystem chroot.
        # Always retain the './' prefix so '/data/...' cannot escape to device root.
        return '.' + path if isinstance(path, str) and path.startswith('/') else path

    def shell(self, device, args, timeout=20):
        checked_bundle(device, self.bundle)
        script = shlex.join([self._path(arg) for arg in args])
        # HDC's -b parser consumes a quoting layer. Transfer the actual argv as
        # ASCII, then parse it once inside the application's working directory.
        encoded = base64.b64encode(script.encode('utf-8')).decode('ascii')
        runner = 'command -v base64 >/dev/null && printf %s ' + encoded + '|base64 -d|sh'
        return self._call(self.base.shell, device, ['sh', '-c', runner], timeout=timeout)

    def push(self, device, local, remote, timeout=120, *, on_tick=None):
        checked_bundle(device, self.bundle)
        options = dict(on_tick=on_tick) if on_tick is not None else {}
        return self._call(self.base.push, device, local, self._path(remote), timeout=timeout, **options)

    def pull(self, device, remote, local, timeout=120):
        checked_bundle(device, self.bundle)
        return self._call(self.base.pull, device, self._path(remote), local, timeout=timeout)
