# -*- coding: utf-8 -*-
"""「首页」项目卡片验证（core/project/project_stats.py + core/ai_module/last_run.py +
ui/components/project_card.py + ui/project_picker.py 卡片化 + main_window 接线）。

契约（勿回退）：
  ① 统计聚合（纯逻辑，临时目录）：usage.jsonl → runs/token/首末时间；
     ai_out 只数 kind=="sid" 的会话文件（_legacy/_main 不算）；schedule.md 只数
     顶级 `#` 步骤的四态计数；last_run.json → 报错态数据源；任一数据源损坏
     只给该源零值，绝不抛；relative_time 表驱动（now 注入）；project_status
     六态真值表（running 压过 error、error 压过 done）；
  ② last_run 往返：写→读/无 .tmp 残留/缺文件→{}/坏 JSON→{}/坏路径→False 不抛；
     缓存：mtime 四元组指纹命中返回同一对象，usage.jsonl 或 last_run.json 的
     mtime 变了重算（轮询通道据此拿报错态）；
  ③ 卡片（离屏 QtWidgets）：左列首字母图标（整高一列、**每项目稳定渐变**）+
     右列四行信息（头行=标题加粗大字+状态徽章 / 相对时间行 / 真进度条+d/total /
     统计行，勿回退成标题行右端远置）、拉丁转大写、中文原样、零硬编码色、
     单击发 clicked、进度行在无顶级步骤时隐藏、update_state 就地翻牌、
     轻投影；固定宽 = 标题行 30 字不换行、最小高 ≈1.5×；
  ④ Picker（离屏 + monkeypatch load_settings/list_projects/is_claude_running）：
     IconMode 矩阵（换行/静态/随宽重排 + gridSize = 卡片固定尺寸）、first_project()
     契约不变、卡片 clicked → open_project_requested；**筛选胶囊 ∧ 搜索叠加**
     （进行中含 blocked/running、报错只留 error、最近使用按 max(last_ts,
     last_run_ts) 降序）、**5s 运行态轮询**（running 立即上翻 / 两拍滞回扛节点
     间隙 / 不可见页早退）；
  ⑤ 源码守卫：Tab 标题「🏠 首页」、卡片单击接线、write_last_run 收尾接线、
     filterPill/projectSearch/_poll_running 存在。

环境：offscreen QtWidgets，绝不 processEvents。
"""
import json
import os
import re
import sys
import tempfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

PASSED = 0
FAILED = 0


def check(label, cond, detail=""):
    global PASSED, FAILED
    if cond:
        PASSED += 1
        print(f"[OK] {label}")
    else:
        FAILED += 1
        print(f"[FAIL] {label} {detail}")


