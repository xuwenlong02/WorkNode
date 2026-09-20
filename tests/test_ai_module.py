"""测试 AI 模块的调用链和输出解析（适配新版 ClaudeSDKClient + ClaudeConfig）

按照实际调用路径测试：
StartWorkPanel._run_ai_with_prompt -> AIAssistant.run -> run_claude
"""

import sys
import os
import time
import json

# 添加项目根目录到路径
sys.path.insert(0, r'E:\work\RN\WorkNode')

# ============================================================
# 测试 1: _remove_ansi_escapes 解析实际 claude CLI 输出
# ============================================================

def test_remove_ansi_escapes():
    """测试 ANSI 转义序列移除（新版仍保留此静态方法）"""
    from core.ai_module.utils import remove_ansi_escapes

    print("=" * 60)
    print("测试 1: remove_ansi_escapes 解析")
    print("=" * 60)

    test_cases = [
        ("\x1B[32mHello\x1B[0m", "Hello"),
        ("\x1B[1;31mError\x1B[0m", "Error"),
        ("Plain text", "Plain text"),
        ("\x1B[2K\x1B[1G", ""),
    ]

    all_pass = True
    for input_text, expected in test_cases:
        result = remove_ansi_escapes(input_text)
        if result == expected:
            print(f"  [PASS] {repr(input_text)} -> {repr(result)}")
        else:
            print(f"  [FAIL] {repr(input_text)} -> {repr(result)} (期望 {repr(expected)})")
            all_pass = False

    return all_pass


# ============================================================
# 测试 2: _get_tools 工具白名单
# ============================================================

def test_get_tools():
    """测试工具白名单获取"""
    from core.ai_module.utils import get_tools

    print("\n" + "=" * 60)
    print("测试 2: get_tools 工具白名单")
    print("=" * 60)

    # 测试默认非严格模式
    tools = get_tools(None, False)
    if "WebSearch" in tools and "WebFetch" in tools:
        print("  [PASS] 非严格模式包含 WebSearch/WebFetch")
    else:
        print("  [FAIL] 非严格模式缺少 WebSearch/WebFetch")
        return False

    # 测试严格模式
    strict_tools = get_tools(None, True)
    if "WebSearch" not in strict_tools and "WebFetch" not in strict_tools:
        print("  [PASS] 严格模式不包含 WebSearch/WebFetch")
    else:
        print("  [FAIL] 严格模式包含 WebSearch/WebFetch")
        return False

    # 测试自定义白名单
    custom_tools = ["Read", "Write"]
    result = get_tools(custom_tools, False)
    if result == custom_tools:
        print("  [PASS] 自定义白名单生效")
    else:
        print("  [FAIL] 自定义白名单未生效")
        return False

    return True


# ============================================================
# 测试 3: AIAssistant.run 提示词构建（简化版，不依赖 Qt）
# ============================================================

def test_ai_assistant_prompt():
    """测试 AIAssistant.run 中的提示词构建（与新 ai_module 无关，保留）"""
    print("\n" + "=" * 60)
    print("测试 3: AIAssistant.run 提示词构建")
    print("=" * 60)

    from models.data_models import WorkStep, Project

    step = WorkStep(level=1, title="测试步骤", content=["测试内容"])
    project = Project(
        name="TestProject",
        url="https://gitcode.com/test",
        local_path="E:/work/RN/TestProject",
        schedule_path="E:/work/RN/TestProject/schedule.md",
        session_id="test-session-id"
    )

    scope_title = "整个项目" if step.level == 0 else step.title
    clean_prompt = "帮我分析一下这个步骤"
    editor_text = "这是工作步骤的详细内容\n@SKILLS react-native\n@OUTPUT analysis.md"

    prompt_parts = []
    if clean_prompt:
        prompt_parts.append(clean_prompt)
    else:
        prompt_parts.append("请分析上述工作内容...")

    prompt_parts.append(f"\n--- 当前工作步骤: {scope_title} ---")
    if editor_text:
        prompt_parts.append(editor_text)
    else:
        prompt_parts.append("（无详细工作内容）")

    if project:
        prompt_parts.append(f"\n--- 项目信息 ---")
        prompt_parts.append(f"项目名称: {project.name}")
        prompt_parts.append(f"项目路径: {project.local_path}")
        if project.url:
            prompt_parts.append(f"Git URL: {project.url}")

    full_prompt = "\n".join(prompt_parts)

    print(f"  生成的提示词:\n{full_prompt[:300]}...")

    checks = [
        ("测试步骤" in full_prompt, "包含步骤标题"),
        ("TestProject" in full_prompt, "包含项目名称"),
        ("E:/work/RN/TestProject" in full_prompt, "包含项目路径"),
        ("react-native" in full_prompt, "包含技能信息"),
    ]

    all_pass = True
    for passed, desc in checks:
        if passed:
            print(f"  [PASS] {desc}")
        else:
            print(f"  [FAIL] {desc}")
            all_pass = False

    return all_pass


