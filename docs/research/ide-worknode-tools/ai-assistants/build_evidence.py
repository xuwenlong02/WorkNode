"""Rebuild the static finding ledger and bytecode/source identities, without running either IDE."""
from pathlib import Path
import hashlib
import json
import zipfile

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parents[3]
INFRA = "decompiled/codegenie-infrastructure/com/huawei/codegenie/infrastructure/"
CHAT = "decompiled/codechat/com/huawei/codegenie/chat/"
GEMINI = "decompiled/gemini/"


def sha(data):
    return hashlib.sha256(data).hexdigest()


def reference(path, needle, method=None):
    file = ROOT / path
    lines = file.read_text(encoding="utf-8").splitlines()
    for line, value in enumerate(lines, 1):
        if needle in value:
            return dict(path=path, line=line, needle=needle, method=method)
    raise ValueError(f"Missing evidence anchor: {path}: {needle}")


def write(name, value):
    (ROOT / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


CLAIMS = [
    ("CG-01", "static-observed", "CodeGenie 的 JCEF 消息按 handler/key 反射分派，Agent 接口有初始化、对话、工具回调、取消和逐文件 Diff。", [
        (CHAT + "cefrouter/MessageDispatcher.java", 'public static void dispatch(', "dispatch"),
        (CHAT + "cefrouter/handler/AgentHandler.java", '@RequestMapping(value="agentChat.chat")', "executeChat"),
        (CHAT + "cefrouter/handler/AgentHandler.java", '@RequestMapping(value="agentChat.invokeTool")', "invokeTool"),
        (CHAT + "cefrouter/handler/AgentHandler.java", '@RequestMapping(value="agentChat.rejectSingleDiff")', "rejectSingleDiff")]),
    ("CG-02", "static-observed", "AgentChatRequest 带项目、agent/model/type、chatId、用户文本、图片、选中文件、知识库、cursorContext、thinking 和编译修复上下文。", [
        (INFRA + "agent/model/dto/AgentChatRequest.java", 'private Project project;', "DTO fields")]),
    ("CG-03", "static-observed", "AgentChatService 按 agent/model/project-location 区分代理，按 chatId 保存上下文；每轮新建 sessionId，取消后抑制过期 completion。", [
        (INFRA + "agent/AgentChatService.java", 'public String initAgent(', "initAgent"),
        (INFRA + "agent/AgentChatService.java", 'private boolean abnormalCompletionForAskEnhancement(', "abnormalCompletionForAskEnhancement")]),
    ("CG-04", "static-observed", "AgentExecutor 执行模型请求、工具结果追加和后续请求循环；默认 maxOperationSteps=100，部分限流/超时重试上限 3，继续需用户确认。", [
        (INFRA + "agentic/executor/AgentExecutor.java", 'this.maxOperationSteps = 100;', "constructor"),
        (INFRA + "agentic/executor/AgentExecutor.java", 'private void coreTask(', "coreTask"),
        (INFRA + "agentic/executor/AgentExecutor.java", 'private Optional<List<ChatMessage>> handleToolExecution(', "handleToolExecution")]),
    ("CG-05", "static-observed", "CodeGenie 对 OpenAI、华为内置、Gemini、Anthropic、Ollama、RAG 有实际协议工厂分支；OpenAI 客户端使用配置的 baseUrl/model/apiKey 构造 LangChain4j 模型。", [
        (INFRA + "llm/LLMService.java", 'private BaseLLMClient createLLMClient(', "createLLMClient"),
        (INFRA + "llm/clients/base/OpenAIClient.java", 'public StreamingChatModel generateStreamingChatModel(', "generateStreamingChatModel"),
        (INFRA + "llm/clients/base/OllamaClient.java", 'public ChatModel generateChatModel(', "generateChatModel")]),
    ("CG-06", "static-observed", "华为内置模型客户端使用 TokenManager accessToken、发行包 URL 配置，以及 Chat-Id/Session-Id/lang 头；本地包不能证明服务端算法和账户权限。", [
        (INFRA + "llm/clients/base/InnerClient.java", 'public StreamingChatModel generateStreamingChatModel(', "generateStreamingChatModel"),
        (INFRA + "llm/clients/base/InnerClient.java", 'private String getAccessToken()', "getAccessToken")]),
    ("CG-07", "static-observed", "工具通过 SUBMITTED/FINISHED/CANCELLED/SUCCESS 等事件回传，confirmExecute 明确区分允许和拒绝；白名单/自动模式按 chatId 和工具保存。", [
        (INFRA + "llm/processor/ToolCallbackProcessor.java", 'public boolean onCallToolPendingEvent(', "onCallToolPendingEvent"),
        (INFRA + "llm/processor/ToolCallbackProcessor.java", 'private boolean isNeedAuthorize(', "isNeedAuthorize"),
        (INFRA + "llm/processor/ToolCallbackProcessor.java", 'private final ConcurrentHashMap<String, List<String>> whiteCommandMap', "state fields")]),
    ("CG-08", "static-observed", "MCP 连接器具备 stdio、SSE 和 Streamable HTTP 的实际构造路径；工具执行等待 300 秒，可取消 Future。", [
        (INFRA + "mcp/McpServerConnector.java", 'private static CompletableFuture<McpClient> createStreamableHttpTransportFuture(', "createStreamableHttpTransportFuture"),
        (INFRA + "mcp/McpServerConnector.java", 'public static McpClient buildStdioClient(', "buildStdioClient"),
        (INFRA + "llm/processor/ToolExecuteProcessor.java", 'this.task.get(300L, TimeUnit.SECONDS)', "invokeTool")]),
    ("CG-09", "static-observed", "EditFileTool 的参数是 file_path/old_string/new_string/replace_all；修改 IntelliJ Document 后保存，并与 Diff 缓存联动。Diff 支持逐文件/全部接受或回退。", [
        (INFRA + "tools/builtin/toolset/EditFileTool.java", 'public BuiltInToolInfo getDescription()', "getDescription"),
        (INFRA + "tools/builtin/toolset/EditFileTool.java", 'public BuiltinToolResponse editFile(', "editFile"),
        (INFRA + "tools/builtin/diff/BuiltinDiffManager.java", 'public void rejectSingleDiff(', "rejectSingleDiff")]),
    ("CG-10", "static-observed", "CodeGenie TerminalTool 复用 IDE TerminalWidget，通过窗口文本提取输出，最多 200 行；不能把它解释为已可靠分离 stdout/stderr/exit code 的独立进程协议。", [
        (INFRA + "tools/builtin/toolset/TerminalTool.java", 'public BuiltinToolResponse executeCommand(', "executeCommand"),
        (INFRA + "tools/builtin/toolset/TerminalTool.java", 'private String runCommand(', "runCommand")]),
    ("CG-11", "static-observed", "CodeGenie 语义索引依赖 JNI SemanticSearchManager；Java 包装配置 VESO-25M ONNX、768 维、SQLite index.db 与 LanceDB 路径。JNI 内部的遍历/过滤实现本轮未恢复。", [
        (CHAT + "semantic/SemanticIndexService.java", 'public static void startWhileStartup(', "startWhileStartup"),
        ("decompiled/qaagent/com/huawei/bitfun/qaagent/search/SemanticSearchManager.java", 'public SemanticSearchManager(String projectPath)', "constructor"),
        ("decompiled/qaagent/com/huawei/bitfun/qaagent/search/SemanticSearchManager.java", 'private native void nativeIndex(', "native boundary")]),
    ("CG-12", "static-observed", "CodeGenie 补全与代理对话分路：光标前后文构造 FIM 提示，WebSocket 调用，支持分组/全部采纳和取消；发行包中该请求默认 stream=false。", [
        ("decompiled/codegenie-completion/com/huawei/codegenie/continuation/InnerQwen7bProvider.java", 'private static final String FIM_TEMPLATE', "PromptBuilder"),
        ("decompiled/codegenie-completion/com/huawei/codegenie/continuation/InnerQwen7bProvider.java", 'private Boolean stream = false;', "FlowEditorRequest"),
        ("decompiled/codegenie-completion/com/huawei/codegenie/continuation/CodeContinuerManager.java", 'public boolean acceptCode(', "acceptCode")]),
    ("CG-13", "static-observed", "CodeGenie 页面生成把文本/图片请求、第三方模型服务、临时预览工程、编译任务和生成文件保存分别管理。", [
        ("decompiled/codegenie-page/com/huawei/codegenie/harmony/page/core/HarmonyPageManagerImpl.java", 'public void request(', "request"),
        ("decompiled/codegenie-page/com/huawei/codegenie/harmony/page/core/HarmonyPageManagerImpl.java", 'private final Path previewRootProjectPath', "preview state")]),
    ("AS-01", "static-observed", "Android Studio 插件同时打包旧 LlmAgent 与 v2 Conversation/Trajectory/ToolsProvider；本轮不把它们混称为一个已运行的默认路径。", [
        (GEMINI + "com/google/aiplugin/agents/LlmAgent.java", 'public Object run(', "run"),
        (GEMINI + "com/google/studiobot/agentsdk/conversations/BaseConversationImpl.java", 'private final void initializeToolProcessor()', "initializeToolProcessor"),
        (GEMINI + "com/google/studiobot/agentsdk/harness/ToolCallProcessorImpl.java", 'public Object handleToolCall(', "handleToolCall")]),
    ("AS-02", "static-observed", "Gemini 设备工具注册列表包含 list/connect/logcat/screenshot/ADB input/pull/wait，多项逐项检查 StudioFlags；清单存在不能证明默认启用。", [
        (GEMINI + "com/android/studio/ml/device/DeviceToolsProvider.java", 'public DeviceToolsProvider()', "constructor"),
        ("resources/gemini/META-INF/aiplugin-android.xml", 'DeviceToolsProvider', "extension registration")]),
    ("AS-03", "static-observed", "Gemini 有可执行的 ReplaceFileContentTool -> ReplacementChunkHandler 路由；写前对比 AgentDocumentTracker checksum，写 IntelliJ Document 后保存和更新 checksum。", [
        (GEMINI + "com/google/aiplugin/agents/tools/write/ReplaceFileContentTool.java", 'public ToolHandler createHandler(', "createHandler"),
        (GEMINI + "com/google/aiplugin/agents/tools/write/ReplacementChunkHandler.java", 'currentChecksum = AgentDocumentTracker.Companion.calculateChecksum', "run"),
        (GEMINI + "com/google/aiplugin/agents/tools/write/ReplacementChunkHandler.java", 'LegacyDiffInfoKt.applyDiffToDocument', "write action")]),
    ("AS-04", "static-observed", "Gemini AiExcludeServiceImpl 区分项目/VCS 范围、.aiexclude、.gitignore，并有缓存失效监听；行内补全实际调用其排除状态检查。", [
        (GEMINI + "com/google/studiobot/agentsdk/permissions/ExcludeFileName.java", 'ExcludeFileName AIEXCLUDE', "enum"),
        (GEMINI + "com/android/studio/ml/api/AiExcludeServiceImpl.java", 'private static final AiExcludeService.ExclusionStatus getExclusionStatus$lambda$0(', "exclusion predicate"),
        (GEMINI + "com/android/studio/ml/completion/SmlInlineCompletionProvider.java", 'aiExcludeService.getExclusionStatus', "shouldRequestCompletion")]),
    ("AS-05", "static-observed", "Gemini 包中 RAG 索引和 BM25/Lucene 查询是本地可定位实现；索引输入过滤二进制和超限文件，索引/上下文共享还受其他设置约束。", [
        (GEMINI + "com/google/aiplugin/rag/internal/RagInputFilter.java", 'public ThreeState acceptFileType(', "acceptFileType"),
        (GEMINI + "com/google/aiplugin/rag/internal/RagInputFilter.java", 'public boolean slowPathIfFileTypeHintUnsure(', "slowPathIfFileTypeHintUnsure"),
        (GEMINI + "com/google/aiplugin/rag/bm25/Bm25SearchToolV1.java", 'public class Bm25SearchToolV1', "BM25 tool")]),
    ("AS-06", "static-observed", "Gemini 权限持久化包含 files/tools/urls/commands 作用域，UserRequestHandlerImpl 用 trajectoryId+stepId 等待显式结果；未读用户实际设置。", [
        (GEMINI + "com/google/studiobot/agentsdk/permissions/PermissionPersistenceImpl.java", 'public static final String FILES_KEY', "permission scopes"),
        (GEMINI + "com/google/studiobot/agentsdk/conversations/UserRequestHandlerImpl.java", 'UserRequestKey key = new UserRequestKey', "addNewRequest")]),
    ("AS-07", "static-observed", "Gemini shell DTO 明确 command/description/directory/shell/interactive/timeoutMillis；tool 描述声明 PTY 合并 stdout/stderr，区别于 DevEco 的 UI 文本抓取。", [
        (GEMINI + "com/google/aiplugin/agents/tools/execute/RunShellCommandArgs.java", 'private final String command;', "DTO fields"),
        (GEMINI + "com/google/aiplugin/agents/tools/execute/RunShellCommandTool.java", 'public ToolResult getToolResult()', "getToolResult")]),
    ("AS-08", "static-observed", "Gemini 第三方后端有注册和客户端工厂代码；local 后端包含 Ollama/LM Studio/OpenAI-compatible/Gemma 组件，具体本机可用模型和 feature flags 未运行确认。", [
        ("resources/gemini/META-INF/third-party-backends.xml", 'AnthropicChatModelProvider', "registration"),
        (GEMINI + "com/android/studio/ml/backends/openai/OpenAiChatModelProvider.java", 'public static final String PROVIDER_CLASS', "provider"),
        ("resources/gemini/META-INF/local-backends.xml", 'LocalChatModelProvider', "registration")]),
    ("AS-09", "static-observed", "Gemini Compose 截图到代码与 Screenshot Test 是独立 agent/prompt 组合；设备操作、Gradle 构建、Compose 预览由专用工具提供，不是模型本身完成。", [
        (GEMINI + "com/android/studio/ml/designer/compose/preview/agents/ScreenshotToCodeAgent.java", 'getDisplayText$aiplugin_android()', "getDisplayText"),
        (GEMINI + "com/android/studio/ml/designer/compose/preview/agents/GenerateScreenshotTestAgent.java", 'public final class GenerateScreenshotTestAgent', "agent"),
        ("resources/gemini/META-INF/aiplugin-android-gradle.xml", 'GradleToolsProviderV2', "tools registration")]),
    ("WN-01", "inferred-design", "WorkNode 应沿用现有 SDK 工具循环、run/session、权限桥、修改回滚与 external codegraph-mcp，只增加设备/性能产物引用和工具适配。", []),
    ("U-01", "unknown", "华为/Google 云模型权重、服务端检索/调度、账户配额和正式开放 API 不在本地发行包；未执行或仿冒其私有认证。", []),
    ("U-02", "unknown", "本轮没有登录、打开 IDE UI、连接设备或请求云模型，故模型可用性、默认开关和运行时行为未实测。", []),
    ("U-03", "unknown", "CodeGenie 本地语义索引 JNI 的完整过滤与增量规则，以及 Gemini v2 全部 coroutine 路径尚未完全还原；CFR 伪源码有结构化失败处，重点分支用 javap 交叉核对。", []),
]


def build():
    artifact_paths = {
        "codegenie-infrastructure": "D:/ProgramData/DevEco Studio/plugins/codegenie-plugin/lib/codegenie-infrastructure-26.0.0.851.jar",
        "codechat": "D:/ProgramData/DevEco Studio/plugins/codegenie-plugin/lib/CodeChat.jar",
        "gemini": "D:/ProgramData/Android Studio/plugins/gemini/lib/aiplugin.jar",
        "qaagent": "D:/ProgramData/DevEco Studio/plugins/codegenie-plugin/lib/qaagent-2.0.3.2-SNAPSHOT.jar",
        "rag-core": "D:/ProgramData/DevEco Studio/plugins/codegenie-plugin/lib/rag-core-26.0.0.851.jar",
        "codegenie-completion": "D:/ProgramData/DevEco Studio/plugins/codegenie-plugin/lib/codegenie-completion.jar",
        "codegenie-page": "D:/ProgramData/DevEco Studio/plugins/codegenie-plugin/lib/codegenie-page-generation.jar",
    }
    artifacts, sources = [], []
    for group, path in artifact_paths.items():
        file = Path(path)
        artifacts.append(dict(group=group, path=path, bytes=file.stat().st_size, sha256=sha(file.read_bytes())))
        with zipfile.ZipFile(file) as archive:
            names = archive.namelist()
            for source in sorted((ROOT / "decompiled" / group).rglob("*.java")):
                stem = source.relative_to(ROOT / "decompiled" / group).as_posix()[:-5]
                matches = [n for n in names if n == stem + ".class" or (n.startswith(stem + "$") and n.endswith(".class"))]
                if not matches:
                    raise ValueError(f"Source without matching bytecode: {source}")
                sources.append(dict(path=source.relative_to(ROOT).as_posix(), bytes=source.stat().st_size,
                                    sha256=sha(source.read_bytes()), artifact_group=group,
                                    bytecode=[dict(member=n, bytes=len(archive.read(n)), sha256=sha(archive.read(n))) for n in matches]))
    javap = [dict(path=p.relative_to(ROOT).as_posix(), bytes=p.stat().st_size, sha256=sha(p.read_bytes()))
             for p in sorted((ROOT / "evidence").glob("*.javap.txt"))]
    cfr = Path("E:/tools/rea-linux/downloads/cfr-0.152.jar")
    write("analysis-manifest.json", dict(
        date="2026-10-17", analysis="static-only", tool=dict(name="CFR", version="0.152", path=str(cfr), sha256=sha(cfr.read_bytes())),
        javap_tool="WSL OpenJDK 21.0.12.1+1 javap -p -c -s", artifacts=artifacts,
        source_count=len(sources), selected_class_count=sum(len(s["bytecode"]) for s in sources), sources=sources, javap=javap,
        limitations=["Java archive inventory is REA evidence; CFR and javap are supplemental offline JVM decompilation/bytecode evidence.",
                     "Recovered Java is pseudocode, not original source; Kotlin coroutine decompilation is incomplete in marked blocks."]))
    write("feature-evidence.json", dict(
        date="2026-10-17", scope="Installed DevEco CodeGenie and Android Studio Gemini; no IDE/runtime/cloud execution",
        rea_parents={"codechat":"ev_df9cf00da006f288c90a47ba110c9ca55b008942f5cb5a24973f6d11ce4b1fc2",
                     "infrastructure":"ev_74a26507e0846cdcd22abb761a50141a1ba7fa346366942acf1ce0653e63adbb",
                     "gemini":"ev_fe8c8d6ed7e367f7e9f8c0f5db0b5373a21013078e1d90d72f2ecd6784cafd77",
                     "codegenie_frontend":"ev_b9cb6f392b8335647d977ad0b629dbf742d9e2d3cf0ffde2c8db7c3650781b56"},
        claims=[dict(id=i, state=s, finding=f, references=[reference(*r) for r in rs]) for i,s,f,rs in CLAIMS]))
    print(json.dumps(dict(sources=len(sources), selected_bytecode_classes=sum(len(s["bytecode"]) for s in sources), claims=len(CLAIMS)), ensure_ascii=False))


if __name__ == "__main__":
    build()
