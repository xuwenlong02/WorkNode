# Typora 渲染与插件机制逆向研究（REA）

> 日期：2026-10-16 ｜ WorkNode commit `d70c5cd` ｜ 结构化记录见同目录 [research.json](research.json)
>
> 证据方式：REA（rea-agents 6.5.0）静态分析 `C:\Program Files\Typora\resources`（Evidence
> `ev_884104be5a50b…81975`，2965 个相关文件 / 2601 个 JS 文件 / 361 万 AST 节点），
> 辅以自写 asar 解包器（新版 asar 布局：`u32[4]=4 | header_size | inner_size | json_len`，
> json@16，数据基址 = `4+header_size`）与 frame.js 字节偏移上下文检索。
> **所有机制均为静态推断，未做运行时观测**；主进程（app.asar → `atom.compiled.dist.jsc`）
> 是 V8 字节码，未逆向——但两个研究问题都在渲染器侧，不受影响。

## 1. 工件地图（Typora 1.14.9，Electron）

| 位置 | 内容 | 对本研究的意义 |
|---|---|---|
| `resources/appsrc/window/frame.js` | **1.7MB 渲染器核心**，SystemJS 打包压缩 IIFE | 编辑引擎、渲染管线、懒加载策略全在这里 |
| `resources/html/content.html` | 编辑面骨架：`#write`（WYSIWYG 容器）+ `#typora-source`（源码视图）+ 各类模板 | 初始 DOM 结构与「首渲染预热」设计 |
| `resources/lib.asar` | 仅第三方库：CodeMirror 全语言包、MathJax4、mermaid 3.1MB、bootstrap、pdf 库 | **重库全部按需懒加载**的证据 |
| `resources/app.asar` | 主进程 = V8 字节码（bytenode 风格）+ `launch.dist.js` 加载器 | 文件/窗口/IPC 管理不在本研究范围 |
| `resources/style/themes/` + `docs/Custom Themes.md` | 官方主题体系 | 外部插件问题的官方答案 |
| `resources/page-dist/` | React/CRA 构建的偏好设置页 | 与编辑无关 |

## 2. 研究问题一：编辑与渲染为什么流畅自然

Typora 的答案不是某项黑科技，而是**四层递进的「只在必要时刻、只对必要范围、按空闲优先级干活」**：

### 2.1 模型驱动 DOM + 节点级局部补丁（管线骨架）

- 文档 = 内存中的 md 节点树（`nodeMap`，`before/after/children` 链接，每个节点有
  `cid` 与类型枚举），DOM 里的每个块元素带 `mdtype` + `cid` 属性与模型一一对应。
- 每种节点有自己的 `toHTML()`（frame.js @31024 起，全文件 106 处调用）：**单节点/子集合
  序列化成 HTML 片段**。编辑产生的 patch 对象形如
  `{oldCid, nextFocus, prev, newHtml, command, cursor}`（@40568/@41253/@41734）——
  **只重渲染受影响的节点，再就地替换那一段 DOM**，从不整页重建。
- 替换后走 `refreshUnder(subtree)`（@501764）：只对**该子树**做装饰——数学
  `mathBlock.renderUnder(e)`、代码 `fences.refreshEditor(!1,t,e)`、图
  `diagrams.refreshDiagram(t,e)`、HTML 块、脚注反链、字数 `quickUpdate`。
- **结构化 undo**：每次模型操作都构造 command（`C.makeEmptyCommand()` +
  `undo.push({type:"attr"|"replace", id, …})`，@53531），撤销/重做是模型操作回放，
  不是文本 diff。

### 2.2 逐块 contenteditable（WYSIWYG 不卡的第一道门）

`#write` 整体 `contenteditable=false`，由一个函数逐节点判定哪些叶子才是
`contenteditable='true'`（@31741）：fences/hr/def_link/def_footnote/table/math_block 一律
false，列表任务项 false，普通段落叶子才 true。**结构永不可编辑**——浏览器排版引擎
面对的是「一堆小的可编辑岛」，而不是一个巨大的可编辑文档，这是输入延迟可控的根本。
源码模式则整体切到 `#typora-source` 里的 CodeMirror 实例。

