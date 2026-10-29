---
target: ui/markdown_preview.py
total_score: 24
max_score: 40
na_heuristics: 
p0_count: 0
p1_count: 2
p2_count: 3
target_identity: "file:E:\\WorkBuddy\\ui\\markdown_preview.py"
target_fingerprint: "sha256:872ecc77d5fd595acec1ccd91ad734a37f1391eec6f6b63e1d28525ab824b293"
target_path: "E:\\WorkBuddy\\ui\\markdown_preview.py"
timestamp: 2026-10-18T12-29-44Z
slug: ui-markdown-preview-py
closed: true
---
# `/impeccable critique` 报告 — `ui/markdown_preview.py`（双 HTML 模板）

**Method: dual-agent (A: a50505bee9bbe1234 · B: ae7b4fbef90fcb852)**

## Nielsen 启发式评分

| # | 启发式 | 分数 | 关键问题 |
|---|---|---|---|
| 1 | 系统状态可见性 | 3 | `.transient-line`、run 分组 spinner、`.exec-result` 四态、`flowPulse` 都在；但无 `aria-live`，流式状态对辅助技术静默；部分状态仅靠 border-left 颜色区分 |
| 2 | 贴近真实世界 | 3 | 微文案整体口语化（「⏸️ AI 的非阻塞确认（AI 已继续，未在此等待）」是范本级）；「围栏」「info string」是内部术语，对公开发布的外部用户不友好 |
| 3 | 用户控制与自由 | 3 | 状态可逆、conflict 弹窗默认 No、审阅卡可复位都好；「🗑 删除」pending 卡无确认直接删 |
| 4 | 一致性与标准 | **1** | 按钮语言四套并存（软底胶囊/实心块/999px 胶囊/实心方块）；蓝 ×5（#0366d6/#0969da/#2f6fbb/#2196f3/#1f4e79）、红 ×4、绿 ×3；`.ask-submit` 同块两条 width 自相矛盾（ui/markdown_preview.py:2757/2767） |
| 5 | 错误预防 | 2 | 全表面赌注最高的动作——审阅卡「拒绝=回退文件」——按钮与卡片零后果提示、零确认（正常路径） |
| 6 | 识别而非回忆 | 3 | 下拉显当前值、图下有名称+状态文字行、data-raw 保原文；扣分：并发流里待办卡会沉底，页内无「待你决策」聚合 |
| 7 | 灵活与效率 | 2 | 就地编辑 Ctrl+Enter/Esc 很棒；流程节点 `<div onclick>`（core/md_plugins/builtins.py:421-425）零键盘路径；右键复制被全局禁用（ui/markdown_preview.py:1118-1144） |
| 8 | 美学与极简 | 2 | 骨架好（900px 留白、details/summary 纪律强）；被配色噪声与 ▶ ! 🤖 ✓ 字形混排（ASCII vs 彩色 emoji）拖垮 |
| 9 | 错误识别诊断恢复 | 3 | `.plugin-syntax-error` 是典范（名+原因+原文+修复方向+role="alert"）；其红 #dc2626 与其余错误红不一致 |
| 10 | 帮助与文档 | 2 | `<code title>` 悬停全路径、ask-fold 展开提示合格；高风险按钮无一字后果说明 |

**总分：24/40（Acceptable 档，20-27）**。失分集中在一致性（#4）与错误预防（#5）——恰好是「人工卡点」产品主张的两根承重柱。

## 设计特异性判定

- **LLM 评审（A）**：内容模板处于「逐卡借色」状态——GitHub Primer、Bootstrap（#28a745/#dc3545）、Material（#2196f3）、Office（#2f6fbb/#1f4e79）的自助餐；DESIGN.md 五条规则在这块最大的用户可见表面基本未落地（靛蓝 #4f46e5 全模板仅 spinner #6366f1 一处；DESIGN.md 只允许两处投影，实际第三处 .flow-popover box-shadow: 0 8px 24px）。不是零特异性——run 分组、首屏遮罩、错误块是有真实设计判断的——但颜色与按钮几何层面 category-interchangeable，DESIGN.md 对此表面目前是愿景文档而非事实描述。
- **确定性扫描（B）**：两模板 0 findings（exit 0）。新鲜度已证（提取产物 20:18 > 源 15:57，含此前 7 项对比度修复）；手造违规样例触发 3 条 low-contrast 证明检测器确实在开火；关闭全部忽略规则复跑结果相同——clean 结论不受抑制规则影响。
- **浏览器叠加层**：跳过——本环境无可注入脚本的浏览器自动化；该表面仅渲染于桌面应用内嵌 QWebEngineView。（回退信号，非失败。）

## 总体印象

骨架优良、皮肤失控。信息架构（run 分组、折叠纪律、渐进渲染）是工程化的好设计；但视觉语言没有单一来源，颜色不再承载信息只承载噪声。最高风险不在美观：「允许」披绿通行灯、「拒绝=回退文件」零提示，把产品最核心的人工卡点变成了视觉上鼓励盲点的橡皮图章。以「为公开发布打磨」的产品原则衡量，24/40 是可用线，不是发布线。

## 做得好的

