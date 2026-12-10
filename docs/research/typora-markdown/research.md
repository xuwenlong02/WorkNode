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

## 6. 研究问题三：粘贴 / 拖入图片怎么处理（2026-12-07 追加）

> 起因：用户报「MarkdownPreview 粘贴图片无法粘贴」，并要求参考 Typora 的设计。
> 证据方式同前（frame.js 1.14.9 字节偏移上下文检索，Typora 一侧仍是静态推断）；
> WorkNode 一侧的实现另有真 WebEngine 冒烟与无头浏览器用例（见本节末）。

### 6.1 Typora 的做法

**粘贴与拖入走同一条管线**：`Clipboard.read` 读的是 `clipboardData || dataTransfer`，后面统一交给
`insertURLs`。粘贴的取舍在 `frame.js` ≈878984 的处理函数里，顺序固定：

1. 光标在代码 / 定义行里（`.md-def-url, .md-def-name, .md-def-title, pre, code`）→ 当纯文本粘贴；
2. `markhtml`（Typora 自己复制出来的内容）→ 原样接回；
3. 剪贴板带 HTML → 解析 HTML 成 Markdown，**网页图片保持地址**；
4. 带文件 → `insertURLs(files)`；
5. 都没有 → `readImage()` 读位图：有图就当图片插入，没有才落回纯文本。

**文字排在最后**：剪贴板同时带着字和图（截图工具顺带塞的说明、图片地址）时，插的是图。

- `insertURL`（@1308481）：`IMG_REG=/\.(png|jpg|jpeg|jfif|svg|gif|bmp|webp|tiff)$/i` 命中 →
  `insertImageFromURL`，否则 `insertFileLink`（`[名称](相对路径)`）；多个条目各起一段。
- `insertImageFromURL`（@161020）：
  - 所在块必须能放行内内容（`canContainInline` @797333：段落、脚注定义、标题、表格单元）；
  - alt = `generateAlt`（文件名去扩展名）；
  - 光标不在块首时前面补一个空格（`0 < selection.startOffset`），图片不和前面的字粘在一起；
  - 选区起点处插入 `![alt](路径)`（有选区也是插在选区前面，不替换选中的文字），光标移到图片后；
  - 光标落在一张已有图片里 → 换那张图的地址。
- 归档目录（`getTargetImageStorageFolder` @166000）：文件 front matter 里的设置 > `defaultImageStorage`：
  `folder`（与文档同目录）/ `assets` / **`per-file-assert`（`<文件名>.assets`，默认）** / 自定义路径
  （可写 `${filename}`）/ `upload`（图床）。
- 什么时候搬文件（`shouldTriggerMove` @157761）：本地图片在开关打开时才拷进归档目录（textbundle 或
  `applyImageMoveForLocal`）；`data:` 内容不拷；**已经直接放在归档目录里的不重复拷**；网页图片只在
  开关打开时下载。目录不存在先确认再建（`prepImageMove` @158560）。
- 写进文档的路径（`resolveImagePath` @163299）：目标在文档目录之下 → 相对路径、正斜杠、可带 `./`。
- 剪贴板位图的文件名：`image-` + `dateToNumberString`（`YYYYMMDDHHmmssSSS`）+ `.png`；文档还没保存成
  文件时放到 `<userData>/typora-user-images`。
- 撞名（`uniqueFilePathOnNode` T @135400）：`原名-<毫秒时间戳>-<序号>.扩展名`。
- 源码模式不处理图片。

### 6.2 WorkNode 的对应实现