### 2.3 可见性懒装饰（滚动感知，流畅的第二道门）

代码块高亮（CodeMirror 化）是典型重活，Typora 的策略（@100407–@101183）：

1. **首屏只装饰 ~8 块**（`window.IntersectionObserver ? 8 : 30`），其余全部挂
   IntersectionObserver，**滚到可视区才装饰**；
2. 装饰前查 `isScrolling()`（@551093，实现就是「距上次滚动事件 < 60ms」的时间戳判据）：
   滚动未静止 → `setTimeout(..., busyMode ? 1000 : 0)` 推迟到静止后，**保证滚动帧率优先**；
3. CodeMirror 语言包（`lib.asar/codemirror/mode.min.js`，580KB）**懒加载**：第一个代码块
   出现才 `getScript` 拉取（`lazyload()` @101208），加载完再补一轮装饰；
4. 已装饰的 CM 实例带 `modeLoaded` class，后续 refresh 直接复用。

图片同款策略：IntersectionObserver 懒加载（@149614）+ **自然尺寸像素总预算 ~1e7**
（@152893，超出就不再主动刷新大图）+ `failImgCache/loadedImgCache`。

### 2.4 BusyMode：按 DOM 内容估算成本，主动进入「低干扰渲染」

`tryEnterBusyModeWithDelay(100/500)`（@499205）到处出现（打开文件、窗口聚焦、大纲刷新、
全量 refresh 之后）。进入前有一段**成本估算**（@500273）：

```
cost = 1000 * (img/svg/.CodeMirror 数量 * 5 + 代码块数量 * 2)
cost > 1000 * (大文档 ? 1200 : 2400)  →  立即进入 busyMode
```

busyMode 下：fences 装饰批量归零、图片不主动刷新、数学走批量路径、字数/拼写延后——
**打开大文件时先给用户看文本，装饰慢慢补**。配套 `#ty-oversize-body`（content.html）
对超限文件直接拒绝交互渲染。

### 2.5 空闲调度：非关键工作全部让路

- `requestIdleCallback`（带 setTimeout polyfill，@906210）+ 自造
  `requestSmartSchedule(fn, minDelay, timeout)`（@906377：`setTimeout(minDelay)` 后转
  `requestIdleCallback({timeout})`）；
- 字数统计（@206491）、拼写检查初始化（@247505）、自动备份（@730981，1s–10s 智能窗口）
  全部走空闲；拼写检查还有**批量上限**（单批 ≤200 词、命中 30 个拼写错误即停、>1000
  字符的词跳过）。
- MathJax：`startup.typeset:false`（content.html 内联配置）——**绝不自动排版**，全部
  手动批量 `renderUnder(el)`；首次渲染前给 `#write` 加 `ty-before-first-render` class
  （遮罩防闪烁，渲染完 10ms 后移除，@1233125/@1237052）；**行内公式默认不排版**，悬浮
  才渲染预览（`#math-inline-preview`）；`cacheUnder` 把渲染结果与节点缓存对应复用；
  MathJax 本体也走 idle 准备（`window.prepareMathJax` + `requestIdleCallback` Promise，
  @1230201）。
- `content.html` 里还藏着一个 **opacity:0 的预热块**（`<h1>ABCDEFG</h1><p>abcdefg</p>`）：
  首次真实渲染前先让浏览器把字体/样式热起来，避免首屏跳变。

### 2.6 输入路径：beforeinput 拦截 + IME 感知

编辑器在 `#write` 上拦截 `beforeinput`（@527779：`preventDefault` +
`getTargetRanges()` + rangy 还原选区，自行执行结构操作），并绑定
`compositionstart/end`（@527694：**IME 组词期间暂停重解析**，compositionend 才把当前
块重新 `parseFrom`）。中文输入不卡的关键就在这：组词过程中只更新文本，不触碰模型树。

### 2.7 其它确认的细节

- HTML 块放 iframe，注入的脚本用 MutationObserver + `requestAnimationFrame` 节流 +
  `postMessage({msg:"changeHeight"})` 自适应高度（content.html 模板）；
