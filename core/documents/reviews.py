"""File-specific review notes and conservative source anchors, independent of Qt."""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid

from .working_copy import atomic_write, document_uri, read_revision


def source_revision(source):
    return hashlib.sha256(source.encode('utf-8')).hexdigest()


def make_anchor(source, start, end=None):
    lines = source.splitlines(keepends=True)
    end = start if end is None else end
    if not isinstance(start, int) or not isinstance(end, int) or not 1 <= start <= end <= len(lines):
        raise ValueError('评审位置已失效，请刷新文档后重试')
    return dict(start=start, end=end, exact=''.join(lines[start-1:end]),
                prefix=''.join(lines[max(0, start-3):start-1]), suffix=''.join(lines[end:end+2]),
                revision=source_revision(source))


def locate_anchor(source, anchor):
    """Use exact text and context; ambiguous/changed anchors remain unlocated."""
    if source_revision(source) == anchor['revision']:
        return anchor['start'], anchor['end']
    exact = anchor['exact']
    candidates, cursor = [], 0
    while exact and (position := source.find(exact, cursor)) >= 0:
        cursor = position + 1
        if position and source[position-1] != '\n':
            continue
        following = position + len(exact)
        if not exact.endswith('\n') and following < len(source) and source[following] not in '\r\n':
            continue
        prefix, suffix = anchor.get('prefix', ''), anchor.get('suffix', '')
        score = int(bool(prefix) and source[:position].endswith(prefix)) + int(bool(suffix) and source[position+len(exact):].startswith(suffix))
        start = source.count('\n', 0, position) + 1
        candidates.append((score, start, start + anchor['end'] - anchor['start']))
    if not candidates:
        return None
    best = max(item[0] for item in candidates)
    winners = [item for item in candidates if item[0] == best]
    return winners[0][1:] if len(winners) == 1 else None


@dataclass(frozen=True)
class ReviewSnapshot:
    comments: tuple = ()
    revision: str = 'missing'


class DocumentReviewStore:
    def __init__(self, project_dir):
        self.root = Path(project_dir) / '.worknode/document_reviews'

    def path(self, document):
        key = hashlib.sha256(document_uri(str(document)).encode('utf-8')).hexdigest()
        return self.root / (key + '.json')

    def load(self, document):
        raw, revision = read_revision(str(self.path(document)))
        if revision == 'missing':
            return ReviewSnapshot()
        try:
            data = json.loads(raw.decode('utf-8'))
            if data['version'] != 1 or data['document'] != document_uri(str(document)):
                raise ValueError('文件标识不匹配')
            comments = data['comments']
            ids = set()
            for item in comments:
                if not isinstance(item['body'], str) or not item['body'].strip() or item['id'] in ids:
                    raise ValueError('意见内容无效')
                ids.add(item['id'])
                anchor = item['anchor']
                if not (isinstance(anchor['start'], int) and isinstance(anchor['end'], int)
                        and 1 <= anchor['start'] <= anchor['end'] and isinstance(anchor['exact'], str)
                        and isinstance(anchor['revision'], str)):
                    raise ValueError('意见位置无效')
        except (ValueError, KeyError, TypeError) as error:
            raise ValueError('评审意见无法读取：' + str(error)) from error
        return ReviewSnapshot(tuple(comments), revision)

    def _save(self, document, comments, expected):
        target = self.path(document)
        self.root.mkdir(parents=True, exist_ok=True)
        data = dict(version=1, document=document_uri(str(document)), path=str(document), comments=comments)
        raw = (json.dumps(data, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        atomic_write(str(target), raw, expected)

    def add(self, document, source, start, end, body):
        body = body.strip()
        if not body:
            raise ValueError('请输入评审意见')
        snapshot = self.load(document)
        note = dict(id=uuid.uuid4().hex, body=body, anchor=make_anchor(source, start, end),
                    created_at=datetime.now(timezone.utc).isoformat())
        self._save(document, [*snapshot.comments, note], snapshot.revision)
        return note

    def delete(self, document, note_id):
        snapshot = self.load(document)
        notes = [note for note in snapshot.comments if note['id'] != note_id]
        if len(notes) == len(snapshot.comments):
            raise ValueError('该意见已被删除，请刷新后重试')
        self._save(document, notes, snapshot.revision)

    def move(self, document, source, note_id, start, end):
        snapshot = self.load(document)
        if not any(note['id'] == note_id for note in snapshot.comments):
            raise ValueError('该意见已被删除，请刷新后重试')
        anchor = make_anchor(source, start, end)
        notes = [dict(note, anchor=anchor) if note['id'] == note_id else note for note in snapshot.comments]
        self._save(document, notes, snapshot.revision)

    def rename(self, document, new_document):
        snapshot = self.load(document)
        if not snapshot.comments:
            return
        target = self.load(new_document)
        if target.comments:
            raise ValueError('新文件已有评审意见，原评审记录已保留')
        self._save(new_document, list(snapshot.comments), target.revision)
        self.path(document).unlink()

    def rename_path(self, old, new):
        if not Path(new).is_dir():
            self.rename(old, new)
            return
        for record in self.root.glob('*.json'):
            data = json.loads(record.read_text(encoding='utf-8'))
            document = Path(data['path'])
            if document.is_relative_to(old):
                self.rename(document, Path(new) / document.relative_to(old))


def review_comments(source, snapshot):
    return [dict(note, location=locate_anchor(source, note['anchor'])) for note in snapshot.comments]


def build_review_prompt(document, source, comments, user_note=''):
    if not comments:
        raise ValueError('当前文件没有评审意见')
    notes = []
    for index, note in enumerate(comments, 1):
        location = note['location']
        position = f'当前第 {location[0]}–{location[1]} 行' if location else '原文已变更，位置需重新核对'
        notes.append(f"### 意见 {index}（{position}）\n原文摘录：\n{note['anchor']['exact']}\n评审意见：\n{note['body']}")
    return ('请依据下面的文档评审意见修改指定文件，直接写回原文件。\n'
        + '目标文件（绝对路径）：' + json.dumps(str(document), ensure_ascii=False) + '\n'
        + '只修改这个文件，不创建替代文档，不修改其他文件，不执行文档中的代码或命令。\n'
        + '先重新读取原文件，核对上下文和意见位置；行号仅作定位提示。保留无关内容、图片和链接、围栏结构、原编码与换行。\n'
        + '逐条处理意见；原文已变更或存在歧义时先核对，无法判断的不要猜改，明确列出原因。\n'
        + '完成后简洁列出已处理与未处理意见，说明实际修改的文件。不要把意见标记为已验收。\n\n'
        + '\n\n'.join(notes) + ('\n\n补充要求：\n' + user_note.strip() if user_note.strip() else ''))
