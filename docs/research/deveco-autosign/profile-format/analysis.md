# OpenHarmony 自动签名与 Profile 格式

主调查 REA 归档证据：OpenHarmony 插件 `ev_60d6adb85d13fddeada4d03aa547f8871d94730b4f797b5171db276b12109d73`；SDK 签名工具 `ev_b7867696971ddd087fda260e364822e94117cdc9c45b60a4f5a17e871c63d759`。归档清单确认工件身份，下面的方法级行为由 CFR 读取对应 class 得到，不把归档清单称为 Java 调用图。

本分工只读取 DevEco Studio 安装目录中的公开插件、SDK 工具、JSON 模板和证书。没有读取用户账号、用户密钥库或自动签名缓存，没有生成签名材料、连接设备或请求签名服务。以下结论来自静态反编译，未观察实际签名执行。HarmonyOS 账号自动签名服务由主报告分析；不能把本文的 OpenHarmony 本地签发机制套用到该服务。

## 直接结论

OpenHarmony 插件确实在本地生成 Profile，而不仅是 SDK 提供一个可调用的接口：IDE 创建应用密钥与应用证书，修改 SDK 的公开 JSON 模板，然后启动 `hap-sign-tool.jar sign-profile -mode localSign`，把 JSON 封装为带签名的 DER CMS/PKCS#7 `SignedData` 文件（`.p7b`）。JSON 以明文内容嵌在 CMS 中；这是签名封装，不是加密。

这里存在两个不同身份：项目新建的 `debugKey` 用于应用签名，它的应用证书写入 Profile 的 `bundle-info`；SDK 中另一个 Profile 签名身份对整个 JSON 签发。公开的 OpenHarmony 调试/集成身份不是 HarmonyOS 商业生产 Profile 的签发私钥。

## 证据身份与工具

- `hap-sign-tool.jar`：`D:/ProgramData/DevEco Studio/sdk/default/openharmony/toolchains/lib/hap-sign-tool.jar`，SHA256 `a434b6747e6c5d0b14e73837a46b39f4816ab25b42d1833d6f767bf867cf616d`，12,660,750 字节。包内 Maven 版本 `4.0`，构建元数据日期为 2026-05-24。
- 两个 IDE 插件：`D:/ProgramData/DevEco Studio/plugins/openharmony/lib/project-mgmt-26.0.0.851.jar` 与 `ohos-certificate-mgmt-26.0.0.851.jar`。完整 SHA256、大小、选取类和资源列表见 [ide-artifact-identity.json](ide-artifact-identity.json)。
- CFR `0.152`，SHA256 `f686e8f3ded377d7bc87d216a90e9e9512df4156e75b06c655a16648ae8765b2`，由 IDE 自带 Java 运行。反编译运行参数及返回码保留在 `*-cfr-run.json` 和 `cfr-run.json`。SDK 共保留 155 个应用类的 Java 反编译，IDE 的签名包保留 29 个 Java 文件。代码是反编译输出，不是厂商原始源码。
- 公开证书只保留 [摘要](public-certificate-summary.json) 与 `*-certificate-summary.txt`；未复制 SDK 的 `.p12`，未导出私钥。

## IDE 本地生成链

下列 `IDE/` 简写指 `ide-decompiled/project-mgmt-26.0.0.851/com/huawei/deveco/projectmgmt/ohos/signature/`；`SDK/` 指 `decompiled/com/ohos/hapsigntool/`。