- `runAllScript()`（@500273）：文档内嵌 `<script data-run>` 统一延迟执行；
- TOC/大纲刷新节流 + 渲染完才更新（@363043）。

## 3. 研究问题二：外部插件如何对接

**官方答案：只有 CSS 主题，没有 JS 插件 API。**

- 主题 = 主题文件夹里的一个 `.css` + 资源（`docs/Custom Themes.md`）；三层叠加：
  `{theme}.css`（主题本体）+ `base.user.css`（所有主题的用户覆盖）+
  `{theme}.user.css`（单主题用户覆盖）。运行时切主题就是改三个
  `<link id="theme_css|#base_user_css|#theme_user_css">` 的 href（@630858）；导出/打印
  时收集 `link[css-include]` + 三层 CSS 拼装（@767302）。
- 渲染器暴露的全局对象（@563215）：`window.File`（应用状态/选项/IPC 门面）、
  `window.editor`（编辑器实例）、`window.getMarkdown()`。**官方从未承诺这些 API 稳定**，
  但社区插件体系（如 typora-plugin-gallery）正是通过修改 `window.html` 注入脚本、调用
  这些全局对象实现的——属于「事实 API」，版本间会碎。
- 给 WorkNode 的启示：Typora 有意把扩展面收得极小（CSS），换来版本升级零兼容负担；
  若 WorkNode 想开放 JS 侧插件，必须自己提供一层**有版本承诺的注册面**（见 §4-P2），
  而不是裸暴露内部对象。

## 4. WorkNode `ui/markdown_preview.py` 改进建议

按 Typora 证据映射到现有架构（约束：资产全部内联 `ui/markdown_assets/` 不走 CDN；
extract/restore 单遍正则；就地 DOM 更新语义不动）。

> **落地状态（2026-10）**：P0/P1 六项已全部实现进 `ui/markdown_preview.py`，验证脚本
> `scripts/scripts_verify_preview_perf.py`（14 组）；设计决策与勿回退要点见 CLAUDE.md
> Key Design #22。P2 三项未做，待确认后再实施。

### P0（收益最大、改动面小）✅ 已落地

1. **视口感知的 highlight.js**【已实现】：现在 `_inject_dom` 对 `pre code:not(.hljs)` 全量
   `highlightElement`。改为页面 JS：只高亮首屏（或前后各一屏）+ IntersectionObserver
   滚到再高亮 + 「距上次滚动 <60ms 则推迟」的 `isScrolling` 判据。1.7MB 的 ai_out.md
   一次几百个代码块，首屏只装 ~8 块能显著缩短首渲染到可交互的时间。
   → 实现：`wbDecorateCode` + IO(rootMargin 600px) + `wbIsScrolling`(60ms) + 8ms 分片
   队列 `wbHlPump`；`hljs.highlightAll` 已删、`_inject_dom` 增量路径同走 `wbDecorateCode`。
2. **图片懒加载**【已实现】：模板渲染 `<img>` 时统一加 `loading="lazy" decoding="async"`；AI 输出
   里重复出现的截图（hypium 场景）受益明显。可再加 Typora 式自然尺寸总预算兜底。
   → 实现：`_lazy_img_attrs` 纯函数，`_markdown_to_html` 末段 + `_inject_dom` 双路径
   + MarkdownTextEdit 页内 replace（幂等，已带 loading 跳过）。
3. **首渲染遮罩**【已实现】：`set_markdown` 整页重渲时先保留旧内容/或对 `#content-container` 加
   opacity:0 → `loadFinished` + `document.fonts.ready` 后再揭开（Typora 的
   `ty-before-first-render` 同款思路），消灭切换步骤时的白屏闪烁。
   → 实现：body 初始类 `wb-before-first-render` + `wbReveal`；揭开链在 `_needs_render`
   重渲早退之后（重渲自然重新遮罩）；CSS 1.6s `wb-auto-reveal` 兜底动画防 JS 全挂永久空白。

### P1（结构性优化）✅ 已落地