1. 首渲染双保险遮罩：body.wb-before-first-render + fonts.ready 揭开 + 1.6s CSS 兜底动画——JS 全挂也不会永久白屏。
2. 并发 run 分组体系：wbAppendTarget 定位 + .ai-run-group 折叠 + 终态 ::after「✅ 已完成 / ⛔ 已中断」——可辨读且克制。
3. .plugin-syntax-error（core/md_plugins/process.py:91-94）：role="alert" + 错误名/原因/原文/修复方向四要素。

## 优先问题

### [P1] 高风险动作的配色语义反置 + 后果静默
- 是什么：.perm-allow 实心绿 #28a745 / .perm-deny 实心红 #dc3545（ui/markdown_preview.py:2908-2911、按钮 3961-3962）；审阅卡「❌ 全部拒绝」（4051）无任何后果文案。
- 为什么：「拒绝」是保护性动作却涂危险红；「允许放行白名单外命令」有风险却披绿色。用户第一次点「全部拒绝」时不知道自己刚批准了文件回滚。
- 修法：决策按钮族改「动作=靛蓝实心（允许/接受）、保守=中性描边白底（拒绝）」；.chg-head 下加后果说明行；拒绝按钮加 title。
- 建议命令：/impeccable clarify（后果文案）→ /impeccable polish（按钮语言统一）。

### [P1] 动作色法度瓦解（DESIGN.md 未落地）
- 是什么：通用按钮族蓝 ×5、红 ×4、绿 ×3 各自为政；.flow-popover 是允许清单外第三处投影；暗色支持零命中——暗色外壳下内容面是 900px 白炽柱。
- 为什么：六种色系意味着颜色只承载噪声。DESIGN.md 不约束此表面就不是设计系统。
- 修法：模板顶部 :root 令牌（--wb-accent/--wb-danger/--wb-ok/--wb-muted），通用按钮族改引令牌；popover 阴影并入两处投影规格；暗色按「夜班车间」排期。
- 建议命令：/impeccable polish（本轮）＋ 暗色单独立项。

### [P2] 状态文字对比度不达标
- 是什么：.task-status-running .task-status-label #f0ad4e ≈ 1.9:1（2192——此前 7 项修复只修了同行 .task-subject 的 #b06a00，状态标签本身漏了）；done 标签 #5cb85c ≈ 2.5:1；.flow-node-status #8a94a3、.transient-line #8a8f98、.exec-label #888 均在 3.1-3.5:1。
- 为什么：状态文字恰是最需要被读到的小字。
- 修法：全部下沉 ≥4.5:1：#f0ad4e→#8a5a00 系、#5cb85c→#1a7f37、灰字统一 #57606a。
- 建议命令：/impeccable polish。

### [P2] 键盘可达性缺失
- 是什么：flow-node div onclick（core/md_plugins/builtins.py:421-425）无 tabindex 无 role；全模板无 :focus-visible 定制；无 aria-live。
- 修法：flow-node 加 tabindex="0" role="button" + JS Enter/Space 分发；令牌级 :focus-visible outline；transient/halt 行挂 aria-live="polite"。
- 建议命令：/impeccable audit → /impeccable polish。

### [P2] 渲染面右键复制被全局禁用
- 是什么：contextmenu 统一 preventDefault（ui/markdown_preview.py:1118-1144）。
- 修法：仅对 [data-wb-edit] 与卡片操作区 preventDefault；正文 pre/p 放行原生菜单。
- 建议命令：/impeccable polish。

## 认知负荷

8 项清单 3 项失败 + 1 项轻度（中偏高）：.pending-actions 行 5 颗按钮三种颜色；五套卡片色相无强度排序；审阅卡 details 默认全展开（10 文件 × 150 行 diff 一次倾泻）；待办卡在交错流里沉底。注：任务状态下拉 5 态是 CLAUDE.md 记录的既定产品决策，不计为缺陷。

## 情绪旅程

峰值对（✅ 收工态、首屏遮罩）；谷底诚实但缺「重新点 ▶ 从中断节点继续」指引；权限卡语义安抚反了（见 P1-1）；非阻塞 pending 卡是四张卡里最好的。

## 角色红旗

- Alex（急躁高手）：右键复制被禁；流程图零键盘路径；权限卡粒度只有「本次运行内全部允许」一个粗档——长流水线 = 批准疲劳。
- Sam（依赖辅助技术）：流程图完全不可达；流式状态无 aria-live 全静默；#f0ad4e 1.9:1 重灾区；🤖 是五态字形里唯一彩色 emoji。
- Riley（施压者）：大文档/畸形围栏/超长文本扛得住；软肋是审阅卡默认全展开的无限长滚，与重复 CSS 块（2051-2083 段，A 报告）暗示的「改一处忘另一处」温床。

## 次要观察

.ask-submit 双 width 死代码（已核实）；.pending-actions「忽略」与「删除」语义最近却一色一无色；queue_label 按状态换字；MarkdownTextEdit 自动跟底与主模板滚动恢复哲学相反无注释；循环插件 1.5s 轮询无可见性门控；任务卡容器查询是荣誉提名。

## 值得想的问题

1. 20 节点流水线 × 每节点权限卡 + 绿色「允许」——人工卡点会不会已被设计成批准疲劳？
2. DESIGN.md 与这块表面，谁是事实？不约束 60% 用户可见面积的设计系统还算设计系统吗？
3. 暗色外壳下 900px 白炽内容柱——是排期问题，还是内容模板从未被算进「主题」的范畴问题？
