# Design

<!-- impeccable:design-schema 2 -->

---
name: WorkNode
description: 沉稳克制的多项目 AI 工作台——工具就位、进度可见、随时可停。
colors:
  indigo-ink: "#4f46e5"
  indigo-ink-deep: "#4338ca"
  indigo-ink-press: "#3730a3"
  indigo-mist: "#eef2ff"
  indigo-mist-deep: "#e0e7ff"
  indigo-mist-line: "#c7d2fe"
  mist-white: "#f5f6fa"
  bench-white: "#ffffff"
  graphite: "#2c3e50"
  graphite-hover: "#34495e"
  mist-frost: "#ecf0f1"
  graphite-muted: "#7f8c8d"
  lead-hairline: "#bdc3c7"
  mist-line: "#e5e7eb"
  pale-mist: "#eef1f6"
  hover-mist: "#e2e8f0"
  blue-gray: "#5b6673"
  tab-ink: "#1f2937"
  cloud-gray: "#f2f3f5"
  signal-green: "#10a37f"
  session-purple: "#6c5ce7"
  stop-red: "#c0392b"
typography:
  headline:
    fontFamily: "'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "20px"
    fontWeight: 700
    lineHeight: 1.45
  title:
    fontFamily: "'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "18px"
    fontWeight: 600
  card-title:
    fontFamily: "'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "16px"
    fontWeight: 700
  body:
    fontFamily: "'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "14px"
    fontWeight: 400
    lineHeight: 1.6
  label:
    fontFamily: "'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "12px"
    fontWeight: 400
  tab-label:
    fontFamily: "'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "13px"
    fontWeight: 700
  badge-label:
    fontFamily: "'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
    fontSize: "11px"
    fontWeight: 700
  mono:
    fontFamily: "Consolas, 'Courier New', 'Microsoft YaHei', monospace"
    fontSize: "13px"
    fontWeight: 400
rounded:
  xs: "3px"
  sm: "4px"
  md: "6px"
  lg: "8px"
  xl: "10px"
  card: "12px"
  chip: "9px"
  pill: "999px"
spacing:
  control: "6px 14px"
  control-lg: "8px 18px"
  input: "4px 8px"
  list-row: "10px 8px"
  nav-item: "12px"
  content-frame: "16px 24px"
components:
  button-primary:
    backgroundColor: "{colors.indigo-ink}"
    textColor: "#ffffff"
    typography: "{typography.tab-label}"
    rounded: "{rounded.sm}"
    padding: "{spacing.control-lg}"
  button-primary-hover:
    backgroundColor: "{colors.indigo-ink-deep}"
  button-primary-pressed:
    backgroundColor: "{colors.indigo-ink-press}"
  button:
    backgroundColor: "{colors.bench-white}"
    textColor: "{colors.graphite}"
    rounded: "{rounded.sm}"
    padding: "{spacing.control}"
  button-hover:
    backgroundColor: "{colors.hover-mist}"
  input:
    backgroundColor: "{colors.bench-white}"
    textColor: "{colors.graphite}"
    rounded: "{rounded.sm}"
    padding: "{spacing.input}"
  chip-filter:
    backgroundColor: "{colors.bench-white}"
    textColor: "{colors.graphite}"
    rounded: "{rounded.chip}"
  chip-filter-checked:
    backgroundColor: "{colors.indigo-mist-deep}"
    textColor: "{colors.indigo-ink}"
  card-project:
    backgroundColor: "{colors.bench-white}"
    rounded: "{rounded.card}"
  badge-ok:
    backgroundColor: "#dcfce7"
    textColor: "#15803d"
    typography: "{typography.badge-label}"
    rounded: "{rounded.lg}"
  badge-warn:
    backgroundColor: "#fef3c7"
    textColor: "#b45309"
    typography: "{typography.badge-label}"
    rounded: "{rounded.lg}"
  badge-err:
    backgroundColor: "#fee2e2"
    textColor: "#b91c1c"
    typography: "{typography.badge-label}"
    rounded: "{rounded.lg}"
  badge-info:
    backgroundColor: "{colors.indigo-mist-deep}"
    textColor: "{colors.indigo-ink-deep}"
    typography: "{typography.badge-label}"
    rounded: "{rounded.lg}"
  badge-idle:
    backgroundColor: "#f3f4f6"
    textColor: "#6b7280"
    typography: "{typography.badge-label}"
    rounded: "{rounded.lg}"
  banner:
    backgroundColor: "{colors.indigo-mist}"
    rounded: "{rounded.lg}"
  nav-item-selected:
    backgroundColor: "{colors.indigo-ink}"
    textColor: "#ffffff"
    padding: "{spacing.nav-item}"
---

## Overview