4. **hljs 语言分包按需注入**【已实现】：Typora 把 580KB 的 CodeMirror 语言包拆出去懒加载；我们可把
   常见语言内联、罕见语言放 `ui/markdown_assets/hljs_langs/*.js`，页面发现未识别语言时
   经 QWebChannel 请求 → 宿主 `runJavaScript` 注入该语言定义（不违反离线约束）。
   → 实现：`_hljs_lang_src`（名字白名单 `^[a-z0-9_-]+$` 防路径逃逸）+ 页面负缓存
   `wbLangRequested`（同语言只请求一次）+ 未命中 `wbHljsLangUnavailable` 回退自动检测；
   放置约定见 `hljs_langs/README.md`。
5. **空闲调度装饰**【已实现】：页面加 `requestIdleCallback` polyfill + `requestSmartSchedule`，
   任务清单 JS 装配、统计行重算、链接处理等非首屏必需工作移到 idle。
   → 实现：`wbSmartSchedule`（ric + setTimeout polyfill）承担高亮队列的空闲续跑；
   其余装配工作按需挂靠同一入口。
6. **用户 CSS 层（对齐 Typora 主题面）**【已实现】：模板 `<head>` 加 `@@USER_CSS@@` 哨兵，宿主启动时
   读 `ui/markdown_assets/user.css`（存在才注入）。用户可无代码自定义预览样式；后续主题
   切换可以只是换这一层，不碰内联资产。
   → 实现：两模板 `<style id="wb-user-css">` 挂在内置样式之后；`_read_user_css` 每次
   直读盘（不走进程缓存，改完重开预览即生效）+ `</style` 中和防提前闭合。

### P2（远期/条件成熟再做）⏸ 未做，待确认

7. **JS 侧插件注册点**：在页面暴露 `window.wbRegisterPlugin(name, {render, onClick})`
   + 事件桥，让围栏插件未来可以选择在 JS 侧渲染交互件（Python 侧仍负责解析与安全
   转义）；这是「有版本承诺的扩展面」，避免走 Typora 社区裸调内部对象的老路。
8. **结构化局部补丁管线**：所见即所得式编辑可参考
   Typora 的「模型树 + toHTML 节点渲染 + patch 对象 + 结构化 undo」完整
   蓝图；IME 组词期间禁止重解析（compositionstart/end 门控）是中文输入流畅的前置条件。
   → 2026-10-20 部分落地：散文/标题在原排版中点击输入，IME 组词期间暂停草稿序列化。
   普通散文保存使用精确源码替换计划（`core/markdown/prose_patch.py`），只渲染提交片段；
   `ui/markdown_prose_patch.py` 复用现有渲染管线并同步登记表，保持其它块的 DOM ID。
   Ctrl+S 不替换活动文本节点，保留光标和浏览器撤销历史；失焦只替换该散文区域。
   保存期间继续输入和再次保存均保留，插件 DOM 与运行状态不重建。
   新增插入区域、段落结构变化和标题拆分也已接入局部更新，保留稳定源文索引与周围插入区。
   任务卡片普通正文独立绑定源文，提交时同步外层围栏快照，保留执行按钮与状态控件。
   源码映射、输入交互、保存确认分别在 `prose_model.js`、`prose_input.js`、`prose_editor.js`；
   MutationObserver 只让改动段落的序列化缓存失效，已验证 2000 段文档不会逐键遍历所有块的 HTML。
   围栏/任务结构变化及跨块引用定义等仍回退完整渲染；尚未实现完整节点树
   或结构化撤销。验证：`tests/test_prose_inline_edit.py`、`tests/prose_input_browser.cjs`。
9. **大文件防护**：已有 1MB 阈值 + 临时文件 setUrl + 15s 看门狗；可补充 Typora 式
   「超限降级为纯文本 + 提示」的显式保护页。

## 5. 局限与未知

- 主进程 V8 字节码未逆向（与本研究两问无关，但 IPC 细节、文件监听策略等未知）。
- 静态分析推断运行时行为，未做性能剖析验证；帧率/内存数据留待后续真机实验。
- Typora 版本 1.14.9 的实现，机制可能随版本变化（如 content-visibility 未使用——
  Electron 老内核支持不佳，Typora 自造了 IntersectionObserver 方案）。
