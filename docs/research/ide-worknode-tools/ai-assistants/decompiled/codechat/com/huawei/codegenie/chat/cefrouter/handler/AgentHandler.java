/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONReader$Feature
 *  com.huawei.codegenie.common.deveco.trace.TaskTypeEnum
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.util.CommonUtil
 *  com.huawei.codegenie.common.util.SingletonUtil
 *  com.huawei.codegenie.common.util.UiUtils
 *  com.huawei.codegenie.common.util.VersionUtil
 *  com.huawei.codegenie.infrastructure.agent.AgentChatService
 *  com.huawei.codegenie.infrastructure.agent.AgentConfigService
 *  com.huawei.codegenie.infrastructure.agent.model.AgentConfig
 *  com.huawei.codegenie.infrastructure.agent.model.AgentInfo
 *  com.huawei.codegenie.infrastructure.agent.model.dto.AgentAutoToolSetRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.AgentChatRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.AgentOpenFileRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.BuiltinSingleDiffRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.CancelChatRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.DestroyAgentRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.MaxStepsConfirmRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.ModifyWhiteListRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.SetSessionWhiteCommandRequest
 *  com.huawei.codegenie.infrastructure.agent.model.dto.SetSnapshotToolExecuteModeRequest
 *  com.huawei.codegenie.infrastructure.agent.model.vo.AgentBasicConfigVo
 *  com.huawei.codegenie.infrastructure.agent.model.vo.AgentDetailConfigVo
 *  com.huawei.codegenie.infrastructure.enums.AgentType
 *  com.huawei.codegenie.infrastructure.enums.BuiltInTool
 *  com.huawei.codegenie.infrastructure.enums.ModelProvider
 *  com.huawei.codegenie.infrastructure.enums.TaskName
 *  com.huawei.codegenie.infrastructure.history.HistoryManager
 *  com.huawei.codegenie.infrastructure.history.HistoryStore
 *  com.huawei.codegenie.infrastructure.history.model.vo.HistoryDetailVo
 *  com.huawei.codegenie.infrastructure.llm.ModelConfigService
 *  com.huawei.codegenie.infrastructure.llm.clients.MessageEmitter
 *  com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter
 *  com.huawei.codegenie.infrastructure.llm.model.po.CloudModelConfigPo
 *  com.huawei.codegenie.infrastructure.llm.model.tools.ToolInvokeRequest
 *  com.huawei.codegenie.infrastructure.llm.processor.ToolCallbackProcessor
 *  com.huawei.codegenie.infrastructure.llm.store.ModelConfigStore
 *  com.huawei.codegenie.infrastructure.tools.builtin.BuiltinToolConfigService
 *  com.huawei.codegenie.infrastructure.tools.builtin.diff.BuiltinDiffManager
 *  com.huawei.codegenie.infrastructure.tools.builtin.uiverification.UIVerificationConnector
 *  com.huawei.codegenie.infrastructure.utils.confirm.event.MaxStepsExceededEvent
 *  com.huawei.codegenie.infrastructure.utils.confirm.event.UserConfirmEvent
 *  com.huawei.codegenie.infrastructure.utils.confirm.impl.MaxStepsConfirmProcessor
 *  com.huawei.deveco.intelligent.domain.buildfailed.utils.AiFixService
 *  com.huawei.deveco.intelligent.handle.components.IntellijCmdExecutor
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.ui.Messages
 *  lombok.Generated
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.cefrouter.handler;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONReader;
import com.huawei.codegenie.chat.cefrouter.scanner.Handler;
import com.huawei.codegenie.chat.cefrouter.scanner.RequestMapping;
import com.huawei.codegenie.chat.codebase.CodebaseService;
import com.huawei.codegenie.chat.common.enums.MenuTaskEnum;
import com.huawei.codegenie.chat.compilefix.CompileFixService;
import com.huawei.codegenie.chat.model.UploadImageParam;
import com.huawei.codegenie.chat.util.FileUtils;
import com.huawei.codegenie.chat.util.Response;
import com.huawei.codegenie.common.deveco.trace.TaskTypeEnum;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.util.CommonUtil;
import com.huawei.codegenie.common.util.SingletonUtil;
import com.huawei.codegenie.common.util.UiUtils;
import com.huawei.codegenie.common.util.VersionUtil;
import com.huawei.codegenie.infrastructure.agent.AgentChatService;
import com.huawei.codegenie.infrastructure.agent.AgentConfigService;
import com.huawei.codegenie.infrastructure.agent.model.AgentConfig;
import com.huawei.codegenie.infrastructure.agent.model.AgentInfo;
import com.huawei.codegenie.infrastructure.agent.model.dto.AgentAutoToolSetRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.AgentChatRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.AgentOpenFileRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.BuiltinSingleDiffRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.CancelChatRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.DestroyAgentRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.MaxStepsConfirmRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.ModifyWhiteListRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.SetSessionWhiteCommandRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.SetSnapshotToolExecuteModeRequest;
import com.huawei.codegenie.infrastructure.agent.model.vo.AgentBasicConfigVo;
import com.huawei.codegenie.infrastructure.agent.model.vo.AgentDetailConfigVo;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import com.huawei.codegenie.infrastructure.enums.BuiltInTool;
import com.huawei.codegenie.infrastructure.enums.ModelProvider;
import com.huawei.codegenie.infrastructure.enums.TaskName;
import com.huawei.codegenie.infrastructure.history.HistoryManager;
import com.huawei.codegenie.infrastructure.history.HistoryStore;
import com.huawei.codegenie.infrastructure.history.model.vo.HistoryDetailVo;
import com.huawei.codegenie.infrastructure.llm.ModelConfigService;
import com.huawei.codegenie.infrastructure.llm.clients.MessageEmitter;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.llm.model.po.CloudModelConfigPo;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolInvokeRequest;
import com.huawei.codegenie.infrastructure.llm.processor.ToolCallbackProcessor;
import com.huawei.codegenie.infrastructure.llm.store.ModelConfigStore;
import com.huawei.codegenie.infrastructure.tools.builtin.BuiltinToolConfigService;
import com.huawei.codegenie.infrastructure.tools.builtin.diff.BuiltinDiffManager;
import com.huawei.codegenie.infrastructure.tools.builtin.uiverification.UIVerificationConnector;
import com.huawei.codegenie.infrastructure.utils.confirm.event.MaxStepsExceededEvent;
import com.huawei.codegenie.infrastructure.utils.confirm.event.UserConfirmEvent;
import com.huawei.codegenie.infrastructure.utils.confirm.impl.MaxStepsConfirmProcessor;
import com.huawei.deveco.intelligent.domain.buildfailed.utils.AiFixService;
import com.huawei.deveco.intelligent.handle.components.IntellijCmdExecutor;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.ui.Messages;
import java.util.LinkedList;
import java.util.Locale;
import java.util.concurrent.ConcurrentHashMap;
import lombok.Generated;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Handler
public class AgentHandler {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(AgentHandler.class);
    private static final ConcurrentHashMap<String, Boolean> switchActChatMap = new ConcurrentHashMap();

