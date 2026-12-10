# DevEco Studio 自动签名：Profile 如何生成

分析日期：2026-10-16。目标是本机 `D:/ProgramData/DevEco Studio`，版本 **26.0.0.851**，构建号 `261.23567.138.36.2600851`。

**结论：HarmonyOS 的账号自动签名走云端申请、下载 Profile；OpenHarmony 另有修改 SDK 模板、在本地签发 Profile 的路径。应用签名私钥与 Profile 签发私钥是两个不同身份。**

本次用 REA 确认四个 JAR 的身份、归档成员与哈希，保留完整 Evidence；Java 方法由 CFR 0.152 辅助反编译，并用 JDK javap 交叉核对 HarmonyOS 的请求构造和下载字节码。REA 归档清单本身不证明 Java 方法行为。全部为静态分析，没有登录账号、连接设备、触发签名请求或读取用户签名缓存。反编译代码不是厂商原始源码。

## 1. 两条生成路径

| 路径 | 客户端做什么 | Profile 从哪里来 |
| --- | --- | --- |
| HarmonyOS，未关联注册应用 | 本地生成应用密钥和 CSR，申请应用证书，登记设备，提交包名及 ACL | `ide/test/provision/add` 返回下载对象，IDE 下载 `.p7b` |
| HarmonyOS，关联注册应用/启用开放能力 | 额外取得 AGC appId/projectId，检查应用、ACL 和开放能力 | `provision/add` 返回下载对象，IDE 下载 `.p7b` |
| OpenHarmony | 生成应用材料，修改 SDK JSON 模板，启动 `hap-sign-tool.jar sign-profile -mode localSign` | SDK Profile 签发身份在本地签署 JSON，输出 `.p7b` |

```mermaid
flowchart TD
    A[自动签名] --> B{签名路径}
    B -->|HarmonyOS| C[本地应用密钥与 CSR]
    C --> D[申请证书及登记设备]
    D --> E[证书 ID + 设备 ID + 包名 + ACL]
    E --> F[华为服务返回 Profile 下载对象]
    F --> G[下载 p7b 并写入签名配置]
    B -->|OpenHarmony| H[修改 SDK Profile JSON 模板]
    H --> I[SDK Profile 身份对 JSON 签名]
    I --> J[本地输出 DER CMS p7b]
```

