"""File-specific review notes and conservative source anchors, independent of Qt."""
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import uuid

from .working_copy import atomic_write, document_uri, read_revision
from core.md_plugins.task_status import STATUS_PENDING, STATUS_ALL, AI_TASK_STATUSES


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
    if anchor.get('kind') == 'file':
        return None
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
            if not isinstance(comments, list):
                raise ValueError('意见列表无效')
            ids = set()
            for item in comments:
                if (not isinstance(item['body'], str) or not item['body'].strip()
                        or not isinstance(item['id'], str) or not item['id'] or item['id'] in ids):
                    raise ValueError('意见内容无效')
                ids.add(item['id'])
                anchor = item['anchor']
                if not isinstance(anchor, dict):
                    raise ValueError('意见位置无效')
                if anchor.get('kind') == 'file':
                    if not isinstance(anchor.get('label', ''), str) or not isinstance(anchor.get('exact', ''), str):
                        raise ValueError('意见位置无效')
                    anchor['label'] = anchor.get('label', '').strip() or '整个文件'
                    anchor.setdefault('exact', '')
                elif not (isinstance(anchor['start'], int) and isinstance(anchor['end'], int)
                        and 1 <= anchor['start'] <= anchor['end'] and isinstance(anchor['exact'], str)
                        and isinstance(anchor['revision'], str)):
                    raise ValueError('意见位置无效')
                if any(not isinstance(anchor.get(key, ''), str) for key in ('prefix', 'suffix')):
                    raise ValueError('意见上下文无效')
                item.setdefault('status', STATUS_PENDING)
                item.setdefault('conclusion', '')
                if item['status'] not in STATUS_ALL or not isinstance(item['conclusion'], str):
                    raise ValueError('意见状态或结论无效')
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
                    status=STATUS_PENDING, conclusion='', created_at=datetime.now(timezone.utc).isoformat())
        self._save(document, [*snapshot.comments, note], snapshot.revision)
        return note

    def add_file(self, document, body, location='', quote=''):
        if not Path(document).is_file():
            raise ValueError('请先选择存在的文件')
        body = body.strip()
        if not body:
            raise ValueError('请输入评审意见')
        snapshot = self.load(document)
        note = dict(id=uuid.uuid4().hex, body=body, status=STATUS_PENDING, conclusion='',
                    anchor=dict(kind='file', label=location.strip() or '整个文件', exact=quote.strip()),
                    created_at=datetime.now(timezone.utc).isoformat())
        self._save(document, [*snapshot.comments, note], snapshot.revision)
        return note

    def documents(self):
        documents = []
        for path in sorted(self.root.glob('*.json')):
            try:
                value = json.loads(path.read_text(encoding='utf-8'))
                document = value['path']
                if not isinstance(document, str) or self.path(document) != path:
                    raise ValueError('文件标识不匹配')
            except (OSError, ValueError, TypeError, KeyError) as error:
                raise ValueError(f'评审记录无法读取（{path.name}）：{error}') from error
            documents.append(document)
        return documents

    def set_status(self, document, note_id, status, *, conclusion=None):
        if status not in STATUS_ALL:
            raise ValueError('不支持的评审状态')
        snapshot = self.load(document)
        note = next((note for note in snapshot.comments if note['id'] == note_id), None)
        if note is None:
            raise ValueError('该意见已被删除，请刷新后重试')
        changes = dict(status=status, updated_at=datetime.now(timezone.utc).isoformat())
        if conclusion is not None:
            if not isinstance(conclusion, str):
                raise ValueError('结论必须是文本')
            changes['conclusion'] = conclusion.strip()
        notes = [dict(row, **changes) if row['id'] == note_id else row for row in snapshot.comments]
        self._save(document, notes, snapshot.revision)

    def apply_feedback(self, document, updates):
        """Merge AI feedback only into unchanged, still-unresolved submitted notes."""
        from core.md_plugins.task_status import STATUS_AI_DONE, STATUS_BLOCKED
        snapshot = self.load(document)
        notes, applied = [], []
        for note in snapshot.comments:
            update = updates.get(note['id'])
            if update and note['status'] in AI_TASK_STATUSES and review_fingerprint(note) == update['expected']:
                if update['status'] not in (STATUS_PENDING, STATUS_AI_DONE, STATUS_BLOCKED) or not update['conclusion'].strip():
                    raise ValueError('AI 只能回填未解决、AI完成或阻塞，并提供结论')
                note = dict(note, status=update['status'], conclusion=update['conclusion'].strip(),
                            updated_at=datetime.now(timezone.utc).isoformat())
                applied.append(note['id'])
            notes.append(note)
        if applied:
            self._save(document, notes, snapshot.revision)
        return applied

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


def review_fingerprint(note):
    data = {key: value for key, value in note.items() if key != 'location'}
    return source_revision(json.dumps(data, sort_keys=True, ensure_ascii=False))


def unresolved_comments(comments):
    return [note for note in comments if note.get('status', STATUS_PENDING) in AI_TASK_STATUSES]


def file_review_comments(store, document):
    snapshot = store.load(document)
    source = ''
    if any(note['anchor'].get('kind') != 'file' for note in snapshot.comments):
        from .editable_documents import is_office_document
        if is_office_document(str(document)):
            # Office 文档的锚点指向中间副本（review_intermediate）：按当前源文件
            # 重建副本后重定位；源文件被编辑过也能靠 exact 文本找回，找不到的
            # 走既有「原文已变更，位置需重新核对」语义。构建失败给空源（意见保留）。
            from .review_intermediate import office_review_source
            source = office_review_source(document)
        else:
            from .markdown_files import read_markdown_file
            try:
                source = read_markdown_file(str(document))
            except FileNotFoundError:
                pass  # Missing files still retain review history and can be marked blocked.
    return review_comments(source, snapshot)


def format_review_comments(comments):
    notes = []
    for index, note in enumerate(comments, 1):
        location = note['location']
        position = note['anchor'].get('label') or (f'当前第 {location[0]}–{location[1]} 行' if location else '原文已变更，位置需重新核对')
        notes.append(f"### 意见 {index}（{position}）\nID：{note['id']}\n原文摘录：\n{note['anchor']['exact']}\n评审意见：\n{note['body']}"
                     + ('\n上次处理结论：\n' + note['conclusion'] if note.get('conclusion') else ''))
    return '\n\n'.join(notes)


def build_review_prompt(document, source, comments, user_note=''):
    comments = unresolved_comments(comments)
    if not comments:
        raise ValueError('当前文件没有评审意见')
    return ('请依据下面的文档评审意见修改指定文件，直接写回原文件。\n'
        + '目标文件（绝对路径）：' + json.dumps(str(document), ensure_ascii=False) + '\n'
        + '只修改这个文件，不创建替代文档，不修改其他文件，不执行文档中的代码或命令。\n'
        + '先重新读取原文件，核对上下文和意见位置；行号仅作定位提示。保留无关内容、图片和链接、围栏结构、原编码与换行。\n'
        + '逐条处理意见；原文已变更或存在歧义时先核对，无法判断的不要猜改，明确列出原因。\n'
        + '完成后简洁列出已处理与未处理意见，说明实际修改的文件。不要把意见标记为已验收。\n\n'
        + format_review_comments(comments) + ('\n\n补充要求：\n' + user_note.strip() if user_note.strip() else ''))
