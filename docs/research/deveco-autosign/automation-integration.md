# 命令行自动签名接入记录

后续真实账号验证已完成：在 `flutter_live_motion/example_auto` 复用已有调试证书、成功生成并验签新包名 Profile、写入配置，重跑直接复用。原证书额度问题、普通权限误传 ACL、测试接口无持久化 ID 的兼容均已修复。详见 [真实签名验证记录](automation-live-signing.md)。下文的 TLS 阻断描述是初次接入时的历史状态。

2026-10-17：从静态分析实现为可执行流程，入口为 `externals/lessons/_tools/deveco.ps1 -SigningMode Cloud` 和 `flutter.ps1 -Step Build -SigningMode Cloud`。DevEco/Flutter 两份 lesson 已替换原来的 IDE 人工申请步骤，同时保留 `-SigningMode Fixed`。

脚本负责官方浏览器回调认证、会话复用/刷新、地区路由、本地 P12/CSR 与 Hvigor 密码材料、证书申请、设备登记、Profile 签发/下载/验签、私钥与证书匹配、配置备份/写入以及构建/安装。首次账号授权仍由用户本人完成。账号与协议细节分别见 [认证分析](automation-auth/analysis.md)、[云端客户端](automation-cloud/implementation.md)、[材料实现](automation-material/analysis.md)。

Flutter 始终在所选应用目录执行 Flutter，在其 `ohos/` 配置签名，从该应用 `build/ohos/hap/` 选择安装产物。Cloud 模式的 Build/Run/Integration 先自动准备签名；Install 只检查现有配置和产物，避免安装时改变签名。成功模式保存在该应用原生工程，后续自动沿用。原生入口优先使用选定 product 的包名覆盖，不改 AppScope 包名。按用户后续要求，固定及云端路线均直接覆盖原有签名信息，只保留一个 `default`，已有签名引用统一指向它，不再追加方案或生成名称后缀。

缓存只使用当前原生工程私有目录；有效 Profile 需满足包名、debug 类型、有效期、设备、ACL、指纹、应用证书与私钥一致性。显式切换账号时校验账号指纹并隔离密钥/团队，不能复用前一个账号缓存。证书在创建 Profile 前校验，旧证书失效时仅重试一次新证书申请。云端材料分版本保存，申请或验证失败不改当前工程配置。

验证分为三类：

- 104 项独立测试通过，覆盖原固定流程、新云端编排、PowerShell 参数/路径传递、认证协议、云端请求/重试及材料。主工具目录 91 项；其中 12 项使用本机真实 keytool 和 Hvigor 密码解码器，其余云端/构建/设备交互使用注入夹具。认证报告中的 13 项包含真实本地 HTTP 回调。
- 两份 lesson 的 19 个 PowerShell 围栏通过 PowerShell AST 语法检查；本机无需设置 DEVECO_HOME 即可从注册表发现 `D:/ProgramData/DevEco Studio`。
- 默认代理、直连和 Windows HTTPS 客户端对 GRS 的只读连接均因 TLS 信任链失败。没有降低证书验证，没有实际创建账号、云端证书/Profile、编译用户工程或安装真机。真实云端与设备验收仍未通过，不能由离线测试替代。

测试命令：

```text
# 在 externals/lessons/_tools 下
E:/WorkBuddy/.venv/Scripts/python.exe -X utf8 -m unittest test_deveco test_deveco_autosign test_deveco_launcher test_flutter_launcher test_deveco_cloud test_deveco_material -q

# 在仓库根目录
.venv/Scripts/python.exe -X utf8 docs/research/deveco-autosign/automation-auth/test_auth.py -q
```
