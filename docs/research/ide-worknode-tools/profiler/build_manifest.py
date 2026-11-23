"""Rebuild static-evidence indexes; does not run IDEs or access any device."""
from pathlib import Path
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parent
DEVECO = Path('D:/ProgramData/DevEco Studio')
ANDROID = Path('D:/ProgramData/Android Studio')
MAPPING = {
    'deveco': DEVECO / 'plugins/ohos-profiler/lib/ohos-profiler-26.0.0.851.jar',
    'deveco-foundation': DEVECO / 'plugins/ohos-profiler/lib/instrumented-profiler-foundation-common-26.0.0.851.jar',
    'smartprofiler': DEVECO / 'plugins/ohos-profiler/lib/smartprofiler-26.0.0.851.jar',
    'android': ANDROID / 'plugins/android/lib/android-profilers.jar',
    'android-ide': ANDROID / 'plugins/android/lib/android.jar',
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def write(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def source(group, relative, method):
    p = ROOT / 'decompiled' / group / relative
    lines = p.read_text(encoding='utf8').splitlines()
    matches = [i for i, line in enumerate(lines, 1) if method in line and re.search(r'\b(public|private|protected)\b', line)]
    if not matches:
        raise ValueError((p, method))
    return dict(path=p.relative_to(ROOT).as_posix(), method=method, line=matches[0])


DH = 'com/huawei/deveco/insight/ohos/'
AA = 'com/android/tools/idea/'
AP = 'com/android/tools/profilers/'
SP = 'com/huawei/smartprofiler/'


def main():
    extra = [DEVECO / 'plugins/ohos-profiler/lib/hos-graphics-profiler-26.0.0.851.jar',
             DEVECO / 'tools/profiler/dic_server/trace_streamer.exe',
             ANDROID / 'plugins/android/lib/transport_java_proto.jar',
             ANDROID / 'plugins/android/lib/sdk-tools.jar',
             ANDROID / 'plugins/android/resources/trace_processor_daemon/trace_processor_daemon.exe',
             ANDROID / 'plugins/android/resources/trace_processor_server/trace-processor.exe',
             Path('E:/tools/rea-linux/downloads/cfr-0.152.jar')]
    artifacts = []
    for p in [*MAPPING.values(), *extra]:
        if p.exists():
            artifacts.append(dict(path=p.as_posix(), size=p.stat().st_size, sha256=sha(p.read_bytes())))
        else:
            artifacts.append(dict(path=p.as_posix(), present=False))
    write('hashmanifest.json', artifacts)
    classes, failures = [], []
    for group, jar in MAPPING.items():
        with zipfile.ZipFile(jar) as z:
            members = set(z.namelist())
            for output in sorted((ROOT / 'decompiled' / group).rglob('*.java')):
                member = output.relative_to(ROOT / 'decompiled' / group).with_suffix('.class').as_posix()
                if member not in members:
                    failures.append(dict(output=output.relative_to(ROOT).as_posix(), member=member))
                    continue
                classes.append(dict(artifact=jar.as_posix(), member=member, class_sha256=sha(z.read(member)),
                                    output=output.relative_to(ROOT).as_posix(), output_sha256=sha(output.read_bytes())))
    write('selected-class-manifest.json', dict(classes=classes, unmatched=failures))
    resources = [dict(path=p.relative_to(ROOT).as_posix(), sha256=sha(p.read_bytes()))
                 for p in sorted((ROOT / 'resources').rglob('*')) if p.is_file()]
    write('resource-manifest.json', resources)

    features = [
        dict(id='D1', claim='DevEco uses IntelliJ ToolWindow/JBCefBrowser with an internal request/message bridge.', evidence_type='static_decompiled',
             sources=[source('deveco', DH+'InsightWindowFactory.java', 'initJCEFBrowserProfiler('), source('deveco', DH+'resourcehandler/controller/RequestDispatcher.java', 'dispatch(')]),
        dict(id='D2', claim='DevEco starts device hiprofiler, adds HDC TCP forwarding to device port 50051, and removes its forward on shutdown.', evidence_type='static_decompiled_and_javap',
             sources=[source('deveco', DH+'ability/grpc/HiProfilerManager.java', 'initHiprofiler('), source('deveco-foundation', DH+'ability/device/OpenHarmonyDevice.java', 'startHiProfiler(')],
             corroboration='evidence/HiProfilerManager.javap.txt'),
        dict(id='D3', claim='Online and offline protobuf gRPC profiler sessions have create/start/keep/fetch/stop/destroy lifecycle; plugin configuration uses dataMask.', evidence_type='static_decompiled',
             sources=[source('deveco', DH+'service/grpc/HiprofilerService.java', 'startRealtimeSession('), source('deveco', DH+'ability/grpc/session/SessionConfigurator.java', 'createOnlineConfig('), source('deveco', DH+'ability/grpc/plugin/PluginConfiguratorManager.java', 'getPluginConfigurator(')]),
        dict(id='D4', claim='Native CPU collection uses controlled hiperf record with DWARF and perf.data; startup capture is a distinct path.', evidence_type='static_decompiled',
             sources=[source('deveco-foundation', DH+'ability/device/OpenHarmonyDevice.java', 'startHiPerfRecord(')]),
        dict(id='D5', claim='Ark language profiling is separate from hiprofiler and invokes Panda Profiler/HeapProfiler commands over DevTools wrappers.', evidence_type='static_decompiled',
             sources=[source('deveco-foundation', DH+'service/ark/ArkRecordService.java', 'startArkCpuProfiler('), source('deveco-foundation', DH+'service/ark/ArkRecordService.java', 'takeHeapSnapshot('), source('deveco', DH+'service/ark/ArkConnectService.java', 'createConnect(')]),
        dict(id='D6', claim='One shipped trace parser has a 1024-byte little-endian header followed by four-byte-length protobuf segments; this does not establish every .htrace variant.', evidence_type='static_decompiled',
             sources=[source('deveco', DH+'ability/trace/TraceFileParser.java', 'nextPluginHeader('), source('deveco', DH+'ability/trace/TraceFileParser.java', 'nextSegmentData(')]),
        dict(id='D7', claim='System trace parsing invokes trace_streamer -l I input -e database and attaches the resulting DB, with clock synchronization.', evidence_type='static_decompiled',
             sources=[source('deveco-foundation', DH+'ability/trace/TraceParser.java', 'parseTraceFile(')]),
        dict(id='D8', claim='SmartProfiler queries structured jank/heap/callstack data locally and uses a token-authenticated WebSocket for chat; its packaged model is a default, not proof of runtime backend.', evidence_type='static_decompiled_and_resource',
             sources=[source('smartprofiler', SP+'service/impl/FrameServiceImpl.java', 'queryJankFrames('), source('smartprofiler', SP+'cef/SmartProfilerChatRequestHandler.java', 'buildWebSocket(')],
             resources=['resources/smartprofiler/config.properties']),
        dict(id='A1', claim='Android Studio separates task-based profiler UI, session command control and datastore event streams.', evidence_type='static_decompiled',
             sources=[source('android', AP+'tasks/ProfilerTaskLauncher.java', 'launchProfilerTask('), source('android', AP+'sessions/SessionsManager.java', 'doBeginSession(')],
             corroboration='evidence/SessionsManager.javap.txt'),
        dict(id='A2', claim='Android transport deployment is ABI/API dependent and includes daemon/agent configs; O+ uses an abstract Unix socket and older devices TCP12389 behind local gRPC.', evidence_type='static_decompiled',
             sources=[source('android-ide', AA+'transport/TransportFileManager.java', 'copyFilesToDevice('), source('android-ide', AA+'transport/TransportDeviceManager.java', 'createTransportProxy(')]),
        dict(id='A3', claim='Android JVMTI attach in doBeginSession requires feature level >=26 and DEBUGGABLE exposure.', evidence_type='static_decompiled_and_javap',
             sources=[source('android', AP+'sessions/SessionsManager.java', 'doBeginSession(')], corroboration='evidence/SessionsManager.javap.txt'),
        dict(id='A4', claim='Task support is mode-dependent; process-start task API minima differ, and native allocations have an API29 gate.', evidence_type='static_decompiled',
             sources=[source('android', AP+'tasks/TaskSupportUtils.java', 'getProcessStartMinApi('), source('android', AP+'tasks/taskhandlers/singleartifact/memory/NativeAllocationsTaskHandler.java', 'checkSupportForDeviceAndProcess(')]),
        dict(id='A5', claim='Android trace analysis uses a native trace_processor_daemon with a packaged gRPC wrapper; LoadTrace and QueryBatch return UI models.', evidence_type='static_decompiled',
             sources=[source('android-ide', AA+'profilers/perfetto/traceprocessor/TraceProcessorDaemonManager.java', 'makeSureDaemonIsRunning('), source('android-ide', AA+'profilers/perfetto/traceprocessor/TraceProcessorDaemonClient.java', 'loadTrace('), source('android-ide', AA+'profilers/perfetto/traceprocessor/TraceProcessorServiceImpl.java', 'loadTrace(')]),
        dict(id='P1', claim='Use independent Harmony, Android and Flutter backends with shared WorkNode session/device ownership and bounded control messages.', evidence_type='proposed_design', sources=[]),
        dict(id='P2', claim='Prefer public Perfetto and OpenHarmony collector/Trace Streamer boundaries; do not assume vendor IDE JARs, private cloud tokens, or raw trace schemas are interchangeable.', evidence_type='inference_and_proposed_design',
             basis=['D1','D5','D6','D7','A2','A5']),
    ]
    write('feature-evidence.json', dict(schema_version=1, date='2026-10-17', runtime_observed=False,
          scope='Focused static decompilation of installed profiler control and analysis paths; no device capture or cloud inference.',
          artifact_versions=dict(deveco='26.0.0.851', android='AI-261.25134.95.2612.15822958'),
          rea_parent_evidence=dict(deveco='ev_830484b76a439181ea1777ee56456208bcd0a273556e3802381f2cea3dea161d',
               deveco_common='ev_a239e8b243e26b239bd10941be2a587d1a212826120f707bd406604fb7a1c357',
               android_profilers='ev_1cd7b819bd8653aba92171402c07bed1b35fb78177232d2d2a348943c8e17424',
               android_ide='ev_d3281edde7f82b9d25f9b09b8ccd435b5e1db04bab517d9185d080690b9e2128',
               android_transport_proto='ev_60e8a5f75654d96012f3f17a4fe717986998837481e17c94eb3cf4c7c622a4ec'),
          decompiler=dict(name='CFR',version='0.152', selected_java_files=len(classes), partial=True,
                          limitations=['External dependency warnings retained in decompiled files.', 'No full native collector or trace parser decompilation.', 'Packaged model and feature flags are defaults, not runtime observations.']),
          features=features, unknowns=['Device OS/plugin/permission capability matrix.', 'Compatibility of every vendor trace extension with public OpenHarmony versions.',
                                      'Performance overhead, live capture cancellation and process ownership on real devices.',
                                      'Complete protobuf schema/version interoperability.', 'OHOS Flutter VM Service/DevTools support of the installed fork.',
                                      'Third party package redistribution terms for selected future versions.']))
    print(json.dumps(dict(selected_java_files=len(classes), unmatched=len(failures), artifacts=len(artifacts), features=len(features))))


if __name__ == '__main__':
    main()
