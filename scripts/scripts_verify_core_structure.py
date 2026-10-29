"""Check module ownership, dependency direction and lightweight imports."""
from pathlib import Path
import ast
import asyncio
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
# core 顶层只许「已登记的纯逻辑模块」——新增顶层文件必须显式登记进这份
# 白名单（防散落文件无声混进顶层；包结构 core/ai_module、core/md_plugins… 不受影响）
_TOP_LEVEL = {
    '__init__.py',
    'ai_path_context.py',     # AI 提示词路径上下文
    'analysis_owner.py',      # 分析记录归属键
    'output_phases.py',       # 输出相位标记（AI_PHASE 注释行）
    'terminal_output.py',     # 既有 PTY 文本清理（新增执行领域代码放 execution 包）
    'session_results.py',     # 既有会话回执格式
    'skill_authoring.py',     # 技能新建/生成草稿
    'skill_diff.py',
    'skill_external_tools.py',
    'skill_issues.py',
    'skill_prompts.py',
    'skill_testing.py',
}
_top = {p.name for p in (ROOT / 'core').glob('*.py')}
assert _top <= _TOP_LEVEL, f'core 顶层出现未登记模块: {_top - _TOP_LEVEL}'

for path in (ROOT / 'core').rglob('*.py'):
    tree = ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
    domain = path.relative_to(ROOT / 'core').parts[0]
    for node in ast.walk(tree):
        names = ([node.module or ''] if isinstance(node, ast.ImportFrom) else
                 [n.name for n in node.names] if isinstance(node, ast.Import) else [])
        for name in names:
            assert not name.startswith('ui.') and name != 'ui', (path, name)
            if domain in ('markdown', 'md_plugins'):
                assert not name.startswith(('core.ai_module', 'core.bridge', 'PyQt6', 'claude_agent_sdk')), (path, name)
            if domain == 'markdown':
                assert not name.startswith('core.md_plugins'), (path, name)

probe = '''
import sys
import core.markdown.fences
import core.md_plugins.task_list
import core.ai_module.ai_config
import core.ai_module.ai_usage
import core.ai_module.ai_output
import core.bridge.ask_user
import core.project.schedule_parser
assert 'core.ai_module.client' not in sys.modules
assert 'claude_agent_sdk' not in sys.modules
assert 'PyQt6.QtWidgets' not in sys.modules
from core.ai_module.ai_config import mcp_prompt_defaults_path
from pathlib import Path
assert Path(mcp_prompt_defaults_path()).is_file()
'''
subprocess.run([sys.executable, '-X', 'utf8', '-c', probe], cwd=ROOT, check=True)

from core.bridge.ask_user import get_bridge, AskUserBridge
from core.ai_module.ask_user_tool import _ask_user_handler, _build_handler

async def handlers():
    deliveries = []
    legacy = get_bridge()
    legacy.configure(lambda *args: deliveries.append(('legacy', args)))
    run = AskUserBridge()
    run.configure(lambda *args: deliveries.append(('run', args)))
    args = {'questions': [{'question': 'Confirm?', 'options': []}], 'blocking': False}
    try:
        await _ask_user_handler.handler(args)
        await _build_handler(run).handler(args)
        assert [kind for kind, _ in deliveries] == ['legacy', 'run']
        assert not legacy._pending and not run._pending
    finally:
        legacy.configure(None)

asyncio.run(handlers())
print('PASS: core ownership, dependency boundaries, SDK-free data imports, assets and MCP bridge routing')
