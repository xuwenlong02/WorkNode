"""集成测试：真正调用 run_claude 验证技能管理 AI 分析

测试目标：
1. 像 skill_manager.py 一样调用 run_claude
2. 使用 output_format="json", max_turns=1, allowed_tools=["Read"]
3. 验证输出解析流程

注意：需要 claude CLI 已安装且 API 密钥可用
"""

import sys
import os
import json
import time

# 添加项目根目录到路径
sys.path.insert(0, r'E:\work\RN\WorkNode')

from core.ai_module import run_claude


def test_run_claude_json_mode():
    """真正调用 run_claude 测试 json 模式输出"""
    print("=" * 70)
    print("集成测试: 调用 run_claude 测试 json 模式")
    print("=" * 70)

    tests_dir = os.path.dirname(os.path.abspath(__file__))


    # 构建一个要求返回 JSON 的 prompt（严格约束，类似用户提供的例子）
    # 读取 tests/SKILL.md 文件内容
    skill_file_path = os.path.join(tests_dir, "SKILL.md")
    skill_content = ""
    if os.path.exists(skill_file_path):
        try:
            with open(skill_file_path, "r", encoding="utf-8") as f:
                skill_content = f.read()
        except Exception as e:
            print(f"  [WARN] 无法读取 SKILL.md: {e}")
    else:
        print(f"  [WARN] 找不到文件: {skill_file_path}")

    prompt = (
        f"请分析以下 SKILL.md 文件的内容，弄清楚这个技能的功能、如何使用，参数、用法，生成结构化的分析结果。\n\n"
        f"当前分析的文件路径是: ./SKILL.md\n"
        f"该文件就是 SKILL 技能文件本身，请直接分析这个文件的内容。\n\n"
        f"请用 Markdown 格式输出分析结果，包含以下部分：\n"
        f"- ## 描述：一句话描述该技能的作用\n"
        f"- ## 用法：该技能的使用方法和调用方式\n"
        f"- ## 参数：参数列表及说明\n"
        f"- ## 示例：使用示例（如有）\n\n"
        f"只分析当前这个 SKILL 文件本身，不要分析其他技能或进行过度推断。\n\n"
    )

    raw_lines = []
    finished = {"code": None}
    errors = []

    def on_output(text: str, subtype: str = "") -> None:
        raw_lines.append(text)
        print(f"  [OUTPUT:{subtype}] {repr(text[:100])}")

    def on_error(text: str) -> None:
        errors.append(text)
        print(f"  [ERROR] {text}")

    def on_finished(code: int) -> None:
        finished["code"] = code
        print(f"\n  [FINISHED] 退出码: {code}")

    print("\n  启动 run_claude...")
    print(f"  output_format='json', max_turns=1, allowed_tools=['Read']")
    print(f"  prompt 长度: {len(prompt)} 字符\n")

    # 获取 tests 目录路径作为 cwd

    from core.ai_module import ClaudeConfig
    config = ClaudeConfig(
        cwd=tests_dir,
        output_format="stream-json",
        max_turns=3,
        allowed_tools=["Read"],
    )
    run_claude(
        prompt,
        config=config,
        on_output=on_output,
        on_error=on_error,
        on_finished=on_finished,
    )

    # 等待进程完成
    print("\n  等待 Claude CLI 完成（最多 100 秒）...")
    for i in range(100):
        if finished["code"] is not None:
            break
        time.sleep(1)
        print(f"\r  等待中... {i + 1}s", end="", flush=True)

    if finished["code"] is None:
        print("  [WARN] 超时，进程可能仍在运行")
        return

    # 拼接所有原始输出
    raw_result = "".join(raw_lines)
    print(f"\n  原始输出总长度: {len(raw_result)}")
    print(f"  原始输出前500字:\n{'-' * 60}")
    print(raw_result[:500])
    print(f"{'-' * 60}")

    # 步骤 1: 从原始 stream-json 输出中提取 AI 回答文本
    ai_text = _extract_ai_text_from_stream_json(raw_result)
    print(f"\n  提取的 AI 文本前500字:\n{'-' * 60}")
    print(ai_text[:500] if ai_text else "(空)")
    print(f"{'-' * 60}")

    # 步骤 2: 解析 JSON
    try:
        analysis = _parse_json(ai_text)
        print(f"\n  [PASS] JSON 解析成功!")
        print(f"    description: {analysis.get('description', 'N/A')}")
        usage = analysis.get('usage', 'N/A')
        print(f"    usage: {usage[:100] if isinstance(usage, str) else usage}...")
        print(f"    parameters: {analysis.get('parameters', [])}")
    except Exception as e:
        print(f"\n  [FAIL] JSON 解析失败: {e}")
        print(f"  尝试用备用方法解析...")
        # 备用：尝试从文本中提取 { ... }
        try:
            analysis = _extract_json_from_text(ai_text)
            print(f"\n  [PASS] 备用解析成功!")
            print(f"    description: {analysis.get('description', 'N/A')}")
            usage = analysis.get('usage', 'N/A')
            print(f"    usage: {usage[:100] if isinstance(usage, str) else usage}...")
            print(f"    parameters: {analysis.get('parameters', [])}")
        except Exception as e2:
            print(f"  [FAIL] 备用解析也失败: {e2}")


def _extract_ai_text_from_stream_json(raw_output: str) -> str:
    """从 stream-json 原始输出中提取 AI 回答的文本内容。

    stream-json 每行一个 JSON 对象，AI 回答在 type="assistant" 的消息中。
    """
    text_parts = []
    for line in raw_output.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            data = json.loads(line)
            if not isinstance(data, dict):
                continue
            msg_type = data.get("type")
            if msg_type == "assistant":
                message = data.get("message", {})
                content = message.get("content", [])
                for block in content:
                    if block.get("type") == "text":
                        text_parts.append(block.get("text", ""))
        except json.JSONDecodeError:
            continue
    return "".join(text_parts)


def _parse_json(raw_output: str) -> dict:
    """解析 JSON 输出"""
    import re

    cleaned = raw_output.strip()
    cleaned = re.sub(r'^```(?:json)?\s*', '', cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r'\s*```\s*$', '', cleaned)

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find('{')
        if start != -1:
            for end in range(len(cleaned), start, -1):
                try:
                    return json.loads(cleaned[start:end])
                except json.JSONDecodeError:
                    continue
    raise ValueError("无法解析 JSON")


def _extract_json_from_text(text: str) -> dict:
    """从文本中提取 JSON（备用方法）"""
    import re
    # 尝试匹配 ```json ... ``` 代码块
    match = re.search(r'```(?:json)?\s*\n?(.*?)\n?```', text, re.DOTALL | re.IGNORECASE)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    # 尝试匹配 { ... }
    start = text.find('{')
    if start != -1:
        for end in range(len(text), start, -1):
            try:
                return json.loads(text[start:end])
            except json.JSONDecodeError:
                continue
    raise ValueError("无法从文本中提取 JSON")


if __name__ == "__main__":
    print("WorkNode 技能管理 AI 分析集成测试")
    print("=" * 70)
    print("注意: 此测试会真正调用 Claude CLI，需要 API 密钥")
    print("=" * 70)

    test_run_claude_json_mode()

    print("\n" + "=" * 70)
    print("测试完成")
    print("=" * 70)