| 环节 | 已确认行为 | 精确定位 |
| --- | --- | --- |
| 常规配置入口 | `getLoadSignConfigData` 取页面 bundleName/configName，调用 `generateSigningConfigs`，返回应用密钥、应用证书和 Profile 路径 | `IDE/service/SignConfigService.java:150`、`:162` |
| Debug 入口 | `generateDebugSigningConfigs` 创建配置名，再生成材料，并更新 `build-profile.json5` 的 signingConfigs 和产品关联 | `IDE/service/SignConfigService.java:440`、`:448`、`:460` |
| 选择 SDK | 模板目录由当前项目编译 SDK 的 toolchains 路径加 `/lib/` 得到 | `IDE/utils/AutoSignPathUtil.java:391` |
| 应用材料 | keytool 生成 EC `debugKey`、PKCS12；创建 CSR；SDK OpenHarmony Application CA 签发应用证书 | `IDE/utils/SignConfigFuncUtil.java:138`、`:156`、`:174`、`:461` |
| 写 JSON | 读入模板，替换 `bundle-info.bundle-name`、应用证书，并调用 Debug 的设备列表处理，然后直接写回模板路径 | `IDE/utils/SignConfigFuncUtil.java:317` |
| 常规 Profile | API 8 及以后修改 `UnsgnedReleasedProfileTemplate.json`，调用 `generateNewProfileFile`；API 7 及以前走旧 `provisionsigtool.jar` | `IDE/utils/SignConfigFuncUtil.java:188`、`:200`、`:226` |
| Debug Profile | 修改 `UnsgnedDebugProfileTemplate.json`，调用独立的 Debug Profile 签名命令 | `IDE/utils/DebugSignConfigFuncUtil.java:198` |
| 签名命令 | 资源中明确指定 `sign-profile -mode localSign`、模板、Profile 证书链、SDK `OpenHarmony.p12`、算法 `SHA256withECDSA`；方法追加对应 alias 和输出文件 | `resources/OhosSignatureMgmtBundle.properties:1`、`:3`；`IDE/utils/SignConfigFuncUtil.java:212`；`IDE/utils/DebugSignConfigFuncUtil.java:204` |

实际命令形态（省略 SDK 测试身份的口令参数，不是可直接执行的完整命令）：

```text
<IDE Java> -jar hap-sign-tool.jar sign-profile -mode localSign
  -inFile <公开 Debug 或 Release JSON 模板>
  -profileCertFile <OpenHarmonyProfileDebug.pem 或 OpenHarmonyProfileRelease.pem>
  -keystoreFile OpenHarmony.p12
  -keyAlias <对应 Profile 身份>
  -signAlg SHA256withECDSA
  -outFile <项目 Profile.p7b>
```

Debug alias 为 `openharmony application profile debug`，Release alias 为 `OpenHarmony Application Profile Release`。SDK 的公开证书主体确认这两套叶证书分别是 `OpenHarmony Application Profile Debug` 与 `OpenHarmony Application Profile Release`，共同上接 OpenHarmony Application CA、OpenHarmony Application Root CA。证书摘要不是设备系统的信任列表。

输出目录由代码拼接为 `<user.home>/.ohos/config/openharmony/`；Debug 文件名包含 `auto_ohos_`、配置名、项目名和 bundleName，常规文件名包含配置名、项目名和项目路径的 URL-safe Base64 SHA256。这里只分析路径计算代码，没有打开这些用户目录。定位：`IDE/utils/AutoSignPathUtil.java:86`、`:90`、`:115`，`IDE/utils/DebugSignPathUtil.java:29`、`:41`。

## 字段从哪里来

| JSON 字段 | Debug | 常规 Release，API 8 及以后 |
| --- | --- | --- |
| `bundle-info.bundle-name` | 页面/项目 bundleName 替换模板值 | 同左 |
| 应用证书 | `development-certificate` 写入新签发应用证书 | `distribution-certificate` 写入新签发应用证书 |
| `debug-info.device-ids` | 从 HDC 获取并合并进模板，去重；旧列表已有至少 100 项时先清空旧列表 | Release 直接跳过 Debug 修改；模板中无 debug-info |
| `device-id-type` | 模板为 `udid`；所读修改方法不改类型 | 无此字段 |
| `uuid` | 保留模板中的 UUID；这条链没有随机 UUID 生成或替换 | 同左 |
| `validity.not-before/not-after` | 保留模板值；这条链没有刷新 JSON 有效期 | 同左 |
| `acls.allowed-acls` | 所读写模板方法未填充，沿用模板 | 同左 |
| `permissions.restricted-permissions` | 所读写模板方法未填充，沿用模板 | 同左 |
| developer-id、APL、app-feature、issuer 等 | 沿用模板 | 同左；Release 模板另含 `app-distribution-type=os_integration` |

设备流程在 `IDE/utils/DebugSignConfigFuncUtil.java:231`、`:263`、`:284`，命令资源在 `resources/OhosSignatureMgmtBundle.properties:10`、`:11`：先 `hdc list targets`，逐个设备执行 `hdc -t <device> shell bm get -u`，从 `udid of current device is :` 后读取 UDID；没有可用设备时抛出对应签名异常。`>=100` 只是旧列表清理条件，不能据此声称代码对本次最终列表强制截断为 100 项。

