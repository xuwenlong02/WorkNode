"""验证：会话上下文续接（摘要提炼 / 最近会话 / inherited_context.md 读写消费）。"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import core.ai_module.session_context as sc


class FakeMsg:
    """伪造 SDK SessionMessage（type + message dict）"""

    def __init__(self, mtype, message):
        self.type = mtype
        self.message = message


def make_assistant(text):
    return FakeMsg("assistant", {"role": "assistant", "content": [{"type": "text", "text": text}]})


def make_tool_use(name):
    return FakeMsg("assistant", {"role": "assistant", "content": [{"type": "tool_use", "name": name}]})


def make_user(text):
    return FakeMsg("user", {"role": "user", "content": [{"type": "text", "text": text}]})


# 1. extract_session_conclusions：取最后 1-3 条 assistant 文本 + 最后 user 意图
msgs = [
    make_assistant("结论零：早期内容，且后续还有 3 条真实结论，它应被挤出"),
    make_assistant("结论一：这是早期内容，不应出现在末尾"),
    make_tool_use("Edit"),
    make_user("帮我修登录页"),
    make_assistant("结论二：登录页已改用懒加载"),
    make_assistant("结论三：优化首页加载性能"),
]
sc.get_session_messages = lambda session_id, directory=None, limit=None: msgs
out = sc.extract_session_conclusions("fake-id", "C:/proj")
assert "结论二" in out and "结论三" in out, out
assert "结论零" not in out, "应只取最后 1-3 条 assistant（最早的应被挤出）"
assert "[工具调用: Edit]" not in out, "tool_use 块应被跳过而非作为结论"
assert "帮我修登录页" in out, "应包含最后 user 意图"
assert "fake-id" in out
print("[OK] extract_session_conclusions 提取末尾结论 + 用户意图")

# 2. 无可提炼内容 → 空串
sc.get_session_messages = lambda *a, **k: [make_user("只有用户消息")]
assert sc.extract_session_conclusions("x", "C:/proj") == ""
print("[OK] 无 assistant 文本时返回空串")

# 3. find_most_recent_session：排除当前会话
class FakeSess:
    def __init__(self, sid):
        self.session_id = sid

sc.list_sessions = lambda directory=None, limit=None: [FakeSess("a"), FakeSess("b")]
assert sc.find_most_recent_session("C:/proj") == "a"
assert sc.find_most_recent_session("C:/proj", exclude_session_id="a") == "b"
assert sc.find_most_recent_session("C:/proj", exclude_session_id="a") != "a"
print("[OK] find_most_recent_session 排除当前会话")

# 4. inherited_context.md 读写 + 一次性消费
with tempfile.TemporaryDirectory() as tmp:
    path = sc.inherited_context_path(tmp)
    assert sc.read_inherited_context(tmp) == ""
    assert sc.write_inherited_context(tmp, "# 结论\n内容")
    assert os.path.exists(path)
    assert "# 结论" in sc.read_inherited_context(tmp)

    content = sc.consume_inherited_context(tmp)
    assert content == "# 结论\n内容"
    assert not os.path.exists(path), "消费后应删除标记文件"
    assert sc.consume_inherited_context(tmp) == ""
    print("[OK] inherited_context.md 写入/读取/一次性消费")

# 5. _build_system_prompt 注入继承结论块（不实例化 WebEngine）
from ui.start_work import StartWorkPanel

panel = StartWorkPanel.__new__(StartWorkPanel)
# 假面板（不走 __init__）：_build_system_prompt 在本路径（extra_args 无 init、curated=None）
# 只读两个 self.* 属性——self._project（项目信息/目录结构段）与 self._ai_cfg
# （项目规格段）。缺一个都会落到 PyQt 的 sip.__getattr__ → RuntimeError
# "super-class __init__() ... was never called"，故必须一次性补齐。
panel._project = None   # 无项目：只验证注入逻辑
panel._ai_cfg = None    # 无每项目 AI 配置：项目规格段跳过（getattr 取默认空串）
prompt = panel._build_system_prompt({}, use_task=False, use_task_list=False, inherited_context="# 旧结论\n内容")
assert "继承自上一会话的结论" in prompt, prompt
assert "旧结论" in prompt and "内容" in prompt
assert "仅供背景参考" in prompt and "不要重复解决" in prompt
# 无继承上下文时不注入
prompt2 = panel._build_system_prompt({}, use_task=False, use_task_list=False)
assert "继承自上一会话的结论" not in prompt2
print("[OK] _build_system_prompt 注入/不注入继承结论块")

print("\n=== ALL VERIFICATIONS PASSED ===")
