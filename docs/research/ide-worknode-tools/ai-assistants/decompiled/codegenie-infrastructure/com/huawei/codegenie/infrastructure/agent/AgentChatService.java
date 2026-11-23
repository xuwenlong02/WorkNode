/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.annotation.Singleton
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.intellij.openapi.project.Project
 *  dev.langchain4j.data.message.AiMessage
 *  dev.langchain4j.data.message.ChatMessage
 *  lombok.Generated
 *  org.apache.commons.lang3.ObjectUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.cef.callback.CefQueryCallback
 *  org.jetbrains.annotations.Nullable
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.agent;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.common.annotation.Singleton;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.infrastructure.agent.BaseAgent;
import com.huawei.codegenie.infrastructure.agent.SessionManager;
import com.huawei.codegenie.infrastructure.agent.model.AgentConfig;
import com.huawei.codegenie.infrastructure.agent.model.AgentContext;
import com.huawei.codegenie.infrastructure.agent.model.AgentExecutionState;
import com.huawei.codegenie.infrastructure.agent.model.dto.AgentChatRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.CancelChatRequest;
import com.huawei.codegenie.infrastructure.agent.model.dto.DestroyAgentRequest;
import com.huawei.codegenie.infrastructure.agentic.AgentBuilder;
import com.huawei.codegenie.infrastructure.commands.model.Command;
import com.huawei.codegenie.infrastructure.commands.service.CommandService;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import com.huawei.codegenie.infrastructure.llm.ModelConfigService;
import com.huawei.codegenie.infrastructure.llm.clients.MessageEmitter;
import com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageResponse;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.llm.processor.ToolCallbackProcessor;
import com.huawei.codegenie.infrastructure.service.XiaoYiRagToolService;
import com.huawei.codegenie.infrastructure.utils.LocalFileUtil;
import com.intellij.openapi.project.Project;
import dev.langchain4j.data.message.AiMessage;
import dev.langchain4j.data.message.ChatMessage;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.locks.ReentrantLock;
import lombok.Generated;
import org.apache.commons.lang3.ObjectUtils;
import org.apache.commons.lang3.StringUtils;
import org.cef.callback.CefQueryCallback;
import org.jetbrains.annotations.Nullable;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

