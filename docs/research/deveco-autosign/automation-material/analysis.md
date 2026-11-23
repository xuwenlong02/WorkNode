# 自动签名本地密钥与 Hvigor 密码材料

目标为 `D:/ProgramData/DevEco Studio`，DevEco 26.0.0.851，内置 Hvigor 6.26.8。仅分析安装包代码，运行验证只使用临时生成的测试密钥；未读取已有用户签名密码、私钥或 material。

## 静态证据

REA 选择两个源文件分析，父证据 `ev_29cb8505aa40c548f117871aef855c3ef7e65fd0c6d3f2957db53e999f0cbbea`，视图 `ev_8e49aab4af8707c4d7dfc329cbaf52b7c839f64a4654eb3e6a02d8172846a618`，摘要见 `rea-summary.json`。只解析两个指定源文件，其余 1008 个文件未分析；不将静态图解释为运行时执行。

| 安装包相对路径 | SHA-256 |
| --- | --- |
| `tools/hvigor/hvigor-ohos-plugin/src/utils/decipher-util.js` | `8354f26abfa6d18efa3fd1dd82d2675964fcf5d1ac96b0aae29d74e7707d6f52` |
| `tools/hvigor/hvigor-ohos-plugin/src/tasks/sign/command-builder-impl/common-sign-command-builder.js` | `97f0450537c1ba9f55c106d8e2dc086e582cd13a1f992df95a76393cfdccec5b` |

`CommonSignCommandBuilder.getKeyStorePwd/getKeyPwd` 均调用 `DecipherUtil.decryptPwd`，此路径不支持明文配置密码。密码材料位于 P12 同目录的 `material/`：`fd` 下三个目录各存一个 16 字节分量，`ac` 存盐，`ce` 存加密工作密钥。三个随机分量与代码中的固定分量异或，经 Buffer UTF-8 解码后，以 PBKDF2-HMAC-SHA256（10000 次、输出 16 字节）导出根密钥。工作密钥及密码使用 AES-128-GCM，封装为 4 字节大端密文长度、12 字节 IV、密文及 16 字节认证标签。长度包括标签。

## 已实现并实际验证

`externals/lessons/_tools/deveco_material.py` 使用内置 keytool 生成 EC/secp256r1 PKCS12 与 SHA256withECDSA CSR，Node crypto 随机生成上述材料及加密密码。明文密码仅经子进程环境传给 keytool，命令使用 `-storepass:env` / `-keypass:env`，不保存明文密码。加密配置保存为 `signing-material.json`。

校验直接加载已安装、未修改的 `DecipherUtil` 解密实现。独立 Node 进程没有 Hvigor 项目运行时，因此仅给其日志依赖提供抛出错误的适配器。随后实际调用 keytool 读取私钥、生成 CSR、导出公钥；Node X509Certificate 比较 P12 公钥、下载证书及已验签 Profile 的 `bundle-info.development-certificate`，并检查匹配证书有效期与非 CA 属性。配置证书与 Profile 证书同时存在时还要求 DER 字节一致。

复用时从私钥重建 CSR，避免被替换的 CSR 申请到另一把密钥的证书。支持目录移动后的路径重定位。密码解码先交由实际安装版本检验；未来格式不兼容时停止，避免写入可疑配置。

实际执行 `python -X utf8 -m unittest test_deveco_material -v`：12 项通过，约 8 秒。包括真实 keytool/Hvigor 互操作、含空格/单引号/美元符路径、复用、被替换 CSR 修复、证书/Profile 匹配、错误证书、被替换 P12、损坏密文、损坏材料、错误包名和未完成生成保护。测试私钥均在临时目录生成并清理。未进行真实云端申请、完整 Hvigor 构建或设备安装；这些不能从本地互操作测试推断。
