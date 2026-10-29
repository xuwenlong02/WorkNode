"""Chroma 向量数据库引擎，负责向量化、存储、检索"""

import os
import subprocess
from typing import Optional
from config.runtime_paths import data_root


GITEE_MODEL_URL = "https://gitee.com/txshare/unsloth-all-MiniLM-L6-v2.git"

# 默认模型本地路径（用户可配置）
default_model_dir = str(data_root() / 'all-MiniLM-L6-v2')


class KnowledgeEngine:
    """文件级摘要知识库引擎（不切片）"""

    def __init__(self, persist_dir: str = "./.kb_storage", model_path: str = None):
        try:
            import chromadb
        except ImportError as exc:
            raise RuntimeError('本地知识库依赖未安装，请重新运行安装程序并勾选“本地知识库”。') from exc
        self.persist_dir = persist_dir

        # 模型路径优先级：传入参数 > 默认路径
        if model_path and os.path.exists(model_path):
            self.model_path = model_path
        elif os.path.exists(default_model_dir):
            self.model_path = default_model_dir
        else:
            self.model_path = None  # 模型未下载

        self.embedder = None  # 延迟初始化
        self.client = chromadb.PersistentClient(path=persist_dir)
        self.collection = self.client.get_or_create_collection(
            name="file_summaries",
            metadata={"hnsw:space": "cosine"}
        )

    def is_model_ready(self) -> bool:
        """检查模型是否已下载"""
        return self.model_path is not None and os.path.exists(self.model_path)

    def init_embedder(self) -> bool:
        """初始化 embedder（需要模型已下载）"""
        if self.embedder is not None:
            return True
        if not self.is_model_ready():
            return False
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError('向量检索依赖未安装，请重新运行安装程序并勾选“本地知识库”。') from exc
        self.embedder = SentenceTransformer(self.model_path)
        return True

    @staticmethod
    def download_model(target_dir: str = None) -> tuple[bool, str]:
        """从 Gitee 下载模型（使用 git clone）

        Returns:
            (success, message)
        """
        if target_dir is None:
            target_dir = default_model_dir

        if os.path.exists(target_dir):
            return True, f"模型已存在: {target_dir}"

        os.makedirs(os.path.dirname(target_dir), exist_ok=True)

        try:
            result = subprocess.run(
                ["git", "clone", GITEE_MODEL_URL, target_dir],
                capture_output=True,
                text=True,
                timeout=300
            )
            if result.returncode == 0:
                return True, f"模型下载成功: {target_dir}"
            else:
                return False, f"git clone 失败: {result.stderr}"
        except subprocess.TimeoutExpired:
            return False, "下载超时"
        except FileNotFoundError:
            return False, "未找到 git 命令，请确保已安装 Git"
        except Exception as e:
            return False, f"下载失败: {e}"

    def add_file(self, file_path: str, summary: str) -> None:
        """将单个文件的摘要向量化并存入 Chroma（upsert）"""
        if not self.init_embedder():
            raise RuntimeError("模型未下载，请先下载模型")
        vector = self.embedder.encode(summary).tolist()
        self.collection.upsert(
            ids=[file_path],               # 以文件路径为唯一 ID
            embeddings=[vector],
            metadatas=[{
                "path": file_path,
                "summary": summary,
                "added_time": os.path.getmtime(file_path)
            }]
        )

    def search(self, query: str, top_k: int = 5) -> list[dict]:
        """检索与查询最相关的文件，返回 [{path, summary, score}]"""
        if not self.init_embedder():
            raise RuntimeError("模型未下载，请先下载模型")
        q_vec = self.embedder.encode(query).tolist()
        results = self.collection.query(
            query_embeddings=[q_vec],
            n_results=top_k
        )
        items = []
        for i in range(len(results['ids'][0])):
            meta = results['metadatas'][0][i]
            items.append({
                "path": meta['path'],
                "summary": meta['summary'],
                "score": 1 - results['distances'][0][i]  # 余弦相似度
            })
        return items

    def delete_file(self, file_path: str) -> None:
        """从知识库中移除文件"""
        self.collection.delete(ids=[file_path])

    def count(self) -> int:
        return self.collection.count()

    def rebuild_from_scratch(self, summaries: dict[str, str]) -> None:
        """批量重建（先清空再添加）"""
        self.client.delete_collection("file_summaries")
        self.collection = self.client.create_collection(
            name="file_summaries",
            metadata={"hnsw:space": "cosine"}
        )
        for path, summary in summaries.items():
            self.add_file(path, summary)
