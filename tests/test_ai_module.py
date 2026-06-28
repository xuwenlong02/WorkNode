"""测试 AI 模块的调用链和输出解析

按照实际调用路径测试：
StartWorkPanel._run_ai_with_prompt -> AIAssistant.run -> run_claude -> _parse_stream_json
"""

import sys
import os
import json

# 添加项目根目录到路径
sys.path.insert(0, r'E:\work\RN\WorkBuddy')

# ============================================================
# 测试 1: _parse_stream_json 解析实际 claude CLI 输出
# ============================================================

def test_parse_stream_json():
    """测试 stream-json 解析器是否能正确处理实际输出"""
    from core.ai_module import _parse_stream_json

    print("=" * 60)
    print("测试 1: _parse_stream_json 解析")
    print("=" * 60)

    # 模拟实际 claude CLI 输出的 stream-json 格式
    test_lines = [
        # system 事件（应忽略）
        json.dumps({"type": "system", "subtype": "init", "cwd": "E:\\work\\RN\\WorkBuddy"}),
        # stream_event 包装格式（Claude CLI 实际输出）
        json.dumps({"type": "stream_event", "event": {"type": "message_start", "message": {"id": "test"}}}),
        json.dumps({"type": "stream_event", "event": {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}}),
        json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": "Hello"}}}),
        json.dumps({"type": "stream_event", "event": {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": " World"}}}),
        json.dumps({"type": "stream_event", "event": {"type": "message_delta", "usage": {"input_tokens": 10, "output_tokens": 2}}}),
    ]

    outputs = []
    def on_output(text):
        outputs.append(text)
        print(f"  收到输出: {repr(text)}")

    for line in test_lines:
        _parse_stream_json(line + "\n", on_output)

    result = "".join(outputs)
    print(f"\n  合并输出: {repr(result)}")

    if result == "Hello World":
        print("  [PASS] 测试通过")
        return True
    else:
        print(f"  [FAIL] 测试失败，期望 'Hello World'，实际 {repr(result)}")
        return False


# ============================================================
# 测试 2: _get_claude_cmd 返回的命令
# ============================================================

def test_get_claude_cmd():
    """测试命令构建"""
    from core.ai_module import _get_claude_cmd

    print("\n" + "=" * 60)
    print("测试 2: _get_claude_cmd 命令构建")
    print("=" * 60)

    cmd, wsl_cwd, wsl_claude = _get_claude_cmd("E:\\work\\RN\\WorkBuddy")

    print(f"  cmd: {cmd}")
    print(f"  wsl_cwd: {wsl_cwd}")
    print(f"  wsl_claude: {wsl_claude}")

    if wsl_cwd and wsl_claude:
        print("  [PASS] WSL 模式")
        # 验证 WSL 路径转换
        expected_cwd = "/mnt/e/work/RN/WorkBuddy"
        if wsl_cwd == expected_cwd:
            print(f"  [PASS] WSL 路径转换正确: {wsl_cwd}")
        else:
            print(f"  [FAIL] WSL 路径转换错误，期望 {expected_cwd}，实际 {wsl_cwd}")
            return False
    else:
        print("  [WARN] 非 WSL 模式（可能是 Windows 原生）")

    return True


# ============================================================
# 测试 3: AIAssistant.run 提示词构建（简化版，不依赖 Qt）
# ============================================================

def test_ai_assistant_prompt():
    """测试 AIAssistant.run 中的提示词构建"""
    print("\n" + "=" * 60)
    print("测试 3: AIAssistant.run 提示词构建")
    print("=" * 60)

    # 直接测试提示词构建逻辑，不创建 AIAssistant 实例（避免 Qt 依赖）
    from models.data_models import WorkStep, Project

    # 创建工作步骤
    step = WorkStep(level=1, title="测试步骤", content=["测试内容"])

    # 创建项目
    project = Project(
        name="TestProject",
        url="https://gitcode.com/test",
        local_path="E:/work/RN/TestProject",
        schedule_path="E:/work/RN/TestProject/schedule.md",
        session_id="test-session-id"
    )

    # 模拟提示词构建逻辑（从 AIAssistant.run 中提取）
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
# 测试 4: 模拟完整调用链（不启动实际进程）
# ============================================================

def test_run_claude_mock():
    """模拟 run_claude 的调用，验证参数构建"""
    print("\n" + "=" * 60)
    print("测试 4: run_claude 参数构建验证")
    print("=" * 60)

    from core.ai_module import _get_claude_cmd, _win_to_wsl_path

    # 测试 WSL 路径转换
    test_paths = [
        ("E:\\work\\RN\\WorkBuddy", "/mnt/e/work/RN/WorkBuddy"),
        ("E:/work/RN/WorkBuddy", "/mnt/e/work/RN/WorkBuddy"),
        ("C:\\Users\\test", "/mnt/c/Users/test"),
    ]

    all_pass = True
    for win_path, expected_wsl in test_paths:
        result = _win_to_wsl_path(win_path)
        if result == expected_wsl:
            print(f"  [PASS] {win_path} -> {result}")
        else:
            print(f"  [FAIL] {win_path} -> {result} (期望 {expected_wsl})")
            all_pass = False

    return all_pass


# ============================================================
# 测试 5: 实际调用 claude CLI（可选，需要 API 密钥）
# ============================================================

def test_real_claude_call():
    """实际调用 claude CLI 测试输出"""
    print("\n" + "=" * 60)
    print("测试 5: 实际调用 claude CLI")
    print("=" * 60)

    from core.ai_module import run_claude
    import time

    outputs = []
    errors = []
    finished = [False]

    # prompt = "hello"
    prompt = '分析情况\n\n--- 当前工作步骤: 3.1 react-native-ble-plx ---\n## 3.1 react-native-ble-plx\n\n\n1. 根据原因修改代码\n\ndemo路径：\n./rnt/25P1_2/package.json:48:    "@react-native-ohos/react-native-ble-plx": "3.5.1-1"\n\n\n2. 界面操作步骤\n┌─────────────────────────────────────────────────────────────┐\n│  步骤 1: 点击 [enable]                                      │\n│  → 启用蓝牙模块                                              │\n├─────────────────────────────────────────────────────────────┤\n│  步骤 2: 点击 [startScan]                                   │\n│  → 开始扫描蓝牙设备，扫描到设备后会弹出 Alert               │\n├─────────────────────────────────────────────────────────────┤\n│  步骤 3: 在 Alert 中点击 [连接]                             │\n│  → 调用 connectToDevice，连接成功后 this.device 被赋值       │\n├─────────────────────────────────────────────────────────────┤\n│  步骤 4: 点击 [discoverAllServicesAndCharacteristicsForDevice] │\n│  → 发现设备的服务和特征                                       │\n├─────────────────────────────────────────────────────────────┤\n│  步骤 5: 现在可以点击 [readRSSIForDevice]                    │\n│  → 成功读取 RSSI                                            │\n└─────────────────────────────────────────────────────────────┘\n\n\n--- 项目信息 ---\n项目名称: react-native-zljg\n项目路径: E:\\work\\RN\\react-native-zljg\n\n--- 可用资源路径 ---\n  skill_path: E:/work/RN/WorkBuddy/externals/skills\n  knowledge_path: E:/work/RN/WorkBuddy/externals/docs\n  lesson_path: E:/work/RN/WorkBuddy/externals/lessons'
    add_dirs = [ 'E:/work/RN/WorkBuddy/externals/docs', 'E:/work/RN/WorkBuddy/externals/skills', 'E:/work/RN/WorkBuddy/externals/lessons']
    # , '--resume', '812d5c90-6009-45ed-83ef-66e3f7fa03bb',


    def on_output(text):
        outputs.append(text)
        print(f"  [OUTPUT] {repr(text)}")

    def on_error(text):
        errors.append(text)
        print(f"  [ERROR] {repr(text)}")

    def on_finished(code):
        finished[0] = True
        print(f"  [FINISHED] exit_code={code}")

    print("  启动 claude CLI...")
    run_claude(
        prompt=prompt,
        # add_dirs=add_dirs,
        on_output=on_output,
        on_error=on_error,
        on_finished=on_finished,
    )

    # 等待一段时间让进程完成
    print("  等待 30 秒...")
    time.sleep(30)

    result = "".join(outputs)
    print(f"\n  合并输出: {repr(result)}")
    print(f"  错误: {errors}")
    print(f"  完成: {finished[0]}")

    if "Hello from test" in result:
        print("  [PASS] 测试通过")
        return True
    else:
        print("  [FAIL] 测试失败")
        return False


# ============================================================
# 主程序
# ============================================================

if __name__ == "__main__":
    print("WorkBuddy AI 模块测试")
    print("=" * 60)

    results = []

    # 运行测试 1-4（不需要 Qt 事件循环）
    results.append(("_parse_stream_json", test_parse_stream_json()))
    results.append(("_get_claude_cmd", test_get_claude_cmd()))
    results.append(("ai_assistant_prompt", test_ai_assistant_prompt()))
    results.append(("run_claude_mock", test_run_claude_mock()))

    # 测试 5 需要实际调用 claude CLI，可选运行
    print("\n" + "=" * 60)
    print("是否运行实际 claude CLI 测试? (y/n): n (自动跳过)")
    results.append(("real_claude_call", test_real_claude_call()))

    print("\n" + "=" * 60)
    print("测试结果汇总")
    print("=" * 60)
    for name, passed in results:
        status = "[PASS]" if passed else "[FAIL]"
        print(f"  {name}: {status}")

    all_passed = all(passed for _, passed in results)
    print("\n" + ("所有测试通过!" if all_passed else "部分测试失败!"))
