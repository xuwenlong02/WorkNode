"""将知识库集成到 ai_module 的 Claude 调用中"""

from typing import Optional
from .engine import KnowledgeEngine

class KnowledgeContextProvider:
    """为 Claude 提供本地知识上下文"""

    def __init__(self, engine: KnowledgeEngine):
        self.engine = engine

    def retrieve_context(self, query: str, top_k: int = 3) -> str:
        """检索相关文件摘要，拼接成上下文文本"""
        results = self.engine.search(query, top_k=top_k)
        if not results:
            return ""
        parts = []
        for r in results:
            parts.append(f"- {r['path']}: {r['summary']} (相似度: {r['score']:.2f})")
        return "\n".join(parts)

    def inject_into_prompt(self, original_prompt: str, query: str) -> str:
        """将知识库检索结果注入到用户 prompt 前"""
        context = self.retrieve_context(query)
        if context:
            return f"【本地知识参考】\n{context}\n\n【用户问题】\n{original_prompt}"
        return original_prompt