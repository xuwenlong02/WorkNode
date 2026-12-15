"""测试 MarkdownPreview 的工具标记渲染（使用工具名称）"""

import sys
sys.path.insert(0, r'E:\work\RN\WorkNode')

from ui.widgets.markdown_preview import MarkdownPreview


def test_tool_markers():
    """测试工具标记渲染"""
    preview = MarkdownPreview()

    # 测试包含 TOOL_RESULT 和 TOOL_USE 标记的文本
    text = """# 测试文档

这是一个测试文档。

[TOOL_USE:Read]Read: ohos-coding-guide.md

[TOOL_RESULT:Read]✅ 1 --- 2 name: ohos-coding-guide 3 description: 鸿蒙 ETS/C++ 编码统一指导。负责迁移处理 + 类型分发。根据 target_module_types 数组加载对应类型指导。 4 --- 5
6 # 鸿蒙 ETS/C++ 编码指导（统一入口） 7

## 普通 Markdown 内容

- 列表项 1
- 列表项 2
"""

    # 测试 _expand_tool_markers 方法
    result = preview._expand_tool_markers(text)
    print("转换后的文本:")
    print(result[:800])
    print("...")

    # 验证工具名称是否正确显示
    assert "Read" in result, "工具名称应该出现在输出中"
    assert "tool-result-block" in result, "应该有折叠块"
    print("\n✓ 测试通过：工具名称正确显示")


if __name__ == "__main__":
    test_tool_markers()
