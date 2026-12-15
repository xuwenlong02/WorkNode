"""测试 MarkdownPreview 完整渲染流程"""

import os
import sys

# 仓库根目录（tests/ 的上一级），避免依赖本机硬编码路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from ui.widgets.markdown_preview import MarkdownPreview


def test_full_rendering():
    """测试完整的 Markdown 渲染流程"""
    app = QApplication(sys.argv)

    preview = MarkdownPreview()

    # 测试包含 TOOL_RESULT 标记的文本
    text = """# 测试文档

这是一个测试文档。

[TOOL_RESULT:functions.Read:9]✅ 1 --- 2 name: ohos-coding-guide 3 description: 鸿蒙 ETS/C++ 编码统一指导。负责迁移处理 + 类型分发。根据 target_module_types 数组加载对应类型指导。 4 --- 5
6 # 鸿蒙 ETS/C++ 编码指导（统一入口） 7

## 普通 Markdown 内容

- 列表项 1
- 列表项 2

```python
print("Hello, World!")
```

[TOOL_USE:abc123]Bash: git log --oneline -5
"""

    preview.set_markdown(text)

    # 获取渲染后的 HTML
    html = preview._buffer
    print("原始 Markdown:")
    print(html[:200] + "...")
    print("\n渲染后的 HTML 预览:")
    # 这里无法直接获取 HTML，但可以通过 _markdown_to_html 方法测试
    html_result = preview._markdown_to_html(html)
    print(html_result[:500])
    print("...")

    print("\n✓ 渲染测试完成")


if __name__ == "__main__":
    test_full_rendering()
