基于对 `SKILL.md` 文件的分析，以下是结构化的分析结果：

---

## 技能概述

| 属性 | 内容 |
|------|------|
| **名称** | `harmonyos-sdk-api-lookup` |
| **用途** | 搜索 HarmonyOS API 参考 Markdown 文档，查找模块、API 签名、类型、权限、系统能力、示例和功能级实现指导 |
| **触发场景** | 查找 HarmonyOS/OpenHarmony/HMS API、ArkTS API、Kit 文档、@ohos/@hms 模块、系统能力、权限，或将代码适配到 HarmonyOS 时 |
| **数据规模** | 4000+ 个 `.md` 文件 |
| **主路径** | 本 skill 目录下的 `api-references/` |

---

## 两种查询模式

### 1. API 查询
- **目的**：查找具体 API 的签名、类型、权限、系统能力、版本等信息
- **方式**：精确定位到具体 API 文档

### 2. 功能查询
- **目的**：根据功能需求，定位相关 Kit 和模块，组合完整实现方案并给出代码示例
- **方式**：跨文档分析 API 关系，组合多个模块实现功能

---

## 核心搜索流程（文件名优先）

> **原则**：始终先搜索文件名，再读取候选 Markdown；只在候选过多或文件名无法定位时做全文搜索。

### 第一步：拆分查询关键词

从用户问题中提取 **2-5 类关键词**：

| 关键词类型 | 示例 |
|-----------|------|
| Kit 名称 | `Camera Kit`, `Audio Kit`, `Connectivity Kit`, `Ability Kit` |
| 模块名 | `@ohos.multimedia.camera`, `@ohos.net.http`, `@hms.scan` |
| API / 类型名 | `CameraManager`, `createCameraInput`, `HttpRequest`, `PhotoOutput` |
| 中文功能词 | `相机`, `拍照`, `网络`, `定位`, `剪贴板`, `权限` |
| API 类型 | `ArkTS API`, `C API`, `Interface`, `Functions`, `Enums`, `错误码` |

### 第二步：按文件名缩小候选集

文件名已包含 Kit 名称，无需单独 Kit 索引。命中多个文件时，按以下优先级读取：

1. 具体 `Interface (Xxx).md` / `Class (Xxx).md` / `Functions.md`
2. 具体模块页面：`@ohos.xxx (...).md`
3. `Enums.md` / `Types.md` / `Interfaces (其他).md`
4. 错误码、指南、概览页面

### 第三步：检查大小并读取目标 Markdown

**读取规则**：

| 文件大小 | 处理方式 |
|---------|---------|
| **小文件** (< 3000 行) | 可整文件读取 |
| **大文件** (≥ 3000 行) | 禁止整文件读取；先搜索 API 名、类型名、标题或关键词，定位后多次少量读取邻近上下文 |

---

## 文件名特性

文件名自带领域、Kit 名称、API 类型、模块名和页面主题，例如：

- `媒体-Camera Kit（相机服务）-ArkTS API-@ohos.multimedia.camera (相机管理)-Interface (CameraManager).md`
- `媒体-Audio Kit（音频服务）-ArkTS API-@ohos.multimedia.audio (音频管理)-Functions.md`
- `系统-网络-Connectivity Kit（短距通信服务）-ArkTS API-@ohos.wifiManager (WLAN).md`

---

## 常用领域定位提示

| 功能领域 | 优先文件名关键词 |
|---------|----------------|
| 网络/HTTP/WebSocket | `网络`, `Connectivity Kit`, `Network Kit`, `@ohos.net`, `http`, `webSocket` |
| 文件/存储 | `文件`, `Core File Kit`, `ArkData`, `file`, `fs`, `picker` |
| 相机/拍照 | `Camera Kit`, `相机`, `@ohos.multimedia.camera` |
| 音频/音效 | `Audio Kit`, `音频`, `@ohos.multimedia.audio` |
| 视频/播放/录制 | `Media Kit`, `媒体`, `AVPlayer`, `AVRecorder` |
| 图片处理 | `Image Kit`, `图片`, `image` |
| 蓝牙/WiFi/NFC | `Connectivity Kit`, `蓝牙`, `WLAN`, `NFC`, `wifi`, `bluetooth` |
| 定位/GPS | `Location Kit`, `位置`, `定位`, `geoLocationManager` |
| 传感器 | `Sensor Service Kit`, `传感器`, `sensor` |
| 通知 | `Notification Kit`, `通知`, `notification` |
| 加密/安全 | `Crypto Architecture Kit`, `Universal Keystore Kit`, `加密`, `密钥` |
| 设备信息/电池/振动 | `Basic Services Kit`, `deviceInfo`, `batteryInfo`, `vibrator` |
| 剪贴板 | `Basic Services Kit`, `pasteboard`, `剪贴板` |
| UI 组件 | `ArkUI`, `组件`, 组件名 |
| Web/WebView | `ArkWeb`, `Web`, `webview`, `@ohos.web` |
| 后台任务 | `Background Tasks Kit`, `后台任务`, `backgroundTaskManager` |
| 应用生命周期 | `Ability Kit`, `Ability`, `Want`, `UIAbility` |
| 扫码/二维码 | `Scan Kit`, `扫码`, `二维码`, `@hms.scan` |
| 地图 | `Map Kit`, `地图`, `@hms.map` |
| 推送 | `Push Kit`, `推送`, `@hms.push` |
| 支付/内购 | `IAP Kit`, `Payment Kit`, `支付`, `内购` |
| 语音识别/合成 | `Speech Kit`, `Core Speech Kit`, `语音` |
| OCR/图像识别 | `Vision Kit`, `Core Vision Kit`, `OCR`, `图像识别` |

---

## 功能查询的分析技巧

| 分析模式 | 说明 |
|---------|------|
| **返回值 → 参数链** | 方法 A 返回 `TypeX`，方法 B 接收 `TypeX` 作为参数，则 A 的输出可能是 B 的输入 |
| **配置对象模式** | 功能通常有 `XxxConfig` / `XxxOptions` 接口，先构造配置再调用 |
| **生命周期模式** | 有 `create/open` + `start/execute` + `stop/close/release` 时，需完整管理资源 |
| **回调/监听模式** | 有 `on(event, callback)` / `off(event)` 时，注册后需在适当时机取消 |
| **错误码页面** | 同一 Kit 下通常有独立错误码 Markdown，功能方案中需引用常见错误码 |

---

## 输出规范

- **关键类型定义**：列出代码中用到的 interface / enum 定义摘要
- **注意事项**：版本要求、平台限制、权限申请、常见错误码等

---

## 重要约束与注意事项

| 约束 | 说明 |
|------|------|
| **绝不猜测 API 签名** | 只返回 `api-references/` Markdown 中实际存在的定义 |
| **代码示例严格一致** | 所有 API 调用必须与文档签名严格一致 |
| **优先 Promise 形式** | 同一功能有 Promise 和 callback 两种形式时，优先返回 Promise 形式 |
| **废弃 API 需注明替代方案** | 标记为废弃的 API 需注明替代方案 |

---

## 使用示例（推断）

当用户询问 HarmonyOS 相关 API 时，该 skill 会：

1. 从用户问题中提取关键词（Kit 名、模块名、API 名、中文功能词、API 类型）
2. 在 `api-references/` 目录中按文件名搜索匹配的文件
3. 根据文件大小决定读取策略（小文件整读 / 大文件分段搜索）
4. 返回精确的 API 签名、类型定义、权限要求、系统能力、版本信息
5. 对于功能查询，分析 API 关系，组合多个模块给出完整实现方案和代码示例