# -*- coding: utf-8 -*-
"""非阻塞确认卡片落盘 store 验证（纯 Python，零 Qt/WebEngine 依赖）。

覆盖 `core/ai_module/pending_questions.py`：
1. `pending_path` 指到 `<项目>/.worknode/pending_questions.json`。
2. CRUD：`add_pending`（同 id 幂等更新）/ `find_pending` / `update_pending`
   （未命中不写盘）/ `delete_pending`。
3. `new_record` 字段齐全、`status="pending"`。
4. `mark_answered`：题目声明 `needs_ai_followup: True`（AI 续办）→ `status="answered"`
   + `queue_requested=True`；纯人工结论（无续办）→ `status="completed"`（人工完结，
   不再交给 AI）；`mark_ignored` 归档未处理卡；`set_queue_paused` 暂停入队卡。
   `unconsumed_answers` 走 `answer_ready` 多字段门控（answered + queue_requested
   + answered_at + 未暂停），按确认时间升序。
5. `render_answers_for_ai`：无记录 → 空串；题目 + 选中项 + 截图路径都在；
   未作答的题目标「用户未作选择」；**pending/completed/consumed 的记录不参与渲染**
   （渲染走 `answer_ready` 同一扇门）。
6. `mark_consumed`：只消费 answer_ready 的卡、写 `consumed_at`；空 ids / 未命中返回 False。
7. `materialize_images`：data URL 解码成文件、路径原样保留、非字符串丢弃、
   写失败丢弃；JSON 里不存 base64。
8. `read_image_data_url`：读回 data URL；扩展名白名单外/文件不存在/超上限 → None；
   已是 data URL 的原样返回。
9. 坏文件容错：坏 JSON / 非数组 / 元素缺 id 都安全返回；写失败不抛。
"""

import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.ai_module.pending_questions import (
    ANSWERS_SECTION_HEADING,
    MAX_IMAGE_BYTES,
    add_pending,
    delete_pending,
    find_pending,
    mark_answered,
    mark_consumed,
    mark_ignored,
    set_queue_paused,
    materialize_images,
    new_record,
    pending_path,
    read_image_data_url,
    read_pending,
    records_for_session,
    render_answers_for_ai,
    resolve_image_path,
    unconsumed_answers,
    update_pending,
    write_pending,
)

PASSED = 0
FAILED = 0

# 1×1 透明 PNG（真实 base64，解码后是合法 PNG 头）
_PNG_B64 = (
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmM"
    "IQAAAABJRU5ErkJggg=="
)


def check(label: str, cond: bool, detail: str = "") -> None:
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def eq(label: str, got, want) -> None:
    check(label, got == want, f"got={got!r} want={want!r}")


def _p(text: str, answers: dict[str, list[str]]) -> dict:
    """构造一份 UI 作答回传的 payload（结构对齐 _JsBridge.onAskSubmit）。"""
    return {
        "responses": [
            {"question": q, "answers": a} for q, a in answers.items()
        ]
    }