    @RequestMapping(value="agentConfig.addCustomAgent")
    public static void addCustomAgent(@NotNull Project myProject, @NotNull AgentInfo agentInfo, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(0);
        }
        if (agentInfo == null) {
            AgentHandler.$$$reportNull$$$0(1);
        }
        agentInfo.setType(AgentType.CUSTOM.getType());
        AgentBasicConfigVo agentBasicConfigVo = ((AgentConfigService)SingletonUtil.getInstance(AgentConfigService.class, (Object[])new Object[0])).addCustomAgent(agentInfo);
        callback.success(Response.success(agentBasicConfigVo));
    }

    @RequestMapping(value="agentConfig.removeCustomAgent")
    public static void removeCustomAgent(@NotNull Project myProject, @NotNull Integer agentId, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(2);
        }
        if (agentId == null) {
            AgentHandler.$$$reportNull$$$0(3);
        }
        ((AgentConfigService)SingletonUtil.getInstance(AgentConfigService.class, (Object[])new Object[0])).removeCustomAgent(agentId);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentConfig.getAgentInfos")
    public static void getAgentInfos(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(4);
        }
        if (jsonObjectMessage == null) {
            AgentHandler.$$$reportNull$$$0(5);
        }
        AgentDetailConfigVo agentDetailConfigVo = ((AgentConfigService)SingletonUtil.getInstance(AgentConfigService.class, (Object[])new Object[0])).getAgentInfos();
        callback.success(Response.success(agentDetailConfigVo));
    }

    @RequestMapping(value="agentConfig.modifyAgent")
    public static void modifyAgent(@NotNull Project myProject, @NotNull AgentInfo agentInfo, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(6);
        }
        if (agentInfo == null) {
            AgentHandler.$$$reportNull$$$0(7);
        }
        if (TaskName.isInnerAgent((String)agentInfo.getName()).booleanValue()) {
            agentInfo.setType(TaskName.fromName((String)agentInfo.getName()).getType());
        } else {
            agentInfo.setType(AgentType.CUSTOM.getType());
        }
        AgentBasicConfigVo agentBasicConfigVo = ((AgentConfigService)SingletonUtil.getInstance(AgentConfigService.class, (Object[])new Object[0])).modifyAgent(agentInfo);
        callback.success(Response.success(agentBasicConfigVo));
    }

    @RequestMapping(value="agentConfig.modifyTokenUpperLimit")
    public static void modifyModelTokenUpperLimit(@NotNull Project myProject, @NotNull AgentConfig request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(8);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(9);
        }
        String model = request.getModel();
        double tokenUpperLimit = Double.parseDouble(request.getTokenUpperLimit());
        ModelParameter modelParameter = ModelConfigService.getInstance().getModelParameter(model);
        boolean isCustomModel = ModelProvider.DIRECT.getProvider().equals(modelParameter.getProvider());
        ModelConfigStore.getInstance().updateTokenUpperLimit(model, tokenUpperLimit);
        AgentHandler.sendTokenUseMessage(myProject, "setModelUpperLimit", tokenUpperLimit, isCustomModel);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.init")
    public static void initChatAgent(@NotNull Project myProject, @NotNull AgentConfig request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(10);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(11);
        }
        request.setProject(myProject);
        if (VersionUtil.isInternal()) {
            request.setModel("builtIn-glm-5");
        }
        if (AgentType.CUSTOM.getType().equals(request.getType())) {
            AgentInfo agentInfo = ((AgentConfigService)SingletonUtil.getInstance(AgentConfigService.class, (Object[])new Object[0])).getAgentInfo(request.getAgent());
            AgentHandler.initAgentRequest(request, agentInfo);
        } else {
            request.setNeedPersistStore(Boolean.valueOf(true));
            ModelParameter modelParameter = ModelConfigService.getInstance().getModelParameter(request.getModel());
            request.setModelParameter(null == modelParameter ? ModelConfigService.getInstance().getDefaultParameter() : modelParameter);
        }
        String chatId = ((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).initAgent(request);
        if (AgentType.HARMONYOS_ASK_AGENT.getType().equals(request.getType())) {
            CodebaseService.getInstance(myProject).newChat(chatId);
        }
        AgentHandler.showTokenUsage(myProject, request);
        callback.success(Response.success(new JSONObject().fluentPut("chatId", (Object)chatId)));
    }

    private static void initAgentRequest(AgentConfig request, AgentInfo agentInfo) {
        request.setPrompt(agentInfo.getPrompt());
        request.setMcpServers(agentInfo.getMcpServers());
        request.setTools(agentInfo.getBuiltInToolList());
        request.setNeedPersistStore(Boolean.valueOf(true));
        request.setModelParameter(ModelConfigService.getInstance().getModelParameter(request.getModel()));
    }

    private static void showTokenUsage(Project myProject, AgentConfig request) {
        String chatId = request.getChatId();
        String model = request.getModel();
        String modelIdName = request.getModelParameter().getModel();
        String provider = request.getModelParameter().getProvider();
        boolean isCustomModel = ModelProvider.DIRECT.getProvider().equals(provider);
        int modelUpperLimit = ModelConfigStore.getInstance().getTokenUpperLimit(model);
        if (!isCustomModel) {
            int contextWindow = 128;
            if (!VersionUtil.isInternal()) {
                CloudModelConfigPo cloudModelConfigPo = ModelConfigStore.getInstance().getCloudModelConfigByProviderId(provider, modelIdName);
                contextWindow = cloudModelConfigPo.getContextWindow();
            }
            if (modelUpperLimit != contextWindow) {
                modelUpperLimit = contextWindow;
                ModelConfigStore.getInstance().updateTokenUpperLimit(model, (double)modelUpperLimit);
            }
        }
        modelUpperLimit = modelUpperLimit == -1 ? 128 : modelUpperLimit;
        AgentHandler.sendTokenUseMessage(myProject, "setModelUpperLimit", modelUpperLimit, isCustomModel);
        if (HistoryStore.getInstance().checkChatIdExists(chatId)) {
            HistoryDetailVo historyDetailVo = HistoryManager.getHistoryDetail((String)chatId);
            AgentHandler.sendTokenUseMessage(myProject, "updateTokenUsage", historyDetailVo.getTokenUsage(), isCustomModel);
        } else {
            AgentHandler.sendTokenUseMessage(myProject, "updateTokenUsage", 0.0, isCustomModel);
        }
    }

    public static void sendTokenUseMessage(Project project, String type, double value, boolean isCustomModel) {
        JSONObject tokenUsageObject = new JSONObject().fluentPut("type", (Object)type);
        tokenUsageObject.put((Object)"value", (Object)String.format(Locale.ROOT, "%.1f", value));
        if ("setModelUpperLimit".equals(type)) {
            tokenUsageObject.put((Object)"isCustomModel", (Object)isCustomModel);
        }
        UiUtils.invokeOnEdt(() -> NotifyCallback.getInstance((Project)project).sendMessage(JSON.toJSONString((Object)tokenUsageObject)));
    }

    @RequestMapping(value="agentChat.destroyAgent")
    public static void destroyChatAgent(@NotNull Project myProject, @NotNull DestroyAgentRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(12);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(13);
        }
        request.setProject(myProject);
        ((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).destroyAgent(request);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.chat")
    public static void executeChat(@NotNull Project myProject, @NotNull AgentChatRequest request, CefQueryCallback callback) {
        boolean isAskChatEnhancement;
        boolean isCompileFix;
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(14);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(15);
        }
        log.info(CommonUtil.ANALYSIS, "[{}]chat start, chatId: {}", (Object)CommonUtil.ANALYSIS, (Object)request.getChatId());
        request.setProject(myProject);
        Boolean bl = request.getIsCompileFix();
        if (bl instanceof Boolean) {
            Boolean value = bl;
            v0 = value;
        } else {
            v0 = isCompileFix = false;
        }
        if (request.getAgent().equals(TaskName.HARMONY_OS_ACT.getType())) {
            AgentHandler.switchActChat(request, isCompileFix);
        }
        boolean bl2 = isAskChatEnhancement = TaskName.HARMONY_OS_CHAT.getType().equals(request.getAgent()) && MenuTaskEnum.AGENT_CHAT.getType().equals(request.getMenuTask()) && request.getIsApiChangeFix() == false && request.getPromptReferenceContext().isEmpty() && request.getSelectedFileList().isEmpty() && request.getKnowledgeBaseList().isEmpty();
        if (isAskChatEnhancement) {
            request.setAgent(TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType());
            request.setType(TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType());
        }
        if (isCompileFix) {
            log.info("[AI FIX] Init compile fix agent");
            AgentHandler.initAgent(request);
            log.info("[AI FIX] Handling compile fix request");
            CompileFixService compileFixService = CompileFixService.getInstance(myProject);
            if (compileFixService == null) {
                log.error("[AI FIX] Failed to obtain CompileFixService instance");
                return;
            }
            compileFixService.startCompileErrorsFix(request);
        } else {
            String agentModelKey = request.getAgent() + "@" + request.getModel() + "@" + myProject.getLocationHash();
            if (!((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).getAgentMap().containsKey(agentModelKey)) {
                AgentHandler.initAgent(request);
            }
            ApplicationManager.getApplication().executeOnPooledThread(() -> {
                try {
                    ((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).chat(request);
                }
                catch (Exception e) {
                    log.error("Agent execute chat error", (Throwable)e);
                }
            });
        }
        callback.success(Response.success());
    }

    private static void switchActChat(@NotNull AgentChatRequest request, boolean isCompileFix) {
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(16);
        }
        String chatId = request.getChatId();
        Boolean currentStatus = switchActChatMap.get(chatId);
        if (!isCompileFix && Boolean.TRUE.equals(currentStatus)) {
            AgentHandler.initAgent(request);
        }
        switchActChatMap.put(chatId, isCompileFix);
    }

    private static void initAgent(AgentChatRequest request) {
        if (AgentType.CUSTOM.getType().equals(request.getType())) {
            AgentHandler.initCustomAgent(request);
            return;
        }
        AgentHandler.initDefaultAgent(request);
    }

    private static void initDefaultAgent(AgentChatRequest request) {
        ModelParameter modelParameter = ModelConfigService.getInstance().getModelParameter(request.getModel());
        request.setModelParameter(null == modelParameter ? ModelConfigService.getInstance().getDefaultParameter() : modelParameter);
        ((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).initAgent(AgentConfig.builder().agent(request.getAgent()).model(request.getModel()).chatId(request.getChatId()).project(request.getProject()).prompt(null).type(request.getType()).modelParameter(request.getModelParameter()).mcpServers(null).tools(null).needPersistStore(Boolean.valueOf(true)).build());
    }

    private static void initCustomAgent(AgentChatRequest request) {
        AgentInfo agentInfo = ((AgentConfigService)SingletonUtil.getInstance(AgentConfigService.class, (Object[])new Object[0])).getAgentInfo(request.getAgent());
        ((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).initAgent(AgentConfig.builder().agent(request.getAgent()).model(request.getModel()).chatId(request.getChatId()).project(request.getProject()).prompt(agentInfo.getPrompt()).type(AgentType.CUSTOM.getType()).modelParameter(ModelConfigService.getInstance().getModelParameter(request.getModel())).mcpServers(agentInfo.getMcpServers()).tools(agentInfo.getBuiltInToolList()).needPersistStore(Boolean.valueOf(true)).build());
    }

    @RequestMapping(value="agentChat.invokeTool")
    public static void invokeTool(@NotNull Project myProject, @NotNull ToolInvokeRequest toolInvokeRequest, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(17);
        }
        if (toolInvokeRequest == null) {
            AgentHandler.$$$reportNull$$$0(18);
        }
        toolInvokeRequest.setProject(myProject);
        if (toolInvokeRequest.getName().equals(BuiltInTool.BUILTIN_VERIFY_COMPILATION.getName())) {
            CompileFixService.setVerificationExecute(toolInvokeRequest.getChatId(), toolInvokeRequest.getConfirmExecute());
        }
        boolean result = ToolCallbackProcessor.getInstance().onCallToolPendingEvent(toolInvokeRequest);
        callback.success(Response.success(result));
    }

    @RequestMapping(value="agentChat.cancelStreaming")
    public static void cancelStreaming(@NotNull Project myProject, @NotNull CancelChatRequest request, CefQueryCallback callback) {
        boolean isAskChatEnhancement;
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(19);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(20);
        }
        request.setProject(myProject);
        UIVerificationConnector.getInstance().cancel(myProject);
        AgentHandler.compileFixCancel(myProject, request);
        CodebaseService.getInstance(myProject).onAbort();
        ((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).cancelChatStreaming(request);
        boolean bl = isAskChatEnhancement = TaskName.HARMONY_OS_CHAT.getType().equals(request.getAgent()) && MenuTaskEnum.AGENT_CHAT.getType().equals(request.getMenuTask());
        if (isAskChatEnhancement) {
            request.setAgent(TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType());
            ((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).cancelChatStreaming(request);
        }
        callback.success(Response.success());
    }

    private static void compileFixCancel(Project myProject, CancelChatRequest request) {
        if (!request.getMenuTask().equals(TaskTypeEnum.COMPILE_FIX.getValue())) {
            return;
        }
        CompileFixService compileFixService = CompileFixService.getInstance(myProject);
        if (compileFixService != null) {
            IntellijCmdExecutor.setCancelCompileVerification((Project)myProject);
            AiFixService.getInstance((Project)myProject).reset(myProject);
            log.info("[AI FIX] Cancel compile fix service by user, Compile fix conversation is aborted");
        }
    }

    @RequestMapping(value="agentChat.setSnapshotToolExecuteMode")
    public static void setSnapshotToolExecuteMode(@NotNull Project myProject, @NotNull SetSnapshotToolExecuteModeRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(21);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(22);
        }
        request.setProject(myProject);
        ToolCallbackProcessor.getInstance().setSnapshotToolExecuteMode(request);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.addSessionWhiteCommand")
    public static void addSessionWhiteCommand(@NotNull Project myProject, @NotNull SetSessionWhiteCommandRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(23);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(24);
        }
        request.setProject(myProject);
        ToolCallbackProcessor.getInstance().addSessionWhiteCommand(request);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.setToolAutoExecuteMode")
    public static void setToolAutoExecuteMode(@NotNull Project myProject, @NotNull AgentAutoToolSetRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(25);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(26);
        }
        ToolCallbackProcessor.getInstance().updateAutoToolMap(request.isEnableGlobalAutoMode());
        boolean result = BuiltinToolConfigService.getInstance().setToolAutoExecuteMode(request.isEnableGlobalAutoMode());
        callback.success(Response.success(result));
    }

    @RequestMapping(value="agentChat.getAutoMcpToolSetting")
    public static void getAutoMcpToolSetting(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(27);
        }
        if (jsonObjectMessage == null) {
            AgentHandler.$$$reportNull$$$0(28);
        }
        boolean result = BuiltinToolConfigService.getInstance().getAutoMcpToolSetting();
        callback.success(Response.success(new JSONObject().fluentPut("globalAutoMode", (Object)result)));
    }

    @RequestMapping(value="agentChat.addToWhiteList")
    public static void addToWhiteList(@NotNull Project myProject, @NotNull ModifyWhiteListRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(29);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(30);
        }
        ApplicationManager.getApplication().invokeLater(() -> {
            request.setProject(myProject);
            boolean result = BuiltinToolConfigService.getInstance().addToWhiteList(request);
            callback.success(Response.success(result));
        });
    }

    @RequestMapping(value="agentChat.removedFromWhitelist")
    public static void removedFromWhitelist(@NotNull Project myProject, @NotNull ModifyWhiteListRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(31);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(32);
        }
        boolean result = BuiltinToolConfigService.getInstance().removedFromWhitelist(request.getCommand());
        callback.success(Response.success(result));
    }

    @RequestMapping(value="agentChat.getWhiteList")
    public static void getWhiteList(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(33);
        }
        if (jsonObjectMessage == null) {
            AgentHandler.$$$reportNull$$$0(34);
        }
        LinkedList whiteList = BuiltinToolConfigService.getInstance().getWhiteList();
        callback.success(Response.success(new JSONObject().fluentPut("whiteList", (Object)whiteList)));
    }

    @RequestMapping(value="agentChat.acceptAllDiff")
    public static void acceptAllDiff(@NotNull Project project, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (project == null) {
            AgentHandler.$$$reportNull$$$0(35);
        }
        if (jsonObjectMessage == null) {
            AgentHandler.$$$reportNull$$$0(36);
        }
        String chatId = jsonObjectMessage.getString("chatId") == null ? ((JSONObject)jsonObjectMessage.getObject("value", JSONObject.class, new JSONReader.Feature[0])).getString("chatId") : jsonObjectMessage.getString("chatId");
        Boolean isCompileFix = switchActChatMap.getOrDefault(chatId, false);
        BuiltinDiffManager.getInstance((Project)project).acceptAllDiff(chatId, isCompileFix);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.rejectAllDiff")
    public static void rejectAllDiff(@NotNull Project project, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (project == null) {
            AgentHandler.$$$reportNull$$$0(37);
        }
        if (jsonObjectMessage == null) {
            AgentHandler.$$$reportNull$$$0(38);
        }
        String chatId = jsonObjectMessage.getString("chatId") == null ? ((JSONObject)jsonObjectMessage.getObject("value", JSONObject.class, new JSONReader.Feature[0])).getString("chatId") : jsonObjectMessage.getString("chatId");
        Boolean isCompileFix = switchActChatMap.getOrDefault(chatId, false);
        BuiltinDiffManager.getInstance((Project)project).rejectAllDiff(chatId, isCompileFix);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.acceptSingleDiff")
    public static void acceptSingleDiff(@NotNull Project project, @NotNull BuiltinSingleDiffRequest request, CefQueryCallback callback) {
        if (project == null) {
            AgentHandler.$$$reportNull$$$0(39);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(40);
        }
        Boolean isCompileFix = switchActChatMap.getOrDefault(request.getChatId(), false);
        BuiltinDiffManager.getInstance((Project)project).acceptSingleDiff(request, isCompileFix);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.rejectSingleDiff")
    public static void rejectSingleDiff(@NotNull Project project, @NotNull BuiltinSingleDiffRequest request, CefQueryCallback callback) {
        if (project == null) {
            AgentHandler.$$$reportNull$$$0(41);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(42);
        }
        Boolean isCompileFix = switchActChatMap.getOrDefault(request.getChatId(), false);
        BuiltinDiffManager.getInstance((Project)project).rejectSingleDiff(request, isCompileFix);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.openDiff")
    public static void openDiff(@NotNull Project project, @NotNull BuiltinSingleDiffRequest request, CefQueryCallback callback) {
        if (project == null) {
            AgentHandler.$$$reportNull$$$0(43);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(44);
        }
        BuiltinDiffManager.getInstance((Project)project).openDiff(request);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.openHistoryDiff")
    public static void openHistoryDiff(@NotNull Project project, @NotNull BuiltinSingleDiffRequest request, CefQueryCallback callback) {
        if (project == null) {
            AgentHandler.$$$reportNull$$$0(45);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(46);
        }
        BuiltinDiffManager.getInstance((Project)project).openHistoryDiff(request);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.openFile")
    public static void openFile(@NotNull Project myProject, @NotNull AgentOpenFileRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(47);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(48);
        }
        String filePath = request.getFilePath();
        ApplicationManager.getApplication().invokeLater(() -> {
            boolean isFilePathEffective = FileUtils.openFileInEditor(myProject, filePath);
            if (!isFilePathEffective) {
                Messages.showErrorDialog((String)("File not found: " + filePath), (String)"Error");
            }
        });
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.uploadImage")
    public static void uploadImage(@NotNull Project myProject, @NotNull UploadImageParam uploadImageParam, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(49);
        }
        if (uploadImageParam == null) {
            AgentHandler.$$$reportNull$$$0(50);
        }
        ((AgentChatService)SingletonUtil.getInstance(AgentChatService.class, (Object[])new Object[0])).uploadImage(myProject, Boolean.valueOf(uploadImageParam.isEnableCompress()), callback);
    }

    @RequestMapping(value="agentChat.confirmMaxSteps")
    public static void confirmMaxSteps(@NotNull Project myProject, @NotNull MaxStepsConfirmRequest request, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(51);
        }
        if (request == null) {
            AgentHandler.$$$reportNull$$$0(52);
        }
        MaxStepsExceededEvent event = MaxStepsExceededEvent.createConfirmEvent((Project)myProject, (String)request.getChatId(), (boolean)request.getContinueExecute());
        MaxStepsConfirmProcessor.getInstance().onUserDecision((UserConfirmEvent)event);
        callback.success(Response.success());
    }

    @RequestMapping(value="agentChat.ackConfirm")
    public static void ackConfirm(@NotNull Project myProject, @NotNull JSONObject jsonObjectMessage, CefQueryCallback callback) {
        if (myProject == null) {
            AgentHandler.$$$reportNull$$$0(53);
        }
        if (jsonObjectMessage == null) {
            AgentHandler.$$$reportNull$$$0(54);
        }
        String chatId = jsonObjectMessage.getString("value");
        MessageEmitter.getInstance((Project)myProject).ackConfirm(chatId);
        callback.success(Response.success());
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "myProject";
                break;
            }
            case 1: 
            case 7: {
                objectArray2 = objectArray3;
                objectArray3[0] = "agentInfo";
                break;
            }
            case 3: {
                objectArray2 = objectArray3;
                objectArray3[0] = "agentId";
                break;
            }
            case 5: 
            case 28: 
            case 34: 
            case 36: 
            case 38: 
            case 54: {
                objectArray2 = objectArray3;
                objectArray3[0] = "jsonObjectMessage";
                break;
            }
            case 9: 
            case 11: 
            case 13: 
            case 15: 
            case 16: 
            case 20: 
            case 22: 
            case 24: 
            case 26: 
            case 30: 
            case 32: 
            case 40: 
            case 42: 
            case 44: 
            case 46: 
            case 48: 
            case 52: {
                objectArray2 = objectArray3;
                objectArray3[0] = "request";
                break;
            }
            case 18: {
                objectArray2 = objectArray3;
                objectArray3[0] = "toolInvokeRequest";
                break;
            }
            case 35: 
            case 37: 
            case 39: 
            case 41: 
            case 43: 
            case 45: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 50: {
                objectArray2 = objectArray3;
                objectArray3[0] = "uploadImageParam";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/cefrouter/handler/AgentHandler";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "addCustomAgent";
                break;
            }
            case 2: 
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "removeCustomAgent";
                break;
            }
            case 4: 
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "getAgentInfos";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "modifyAgent";
                break;
            }
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "modifyModelTokenUpperLimit";
                break;
            }
            case 10: 
            case 11: {
                objectArray = objectArray2;
                objectArray2[2] = "initChatAgent";
                break;
            }
            case 12: 
            case 13: {
                objectArray = objectArray2;
                objectArray2[2] = "destroyChatAgent";
                break;
            }
            case 14: 
            case 15: {
                objectArray = objectArray2;
                objectArray2[2] = "executeChat";
                break;
            }
            case 16: {
                objectArray = objectArray2;
                objectArray2[2] = "switchActChat";
                break;
            }
            case 17: 
            case 18: {
                objectArray = objectArray2;
                objectArray2[2] = "invokeTool";
                break;
            }
            case 19: 
            case 20: {
                objectArray = objectArray2;
                objectArray2[2] = "cancelStreaming";
                break;
            }
            case 21: 
            case 22: {
                objectArray = objectArray2;
                objectArray2[2] = "setSnapshotToolExecuteMode";
                break;
            }
            case 23: 
            case 24: {
                objectArray = objectArray2;
                objectArray2[2] = "addSessionWhiteCommand";
                break;
            }
            case 25: 
            case 26: {
                objectArray = objectArray2;
                objectArray2[2] = "setToolAutoExecuteMode";
                break;
            }
            case 27: 
            case 28: {
                objectArray = objectArray2;
                objectArray2[2] = "getAutoMcpToolSetting";
                break;
            }
            case 29: 
            case 30: {
                objectArray = objectArray2;
                objectArray2[2] = "addToWhiteList";
                break;
            }
            case 31: 
            case 32: {
                objectArray = objectArray2;
                objectArray2[2] = "removedFromWhitelist";
                break;
            }
            case 33: 
            case 34: {
                objectArray = objectArray2;
                objectArray2[2] = "getWhiteList";
                break;
            }
            case 35: 
            case 36: {
                objectArray = objectArray2;
                objectArray2[2] = "acceptAllDiff";
                break;
            }
            case 37: 
            case 38: {
                objectArray = objectArray2;
                objectArray2[2] = "rejectAllDiff";
                break;
            }
            case 39: 
            case 40: {
                objectArray = objectArray2;
                objectArray2[2] = "acceptSingleDiff";
                break;
            }
            case 41: 
            case 42: {
                objectArray = objectArray2;
                objectArray2[2] = "rejectSingleDiff";
                break;
            }
            case 43: 
            case 44: {
                objectArray = objectArray2;
                objectArray2[2] = "openDiff";
                break;
            }
            case 45: 
            case 46: {
                objectArray = objectArray2;
                objectArray2[2] = "openHistoryDiff";
                break;
            }
            case 47: 
            case 48: {
                objectArray = objectArray2;
                objectArray2[2] = "openFile";
                break;
            }
            case 49: 
            case 50: {
                objectArray = objectArray2;
                objectArray2[2] = "uploadImage";
                break;
            }
            case 51: 
            case 52: {
                objectArray = objectArray2;
                objectArray2[2] = "confirmMaxSteps";
                break;
            }
            case 53: 
            case 54: {
                objectArray = objectArray2;
                objectArray2[2] = "ackConfirm";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

