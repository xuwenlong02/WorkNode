/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONArray
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.fasterxml.jackson.core.JsonProcessingException
 *  com.fasterxml.jackson.databind.JsonNode
 *  com.fasterxml.jackson.databind.ObjectMapper
 *  com.fasterxml.jackson.databind.SerializationFeature
 *  com.fasterxml.jackson.databind.node.ArrayNode
 *  com.fasterxml.jackson.databind.node.JsonNodeFactory
 *  com.fasterxml.jackson.databind.node.ObjectNode
 *  com.google.gson.JsonElement
 *  com.google.gson.JsonObject
 *  com.google.gson.JsonSyntaxException
 *  com.huawei.codegenie.common.deveco.login.TokenManager
 *  com.huawei.codegenie.common.deveco.trace.ModifiedFile
 *  com.huawei.codegenie.common.deveco.trace.TraceUtils
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.common.util.VersionUtil
 *  com.huawei.codegenie.infrastructure.llm.LLMService
 *  com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse
 *  com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext
 *  com.huawei.deveco.projectmodel.ohos.model.ModuleModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModel
 *  com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosAbility
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosModuleModel
 *  com.huawei.deveco.projectmodel.ohos.model.impl.OhosWidget
 *  com.huawei.deveco.projectmodel.ohos.util.AbilityType
 *  com.huawei.hvigor.client.protocol.HvigorCliOptions
 *  com.intellij.notification.NotificationType
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.application.PathManager
 *  com.intellij.openapi.command.WriteCommandAction
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  com.intellij.openapi.vfs.LocalFileSystem
 *  com.intellij.openapi.vfs.VirtualFile
 *  com.intellij.psi.PsiElement
 *  com.intellij.psi.PsiFile
 *  com.intellij.psi.PsiManager
 *  com.intellij.psi.codeStyle.CodeStyleManager
 *  com.intellij.util.IncorrectOperationException
 *  com.intellij.util.messages.MessageBus
 *  dev.langchain4j.agent.tool.ToolSpecification
 *  dev.langchain4j.data.message.ChatMessage
 *  dev.langchain4j.data.message.ChatMessageDeserializer
 *  dev.langchain4j.data.message.ChatMessageSerializer
 *  lombok.Generated
 *  org.apache.commons.cli.CommandLine
 *  org.apache.commons.cli.DefaultParser
 *  org.apache.commons.cli.Option
 *  org.apache.commons.cli.ParseException
 *  org.apache.commons.io.FileUtils
 *  org.apache.commons.lang3.ObjectUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.apache.commons.lang3.tuple.ImmutablePair
 *  org.apache.commons.lang3.tuple.Pair
 *  org.apache.commons.lang3.tuple.Triple
 *  org.jetbrains.annotations.NotNull
 *  org.json.JSONArray
 *  org.json.JSONException
 *  org.json.JSONObject
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.harmony.page.core;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONArray;
import com.alibaba.fastjson2.JSONWriter;
import com.fasterxml.jackson.core.JsonProcessingException;
import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import com.fasterxml.jackson.databind.node.ArrayNode;
import com.fasterxml.jackson.databind.node.JsonNodeFactory;
import com.fasterxml.jackson.databind.node.ObjectNode;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonSyntaxException;
import com.huawei.codegenie.common.deveco.login.TokenManager;
import com.huawei.codegenie.common.deveco.trace.ModifiedFile;
import com.huawei.codegenie.common.deveco.trace.TraceUtils;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.common.util.VersionUtil;
import com.huawei.codegenie.harmony.page.communication.client.AskSocketClient;
import com.huawei.codegenie.harmony.page.communication.model.AtomicService;
import com.huawei.codegenie.harmony.page.communication.model.CodeCopilot;
import com.huawei.codegenie.harmony.page.communication.model.CodeFile;
import com.huawei.codegenie.harmony.page.communication.model.PageGeneration;
import com.huawei.codegenie.harmony.page.communication.model.PageGenerationStopParam;
import com.huawei.codegenie.harmony.page.communication.model.PageResource;
import com.huawei.codegenie.harmony.page.communication.model.PageSaveInfo;
import com.huawei.codegenie.harmony.page.communication.model.QuestInfo;
import com.huawei.codegenie.harmony.page.communication.model.StoreGeneratedFilesParam;
import com.huawei.codegenie.harmony.page.communication.model.ThirdLLMResponse;
import com.huawei.codegenie.harmony.page.communication.model.ThirdMessageContext;
import com.huawei.codegenie.harmony.page.communication.model.UserAsk;
import com.huawei.codegenie.harmony.page.communication.request.AskSocketResponse;
import com.huawei.codegenie.harmony.page.communication.request.AskSocketResponseResult;
import com.huawei.codegenie.harmony.page.communication.request.AssistantAskDotFeedbackRequest;
import com.huawei.codegenie.harmony.page.communication.request.CodeCopilotResponse;
import com.huawei.codegenie.harmony.page.communication.request.FinalAskResponseResult;
import com.huawei.codegenie.harmony.page.communication.request.RequestParam;
import com.huawei.codegenie.harmony.page.communication.request.WSResponseParam;
import com.huawei.codegenie.harmony.page.core.HarmonyPageManager;
import com.huawei.codegenie.harmony.page.core.HarmonyPageSDKService;
import com.huawei.codegenie.harmony.page.core.exception.PreviewInterruptedException;
import com.huawei.codegenie.harmony.page.jcef.ArkJcefManager;
import com.huawei.codegenie.harmony.page.model.DaemonPageInfo;
import com.huawei.codegenie.harmony.page.model.JsonSchemaElementDeserializer;
import com.huawei.codegenie.harmony.page.model.MaxSizeHashMap;
import com.huawei.codegenie.harmony.page.model.RequestType;
import com.huawei.codegenie.harmony.page.model.TaskStatus;
import com.huawei.codegenie.harmony.page.preview.DaemonCatchUtil;
import com.huawei.codegenie.harmony.page.preview.HvigorConnection;
import com.huawei.codegenie.harmony.page.preview.PreviewException;
import com.huawei.codegenie.harmony.page.preview.PreviewService;
import com.huawei.codegenie.harmony.page.preview.previewertab.PreviewerVirtualFileService;
import com.huawei.codegenie.harmony.page.trace.TraceAiAskFeedback;
import com.huawei.codegenie.harmony.page.trace.TraceAiMetaServicePageApplyRate;
import com.huawei.codegenie.harmony.page.trace.TraceAiMetaServicePagePreview;
import com.huawei.codegenie.harmony.page.trace.TraceAiMetaServicePageRequest;
import com.huawei.codegenie.harmony.page.util.AccessServiceUtil;
import com.huawei.codegenie.harmony.page.util.FileUtil;
import com.huawei.codegenie.harmony.page.util.GsonUtils;
import com.huawei.codegenie.harmony.page.util.ImageCompressor;
import com.huawei.codegenie.harmony.page.util.NotificationUtil;
import com.huawei.codegenie.harmony.page.util.ProjectUtil;
import com.huawei.codegenie.harmony.page.util.RequestUtil;
import com.huawei.codegenie.harmony.page.util.ResetPreviewProjectListener;
import com.huawei.codegenie.harmony.page.util.i18n.HarmonyPageBundle;
import com.huawei.codegenie.infrastructure.llm.LLMService;
import com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext;
import com.huawei.deveco.projectmodel.ohos.model.ModuleModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModel;
import com.huawei.deveco.projectmodel.ohos.model.ProjectModelManager;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosAbility;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosModuleModel;
import com.huawei.deveco.projectmodel.ohos.model.impl.OhosWidget;
import com.huawei.deveco.projectmodel.ohos.util.AbilityType;
import com.huawei.hvigor.client.protocol.HvigorCliOptions;
import com.intellij.notification.NotificationType;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.application.PathManager;
import com.intellij.openapi.command.WriteCommandAction;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import com.intellij.openapi.vfs.LocalFileSystem;
import com.intellij.openapi.vfs.VirtualFile;
import com.intellij.psi.PsiElement;
import com.intellij.psi.PsiFile;
import com.intellij.psi.PsiManager;
import com.intellij.psi.codeStyle.CodeStyleManager;
import com.intellij.util.IncorrectOperationException;
import com.intellij.util.messages.MessageBus;
import dev.langchain4j.agent.tool.ToolSpecification;
import dev.langchain4j.data.message.ChatMessage;
import dev.langchain4j.data.message.ChatMessageDeserializer;
import dev.langchain4j.data.message.ChatMessageSerializer;
import java.io.File;
import java.io.IOException;
import java.lang.reflect.Array;
import java.nio.file.Files;
import java.nio.file.LinkOption;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;
import java.nio.file.attribute.FileAttribute;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Objects;
import java.util.Optional;
import java.util.Stack;
import java.util.Timer;
import java.util.TimerTask;
import java.util.UUID;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.concurrent.LinkedBlockingQueue;
import java.util.concurrent.ThreadPoolExecutor;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.TimeoutException;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicLong;
import javax.swing.JComponent;
import lombok.Generated;
import org.apache.commons.cli.CommandLine;
import org.apache.commons.cli.DefaultParser;
import org.apache.commons.cli.Option;
import org.apache.commons.cli.ParseException;
import org.apache.commons.io.FileUtils;
import org.apache.commons.lang3.ObjectUtils;
import org.apache.commons.lang3.StringUtils;
import org.apache.commons.lang3.tuple.ImmutablePair;
import org.apache.commons.lang3.tuple.Pair;
import org.apache.commons.lang3.tuple.Triple;
import org.jetbrains.annotations.NotNull;
import org.json.JSONException;
import org.json.JSONObject;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class HarmonyPageManagerImpl
implements HarmonyPageManager {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(HarmonyPageManagerImpl.class);
    public static final float ACCEPTANCE_RATE_SUCCESS = 1.0f;
    public static final float ACCEPTANCE_RATE_FAILURE = 0.0f;
    private static final int ANSWER_TIME_OUT = 60000;
    private static final String ANALYZE_MODE_PREFIX = "--analyze=";
    private static final String NON_OPTION_ARGUMENTS_KEY = "_";
    private static final String NEGATIVE_PREFIX = "no-";
    private static final String SPACE = " ";
    private static final long TIMEOUT = 60L;
    private static final long INIT_COMPILE_WAIT_TIME = 3000L;
    private static final String GENERATED_PAGE_NAME = "generated";
    private static final String RISK_CONTROL_ERROR_CODE = "5072";
    private static final double HISTORY_MIN_SIZE = 0.5;
    private static final int HISTORY_MAX_LONG_EDGE = 100;
    private static final int HISTORY_MAX_INIT_QUALITY = 30;
    private static volatile int instanceCount = 0;
    private final Project project;
    private boolean isStop = false;
    private PreviewService previewService;
    private JComponent panel;
    private Path previewProjectPath;
    private final Path previewRootProjectPath = Path.of(PathManager.getTempPath(), new String[0]).resolve(HarmonyPageBundle.message("page.preview.dir.name", new Object[0]));
    private final Path previewProjectTempPath = PluginInfoUtils.getPluginPath().resolve("previewProjectTemplate");
    private String interactionId = this.getNewInteractionId();
    private volatile LLMService thirdLlmService = null;
    private volatile String modelName = "";
    private com.alibaba.fastjson2.JSONObject context = new com.alibaba.fastjson2.JSONObject();
    private AskSocketClient socketClient = null;
    private LinkedHashMap<String, AskSocketResponse> cache = new LinkedHashMap();
    private LinkedHashMap<String, Long> requestTime = new LinkedHashMap();
    private String userQuery;
    private boolean isImageQuery;
    private AtomicLong activeTime = new AtomicLong();
    private AtomicBoolean isConversationDone = new AtomicBoolean(true);
    private final HashMap<String, ArrayList<AtomicService>> pageResponses = new MaxSizeHashMap<String, ArrayList<AtomicService>>(128);
    private final HashMap<String, ArrayList<PageResource>> resourcesCache = new MaxSizeHashMap<String, ArrayList<PageResource>>(128);
    private ExecutorService generatePageExecutorService;
    private Future<?> generatePageTask;
    private ExecutorService initPageExecutorService;
    private Future<?> initPageTask;
    private Timer timer = new Timer();
    private AtomicBoolean shouldRetryPreviewCommand = new AtomicBoolean(true);
    private String lastSessionId = "";
    private TimerTask curTimeTask;
    private volatile int hotReloadCompileTaskStatus;
    private volatile String initCompileTaskErrorMessage;
    private volatile int requestType = RequestType.NATURAL_LANGUAGE.getValue();
    private volatile boolean isLightMode = true;
    private volatile boolean isFirstTimeReview = true;

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public HarmonyPageManagerImpl(Project project) {
        this.project = project;
        Class<HarmonyPageManagerImpl> clazz = HarmonyPageManagerImpl.class;
        synchronized (HarmonyPageManagerImpl.class) {
            ++instanceCount;
            // ** MonitorExit[var2_2] (shouldn't be in output)
            this.previewProjectPath = Path.of(PathManager.getTempPath(), new String[0]).resolve(HarmonyPageBundle.message("page.preview.dir.name", new Object[0])).resolve(project.getLocationHash());
            log.info("create preview project: {}", (Object)project.getLocationHash());
            ApplicationManager.getApplication().executeOnPooledThread(this::initPreviewService);
            return;
        }
    }

    @Override
    public void resetHarmonyPageGenerationSocketClient() {
        this.interactionId = this.getNewInteractionId();
        this.thirdLlmService = null;
        this.modelName = "";
        this.requestType = RequestType.NATURAL_LANGUAGE.getValue();
        this.isLightMode = true;
        this.isFirstTimeReview = true;
        this.cache = new LinkedHashMap();
        if (this.previewService != null) {
            this.previewService.setSuccessSessionIds(new Stack<String>());
        }
    }

    private String getNewInteractionId() {
        return "uuid-" + String.valueOf(UUID.randomUUID());
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void initModel(String modelName) {
        if (StringUtils.isEmpty((CharSequence)modelName)) {
            this.modelName = "";
            this.thirdLlmService = null;
            return;
        }
        if (this.thirdLlmService == null) {
            HarmonyPageManagerImpl harmonyPageManagerImpl = this;
            synchronized (harmonyPageManagerImpl) {
                if (this.thirdLlmService == null) {
                    this.modelName = modelName;
                    this.thirdLlmService = new LLMService(modelName);
                }
            }
        }
    }

    @Override
    public void request(@NotNull String data, String modelName) {
        if (data == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(0);
        }
        this.activeTime.set(System.currentTimeMillis());
        this.isConversationDone.set(false);
        this.shouldRetryPreviewCommand.set(true);
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            String sessionId = UUID.randomUUID().toString();
            log.info("[HarmonyPage] request sessionId: {}", (Object)sessionId);
            this.lastSessionId = sessionId;
            this.initModel(modelName);
            this.initAskSocketClient(true);
            if (this.socketClient == null || !this.socketClient.isOpen()) {
                log.error("request failed because socket client is null or closed");
                return;
            }
            RequestParam requestParam = AccessServiceUtil.buildPageServiceParam(this.project, data, sessionId, this.interactionId, this.context);
            if (!requestParam.getData().getImageQuery().isEmpty()) {
                try {
                    String oldImageQuery = requestParam.getData().getImageQuery();
                    String compressedImage = ImageCompressor.compressImage(requestParam.getData().getImageQuery(), 1.0, 3000, 90);
                    requestParam.getData().setImageQuery(compressedImage);
                    this.sendCompressImage(compressedImage, oldImageQuery);
                }
                catch (IOException e) {
                    log.error("compressImage failed: {}", (Object)e.getMessage());
                }
            }
            Class<HarmonyPageManagerImpl> clazz = HarmonyPageManagerImpl.class;
            synchronized (HarmonyPageManagerImpl.class) {
                UserAsk userAsk = (UserAsk)GsonUtils.INSTANCE.getGson().fromJson(data, UserAsk.class);
                this.userQuery = userAsk.getQuery();
                boolean bl = this.isImageQuery = !requestParam.getData().getImageQuery().isEmpty();
                if (this.isImageQuery && this.requestType == RequestType.NATURAL_LANGUAGE.getValue()) {
                    this.requestType = RequestType.IMAGE_QUERY.getValue();
                }
                this.socketClient.send(JSON.toJSONString((Object)requestParam));
                this.requestTime.put(sessionId, System.currentTimeMillis());
                // ** MonitorExit[var5_5] (shouldn't be in output)
                return;
            }
        });
        this.setTimerTask();
        PreviewerVirtualFileService.getInstance(this.project).tryToSendLoadingFlag();
    }

    private void sendCompressImage(String imageQuery, String oldImageQuery) {
        try {
            String compressedImage = ImageCompressor.compressImage(imageQuery, 0.5, 100, 30);
            ArkJcefManager.getInstance(this.project).executeJavaScript(StringUtils.isEmpty((CharSequence)compressedImage) ? oldImageQuery : compressedImage, "sendCompressedImageContent");
        }
        catch (IOException e) {
            log.error("compress Image failed: {}", (Object)e.getMessage());
        }
    }

    private void setTimerTask() {
        if (this.timer != null) {
            this.timer.cancel();
        }
        this.timer = new Timer();
        this.curTimeTask = new TimerTask(){

            @Override
            public void run() {
                if (HarmonyPageManagerImpl.this.isConversationDone.get()) {
                    log.info("timer task end due to conversation done.");
                    this.cancel();
                    return;
                }
                if (System.currentTimeMillis() - HarmonyPageManagerImpl.this.activeTime.get() >= 60000L) {
                    log.warn("timer task end due to timeout");
                    HarmonyPageManagerImpl.this.handleTimeout();
                    this.cancel();
                }
            }
        };
        this.timer.schedule(this.curTimeTask, 60000L, 60000L);
    }

    private void handleTimeout() {
        ArkJcefManager.getInstance(this.project).executeJavaScript("connect websocket error", "connectFailed");
        Stack<Object> successSessionIds = new Stack();
        if (this.previewService != null) {
            successSessionIds = this.previewService.getSuccessSessionIds();
        }
        PageGenerationStopParam stopParam = new PageGenerationStopParam();
        stopParam.setSessionId(successSessionIds.isEmpty() ? "" : (String)successSessionIds.peek());
        this.stop();
        this.traceTimeOutMessage();
        if (this.socketClient != null) {
            this.socketClient.interrupt();
            this.socketClient.setConnecting(false);
            this.socketClient.onError(new TimeoutException("websocket connect timeout"));
        }
    }

    static int calCodeLines(ArrayList<AtomicService> metaServicePageResponse) {
        int totalLines = 0;
        for (AtomicService atomicService : metaServicePageResponse) {
            JSONArray codeFiles = atomicService.getCodeFiles();
            for (int i = 0; i < codeFiles.size(); ++i) {
                String codeFilesString = codeFiles.getString(i);
                CodeFile codeFile = (CodeFile)GsonUtils.INSTANCE.getGson().fromJson(codeFilesString, CodeFile.class);
                int codeLines = codeFile.calcCodeLines();
                totalLines += codeLines;
            }
        }
        return totalLines;
    }

    private void genPage(AskSocketResponse askSocketResponse) {
        log.info("execute genPage start");
        String data = askSocketResponse.getResult();
        this.isStop = false;
        TraceAiMetaServicePageRequest pageRequest = new TraceAiMetaServicePageRequest(this.project);
        String sessionId = askSocketResponse.getSessionId();
        String requestId = askSocketResponse.getInteractionId();
        pageRequest.setSessionId(sessionId);
        pageRequest.setAnswer(JSON.toJSONString((Object)askSocketResponse, (JSONWriter.Feature[])new JSONWriter.Feature[]{JSONWriter.Feature.LargeObject}));
        pageRequest.setRequestId(requestId);
        pageRequest.setQuery(this.userQuery);
        pageRequest.setInteractionId(this.interactionId);
        pageRequest.setImageQuery(this.isImageQuery);
        pageRequest.setModelId(this.modelName);
        long startTimes = this.requestTime.get(sessionId);
        pageRequest.setElapsed(System.currentTimeMillis() - startTimes);
        try {
            AskSocketResponseResult askSocketResponseResult = (AskSocketResponseResult)GsonUtils.INSTANCE.getGson().fromJson(data, AskSocketResponseResult.class);
            if (this.isStop) {
                return;
            }
            pageRequest.setSuccess(true);
            pageRequest.setStatData(askSocketResponseResult.getStatData());
            ArrayList<AtomicService> metaServicePageResponse = askSocketResponseResult.getAtomicService();
            ArrayList<PageResource> pageResources = askSocketResponseResult.getResources();
            String sessionKey = RequestUtil.getSessionKey(sessionId);
            this.pageResponses.put(sessionKey, metaServicePageResponse);
            this.resourcesCache.put(sessionKey, pageResources);
            pageRequest.setCodeLines(HarmonyPageManagerImpl.calCodeLines(metaServicePageResponse));
            this.showPageResult(metaServicePageResponse, requestId, pageResources, sessionId);
            if (this.hotReloadCompileTaskStatus == TaskStatus.FAILED.getStatus()) {
                throw new PreviewException(this.initCompileTaskErrorMessage);
            }
        }
        catch (Exception exception) {
            log.warn("meta service request failed: {}", (Object)exception.getMessage());
            pageRequest.setSuccess(false);
            pageRequest.setMessage("Request failed.");
            String errorMsg = StringUtils.isNotEmpty((CharSequence)exception.getMessage()) ? exception.getMessage().replace("com.huawei.codegenie.harmony.page.preview.PreviewException: ", "") : "preview failed";
            this.sendToCef(sessionId, requestId, errorMsg);
        }
        com.huawei.codegenie.harmony.page.trace.TraceUtils.traceMeteServicePageRequest(pageRequest);
    }

    private void executeGeneratePage(AskSocketResponse askSocketResponse) {
        PreviewerVirtualFileService instance = PreviewerVirtualFileService.getInstance(this.project);
        ApplicationManager.getApplication().invokeLater(instance::openFilePreviewerVirtualFile);
        this.cancelGeneratePageTask();
        if (this.generatePageExecutorService == null) {
            this.generatePageExecutorService = new ThreadPoolExecutor(1, 1, 60L, TimeUnit.SECONDS, new LinkedBlockingQueue<Runnable>(1), Executors.defaultThreadFactory(), new ThreadPoolExecutor.DiscardOldestPolicy());
        }
        this.generatePageTask = this.generatePageExecutorService.submit(() -> this.genPage(askSocketResponse));
    }

    @Override
    public void executeInitPage() {
        this.cancelInitPageTask();
        if (this.initPageExecutorService == null) {
            this.initPageExecutorService = new ThreadPoolExecutor(1, 1, 60L, TimeUnit.SECONDS, new LinkedBlockingQueue<Runnable>(1), Executors.defaultThreadFactory(), new ThreadPoolExecutor.DiscardOldestPolicy());
        }
        this.initPageTask = this.initPageExecutorService.submit(() -> {
            Optional<DaemonPageInfo> newIdleDaemonInfo = this.initCompile();
            if (newIdleDaemonInfo.isEmpty()) {
                log.warn("[InitPage] init compile task failed : {}", (Object)this.initCompileTaskErrorMessage);
                return;
            }
            DaemonPageInfo info = newIdleDaemonInfo.get();
            HvigorConnection hvigorConnection = HvigorConnection.getInstance(this.project);
            hvigorConnection.runHvigorConnection(info);
            hvigorConnection.on("connect_error", args -> hvigorConnection.disconnect());
            hvigorConnection.on("WatchResult", args -> {
                log.warn("WatchResult: {}", args);
                log.warn("open projectId: {}, previewService.isShouldPreview(): {}", (Object)this.project.getLocationHash(), (Object)this.previewService.isShouldPreview());
                if (this.previewService.isShouldPreview()) {
                    this.previewService.stopOld();
                    this.previewService.preview(HarmonyPageManager.getInstance(this.project).getLastSessionId(), this.isLightMode);
                }
            });
            hvigorConnection.connect();
            List<String> commondList = this.previewService.getProcessBuilder();
            JSONObject jsonObject = HarmonyPageManagerImpl.parser(commondList);
            try {
                String paramStr = String.join((CharSequence)SPACE, commondList);
                jsonObject.put("COMPLETE_COMMAND", (Object)paramStr);
            }
            catch (JSONException e) {
                log.warn(String.format(Locale.ROOT, "add complete command failed for reason: %s", e.getMessage()));
            }
            hvigorConnection.emit("CommonBuild", jsonObject);
            this.hotReloadCompileTaskStatus = TaskStatus.SUCCESS.getStatus();
        });
    }

    private Optional<DaemonPageInfo> initCompile() {
        try {
            this.hotReloadCompileTaskStatus = TaskStatus.INIT.getStatus();
            this.initCompileTaskErrorMessage = "";
            DaemonCatchUtil daemonCatchUtil = new DaemonCatchUtil();
            this.previewService.stopDaemonProcess(60L);
            this.previewService.sync(false);
            this.previewService.compile();
            Optional<DaemonPageInfo> newIdleDaemonInfo = daemonCatchUtil.findAllProjectDaemonForProject(this.previewProjectPath).findFirst();
            if (newIdleDaemonInfo.isEmpty()) {
                log.warn("[InitPage] No Idle daemon can be found");
                throw new PreviewException("> hvigor Create hvigor server failed. No Idle daemon can be found.");
            }
            return newIdleDaemonInfo;
        }
        catch (PreviewException e) {
            log.warn("[InitPage] hot reload compile task failed");
            this.hotReloadCompileTaskStatus = TaskStatus.FAILED.getStatus();
            this.initCompileTaskErrorMessage = e.getMessage();
        }
        catch (PreviewInterruptedException e) {
            log.warn("[InitPage] hot reload compile task is interrupted");
            this.hotReloadCompileTaskStatus = TaskStatus.FAILED.getStatus();
            this.initCompileTaskErrorMessage = "Interrupted";
        }
        return Optional.empty();
    }

    private static JSONObject parser(List<String> params) {
        List<String> noAnalyzeModeList = params.stream().filter(mode -> !mode.startsWith(ANALYZE_MODE_PREFIX)).toList();
        CommandLine cli = null;
        try {
            cli = new DefaultParser().parse(HvigorCliOptions.OPTS, noAnalyzeModeList.toArray(new String[0]));
        }
        catch (ParseException e) {
            log.warn(e.getMessage());
        }
        JSONObject result = new JSONObject();
        if (cli == null) {
            return result;
        }
        String[] args = cli.getArgs();
        org.json.JSONArray array = new org.json.JSONArray();
        for (String arg : args) {
            array.put((Object)arg);
        }
        List<String> analyzeModeList = params.stream().filter(mode -> mode.startsWith(ANALYZE_MODE_PREFIX)).toList();
        for (String analyzeMode : analyzeModeList) {
            array.put((Object)analyzeMode);
        }
        try {
            result.put(NON_OPTION_ARGUMENTS_KEY, (Object)array);
            Option[] options = cli.getOptions();
            HarmonyPageManagerImpl.parserOptions(options, result);
        }
        catch (JSONException e) {
            log.warn(e.getMessage());
        }
        return result;
    }

    private static void parserOptions(Option[] options, JSONObject result) throws JSONException {
        for (Option option : options) {
            String camelCaseLongOpt = HarmonyPageManagerImpl.toCamelCase(option.getLongOpt());
            if (option.getType() == null) {
                log.warn("Wrong option type: " + String.valueOf(option));
                continue;
            }
            if (option.getType().equals(Array.class)) {
                org.json.JSONArray value;
                if (result.has(camelCaseLongOpt) && result.get(camelCaseLongOpt) instanceof org.json.JSONArray) {
                    value = (org.json.JSONArray)result.get(camelCaseLongOpt);
                    value.put((Object)option.getValue());
                    continue;
                }
                value = new org.json.JSONArray();
                value.put((Object)option.getValue());
                result.put(camelCaseLongOpt, (Object)value);
                continue;
            }
            if (option.getType().equals(Boolean.TYPE)) {
                if (option.getLongOpt().startsWith(NEGATIVE_PREFIX)) {
                    result.put(HarmonyPageManagerImpl.toCamelCase(option.getLongOpt().substring(NEGATIVE_PREFIX.length())), false);
                    continue;
                }
                result.put(camelCaseLongOpt, true);
                continue;
            }
            result.put(camelCaseLongOpt, (Object)option.getValue());
        }
    }

    private static String toCamelCase(String str) {
        Optional<String> camelCaseKey = Arrays.stream(str.split("-")).reduce((string, word) -> string + word.substring(0, 1).toUpperCase(Locale.ROOT) + word.substring(1));
        return camelCaseKey.orElse(str);
    }

    private void sendToCef(String sessionId, String requestId, String errorMsg) {
        if (this.isStop) {
            return;
        }
        ArkJcefManager.getInstance(this.project).executeJavaScript(errorMsg, "previewFailed");
        TraceAiMetaServicePagePreview traceAiMetaServicePagePreview = new TraceAiMetaServicePagePreview(this.project);
        traceAiMetaServicePagePreview.setRequestId(requestId);
        traceAiMetaServicePagePreview.setSessionId(sessionId);
        traceAiMetaServicePagePreview.setSuccess(false);
        traceAiMetaServicePagePreview.setMessage("preview failed");
        com.huawei.codegenie.harmony.page.trace.TraceUtils.traceAiMetaServicePagePreview(traceAiMetaServicePagePreview);
    }

    private void showPageResult(ArrayList<AtomicService> pageResponse, String requestId, ArrayList<PageResource> pageResources, String sessionId) {
        TraceAiMetaServicePagePreview traceAiMetaServicePagePreview = new TraceAiMetaServicePagePreview(this.project);
        traceAiMetaServicePagePreview.setRequestId(requestId);
        traceAiMetaServicePagePreview.setSessionId(sessionId);
        if (!this.isStop) {
            this.doPreview(requestId, pageResponse, pageResources, traceAiMetaServicePagePreview);
            com.huawei.codegenie.harmony.page.trace.TraceUtils.traceAiMetaServicePagePreview(traceAiMetaServicePagePreview);
        }
    }

    private void doPreview(String requestId, ArrayList<AtomicService> metaServicePageResponse, ArrayList<PageResource> pageResources, TraceAiMetaServicePagePreview traceAiMetaServicePagePreview) {
        this.initPreviewService();
        if (Objects.isNull(this.previewService)) {
            traceAiMetaServicePagePreview.setSuccess(false);
            traceAiMetaServicePagePreview.setMessage(HarmonyPageBundle.message("preview.server.unavailable", new Object[0]));
            NotificationUtil.sendNotification(HarmonyPageBundle.message("preview.server.unavailable", new Object[0]), NotificationType.ERROR, this.project);
            return;
        }
        if (this.hotReloadCompileTaskStatus == TaskStatus.INIT.getStatus()) {
            try {
                Thread.sleep(3000L);
            }
            catch (InterruptedException e) {
                log.warn("[Preview] wait init compile task end failed: {}", (Object)e.getMessage());
            }
        }
        StoreGeneratedFilesParam storeGeneratedFilesParam = StoreGeneratedFilesParam.builder().response(metaServicePageResponse).requestId(requestId).pageResources(pageResources).previewProjectPath(this.previewProjectPath).project(this.project).isFirstTimeReview(this.isFirstTimeReview).build();
        FileUtil.storeGeneratedFiles(storeGeneratedFilesParam);
        this.isFirstTimeReview = false;
        if (this.checkGeneratePageTaskCancelled()) {
            return;
        }
        traceAiMetaServicePagePreview.setSuccess(true);
        log.warn("storeGeneratedFiles");
        this.previewService.setShouldPreview(true);
    }

    private void initPreviewService() {
        if (Objects.nonNull(this.previewService)) {
            return;
        }
        Optional.ofNullable(PluginInfoUtils.getPluginPath()).ifPresent(path -> {
            try {
                this.previewService = PreviewService.getInstance(this.project);
                this.previewService.init(this.previewProjectPath.toString());
            }
            catch (PreviewException previewException) {
                this.previewService = null;
                log.warn("init PreviewService failed: {}", (Object)previewException.getMessage());
            }
        });
    }

    private void initAskSocketClient(boolean reset) {
        if (TokenManager.getInstance().isExpired() && !TokenManager.getInstance().refreshAuthInfoByToken(this.project)) {
            log.error("login access token expired");
            return;
        }
        if (reset && this.socketClient != null && this.socketClient.isOpen()) {
            log.info("[PageGeneration] Close old socket client");
            this.socketClient.interrupt();
            this.socketClient.setConnecting(false);
            this.socketClient.close();
        }
        if (this.thirdLlmService == null) {
            log.info("[PageGeneration] Use the default model");
            this.socketClient = VersionUtil.isInternal() ? AskSocketClient.create(HarmonyPageBundle.message("harmony.page.generation.inner.url", new Object[0])) : AskSocketClient.create(HarmonyPageBundle.message("harmony.page.generation.url", new Object[0]));
        } else {
            log.info("[PageGeneration] Use the three-party model");
            int port = HarmonyPageSDKService.getInstance(this.project).getPort();
            if (port == -1) {
                log.error("[PageGeneration] Third-party service startup failed");
                return;
            }
            this.socketClient = AskSocketClient.create(HarmonyPageBundle.message("harmony.page.generation.sdk.url", String.valueOf(HarmonyPageSDKService.getInstance(this.project).getPort()), HarmonyPageSDKService.getInstance(this.project).getSid()));
        }
        if (!this.checkConnection(reset)) {
            return;
        }
        this.socketClient.subscribe(line -> {
            this.activeTime.set(System.currentTimeMillis());
            try {
                this.handleResponse((String)line);
            }
            catch (PreviewException e) {
                log.error("--- ws receive err : ", (Throwable)e);
            }
        });
    }

    private void handleResponse(String line) {
        ArkJcefManager instance = ArkJcefManager.getInstance(this.project);
        JsonElement responseElement = (JsonElement)GsonUtils.INSTANCE.getGson().fromJson(line, JsonElement.class);
        if (!responseElement.isJsonObject()) {
            log.warn("[HandleResponse] response is invalid");
            return;
        }
        JsonObject responseJson = responseElement.getAsJsonObject();
        if (responseJson.has("errorMsg")) {
            this.isConversationDone.set(true);
            if (responseJson.has("errorCode") && RISK_CONTROL_ERROR_CODE.equals(responseJson.get("errorCode").toString())) {
                ArkJcefManager.getInstance(this.project).executeJavaScript(line, "accountAbnormal");
            } else {
                instance.executeJavaScript("", "sensitiveMessage");
            }
            return;
        }
        WSResponseParam wsResponseParam = (WSResponseParam)GsonUtils.INSTANCE.getGson().fromJson(line, WSResponseParam.class);
        CodeCopilotResponse codeCopilotResponse = wsResponseParam.getCodeCopilotResponse();
        if (Objects.isNull(codeCopilotResponse) || codeCopilotResponse.getSession() == null) {
            this.processThirdModuleMessage(line);
            return;
        }
        this.processNormalReturnMessage(codeCopilotResponse);
    }

    private void processNormalReturnMessage(CodeCopilotResponse codeCopilotResponse) {
        if (!Objects.equals(codeCopilotResponse.getSession().getSessionId(), this.lastSessionId)) {
            log.warn("this sessionid is different with last sessionid");
            return;
        }
        AskSocketResponse askSocketResponse = this.convertAskSocketResponse(codeCopilotResponse);
        if (!this.isConversationDone.get()) {
            if (codeCopilotResponse.getResult().isCode()) {
                try {
                    FinalAskResponseResult askSocketResponseResult = (FinalAskResponseResult)GsonUtils.INSTANCE.getGson().fromJson(codeCopilotResponse.getResult().getStreamingText(), FinalAskResponseResult.class);
                    askSocketResponse.setResult(com.alibaba.fastjson2.JSONObject.toJSONString((Object)askSocketResponseResult, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
                }
                catch (JsonSyntaxException e) {
                    log.warn("[HandleResponse] final result json parse error");
                }
            }
            ArkJcefManager.getInstance(this.project).executeJavaScript(GsonUtils.INSTANCE.getGson().toJson((Object)askSocketResponse), "sendCodeContent");
        }
        askSocketResponse.setResult(codeCopilotResponse.getResult().getStreamingText());
        if (askSocketResponse.isFinal() && codeCopilotResponse.getResult().isCode() && !this.isConversationDone.get()) {
            this.isConversationDone.set(true);
            this.cache.put(askSocketResponse.getSessionId(), askSocketResponse);
            this.executeGeneratePage(askSocketResponse);
        }
        if (askSocketResponse.isFinal() && !codeCopilotResponse.getResult().isCode()) {
            this.traceFinalMessage(askSocketResponse);
            this.isConversationDone.set(true);
        }
    }

    private void processThirdModuleMessage(String responseLine) {
        ThirdMessageContext thirdMessageContext = null;
        try {
            thirdMessageContext = (ThirdMessageContext)com.alibaba.fastjson2.JSONObject.parseObject((String)responseLine, ThirdMessageContext.class);
        }
        catch (JSONException e) {
            log.warn("[PageGeneration] third json parse error");
        }
        if (thirdMessageContext == null || StringUtils.isEmpty((CharSequence)thirdMessageContext.getChatId())) {
            log.warn("[PageGeneration] response is invalid");
            return;
        }
        try {
            if (this.thirdLlmService == null) {
                log.error("[PageGeneration] third llm service is null");
                return;
            }
            LLMResponse llmResponseFromThirdModel = this.thirdLlmService.chat(this.covertMessageContext(thirdMessageContext));
            ThirdLLMResponse thirdLLMResponse = ThirdLLMResponse.builder().finishReason(llmResponseFromThirdModel.getFinishReason()).aiMessage(ChatMessageSerializer.messageToJson((ChatMessage)llmResponseFromThirdModel.getAiMessage())).tokenUsage(llmResponseFromThirdModel.getTokenUsage()).messageId(llmResponseFromThirdModel.getMessageId()).chatId(llmResponseFromThirdModel.getChatId()).build();
            this.socketClient.send(com.alibaba.fastjson2.JSONObject.toJSONString((Object)thirdLLMResponse, (JSONWriter.Feature[])new JSONWriter.Feature[0]));
        }
        catch (InterruptedException | ExecutionException | TimeoutException e) {
            log.warn("[PageGeneration] three party model execution failed, {}", (Object)e.getMessage());
        }
    }

    private MessageContext covertMessageContext(ThirdMessageContext thirdMessageContext) {
        List chatMessages = ChatMessageDeserializer.messagesFromJson((String)thirdMessageContext.getMessages());
        ArrayList<ToolSpecification> toolSpecificationList = new ArrayList<ToolSpecification>();
        for (String toolStr : thirdMessageContext.getToolList()) {
            toolSpecificationList.add(JsonSchemaElementDeserializer.deserialize(toolStr));
        }
        return MessageContext.builder().project(this.project).chatId(thirdMessageContext.getChatId()).toolList(toolSpecificationList).reuseHistory(thirdMessageContext.isReuseHistory()).messageId(thirdMessageContext.getMessageId()).messages(chatMessages).snapshotTool(thirdMessageContext.isSnapshotTool()).snapshotQuestion(thirdMessageContext.getSnapshotQuestion()).build();
    }

    private AskSocketResponse convertAskSocketResponse(CodeCopilotResponse codeCopilotResponse) {
        return AskSocketResponse.builder().errorCode(codeCopilotResponse.getErrorCode()).errorMsg(codeCopilotResponse.getErrorMsg()).sessionId(codeCopilotResponse.getSession().getSessionId()).interactionId(codeCopilotResponse.getSession().getInteractionId()).description("").result(codeCopilotResponse.getResult().getStreamingText()).isFinal(codeCopilotResponse.getResult().isFinal()).markdown(codeCopilotResponse.getResult().isMarkdown()).stage("").isSinglePage(codeCopilotResponse.getResult().isSinglePage()).isCode(codeCopilotResponse.getResult().isCode()).isRegenerate(codeCopilotResponse.getResult().isRegenerate()).build();
    }

    private boolean checkConnection(boolean reset) {
        if (this.socketClient == null) {
            this.handleConnectFailed("create ask socket client failed.");
            return false;
        }
        AskSocketClient.tryConnectBlocking(this.socketClient, true);
        if (!this.socketClient.isOpen() && reset) {
            this.socketClient = null;
            this.handleConnectFailed("ask socket client is closed");
            return false;
        }
        return true;
    }

    private void handleConnectFailed(String message) {
        log.error(message);
        this.isConversationDone.set(true);
        ArkJcefManager.getInstance(this.project).executeJavaScript("connect websocket error", "connectFailed");
    }

    @Override
    public JSONArray getWidgetNameList(@NotNull ModuleModel moduleModel) {
        if (moduleModel == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(1);
        }
        JSONArray widgetNameList = new JSONArray();
        if (!(moduleModel instanceof OhosModuleModel)) {
            return widgetNameList;
        }
        OhosModuleModel ohosModuleModel = (OhosModuleModel)moduleModel;
        List abilityList = "faMode".equals(moduleModel.getApiType()) ? ohosModuleModel.getAbilityList() : ohosModuleModel.getExtensionAbilityList();
        for (OhosAbility ohosAbility : abilityList) {
            if (!AbilityType.FORM.toString().equals(ohosAbility.getType()) && (!AbilityType.SERVICE.toString().equals(ohosAbility.getType()) || !ohosAbility.isFormsEnabled().booleanValue())) continue;
            for (OhosWidget ohosWidget : ohosAbility.getWidgetList()) {
                String widgetName = ohosWidget.getName();
                String upperCaseName = String.format("%s%s", widgetName.substring(0, 1).toUpperCase(Locale.ROOT), widgetName.substring(1));
                String lowerCaseName = String.format("%s%s", widgetName.substring(0, 1).toLowerCase(Locale.ROOT), widgetName.substring(1));
                widgetNameList.add((Object)upperCaseName);
                widgetNameList.add((Object)lowerCaseName);
            }
        }
        return widgetNameList;
    }

    @Override
    public void savePageGenerationCode(@NotNull String sessionId, @NotNull Project project, boolean saveLogicCode, PageSaveInfo pageSaveInfo) {
        if (sessionId == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(2);
        }
        if (project == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(3);
        }
        log.info("[savePageGenerationCode] sessionId: {}, saveLogicCode: {}", (Object)sessionId, (Object)saveLogicCode);
        TraceAiMetaServicePageApplyRate trace = new TraceAiMetaServicePageApplyRate();
        trace.setInteractionId(this.interactionId);
        try {
            List<ModifiedFile> modifiedFileList = this.savePageFiles(sessionId, project, saveLogicCode, pageSaveInfo.getModulePath(), pageSaveInfo.getPageName());
            trace.setAcceptanceRate(Float.valueOf(1.0f));
            trace.setModifiedFileList(modifiedFileList);
            trace.setBundleName(TraceUtils.getBundleName((Project)project));
        }
        catch (PreviewException | IOException e) {
            log.warn("[savePageGenerationCode] failed to save file: {}", (Object)e.getMessage());
            trace.setAcceptanceRate(Float.valueOf(0.0f));
        }
        com.huawei.codegenie.harmony.page.trace.TraceUtils.traceAiMetaServicePageApplyRate(trace);
    }

    private List<ModifiedFile> savePageFiles(@NotNull String sessionId, @NotNull Project project, boolean saveLogicCode, String modulePathString, String pageName) throws IOException, PreviewException {
        if (sessionId == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(4);
        }
        if (project == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(5);
        }
        ArrayList<ModifiedFile> modifiedFileList = new ArrayList<ModifiedFile>();
        ArrayList<AtomicService> metaServicePageResponse = this.getMetaPageResponse(sessionId);
        if (metaServicePageResponse == null) {
            return modifiedFileList;
        }
        Path modulePath = Paths.get(modulePathString, new String[0]);
        for (AtomicService atomicService : metaServicePageResponse) {
            for (int i = 0; i < atomicService.getConfigFiles().size(); ++i) {
                com.alibaba.fastjson2.JSONObject config = atomicService.getConfigFiles().getJSONObject(i);
                Path configPath = FileUtil.concatRealConfigPath(modulePath, config.getString("path"));
                if (!saveLogicCode && "main_pages.json".equals(configPath.getFileName().toString())) continue;
                this.mergeConfigFile(configPath, config.getString("code"), pageName, true);
            }
            if (!saveLogicCode) continue;
            List<ModifiedFile> codeFileList = this.saveLogicCode(project, pageName, atomicService, modulePath);
            modifiedFileList.addAll(codeFileList);
        }
        for (PageResource resource : this.getMetaPageResources(sessionId)) {
            String resFilename = resource.getFileName();
            File resFile = FileUtil.getResFileToTargetModulePath(modulePath, resFilename).toFile();
            FileUtils.writeByteArrayToFile((File)resFile, (byte[])Base64.getDecoder().decode(resource.getCode()));
        }
        return modifiedFileList;
    }

    private ModifiedFile convertToModifiedFile(Path configPath, String code) {
        return ModifiedFile.builder().fileName(TraceUtils.getHashPath((String)configPath.toString())).changeLines(StringUtils.isEmpty((CharSequence)code) ? 0 : StringUtil.splitByLines((String)code).length).build();
    }

    @Override
    public void setPanel(@NotNull JComponent panel) {
        if (panel == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(6);
        }
        this.panel = panel;
    }

    private List<ModifiedFile> saveLogicCode(@NotNull Project project, String pageName, AtomicService atomicService, Path modulePath) throws IOException {
        if (project == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(7);
        }
        ArrayList<ModifiedFile> modifiedFileList = new ArrayList<ModifiedFile>();
        HashMap<Path, String> codeMap = new HashMap<Path, String>(atomicService.getCodeFiles().size());
        for (int i = 0; i < atomicService.getCodeFiles().size(); ++i) {
            com.alibaba.fastjson2.JSONObject codeFile = atomicService.getCodeFiles().getJSONObject(i);
            Path codeFilePath = FileUtil.concatRealCodePath(modulePath, pageName, codeFile.getString("path"));
            String code = codeFile.getString("code");
            if (!Files.exists(codeFilePath, new LinkOption[0])) {
                Files.createDirectories(codeFilePath.getParent(), new FileAttribute[0]);
                Files.createFile(codeFilePath, new FileAttribute[0]);
            }
            codeMap.put(codeFilePath, code);
            modifiedFileList.add(this.convertToModifiedFile(codeFilePath, code));
        }
        this.writeReformatFile(codeMap);
        return modifiedFileList;
    }

    private void writeReformatFile(Map<Path, String> codeMap) {
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            for (Map.Entry entry : codeMap.entrySet()) {
                try {
                    Files.writeString((Path)entry.getKey(), (CharSequence)entry.getValue(), StandardOpenOption.WRITE, StandardOpenOption.TRUNCATE_EXISTING);
                }
                catch (IOException e) {
                    log.error("Failed to write code file: {}, {}", entry.getKey(), (Object)e.getMessage());
                }
            }
            for (Map.Entry entry : codeMap.entrySet()) {
                VirtualFile virtualFile = LocalFileSystem.getInstance().refreshAndFindFileByIoFile(((Path)entry.getKey()).toFile());
                if (virtualFile == null) continue;
                virtualFile.refresh(false, false);
            }
            ApplicationManager.getApplication().invokeLater(() -> WriteCommandAction.runWriteCommandAction((Project)this.project, () -> {
                for (Map.Entry entry : codeMap.entrySet()) {
                    PsiFile psiFile;
                    VirtualFile virtualFile = LocalFileSystem.getInstance().findFileByIoFile(((Path)entry.getKey()).toFile());
                    if (virtualFile == null || (psiFile = PsiManager.getInstance((Project)this.project).findFile(virtualFile)) == null) continue;
                    CodeStyleManager codeStyleManager = CodeStyleManager.getInstance((Project)this.project);
                    try {
                        codeStyleManager.reformat((PsiElement)psiFile, true);
                    }
                    catch (IncorrectOperationException e) {
                        log.error("Failed to reformat the code, {}", (Object)e.getMessage());
                    }
                }
            }));
        });
    }

    private Pair<JsonNode, JsonNode> mergeConfigFile(Path userJsonFilePath, String responseConfig, String pageName, boolean isNeedSave) {
        try {
            ObjectMapper mapper = new ObjectMapper();
            String finalConfig = this.operateConfig(userJsonFilePath.toString(), responseConfig, pageName);
            JsonNode responseConfigNode = mapper.readTree(finalConfig);
            mapper.enable(SerializationFeature.INDENT_OUTPUT);
            File userJsonFile = new File(userJsonFilePath.toString());
            if (Files.exists(userJsonFilePath, new LinkOption[0])) {
                JsonNode fileNode = mapper.readTree(userJsonFile);
                JsonNode mergedNode = "main_pages.json".equals(userJsonFile.getName()) ? this.mergeJsonNodesDistinct(responseConfigNode, fileNode) : this.mergeJsonNodes(responseConfigNode, fileNode);
                if (isNeedSave) {
                    mapper.writeValue(userJsonFile, (Object)mergedNode);
                }
                return ImmutablePair.of((Object)fileNode, (Object)mergedNode);
            }
            if (isNeedSave) {
                Path parentDir = userJsonFilePath.getParent();
                if (parentDir != null && !Files.exists(parentDir, new LinkOption[0])) {
                    Files.createDirectories(parentDir, new FileAttribute[0]);
                }
                mapper.writeValue(userJsonFile, (Object)responseConfigNode);
            }
            return ImmutablePair.of((Object)responseConfigNode, (Object)responseConfigNode);
        }
        catch (IOException e) {
            log.error("merge json false: {}", (Object)e.getMessage());
            return null;
        }
    }

    private String operateConfig(String fileName, String responseConfig, String pageName) {
        String finalConfig = responseConfig;
        if ("main_pages.json".equals(new File(fileName).getName())) {
            finalConfig = responseConfig.replace(GENERATED_PAGE_NAME, pageName);
        }
        return finalConfig;
    }

    private JsonNode mergeJsonNodes(JsonNode mainNode, JsonNode updateNode) {
        if (!mainNode.isObject() || !updateNode.isObject()) {
            return updateNode;
        }
        ObjectNode mergedNode = (ObjectNode)mainNode.deepCopy();
        updateNode.fields().forEachRemaining(entry -> this.mergeField(mergedNode, (String)entry.getKey(), (JsonNode)entry.getValue()));
        return mergedNode;
    }

    private JsonNode mergeJsonNodesDistinct(JsonNode mainNode, JsonNode updateNode) {
        if (mainNode == null || mainNode.isNull()) {
            return updateNode;
        }
        if (updateNode == null || updateNode.isNull()) {
            return updateNode;
        }
        if (mainNode.isObject() && updateNode.isObject()) {
            ObjectNode merged = (ObjectNode)mainNode.deepCopy();
            updateNode.fieldNames().forEachRemaining(field -> {
                JsonNode mainChild = mainNode.get(field);
                JsonNode updateChild = updateNode.get(field);
                merged.set(field, this.mergeJsonNodesDistinct(mainChild, updateChild));
            });
            return merged;
        }
        if (mainNode.isArray() && updateNode.isArray()) {
            String key;
            ArrayNode mergedArray = JsonNodeFactory.instance.arrayNode();
            HashSet<String> seen = new HashSet<String>();
            for (JsonNode element : mainNode) {
                key = this.getDeduplicationKey(element);
                if (!seen.add(key)) continue;
                mergedArray.add(element);
            }
            for (JsonNode element : updateNode) {
                key = this.getDeduplicationKey(element);
                if (!seen.add(key)) continue;
                mergedArray.add(element);
            }
            return mergedArray;
        }
        return mainNode;
    }

    private String getDeduplicationKey(JsonNode node) {
        ObjectMapper mapper = new ObjectMapper();
        try {
            return node.isValueNode() ? node.asText() : mapper.writeValueAsString((Object)node);
        }
        catch (JsonProcessingException e) {
            return "";
        }
    }

    private void mergeField(ObjectNode mergedNode, String key, JsonNode newValue) {
        if (!mergedNode.has(key)) {
            mergedNode.set(key, newValue);
            return;
        }
        JsonNode existingValue = mergedNode.get(key);
        JsonNode mergedValue = this.determineMergedValue(existingValue, newValue);
        mergedNode.set(key, mergedValue);
    }

    private JsonNode determineMergedValue(JsonNode existingValue, JsonNode newValue) {
        if (existingValue.isArray() && newValue.isArray() && existingValue instanceof ArrayNode && newValue instanceof ArrayNode) {
            return this.mergeArraysWithNameOverwrite((ArrayNode)existingValue, (ArrayNode)newValue);
        }
        if (existingValue.isObject() && newValue.isObject()) {
            return this.mergeJsonNodes(existingValue, newValue);
        }
        return newValue;
    }

    private ArrayNode mergeArraysWithNameOverwrite(ArrayNode targetArray, ArrayNode sourceArray) {
        ArrayNode result = targetArray.deepCopy();
        for (JsonNode sourceElement : sourceArray) {
            if (this.shouldMergeByName(sourceElement)) {
                this.mergeOrAddByName(result, sourceElement);
                continue;
            }
            result.add(sourceElement);
        }
        return result;
    }

    private boolean shouldMergeByName(JsonNode node) {
        return node.isObject() && node.has("name");
    }

    private void mergeOrAddByName(ArrayNode result, JsonNode sourceElement) {
        String sourceName = sourceElement.get("name").asText();
        int matchingIndex = this.findIndexByName(result, sourceName);
        if (matchingIndex >= 0) {
            result.set(matchingIndex, sourceElement);
        } else {
            result.add(sourceElement);
        }
    }

    private int findIndexByName(ArrayNode array, String name) {
        for (int i = 0; i < array.size(); ++i) {
            JsonNode element = array.get(i);
            if (!this.isMatchingName(element, name)) continue;
            return i;
        }
        return -1;
    }

    private boolean isMatchingName(JsonNode node, String name) {
        return node.isObject() && node.has("name") && node.get("name").asText().equals(name);
    }

    @Override
    public List<Path> getFileList(@NotNull String sessionId, @NotNull Project project, boolean saveLogicCode, PageSaveInfo pageSaveInfo) {
        if (sessionId == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(8);
        }
        if (project == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(9);
        }
        ArrayList<Path> fileList = new ArrayList<Path>();
        Path modulePath = Paths.get(pageSaveInfo.getModulePath(), new String[0]);
        try {
            ArrayList<AtomicService> responses = this.getMetaPageResponse(sessionId);
            for (AtomicService response : responses) {
                FileUtil.loadAtomicServiceFileList(response, fileList, modulePath, saveLogicCode, pageSaveInfo);
            }
            for (PageResource resource : this.getMetaPageResources(sessionId)) {
                String resFilename = resource.getFileName();
                fileList.add(FileUtil.getResFileToTargetModulePath(modulePath, resFilename));
            }
        }
        catch (JsonSyntaxException | NullPointerException | NumberFormatException e) {
            log.warn("[getFileList] - get file list err: {}", (Object)e.getMessage());
        }
        return fileList;
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     * Enabled aggressive block sorting
     * Enabled unnecessary exception pruning
     * Enabled aggressive exception aggregation
     * Converted monitor instructions to comments
     * Lifted jumps to return sites
     */
    @Override
    public void stop() {
        if (this.isConversationDone.get()) {
            return;
        }
        if (ObjectUtils.isNotEmpty((Object)this.curTimeTask)) {
            this.curTimeTask.cancel();
        }
        this.isConversationDone.set(true);
        String preSessionId = this.previewService.getSuccessSessionIds().empty() ? "" : this.previewService.getSuccessSessionIds().peek();
        this.isStop = true;
        if (ObjectUtils.isNotEmpty((Object)((Object)this.socketClient))) {
            RequestParam requestParam = new RequestParam();
            CodeCopilot codeCopilot = new CodeCopilot();
            codeCopilot.setIsCancel(true);
            codeCopilot.setQuery("stop");
            codeCopilot.setPreQuery("");
            codeCopilot.setInteractionId(this.interactionId);
            requestParam.appendSession(preSessionId, "", "", "", "");
            requestParam.setData(codeCopilot);
            Class<HarmonyPageManagerImpl> clazz = HarmonyPageManagerImpl.class;
            // MONITORENTER : com.huawei.codegenie.harmony.page.core.HarmonyPageManagerImpl.class
            this.socketClient.send(JSON.toJSONString((Object)requestParam));
            this.socketClient.interrupt();
            this.socketClient.setConnecting(false);
            this.socketClient.close();
            // MONITOREXIT : clazz
        }
        if (this.isImageQuery) {
            this.interactionId = this.getNewInteractionId();
        }
        this.previewService.stopOld();
        log.info("user stop page generate success");
    }

    @Override
    public void dotFeedback(@NotNull String data) {
        if (data == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(10);
        }
        AssistantAskDotFeedbackRequest dotFeedbackRequest = (AssistantAskDotFeedbackRequest)GsonUtils.INSTANCE.getGson().fromJson(data, AssistantAskDotFeedbackRequest.class);
        TraceAiAskFeedback trace = new TraceAiAskFeedback(this.project);
        trace.formatDotFeedbackRequest(dotFeedbackRequest);
        trace.setQuery(this.userQuery);
        int rating = dotFeedbackRequest.getRating();
        if (rating == 1) {
            com.huawei.codegenie.harmony.page.trace.TraceUtils.traceAiAskFeedback(trace);
        } else if (rating == 2) {
            com.huawei.codegenie.harmony.page.trace.TraceUtils.traceAiAnswerUnLike(trace);
        }
    }

    @Override
    public void restorePage(@NotNull String sessionId) {
        if (sessionId == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(11);
        }
        String pageGenerationParam = GsonUtils.INSTANCE.getGson().toJson((Object)new PageGeneration("restore", false, "", "", new ArrayList<String>(), false, new ArrayList<String>()));
        RequestParam requestParam = AccessServiceUtil.buildPageServiceParam(this.project, pageGenerationParam, sessionId, this.interactionId, this.context);
        requestParam.getData().setIsRestore(true);
        AskSocketResponse oldResult = this.cache.get(sessionId);
        this.lastSessionId = sessionId;
        if (oldResult != null) {
            PreviewerVirtualFileService.getInstance(this.project).tryToSendLoadingFlag();
            ApplicationManager.getApplication().executeOnPooledThread(() -> this.executeGeneratePage(oldResult));
        }
        this.initAskSocketClient(true);
        if (this.socketClient == null || !this.socketClient.isOpen()) {
            log.error("restore page failed because socket client is null or closed");
            return;
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            Class<HarmonyPageManagerImpl> clazz = HarmonyPageManagerImpl.class;
            synchronized (HarmonyPageManagerImpl.class) {
                this.socketClient.send(JSON.toJSONString((Object)requestParam));
                // ** MonitorExit[var2_2] (shouldn't be in output)
                return;
            }
        });
    }

    private ArrayList<AtomicService> getMetaPageResponse(@NotNull String sessionId) {
        if (sessionId == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(12);
        }
        return this.pageResponses.get(RequestUtil.getSessionKey(sessionId));
    }

    private ArrayList<PageResource> getMetaPageResources(@NotNull String sessionId) {
        if (sessionId == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(13);
        }
        return this.resourcesCache.get(RequestUtil.getSessionKey(sessionId));
    }

    @Override
    public void resetPreviewProject() {
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            try {
                File destDir = this.previewProjectPath.toFile();
                File srcDir = this.previewProjectTempPath.toFile();
                this.deleteOldProject();
                FileUtils.copyDirectory((File)srcDir, (File)destDir);
                MessageBus messageBus = ApplicationManager.getApplication().getMessageBus();
                ((ResetPreviewProjectListener)messageBus.syncPublisher(ResetPreviewProjectListener.RESET_PREVIEW_PROJECT_LISTENER_TOPIC)).onResetPreviewProjectFinished(this.project);
            }
            catch (IOException e) {
                log.error("reset preview project failed {} ", (Object)e.getMessage());
            }
            catch (PreviewException e) {
                log.error("sync preview project failed {} ", (Object)e.getMessage());
            }
        });
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private void deleteOldProject() throws IOException {
        FileUtil.deleteFilesUnderDirectory(this.previewProjectPath);
        Class<HarmonyPageManagerImpl> clazz = HarmonyPageManagerImpl.class;
        synchronized (HarmonyPageManagerImpl.class) {
            if (instanceCount == 1) {
                try {
                    FileUtil.deleteFilesUnderDirectory(this.previewRootProjectPath);
                }
                catch (IOException e) {
                    log.warn("Failed to delete existing unused file, no influence for function.");
                }
            }
            // ** MonitorExit[var1_1] (shouldn't be in output)
            return;
        }
    }

    @Override
    public void sendFailedSessionId(@NotNull String sessionId) {
        if (sessionId == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(14);
        }
        String pageGenerationParam = GsonUtils.INSTANCE.getGson().toJson((Object)new PageGeneration("compileFailedRestore", false, "", "", new ArrayList<String>(), false, new ArrayList<String>()));
        RequestParam requestParam = AccessServiceUtil.buildPageServiceParam(this.project, pageGenerationParam, sessionId, this.interactionId, this.context);
        requestParam.getData().setIsRestore(true);
        this.initAskSocketClient(true);
        if (this.socketClient == null || !this.socketClient.isOpen()) {
            log.error("send failed session id failed because socket client is null or closed");
            return;
        }
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            Class<HarmonyPageManagerImpl> clazz = HarmonyPageManagerImpl.class;
            synchronized (HarmonyPageManagerImpl.class) {
                this.socketClient.send(JSON.toJSONString((Object)requestParam));
                // ** MonitorExit[var2_2] (shouldn't be in output)
                return;
            }
        });
    }

    @Override
    public boolean checkGeneratePageTaskCancelled() {
        if (this.initPageTask != null && this.initPageTask.isCancelled()) {
            log.warn("generate page task is cancelled");
            return true;
        }
        return false;
    }

    @Override
    public boolean checkConversationDone() {
        return this.isConversationDone.get();
    }

    @Override
    public void cancelGeneratePageTask() {
        if (this.generatePageTask != null) {
            this.generatePageTask.cancel(true);
        }
    }

    @Override
    public void cancelInitPageTask() {
        if (this.initPageTask != null) {
            this.initPageTask.cancel(true);
        }
    }

    @Override
    public com.alibaba.fastjson2.JSONObject createPageSaveConfig(@NotNull Project project) {
        ProjectModel projectModel;
        List moduleModelList;
        if (project == null) {
            HarmonyPageManagerImpl.$$$reportNull$$$0(15);
        }
        if ((moduleModelList = (projectModel = ProjectModelManager.getInstance().getTargetProjectModel(project)).getModuleModelList()).isEmpty()) {
            return null;
        }
        com.alibaba.fastjson2.JSONObject hashObject = new com.alibaba.fastjson2.JSONObject();
        JSONArray moduleArray = new JSONArray();
        JSONArray abilityArray = new JSONArray();
        JSONArray widgetNameArray = new JSONArray();
        for (ModuleModel moduleModel : moduleModelList) {
            Triple<com.alibaba.fastjson2.JSONObject, JSONArray, JSONArray> moduleAndAbilitiesTriple = ProjectUtil.getModuleAndAbilitiesPair(moduleModel, project);
            moduleArray.add(moduleAndAbilitiesTriple.getLeft());
            abilityArray.add(moduleAndAbilitiesTriple.getMiddle());
            widgetNameArray.add(moduleAndAbilitiesTriple.getRight());
        }
        hashObject.put((Object)"moduleName", (Object)moduleArray);
        hashObject.put((Object)"abilityName", (Object)abilityArray);
        hashObject.put((Object)"widgetName", (Object)widgetNameArray);
        return hashObject;
    }

    @Override
    public void refreshPreview() {
        log.info("[RefreshPreview] click refresh preview button");
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            try {
                if (this.hotReloadCompileTaskStatus == TaskStatus.FAILED.getStatus()) {
                    throw new PreviewException(this.initCompileTaskErrorMessage);
                }
                PreviewerVirtualFileService.getInstance(this.project).tryToSendLoadingFlag();
                this.previewService.runResTool(false);
                this.previewService.stopOld();
                this.previewService.preview(HarmonyPageManager.getInstance(this.project).getLastSessionId(), this.isLightMode);
            }
            catch (PreviewException e) {
                log.warn("[RefreshPreview] refresh preview failed {}", (Object)e.getMessage());
                String errorMsg = StringUtils.isNotEmpty((CharSequence)e.getMessage()) ? e.getMessage().replace("com.huawei.codegenie.harmony.page.preview.PreviewException: ", "") : "preview failed";
                this.sendToCef(this.lastSessionId, this.interactionId, errorMsg);
            }
        });
    }

    @Override
    public void switchLightAndDarkMode(boolean isLightModeFromUser) {
        if (this.isLightMode == isLightModeFromUser) {
            log.info("[SwitchLightAndDarkMode] lightMode is same");
            return;
        }
        this.isLightMode = isLightModeFromUser;
        ApplicationManager.getApplication().executeOnPooledThread(() -> {
            try {
                if (this.hotReloadCompileTaskStatus == TaskStatus.FAILED.getStatus()) {
                    throw new PreviewException(this.initCompileTaskErrorMessage);
                }
                PreviewerVirtualFileService.getInstance(this.project).tryToSendLoadingFlag();
                this.previewService.runResTool(false);
                this.previewService.stopOld();
                this.previewService.preview(HarmonyPageManager.getInstance(this.project).getLastSessionId(), this.isLightMode);
            }
            catch (PreviewException e) {
                log.warn("[SwitchMode] refresh preview failed {}", (Object)e.getMessage());
                String errorMsg = StringUtils.isNotEmpty((CharSequence)e.getMessage()) ? e.getMessage().replace("com.huawei.codegenie.harmony.page.preview.PreviewException: ", "") : "preview failed";
                this.sendToCef(this.lastSessionId, this.interactionId, errorMsg);
            }
        });
    }

    @Override
    public QuestInfo getQuestInfo() {
        return new QuestInfo(this.requestType, this.isLightMode, this.modelName);
    }

    @Override
    public Pair<String, String> getMergeContent(Path configPath, CodeFile codeFile) {
        Pair<JsonNode, JsonNode> mergeNode = this.mergeConfigFile(configPath, codeFile.getCode(), GENERATED_PAGE_NAME, false);
        if (mergeNode == null) {
            return ImmutablePair.of((Object)"", (Object)"");
        }
        return ImmutablePair.of((Object)((JsonNode)mergeNode.getLeft()).toPrettyString(), (Object)((JsonNode)mergeNode.getRight()).toPrettyString());
    }

    private void traceFinalMessage(AskSocketResponse askSocketResponse) {
        TraceAiMetaServicePageRequest pageRequest = new TraceAiMetaServicePageRequest(this.project);
        String sessionId = askSocketResponse.getSessionId();
        String requestId = askSocketResponse.getInteractionId();
        pageRequest.setSessionId(sessionId);
        pageRequest.setAnswer(JSON.toJSONString((Object)askSocketResponse, (JSONWriter.Feature[])new JSONWriter.Feature[]{JSONWriter.Feature.LargeObject}));
        pageRequest.setRequestId(requestId);
        pageRequest.setQuery(this.userQuery);
        pageRequest.setInteractionId(this.interactionId);
        pageRequest.setImageQuery(this.isImageQuery);
        pageRequest.setModelId(this.modelName);
        long startTimes = this.requestTime.get(sessionId);
        pageRequest.setElapsed(System.currentTimeMillis() - startTimes);
        JsonElement responseElement = (JsonElement)GsonUtils.INSTANCE.getGson().fromJson(askSocketResponse.getResult(), JsonElement.class);
        if (responseElement.isJsonObject()) {
            JsonObject responseJson = responseElement.getAsJsonObject();
            if (responseJson.has("stage_info")) {
                pageRequest.setSuccess(false);
            } else {
                pageRequest.setSuccess(true);
            }
        } else {
            pageRequest.setSuccess(false);
        }
        com.huawei.codegenie.harmony.page.trace.TraceUtils.traceMeteServicePageRequest(pageRequest);
    }

    private void traceTimeOutMessage() {
        TraceAiMetaServicePageRequest pageRequest = new TraceAiMetaServicePageRequest(this.project);
        pageRequest.setSessionId(this.lastSessionId);
        pageRequest.setQuery(this.userQuery);
        pageRequest.setInteractionId(this.interactionId);
        pageRequest.setImageQuery(this.isImageQuery);
        pageRequest.setModelId(this.modelName);
        long startTimes = this.requestTime.get(this.lastSessionId);
        pageRequest.setElapsed(System.currentTimeMillis() - startTimes);
        pageRequest.setSuccess(false);
        com.huawei.codegenie.harmony.page.trace.TraceUtils.traceMeteServicePageRequest(pageRequest);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    public void dispose() {
        Class<HarmonyPageManagerImpl> clazz = HarmonyPageManagerImpl.class;
        synchronized (HarmonyPageManagerImpl.class) {
            --instanceCount;
            // ** MonitorExit[var1_1] (shouldn't be in output)
            if (this.initPageExecutorService != null) {
                this.initPageExecutorService.shutdown();
            }
            if (this.generatePageExecutorService != null) {
                this.generatePageExecutorService.shutdown();
            }
            try {
                FileUtil.deleteFilesUnderDirectory(this.previewProjectPath);
            }
            catch (IOException e) {
                log.warn("Failed to delete previewProjectPath when dispose.");
            }
            this.previewService = null;
            return;
        }
    }

    @Override
    @Generated
    public JComponent getPanel() {
        return this.panel;
    }

    @Generated
    public Path getPreviewProjectPath() {
        return this.previewProjectPath;
    }

    @Override
    @Generated
    public String getLastSessionId() {
        return this.lastSessionId;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "data";
                break;
            }
            case 1: {
                objectArray2 = objectArray3;
                objectArray3[0] = "moduleModel";
                break;
            }
            case 2: 
            case 4: 
            case 8: 
            case 11: 
            case 12: 
            case 13: 
            case 14: {
                objectArray2 = objectArray3;
                objectArray3[0] = "sessionId";
                break;
            }
            case 3: 
            case 5: 
            case 7: 
            case 9: 
            case 15: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 6: {
                objectArray2 = objectArray3;
                objectArray3[0] = "panel";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/harmony/page/core/HarmonyPageManagerImpl";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "request";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "getWidgetNameList";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "savePageGenerationCode";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "savePageFiles";
                break;
            }
            case 6: {
                objectArray = objectArray2;
                objectArray2[2] = "setPanel";
                break;
            }
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "saveLogicCode";
                break;
            }
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "getFileList";
                break;
            }
            case 10: {
                objectArray = objectArray2;
                objectArray2[2] = "dotFeedback";
                break;
            }
            case 11: {
                objectArray = objectArray2;
                objectArray2[2] = "restorePage";
                break;
            }
            case 12: {
                objectArray = objectArray2;
                objectArray2[2] = "getMetaPageResponse";
                break;
            }
            case 13: {
                objectArray = objectArray2;
                objectArray2[2] = "getMetaPageResources";
                break;
            }
            case 14: {
                objectArray = objectArray2;
                objectArray2[2] = "sendFailedSessionId";
                break;
            }
            case 15: {
                objectArray = objectArray2;
                objectArray2[2] = "createPageSaveConfig";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