WorkNode 的气质是**匠人工作台**：一张收拾停当的台面——工具各就各位（左导航、Dock、胶囊切换），进行中的活计看得见进度（真进度条、流水线节点圆、run 分组卡），任何时刻都能安全叫停（停止按钮、类 PR 审阅卡、非阻塞确认卡）。视觉为此服务：沉稳克制、低饱和中性底，靛墨只在关键处落笔。

产品由两层表面构成：Qt/QSS 外壳（令牌系统在 `ui/theme.py`）与 QWebEngineView 内容面（HTML 模板）。外壳是台面，内容面是台上的工件——外壳保持安静，让 markdown、代码与 AI 输出永远是最醒目的一层。

明暗主题是同一张工作台的两种照明：白天（雾白 + 石墨 + 靛墨）与**夜班车间**（夜蓝底 + 亮靛，见 Colors 一节的映射表）。语义系统不变，只换光照——工具还是那些工具，活还是那件活。

关键特征：

- 静控件、彩状态：控件静息态一律中性色，彩色只出现在状态与身份上
- 平嵌细线：结构由 1px 边线承载，全应用只有两处阴影
- 一支靛墨：唯一的主动作色，稀有是它的分量
- 双层表面：QSS 外壳安静退后，HTML 内容面承载体量
- 功能色不随主题：AI 绿、会话紫、停止红、终端强调色是「设备的颜色」，白天黑夜都一样

## Colors

色彩用**中性工作语汇**命名——靛墨（indigo-ink）、石墨（graphite）、雾白（mist-white）、铅线（lead-hairline）——名字描述材料与光线，不描述情绪。

**主色族 · 靛墨（indigo ink）**：唯一主动作色 `indigo-ink`（#4f46e5），按下加深 `indigo-ink-deep`（#4338ca）→ `indigo-ink-press`（#3730a3）；背景级薄雾 `indigo-mist`（#eef2ff，横幅底）、`indigo-mist-deep`（#e0e7ff，菜单选中/筛选胶囊选中/信息徽章底）、`indigo-mist-line`（#c7d2fe，横幅描边）。

**中性族 · 石墨与雾**：文字主色 `graphite`（#2c3e50，兼任左导航底色——石墨既是墨也是板）；次级文字 `graphite-muted`（#7f8c8d）、页签文字 `blue-gray`（#5b6673）、选中页签文字 `tab-ink`（#1f2937）；窗口底 `mist-white`（#f5f6fa）、面板/输入底 `bench-white`（#ffffff）；描边两级——控件描边 `lead-hairline`（#bdc3c7）、卡片描边 `mist-line`（#e5e7eb）；悬浮态通用底 `hover-mist`（#e2e8f0）、页签底 `pale-mist`（#eef1f6）、表头 `cloud-gray`（#f2f3f5）；导航上的浅字 `mist-frost`（#ecf0f1）、导航悬浮底 `graphite-hover`（#34495e）。

**夜班车间（暗色映射）**——同一语义、第二套照明：

| 语义 | 白天 | 夜班车间 |
|---|---|---|
| 窗口底 | mist-white（#f5f6fa） | #1a1b26 |
| 面板底 | bench-white（#ffffff） | #24283b |
| 输入底 | bench-white（#ffffff） | #1f2335 |
| 控件描边 | lead-hairline（#bdc3c7） | #3b3f4c |
| 卡片描边 | mist-line（#e5e7eb） | #333748 |
| 正文 | graphite（#2c3e50） | #c8ccd4 |
| 次级文字 | graphite-muted（#7f8c8d） | #7a8194 |
| 主动作 | indigo-ink（#4f46e5） | #6366f1（hover #818cf8 / press #4f46e5） |
| 左导航底 | graphite（#2c3e50） | #16161e（字 #a9b1d6，悬浮 #1f2335） |
| 横幅 | indigo-mist（#eef2ff）/ indigo-mist-line（#c7d2fe） | #2a2f3d / #3b4a63 |
| 徽章五态 | 软底同系深字（见 Components） | ok #1c3326/#4ade80 · warn #3a2d12/#fbbf24 · err #3a1d1d/#f87171 · info #2b2b4d/#818cf8 · idle #262b38/#9ca3af |

**功能与身份色（不随主题，有意设计）**：`signal-green`（#10a37f，AI 运行中）、`session-purple`（#6c5ce7，会话管理）、`stop-red`（#c0392b，危险/停止）；终端强调色——gitbash 绿 #1a7f37、wsl 紫 #6441b8、powershell 蓝 #0067b4；run 分组八色（#1f6feb、#8250df、#1a7f37、#bc4c00、#cf222e、#0969da、#9a6700、#6e7781，前缀 🅰–🅷）；项目渐变图标八对色（靛/青/紫/橙/绿/玫/天/岩，按项目名 crc32 稳定取色）。这些是「设备和状态本来的颜色」，换主题不换语义。