def main() -> None:
    tmp = tempfile.mkdtemp(prefix="wb_pending_")
    try:
        # ── 1. 路径 ──
        eq("pending_path 指向 <项目>/.worknode/pending_questions.json",
           pending_path(tmp).replace("\\", "/").endswith(
               "/.worknode/pending_questions.json"), True)
        eq("空项目 read_pending 返回空表", read_pending(tmp), [])
        eq("空 project_dir 安全", read_pending(""), [])

        # ── 2. new_record ──
        rec = new_record(
            "qid-1", "DemoProject", "run-key-1",
            session_id="sess-1",
            questions=[{"question": "结果是否正常？", "options": []}],
            images=["shot.png"],
        )
        eq("new_record.status 默认 pending", rec["status"], "pending")
        eq("new_record 字段齐全",
           sorted(["id", "created_at", "project", "run_key", "session_id",
                   "questions", "images", "status", "answer",
                   "answered_at", "consumed_at", "queue_requested"]) == sorted(rec.keys()), True)
        eq("new_record 无 answer", rec["answer"], None)
        check("new_record.created_at 非空", bool(rec["created_at"]))

        # ── 3. CRUD ──
        check("add_pending 首次返回 True", add_pending(tmp, rec) is True)
        eq("读回一条", len(read_pending(tmp)), 1)
        eq("find_pending 命中", find_pending(tmp, "qid-1")["project"], "DemoProject")
        eq("find_pending 未命中返回 None", find_pending(tmp, "nope"), None)

        rec2 = new_record("qid-2", "DemoProject", "run-key-1",
                          questions=[{"question": "第二个", "options": []}])
        add_pending(tmp, rec2)
        eq("追加后两条", len(read_pending(tmp)), 2)

        # 同 id 视为更新（幂等），不产生重复；带上 needs_ai_followup（AI 续办语义）
        rec_dup = new_record("qid-1", "DemoProject", "run-key-1",
                             questions=[{"question": "改过的问题", "options": [],
                                         "needs_ai_followup": True,
                                         "follow_up": "按答复修复并回写"}])
        add_pending(tmp, rec_dup)
        eq("同 id 再 add 不重复", len(read_pending(tmp)), 2)
        eq("同 id 内容已更新",
           find_pending(tmp, "qid-1")["questions"][0]["question"], "改过的问题")

        check("update_pending 命中返回 True",
              update_pending(tmp, "qid-2", status="blocked") is True)
        eq("update_pending 生效", find_pending(tmp, "qid-2")["status"], "blocked")
        check("update_pending 未命中返回 False",
              update_pending(tmp, "nope", status="x") is False)
        check("update_pending 未命中不写盘",
              find_pending(tmp, "qid-1")["status"] == "pending")

        check("delete_pending 命中返回 True", delete_pending(tmp, "qid-2") is True)
        eq("删除后只剩一条", len(read_pending(tmp)), 1)
        check("delete_pending 未命中返回 False", delete_pending(tmp, "qid-2") is False)

        # ── 4. mark_answered / unconsumed_answers ──
        add_pending(tmp, new_record("qid-3", "DemoProject", "run-key-1",
                                    questions=[{"question": "第三个", "options": []}]))
        check("mark_answered 命中", mark_answered(tmp, "qid-1", _p("结果是否正常？", {"结果是否正常？": ["正常"]})) is True)
        check("mark_answered 未命中返回 False", mark_answered(tmp, "nope", {}) is False)
        r1 = find_pending(tmp, "qid-1")
        eq("mark_answered 置 answered", r1["status"], "answered")
        check("mark_answered 写 answered_at", bool(r1["answered_at"]))
        eq("续办卡写 queue_requested", r1.get("queue_requested"), True)

        # 纯人工结论（无 needs_ai_followup）→ 人工完结，不再交给 AI
        add_pending(tmp, new_record("qid-h", "DemoProject", "run-key-1",
                                    questions=[{"question": "界面长啥样？", "options": []}]))
        check("人工完结卡 mark_answered 命中",
              mark_answered(tmp, "qid-h", _p("界面长啥样？", {"界面长啥样？": ["正常"]})) is True)
        rh = find_pending(tmp, "qid-h")
        eq("无续办 → status=completed（人工完结）", rh["status"], "completed")
        eq("无续办 → queue_requested=False", rh.get("queue_requested"), False)
        check("completed 不进 unconsumed",
              "qid-h" not in [r["id"] for r in unconsumed_answers(tmp)])

        # 归档未处理卡：留历史、不提交 AI
        add_pending(tmp, new_record("qid-ig", "DemoProject", "run-key-1",
                                    questions=[{"question": "过期问题", "options": []}]))
        check("mark_ignored 命中", mark_ignored(tmp, "qid-ig") is True)
        eq("ignored 状态落盘", find_pending(tmp, "qid-ig")["status"], "ignored")
        check("mark_ignored 对已答题返回 False", mark_ignored(tmp, "qid-1") is False)

        mark_answered(tmp, "qid-2", _p("第二", {"第二": ["A"]}))  # qid-2 已删 → 不命中
        un = unconsumed_answers(tmp)
        eq("unconsumed 只取 answer_ready（answered+queue_requested）",
           [r["id"] for r in un], ["qid-1"])
        eq("qid-3 仍是 pending（不在 unconsume 里）",
           find_pending(tmp, "qid-3")["status"], "pending")

        # 暂停入队卡：answer_ready 门控含 queue_paused
        check("set_queue_paused 命中", set_queue_paused(tmp, "qid-1", True) is True)
        eq("暂停后 unconsumed 为空",
           [r["id"] for r in unconsumed_answers(tmp)], [])
        check("set_queue_paused 恢复", set_queue_paused(tmp, "qid-1", False) is True)
        eq("恢复后回到 unconsumed",
           [r["id"] for r in unconsumed_answers(tmp)], ["qid-1"])

        # ── 5. render_answers_for_ai ──
        # 渲染断言用一条**独立**记录（qid-1 在上文被「同 id 再 add」改过题目）
        add_pending(tmp, new_record(
            "qid-r", "DemoProject", "run-key-1",
            questions=[{"question": "结果是否正常？", "options": [],
                        "needs_ai_followup": True, "follow_up": "按答复继续"}],
            images=["shot.png"],
        ))
        mark_answered(tmp, "qid-r",
                      _p("结果是否正常？", {"结果是否正常？": ["正常"]}))
        un_r = [r for r in unconsumed_answers(tmp) if r["id"] == "qid-r"]

        eq("无记录 → 空串", render_answers_for_ai([]), "")
        eq("全 pending → 空串",
           render_answers_for_ai([find_pending(tmp, "qid-3")]), "")
        text = render_answers_for_ai(un_r)
        check("段落带标题常量", ANSWERS_SECTION_HEADING in text)
        check("含问题原文", "结果是否正常？" in text)
        check("含用户选择", "正常" in text)
        check("含截图路径", "shot.png" in text)
        check("含确认时间", "用户确认于" in text)
        check("不渲染未回答的卡片", "第三个" not in text)

        # 未作选择的题目 → 「用户未作选择」；空 responses 同样降级
        add_pending(tmp, new_record("qid-4", "DemoProject", "run-key-1",
                                    questions=[{"question": "没答的题", "options": [],
                                                "needs_ai_followup": True,
                                                "follow_up": "按默认分支继续"}]))
        mark_answered(tmp, "qid-4", {"responses": []})
        text4 = render_answers_for_ai(unconsumed_answers(tmp))
        check("未作答的题标「用户未作选择」", "用户未作选择" in text4)

        # 顶层 images + 每问题 images 都进段落
        add_pending(tmp, new_record(
            "qid-5", "DemoProject", "run-key-1",
            questions=[{"question": "带图", "options": [], "images": ["q_shot.png"],
                        "needs_ai_followup": True, "follow_up": "核对截图后继续"}],
            images=["top_shot.png"],
        ))
        mark_answered(tmp, "qid-5", {"responses": [{"question": "带图", "answers": ["OK"]}]})
        text5 = render_answers_for_ai([find_pending(tmp, "qid-5")])
        check("问题级截图进段落", "q_shot.png" in text5)
        check("顶层截图进段落", "top_shot.png" in text5)

        # ── 5b. repro 字段泛化透传：落盘读回原样、答复段不泄漏 ──
        # repro 只随「🔄 复现」run 的提示词走（start_work.handle_pending_repro），
        # 不随答复段回灌给 AI——那是给用户当场复现看的操作指令
        _repro_txt = "重新打开该用例页，连接后断开，截图按钮区域"
        add_pending(tmp, new_record(
            "qid-repro", "DemoProject", "run-key-1", session_id="S-repro",
            questions=[{"question": "断开后按钮是否消失？", "options": [],
                        "repro": _repro_txt,
                        "needs_ai_followup": True, "follow_up": "按答复修复"}],
        ))
        back = find_pending(tmp, "qid-repro")
        eq("repro 随 questions 落盘读回原样",
           back["questions"][0].get("repro"), _repro_txt)
        mark_answered(tmp, "qid-repro",
                      _p("断开后按钮是否消失？", {"断开后按钮是否消失？": ["通过（PASS）"]}))
        text_rp = render_answers_for_ai([find_pending(tmp, "qid-repro")])
        check("答复段不泄漏 repro 指令（只随复现 run 提示词走）",
              _repro_txt not in text_rp and "repro" not in text_rp)

        # ── 6. mark_consumed ──
        check("空 ids 返回 False", mark_consumed(tmp, []) is False)
        check("未命中（pending id）返回 False", mark_consumed(tmp, ["qid-3"]) is False)
        eq("未命中不改状态", find_pending(tmp, "qid-3")["status"], "pending")
        check("消费 answered 返回 True", mark_consumed(tmp, ["qid-1"]) is True)
        c1 = find_pending(tmp, "qid-1")
        eq("消费后状态 consumed", c1["status"], "consumed")
        check("消费后写 consumed_at", bool(c1["consumed_at"]))
        check("已消费的不再出现在 unconsumed",
              "qid-1" not in [r["id"] for r in unconsumed_answers(tmp)])
        check("重复消费同一 id 返回 False", mark_consumed(tmp, ["qid-1"]) is False)

        # ── 6b. records_for_session（卡片按所在会话执行的核心过滤）──
        # 注入与消费共用：某次 run 只带走自己会话（或空 = 旧记录兼容）的卡片
        sess = [
            {"id": "a", "session_id": "S-1", "status": "answered"},
            {"id": "b", "session_id": "S-2", "status": "answered"},
            {"id": "c", "session_id": "", "status": "answered"},   # 存量旧卡片
            {"id": "d"},                                            # 缺字段 = 空
            {"id": "e", "session_id": None, "status": "answered"},  # None = 空
        ]
        eq("过滤：同会话 + 空串兼容", [r["id"] for r in records_for_session(sess, "S-1")],
           ["a", "c", "d", "e"])
        eq("过滤：另一会话拿不到 S-1 的卡",
           [r["id"] for r in records_for_session(sess, "S-2")], ["b", "c", "d", "e"])
        eq("过滤：空目标只兼容旧记录",
           [r["id"] for r in records_for_session(sess, "")], ["c", "d", "e"])
        eq("空入参 → 空列表", records_for_session([], "S-1"), [])
        check("不动原列表（返回新列表）", len(sess) == 5)

        # ── 7. materialize_images ──
        imgs = materialize_images(tmp, "qid-6", [
            f"data:image/png;base64,{_PNG_B64}",
            "relative/shot.png",
            "",
            None,
            123,
        ])
        eq("物化后 2 项（空/非字符串丢弃）", len(imgs), 2)
        check("data URL → 文件已落盘",
              os.path.isfile(imgs[0]) and imgs[0].endswith("qid-6_0.png"))
        with open(imgs[0], "rb") as f:
            check("解码内容是真 PNG", f.read(8) == b"\x89PNG\r\n\x1a\n")
        eq("路径原样保留", imgs[1], "relative/shot.png")
        check("非 list 入参安全", materialize_images(tmp, "x", None) == [])
        check("物化目录在 .worknode/output/pending_images 下",
              ".worknode/output/pending_images" in imgs[0].replace("\\", "/"),
              imgs[0])

        rec6 = new_record("qid-6", "DemoProject", "run-key-1", images=imgs)
        add_pending(tmp, rec6)
        raw = open(pending_path(tmp), encoding="utf-8").read()
        check("JSON 里不存 base64", _PNG_B64 not in raw)
        check("JSON 里是路径", "qid-6_0.png" in raw)

        # ── 8. resolve_image_path / read_image_data_url ──
        eq("相对路径按项目根解析",
           resolve_image_path(tmp, "a/b.png").replace("\\", "/"),
           os.path.join(tmp, "a/b.png").replace("\\", "/"))
        abs_path = os.path.join(tmp, "abs.png")
        eq("绝对路径原样", resolve_image_path(tmp, abs_path), abs_path)

        url = read_image_data_url(tmp, imgs[0])
        check("读回落盘图片得 data URL",
              bool(url) and url.startswith("data:image/png;base64,"))
        check("data URL 内容可解回原字节",
              url.split(",", 1)[1] == _PNG_B64)

        inline = f"data:image/png;base64,{_PNG_B64}"
        eq("已是 data URL 的原样返回", read_image_data_url(tmp, inline), inline)
        eq("不存在的文件 → None", read_image_data_url(tmp, "nope.png"), None)
        eq("扩展名不在白名单 → None", read_image_data_url(tmp, "a/b.txt"), None)
        eq("空串 → None", read_image_data_url(tmp, ""), None)
        eq("非字符串 → None", read_image_data_url(tmp, 5), None)

        # 超上限 → None（用扩展名合法但体积超限的文件）
        big = os.path.join(tmp, "big.png")
        with open(big, "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n" + b"0" * (MAX_IMAGE_BYTES + 1))
        eq("超 MAX_IMAGE_BYTES → None", read_image_data_url(tmp, big), None)
        os.remove(big)

        # 相对路径读回（走 resolve_image_path 分支）
        rel_dir = os.path.join(tmp, ".worknode", "output", "pending_images")
        rel = os.path.relpath(imgs[0], tmp)
        check("相对路径也能读回", bool(read_image_data_url(tmp, rel)),
              f"rel={rel} dir={rel_dir}")

        # ── 9. 坏文件容错 ──
        broken = tempfile.mkdtemp(prefix="wb_pending_broken_")
        try:
            os.makedirs(os.path.join(broken, ".worknode"), exist_ok=True)
            with open(pending_path(broken), "w", encoding="utf-8") as f:
                f.write("{不是合法 JSON")
            eq("坏 JSON → 空表", read_pending(broken), [])
            with open(pending_path(broken), "w", encoding="utf-8") as f:
                f.write('{"a": 1}')
            eq("顶层非数组 → 空表", read_pending(broken), [])
            with open(pending_path(broken), "w", encoding="utf-8") as f:
                json.dump([{"id": "ok"}, {"no_id": 1}, "字符串"], f)
            eq("元素缺 id / 非 dict → 只留合法项",
               [r["id"] for r in read_pending(broken)], ["ok"])
            check("坏文件上 add 仍能自愈",
                  add_pending(broken, new_record("q9", "P", "r")) is True)
            eq("自愈后读回 2 条", len(read_pending(broken)), 2)
        finally:
            shutil.rmtree(broken, ignore_errors=True)

        # 写失败不影响调用方（.worknode 是文件 → makedirs 失败）
        blocked = tempfile.mkdtemp(prefix="wb_pending_blocked_")
        try:
            with open(os.path.join(blocked, ".worknode"), "w", encoding="utf-8") as f:
                f.write("占位文件")
            check("写失败返回 False 不抛",
                  write_pending(blocked, [{"id": "x"}]) is False)
            check("add_pending 写失败返回 False",
                  add_pending(blocked, new_record("x", "P", "r")) is False)
            eq("写失败后读回仍是空表", read_pending(blocked), [])
            check("materialize_images 写失败不抛",
                  materialize_images(blocked, "x", [f"data:image/png;base64,{_PNG_B64}"]) == [])
        finally:
            shutil.rmtree(blocked, ignore_errors=True)

        print(f"\n=== {'ALL VERIFICATIONS PASSED' if FAILED == 0 else str(FAILED) + ' FAILED'} ({PASSED} passed) ===")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    sys.exit(1 if FAILED else 0)


if __name__ == "__main__":
    main()