官方[自动签名文档](https://developer.huawei.com/consumer/cn/doc/doccenter-deveco-studio/ide-signing-auto)也区分关联注册应用、未关联注册应用和 OpenHarmony。下文的方法、字段和边界以本机这个版本的工件为准。

## 2. HarmonyOS：从界面到云端 Profile

下表中的 HOS 文件均位于 `decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/`。

| 环节 | 文件、方法与行号 | 静态观察 |
| --- | --- | --- |
| 界面入口 | `jcefsign/service/HosAutoSigningService.java:144`，`getHosLoadSignConfigData` | 读取 AutoSignParam，校验配置名，调用 `SERVICE.autoDebugSign` |
| 总流程 | `sign/service/AutoSigningHandleService.java:100`、`:154` | 选择团队，处理注册应用、设备、权限及已有材料，然后生成证书与 Profile |
| 应用材料 | `sign/service/AutoSigningHandleService.java:279` | 本地生成 `.p12`、`.csr`，上传 CSR，获取并下载 `.cer` |
| Profile 申请与下载 | `sign/service/AutoSigningHandleService.java:384` | 选择申请端点，调用 addProvision，重新申请下载 URL，保存 `.p7b` |
| 请求字段 | `sign/service/AutoSigningConfigsService.java:668`、`:707`、`:713` | 构造证书、设备、包名、ACL，以及注册应用扩展字段 |
| 返回材料 | `jcefsign/service/HosAutoSigningService.java:193` | 将 storeFile、profile、certpath、keyAlias 等作为 material 返回 |

关键文件：[HosAutoSigningService](decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/jcefsign/service/HosAutoSigningService.java)、[AutoSigningHandleService](decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/service/AutoSigningHandleService.java)、[AutoSigningConfigsService](decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/service/AutoSigningConfigsService.java)。

### 2.1 应用密钥与 CSR

`SigningConfigsUtil.getAutoGenerateKeyCommand` 与 `AutoGenerateKeyCSRUtil.generateKeyOrCSR` 组装 keytool 命令：

- 应用密钥算法为 `EC`，曲线 `secp256r1`，签名算法 `SHA256withECDSA`。
- 应用 alias 为 `debugKey`，密钥库格式为 PKCS12。
- `-genkeypair` 创建本地应用密钥，`-certreq` 输出 CSR。
- 上传证书申请的字段是 `csr`、`certName`、`certType="1"`；关联应用路径另加 `reqSource="IDE"`。
- 证书名由 `auto_debug_<teamId>.cer` 规则计算。下载后将证书记录 ID 放入后续 `certList`。

25 年是这里 keytool 创建本地证书的参数（代码将 25 乘以 365 天），**不能据此认定云端 Profile 有效期也是 25 年**。

证据：[SigningConfigsUtil.java:70](decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/utils/SigningConfigsUtil.java)、[AutoGenerateKeyCSRUtil.java:43](decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/utils/AutoGenerateKeyCSRUtil.java)、`AutoSigningConfigsService.addCertificate:210`。

### 2.2 设备如何进入 Profile

IDE 使用 HDC 获取设备 UDID，核心命令形态是 `hdc -t <device> shell bm get -u`；较新 API 分支另加 `-c`。它将设备登记到团队设备列表，再查询列表，把返回的 **设备记录 ID** 放入 `deviceList`。

因此，下文申请请求里的 `deviceList` 是服务端记录 ID，不是直接把 UDID 字符串塞进申请体。`registerDevice` 会从登记后的团队设备列表收集 ID；它也不只依赖本次连接的一台设备。定位：`AutoSigningHandleService.registerDevice:440`、`AutoSigningConfigsService.getDeviceUdid:872`。

### 2.3 Profile 的申请端点与参数

域名由 `CommonUtil.getCloudRequestUrl` 使用 `GrsAddress.SPACE_CLOUD` 动态取得，并要求 HTTPS；不能将某一个地区的域名当成唯一地址。下面列出的都是安装包内明确存在的路径，**没有实际调用**。

| 用途 | 路径 |
| --- | --- |
| 申请应用证书 | `/api/cps/harmony-cert-manage/v1/cert/add` |
| 未关联应用的 Profile | `/api/cps/provision-manage/v1/ide/test/provision/add` |
| 关联应用的 Profile | `/api/cps/provision-manage/v1/provision/add` |
| 将文件对象换成下载 URL | `/api/amis/app-manage/v1/objects/url/reapply` |
| 清理 Profile 记录 | `/api/cps/provision-manage/v1/provision/delete` |

原始路径资源：[SignatureMgmt.properties](resources/hos/messages/SignatureMgmt.properties)。

请求头由 `buildHeaderMap:597` 构造，字段名是 `uid`、`teamId`、`oauth2Token`；这里只记录字段名，不采集任何实际值。

常规未关联应用的申请体形态如下，占位符不是实际请求数据：

```json
{
  "certList": ["<AGC 应用证书记录 ID>"],
  "packageName": "com.example.demo",
  "deviceList": ["<AGC 设备记录 ID>"],
  "provisionName": "<由配置和项目信息计算的名称>",
  "aclPermissionList": []
}
```

关联注册应用时，`buildRealProvisionMap` 追加 `appId`、`provisionType="1"`、`reqSource="IDE"`。未关联应用中的原子化服务另有条件分支，可以从 `com.atomicservice.<appId>` 包名提取 appId。项目模型缺失的异常回退分支使用随机 provisionName 和空 permissionList，不能把它当成常规请求。

证书列表、设备列表以及 ACL 都是**申请材料**；它们不等同于最终 Profile JSON。最终 JSON 的服务端组装和签发策略未从客户端工件中得到。

独立字节码核对：[AutoSigningConfigsService.javap.txt](evidence/AutoSigningConfigsService.javap.txt)，`buildProvisionEntity` 从第 1808 行、两个分支方法从第 1934/1953 行开始。它确认了上面的字段常量、分支和 JSON 实体构造。

### 2.4 下载与保存

`addProvision:494` 发送申请。`parsingProvisionUrl:546` 读取 `provisionFileUrl` 和 `id`；关联应用路径先进入响应的 `provisionInfo` 对象。

接着 `getDownLoadList:346` 把该文件对象作为 `sourceUrls` 发送到 reapply 端点，从返回的 `urlsInfo[0].newUrl` 下载文件。下载器按原始字节写出 `.p7b`，本地应用私钥没有参与这个下载文件的 CMS 签署。

成功下载后，`generateTestProfileFile` 还调用 `deleteProvision` 清理远端 Profile 记录，再检查应用证书与本地密钥、Profile 的一致性。因此客户端保留本地 `.p7b`，并不意味着 AGC 的临时 Profile 记录一定持续保留。这里描述的是代码中的调用，不是本次执行了删除操作。

默认保存前缀由 `CommonUtil.getAutoSignFilePath:131` 计算，形态为：

```text
<user.home>/.ohos/config/<configName_><projectName>_<Base64URL(SHA256(projectPath))>
  .p12
  .csr
  .cer
  .p7b
```

显式配置的安全目录可以替代默认目录。返回的签名 material 会引用这些文件。[CommonUtil.java](decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/utils/CommonUtil.java)保存了完整的路径计算方式。

### 2.5 什么时候重新申请

`AutoSigningHandleService.needRegenerateSignCommon:483` 及 `shouldRegenerateWithProfileContent:507` 检查材料是否存在、Profile 能否解析、是否过期、包名和团队是否匹配、当前设备是否包含在内、ACL 和开放能力是否变化，并检查证书/密钥的一致性。已有材料满足条件时可以复用，不能把自动签名理解为每次构建都会新建 Profile。

## 3. OpenHarmony：本地改模板、签发 Profile

详细代码及逐字段来源见 [OpenHarmony 与格式子报告](profile-format/analysis.md)。关键实现是 `SignConfigFuncUtil.writeProfileTemplateFile:317` 和 `DebugSignConfigFuncUtil.generateDebugProfileFile:198`。

现代路径（API 8 及以后）的过程是：

1. 创建应用密钥和应用证书。
2. 读取 SDK 的 `UnsgnedDebugProfileTemplate.json` 或 `UnsgnedReleasedProfileTemplate.json`。
3. 替换 `bundle-info.bundle-name` 以及 `development-certificate` / `distribution-certificate`。
4. Debug 路径经 HDC 收集设备 UDID，合并进 `debug-info.device-ids`。
5. 使用 SDK 的 **Profile 签发身份**，运行 `hap-sign-tool.jar sign-profile -mode localSign`，输出 `.p7b`。

原始模板：[Debug](profile-format/resources/UnsgnedDebugProfileTemplate.json)、[Release](profile-format/resources/UnsgnedReleasedProfileTemplate.json)。这两份是安装目录中读取到的字节，不保证它们从未被此前的 IDE 操作改写。

这条本地路径没有刷新模板 UUID、JSON 的有效期，也没有在所读写模板方法中填充 ACL / restricted-permissions。当前安装模板的 JSON 到期时间分别是 Debug 的 **2024-01-13 UTC**、Release 的 **2023-07-16 UTC**。这能证明模板现状及代码行为，不能证明现在生成的文件能通过设备安装校验。API 7 及以前使用另一个 `provisionsigtool.jar`，参数不同，未在本次展开其实现。

## 4. p7b 内部是什么

SDK 的 `SignToolServiceImpl.signProfile:160` 读取并校验 Profile JSON，随后调用 `ProfileSignTool.generateP7b:58`。

`ProfileSignTool.signProfile:73` 表明输出是 **DER 编码的 CMS/PKCS#7 SignedData**：

- 内容是 UTF-8 JSON，以 OCTET STRING 内嵌，属于可读的签名内容。
- 摘要计算后放入 signed attributes；属性还包括 contentType 和 signingTime。
- 签的是这些属性集合的 DER 编码。
- 最外层带 SignerInfo、签名值、摘要/签名算法及证书链。

因此 `.p7b` 是带数字签名的授权内容，修改里面的包名、设备或权限会改变被签名内容，需要重新签发。解析内部 JSON 不需要解密私钥。

这里区分两种证书：`bundle-info` 中的应用证书用于绑定**哪个应用签名身份**；CMS 的签名证书用于证明**谁签发了这个 Profile**。本地新建应用 `.p12` 不等于拥有 HarmonyOS 云端的 Profile 签发身份。

SDK 工具的自校验验证 CMS 及所带证书链的一致性，它使用 Profile 内带链的末端证书作为这个调用的根。工具验证成功不能单独证明某台设备信任该根，或设备策略允许其中的授权。设备端安装验证未在本次分析范围内。

代码：[ProfileSignTool.java](profile-format/decompiled/com/ohos/hapsigntool/profile/ProfileSignTool.java)、[VerifyHelper.java](profile-format/decompiled/com/ohos/hapsigntool/profile/VerifyHelper.java)、[CertChainUtils.java](profile-format/decompiled/com/ohos/hapsigntool/utils/CertChainUtils.java)。以上格式构造直接证明的是本机 SDK 的实现，没有用一个未采集的 HarmonyOS 云端 Profile 冒充实测样本。

## 5. 证据、覆盖与未确定项

| 问题 | 状态 | 依据 |
| --- | --- | --- |
| IDE 从哪里发起自动签名 | 已确认，静态 | HosAutoSigningService → AutoSigningHandleService |
| HarmonyOS 申请 Profile 的参数与下载流程 | 已确认，静态 | CFR 方法 + javap 字节码 + 安装包资源 |
| OpenHarmony 是否真正调用本地签发 | 已确认，静态 | IDE 模板修改、资源命令、SDK 签名方法 |
| p7b 的本地生成格式 | 已确认，静态 | CMS/DER 构造、签名与验证方法 |
| 某次 HarmonyOS 云端签发的具体 JSON、签名者证书和期限 | 未确定 | 没有实际事务及对应 Profile；服务端实现不在 IDE 中 |
| 生成文件能否在具体设备安装 | 未验证 | 没有设备运行及系统信任策略取证 |

完整身份与所选 class 哈希见 [analysis-manifest.json](evidence/analysis-manifest.json)。四个原始 JAR：

| 工件 | SHA256 |
| --- | --- |
| `hos-project-mgmt-26.0.0.851.jar` | `3a29aa17aa32ee3fc91422e82918b3837ade1de8c236299f22042a161235df7d` |
| `project-mgmt-26.0.0.851.jar` | `dbb930865c0779a39009fdb1b14c7dd1463e8b0b1834e57a644349509187ca7d` |
| `ohos-certificate-mgmt-26.0.0.851.jar` | `a8553a983c27e1d857247b211abbb9f22374405bd06183c2b792d830cc607b51` |
| `hap-sign-tool.jar` | `a434b6747e6c5d0b14e73837a46b39f4816ab25b42d1833d6f767bf867cf616d` |

REA 的完整归档 Evidence ID：

- HOS：`ev_7af0752354f5a14502e40404b7211e97907c1b180120ef2eed491471869784c7`。
- OHOS：`ev_60d6adb85d13fddeada4d03aa547f8871d94730b4f797b5171db276b12109d73`。
- Certificate：`ev_7eb11bfc13a82174d05bf4efe50691e6c8eb0a715dc94829ec42828ffb945767`。
- SDK：`ev_b7867696971ddd087fda260e364822e94117cdc9c45b60a4f5a17e871c63d759`。

对应的四份 `rea-*-inventory.json` 保留 summary 和 parent ID；[rea-bundle.json.gz](evidence/rea-bundle.json.gz) 是完整便携账本的无损 gzip 压缩，含 13 条 Evidence 和 1 个未决问题。云端未决问题为 `unk_f80b3945e7f0996690c1dea7b55395f9d52f8cbd71c549fa53eca54b85ac90df`。gzip 原文与压缩文件哈希也记录在 manifest。

反编译存在外部依赖未加载提示；`AutoSigningConfigsService.processConnectRequest` 有 CFR loose-catch 警告，因此没有把该方法的异常资源释放结构当成精确原始源码。关键请求构造已有独立 javap 核对。HOS 的原始签名包 class 切片保留在 [hos-signature-classes.zip](evidence/hos-signature-classes.zip)，其成员哈希及原始父 JAR 哈希均在 manifest；切片不是厂商签名分发包。

本机使用的 CFR 来自[作者官网](https://www.benf.org/other/cfr/)，MD5 与官网下载页公布值一致。反编译命令和工具 SHA256 已写入 manifest。没有修改 IDE、SDK、项目签名设置或业务代码，没有复制任何用户私钥或 SDK 密钥库。

## 命令行实现后续

已依据上述工件实现 DevEco 与 Flutter 的 `-SigningMode Cloud` 自动签名，包括账号回调、材料申请/复用、配置写入及构建衔接；固定 keys 路线保留。实现和验证边界见 [自动签名接入记录](automation-integration.md)，认证及 Hvigor 密码格式另有静态取证与本地真实工具验证。后续已在真实账号下完成已有证书复用、新包名 Profile 签发/下载/验签及配置写入，详见 [真实签名验证记录](automation-live-signing.md)；应用构建和设备安装仍需分别验证。