def main() -> int:
    from datetime import datetime, timedelta

    import core.ai_module.ai_usage as au
    from core.ai_module.last_run import last_run_path, read_last_run, write_last_run
    from core.project.project_stats import (
        ProjectStats,
        ProjectStatsCache,
        _schedule_progress,
        gather_stats,
        humanize_tokens,
        project_status,
        relative_time,
        ts_date,
    )

    # ══════════════════ 1. 纯逻辑：聚合 / 人性化 / 缓存 ══════════════════
    tmp = tempfile.mkdtemp(prefix="wb_cards_")

    s0 = gather_stats(os.path.join(tmp, "nope-missing"), "ghost")
    check("1a 不存在的项目目录 → 全零不抛",
          (s0.runs, s0.total_tokens, s0.sessions, s0.steps_total) == (0, 0, 0, 0))

    pdir = os.path.join(tmp, "DemoProject")
    os.makedirs(os.path.join(pdir, ".worknode", "ai_out"))
    s1 = gather_stats(pdir, "DemoProject")
    check("1b 空项目（无任何记录）→ 全零", (s1.runs, s1.sessions, s1.steps_total) == (0, 0, 0))

    # usage：3 条记录（乱序时间戳验证首末取值）
    with open(au.usage_path(pdir), "a", encoding="utf-8") as f:
        for ts, tk in (("2026-01-02 10:00:00", 100),
                       ("2026-01-01 09:00:00", 350_000),
                       ("2026-03-05 12:30:00", 2_400_000)):
            f.write(json.dumps({
                "ts": ts, "model": "m", "input_tokens": tk, "output_tokens": 10,
                "cache_read_tokens": 0, "cache_creation_tokens": 0, "cost_usd": 0.1,
            }) + "\n")
    # ai_out：2 个真会话 + 2 个伪文件
    for key in ("aaa11111", "bbb22222", "_legacy", "_main"):
        with open(os.path.join(pdir, ".worknode", "ai_out", f"{key}.md"), "w",
                  encoding="utf-8") as f:
            f.write("x")
    # schedule：两个顶级步骤（一完成一未开始）+ 一个二级子步骤（不计数）
    with open(os.path.join(pdir, ".worknode", "schedule.md"), "w", encoding="utf-8") as f:
        f.write("# 步骤一 [已完成]\n内容\n## 子步骤\n子内容\n# 步骤二 [未开始]\n内容2\n")

    s2 = gather_stats(pdir, "DemoProject")
    check("1c runs = usage 记录数", s2.runs == 3, s2.runs)
    check("1d total_tokens = 输入总量 + 输出",
          s2.total_tokens == (100 + 350_000 + 2_400_000) + 3 * 10, s2.total_tokens)
    check("1e 会话数只数 sid（_legacy/_main 不算）", s2.sessions == 2, s2.sessions)
    check("1f 首末时间戳（乱序写入）",
          s2.first_ts == "2026-01-01 09:00:00" and s2.last_ts == "2026-03-05 12:30:00",
          (s2.first_ts, s2.last_ts))
    check("1g 进度只数顶级步骤（二级不计数）",
          (s2.steps_done, s2.steps_total) == (1, 2), (s2.steps_done, s2.steps_total))

    # 坏数据源：usage.jsonl 坏 JSON 行 → aggregate 内部容错；schedule 损坏 → 零进度
    bad = os.path.join(tmp, "BadProject")
    os.makedirs(os.path.join(bad, ".worknode"), exist_ok=True)
    with open(au.usage_path(bad), "w", encoding="utf-8") as f:
        f.write("{not-json\n" + json.dumps({"ts": "2026-02-02 08:00:00",
                                            "input_tokens": 5, "output_tokens": 5}) + "\n")
    with open(os.path.join(bad, ".worknode", "schedule.md"), "w", encoding="utf-8") as f:
        f.write("\x00\x01\x02")  # 能读但解析不出步骤（防御：不抛即可）
    s3 = gather_stats(bad, "BadProject")
    check("1h 坏行只丢该行（好记录照常聚合）", s3.runs == 1 and s3.total_tokens == 10, s3)

    # 人性化 / 日期
    eq_cases = [(980, "980"), (356_000, "356K"), (1_240_000, "1.24M"),
                (1_000_000, "1M"), (0, "0"), (999, "999")]
    check("1i humanize_tokens 四档 + 边界",
          all(humanize_tokens(n) == w for n, w in eq_cases),
          [(n, humanize_tokens(n), w) for n, w in eq_cases])
    check("1j ts_date 取日期段", ts_date("2026-01-02 10:00:00") == "2026-01-02"
          and ts_date("") == "" and ts_date("short") == "")

    # 缓存：指纹命中返回同一对象；mtime 变化重算
    cache = ProjectStatsCache()
    a = cache.get(pdir, "DemoProject")
    b = cache.get(pdir, "DemoProject")
    check("1k 缓存命中（同一对象）", a is b)
    upath = au.usage_path(pdir)
    m = os.path.getmtime(upath)
    os.utime(upath, (m + 5, m + 5))
    c = cache.get(pdir, "DemoProject")
    check("1l usage mtime 变化 → 缓存失效重算", c is not a)
    check("1m 空目录键 → 直接聚合不缓存", isinstance(cache.get("", "x"), ProjectStats))

    # ---- 1n relative_time 表驱动（now 注入 → 确定性）----
    rt_now = datetime(2026, 9, 15, 12, 0, 0)
    rt_cases = [
        ("2026-09-15 11:59:30", "刚刚"),          # <60s
        ("2026-09-15 12:00:30", "刚刚"),          # 未来（负数）也当刚刚
        ("2026-09-15 11:00:01", "59分钟前"),
        ("2026-09-15 11:30:00", "30分钟前"),
        ("2026-09-15 08:00:00", "4小时前"),
        ("2026-09-14 12:00:00", "1天前"),
        ("2026-08-20 00:00:00", "26天前"),
        ("2026-08-01 00:00:00", "2026-08-01"),   # >30d 回落日期
        ("", "—"),
        ("garbage", "—"),
    ]
    rt_bad = [(ts, relative_time(ts, now=rt_now), want)
              for ts, want in rt_cases if relative_time(ts, now=rt_now) != want]
    check("1n relative_time 表驱动（档位/坏串/回落日期）", not rt_bad, rt_bad)

    # ---- 1o project_status 六态真值表（单一事实源）----
    ps_cases = [
        (ProjectStats(), False, "idle"),
        (ProjectStats(last_run_ok=True), False, "idle"),          # ok 且无步骤 → idle
        (ProjectStats(steps_total=2, steps_done=1), False, "in_progress"),
        (ProjectStats(steps_total=1, steps_done=0, steps_in_progress=1), False, "in_progress"),
        (ProjectStats(steps_total=2, steps_done=2), False, "done"),
        (ProjectStats(steps_total=3, steps_done=0, steps_blocked=1), False, "blocked"),
        (ProjectStats(last_run_ok=False), False, "error"),
        (ProjectStats(steps_total=2, steps_done=2, last_run_ok=False), False, "error"),  # error 压过 done
        (ProjectStats(last_run_ok=False), True, "running"),       # running 压过 error
    ]
    ps_bad = [(i, project_status(s, r), want)
              for i, (s, r, want) in enumerate(ps_cases)
              if project_status(s, r) != want]
    check("1o project_status 真值表（优先级链）", not ps_bad, ps_bad)

    # ---- 1p last_run 往返（原子写 / 坏文件容错 / 坏路径不抛）----
    lr_dir = os.path.join(tmp, "LastRunProj")
    os.makedirs(lr_dir)
    check("1p write→read 往返 + 无 .tmp 残留",
          write_last_run(lr_dir, False, "boom")
          and read_last_run(lr_dir).get("ok") is False
          and read_last_run(lr_dir).get("error") == "boom"
          and "ts" in read_last_run(lr_dir)
          and not os.path.exists(last_run_path(lr_dir) + ".tmp"),
          read_last_run(lr_dir))
    check("1p2 缺文件 → {}", read_last_run(os.path.join(tmp, "ghost")) == {})
    with open(last_run_path(lr_dir), "w", encoding="utf-8") as f:
        f.write("{not-json")
    check("1p3 坏 JSON → {}", read_last_run(lr_dir) == {})
    with open(last_run_path(lr_dir), "w", encoding="utf-8") as f:
        f.write('["not", "dict"]')
    check("1p4 非 dict → {}", read_last_run(lr_dir) == {})
    blocker = os.path.join(tmp, "blocker")
    with open(blocker, "w", encoding="utf-8") as f:
        f.write("x")
    check("1p5 坏路径 → False 不抛（makedirs 失败被吞）",
          write_last_run(os.path.join(blocker, "sub"), True) is False)

    # ---- 1q _schedule_progress 四元组（已完成/进行中/阻塞/总数）----
    q_dir = os.path.join(tmp, "QuadProject")
    os.makedirs(os.path.join(q_dir, ".worknode"))
    with open(os.path.join(q_dir, ".worknode", "schedule.md"), "w", encoding="utf-8") as f:
        f.write("# A [已完成]\n内容\n# B [正在进行]\n内容\n# C [阻塞]\n内容\n"
                "# D [未开始]\n内容\n## 子 [已完成]\n不计数\n")
    check("1q 四态顶级步骤 → (1,1,1,4)（二级不计数）",
          _schedule_progress(q_dir) == (1, 1, 1, 4), _schedule_progress(q_dir))

    # ---- 1r last_run.json mtime 进缓存指纹（轮询通道）----
    write_last_run(pdir, True)
    cache3 = ProjectStatsCache()
    ra = cache3.get(pdir, "DemoProject")
    rb = cache3.get(pdir, "DemoProject")
    check("1r 指纹命中返回同一对象", ra is rb)
    lpath = last_run_path(pdir)
    ml = os.path.getmtime(lpath)
    os.utime(lpath, (ml + 5, ml + 5))
    check("1r2 last_run mtime 变化 → 缓存失效重算", cache3.get(pdir, "DemoProject") is not ra)

    # ══════════════════ 2. 卡片控件（离屏 QtWidgets） ══════════════════
    from PyQt6.QtCore import QSize, Qt
    from PyQt6.QtWidgets import QApplication, QListView, QPushButton

    app = QApplication([])

    from ui.components.project_card import CARD_HEIGHT, CARD_WIDTH, ProjectCard

    card = ProjectCard("演示项目", ProjectStats(
        name="演示项目", runs=12, total_tokens=2_400_000, sessions=3,
        first_ts="2026-01-01 09:00:00", last_ts="2026-03-05 12:30:00",
        steps_done=1, steps_total=2))
    labels = [c.text() for c in card.findChildren(type(card._progress))]
    check("2a 标题行含项目名", any("演示项目" in t for t in labels), labels)
    check("2b 进度行文本 d/total（完成语义让位进度条）",
          card._progress.text() == "1/2"
          and any(t.strip() == "1/2" for t in labels), labels)
    check("2c 时间行「最近更新」（>30d 回落日期；旧双日期行已删）",
          any(t.startswith("最近更新") and "2026-03-05" in t for t in labels)
          and not any(t.startswith("开始 ") for t in labels), labels)
    check("2d 统计行（token 人性化 + 会话 + 运行）",
          any("2.4M tokens" in t and "会话 3" in t and "运行 12" in t for t in labels), labels)
    clicked = []
    card.clicked.connect(lambda: clicked.append(1))
    card.clicked.emit()
    check("2e clicked 信号可发", clicked == [1])
    card_src = open(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "ui", "components", "project_card.py"),
        encoding="utf-8").read()
    check("2f 零硬编码色值", not re.findall(r"#[0-9A-Fa-f]{3,8}\b", card_src),
          re.findall(r"#[0-9A-Fa-f]{3,8}\b", card_src))
    check("2g objectName 齐全（主题 QSS 钩子，含徽章/进度条）",
          all(f'"{o}"' in card_src for o in
              ("projectCard", "projectCardTitle", "projectCardStats",
               "projectCardProgress", "projectCardIcon", "projectCardBadge",
               "projectCardBar")))
    check("2g2 进度行独立成行 + 徽章在头行（不再与标题同行远置右端）",
          "body.addWidget(self._progress_row)" in card_src
          and "head.addWidget(self._badge)" in card_src
          and "title_row" not in card_src)

    # 无顶级步骤 → 进度行隐藏；无时间戳 → 「—」
    card2 = ProjectCard("空项目", ProjectStats(name="空项目"))
    labels2 = [c.text() for c in card2.findChildren(type(card2._progress))]
    check("2h 无步骤 → 进度行隐藏（行容器显式隐藏）",
          card2._progress_row.isHidden())
    check("2i 无记录 → 日期显示 —", any("—" in t for t in labels2), labels2)

    # 首字母图标：拉丁名首字母转大写；中文名首字原样（upper 无副作用）
    def _icon_text(w):
        found = [c for c in w.findChildren(type(card._progress))
                 if c.objectName() == "projectCardIcon"]
        return found[0].text() if found else None

    card_lat = ProjectCard("demo project", ProjectStats(name="demo project"))
    check("2j 首字母图标（拉丁转大写）", _icon_text(card_lat) == "D", _icon_text(card_lat))
    check("2k 首字母图标（中文取首字）", _icon_text(card) == "演", _icon_text(card))
    check("2l 旧 📁 前缀已移除（标题不再带文件夹 emoji）",
          not any(t.startswith("📁") for t in labels),
          [t for t in labels if t.startswith("📁")])
    check("2m 图标改为左侧整高列（固定宽 + 垂直拉伸，不再挤占标题行）",
          "setFixedSize(36, 36)" not in card_src and "setFixedWidth(" in card_src
          and "Expanding" in card_src, "")
    check("2n 矩阵卡片固定尺寸（宽 = 双列矩阵优先：2W+12 ≤ 1440 窗口视口 ≈1105）",
          card.width() == CARD_WIDTH and card.minimumHeight() == CARD_HEIGHT
          and 2 * CARD_WIDTH + 12 <= 1105 and CARD_WIDTH >= 460
          and CARD_HEIGHT >= 140,
          (card.width(), card.minimumHeight(), CARD_WIDTH, CARD_HEIGHT))

    # ---- 2026-09 改版：进度条 / 徽章 / 渐变图标 / 投影 / 相对时间 ----
    check("2o 真进度条（值/范围；进度行可见）",
          card._bar.value() == 1 and card._bar.maximum() == 2
          and not card._progress_row.isHidden()
          and not card._bar.isTextVisible(),
          (card._bar.value(), card._bar.maximum()))
    from ui.components.project_card import BADGE_ST, BADGE_TEXT
    badge_cases = [
        (ProjectStats(), False, "idle"),
        (ProjectStats(steps_total=2, steps_done=1), False, "in_progress"),
        (ProjectStats(steps_total=2, steps_done=2), False, "done"),
        (ProjectStats(steps_total=3, steps_blocked=1), False, "blocked"),
        (ProjectStats(last_run_ok=False), False, "error"),
        (ProjectStats(last_run_ok=False), True, "running"),  # 运行中压过报错
    ]
    card_b = ProjectCard("徽章", ProjectStats(name="徽章"))
    badge_bad = []
    for b_stats, b_run, b_st in badge_cases:
        card_b.update_state(b_stats, b_run)
        if (card_b._badge.text() != BADGE_TEXT[b_st]
                or card_b._badge.property("st") != BADGE_ST[b_st]):
            badge_bad.append((b_st, card_b._badge.text(), card_b._badge.property("st")))
    check("2p 六态徽章文案/属性（update_state 就地翻牌）", not badge_bad, badge_bad)
    card_b.update_state(ProjectStats(steps_total=5, steps_done=3, name="徽章"), False)
    check("2p2 update_state 刷新进度（3/5）",
          card_b._progress.text() == "3/5" and card_b._bar.value() == 3
          and card_b._bar.maximum() == 5,
          (card_b._progress.text(), card_b._bar.value(), card_b._bar.maximum()))
    from ui.widgets.theme import project_icon_stylesheet
    check("2q 图标样式 = 稳定渐变（同名同、异名异、含 qlineargradient）",
          "qlineargradient" in project_icon_stylesheet("alpha")
          and project_icon_stylesheet("alpha") == project_icon_stylesheet("alpha")
          and len({project_icon_stylesheet(n) for n in ("alpha", "beta", "gamma")}) >= 2,
          project_icon_stylesheet("alpha"))
    icon_lbl = [c for c in card.findChildren(type(card._progress))
                if c.objectName() == "projectCardIcon"]
    check("2q2 卡片图标挂内联渐变样式",
          icon_lbl and "qlineargradient" in icon_lbl[0].styleSheet(),
          icon_lbl[0].styleSheet() if icon_lbl else "missing")
    check("2r 轻投影（QGraphicsDropShadowEffect）", card.graphicsEffect() is not None)
    recent_ts = (datetime.now() - timedelta(minutes=5)).strftime("%Y-%m-%d %H:%M:%S")
    card_rt = ProjectCard("刚更新", ProjectStats(name="刚更新", last_ts=recent_ts))
    check("2s 时间行相对时间（5分钟前）",
          card_rt._time.text() == "最近更新 5分钟前", card_rt._time.text())

    # ══════════════════ 3. Picker 卡片化（monkeypatch 数据源） ══════════════════
    import ui.project_picker as picker_mod
    from ui.project_picker import ProjectPickerPage

    ws = tempfile.mkdtemp(prefix="wb_ws_")
    for name in ("proj-a", "proj-b", "proj-c"):
        os.makedirs(os.path.join(ws, name, ".worknode"), exist_ok=True)
    # proj-a：较早 usage + 一个阻塞顶级步骤（进行中胶囊经 blocked 命中）
    with open(au.usage_path(os.path.join(ws, "proj-a")), "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": "2026-02-01 09:00:00", "input_tokens": 800,
                            "output_tokens": 20, "cost_usd": 0.01}) + "\n")
    with open(os.path.join(ws, "proj-a", ".worknode", "schedule.md"), "w",
              encoding="utf-8") as f:
        f.write("# 阻塞步骤 [阻塞]\n内容\n# 完成步骤 [已完成]\n内容\n")
    # proj-b：usage + last_run ok=false（🟠报错 徽章/胶囊；ts 更晚 → 最近使用排最前）
    with open(au.usage_path(os.path.join(ws, "proj-b")), "a", encoding="utf-8") as f:
        f.write(json.dumps({"ts": "2026-02-01 10:00:00", "input_tokens": 1200,
                            "output_tokens": 34, "cost_usd": 0.01}) + "\n")
    with open(os.path.join(ws, "proj-b", ".worknode", "last_run.json"), "w",
              encoding="utf-8") as f:
        json.dump({"ok": False, "ts": "2026-06-01 10:00:00", "error": "boom"}, f)
    # proj-c：裸项目（无任何记录 → 空闲；最近使用排最后）

    orig_settings = picker_mod.load_settings
    orig_list = picker_mod.project_entries
    orig_running = picker_mod.is_claude_running
    picker_mod.load_settings = lambda: type("S", (), {"workspace_dir": ws})()
    picker_mod.project_entries = lambda d: ["proj-a", "proj-b", "proj-c"]
    try:
        page = ProjectPickerPage()
        page.on_show()   # = refresh()
        check("3a 刷新后三个项目（WorkNode 剔除）", page.project_list.count() == 3)
        check("3b first_project 契约不变（UserRole 存名）",
              page.first_project() == "proj-a", page.first_project())
        from ui.components.project_card import ProjectCard as _PC
        widgets = [page.project_list.itemWidget(page.project_list.item(i))
                   for i in range(page.project_list.count())]
        check("3c 每行 itemWidget 是 ProjectCard",
              all(isinstance(w, _PC) for w in widgets))
        titles = " | ".join(w._name for w in widgets) if widgets else ""
        # ProjectCard 私有字段防御：直接看标题 label 文本
        texts = []
        for i in range(page.project_list.count()):
            w = page.project_list.itemWidget(page.project_list.item(i))
            texts.append(" ".join(l.text() for l in w.findChildren(type(card._progress))))
        check("3d 卡片显示项目名",
              "proj-a" in texts[0] and "proj-b" in texts[1] and "proj-c" in texts[2],
              texts)
        check("3e 行文本留空（卡片吃鼠标事件，列表文本不再重复）",
              all(page.project_list.item(i).text() == ""
                  for i in range(page.project_list.count())))
        check("3f proj-b 统计进卡片（token/运行/报错徽章）",
              any("1.23K tokens" in t and "运行 1" in t for t in texts)
              and "报错" in texts[1], texts)

        opened = []
        page.open_project_requested.connect(lambda n: opened.append(n))
        page._select_name("proj-a")
        # 单击卡片 → 打开 + 选中同步
        widgets[1].clicked.emit()
        check("3g 卡片单击 → open_project_requested（带项目名）",
              opened == ["proj-b"], opened)
        check("3h 卡片单击后选中同步（currentItem 跟随）",
              page._selected_name() == "proj-b", page._selected_name())
        lst = page.project_list
        check("3i 矩阵排布（IconMode + 换行 + 静态 + 随宽重排）",
              lst.viewMode() == QListView.ViewMode.IconMode and lst.isWrapping()
              and lst.movement() == QListView.Movement.Static
              and lst.resizeMode() == QListView.ResizeMode.Adjust)
        check("3j 网格宽度随视口分配，卡片保持固定高度和统一间隔",
              lst.gridSize().height() == CARD_HEIGHT + 2 * lst.spacing()
              and all(lst.item(i).sizeHint().height() == CARD_HEIGHT
                      and lst.item(i).sizeHint().width() == lst.gridSize().width() - 2 * lst.spacing()
                      for i in range(lst.count())))

        # ---- 筛选胶囊 + 搜索（2026-09 改版）----
        pills = [b for b in page.findChildren(QPushButton)
                 if b.objectName() == "filterPill"]
        check("3k 五个筛选胶囊（默认「全部」checked）",
              len(pills) == 5 and pills[0].isChecked()
              and not any(b.isChecked() for b in pills[1:]),
              [b.text() for b in pills])
        check("3k2 胶囊排他组", page._pill_group.exclusive())

        def _names():
            return [page.project_list.item(i).data(Qt.ItemDataRole.UserRole)
                    for i in range(page.project_list.count())]

        def _hidden():
            return [page.project_list.isRowHidden(i)
                    for i in range(page.project_list.count())]

        page._on_pill_clicked("error")
        check("3l 报错胶囊只留报错项目（last_run ok=false）",
              _hidden() == [True, False, True], (_names(), _hidden()))
        page._on_pill_clicked("in_progress")
        check("3m 进行中胶囊含 blocked（proj-a 命中，报错/空闲不命中）",
              _hidden() == [False, True, True], (_names(), _hidden()))
        page._search.setText("proj-a")
        check("3n 搜索与胶囊叠加（AND）", _hidden() == [False, True, True],
              (_names(), _hidden()))
        page._search.setText("")
        page._on_pill_clicked("done")
        check("3o 已完成胶囊（无全完项目 → 全隐）", all(_hidden()), _hidden())
        page._on_pill_clicked("recent")
        check("3p 最近使用重排序（max(last_ts,last_run_ts) 降序、从未跑过最后）",
              _names() == ["proj-b", "proj-a", "proj-c"], _names())
        page._on_pill_clicked("all")
        check("3q 回「全部」恢复插入序 + 全显",
              page.first_project() == "proj-a" and not any(_hidden()), _names())

        # ---- 运行态轮询（直接调用；is_claude_running 打桩）----
        running_on = {"on": True}
        picker_mod.is_claude_running = (
            lambda key: "proj-a" in str(key or "") and running_on["on"]
        )
        page.isVisible = lambda: True  # 离屏直接调用绕过可见性门控
        page._poll_running()
        w0 = page.project_list.itemWidget(page.project_list.item(0))
        check("3r 轮询：running 立即上翻（徽章运行中 + stats 回写 UserRole+1）",
              page._running.get("proj-a") is True
              and w0._badge.text() == BADGE_TEXT["running"]
              and page.project_list.item(0).data(Qt.ItemDataRole.UserRole + 1)
              is not None,
              (page._running.get("proj-a"), w0._badge.text()))
        running_on["on"] = False
        page._poll_running()
        check("3s 两拍滞回：第一拍保持运行中（扛流水线节点间隙）",
              page._running.get("proj-a") is True)
        page._poll_running()
        check("3t 第二拍落下", page._running.get("proj-a") is False)
        del page.isVisible  # 还原 Qt 方法：不可见页早退
        page._poll_running()
        check("3u 不可见页早退（isVisible 门控，miss 不再增长）",
              page._miss.get("proj-a") == 2, page._miss.get("proj-a"))
    finally:
        picker_mod.load_settings = orig_settings
        picker_mod.project_entries = orig_list
        picker_mod.is_claude_running = orig_running

    # ══════════════════ 4. 源码守卫 ══════════════════
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    def read_src(rel):
        with open(os.path.join(root, rel), "r", encoding="utf-8") as f:
            return f.read()

    mw = read_src("ui/main_window.py")
    check("4a Tab 标题已改「🏠 首页」",
          'addTab(self.project_picker, tr("🏠 首页"))' in mw)
    check("4b 旧标题不在 addTab 行",
          'addTab(self.project_picker, "📁 项目")' not in mw)
    pk = read_src("ui/project_picker.py")
    check("4c 卡片单击接线（clicked.connect → _open_by_name）",
          "card.clicked.connect(" in pk and "def _open_by_name(" in pk)
    check("4c2 「打开所选项目」按钮已删（单击卡片即打开；Enter 经 itemActivated 兜底）",
          "打开所选项目" not in pk and "itemActivated" in pk)
    check("4d 网格单元用固定尺寸常量（不随 QSS 字体 polish 时机漂移）",
          "item.setSizeHint(QSize(CARD_WIDTH, CARD_HEIGHT))" in pk)
    check("4e 统计缓存（ProjectStatsCache）", "self._stats_cache = ProjectStatsCache()" in pk)
    check("4f 筛选胶囊 + 搜索框（2026-09 改版）",
          "filterPill" in pk and "projectSearch" in pk)
    check("4g 运行态轮询接线（_poll_running + is_claude_running 前缀匹配）",
          "def _poll_running(" in pk and "is_claude_running" in pk)
    check("4h last_run 收尾落盘接线（🟠报错 数据源）",
          "write_last_run(" in mw, "")

    print(f"\n=== project_cards: {PASSED} passed, {FAILED} failed ===")
    return 1 if FAILED else 0


if __name__ == "__main__":
    sys.exit(main())
