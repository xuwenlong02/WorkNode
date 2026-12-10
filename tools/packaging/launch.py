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
product = Path(__file__).with_name('product.txt').read_text(encoding='utf-8-sig').strip() or 'WorkNode'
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
        # 说清是哪个程序、日志在哪：独立投屏曾经在这里自称 WorkNode，还把人指向另一个日志文件
        ctypes.windll.user32.MessageBoxW(None, product + ' 启动失败。请重新运行安装程序修复环境。\n日志：' + str(logs/log_name), product, 16)
        raise SystemExit(1)
