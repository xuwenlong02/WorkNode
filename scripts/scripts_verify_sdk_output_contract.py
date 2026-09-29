"""对照 SDK 接口文档验证思考配置和结果/错误分流，不发起真实请求。"""
import sys
from pathlib import Path
from types import SimpleNamespace
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from core.ai_module.config import ClaudeConfig
from core.ai_module.options_builder import add_optional_opts
from core.ai_module.message_handler import handle_result_message


class ContractTests(unittest.TestCase):
    def test_thinking_config(self):
        for budget, expected in ((None, {"type": "adaptive"}),
                                 (8192, {"type": "enabled", "budget_tokens": 8192})):
            cfg = ClaudeConfig(thinking=True, max_thinking_tokens=budget)
            for effort in ("low", "medium", "high", "xhigh", "max"):
                cfg.effort = effort
                opts = {}
                add_optional_opts(opts, cfg)
                self.assertEqual(opts["thinking"], expected)
                self.assertEqual(opts["effort"], effort)

    def test_results(self):
        cases = [
            ({"subtype": "success", "is_error": False, "result": "finished"}, "finished", False),
            ({"subtype": "success", "is_error": True, "result": None, "api_error_status": 429}, "429", True),
            ({"subtype": "error_max_turns", "is_error": True, "result": None, "errors": ["turn limit"]}, "turn limit", True),
            ({"subtype": "error_during_execution", "is_error": True, "result": None}, "error_during_execution", True),
            ({"subtype": "success", "is_error": True, "result": "API failure"}, "API failure", True),
        ]
        for fields, expected, failed in cases:
            output, errors = [], []
            handle_result_message(SimpleNamespace(**fields), lambda *args: output.append(args), errors.append)
            if failed:
                self.assertFalse(output)
                self.assertEqual(len(errors), 1)
                self.assertIn(expected, errors[0])
            else:
                self.assertFalse(errors)
                self.assertEqual(output, [(expected, "success")])


if __name__ == '__main__':
    unittest.main(verbosity=2)