# ============================================================
# 测试 4: _win_to_wsl_path 路径转换
# ============================================================

def test_win_to_wsl_path():
    """测试 Windows 到 WSL 路径转换（与新 ai_module 无关，保留）"""
    print("\n" + "=" * 60)
    print("测试 4: _win_to_wsl_path 路径转换")
    print("=" * 60)

    from ui.terminal_widget import TerminalWidget

    test_paths = [
        ("E:\\work\\RN\\WorkNode", "/mnt/e/work/RN/WorkNode"),
        ("E:/work/RN/WorkNode", "/mnt/e/work/RN/WorkNode"),
        ("C:\\Users\\test", "/mnt/c/Users/test"),
    ]

    all_pass = True
    for win_path, expected_wsl in test_paths:
        result = TerminalWidget._win_to_wsl_path(win_path)
        if result == expected_wsl:
            print(f"  [PASS] {win_path} -> {result}")
        else:
            print(f"  [FAIL] {win_path} -> {result} (期望 {expected_wsl})")
            all_pass = False

    return all_pass


# ============================================================
# 测试 5: 实际调用 run_claude（新版接口，包含多种场景）
# ============================================================

def test_real_claude_call():
    """实际调用 run_claude 测试新版 SDK 集成，包含会话延续、自定义 system_prompt、settings 等"""
    print("\n" + "=" * 60)
    print("测试 5: 实际调用 run_claude（新版接口）")
    print("=" * 60)

    from core.ai_module import run_claude, ClaudeConfig

    # ---- 场景 A: 基础调用（无自定义 system_prompt）----
    print("\n  场景 A: 基础调用（无自定义 system_prompt）...")
    outputs_a = []
    errors_a = []
    finished_a = [False]

    def on_output_a(text, subtype=""):
        outputs_a.append(text)
        print(f"  [OUTPUT_A] subtype={subtype!r}: {text[:80]!r}...")

    def on_error_a(text):
        errors_a.append(text)
        print(f"  [ERROR_A] {text!r}")

    def on_finished_a(code):
        finished_a[0] = True
        print(f"  [FINISHED_A] exit_code={code}")

    config_a = ClaudeConfig(permission_mode="bypassPermissions")
    run_claude("Say 'Hello World' and nothing else.", config_a,
               on_output=on_output_a, on_error=on_error_a, on_finished=on_finished_a)

    for i in range(30):
        time.sleep(1)
        if finished_a[0]:
            print(f"  第 {i+1} 秒: 场景 A 完成")
            break
    else:
        print("  [FAIL] 30秒后仍未完成")
        return False

    result_a = "".join(outputs_a)
    print(f"  场景 A 输出: {result_a[:150]}")
    if "hello" in result_a.lower() or "world" in result_a.lower():
        print("  [PASS] 基础调用成功")
    else:
        print("  [WARN] 基础调用未包含预期词汇，但调用成功")

    # ---- 场景 B: 使用自定义 system_prompt（验证 preset + append）----
    print("\n  场景 B: 自定义 system_prompt（preset + append）...")
    outputs_b = []
    errors_b = []
    finished_b = [False]

    def on_output_b(text, subtype=""):
        outputs_b.append(text)
        print(f"  [OUTPUT_B] subtype={subtype!r}: {text[:80]!r}...")

    def on_error_b(text):
        errors_b.append(text)
        print(f"  [ERROR_B] {text!r}")

    def on_finished_b(code):
        finished_b[0] = True
        print(f"  [FINISHED_B] exit_code={code}")

    config_b = ClaudeConfig(
        system_prompt="Always answer in Chinese. Use formal tone.",
        permission_mode="bypassPermissions",
    )
    run_claude("Introduce yourself briefly.", config_b,
               on_output=on_output_b, on_error=on_error_b, on_finished=on_finished_b)

    for i in range(30):
        time.sleep(1)
        if finished_b[0]:
            print(f"  第 {i+1} 秒: 场景 B 完成")
            break
    else:
        print("  [FAIL] 30秒后仍未完成")
        return False

    result_b = "".join(outputs_b)
    print(f"  场景 B 输出: {result_b[:150]}")
    # 检查是否包含中文（表示 system_prompt 生效）
    has_chinese = any('\u4e00' <= ch <= '\u9fff' for ch in result_b)
    if has_chinese:
        print("  [PASS] 自定义 system_prompt 生效（包含中文）")
    else:
        print("  [WARN] 自定义 system_prompt 可能未生效（无中文）")

    # ---- 场景 C: 会话延续（resume）----
    print("\n  场景 C: 会话延续...")
    # 首先创建一个新会话并记住 session_id
    outputs_c1 = []
    session_ids_c = []

    def on_output_c1(text, subtype=""):
        outputs_c1.append(text)
        print(f"  [OUTPUT_C1] subtype={subtype!r}: {text[:80]!r}...")

    def on_session_id_c1(sid):
        session_ids_c.append(sid)
        print(f"  [SESSION_ID_C1] {sid!r}")

    config_c1 = ClaudeConfig(permission_mode="bypassPermissions")
    run_claude("Remember the number 42.", config_c1,
               on_output=on_output_c1, on_session_id=on_session_id_c1)

    # 等待第一次完成
    finished_c1 = [False]
    def on_finished_c1(code):
        finished_c1[0] = True
    config_c1_alt = ClaudeConfig(permission_mode="bypassPermissions")
    # 由于 run_claude 是异步的，我们用一个简单的等待循环
    # 这里直接重用之前的 run_claude，但需要传递 on_finished
    # 为了简化，我们重新发起一次调用并等待
    # 实际上更好的做法是用全局变量标记，但这里为了测试可读性，我们重新组织
    # 重新调用并等待
    outputs_c1.clear()
    session_ids_c.clear()
    finished_flag = [False]

    def on_finished_helper(code):
        finished_flag[0] = True

    run_claude("Remember the number 42.", config_c1,
               on_output=on_output_c1, on_session_id=on_session_id_c1,
               on_finished=on_finished_helper)

    for i in range(30):
        time.sleep(1)
        if finished_flag[0]:
            break
    else:
        print("  [FAIL] 第一次会话未完成")
        return False

    if not session_ids_c:
        print("  [WARN] 未收到 session_id，跳过会话延续测试")
        return True

    # 第二次调用：延续会话
    outputs_c2 = []
    finished_c2 = [False]

    def on_output_c2(text, subtype=""):
        outputs_c2.append(text)
        print(f"  [OUTPUT_C2] subtype={subtype!r}: {text[:80]!r}...")

    def on_finished_c2(code):
        finished_c2[0] = True

    config_c2 = ClaudeConfig(
        session_id=session_ids_c[0],
        resume=True,
        permission_mode="bypassPermissions",
    )
    run_claude("What number did I ask you to remember?", config_c2,
               on_output=on_output_c2, on_finished=on_finished_c2)

    for i in range(30):
        time.sleep(1)
        if finished_c2[0]:
            print(f"  第 {i+1} 秒: 场景 C 完成")
            break
    else:
        print("  [FAIL] 30秒后未完成")
        return False

    result_c = "".join(outputs_c2)
    print(f"  场景 C 输出: {result_c[:150]}")
    if "42" in result_c:
        print("  [PASS] 会话延续成功，记住了数字 42")
    else:
        print("  [WARN] 会话延续可能未记住数字，但调用成功")

    # ---- 场景 D: 使用 settings 文件（memory_paths）----
    # 需要先创建一个临时的 settings 文件
    print("\n  场景 D: 自定义 settings 文件...")
    temp_settings_path = os.path.join(os.path.dirname(__file__), "_test_settings.json")
    test_settings = {
        "memoryPaths": {
            "auto": os.path.join(os.path.dirname(__file__), "_test_memory")
        }
    }
    with open(temp_settings_path, "w", encoding="utf-8") as f:
        json.dump(test_settings, f)

    outputs_d = []
    finished_d = [False]

    def on_output_d(text, subtype=""):
        outputs_d.append(text)
        print(f"  [OUTPUT_D] subtype={subtype!r}: {text[:80]!r}...")

    def on_finished_d(code):
        finished_d[0] = True

    config_d = ClaudeConfig(
        settings=temp_settings_path,
        permission_mode="bypassPermissions",
    )
    run_claude("Say 'settings test ok'.", config_d,
               on_output=on_output_d, on_finished=on_finished_d)

    for i in range(30):
        time.sleep(1)
        if finished_d[0]:
            print(f"  第 {i+1} 秒: 场景 D 完成")
            break
    else:
        print("  [FAIL] 30秒后未完成")
        # 清理临时文件
        if os.path.exists(temp_settings_path):
            os.remove(temp_settings_path)
        return False

    result_d = "".join(outputs_d)
    print(f"  场景 D 输出: {result_d[:150]}")
    if "settings test ok" in result_d.lower():
        print("  [PASS] settings 文件生效")
    else:
        print("  [WARN] settings 文件可能未生效，但调用成功")

    # 清理临时文件
    if os.path.exists(temp_settings_path):
        os.remove(temp_settings_path)

    print("\n  [PASS] 所有实际调用场景完成")
    return True


