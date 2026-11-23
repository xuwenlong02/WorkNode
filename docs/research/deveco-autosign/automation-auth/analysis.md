# HarmonyOS 自动签名的登录与路由适配

已实现 `externals/lessons/_tools/deveco_auth.py`。它自动复用可读的历史 IDE 登录会话或本工具的 Windows Credential Manager 登录会话；没有可用会话时，`interactive=True` 打开官方 DevEco 登录页，用绑定随机 state 的本地 HTTP 回调接收临时票据，并直接交换和校验登录态，不要求复制 token。CI 另支持显式环境变量或 JSON 文件。现代 IDE 的 PasswordSafe 是 IDE 自己的加密存储，没有借此任务遍历/解密用户密码库；该分支改用官方浏览器登录。

## 对接接口

```python
from deveco_auth import load_auth_context, AuthError

auth = load_auth_context(
    deveco_home=installation_directory,
    auth_file=None,             # 可选的显式 CI JSON
    interactive=True,           # 无可复用会话时打开官方浏览器登录
    country=None,               # 先用 IDE 地区，登录后按账号地区重查路由
    timeout=300,                # 等待用户浏览器登录的秒数
)
# auth.uid / auth.token / auth.country / auth.cloud_base / auth.ups_base
# 请求签名服务时 oauth2Token 请求头使用 auth.token。
auth.refresh()                 # 原地更新 accessToken，并返回 auth
```

`AuthContext.token` 是 AGC 所需的 `userInfo.accessToken`。DevEco JWT 只保留于内部用于刷新，与 accessToken 不混同。`repr(auth)` 不包含 UID、JWT、accessToken。错误不会回显远端响应内容、请求 URL 中的临时票据或请求头。身份字段发生变化时刷新失败，不切换账号继续签名。

显式 CI 字段为 `uid/token/country/cloud_base/ups_base`，可用 `jwtToken` 代替 uid/token 让服务端解析身份并支持刷新。环境变量对应 `DEVECO_UID/DEVECO_ACCESS_TOKEN/DEVECO_COUNTRY/DEVECO_CLOUD_BASE/DEVECO_UPS_BASE/DEVECO_JWT_TOKEN`；`DEVECO_AUTH_FILE` 指向显式 JSON，`DEVECO_CONFIG_HOME` 可指定 IDE 配置根目录。模块不会自动写任何明文 token 文件。Windows 仅将本工具成功登录所得 JWT 保存为 `WorkBuddy/DevEcoAutoSign/v1`，使用系统 Credential Manager 当前用户存储。

## 静态协议证据

原始安装工件 SHA256 和成员列表见 `artifact-identity.json`、`hwlib-artifact-identity.json`。CFR 0.152 的输出保留在 `decompiled/`，原始公开属性保留在 `resources/`。这部分是主 REA 调查下的 Java 辅助反编译，不把归档成员清单当成 Java 调用图，也不将静态流程写成已成功登录。

- `login-26.0.0.851/.../util/TokenStorageUtil.java:21`：持久化位置为 IntelliJ PasswordSafe 的 `CredentialAttributes("LoginPlugin", "jwtToken")`。本模块不读取整个 PasswordSafe。
- `login-26.0.0.851/.../util/CommonUtils.java:298`：旧兼容路径 `<IDE options>/login.properties` 中的 `loginInfo` 对象可含历史 token。模块只读这一个已知会话字段。
- `login-26.0.0.851/.../service/HiAiLoginService.java:162`：浏览器地址为 `spaceintroduce/console/DevEcoIDE/apply?port=<loopback port>&appid=1007&code=<random nonce>`。
- `.../service/CancellableServerReceiver.java:193`：监听 `127.0.0.1`、`POST /callback`；`code` 必须等于随机 nonce，返回字段为 tempToken/siteId/quit。适配模块使用同样流程，并拒绝错 state、未知 siteId 和超大请求。
- `.../service/HiAiLoginService.java:358`、`:380`：tempToken 与 site/siteId 地区转换，调用认证服务；siteId `1/5/7/8` 对应 `CN/SG/DE/RU`。
- `.../http/HttpHelpDeveco.java:28`、`:41`：`GET authrouter/auth/api/temptoken/check` 换 JWT，`GET authrouter/auth/api/jwToken/check` 以请求头 `jwtToken`、`refresh=false` 查询身份；`service/RefreshTokenService.java:46` 将 refresh 改为 true 更新 accessToken。
- `.../service/HiAiLoginService.java:166`：有效响应 `status=true`，读取 `userInfo.accessToken/userId/nationalCode`。模块实际调用服务校验 JWT，不自行解码 JWT 后假装认证通过。
- `.../IdeProperties.java:119`：`getLoginServiceDeveco` 委托 `getLoginWebDeveco`，因此认证接口基址是 GRS `spaceintroduce`，不是 `deveco`。
- `hwlib-auth/.../common/grs/GrsTask.java:93` 和 `resources/grs.properties:5`：向公开 GRS 路由器 POST，参数 `issue_country=<country>&app_name=devecostudio`；响应中的 `services["com.huawei.devecostudio.region"]` 提供各地区地址。
- 签名插件已有反编译 `../decompiled/hos/.../signature/sign/utils/GrsAddress.java:26`：签名侧 `SPACE_CLOUD` 的 key 为 `agcsign`，UPS 为 `agcups`。模块的 cloud_base/ups_base 按这两个 key 返回，认证入口另用 spaceintroduce。
- `hwlib-auth/.../common/country/setting/CountryRegionSetting.java:58`：IDE 地区在 `options/country.region.xml`，元素 `countryregion` 的 `name` 属性。模块仅用它选择初始登录地区；身份查询后优先采用账号 nationalCode。

## 验证结果与现场边界

`python -X utf8 docs/research/deveco-autosign/automation-auth/test_auth.py` 的 13 项离线测试通过，包括实际环回 HTTP POST、错 state 拒绝、超时、临时票据交换、JWT→accessToken、跨地区路由更新、刷新、账号变化拒绝、CI 输入与 token 不进入 repr。测试不访问真实账号或签名服务。

只读 GRS 连通性验证未成功：默认代理与 `ProxyHandler({})` 直连均出现证书链错误 `SSLCertVerificationError: unable to get local issuer certificate`；Windows `Invoke-WebRequest` 同样无法建立可信 TLS 链。因此没有用关闭证书验证或自动接受证书来使检查变绿。详见 `live-grs-check.json`、`live-grs-direct-check.json`。默认 HTTP 请求最多等待 20 秒，单个 GRS 节点 15 秒。

本机已知 IDE 配置中的 `options/login.properties` 不存在，仅记录该路径是否存在，没有打印/导出实际账号令牌。当前没有执行真实浏览器登录、账号创建、证书申请或任何项目签名；实际云流程须在可信网络连接与合法用户登录完成后验证。该限制不会被 mock 测试通过掩盖。