| Typora | WorkNode |
|---|---|
| 粘贴 / 拖入同一条管线 | `ui/markdown_assets/image_paste.js` 的 `wbHandleImageTransfer`：粘贴读 `clipboardData`、拖入读 `dataTransfer`，判定共用 `wbIsImageTransfer` |
| 取舍顺序：代码里→纯文本；HTML；文件；位图；文字最后 | 光标在代码里 → 不接管；HTML 只有图 → 取图；文件（位图在 Chromium 里也是一个 File）→ 插图；图文混排的 HTML → 不接管（见 6.3）；纯文字 → 不接管 |
| `IMG_REG` | `core/markdown/image_assets.py` 的 `IMAGE_SUFFIXES`（同一张表） |
| 非图片文件 → `insertFileLink` | `link_item`：`[文件名](相对路径)` |
| 多个条目各起一段 | 多张图之间空一段 |
| `canContainInline` | 正在编辑的正文块（段落、标题、列表、引用、表格里的正文）；代码块、命令不插图 |
| 块首不补空格、否则补一个 | `wbProseAtStart` 判块首，非块首先 `insertText(' ')` |
| 选区起点处插入，不替换选区 | `wbCaretTextOffset` 按选区起点算偏移 |
| alt = 文件名去扩展名 | `alt_text` |
| `per-file-assert`：`<文件名>.assets` | `image_folder(document, './${filename}.assets')`（`DEFAULT_FOLDER_RULE`） |
| 相对路径 + 正斜杠 | `document_link`：在文档目录之下用相对路径；空格、括号写成百分号编码（仓库里相对路径的既有写法） |
| 位图 `image-<年月日时分秒毫秒>.png` | `pasted_image_name` |
| 撞名 `原名-<毫秒>-<序号>` | `unique_path` |
| 已在归档目录里不重复拷 | `copy_into` |
| 网页图片保持地址 | `remote_item`（粘贴读 HTML 里的 `src`；拖入只有地址时由页面把地址交给宿主） |
| 源码模式不处理 | 源码编辑框里只有装 Markdown 的容器（tasklist / lesson / loop / inout / action）插图，写进去的是 `![alt](路径)` 文本；命令、普通代码块按纯文本粘贴 |

分工：页面只判断「这是一次图片粘贴」并记下插入点（`wbImagePasteTarget`），文件怎么存、路径怎么写都在宿主
（`ui/preview_image_paste.py` 的 `ImagePasteController` + `core/markdown/image_assets.py`），宿主落盘后回调
页面的 `wbInsertImages` 把图插回去。

### 6.3 与 Typora 不同的地方

- **图文混排的 HTML 不接管**：网页里连文字带图一起复制时，Typora 把整段 HTML 解析成 Markdown；WorkNode
  没有现成的 HTML → Markdown 管线，只把图挑出来会丢字，所以照旧按文本粘贴。
- **没有「本地图片拷进归档目录」的开关**：本地图片文件一律拷进 `<文档名>.assets`，文档自包含；归档目录
  规则暂时固定为默认值（函数带 `rule` 形参，设置界面没做）。
- **文档还没保存成文件**：Typora 有用户目录兜底；WorkNode 没有这个约定，提示「请先把文档保存成文件，再粘贴图片」。
- **「光标落在已有图片里 = 换图」没做**：WorkNode 的正文编辑面里图片是一个独立的 `<img>` 节点，光标进不到图片内部。
- **没有图床上传**。

### 6.4 实现里踩到的坑

- **插入点不能只靠文本偏移**：宿主落盘、别的块保存、整页重渲都会让偏移过期。粘贴记文本偏移（只数文本节点，
  与 `wbProseSelectOffset` 同一套数法）；拖入记屏幕坐标，等目标块打开时光标才落到鼠标位置。
- `Range.comparePoint` 返回 −1 / 0 / 1，不是位掩码。
- 宿主 `json.dumps` 出来的条目是数组字面量，页面内调用传的是字符串：`wbInsertImages` 两种都收。
- 同一时间只能编辑一个块：目标块没在编辑时 `wbOpenProse` 遇到别的块在编辑，会先让它保存、再由页面接着打开
  目标块——插入要等交接完再做（80 毫秒重试，上限约 3 秒），否则插不进去、而且事件已经被拦下，用户看不到任何反应。
- 窗口没激活（右键菜单还开着、诊断窗口不抢焦点）时 `execCommand` 不生效：直接改 DOM，再把草稿同步给宿主。
- `enable_inline_edit(image_paste=False)` 可以给没有提交出口的宿主关掉图片粘贴（开关保留；当初用它关掉的那个
  「按模板生成」页评审面已随页面在 2026-12-08 删除，目前没有调用方）。
- 诊断脚本里的假 PNG 头必须是合法 base64（长度是 4 的倍数）：`atob` 抛错时 `runJavaScript` 只回 `None`，
  页面控制台只有一行 `Script error.`。

验证：`tests/test_image_paste.py`（25 项）、`tests/prose_input_browser.cjs`（图片粘贴 / 拖入场景，含「别的段还在
编辑时拖到另一段上」）、真 WebEngine 冒烟 `.worknode/session-scripts/diag_image_paste_preview.py`。
