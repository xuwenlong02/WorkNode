"""Windowless Python entry with diagnostics even when an import fails before Qt starts."""
import ctypes
import os
from pathlib import Path
import runpy
import sys
import traceback

root = Path(__file__).resolve().parents[1] / 'app'
data = Path(os.environ['WORKNODE_DATA_DIR'])
logs = data / '.worknode/logs'
logs.mkdir(parents=True, exist_ok=True)
with (logs/'launcher.log').open('a', encoding='utf-8', buffering=1) as output:
    sys.stdout = sys.stderr = output
    sys.path.insert(0, str(root))
    os.chdir(root)
    try:
        runpy.run_path(str(root/'main.py'), run_name='__main__')
    except Exception:
        traceback.print_exc()
        ctypes.windll.user32.MessageBoxW(None, 'WorkNode 启动失败。请运行安装程序修复环境。\n日志：'+str(logs/'launcher.log'), 'WorkNode', 16)
        raise SystemExit(1)
