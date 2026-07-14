"""文件摘要生成策略（可切换 LLM 或简单方法）"""

import os
from typing import Optional

class BaseSummarizer:
    """抽象基类"""
    def summarize(self, file_path: str, content: str) -> str:
        raise NotImplementedError

class SimpleSummarizer(BaseSummarizer):
    """简单策略：取文件名 + 首行注释 + 关键词（不依赖 LLM）"""
    def summarize(self, file_path: str, content: str) -> str:
        lines = content.split('\n')
        # 提取首行注释（# 或 // 开头）
        first_comment = ""
        for line in lines[:10]:
            stripped = line.strip()
            if stripped.startswith('#') or stripped.startswith('//'):
                first_comment = stripped.lstrip('#').lstrip('/').strip()
                break
        # 文件名（不含扩展名）
        basename = os.path.basename(file_path)
        name_no_ext = os.path.splitext(basename)[0]
        # 简单关键词（取前 5 个非空单词）
        words = [w for w in content.split() if len(w) > 2][:5]
        keywords = ', '.join(words) if words else ''
        return f"{name_no_ext}: {first_comment} [{keywords}]"

class LLMSummarizer(BaseSummarizer):
    """LLM 摘要（需要 api_key 和模型）"""
    def __init__(self, api_key: str, model: str = "claude-sonnet-4-20250514"):
        from anthropic import Anthropic
        self.client = Anthropic(api_key=api_key)
        self.model = model

    def summarize(self, file_path: str, content: str) -> str:
        prompt = f"""为以下文件生成一句简洁的中文摘要（不超过 50 字），概括其功能和主要内容。只返回摘要本身。

文件路径：{file_path}
文件内容（前 2000 字符）：
{content[:2000]}
"""
        response = self.client.messages.create(
            model=self.model,
            max_tokens=100,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text.strip()