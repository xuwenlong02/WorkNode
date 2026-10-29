# hljs 语言分包目录（按需注入）

预览内联的 `highlight.min.js` 只带常见语言。页面遇到未注册语言（代码围栏
info string 的 `language-<名字>`）时，会经 QWebChannel 请求宿主从本目录读取
`<名字>.js` 注入——**离线约束不破：只读本目录文件，绝不联网**。

## 放置约定

- 文件名 = 语言名小写 + `.js`（如 `ets.js`、`dockerfile.js`）；名字只允许
  小写字母/数字/`-`/`_`（防路径逃逸，非法名字直接回退自动检测）。
- 文件内容与官方 highlight.js 语言包同格式，须自调
  `hljs.registerLanguage('<名字>', function() { ... })`。
- 下载渠道：https://cdnjs.cloudflare.com/highlight.js/ 的
  `languages/<name>.min.js`（UAMD 格式，内含 registerLanguage 调用，可直接用）。
- 即时生效：放进本目录后，下一个带该语言的代码块就会被正常高亮；
  无需重启应用（不走进程缓存）。
- 页面对同一语言只请求一次；宿主没有对应文件时，该语言代码块回退
  hljs 自动检测高亮（与旧版行为一致）。

## 验证

`scripts/scripts_verify_preview_perf.py` 第 4 节覆盖：名字白名单 / 路径逃逸
拒绝 / 命中注入 / 未命中回退。
