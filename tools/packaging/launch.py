"""Windowless Python entry with diagnostics even when an import fails before Qt starts."""
import ctypes
import json
import os
from pathlib import Path
import runpy
import sys
import traceback

root = Path(__file__).resolve().parents[1] / 'app'
manifest = json.loads(Path(__file__).with_name('release.json').read_text(encoding='utf-8-sig'))
entry = manifest.get('entry_point', 'main.py')
if entry not in ('main.py', 'mirror_main.py'):
    raise RuntimeError('Invalid application entry point')
data = Path(os.environ['WORKNODE_DATA_DIR'])
logs = data / '.worknode/logs'
logs.mkdir(parents=True, exist_ok=True)
log_name = 'mirror-launcher.log' if entry == 'mirror_main.py' else 'launcher.log'
with (logs/log_name).open('a', encoding='utf-8', buffering=1) as output:
    sys.stdout = sys.stderr = output
    sys.path.insert(0, str(root))
    os.chdir(root)
    try:
        sys.argv[0] = str(root/entry)
        runpy.run_path(str(root/entry), run_name='__main__')
    except Exception:
        traceback.print_exc()
        ctypes.windll.user32.MessageBoxW(None, 'WorkNode 启动失败。请运行安装程序修复环境。\n日志：'+str(logs/'launcher.log'), 'WorkNode', 16)
        raise SystemExit(1)
