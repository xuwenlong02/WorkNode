# Claude 运行目录

WorkNode 启动 Claude 时，以任务工作目录为项目根目录，统一使用以下存储位置：

| 路径 | 用途 |
| --- | --- |
| `.worknode/claude/` | Claude 配置、认证副本、日志及 CLI 默认写入配置目录的数据 |
| `.worknode/tmp/` | Claude 临时文件、SDK `claude-resume-*` 恢复目录、命令继承的临时目录 |
| `.worknode/cache/` | 使用 `XDG_CACHE_HOME` 的缓存 |
| `.worknode/memory/` | 持久自动记忆，不随恢复目录清理 |
| `.worknode/sessions/` | 启用 SessionStore 时的会话镜像 |
| `.worknode/files/` | 文件快照及按内容指纹生成的运行设置 |

首次运行会从原 Claude 配置位置复制认证及设置，后续不覆盖项目设置；较新的原认证文件可同步到项目副本。配置、临时和缓存目录自动生成 `.gitignore`，避免认证及运行产物被意外提交。原系统目录中的历史文件不自动删除或整体搬迁。

实现使用 `CLAUDE_CONFIG_DIR`、`CLAUDE_CODE_TMPDIR`、`TMPDIR`、`TMP`、`TEMP`、`XDG_CACHE_HOME` 和 `autoMemoryDirectory`。SDK 恢复会话使用宿主 Python 创建临时目录，另以 ContextVar 隔离每个运行的目录，仅适配 SDK 恢复模块，不修改宿主全局环境或全局 tempfile 配置。升级 SDK 后应运行 `scripts/scripts_verify_project_runtime.py` 验证适配。

范围是 WorkNode 启动的 Claude 及遵循这些环境变量的子进程。独立启动的 Claude、操作系统自身文件，以及第三方工具或用户脚本写死的路径，不受此设置控制。

官方环境变量说明：<https://code.claude.com/docs/en/env-vars>