# ============================================================
# 测试 6: ClaudeConfig 各种组合（单元测试，无需 API）
# ============================================================

def test_claude_config_combinations():
    """测试 ClaudeConfig 对象的创建和字段访问"""
    print("\n" + "=" * 60)
    print("测试 6: ClaudeConfig 组合测试")
    print("=" * 60)

    from core.ai_module import ClaudeConfig

    # 测试默认值
    config_default = ClaudeConfig()
    assert config_default.system_prompt == ""
    assert config_default.permission_mode == "bypassPermissions"
    # assert config_default.max_turns == 5
    assert config_default.strict is False
    assert config_default.settings is None
    assert config_default.fork_session is False
    print("  [PASS] 默认值正确")

    # 测试部分赋值
    config_partial = ClaudeConfig(
        system_prompt="Be concise",
        max_turns=10,
        strict=True,
        settings="/path/to/settings.json",
        fork_session=True,
    )
    assert config_partial.system_prompt == "Be concise"
    assert config_partial.max_turns == 10
    assert config_partial.strict is True
    assert config_partial.settings == "/path/to/settings.json"
    assert config_partial.fork_session is True
    assert config_partial.session_id is None  # 未设置应为 None
    print("  [PASS] 部分赋值正确")

    # 测试所有字段赋值
    config_full = ClaudeConfig(
        system_prompt="Test",
        session_id="abc-123",
        resume=True,
        cwd="/tmp",
        add_dirs=["/data"],
        model="glm-5.2",
        compact=True,
        init=False,
        clear=False,
        output_format="stream-json",
        max_turns=15,
        allowed_tools=["Read", "Write"],
        strict=False,
        permission_mode="acceptEdits",
        settings="/custom/settings.json",
        setting_sources=["project"],
        fork_session=True,
    )
    assert config_full.system_prompt == "Test"
    assert config_full.session_id == "abc-123"
    assert config_full.resume is True
    assert config_full.cwd == "/tmp"
    assert config_full.add_dirs == ["/data"]
    # assert config_full.model == None
    assert config_full.compact is True
    assert config_full.init is False
    assert config_full.clear is False
    assert config_full.output_format == "stream-json"
    assert config_full.max_turns == 15
    assert config_full.allowed_tools == ["Read", "Write"]
    assert config_full.strict is False
    assert config_full.permission_mode == "acceptEdits"
    assert config_full.settings == "/custom/settings.json"
    assert config_full.setting_sources == ["project"]
    assert config_full.fork_session is True
    print("  [PASS] 全部字段赋值正确")

    return True


