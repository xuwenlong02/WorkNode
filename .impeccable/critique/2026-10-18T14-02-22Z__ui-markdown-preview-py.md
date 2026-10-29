---
target: ui/markdown_preview.py
total_score: 31
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 2
p2_count: 2
target_identity: "file:E:\\WorkBuddy\\ui\\markdown_preview.py"
target_fingerprint: "sha256:a6096473be97bb351083f52e7cf9e3cb5d439e58912e813f153ea8a23deec53d"
target_path: "E:\\WorkBuddy\\ui\\markdown_preview.py"
timestamp: 2026-10-18T14-02-22Z
slug: ui-markdown-preview-py
---
# Critique #2 — ui/markdown_preview.py（MarkdownPreview + MarkdownTextEdit 双模板）

Method: dual-agent（A: 设计评审子代理 · B: 检测器子代理，隔离并行）
Mode: Operate · Total: 31/40（Good 28–35）· 上轮 24/40（Acceptable）→ +7
Detector(B): preview/textedit 双模板 0 发现（sanity_bad 活性已证：3 低对比发现、exit 2）

## 启发式得分
#1 系统状态可见 4 · #2 贴近真实世界 3 · #3 用户控制自由 3 · #4 一致性与标准 2 · #5 错误预防 3 · #6 识别而非回忆 4 · #7 灵活高效 3 · #8 美学极简 3 · #9 错误恢复 3 · #10 帮助文档 3

## 优先问题（P1×2 P2×2 P3×1）
- [P1] 四族「动作蓝」并存侵蚀单一靛蓝规则（#2196f3 hover/#2f6fdb 编辑/#2563eb 相位标题/#1f4e79+#2f6fbb 卡片蓝；chg-accept 已是正确靛蓝）→ audit + polish
- [P1] 最高风险确认钮（提交回答/允许/拒绝）背离胶囊+靛蓝习语（实底 4px 直角）→ polish
- [P2] ask 卡空提交 + 即时锁死（pointer-events:none 无解，Python 侧不可解锁）→ harden
- [P2] 状态播报仅视觉（run 终态 ::after content、ask 选项无 aria-pressed）→ harden
- [P3] 生成文案绕过 md 管线（flow-definition-note **默认值** 原文渲染、CSS 块重复两份、内联 Consolas 样式、审阅卡 diff open 与文档「默认收起」相悖）→ polish + clarify

## 人物红旗
Alex（审阅卡 diff 全展开成墙、pending 卡五等权按钮）、Sam（::after 终态、选项无 aria-pressed、可编辑块仅 hover 提示）、Riley（空提交锁死、3+3 围栏嵌套字面渲染无提示）
