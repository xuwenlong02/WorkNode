"""Compile and exercise the actual Harmony input queue without connecting to a device."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from core.devices.mirroring.harmony import compile_bridge
from core.devices.mirroring.models import MirrorOptions
from core.devices.service import get_device_service


def main():
    command = compile_bridge(get_device_service(), MirrorOptions())
    java = Path(command[0])
    javac = java.with_name('javac.exe' if os.name == 'nt' else 'javac')
    classpath = command[command.index('-cp') + 1]
    harness = ROOT / 'tests/fixtures/mirroring/MirrorInputPerformance.java'
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    with tempfile.TemporaryDirectory(prefix='worknode-input-performance-') as directory:
        compiled = subprocess.run([str(javac), '--release', '21', '-encoding', 'UTF-8',
            '-cp', classpath, '-d', directory, str(harness)], capture_output=True,
            text=True, encoding='utf-8', timeout=30, creationflags=flags, check=False)
        if compiled.returncode:
            raise RuntimeError(compiled.stderr)
        checked = subprocess.run([str(java), '-Dfile.encoding=UTF-8', '-cp',
            directory + os.pathsep + classpath, 'MirrorInputPerformance'], capture_output=True,
            text=True, encoding='utf-8', timeout=15, creationflags=flags, check=False)
        if checked.returncode:
            raise RuntimeError(checked.stderr)
        result = json.loads(checked.stdout)
        destination = ROOT / '.worknode/tmp/mirror-input-performance.json'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
        print(json.dumps(result))


if __name__ == '__main__':
    main()