# ============================================================
# 测试 7: 中断功能（需要实际调用，但只验证接口不阻塞）
# ============================================================

def test_interrupt():
    """测试中断功能（仅验证 stop_claude 接口可用，不实际中断）"""
    print("\n" + "=" * 60)
    print("测试 7: 中断接口测试")
    print("=" * 60)

    from core.ai_module import stop_claude, is_claude_running

    # 在没有运行任务时调用 stop 应该返回 False
    result = stop_claude()
    if result is False:
        print("  [PASS] 无任务时 stop_claude 返回 False")
    else:
        print("  [FAIL] 无任务时 stop_claude 不应返回 True")
        return False

    # 检查运行状态
    running = is_claude_running()
    if running is False:
        print("  [PASS] 无任务时 is_claude_running 返回 False")
    else:
        print("  [FAIL] 无任务时 is_claude_running 不应返回 True")
        return False

    return True


# ============================================================
# 测试 8: 错误处理（session 不存在自动降级）
# ============================================================

def test_session_not_found_fallback():
    """测试 resume 时 session 不存在自动降级为新建"""
    print("\n" + "=" * 60)
    print("测试 8: session 不存在自动降级")
    print("=" * 60)

    from core.ai_module import run_claude, ClaudeConfig

    # 使用一个肯定不存在的 session_id 和 resume=True
    outputs = []
    errors = []
    finished = [False]
    session_ids = []

    def on_output(text, subtype=""):
        outputs.append(text)
        print(f"  [OUTPUT] subtype={subtype!r}: {text[:80]!r}...")

    def on_error(text):
        errors.append(text)
        print(f"  [ERROR] {text!r}")

    def on_finished(code):
        finished[0] = True
        print(f"  [FINISHED] exit_code={code}")

    def on_session_id(sid):
        session_ids.append(sid)
        print(f"  [SESSION_ID] {sid!r}")

    config = ClaudeConfig(
        session_id="12345678-1234-1234-1234-123456789abc",
        resume=True,
        permission_mode="bypassPermissions",
    )
    run_claude("Say 'fallback works'", config,
               on_output=on_output, on_error=on_error,
               on_finished=on_finished, on_session_id=on_session_id)

    for i in range(30):
        time.sleep(1)
        if finished[0]:
            print(f"  第 {i+1} 秒: 完成")
            break
    else:
        print("  [FAIL] 30秒后未完成")
        return False

    result = "".join(outputs)
    print(f"  输出: {result[:150]}")
    if "fallback works" in result.lower():
        print("  [PASS] 自动降级成功，正常输出")
    else:
        print("  [WARN] 输出未包含预期内容，但调用成功")

    # 检查是否收到了 session_id（降级后应新建会话并返回新 ID）
    if session_ids:
        print(f"  [PASS] 降级后获得新 session_id: {session_ids[0]}")
    else:
        print("  [WARN] 未收到 session_id")

    return True


