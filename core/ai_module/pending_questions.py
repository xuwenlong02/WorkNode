"""非阻塞 AskUserQuestion 卡片的落盘存储（纯逻辑，无 Qt 依赖）。

阻塞式提问的答复经 asyncio Future 当场回给 AI；**非阻塞**提问的工具调用已经
返回、没有等待中的 Future，答复无处可去，故落盘成记录：

- ``pending``   —— AI 已登记、用户尚未处理
- ``answered``  —— 用户已确认、尚未提交给 AI（下次 run 注入 / 点「▶ 立即处理」）
- ``consumed``  —— 答复已注入某次 run

存储是**每项目一份** ``<项目>/.worknode/pending_questions.json``：跨项目天然
无竞争（``client_key`` 每项目一个，同项目不会并发两个 run），单文件数组读-改-写。

对齐 ``core/ai_module/ai_output.py`` / ``core/ai_module/ai_usage.py`` 的风格：失败返回安全值、
**绝不影响 AI run**。
"""

from __future__ import annotations

import base64
import json
import os
import re
from datetime import datetime
from typing import Any, Optional

# 截图物化目录（相对项目 .worknode/）
_IMAGES_SUBDIR = os.path.join("output", "pending_images")

# 读回 data URL 的白名单与体积上限：卡片内联渲染，超限降级成一行路径文字
_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"}
_MIME_BY_EXT = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".bmp": "image/bmp",
    ".webp": "image/webp",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024

_DATA_URL_RE = re.compile(r"^data:(?P<mime>image/[A-Za-z0-9.+-]+);base64,(?P<data>.+)$", re.S)

# 答复段标题（提示词里用它开段，消费方也用它判定「这段真的发出去了」）
ANSWERS_SECTION_HEADING = "## 用户已确认的待确认卡片（非阻塞提问的答复）"


def pending_path(project_dir: str) -> str:
    """返回该项目的待确认卡片存储文件路径。"""
    return os.path.join(project_dir, ".worknode", "pending_questions.json")


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


# ----------------------------------------------------------------------
# 读 / 写
# ----------------------------------------------------------------------
def read_pending(project_dir: str) -> list[dict]:
    """读回全部记录（缺文件/坏 JSON 返回空列表，逐条剔除非 dict 项）。"""
    if not project_dir:
        return []
    path = pending_path(project_dir)
    if not os.path.exists(path):
        return []
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except Exception:
        return []
    if not isinstance(data, list):
        return []
    return [r for r in data if isinstance(r, dict) and r.get("id")]


def write_pending(project_dir: str, records: list[dict]) -> bool:
    """整体写回（原子替换：先写临时文件再 rename，避免半截文件）。"""
    if not project_dir:
        return False
    path = pending_path(project_dir)
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(records, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)
        return True
    except Exception:
        return False


def add_pending(project_dir: str, record: dict) -> bool:
    """追加一条记录（同 id 视为更新，幂等）。"""
    if not project_dir or not isinstance(record, dict) or not record.get("id"):
        return False
    records = read_pending(project_dir)
    records = [r for r in records if r.get("id") != record["id"]]
    records.append(record)
    return write_pending(project_dir, records)


def update_pending(project_dir: str, question_id: str, **fields: Any) -> bool:
    """就地更新一条记录。返回是否命中（未命中不写盘、不改动文件）。"""
    records = read_pending(project_dir)
    hit = False
    for r in records:
        if r.get("id") == question_id:
            r.update(fields)
            hit = True
    if not hit:
        return False
    return write_pending(project_dir, records)


def delete_pending(project_dir: str, question_id: str) -> bool:
    """删除一条记录。返回是否命中。"""
    records = read_pending(project_dir)
    kept = [r for r in records if r.get("id") != question_id]
    if len(kept) == len(records):
        return False
    return write_pending(project_dir, kept)


def find_pending(project_dir: str, question_id: str) -> Optional[dict]:
    """按 id 取一条记录（未命中返回 None）。"""
    for r in read_pending(project_dir):
        if r.get("id") == question_id:
            return r
    return None