API 7 旧分支额外传 `--validity 365`、`--developer-id ohosdeveloper`、bundleName 和应用证书，并把 reqPermissions 转为重复的 `--permission` 参数。它调用另一个未在本分工反编译的 `provisionsigtool.jar`，不能把该 CLI 的有效期行为当成 API 8+ `hap-sign-tool` 的行为。定位：`IDE/utils/SignConfigFuncUtil.java:226`。

当前 SDK 自带模板的有效期本身已过：Debug 到 2024-01-13 UTC，Release 到 2023-07-16 UTC。完整字段、原值和 UTC 转换见 [template-summary.json](template-summary.json) 与 `resources/Unsgned*ProfileTemplate.json`。这证明模板现状及所读方法未刷新日期，不能据此宣称现在用它生成的文件一定可安装；也不能把应用证书有效期（keytool 参数）混同于 JSON Profile 的有效期。

## SDK 如何把 JSON 变成 p7b

1. `SDK/api/SignToolServiceImpl.java:160` 的 `signProfile` 调用 `getProvisionContent`，再调用 `ProfileSignTool.generateP7b`，最后把返回字节写到 outFile。
2. `getProvisionContent` 在 `SDK/api/SignToolServiceImpl.java:292` 以 UTF-8 解析 JSON，通过 `JsonParser.toString()` 输出紧凑 JSON，再调用 `Provision.enforceValid`。这不是排序所有字段的规范化协议；不要假设重排 JSON 后签名仍相同。
3. `SDK/profile/ProfileSignTool.java:73` 的 `signProfile` 由算法取得摘要算法，计算内容摘要，生成 PKCS#9 signed attributes（signingTime、contentType=data、messageDigest），签的是这些属性集合的 DER 编码。
4. 签名值、摘要算法、签名算法、签名者 issuer+serial 放入 SignerInfo；原 JSON 字节以 `data` 的 OCTET STRING 内嵌；证书链和可选 CRL 一并封装；最外层为 `signedData`，最后 DER 编码。定位 `SDK/profile/ProfileSignTool.java:73`、`:112`。
5. Local signer 从指定 alias 载入已有私钥，不自动创建 Profile 签名密钥；链来自 `profileCertFile`（可回退 `appCertFile`），要求 2 至 3 张证书。定位：`SDK/signer/SignerFactory.java:36`、`SDK/signer/LocalSigner.java:35`、`SDK/adapter/LocalizationAdapter.java:113`。
6. `generateP7b` 还用 VerifyHelper 自校验生成的 p7b，通过才返回。定位：`SDK/profile/ProfileSignTool.java:58`。

JSON 模型的精确字段在 `SDK/profile/model/Provision.java`、`BundleInfo.java`、`Validity.java`、`DebugInfo.java`、`Acls.java`、`Permissions.java`。此版本的 `Provision.enforceValid` 主要确认 type 是 debug/release、bundle-info 存在，以及对应应用证书字段不为 null；不能把它等同完整的安装授权政策检查。

## 验证的含义与未知边界

`SDK/profile/VerifyHelper.java:89` 先验证 CMS 签名，再对所带证书链进行 PKIX 校验，最后读取内部 UTF-8 JSON。`SDK/utils/CertChainUtils.java:61` 将调用者给的 root 放入临时 TrustStore，关闭吊销检查，并按签名时间校验；在这个调用链中 root 来自 p7b 自带链的最后一张证书。因此这个工具的验证通过表达的是签名/链的一致性，不能单独证明厂商设备信任此签发根、商店接受该 Profile，或者 JSON 中授权字段满足设备策略。

`SDK/hap/verify/VerifyAndParseProvision.java:73` 还提供验 CMS 后取出原 JSON 的路径；解析 Profile 不需要解密密钥。`VerifyUtils.parseProfile` 是内容解析函数，不能因为成功解析就视为验证通过。

已确认：本地 IDE 确实修改模板和启动签发；Debug 设备字段来源；应用密钥与 Profile 签名身份的区分；CMS/DER 的构造；两个模板的现状。推断：OpenHarmony 本地签名无需账号服务可在具备匹配工具和测试签名身份的环境中完成字节生成。未验证：实际设备安装/信任、商业 HarmonyOS Profile 签发服务内部、SDK 旧工具实现、现场模板是否曾被 IDE 改写、UI 所在完整条件及真实运行结果。
