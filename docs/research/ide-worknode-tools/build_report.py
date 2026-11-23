"""Build a self-contained local report from preserved evidence and design data."""
from collections import Counter
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def main():
    manifest = json.loads((ROOT / 'artifact-manifest.json').read_text(encoding='utf-8'))
    reports = [
        dict(folder='mirroring', title='设备投屏', description='HDC/ADB、设备代理、视频/输入协议、断连清理与 Hypium 协调。'),
        dict(folder='profiler', title='Profiler', description='采集会话、protobuf、原始记录、独立分析器与 Flutter Dart 后端。'),
        dict(folder='ai-assistants', title='CodeGenie / Gemini', description='上下文、RAG、模型工厂、工具循环、修改校验与权限。'),
    ]
    records = []
    unknowns = []
    for report in reports:
        folder = report.pop('folder')
        ledger = json.loads((ROOT / folder / 'feature-evidence.json').read_text(encoding='utf-8'))
        claims = ledger.get('features', ledger.get('claims', []))
        for claim in claims:
            sources = claim.get('sources', claim.get('references', []))
            records.append(dict(id=folder + ':' + claim['id'], topic=folder,
                state=claim.get('status', claim.get('state', claim.get('evidence_type', 'unknown'))),
                claim=claim.get('claim', claim.get('finding', '')),
                sources=[{**source, 'reportRelativePath': folder + '/' + source.get('source', source.get('path', ''))}
                         for source in sources]))
        unknowns.append(dict(topic=folder, items=ledger.get('unknowns', [])))
        report.update(path=folder + '/findings.md', ledger=folder + '/feature-evidence.json', claims=len(claims))
    data = dict(schemaVersion=1, date='2026-10-17', status='research-and-design', deviceRuntimeObserved=False,
        applicationCodeChanged=False, installations=manifest['installations'], artifacts=manifest['artifacts'],
        reports=reports, evidenceRecords=records, evidenceStates=dict(Counter(r['state'] for r in records)),
        unknownLedgers=unknowns,
        selectedJavaFiles={folder: len(list((ROOT / folder / 'decompiled').rglob('*.java')))
                           for folder in ('mirroring', 'profiler', 'ai-assistants')},
        worknodeBaseline='worknode-baseline.json', completeProposal='README.md',
        capabilities=[
            dict(id='deveco-mirror', product='DevEco Studio', platform='deveco', kind='mirroring', group='设备投屏',
                 title='HDC + HosRemoteDevice + H.264',
                 observed='独立 Java API 选择版本化设备扩展，启动 uitest，经 fport / gRPC 接收 H.264；输入另走控制 socket 和 uinput。',
                 plan='小型 JVM bridge + PyQt 画面，先探测版本与外部占用。与 Hypium 共享设备会话，避免抢占 uitest。', report='mirroring/findings.md'),
            dict(id='android-mirror', product='Android Studio', platform='android', kind='mirroring', group='设备投屏',
                 title='ADB reverse + V / A / C 通道',
                 observed='DEX / JNI 设备代理连回主机，视频采用 20 字节 codec + 44 字节小端包头；控制是专用 Base128 编码。',
                 plan='首版优先版本配对的开源 scrcpy；Studio agent 后端独立实现。协议分别适配，统一坐标、输入和解码输出。', report='mirroring/findings.md'),
            dict(id='deveco-profiler', product='DevEco Studio', platform='deveco', kind='profiler', group='Profiler',
                 title='hiprofiler / hiperf / Ark DevTools',
                 observed='HDC 转发 gRPC 采集会话，按插件配置 CPU/内存/帧/网络等；独立 Ark 采集与 Trace Streamer 分析。',
                 plan='先离线导入与后端解析，再一键自动采集。保留 htrace / perf.data 原件，派生数据库和统一指标摘要。', report='profiler/findings.md'),
            dict(id='android-profiler', product='Android Studio', platform='android', kind='profiler', group='Profiler',
                 title='Transport / JVMTI / Perfetto',
                 observed='IDE 任务与会话调度设备 daemon / agent；Perfetto 解析进程通过独立接口查询时间线与堆数据。',
                 plan='首版采用公开 Perfetto + SQL 分析。Java 堆、Native 和网络逐项补能力，Flutter Dart 另接 VM Service。', report='profiler/findings.md'),
            dict(id='codegenie', product='DevEco Studio', platform='deveco', kind='ai', group='AI 助手',
                 title='CodeGenie：上下文 → 工具 → 编辑',
                 observed='JCEF → handler → AgentChatService / AgentExecutor → 模型与内置/MCP工具；还有补全、页面生成、RAG 和 SmartProfiler。',
                 plan='复用 WorkNode 现有代理与权限，新增画面/性能产物引用、查询工具和结果卡；后期再做 Monaco 行内补全。', report='ai-assistants/findings.md'),
            dict(id='gemini', product='Android Studio', platform='android', kind='ai', group='AI 助手',
                 title='Gemini：范围、变更校验与设备工具',
                 observed='上下文排除、RAG、Agent、Compose/设备工具、权限持久化与变更审阅；多项注册受运行时 flag 控制。',
                 plan='借鉴结构化上下文和写前校验。绑定 workspace / run / device generation / artifact SHA，继续使用用户配置的模型。', report='ai-assistants/findings.md'),
        ],
        reuse=[
            dict(name='工作区与并发 run', path='ui/project_workspace.py', plan='惰性创建设备/性能面板；每个会话与输出绑定 workspace 和 run，关闭时回收自己拥有的资源。'),
            dict(name='可取消任务与异常', path='core/execution/tasks.py + DeveloperConsole', plan='共用任务/日志/Problems；视频和原始采样走独立二进制通道，不交文本 stdout 解码。'),
            dict(name='已有 HDC / Hypium', path='core/ai_module/mcp/hypium_tool/', plan='抽出设备注册与租约，逐步消除单 driver 对多项目/多设备的限制。'),
            dict(name='AI / 代码图谱 / 修改审阅', path='core/ai_module/ + core/documents/working_copy.py', plan='补产物上下文与查询工具；保留权限、显式图谱启用和版本冲突保护，不重写代理循环。'),
        ],
        phases=[
            dict(id='P0', title='共享基础', result='设备身份、能力报告、会话租约、ArtifactStore 和工作区清理接线。',
                 modules=['core/devices/registry.py', 'core/profiling/artifacts.py', 'ui/project_workspace.py'],
                 acceptance=['多项目同设备不会互相接管；设备身份不混用 serial / UDID / Flutter ID。', '取消、断连和关闭工作区后，无本会话遗留进程、socket 或转发。', '没有设备/工具时不阻塞启动，明确报告 unavailable。']),
            dict(id='P1', title='投屏闭环', result='Android 固定版本后端、Harmony bridge、PyQt 画面与输入、按需截图。',
                 modules=['core/devices/mirroring/', 'tools/device_bridge/', 'ui/components/device_dock.py'],
                 acceptance=['真机逐一验证 API / ABI / uitest / 编解码版本。', '旋转、缩放、黑边、多 display、中文/Emoji 输入映射正确。', '与 Hypium 及外部 IDE 占用协调；持续运行帧队列和内存有界。']),
            dict(id='P2', title='性能闭环', result='离线导入→分析/查询，再接自动采集；Flutter VM Service 单独验证。',
                 modules=['core/profiling/', 'ui/components/profiler_dock.py'],
                 acceptance=['Android / Harmony 保留不同 raw trace 类型，格式和工具版本可追溯。', '一键采集自动停止、拉取、解析；断连/取消保留真实可用产物。', 'Dart、ArkTS、Java / Native、时钟和指标单位分开，不用缺失数据填零。']),
            dict(id='P3', title='AI 工作流', result='引用画面/性能记录 → 查询 → 源码定位 → 补丁/构建/复采样；后期行内补全。',
                 modules=['core/assistant_context/', 'core/ai_module/mcp/profile_tools/', 'ui/editor/inline_completion.py'],
                 acceptance=['AI 只读取有界摘要/选区，沿用权限与项目排除。', '修改前验证 dirty 缓冲区、model version 与磁盘 revision；冲突不覆盖。', '工具结果带真实退出码和证据；多 run 不串线，回答结束不等于测试通过。']),
        ],
        decisions=[
            dict(title='先解决设备共享', text='Harmony 投屏存在停止旧 uitest 的逻辑。统一所有权和外部占用探测，避免把当前 AI 测试或 IDE 会话中断。'),
            dict(title='协议各自保留', text='Android Studio、scrcpy、Harmony gRPC 的包头与输入格式不同；htrace 与 Perfetto trace 也不能靠改后缀互换。'),
            dict(title='Flutter 需要 Dart 后端', text='Native / ArkTS / Java 的采样不能代替 Dart heap、isolate 和 Flutter 帧。OHOS SDK 的 VM Service 能力仍须真机探测。'),
            dict(title='先补上下文，不重写 Agent', text='现有 WorkNode 已有工具循环、权限、代码图谱和回退。优先增加可引用的画面、指标与源码证据，行内补全另用低延迟请求。'),
        ],
        primaryReferences=[
            dict(title='scrcpy 官方协议', url='https://github.com/Genymobile/scrcpy/blob/master/doc/develop.md'),
            dict(title='Perfetto Trace Processor', url='https://perfetto.dev/docs/analysis/trace-processor'),
            dict(title='Monaco InlineCompletionsProvider', url='https://microsoft.github.io/monaco-editor/typedoc/interfaces/editor_editor_api.languages.InlineCompletionsProvider.html'),
            dict(title='Flutter CPU Profiler', url='https://docs.flutter.dev/tools/devtools/cpu-profiler'),
        ])
    (ROOT / 'research.json').write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    template = (ROOT / 'report-template.html').read_text(encoding='utf-8')
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('<', '\\u003c')
    (ROOT / 'index.html').write_text(template.replace('__RESEARCH_JSON__', payload), encoding='utf-8')
    print(json.dumps({'claims': len(records), 'states': data['evidenceStates'], 'selectedJavaFiles': data['selectedJavaFiles'],
                      'htmlBytes': (ROOT / 'index.html').stat().st_size}))


if __name__ == '__main__':
    main()