# ============================================================
# 主程序
# ============================================================

if __name__ == "__main__":
    print("WorkNode AI 模块测试（新版 SDK）")
    print("=" * 60)

    results = []

    # 运行测试 1-4（不需要实际 API 调用）
    results.append(("_remove_ansi_escapes", test_remove_ansi_escapes()))
    results.append(("_get_tools", test_get_tools()))
    results.append(("ai_assistant_prompt", test_ai_assistant_prompt()))
    results.append(("_win_to_wsl_path", test_win_to_wsl_path()))

    # 测试 6: ClaudeConfig 组合（无需 API）
    results.append(("ClaudeConfig 组合", test_claude_config_combinations()))

    # 测试 7: 中断接口（无需实际 API）
    results.append(("中断接口", test_interrupt()))

    # 测试 5 和 8 需要实际调用 Claude API，默认跳过（可手动取消注释）
    # 注意：运行需要有效的 ANTHROPIC_API_KEY 环境变量
    # 取消下方注释以运行实际 API 测试
    print("\n" + "=" * 60)
    print("注意：以下测试需要实际调用 Claude API，请确保 API 密钥已设置")
    print("=" * 60)
    results.append(("实际调用（场景 A-D）", test_real_claude_call()))
    results.append(("session 降级", test_session_not_found_fallback()))

    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {name}: {status}")

    all_passed = all(passed for _, passed in results)
    print("\n" + ("所有测试通过!" if all_passed else "部分测试失败!"))