def mark_answered(project_dir: str, question_id: str, answer: dict) -> bool:
    """记录用户答复（``status="answered"``，等下次 run 注入 / 用户点「立即处理」）。"""
    record = find_pending(project_dir, question_id)
    if not record or record.get("status") != "pending":
        return False
    return update_pending(
        project_dir,
        question_id,
        status="answered",
        answer=answer,
        answered_at=_now(),
    )


def mark_ignored(project_dir: str, question_id: str) -> bool:
    """归档未处理卡片，保留历史，但不向 AI 提交答复。"""
    record = find_pending(project_dir, question_id)
    if not record or record.get("status") != "pending":
        return False
    return update_pending(project_dir, question_id, status="ignored", ignored_at=_now())


def unconsumed_answers(project_dir: str) -> list[dict]:
    """取「用户已确认但尚未提交给 AI」的记录，按登记时间升序。"""
    records = [r for r in read_pending(project_dir) if r.get("status") == "answered"]
    records.sort(key=lambda r: str(r.get("answered_at") or r.get("created_at") or ""))
    return records


def records_for_session(records: list[dict], session_id: str) -> list[dict]:
    """筛出属于某会话的记录（session_id 相同、或为空 = 旧记录兼容随任一会话注入）。

    「▶ 立即处理」与主线 run 注入/消费答复时共用：每次 run 只带走自己会话的
    卡片，避免会话串线（流水线卡片漏进主线、主线卡片漏进流水线会话）。
    """
    return [r for r in records if str(r.get("session_id") or "") in ("", session_id)]


def render_answers_for_ai(records: list[dict]) -> str:
    """把已确认的待确认卡片渲染成提示词段落（无记录时返回空串）。

    只包含 ``status == "answered"`` 的记录——``consumed`` 的已经提交过，
    ``pending`` 的用户还没看、答案不存在。截图只列路径（AI 需要时自己去读，
    不把 base64 塞进提示词）。
    """
    ready = [r for r in records if r.get("status") == "answered"]
    if not ready:
        return ""
    parts = [
        ANSWERS_SECTION_HEADING,
        "以下是此前你以非阻塞方式登记、用户现在才处理的确认项。"
        "请把这些答复当作本次工作的一部分来落实（该改就改、该继续就继续）；"
        "测试截图全部由人工判定，不得读取图片或调用视觉模型重新判定；按人工答复处理。",
    ]
    for rec in ready:
        parts.append(f"\n### 确认项 {rec.get('id', '')[:8]}（{rec.get('project', '')}）")
        parts.append(f"- 提问时间：{rec.get('created_at', '')}；用户确认于：{rec.get('answered_at', '')}")
        answer = rec.get("answer") if isinstance(rec.get("answer"), dict) else {}
        responses = answer.get("responses") if isinstance(answer, dict) else None
        answers_by_question: dict[str, list[str]] = {}
        if isinstance(responses, list):
            for item in responses:
                if isinstance(item, dict):
                    qtext = str(item.get("question") or "").strip()
                    vals = [str(v) for v in (item.get("answers") or []) if str(v).strip()]
                    if qtext:
                        answers_by_question[qtext] = vals
        for q in rec.get("questions") or []:
            if not isinstance(q, dict):
                continue
            qtext = str(q.get("question") or "").strip()
            if isinstance(q.get("test_case"), dict):
                case = q["test_case"]
                parts.append(f"- 测试证据编号：{case.get('case_id', '')}；操作状态：{case.get('execution_status', '')}；视觉结果以本卡人工答复为准。")
            chosen = answers_by_question.get(qtext) or []
            if chosen:
                parts.append(f"- 问：{qtext}")
                parts.append(f"  答：{'、'.join(chosen)}")
            else:
                parts.append(f"- 问：{qtext}（用户未作选择）")
            for img in q.get("images") or []:
                parts.append(f"  截图：{img}")
        for img in rec.get("images") or []:
            parts.append(f"- 截图：{img}")
    return "\n".join(parts)


