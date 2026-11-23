"""空 resume 自愈：遗留后台任务通知吃掉 resume 首回合 → 自动重发一次。

真机事故（patrol 2026-11-17 ×3、flutter_webrtc 2026-11-23）：上一轮 run 结束时仍有
后台命令在飞，CLI 子进程退出使其成为孤儿；下一次 resume 同一会话时 CLI 把
``<task-notification>`` 当作第一回合输入，模型从未被调用（0 token + 空成功结果 +
全程无 AssistantMessage），用户提问被丢在队列里。宿主检测到该签名后重开一次查询
即可恢复（通知只投递一次）。验证签名判据的边界与接线存在性。
"""
import unittest
from types import SimpleNamespace

from core.ai_module.claude.client import _EmptyResumeRetry, is_empty_resume_result


def _msg(result='', is_error=False, usage=None):
    return SimpleNamespace(result=result, is_error=is_error, usage=usage or {})


class EmptyResumeSignatureTests(unittest.TestCase):
    def test_signature_requires_all_three_conditions(self):
        # 空结果 + 无内容 + 非错误 → 命中（真机事故形态：0 token 空成功）
        self.assertTrue(is_empty_resume_result(_msg(), False))
        # 有结论 → 模型说过话（即使 result 之外无流内容），不重试
        self.assertFalse(is_empty_resume_result(_msg('已处理完成'), False))
        # 流里见过 AssistantMessage → 模型被调用过，不重试
        self.assertFalse(is_empty_resume_result(_msg(), True))
        # 错误结果走既有错误链，不重试
        self.assertFalse(is_empty_resume_result(_msg(is_error=True), False))

    def test_retry_wiring_exists_in_run_query(self):
        # 接线守卫：异常类 + 判据调用 + except 分支（重开不退避）必须同时存在。
        # _run_query 被 @project_runtime 包装（functools.wraps），从源文件读实现体。
        import inspect
        from core.ai_module.claude import client
        source = inspect.getsource(client)
        marker = source.find('async def _run_query')
        self.assertGreater(marker, 0)
        body = source[marker:marker + 30000]
        self.assertIn('is_empty_resume_result(message, content_seen)', body)
        self.assertIn("getattr(options, 'resume', False) and attempt < max_retries", body,
                      '仅 resume 且仅重试一次（attempt 上限守卫）')
        self.assertIn('except _EmptyResumeRetry:', body)
        self.assertTrue(issubclass(_EmptyResumeRetry, Exception))


if __name__ == '__main__':
    unittest.main(verbosity=2)
