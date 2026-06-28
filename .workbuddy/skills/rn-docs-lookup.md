## 结构化分析结果：`rn-docs-lookup` Skill

### 1. 基本信息

| 属性 | 内容 |
|------|------|
| **名称** | `rn-docs-lookup` |
| **描述** | React Native OHOS 本地文档检索。在 `docs/` 目录中按主题、API、关键词查找鸿蒙版 React Native 开发文档，涵盖 TurboModule、Fabric 组件、Autolinking、Codegen、两端通讯、性能调优、FAQ 等。 |
| **用途场景** | 查阅 RN OHOS 开发指南、适配方案、ETS 实现模式或排查问题时使用 |

---

### 2. 核心功能

| 功能 | 说明 |
|------|------|
| **文档索引检索** | 提供完整的文档分类索引表，按主题快速定位文档路径 |
| **示例工程参考** | 索引 `docs/Samples/` 下的 11 个示例工程，标注关键参考文件 |
| **三方库适配参考** | 详细解析 `AutolinkingSample` 的目录结构和关键文件用途 |
| **搜索策略指导** | 提供 7 种常见场景的搜索路径建议 |
| **关键词全文检索** | 支持在 `docs/` 目录下进行中英文关键词全文搜索 |

---

### 3. 文档分类体系

#### 3.1 核心开发文档（`docs/zh-cn/`）
- 框架介绍、架构介绍、环境搭建、功能开发入口、版本说明

#### 3.2 三方库与模块开发（8 个专题）
| 专题 | 文档路径 |
|------|----------|
| TurboModule | `zh-cn/TurboModule.md` |
| Fabric 自定义组件 | `zh-cn/自定义组件.md` |
| JS ↔ Native 通讯 | `zh-cn/两端通讯.md` |
| Autolinking | `zh-cn/Autolinking.md` |
| Codegen | `zh-cn/Codegen.md` |
| RN Native 接入 | `zh-cn/RN-Native接入.md` |
| RN JS 打包 | `zh-cn/RN-JS打包.md` |
| C-API 组件混合 | `zh-cn/C-API组件混合方案的使用.md` |
| ArkTS ↔ C++ 通信 | `zh-cn/ArkTS与CPP之间通信.md` |
| API 接口说明 | `zh-cn/API接口说明.md` |

#### 3.3 应用鸿蒙化实践（5 个专题）
- RN 应用鸿蒙化完整指南、常见开发场景、场景化最佳实践、多屏适配、hvigorfile 配置

#### 3.4 性能与调试（4 个专题）
- 性能调优总览、页面转场与滑动优化、调试调测、渲染三阶段

#### 3.5 FAQ（6 个文档）
- 汇总、使用类、运行类、编译类、规格类、定位定界指导

#### 3.6 版本发布说明
- `docs/zh-cn/release-notes/` 目录，包含 v5.0.0.715 到 v6.1.0.360 共 17+ 个版本

---

### 4. 示例工程索引（11 个）

| 示例工程 | 核心内容 | 关键路径 |
|----------|----------|----------|
| **AutolinkingSample** | Autolinking + 三方库适配完整示例 | `third-party-library-sample/harmony/library/` |
| **FabricComponentSample** | Fabric ArkTS 自定义组件 | `fabric-component-sample-package/` |
| **Sample** | 主示例工程（组件/API 测试） | `SampleProject/` |
| **using_turboModule** | TurboModule 使用 | `Samples/FrameNodeSample/using_turboModule/` |
| **using_RNSurface** | RNSurface 使用 | `Samples/using_RNSurface/` |
| **Sandbox** | 沙箱加载 bundle | 含 `沙箱加载bundle.md` |
| **MutilBundleSample** | 多 Bundle 加载 | `FlightRN/`、`HotelRN/` |
| **demo_without_rnAbility** | 不使用 rnAbility 集成 | `NativeProject/`、`RNProject/` |
| **NativeReactNavSwitch** | 原生/RN 页面导航切换 | `react-native-harmony-navigation-package/` |
| **RegisterFont** | 注册自定义字体 | `RegisterFontNativeProject/` |
| **Capture_bundle** | Bundle 捕获 | `NativeProject/` |
| **RootTagSample** | RootTag 使用 | `NativeProject/` |

