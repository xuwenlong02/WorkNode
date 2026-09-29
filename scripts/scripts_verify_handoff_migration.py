"""Legacy persisted defaults must not override the raised handoff threshold."""
import asyncio
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch, AsyncMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from core.ai_module import ai_config
from core.ai_module.config import ClaudeConfig
from core.ai_module.context_preflight import prepare_context

with tempfile.TemporaryDirectory() as project:
    path = Path(project) / '.worknode/settings.yaml'
    path.parent.mkdir()
    for old, expected in [(60000, 600000), (0, 0), (80000, 80000)]:
        path.write_text(f'auto_handoff_tokens: {old}\n', encoding='utf-8')
        cfg = ai_config.load_config(project)
        assert cfg.auto_handoff_tokens == expected
        ai_config.save_config(project, cfg)
        assert ai_config.load_config(project).auto_handoff_tokens == expected
    # A deliberate choice in the new schema remains configurable, including 60K.
    cfg.auto_handoff_tokens = 60000
    ai_config.save_config(project, cfg)
    assert ai_config.load_config(project).auto_handoff_tokens == 60000
    with patch.object(ai_config, 'load_presets', return_value={'legacy': {'auto_handoff_tokens':60000}}):
        assert ai_config.apply_preset('legacy').auto_handoff_tokens == 600000
    path.write_text('auto_handoff_tokens: 60000\n', encoding='utf-8')
    cfg = ai_config.load_config(project)
    runtime = ClaudeConfig(cwd=project, resume=True, session_id='source', auto_handoff_tokens=cfg.auto_handoff_tokens)
    with patch('core.ai_module.context_preflight.session_estimate', return_value={'last_request_tokens':81180}), \
         patch('core.ai_module.context_preflight.generate_handoff_summary_async', AsyncMock()) as summary:
        fresh, prompt = asyncio.run(prepare_context(runtime, 'continue', lambda *_: None))
        assert fresh is runtime and prompt == 'continue'
        summary.assert_not_awaited()
print('PASS: legacy projects/presets migrate to 600K; disabled/custom settings persist; 81,180 tokens resume without summary')
