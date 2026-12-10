# 真实账号下的自动签名修复与验证

目标：`E:/second/flutter_live_motion/example_auto/ohos`，包名 `com.hxa.flutter.flutter_live_motion`。仅执行 Sign，没有编译、安装或卸载应用，没有删除团队已有证书。

原失败为 `add_certificate / 205389872`。只读查询得到团队现有 3 张调试证书及 1 张发布证书；其中 `aicoding_debug` 的云端证书与该工程原配置 P12 私钥公钥匹配，证书有效。因此新增 `deveco_reuse.py`：申请前优先核验当前工程及同账号、同团队缓存，复用可访问私钥对应的证书，只为目标包名申请 Profile。文件名只作为排序提示，下载证书与本地私钥的实际匹配才是判断依据。原工程材料不被覆盖，经过验证的密钥成组复制到项目私有目录与本工具的账号/团队缓存。

继续实测发现并修复两个协议问题：

- `test_profile / 205389941` 的服务消息明确为 ACL 列表存在不受支持的权限。实际请求错误地包含普通 `ohos.permission.INTERNET`。原实现仅判断 `provisionEnable`；已按保留反编译的 `AclPermissionConfig.isAclPermission` 补充 `availableLevel=system_basic`、`availableType=NORMAL` 条件。模块中的 INTERNET 声明保持不变，Profile ACL 列表不再误包含它。
- 测试 Profile 接口成功返回文件对象但未给出持久化 `id`。反编译 `deleteProvision` 对空 ID 直接成功返回，因此客户端允许这种响应并继续下载，跳过不存在的远端记录删除。

实测结果：复用现有应用证书，成功下载 4897 字节的华为签发 Profile。SDK `verify-profile` 明确成功，并检查目标包名、debug 用途、有效期、已连接设备、ACL、P12 私钥、应用证书及 Profile 内开发证书一致。配置写入 `worknodeCloudDebug`，原始 `build-profile.json5` 已在 `.worknode/deveco/` 备份。再次运行相同 Sign，显示复用已验证材料、配置无需修改。签名前后证书数量保持 3 张调试、1 张发布，没有新增或删除证书。

回归验证：工具目录 99 项测试通过，包含新增额度已满时复用、私钥匹配、账号/团队缓存隔离、普通权限筛除、无持久化 Profile ID 的响应，以及原固定签名和 Flutter 路径传递。真实 keytool/Hvigor 材料测试使用临时密钥。keytool 的常规密钥生成输出已收起，避免 Windows ANSI 中文被 UTF-8 解码后刷出乱码。

账号令牌、UID、设备 UDID、私钥、密码材料及真实 Profile 不复制到本研究目录。真实材料保留在工程私有目录；记录只保留上述结论。Flutter 构建及真机安装的结果不在此次验证范围内。