---

### 5. 三方库适配参考实现详解（AutolinkingSample）

| 文件路径 | 用途说明 |
|----------|----------|
| `package.json` | `harmony.autolinking` + `harmony.codegenConfig` 配置 |
| `src/specs/arkts-components/SelectBox.ts` | Fabric ArkTS 组件 Spec 声明 |
| `src/specs/cpp-components/QDGestureFloatNativeComponent.ts` | Fabric C++ 组件 Spec 声明 |
| `harmony/library/src/main/ets/SelectBox.ets` | ArkTS Fabric 组件实现（Descriptor、EventEmitter、CommandReceiver） |
| `harmony/library/src/main/ets/SampleTurboModule.ets` | ArkTS TurboModule 实现（继承 `EtsUITurboModule`） |
| `harmony/library/src/main/ets/SampleAnyThreadTurboModule.ets` | 非 UI 线程 TurboModule |
| `harmony/library/src/main/ets/ThirdPartyLibrarySamplePackage.ets` | `RNOHPackage` 注册入口 |
| `harmony/library/src/main/cpp/` | C++ 组件实现 |
| `harmony/library/oh-package.json5` | 鸿蒙包配置 |
| `harmony/library/build-profile.json5` | 构建配置 |

---

### 6. 搜索策略（7 种场景）

| 场景 | 推荐搜索路径 |
|------|-------------|
| 1. 精确主题 | 查索引表 → 直接读取对应文件 |
| 2. TurboModule 开发 | `zh-cn/TurboModule.md` → `Samples/AutolinkingSample/` |
| 3. Fabric 组件开发 | `zh-cn/自定义组件.md` → `Samples/FabricComponentSample/` |
| 4. Autolinking 配置 | `zh-cn/Autolinking.md` |
| 5. 鸿蒙化整体流程 | `zh-cn/应用开发实践/RN应用鸿蒙化开发指南.md` |
| 6. 关键词搜索 | `docs/` 下全文检索（支持中英文） |
| 7. 编译错误排查 | `zh-cn/faqs/编译类FAQ.md` |

---

### 7. 使用方式

**无参数调用** — 本 Skill 为**文档检索型 Skill**，使用时由 AI 根据用户查询内容：
1. 识别查询主题（TurboModule / Fabric / Autolinking / FAQ 等）
2. 按上述索引表定位相关文档路径
3. 直接读取对应 `.md` 文件内容
4. 结合示例工程代码给出完整回答

---

### 8. 注意事项

| 限制/说明 | 详情 |
|-----------|------|
| 模块支持 | **仅支持 TurboModule，不支持 NativeModule** |
| 版本基准 | 基于 React Native **0.72.5** |
| 媒体文件 | `media/` 和 `figures/` 存放图片，无需主动搜索 |
| 工程结构 | `harmony/` = 鸿蒙原生工程，`ReactProject/` / `SampleProject/` = JS 工程 |

---

### 9. 适用场景总结

```
用户查询类型                          →  Skill 应返回内容
─────────────────────────────────────────────────────────────
"如何实现 TurboModule"                →  读取 TurboModule.md + AutolinkingSample 代码
"Fabric 组件怎么写"                     →  读取 自定义组件.md + FabricComponentSample
"Autolinking 配置报错"                 →  读取 Autolinking.md + 编译类FAQ
"JS 和 Native 怎么通信"               →  读取 两端通讯.md
"应用鸿蒙化流程"                        →  读取 RN应用鸿蒙化开发指南.md
"性能优化怎么做"                        →  读取 性能调优.md + 页面转场优化.md
"编译报错 xxx"                          →  检索 FAQ 相关文档
"某个 API 的用法"                      →  读取 API接口说明.md
"版本 changelog"                       →  检索 release-notes/ 对应版本
```