**The 静控件彩状态 Rule.** 控件静息态一律中性色；彩色只出现在状态（运行中、报错、阻塞）与身份（终端类型、项目、run 分组）上，绝不作装饰。想加一处颜色时，先问它是不是一个状态。

**The One Indigo Rule.** 靛墨是唯一主动作色，一屏之内大面积出现不超过一次。它的稀有正是它的分量——用多了，按钮就不再意味着「开始」。

## Typography

外壳（Qt/QSS）不设显式字体，跟随系统默认（Windows 上即 Microsoft YaHei UI）；内容面（HTML 模板）显式声明字体栈：`'Microsoft YaHei', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif`，等宽 `Consolas, 'Courier New', 'Microsoft YaHei', monospace`。

层级一览（尺寸带刻意收窄，11–20px）：

- **Headline**（20px/700）：内容面文档 h1、大数值指标
- **Title**（18px/600）：页面标题（开始工作、项目选择页标题）
- **Card title**（16px/700）：项目卡标题、横幅强调行（15px）
- **Body**（14px/400，行高 1.6）：内容面正文——全产品的阅读主体
- **Label**（12px）：卡片统计行、说明文字（muted 灰）
- **Tab label**（13px/700）：页签与切换胶囊文字
- **Badge label**（11px/700）：状态徽章
- **Mono**（13px）：代码块、路径、终端输出

内容面文档标题阶梯：h1 20 · h2 18 · h3 16 · h4 14 · h5 13 · h6 12，一律 700——文档层级全靠字重，不靠字号跳跃；内容面卡片题（lesson、流程头、审阅卡、任务/看板头）统一 14px/700。等宽分两档：块级 13px（代码块、diff、路径块），行内 12px（行内 code；kbd 行高 1.2）。计数类文字（变更统计、任务/看板计数）开 `font-variant-numeric: tabular-nums`，数字跳动不抖。

字重纪律：内容面只用两只真字重——400 与 700（微软雅黑仅这两档真实存在）；500/600 是浏览器合成的伪斜重，一律归并入邻近真档，不新增。

层级靠字重与灰阶完成，不靠拉大尺寸——工具的字要退后，工件的字要清楚。

**The 工具退后 Rule.** 界面文字尺寸带窄（11–20px），层级靠字重与灰阶完成；内容面（markdown 正文）永远比外壳醒目。需要更强层级时先加字重，再考虑加号。

## Layout

骨架是 QMainWindow 的 Dock 工作台：左侧可折叠导航（56px 图标条 ↔ 展开约 300px，按页记忆偏好）；中央是项目 Tab（每项目「任务 / 代码」两个互斥视图）；右列是输出 Dock（AI 输出 / Log / 终端），空闲 3 分钟自动收起，右列最底常驻 ⬆/⬇ 抽屉把手；首页是项目卡矩阵（固定尺寸卡片、双列优先自动换行）。

Markdown 预览宽度随父容器伸缩，正文、插件和卡片使用可用空间，四周留白（16px 24px）；代码块和宽表格在块内滚动。列表行高全局统一（10px 8px，含下拉弹出列表）；页签内容块用 1px 描边 + 8px 圆角围合。桌面自由缩放窗口，插件内按容器宽度调整布局。

节奏原则：同一区域内的间距只用一档；控件内距小于区块内距，区块内距小于页面留白——密度的递减方向就是视线的优先级方向。

## Elevation & Depth

**The 平嵌细线 Rule.** 结构由 1px 边线承载（控件描边铅线、卡片描边雾线），不用阴影表达层级。全应用只有两处阴影；想加第三处时，先回来撤销这个决定。

阴影词表（仅两条）：

- **项目卡投影**（`0 2px 20px rgba(0,0,0,0.12)`）：首页卡片矩阵的轻投影，暗色主题下近不可见、层次交由卡片描边承担
- **胶囊悬停微投影**（`0 1px 4px rgba(26,127,55,0.22)`，色相跟随身份色）：执行胶囊 hover 时的贴地微光，传达「可以按下」

焦点不用发光表达：输入控件聚焦时描边换靛墨（1px），安静而明确。深度的另一来源是表面明度阶梯：窗口底（雾白）→ 面板底（素白）→ 浮层（素白 + 描边）。

## Shapes

圆角阶梯（小→大 = 内嵌→容器）：3px（抽屉把手）→ 4px（按钮/输入/列表项）→ 6px → 8px（徽章、页签面板、横幅、run 分组卡）→ 10px（区块头、项目图标）→ 12px（项目卡、搜索框）→ 999px（胶囊）。

