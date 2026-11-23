# Spec Kit 命令资产

来源：[github/spec-kit](https://github.com/github/spec-kit)，固定提交 `67e0f7294e6e728ab60bf7b4590deb470448bc2d`。

`specify.md`、`plan.md`、`tasks.md`、`implement.md` 原样复制自官方 `presets/lean/commands/`，许可证为 MIT，原许可证保存在本目录 `LICENSE`。

`constitution.md`、`clarify.md`、`converge.md` 原样复制自同一提交的 `templates/commands/`；`standard/constitution-template.md` 来自 `templates/constitution-template.md`。项目扫描通过 `project_defaults.py` 使用 constitution、clarify、specify、plan 的原版参考生成项目配置。范围默认当前项目目录，只读运行，宿主校验五段正文并合并保存；已有用户修改和文件引用不覆盖。Converge 命令加入内置流程的验证参考，用于核对规格缺口；追加任务与再次开发仍需通过宿主管理，不直接执行上游脚本、hook 或修改任务勾选。

`standard/spec-template.md`、`standard/plan-template.md`、`standard/tasks-template.md` 原样复制自同一提交的 `templates/`。内置“标准规格”是 WorkNode 对这些官方文档模板与 Lean 命令的组合适配，并非上游另一个名为 standard 的预设。验证与交付阶段的规则由 WorkNode 补充。

WorkNode 的适配位于 `core/specifications/prompts.py`：宿主绑定功能目录，传入当前功能的需求和设计，用中文的稳定编号与验收格式约束输出。文档生成使用只读模型运行，由宿主校验并保存；开发和验证复用现有 AI 执行入口及 SDD 确认。上游的任务勾选改由宿主运行回执和人工验收记录管理。

这版接入不安装 Specify CLI，也没有替换为上游工作流调度器。后续升级应核对源提交、命令差异、许可证和契约测试，不能直接追踪 main。

模板管理位于 `core/specifications/presets.py`，复用 jsonschema 验证整套配置，原子保存与 FileLock 防止并发覆盖。`templates/*.json` 定义精简/标准两套适配规则和预览信息。界面复用 Qt 的原生列表、Markdown 浏览器和文本编辑器，不另写 Markdown 渲染器。自定义 JSON 是 WorkNode 六阶段模板格式，不直接执行外部 Spec Kit 的安装脚本、扩展或任意工作流包。

应用共享模板库为 `.worknode/specification_templates/`；功能保存 `specs/wn-<编号>/template.json` 快照。预览与文档/开发提示词共用 `stage_instructions`。选用模板后六个阶段均应用其共同要求、阶段要求和产出结构；阶段顺序、文档编号格式、基线确认、回执及人工验收仍由宿主管理。验证文档的固定审计记录外壳不随模板变化，模板约束每项验证结论的结构。共享模板更新后已有功能保持原快照，用户显式选用新版才刷新；变更绑定会使基线和旧运行记录失效，避免旧结果覆盖新模板下的文档或继承旧验收。

需求文件转换复用 [Mammoth](https://github.com/mwilliamson/python-mammoth)（BSD-2-Clause）与 [python-markdownify](https://github.com/matthewwithanm/python-markdownify)（MIT）。Mammoth 官方建议先转换为 HTML，再交由独立库生成 Markdown。旧版 `.doc` 的可选转换复用 LibreOffice CLI，不自行解析 Word 二进制格式。
