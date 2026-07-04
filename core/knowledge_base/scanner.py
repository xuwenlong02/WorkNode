"""扫描项目目录，生成摘要并更新知识库"""

import os
from typing import Callable, Optional
from .engine import KnowledgeEngine
from .summarizer import BaseSummarizer


class FileScanner:
    """文件扫描器，支持增量更新"""

    SUPPORTED_EXTENSIONS = {'.py', '.md', '.txt', '.json', '.yaml', '.yml',
                            '.html', '.css', '.js', '.ts', '.java', '.cpp',
                            '.h', '.c', '.cfg', '.conf', '.ini', '.toml'}

    def __init__(self, engine: KnowledgeEngine, summarizer: BaseSummarizer):
        self.engine = engine
        self.summarizer = summarizer
        self.on_progress: Optional[Callable[[str], None]] = None  # 进度回调

    # 默认跳过的目录
    SKIP_DIRS = {'.chroma', '__pycache__', '.git', '.venv', 'venv', 'node_modules', '.idea', '.vscode'}

    def scan_directory(self, root_dir: str, force_rebuild: bool = False) -> int:
        """扫描目录，增量更新知识库，返回新增/更新的文件数"""
        count = 0
        for dirpath, _, filenames in os.walk(root_dir):
            # 跳过不需要扫描的目录
            if self._should_skip_dir(dirpath):
                continue
            for fn in filenames:
                ext = os.path.splitext(fn)[1].lower()
                if ext not in self.SUPPORTED_EXTENSIONS:
                    continue
                fp = os.path.join(dirpath, fn)
                if not self._should_process(fp, force_rebuild):
                    continue
                try:
                    with open(fp, 'r', encoding='utf-8', errors='ignore') as f:
                        content = f.read()
                except:
                    continue
                if not content.strip():
                    continue
                summary = self.summarizer.summarize(fp, content)
                self.engine.add_file(fp, summary)
                count += 1
                # 触发进度回调
                if self.on_progress:
                    self.on_progress(fp)
        return count

    def _should_skip_dir(self, dir_path: str) -> bool:
        """判断目录是否应该跳过"""
        dir_name = os.path.basename(dir_path)
        return dir_name in self.SKIP_DIRS

    def _should_process(self, file_path: str, force: bool) -> bool:
        """判断文件是否需要处理（基于修改时间）"""
        if force:
            return True
        # 检查 Chroma 中是否存在且 mtime 未变
        try:
            existing = self.engine.collection.get(ids=[file_path])
            if existing['ids']:
                stored_mtime = existing['metadatas'][0].get('added_time', 0)
                current_mtime = os.path.getmtime(file_path)
                if abs(current_mtime - stored_mtime) < 1:
                    return False  # 未修改，跳过
        except:
            pass
        return True