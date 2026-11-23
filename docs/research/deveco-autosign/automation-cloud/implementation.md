# HarmonyOS 自动签名云端客户端

实现文件：`externals/lessons/_tools/deveco_cloud.py`。

协议依据为已保留的 DevEco Studio 26.0.0.851 静态反编译结果，并未声称已用真实账号完成云端请求：

- `decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/service/AutoSigningConfigsService.java`：团队、证书、设备分页与注册、应用查询、Profile 创建、下载地址重签、临时 Profile 删除。
- `decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/service/AutoSigningHandleService.java`：Profile 使用团队设备与证书的服务端记录 ID；关联应用须 `pureFlag=1`。
- `decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/service/RequestAdapter.java`：HTTP 401 或 HTTP 200 顶层 `code=4000` 后刷新访问令牌并重试。
- `automation-auth/decompiled/login-26.0.0.851/com/huawei/deveco/hos/login/http/HttpClient.java`：Map 参数 POST 使用 UTF-8 表单；Profile 实体与 DELETE 使用 JSON。Python 客户端的刷新重试保留原请求查询参数和实体。
- `decompiled/hos/com/huawei/deveco/projectmgmt/hos/signature/sign/model/HarmonyCertInfo.java`：存在 `Long expireTime`，这份调用路径未确定其单位。实现不猜测，过期由调用方 SDK 校验；`force_new_certificate=True` 可显式申请新证书。

实现与 IDE 的差异：证书默认使用 CSR 哈希构造专属名称；主入口传入稳定的本地 P12 文件指纹，避免 ECDSA CSR 重新签名导致名称变化、失败重试消耗额外证书额度。重复申请可复用对应记录，更新 Profile 时不删除既有远端证书，避免 IDE 共用 `auto_debug_<team>.cer` 的替换影响其他项目。强制更新添加随机后缀。只删除本次创建并成功下载的临时 Profile；清理失败保留完整文件并返回 `remoteProfileDeleted=False` 与对应 `profileId`。

`issue_signing` 返回非敏感元数据；账号令牌、CSR、签名下载 URL 和服务端原始错误消息不写入返回值或日志。API 请求不跟随重定向；对象存储下载仅允许 HTTPS 且不转发 UID、团队或 OAuth 请求头。网络错误内容统一收敛，避免异常串泄漏带签名 URL。

验证：`test_deveco_cloud.py` 的注入式协议测试覆盖未关联与已关联应用、团队选择、表单与 JSON 格式、服务端记录 ID、设备分页与补注册、证书复用与强制更新、令牌刷新及原请求保留、业务失败、错误脱敏、下载地址隔离、临时 Profile 清理边界。真实云端签发与设备安装仍需由总流程结合有效账号和真机运行验证。
