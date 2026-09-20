"""测试 MarkdownPreview 的工具标记渲染"""

import sys
sys.path.insert(0, r'E:\work\RN\WorkNode')

import re

# 测试正则表达式
_TOOL_RESULT_RE = re.compile(r'\[TOOL_RESULT:([^\]]+)\](.+?)(?=\[TOOL_|\Z)', re.DOTALL)
_TOOL_USE_RE = re.compile(r'\[TOOL_USE:([^\]]+)\](.+?)(?=\[TOOL_|\Z)', re.DOTALL)

def test_tool_result_marker():
    """测试 TOOL_RESULT 标记"""
    text = """[TOOL_RESULT:functions.Read:9]✅ 1 --- 2 name: ohos-coding-guide 3 description: 鸿蒙 ETS/C++ 编码统一指导。负责迁移处理 + 类型分发。根据 target_module_types 数组加载对应类型指导。 4 --- 5
6 # 鸿蒙 ETS/C++ 编码指导（统一入口） 7"""

    match = _TOOL_RESULT_RE.search(text)
    if match:
        print("✓ TOOL_RESULT 正则匹配成功")
        print(f"  tool_id: {match.group(1)}")
        print(f"  content preview: {match.group(2)[:50]}...")
    else:
        print("✗ TOOL_RESULT 正则匹配失败")

def test_tool_use_marker():
    """测试 TOOL_USE 标记"""
    text = """[TOOL_USE:abc123]Bash: git log --oneline -5
一些其他文本"""

    match = _TOOL_USE_RE.search(text)
    if match:
        print("✓ TOOL_USE 正则匹配成功")
        print(f"  tool_id: {match.group(1)}")
        print(f"  summary: {match.group(2)}")
    else:
        print("✗ TOOL_USE 正则匹配失败")

def test_expand_tool_markers():
    """测试完整的 _expand_tool_markers 逻辑"""
    import html as _html

    text = """[TOOL_RESULT:functions.Read:9]✅ 1 --- 2 name: ohos-coding-guide 3 description: 鸿蒙 ETS/C++ 编码统一指导。负责迁移处理 + 类型分发。根据 target_module_types 数组加载对应类型指导。 4 --- 5
6 # 鸿蒙 ETS/C++ 编码指导（统一入口） 7"""

    # 模拟 _expand_tool_markers 逻辑
    result = text

    def _replace_tool_result(match):
        tool_id = match.group(1).strip()
        content = match.group(2).strip()
        status_icon = ""
        if content.startswith("✅"):
            status_icon = "✅"
            content = content[1:].strip()
        elif content.startswith("❌"):
            status_icon = "❌"
            content = content[1:].strip()

        if not content or len(content) < 10:
            return f"\n> {status_icon} 工具结果 (`{tool_id}`)\n"

        escaped_content = _html.escape(content)
        return (
            f'\n<div class="tool-result-block">\n'
            f'<details open>\n'
            f'<summary>{status_icon} {tool_id}</summary>\n'
            f'<pre><code>{escaped_content}</code></pre>\n'
            f'</details>\n'
            f'</div>\n'
        )

    result = _TOOL_RESULT_RE.sub(_replace_tool_result, result)

    print("✓ 转换后的 HTML:")
    print(result[:300])
    print("...")

if __name__ == "__main__":
    print("=" * 60)
    print("测试 MarkdownPreview 工具标记渲染")
    print("=" * 60)

    test_tool_result_marker()
    print()
    test_tool_use_marker()
    print()
    test_expand_tool_markers()