两条结构条：横幅左侧 4px 靛墨条（indigo-ink），选中页签顶部 2px 靛墨条——细条是「这里有一个入口/正在进行」的记号，不占空间。

**The 胶囊即动作 Rule.** 999px 全胶囊只保留给可执行动作——执行命令、本地执行、执行流程、停止；状态徽章（8px）与筛选胶囊（9px）用半胶囊。看到全胶囊，就应该可以点它跑起来。

## Components

组件性格一句话：**静控件彩状态**——平时是工具间里整齐的一排中性控件，一旦有什么在发生，颜色立刻告诉你发生了什么。

**按钮**：标准按钮素白底 + 铅线描边 + 4px 圆角（6px 14px），悬浮换雾底（hover-mist）；主动作按钮整块靛墨、白字加粗（8px 18px），按下逐级加深（deep → press）并下压 1px；危险按钮一档暗红（stop-red）。一个界面只放一个主动作按钮。

**输入**：素白底、铅线描边、4px 圆角（4px 8px）；聚焦时描边换靛墨——不发光、不变形，只有边线换了颜色。选中文字用靛墨底白字。

**筛选胶囊**：9px 半胶囊（3px 12px），静息与按钮同构；选中时换靛雾底（indigo-mist-deep）+ 靛墨字 + 靛墨描边加粗——「点亮」而非「填充」。

**状态徽章**：五态软底同系深字——ok 绿底深绿字（#dcfce7/#15803d）、warn、err、info（复用 indigo-mist-deep/indigo-ink-deep）、idle 灰；8px 圆角、11px 加粗、1px 8px。徽章是状态的最小单位，进卡片头、列表行、进度条旁。

**项目卡**：12px 圆角 + 雾线描边，左列是渐变首字母图标（10px 圆角、20px 白字，八对渐变按项目名稳定取色），右列四行——标题 + 状态徽章、相对时间、真进度条（6px、3px 圆角、靛墨填充）、统计行（12px muted）。悬浮时描边换靛墨。卡片是首页的呼吸单元，固定尺寸、双列优先。

**横幅**：靛雾底（indigo-mist）+ 靛雾描边 + 左侧 4px 靛墨条 + 8px 圆角；标题 15px 靛墨加粗。用于「当前工作上下文」的开场白。

**左导航**：石墨底（#2c3e50）浅霜字（mist-frost），条目 12px 内距；悬浮石墨加深（graphite-hover），选中整条靛墨白字——全应用唯一一块常暗的表面，白天也是深色，像工作台的背板。

**执行胶囊（签名组件）**：999px 全胶囊，软底 + 彩色描边——gitbash 绿（#eaf6ec 底 / #1a7f37 描边字）、wsl 紫、powershell 蓝；悬浮底色加深 + 描边实色 + 贴地微投影，按下回弹 1px。终端只换强调色，形状与动效全应用同构。

**run 分组卡（签名组件）**：并发 AI 运行各自成组——1px 彩色描边（八色之一 + 33% 透明度）、组头彩色字母前缀（🅰–🅷）与状态字、可折叠。交错流一眼可辨。

**流水线节点圆（签名组件）**：五态圆形节点——未开始浅灰空心、进行中蓝底 ▶ 带 1.8s 脉冲光圈、阻塞红底、AI 完成紫底 🤖、完成绿底白 ✓；圆下加粗节点名 + 灰状态行，任务描述进悬浮载荷。图上的动画只有这一处：脉冲 = 有活正在干。

## Do's and Don'ts

**Do**

- Do 用 1px 边线 + 中性底表达层级——结构靠铅线与雾线，不靠阴影
- Do 把彩色留给状态与身份：运行中绿、报错红、进行中蓝、终端强调色、run 分组色、项目渐变
- Do 保持功能色不随主题——AI 绿 #10a37f、会话紫 #6c5ce7、停止红 #c0392b 白天黑夜都一样
- Do 暗色主题按「夜班车间」换表面：同语义、第二套照明（窗口 #1a1b26 / 面板 #24283b / 主动作 #6366f1）
- Do 徽章一律软底同系深字，五种状态五对色，不加新对

**Don't**

- Don't 给控件加新的投影——全应用只有项目卡投影与胶囊悬停微投影两处
- Don't 用靛墨作大面积背景或装饰；一屏之内主动作色大面积出现不超过一次
- Don't 用红色作装饰或强调——红只属于错误、危险与停止（执行胶囊选绿色正是为了避开它）
- Don't 拉大字号做层级——先加字重、再用灰阶；尺寸带守住 11–20px
- Don't 把全胶囊（999px）用在不可执行的东西上——胶囊即动作
- Don't 引入字体栈之外的外壳字体；内容面等宽永远走 Consolas 栈