@Singleton
public class AgentChatService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(AgentChatService.class);
    private final Map<String, BaseAgent> agentMap;
    private final SessionManager sessionManager;
    private final Map<String, ReentrantLock> enhancementChatLocks = new ConcurrentHashMap<String, ReentrantLock>();

    private AgentChatService() {
        this.agentMap = new ConcurrentHashMap<String, BaseAgent>();
        this.sessionManager = SessionManager.getInstance();
    }

    public String initAgent(AgentConfig request) {
        BaseAgent agent;
        this.validParameter(request.getAgent(), request.getModel(), request.getProject(), "Agent initialization error, request parameter is invalid");
        String agentModelKey = this.getAgentModelKey(request.getAgent(), request.getModel(), request.getProject().getLocationHash());
        if (this.agentMap.containsKey(agentModelKey)) {
            this.destroyAgent(new DestroyAgentRequest(request.getProject(), request.getAgent(), request.getModel(), null));
        }
        if (null == (agent = AgentBuilder.createAgent(request))) {
            throw new AIRuntimeException("Create agent error, agent type is null");
        }
        this.agentMap.put(agentModelKey, agent);
        AgentContext context = agent.createTask(request.getChatId(), request.getNeedPersistStore());
        this.sessionManager.putAgentModelKeyToChatId(agentModelKey, context.getChatId());
        this.sessionManager.putContext(context.getChatId(), context);
        return context.getChatId();
    }

    public AgentContext chat(AgentChatRequest request) {
        return this.chat(request, false);
    }

    /*
     * WARNING - Removed try catching itself - possible behaviour change.
     */
    private AgentContext chat(AgentChatRequest request, boolean isOperationTest) {
        log.info("Agent chat start, chatId: {}, agent: {}, thread: {}", new Object[]{request.getChatId(), request.getAgent(), Thread.currentThread().getName()});
        this.validParameter(request.getAgent(), request.getModel(), request.getProject(), "Agent chat error, request parameter is invalid");
        BaseAgent agent = this.agentMap.get(this.getAgentModelKey(request.getAgent(), request.getModel(), request.getProject().getLocationHash()));
        if (null == agent) {
            throw new AIRuntimeException(String.format(Locale.ROOT, "Agent chat error, agent: %s not exists", request.getAgent() + "@" + request.getModel()));
        }
        ReentrantLock lock = this.getReentrantLockForAskEnhancement(request);
        Command command = this.getCommand(request);
        AgentContext context = this.sessionManager.getContext(request.getChatId());
        if (ObjectUtils.isEmpty((Object)request.getIsApiChangeFix())) {
            request.setIsApiChangeFix(false);
        }
        try {
            String sessionId = UUID.randomUUID().toString().replace("-", "").toLowerCase();
            context.setSessionId(sessionId);
            context.setAgentExecutionState(AgentExecutionState.CHAT);
            context.setMenuTask(request.getMenuTask());
            context.writeRetrievedKnowledgeBases(request.getKnowledgeBaseList()).writeRetrievedFiles(request.getSelectedFileList()).writeUserInput(request.getUserInput(), request.getReAnswer()).writeIsApiChangeFix(request.getIsApiChangeFix()).writeApiChangeFixContext(request.getApiChangeFixContext()).writeState("enableThinking", request.getEnableThinking()).writeState("imageInput", request.getImageInput()).writeCommand(command).writePromptReferenceContext(request.getPromptReferenceContext()).setModel(request.getModel());
            if (isOperationTest) {
                context.writeState("debugging", true);
            }
            agent.executeTask(context);
            this.sendCompletionResponse(request, context, sessionId);
        }
        finally {
            if (lock != null) {
                log.info("Releasing chat lock, chatId: {}, thread: {}", (Object)request.getChatId(), (Object)Thread.currentThread().getName());
                lock.unlock();
                this.enhancementChatLocks.remove(request.getChatId());
            }
        }
        return context;
    }

    private ReentrantLock getReentrantLockForAskEnhancement(AgentChatRequest request) {
        ReentrantLock lock;
        String agentName = request.getAgent();
        boolean needLock = AgentType.HARMONYOS_ASK_ENHANCEMENT_AGENT.getType().equals(agentName);
        ReentrantLock reentrantLock = lock = needLock ? this.enhancementChatLocks.computeIfAbsent(request.getChatId(), k -> new ReentrantLock()) : null;
        if (lock != null) {
            lock.lock();
            log.info("Chat lock acquired, chatId: {}, agent: {}, thread: {}", new Object[]{request.getChatId(), request.getAgent(), Thread.currentThread().getName()});
        }
        return lock;
    }

    public List<ChatMessage> debuggingChat(Project project, String request) {
        if (project == null || StringUtils.isEmpty((CharSequence)request)) {
            log.warn("[Debug] project or request is empty");
            return Collections.emptyList();
        }
        try {
            AgentChatRequest agentChatRequest = (AgentChatRequest)JSONObject.parseObject((String)request, AgentChatRequest.class);
            agentChatRequest.setProject(project);
            AgentConfig agentConfig = AgentConfig.builder().agent(agentChatRequest.getAgent()).model(agentChatRequest.getModel()).type(agentChatRequest.getType()).build();
            agentConfig.setProject(project);
            ModelParameter modelParameter = ModelConfigService.getInstance().getModelParameter(agentConfig.getModel());
            agentConfig.setModelParameter(null == modelParameter ? ModelConfigService.getInstance().getDefaultParameter() : modelParameter);
            agentConfig.setNeedPersistStore(true);
            String chatId = this.initAgent(agentConfig);
            agentChatRequest.setChatId(chatId);
            return this.chat(agentChatRequest, true).getChatMemory().messages();
        }
        catch (JSONException e) {
            log.warn("[Debug] parse failed");
            return Collections.emptyList();
        }
    }

    @Nullable
    private Command getCommand(AgentChatRequest request) {
        if (request.getMetaData() == null || request.getMetaData().isEmpty()) {
            return null;
        }
        String type = request.getMetaData().getOrDefault("type", "").toString();
        if (!"command".equals(type)) {
            return null;
        }
        String commandId = request.getMetaData().getOrDefault("commandIdentifier", "").toString();
        CommandService service = (CommandService)request.getProject().getService(CommandService.class);
        return service.getCommand(commandId);
    }

    private void sendCompletionResponse(AgentChatRequest request, AgentContext context, String sessionId) {
        Optional<String> linkOptions;
        if (AgentType.HARMONYOS_ASK_ENHANCEMENT_SUB_AGENT.getType().equals(request.getAgent())) {
            return;
        }
        if (this.abnormalCompletionForAskEnhancement(request, context, sessionId)) {
            return;
        }
        Project project = request.getProject();
        LLMResponse finalResponse = context.getFinalLLMResponse();
        String finalText = Optional.ofNullable(finalResponse.getAiMessage()).map(AiMessage::text).orElse(null);
        if (StringUtils.isNotEmpty((CharSequence)finalText) && (linkOptions = XiaoYiRagToolService.getInstance(request.getProject()).decorateReferenceLinks(request.getChatId(), finalText)).isPresent()) {
            log.info("Agent chat: There is recommended reading information");
            MessageResponse finalMessageResponse = MessageResponse.addTextResponse(context.getChatId(), finalResponse.getMessageId(), linkOptions.get());
            MessageEmitter.getInstance(project).receiveMessageChunk(finalMessageResponse);
        }
        XiaoYiRagToolService.getInstance(request.getProject()).removeBigSearchRecord(request.getChatId());
        MessageResponse stopResponse = MessageResponse.stop(context.getChatId(), finalResponse.getMessageId(), request.getMenuTask());
        MessageEmitter.getInstance(project).receiveMessageChunk(stopResponse);
        MessageEmitter.getInstance(project).stop(false);
        log.info("Agent chat completed, messageId: {}", (Object)finalResponse.getMessageId());
    }

    private boolean abnormalCompletionForAskEnhancement(AgentChatRequest request, AgentContext context, String sessionId) {
        if (!AgentType.HARMONYOS_ASK_ENHANCEMENT_AGENT.getType().equals(request.getAgent())) {
            return false;
        }
        AgentContext currentContext = this.sessionManager.getContext(context.getChatId());
        if (currentContext != context || !sessionId.equals(currentContext.getSessionId())) {
            log.info("Context replaced or session changed, skip completion response. chatId: {}, contextReplaced: {}, expected: {}, actual: {}", new Object[]{context.getChatId(), currentContext != context, sessionId, currentContext == null ? "null" : currentContext.getSessionId()});
            return true;
        }
        if (AgentExecutionState.USER_CANCELED.equals((Object)context.getAgentExecutionState())) {
            log.info("Task cancelled by user, skip completion response. chatId: {}", (Object)context.getChatId());
            return true;
        }
        return false;
    }

    public void destroyAgent(DestroyAgentRequest request) {
        this.validParameter(request.getAgent(), request.getModel(), request.getProject(), "Agent destroy error, request parameter is invalid");
        log.info("Agent destroy, agentName: {}, model: {}", (Object)request.getAgent(), (Object)request.getModel());
        String agentModelKey = this.getAgentModelKey(request.getAgent(), request.getModel(), request.getProject().getLocationHash());
        this.agentMap.remove(agentModelKey);
        this.sessionManager.clear(agentModelKey);
        ToolCallbackProcessor.getInstance().clear(request.getChatId());
    }

    public void cancelChatStreaming(CancelChatRequest request) {
        this.validParameter(request.getAgent(), request.getModel(), request.getProject(), "Agent destroy error, request parameter is invalid");
        log.info("Agent chat cancel, agentName: {}", (Object)request.getAgent());
        BaseAgent agent = this.agentMap.get(this.getAgentModelKey(request.getAgent(), request.getModel(), request.getProject().getLocationHash()));
        if (null == agent) {
            log.warn("Agent chat cancel error, agent: {} not exists", (Object)request.getAgent());
            return;
        }
        agent.cancelStreamingChat(this.sessionManager.getContext(request.getChatId()));
        MessageEmitter.getInstance(request.getProject()).stop(true);
    }

    private void validParameter(String agentName, String modelName, Project project, String errorMessage) {
        if (null == agentName || null == modelName || null == project) {
            throw new AIRuntimeException(errorMessage);
        }
    }

    private String getAgentModelKey(String agentName, String modelName, String hash) {
        return agentName + "@" + modelName + "@" + hash;
    }

    public void uploadImage(Project project, Boolean enableCompress, CefQueryCallback callback) {
        LocalFileUtil.uploadImage(project, enableCompress, imageInfo -> callback.success(new JSONObject().fluentPut("data", imageInfo).toString()));
    }

    @Generated
    public Map<String, BaseAgent> getAgentMap() {
        return this.agentMap;
    }

    @Generated
    public SessionManager getSessionManager() {
        return this.sessionManager;
    }
}