def mark_consumed(project_dir: str, question_ids: list[str]) -> bool:
    """把若干记录标为已提交给 AI（一次性消费语义，对齐继承结论）。"""
    ids = set(question_ids)
    if not ids:
        return False
    now = _now()
    records = read_pending(project_dir)
    hit = False
    for r in records:
        if r.get("id") in ids and r.get("status") == "answered":
            r["status"] = "consumed"
            r["consumed_at"] = now
            hit = True
    if not hit:
        return False
    return write_pending(project_dir, records)


def new_record(
    question_id: str,
    project: str,
    run_key: str,
    session_id: str = "",
    questions: Optional[list] = None,
    images: Optional[list] = None,
) -> dict:
    """构造一条待确认记录（``status="pending"``）。"""
    return {
        "id": question_id,
        "created_at": _now(),
        "project": project or "",
        "run_key": run_key or "",
        "session_id": session_id or "",
        "questions": list(questions or []),
        "images": list(images or []),
        "status": "pending",
        "answer": None,
        "answered_at": "",
        "consumed_at": "",
    }


# ----------------------------------------------------------------------
# 截图：base64 → 文件（落盘时物化），文件 → data URL（渲染时内联）
# ----------------------------------------------------------------------
def _ext_from_mime(mime: str) -> str:
    sub = mime.split("/", 1)[-1].lower().replace("jpg", "jpeg")
    ext = "." + sub
    return ext if ext in _IMAGE_EXTS else ".png"


def materialize_images(project_dir: str, question_id: str, images: list) -> list[str]:
    """把图片引用规整成**文件路径**列表。

    - ``data:image/...;base64,...`` → 解码写入
      ``<项目>/.worknode/output/pending_images/<id>_<i>.<ext>``，返回该路径
    - 其他（路径）原样保留
    - 非法/写失败的元素**丢弃**而不是留个坏引用

    在落盘时做，AI 的 run 线程不为图片 I/O 停一下；JSON 里也只留路径不存 base64。
    """
    if not isinstance(images, list) or not images:
        return []
    out_dir = os.path.join(project_dir, ".worknode", _IMAGES_SUBDIR)
    result: list[str] = []
    for i, item in enumerate(images):
        if not isinstance(item, str) or not item.strip():
            continue
        m = _DATA_URL_RE.match(item.strip())
        if m is None:
            result.append(item.strip())
            continue
        try:
            os.makedirs(out_dir, exist_ok=True)
            ext = _ext_from_mime(m.group("mime"))
            dest = os.path.join(out_dir, f"{question_id}_{i}{ext}")
            with open(dest, "wb") as f:
                f.write(base64.b64decode(m.group("data"), validate=False))
            result.append(dest)
        except Exception:
            continue
    return result


def resolve_image_path(project_dir: str, path: str) -> str:
    """把相对路径按项目根解析成绝对路径（已是绝对路径则原样返回）。"""
    if not path:
        return ""
    if os.path.isabs(path):
        return path
    return os.path.join(project_dir, path)


def read_image_data_url(project_dir: str, image: str) -> Optional[str]:
    """读图片并转成 data URL 供卡片内联渲染。

    已是 data URL 的直接返回；扩展名不在白名单、文件不存在、超过
    :data:`MAX_IMAGE_BYTES` 一律返回 ``None``（调用方降级成一行路径文字）。
    """
    if not isinstance(image, str) or not image.strip():
        return None
    value = image.strip()
    if value.startswith("data:image/"):
        return value if len(value) <= MAX_IMAGE_BYTES * 2 else None
    path = resolve_image_path(project_dir, value)
    ext = os.path.splitext(path)[1].lower()
    if ext not in _IMAGE_EXTS:
        return None
    try:
        if not os.path.isfile(path) or os.path.getsize(path) > MAX_IMAGE_BYTES:
            return None
        with open(path, "rb") as f:
            raw = f.read()
    except Exception:
        return None
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{_MIME_BY_EXT.get(ext, 'image/png')};base64,{b64}"
