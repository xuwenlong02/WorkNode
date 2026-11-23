# 鸿蒙资料 MCP 的来源补充调查

2026-10-17。在原有、哈希相同的 CodeGenie infrastructure 档案证据上补充聚焦 CFR 反编译。REA 父档案证据仍为 `ev_74a26507e0846cdcd22abb761a50141a1ba7fa346366942acf1ce0653e63adbb`，未新开原生分析会话，未请求华为云服务，未读取用户账号数据。方法行为依据此目录中的 CFR 输出；其字节码/伪源码哈希见 [manifest.json](manifest.json)。旧报告不改写为“已运行验证”。

真实检索链路：

- `PreXiaoYiBigSearchTool.execute` / `XiaoYiBigSearchTool.execute` 接收 `question`，调用 `XiaoYiRagToolService.getBigSearchResponse`，把返回的检索正文和引用分别交给模型、前端。
- `XiaoYiRagToolService.buildRequest`（约第 130 行）构造 POST，请求正文是 `{"question": question}`，URL 来自 `XIAOYI_BIGSEARCH_URL`，添加 `TokenManager.getInstance().getAccessToken()` 为 `Authorization`，另带 `Chat-Id`。这是私有账号服务，静态协议字段不能证明匿名调用有效，也不是公开接入契约。
- `RagTool` 是另一条 RAG 模型客户端路径，不能把其中的占位构造字符串解释为可用账户凭据。

因此新 `harmony_docs` MCP 只实现公开、可验证的独立资料查询：本地 SDK 声明搜索/读取、OpenHarmony 官方目录标题搜索、官方文档分页读取。没有复制登录票据、私有服务调用、LLM 问答、设备操作或新的 AI 工作流。

[live-validation.json](live-validation.json) 是真实 stdio 握手、安装 SDK 查询、在线目录和文档读取的结果摘要。该次检测发现 2 个 ETS 来源（26.0.0.105，API 26）；`createHttp` 精确声明定位到 `api/@ohos.net.http.d.ts:66`。官方目录取得 4,199 个链接；HTTP API Markdown 共 2,521 行，读取前 20 行并记录 SHA256。在线目录是标题/路径匹配，不是 4,199 篇正文都已抓取。华为开发者 HTTP API 页面返回动态外壳，MCP 明确拒绝声称已取得正文。

公开来源：

- [OpenHarmony API 总目录](https://raw.githubusercontent.com/openharmony/docs/master/zh-cn/application-dev/reference/Readme-CN.md)
- [OpenHarmony HTTP API](https://raw.githubusercontent.com/openharmony/docs/master/zh-cn/application-dev/reference/apis-network-kit/js-apis-http.md)
- [华为 HTTP API 页面](https://developer.huawei.com/consumer/cn/doc/harmonyos-references/js-apis-http)

线上 master 文档随上游变化，不能作为本地 HarmonyOS SDK/专有 Kit 的同版保证。所有现场读取只读、无认证，保留 TLS 校验；失败按真实错误返回。
