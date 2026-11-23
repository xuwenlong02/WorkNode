/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSON
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.alibaba.fastjson2.JSONWriter$Feature
 *  com.huawei.codegenie.common.deveco.trace.OperationInfo
 *  com.huawei.codegenie.common.deveco.trace.RagTraceInfo
 *  com.huawei.codegenie.common.deveco.trace.TraceUtils
 *  com.huawei.codegenie.common.deveco.trace.tracebean.AiAgentRequest
 *  com.huawei.codegenie.common.deveco.trace.tracebean.ModelProviderTrace
 *  com.huawei.codegenie.common.deveco.trace.tracebean.ModelProviderTrace$ModelProviderTraceBuilder
 *  com.huawei.codegenie.common.i18n.ChatI18nBundle
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.util.CommonUtil
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.huawei.codegenie.common.util.SingletonUtil
 *  com.intellij.openapi.project.Project
 *  dev.langchain4j.agent.tool.ToolExecutionRequest
 *  dev.langchain4j.agent.tool.ToolSpecification
 *  dev.langchain4j.data.message.AiMessage
 *  dev.langchain4j.data.message.ChatMessage
 *  dev.langchain4j.data.message.SystemMessage
 *  dev.langchain4j.data.message.ToolExecutionResultMessage
 *  dev.langchain4j.data.message.UserMessage
 *  dev.langchain4j.exception.HttpException
 *  dev.langchain4j.exception.TimeoutException
 *  dev.langchain4j.http.client.HttpRequest
 *  dev.langchain4j.http.client.SuccessfulHttpResponse
 *  dev.langchain4j.http.client.jdk.JdkHttpClient
 *  dev.langchain4j.memory.ChatMemory
 *  dev.langchain4j.model.output.FinishReason
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.agentic.executor;

import com.alibaba.fastjson2.JSON;
import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.alibaba.fastjson2.JSONWriter;
import com.huawei.codegenie.common.deveco.trace.OperationInfo;
import com.huawei.codegenie.common.deveco.trace.RagTraceInfo;
import com.huawei.codegenie.common.deveco.trace.TraceUtils;
import com.huawei.codegenie.common.deveco.trace.tracebean.AiAgentRequest;
import com.huawei.codegenie.common.deveco.trace.tracebean.ModelProviderTrace;
import com.huawei.codegenie.common.i18n.ChatI18nBundle;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.util.CommonUtil;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.common.util.SingletonUtil;
import com.huawei.codegenie.infrastructure.agent.AbstractAgent;
import com.huawei.codegenie.infrastructure.agent.CodeReviewSubAgent;
import com.huawei.codegenie.infrastructure.agent.SubAgentManager;
import com.huawei.codegenie.infrastructure.agent.model.AgentContext;
import com.huawei.codegenie.infrastructure.agent.model.AgentExecutionState;
import com.huawei.codegenie.infrastructure.agent.model.AgentTopics;
import com.huawei.codegenie.infrastructure.agentic.executor.AgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.CustomAgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.DefaultAgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.HarmonyOSAgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.HarmonyOSAskAgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.HarmonyOSAskEnhancementAgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.HarmonyOSAskEnhancementSubAgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.NoPrintStreamingBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.RepairAgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.executor.SubAgentBehavior;
import com.huawei.codegenie.infrastructure.agentic.trace.TraceAskRequestService;
import com.huawei.codegenie.infrastructure.agentic.trace.TraceAskTaskFactory;
import com.huawei.codegenie.infrastructure.commands.service.CommandService;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import com.huawei.codegenie.infrastructure.enums.BuiltInTool;
import com.huawei.codegenie.infrastructure.enums.ErrorType;
import com.huawei.codegenie.infrastructure.enums.ModelProtocol;
import com.huawei.codegenie.infrastructure.enums.TaskName;
import com.huawei.codegenie.infrastructure.factory.HttpRequestFactory;
import com.huawei.codegenie.infrastructure.llm.LLMService;
import com.huawei.codegenie.infrastructure.llm.clients.MessageEmitter;
import com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageResponse;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.llm.model.bo.NotificationResponse;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolCallBackEvent;
import com.huawei.codegenie.infrastructure.llm.model.tools.ToolExecuteStatus;
import com.huawei.codegenie.infrastructure.llm.model.vo.ErrorDetail;
import com.huawei.codegenie.infrastructure.llm.processor.ToolCallbackProcessor;
import com.huawei.codegenie.infrastructure.memorysystem.core.langchain4j.LongTermChatMemory;
import com.huawei.codegenie.infrastructure.prompt.MultiContextPromptBuilder;
import com.huawei.codegenie.infrastructure.rule.process.RulePromptProcessor;
import com.huawei.codegenie.infrastructure.service.XiaoYiRagToolService;
import com.huawei.codegenie.infrastructure.tools.builtin.parameter.InvalidToolParameter;
import com.huawei.codegenie.infrastructure.tools.builtin.parameter.XiaoYiBigSearchParameter;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.CodeBlockStreamExtractor;
import com.huawei.codegenie.infrastructure.utils.confirm.event.MaxStepsExceededEvent;
import com.huawei.codegenie.infrastructure.utils.confirm.event.UserConfirmEvent;
import com.huawei.codegenie.infrastructure.utils.confirm.impl.MaxStepsConfirmProcessor;
import com.huawei.codegenie.infrastructure.utils.proxy.ProxyConfiguratorFactory;
import com.intellij.openapi.project.Project;
import dev.langchain4j.agent.tool.ToolExecutionRequest;
import dev.langchain4j.agent.tool.ToolSpecification;
import dev.langchain4j.data.message.AiMessage;
import dev.langchain4j.data.message.ChatMessage;
import dev.langchain4j.data.message.SystemMessage;
import dev.langchain4j.data.message.ToolExecutionResultMessage;
import dev.langchain4j.data.message.UserMessage;
import dev.langchain4j.exception.HttpException;
import dev.langchain4j.exception.TimeoutException;
import dev.langchain4j.http.client.HttpRequest;
import dev.langchain4j.http.client.SuccessfulHttpResponse;
import dev.langchain4j.http.client.jdk.JdkHttpClient;
import dev.langchain4j.memory.ChatMemory;
import dev.langchain4j.model.output.FinishReason;
import java.time.Duration;
import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;
import java.util.Objects;
import java.util.Optional;
import java.util.Set;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ExecutionException;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class AgentExecutor {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(AgentExecutor.class);
    private static final int MAX_TOOL_LIST = 500;
    private static final int MAX_RETRY_TIMES = 3;
    private static final int MAX_RAG_CONTENT_LENGTH = 1000;
    private static final String INNER = "inner";
    private static final Set<ErrorType> NEED_RETRY_ERRORS = EnumSet.of(ErrorType.TIMEOUT_ERROR, ErrorType.USER_RATE_LIMIT, ErrorType.MODEL_SERVICE_RATE_LIMIT);
    private static final Set<ErrorType> NEED_QUEUE_ERRORS = EnumSet.of(ErrorType.WAITING_IN_LINE);
    protected final Project project;
    protected final String name;
    protected final LLMService llmService;
    protected final ModelParameter modelParameter;
    protected final List<String> agentTools;
    protected final List<String> mcpServers;
    protected final AgentType agentType;
    protected List<ChatMessage> initialMessages;
    protected final int maxOperationSteps;

    public AgentExecutor(AbstractAgent agent) {
        AssertUtil.ensureNotNull(agent);
        this.name = agent.name();
        AssertUtil.ensureNotNull(this.name);
        this.project = agent.getProject();
        AssertUtil.ensureNotNull(this.project);
        this.modelParameter = agent.getModelParameter();
        AssertUtil.ensureNotNull(this.modelParameter);
        this.llmService = agent.getLlmService();
        AssertUtil.ensureNotNull(this.llmService);
        this.agentType = agent.getType();
        this.agentTools = agent.getAgentTools();
        this.mcpServers = agent.getMcpServers();
        this.maxOperationSteps = 100;
    }

    private AgentBehavior getBehavior() {
        return switch (this.agentType) {
            case AgentType.HARMONYOS_ACT_AGENT -> new HarmonyOSAgentBehavior(this.project, this.llmService);
            case AgentType.HARMONYOS_ASK_AGENT -> new HarmonyOSAskAgentBehavior(this.project, this.llmService);
            case AgentType.HARMONYOS_ASK_ENHANCEMENT_AGENT -> new HarmonyOSAskEnhancementAgentBehavior(this.project, this.llmService);
            case AgentType.HARMONYOS_ASK_ENHANCEMENT_SUB_AGENT -> new HarmonyOSAskEnhancementSubAgentBehavior(this.project, this.llmService);
            case AgentType.CUSTOM -> new CustomAgentBehavior(this.project, this.llmService);
            case AgentType.HARMONYOS_DEEP_READ -> new SubAgentBehavior(this.project, this.llmService);
            case AgentType.NOPRINT_AGENT -> new NoPrintStreamingBehavior(this.project, this.llmService);
            case AgentType.REPAIR_AGENT -> new RepairAgentBehavior(this.project, this.llmService);
            default -> new DefaultAgentBehavior(this.project, this.llmService);
        };
    }

    private long prepareExecute(AgentContext context) {
        this.traceInit(context);
        this.retrieveInformation(context);
        this.checkRuleEnable(context);
        long startTime = System.currentTimeMillis();
        this.publishChatEvent(false);
        return startTime;
    }

    public AgentContext executeTask(AgentContext context) {
        AgentBehavior agentBehavior = this.getBehavior();
        long startTime = this.prepareExecute(context);
        List<ToolSpecification> tools = this.getToolSpecifications(agentBehavior, context);
        TaskState taskState = new TaskState();
        if (this.name.equals(TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType())) {
            this.executeHarmonyChatEnhancementTask(context, agentBehavior, tools, taskState);
        } else if (this.name.equals(TaskName.HARMONY_OS_CHAT_ENHANCEMENT_SUB.getType())) {
            taskState.step = this.maxOperationSteps - 5;
            this.executeHarmonyChatEnhancementSubTask(context, agentBehavior, tools, taskState);
        } else {
            this.executeTask(context, agentBehavior, tools, taskState);
        }
        if (INNER.equals(this.modelParameter.getProtocol())) {
            log.info("Exit queue for chatId: {}, sessionId: {}, modelId: {}", new Object[]{context.getChatId(), context.getSessionId(), this.modelParameter.getModel()});
            this.exitSessionQueue(context.getChatId(), context.getSessionId(), this.modelParameter.getModel());
        }
        this.postExecuteTask(context, startTime);
        return context;
    }

    private void executeHarmonyChatEnhancementTask(AgentContext context, AgentBehavior agentBehavior, List<ToolSpecification> tools, TaskState taskState) {
        log.info("[{}] Start the first phase of pre RAG search and code generation, chatId: {}", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), (Object)context.getChatId());
        AgentExecutor.initInvocationState(context);
        List<ChatMessage> messages = this.prepareMessages(context, agentBehavior, tools);
        this.preparePhase1RagUserPrompt(context);
        this.coreTask(context, agentBehavior, new ArrayList<ToolSpecification>(), taskState, messages);
        if (AgentExecutionState.USER_CANCELED.equals((Object)context.getAgentExecutionState())) {
            return;
        }
        log.info("[{}] End The first phase of pre RAG search and code generation, chatId: {}", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), (Object)context.getChatId());
        String firstAnswer = context.getFinalResponse();
        context.writeState("harmonyOsChatEnhancementFirstAnswer", firstAnswer);
        long startSubAgentExtraTime = System.currentTimeMillis();
        String finalAnswer = this.processCodeCheck(context, firstAnswer);
        String messageId = context.readState("harmonyOsChatEnhancementMessageId", "");
        if (!Objects.equals(finalAnswer, firstAnswer) && StringUtils.isNotBlank((CharSequence)messageId)) {
            LLMResponse finalLLMResponse = context.getFinalLLMResponse();
            finalLLMResponse.setAiMessage(new AiMessage(finalAnswer));
            context.setFinalLLMResponse(finalLLMResponse);
            context.setFinalResponse(finalAnswer);
            MessageResponse msgResp = MessageResponse.addTextResponse(context.getChatId(), messageId, finalAnswer);
            MessageEmitter.getInstance(this.project).receiveMessageChunk(msgResp);
        }
        long subAgentExtraTime = System.currentTimeMillis() - startSubAgentExtraTime;
        context.writeState("SUB_AGENT_EXTRA_TIME", subAgentExtraTime);
        log.info("[{}] End The two phase of sub agent check and fix code, chatId: {}", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), (Object)context.getChatId());
    }

    private static void initInvocationState(AgentContext context) {
        context.writeState("harmonyOsChatEnhancementFirstAnswer", null);
        context.writeState("harmonyOsChatEnhancementMessageId", UUID.randomUUID().toString().replace("-", ""));
        context.setFinalResponse("");
    }

    private static void clearInvocationState(AgentContext context, String agentName) {
        if (!agentName.equals(TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType())) {
            return;
        }
        context.writeState("harmonyOsChatEnhancementMessageId", null);
        context.writeState("TRACE_PRE_RAG_INFO", null);
        context.writeState("TRACE_LLM_INFO", null);
        context.writeState("SUB_AGENT_TRACE_INFO", null);
        context.writeState("SUB_AGENT_EXTRA_TIME", null);
        context.writeState("TRACE_TOOL_INFO", null);
    }

    private void preparePhase1RagUserPrompt(AgentContext context) {
        String userQuestion = context.getSnapshotQuestion();
        String retrievedInformation = this.invokePreRagTool(context);
        String ragUserPrompt = HarmonyOSAskEnhancementAgentBehavior.buildPhase1RagUserPrompt(userQuestion, retrievedInformation);
        context.setSnapshotQuestion(ragUserPrompt);
        context.getSnapshotMessages().removeIf(message -> message instanceof UserMessage);
        context.getSnapshotMessages().add((ChatMessage)UserMessage.userMessage((String)context.getSnapshotQuestion()));
    }

    private String invokePreRagTool(AgentContext context) {
        log.info("[{}] Start the first phase of pre RAG search, chatId: {}", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), (Object)context.getChatId());
        long startTime = System.currentTimeMillis();
        XiaoYiBigSearchParameter parameter = new XiaoYiBigSearchParameter();
        parameter.setQuestion(context.getSnapshotQuestion());
        ToolExecutionRequest preRagRequest = ToolExecutionRequest.builder().name(BuiltInTool.BUILTIN_PRE_WEB_RAG.getName()).arguments(JSONObject.toJSONString((Object)parameter, (JSONWriter.Feature[])new JSONWriter.Feature[0])).build();
        List<ToolExecutionRequest> preRagRequests = Collections.singletonList(preRagRequest);
        AiMessage preRagAiMessage = new AiMessage(preRagRequests);
        AgentBehavior agentBehavior = this.getBehavior();
        List<ToolCallBackEvent> toolCallBackEvents = agentBehavior.handleToolCall(preRagAiMessage, context, this);
        String retrievedInformation = CollectionUtils.isNotEmpty(toolCallBackEvents) && toolCallBackEvents.size() == 1 && toolCallBackEvents.getFirst().getStatus() == ToolExecuteStatus.SUCCESS ? toolCallBackEvents.getFirst().getToolResult() : "";
        List ragInfoList = context.readState("TRACE_PRE_RAG_INFO", new ArrayList());
        ragInfoList.add(System.currentTimeMillis() - startTime);
        context.writeState("TRACE_PRE_RAG_INFO", ragInfoList);
        log.info("[{}] The first phase of pre RAG search success, chatId: {}", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), (Object)context.getChatId());
        return retrievedInformation;
    }

    private String processCodeCheck(AgentContext context, String firstAnswer) {
        SubAgentManager.getInstance().waitForAll(context.getChatId());
        List<CodeReviewSubAgent.SubAgentResult> results = SubAgentManager.getInstance().getCompletedResults(context.getChatId());
        if (results.isEmpty()) {
            log.info("[{}] Code check and fix result is empty, chatId: {}", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), (Object)context.getChatId());
            return firstAnswer;
        }
        List<AgentContext> subAgentContext = results.stream().map(CodeReviewSubAgent.SubAgentResult::getSubAgentContext).toList();
        context.writeState("SUB_AGENT_TRACE_INFO", subAgentContext);
        String finalResponse = ((CodeBlockStreamExtractor)SingletonUtil.getInstance(CodeBlockStreamExtractor.class, (Object[])new Object[0])).replaceCodeBlocks(firstAnswer, results);
        SubAgentManager.getInstance().cancelPendingTasks(context.getChatId());
        SubAgentManager.getInstance().cleanupSession(context.getChatId());
        ((CodeBlockStreamExtractor)SingletonUtil.getInstance(CodeBlockStreamExtractor.class, (Object[])new Object[0])).cleanup(context.getChatId());
        return finalResponse;
    }

    private void executeHarmonyChatEnhancementSubTask(AgentContext context, AgentBehavior agentBehavior, List<ToolSpecification> tools, TaskState taskState) {
        List<ChatMessage> messages = this.prepareMessages(context, agentBehavior, tools);
        while (taskState.step < this.maxOperationSteps) {
            context.setStep(taskState.step);
            LLMResponse response = this.executeSingleRequest(context, agentBehavior, messages, tools);
            if (!this.validateResponse(response, context)) break;
            this.handleResponseProcessing(response, context);
            messages = this.getNextChatMessages(response, context);
            if (CollectionUtils.isEmpty(messages)) break;
            if (taskState.step == this.maxOperationSteps) {
                this.cancelStreamingChat(context.getChatId());
                break;
            }
            ++taskState.step;
        }
    }

    private void executeTask(AgentContext context, AgentBehavior agentBehavior, List<ToolSpecification> tools, TaskState taskState) {
        List<ChatMessage> messages = this.prepareMessages(context, agentBehavior, tools);
        this.coreTask(context, agentBehavior, tools, taskState, messages);
    }

    private void coreTask(AgentContext context, AgentBehavior agentBehavior, List<ToolSpecification> tools, TaskState taskState, List<ChatMessage> messages) {
        List<ChatMessage> tmpMessages = messages;
        while (taskState.step <= this.maxOperationSteps) {
            context.setStep(taskState.step);
            LLMResponse response = this.executeSingleRequest(context, agentBehavior, tmpMessages, tools);
            if (this.needQueue(response)) {
                taskState.queueRequestCount += 2;
                this.sendQueueMessage(response);
                if (this.executeQueueSleep(taskState.queueRequestCount, context, response, context.getChatId())) continue;
                break;
            }
            this.sendQueueExitMessage(response);
            if (this.needRetry(context.getChatId(), response)) {
                if (taskState.retryTimes >= 3) {
                    this.sendErrorMessage(response, context);
                    this.sendRetryErrorMessage(context.getChatId());
                    break;
                }
                ++taskState.retryTimes;
                if (this.executeSleep(taskState.retryTimes, context, response, context.getChatId())) continue;
                break;
            }
            this.sendRetrySuccessMessage(context.getChatId(), taskState.retryTimes);
            taskState.retryTimes = 0;
            if (!this.validateResponse(response, context)) break;
            this.handleResponseProcessing(response, context);
            AgentExecutor.removeRAGContent(context, agentBehavior, taskState, tmpMessages);
            tmpMessages = this.getNextChatMessages(response, context);
            if (CollectionUtils.isEmpty(tmpMessages)) break;
            if (taskState.step == this.maxOperationSteps) {
                if (this.isContinueWhenExceedMaxSteps(context.getChatId())) {
                    taskState.step = 1;
                    continue;
                }
                this.cancelStreamingChat(context.getChatId());
                break;
            }
            ++taskState.step;
        }
    }

    private static void removeRAGContent(AgentContext context, AgentBehavior agentBehavior, TaskState taskState, List<ChatMessage> tmpMessages) {
        if (agentBehavior instanceof HarmonyOSAskEnhancementAgentBehavior && taskState.step == 1) {
            context.setSnapshotQuestion(context.getOriginQuestion());
            for (int i = 0; i < tmpMessages.size(); ++i) {
                ChatMessage message = tmpMessages.get(i);
                if (!(message instanceof UserMessage)) continue;
                tmpMessages.set(i, (ChatMessage)new UserMessage(context.getOriginQuestion()));
            }
            ChatMemory chatMemory = context.getChatMemory();
            chatMemory.set(tmpMessages);
            context.setChatMemory(chatMemory);
        }
    }

    private void handleResponseProcessing(LLMResponse response, AgentContext context) {
        this.validateAndFixResponse(response, context);
        this.updateTokenUsage(response, context);
        this.updateMessageHistory(response, context);
    }

    private LLMResponse executeSingleRequest(AgentContext context, AgentBehavior agentBehavior, List<ChatMessage> messages, List<ToolSpecification> tools) {
        log.info(CommonUtil.ANALYSIS, "[{}]chat {} step start, chatId: {}", new Object[]{CommonUtil.ANALYSIS, context.getStep(), context.getChatId()});
        long startTime = System.currentTimeMillis();
        LLMResponse response = agentBehavior.buildAndSendRequest(messages, context, tools);
        AgentExecutor.traceLlmInfo(context, agentBehavior, startTime);
        log.info(CommonUtil.ANALYSIS, "[{}]chat {} step end, chatId: {}", new Object[]{CommonUtil.ANALYSIS, context.getStep(), context.getChatId()});
        return response;
    }

    private static void traceLlmInfo(AgentContext context, AgentBehavior agentBehavior, long startTime) {
        if (!(agentBehavior instanceof HarmonyOSAskEnhancementAgentBehavior)) {
            return;
        }
        List llmInfoList = context.readState("TRACE_LLM_INFO", new ArrayList());
        llmInfoList.add(System.currentTimeMillis() - startTime);
        context.writeState("TRACE_LLM_INFO", llmInfoList);
    }

    private List<ToolSpecification> getToolSpecifications(AgentBehavior agentBehavior, AgentContext context) {
        return this.supportsToolCalling() ? agentBehavior.initializeTools(context, this.agentTools, this.mcpServers) : new ArrayList<ToolSpecification>();
    }

    private void exitSessionQueue(String chatId, String sessionId, String modelId) {
        try {
            JdkHttpClient jdkHttpClient = ProxyConfiguratorFactory.buildConfig().generateBuilder().connectTimeout(Duration.ofMillis(5000L)).build();
            HttpRequest request = HttpRequestFactory.buildPostExitSessionQueueRequest(chatId, sessionId, modelId);
            SuccessfulHttpResponse httpResponse = jdkHttpClient.execute(request);
            AssertUtil.ensureEqual(200, httpResponse.statusCode(), "Exit queue failed", new Object[0]);
        }
        catch (HttpException | TimeoutException e) {
            log.error("Exit queue failed for session: {}, model: {}", new Object[]{sessionId, modelId, e});
        }
        catch (RuntimeException e) {
            log.error("Exit queue failed for session: {}, model: {}", new Object[]{sessionId, modelId, e});
        }
    }

    private boolean executeSleep(int retryTimes, AgentContext context, LLMResponse response, String chatId) {
        try {
            int waitMillis = 60000 * (2 * retryTimes - 1);
            this.sleepWithCancellation(waitMillis, context);
            return true;
        }
        catch (InterruptedException e) {
            log.info("Task cancelled by user");
            context.setFinalLLMResponse(response);
            this.cancelStreamingChat(chatId);
            return false;
        }
    }

    private boolean executeQueueSleep(int queueRequestCount, AgentContext context, LLMResponse response, String chatId) {
        try {
            int waitMillis = Math.min(1000 * queueRequestCount, 101000);
            this.sleepWithCancellation(waitMillis, context);
            return true;
        }
        catch (InterruptedException e) {
            log.info("Task cancelled by user");
            this.sendQueueExitMessage(response);
            context.setFinalLLMResponse(response);
            this.cancelStreamingChat(chatId);
            return false;
        }
    }

    private void sleepWithCancellation(int millis, AgentContext context) throws InterruptedException {
        int sleepTime;
        int checkInterval = 1000;
        for (int remaining = millis; remaining > 0; remaining -= sleepTime) {
            if (AgentExecutionState.STOP.equals((Object)context.getAgentExecutionState()) || AgentExecutionState.USER_CANCELED.equals((Object)context.getAgentExecutionState())) {
                throw new InterruptedException();
            }
            sleepTime = Math.min(checkInterval, remaining);
            Thread.sleep(sleepTime);
        }
    }

    private void postExecuteTask(AgentContext context, long startTime) {
        log.info(CommonUtil.ANALYSIS, "[{}]chat end, chatId: {}", (Object)CommonUtil.ANALYSIS, (Object)context.getChatId());
        long firstResponseTime = MessageEmitter.getInstance(this.project).getFirstResponseTime();
        if (firstResponseTime > 0L) {
            context.setFirstResponseTime(firstResponseTime - startTime);
        }
        context.setExecuteTime(System.currentTimeMillis() - startTime);
        this.publishChatEvent(true);
        this.traceRequest(context);
        AgentExecutor.clearInvocationState(context, this.name);
    }

    private void traceRequest(AgentContext context) {
        Object object;
        Object object2;
        if (!context.hasState("TRACE_AGENT_TYPE") || !((object2 = context.readState("TRACE_AGENT_TYPE")) instanceof String)) {
            return;
        }
        String agentTypeName = (String)object2;
        if ("harmony_os_chat_Enhancement_Sub".equals(agentTypeName)) {
            return;
        }
        List<OperationInfo> operationInfoList = null;
        if (context.hasState("TRACE_TOOL_INFO") && (object = context.readState("TRACE_TOOL_INFO")) instanceof List) {
            List toolInfos = (List)object;
            operationInfoList = toolInfos.stream().filter(OperationInfo.class::isInstance).map(OperationInfo.class::cast).toList();
        }
        if ("harmony_os_chat".equals(agentTypeName) || "harmony_os_chat_Enhancement".equals(agentTypeName)) {
            this.traceAskRequest(context, operationInfoList);
            return;
        }
        this.traceActRequest(context, operationInfoList);
    }

    private void traceActRequest(AgentContext context, List<OperationInfo> operationInfoList) {
        Object object;
        AiAgentRequest traceDetail = context.readState("AiAgentRequest", AiAgentRequest.builder().build());
        traceDetail.setOperationInfoList(operationInfoList);
        if (context.hasState("TRACE_RAG_INFO") && (object = context.readState("TRACE_RAG_INFO")) instanceof RagTraceInfo) {
            RagTraceInfo ragTraceInfo = (RagTraceInfo)object;
            traceDetail.setNumCitedFiles(ragTraceInfo.getNumCitedFiles());
            traceDetail.setNumCitedRepos(ragTraceInfo.getNumCitedRepos());
            traceDetail.setEnableRag(ragTraceInfo.isEnableRag());
            traceDetail.setRagContextLength(ragTraceInfo.getRagContextLength());
        }
        TraceUtils.traceAiAgentAskRequest((AiAgentRequest)traceDetail, (Project)this.project);
    }

    private void traceAskRequest(AgentContext context, List<OperationInfo> operationInfoList) {
        Optional<TraceAskRequestService> askRequestServiceOptional = TraceAskTaskFactory.process(context.getMenuTask());
        if (askRequestServiceOptional.isEmpty()) {
            log.warn("[Trace] The ask request service is null");
            return;
        }
        askRequestServiceOptional.get().composeAskRequest(this.project, context, operationInfoList);
    }

    private boolean validateResponse(LLMResponse response, AgentContext context) {
        if (response == null || response.getFinishReason() == null || this.isInvalidAssistantMessage(response.getAiMessage())) {
            log.error("Received null response, chatId is {}", (Object)context.getChatId());
            context.setFinalLLMResponse(response);
            this.cancelStreamingChat(context.getChatId());
            return false;
        }
        return true;
    }

    private boolean isInvalidAssistantMessage(AiMessage aiMessage) {
        if (!aiMessage.hasToolExecutionRequests() && StringUtils.isEmpty((CharSequence)aiMessage.text())) {
            log.error("Received invalid message");
            return true;
        }
        return false;
    }

    private void sendErrorMessage(LLMResponse response, AgentContext context) {
        NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)MessageResponse.generateErrorResponse(response.getChatId(), response.getMessageId(), response.getErrorMessage().getMessage())));
        context.setFinalLLMResponse(response);
        this.cancelStreamingChat(context.getChatId());
    }

    private void sendQueueMessage(LLMResponse response) {
        NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)NotificationResponse.generateQueueResponse(response.getChatId(), response.getErrorMessage().getMessage())));
    }

    private void sendQueueExitMessage(LLMResponse response) {
        NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)NotificationResponse.generateQueueExitResponse(response.getChatId())));
    }

    private List<ChatMessage> getNextChatMessages(LLMResponse response, AgentContext context) {
        if (AgentExecutionState.STOP.equals((Object)context.getAgentExecutionState()) || AgentExecutionState.USER_CANCELED.equals((Object)context.getAgentExecutionState())) {
            log.info("[AgentExecutionState]:{},Tool execution cancelled by user", (Object)context.getAgentExecutionState());
            return Collections.emptyList();
        }
        if (FinishReason.TOOL_EXECUTION.equals((Object)response.getFinishReason()) || response.getAiMessage().hasToolExecutionRequests()) {
            log.info(CommonUtil.ANALYSIS, "[{}]chat {} step call related tool start, chatId: {}", new Object[]{CommonUtil.ANALYSIS, context.getStep(), context.getChatId()});
            Optional<List<ChatMessage>> messagesOpt = this.handleToolExecution(context, response);
            log.info(CommonUtil.ANALYSIS, "[{}]chat {} step call related tool end, chatId: {}", new Object[]{CommonUtil.ANALYSIS, context.getStep(), context.getChatId()});
            return messagesOpt.orElse(Collections.emptyList());
        }
        this.handleStop(context, response);
        return Collections.emptyList();
    }

    private List<ChatMessage> prepareMessages(AgentContext context, AgentBehavior agentBehavior, List<ToolSpecification> tools) {
        String prompt = agentBehavior.buildSystemPrompt(context, tools);
        String commandContent = this.getCommandContent(context);
        if (StringUtils.isNotEmpty((CharSequence)commandContent)) {
            context.setSnapshotQuestion(context.getSnapshotQuestion() + commandContent);
        }
        ArrayList<ChatMessage> messages = new ArrayList<ChatMessage>(context.getChatMemory().messages());
        context.getSnapshotMessages().clear();
        if (!StringUtils.isEmpty((CharSequence)prompt)) {
            messages.removeIf(message -> message instanceof SystemMessage);
            messages.add(0, (ChatMessage)SystemMessage.systemMessage((String)prompt));
            context.getSnapshotMessages().add((ChatMessage)SystemMessage.systemMessage((String)prompt));
        }
        context.getSnapshotMessages().add((ChatMessage)UserMessage.userMessage((String)context.getSnapshotQuestion()));
        return messages;
    }

    private boolean isContinueWhenExceedMaxSteps(String chatId) {
        log.warn("Agent {} exceeded max steps {}", (Object)this.name, (Object)this.maxOperationSteps);
        MaxStepsExceededEvent event = MaxStepsExceededEvent.createPendingEvent(this.project, chatId);
        CompletableFuture<MaxStepsExceededEvent> future = MaxStepsConfirmProcessor.getInstance().waitForUserDecision(event);
        try {
            MaxStepsExceededEvent result = future.get();
            return UserConfirmEvent.UserDecision.CONTINUE.equals((Object)result.getDecision());
        }
        catch (InterruptedException | ExecutionException e) {
            log.warn("Error waiting for user decision on max steps exceeded. chatId: {}, exception: {}", (Object)chatId, (Object)e.getMessage());
            return false;
        }
    }

    private boolean needQueue(LLMResponse response) {
        if (response == null) {
            return false;
        }
        ErrorDetail errorMessage = response.getErrorMessage();
        if (errorMessage == null) {
            return false;
        }
        return NEED_QUEUE_ERRORS.contains((Object)ErrorType.fromValue(errorMessage.getType()));
    }

    private boolean needRetry(String chatId, LLMResponse response) {
        if (response == null) {
            return false;
        }
        ErrorDetail errorMessage = response.getErrorMessage();
        if (errorMessage == null) {
            return false;
        }
        if (errorMessage.getType() == null) {
            return false;
        }
        if (ErrorType.fromValue(errorMessage.getType()) == ErrorType.TIMEOUT_ERROR) {
            this.sendTimeOutMessage(chatId);
            return true;
        }
        if (ErrorType.fromValue(errorMessage.getType()) == ErrorType.MODEL_SERVICE_RATE_LIMIT) {
            this.sendServiceRateLimitMessage(chatId);
            return true;
        }
        if (ErrorType.fromValue(errorMessage.getType()) == ErrorType.USER_RATE_LIMIT) {
            this.sendUserRateLimitMessage(chatId);
            return true;
        }
        return false;
    }

    private void sendTimeOutMessage(String chatId) {
        NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)NotificationResponse.errorResponse(chatId, "requestTimeout", I18nBundle.message((String)"sse.timeout.retry.tips", (Object[])new Object[0]))));
    }

    private void sendRetryErrorMessage(String chatId) {
        NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)NotificationResponse.requestRetryResponse(chatId, "retryError")));
    }

    private void sendRetrySuccessMessage(String chatId, int retryTimes) {
        if (retryTimes == 0) {
            return;
        }
        log.info("Agent chat successful after retry");
        NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)NotificationResponse.requestRetryResponse(chatId, "retrySuccess")));
    }

    private void sendServiceRateLimitMessage(String chatId) {
        NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)NotificationResponse.errorResponse(chatId, "serViceRateLimit", I18nBundle.message((String)"sse.model.service.rate.limit.retry.tips", (Object[])new Object[0]))));
    }

    private void sendUserRateLimitMessage(String chatId) {
        NotifyCallback.getInstance((Project)this.project).sendMessage(JsonUtil.toJSONString((Object)NotificationResponse.errorResponse(chatId, "UserRateLimit", I18nBundle.message((String)"sse.model.user.rate.limit.retry.tips", (Object[])new Object[0]))));
    }

    private void publishChatEvent(boolean enable) {
        ((AgentTopics.AgentChatListener)this.project.getMessageBus().syncPublisher(AgentTopics.AGENT_CHAT_TOPIC)).onAgentChatEvent(enable);
    }

    private void checkRuleEnable(AgentContext context) {
        boolean hasContent = RulePromptProcessor.checkRuleContentExists(this.project);
        context.writeState("hasRuleContent", hasContent);
    }

    private void traceInit(AgentContext context) {
        Object object = context.readState("TRACE_AGENT_TYPE");
        if (object instanceof String) {
            String agentTypeName = (String)object;
            if ("harmony_os_chat".equals(agentTypeName) || "harmony_os_chat_Enhancement".equals(agentTypeName)) {
                this.initTraceRequest(context);
                return;
            }
            if ("harmony_os_chat_Enhancement_Sub".equals(agentTypeName)) {
                return;
            }
        }
        AiAgentRequest traceEvent = new AiAgentRequest();
        traceEvent.setAgentName(this.getName());
        traceEvent.setChatId(context.getChatId());
        traceEvent.setType(context.readState("TRACE_AGENT_TYPE", "custom"));
        ModelProviderTrace.ModelProviderTraceBuilder traceModelProvider = ModelProviderTrace.builder();
        traceModelProvider.protocol(this.modelParameter.getProtocol());
        if (ModelProtocol.INNER.getValue().equals(this.modelParameter.getProtocol())) {
            traceEvent.setQuery(context.getOriginQuestion());
            traceModelProvider.model(this.modelParameter.getModel());
        }
        traceEvent.setHasCommand(context.getCommand() != null);
        traceEvent.setModelProviderTrace(traceModelProvider.build());
        traceEvent.setModelId(this.modelParameter.getModel());
        context.writeState("AiAgentRequest", traceEvent);
    }

    private void initTraceRequest(AgentContext context) {
        Optional<TraceAskRequestService> askRequestServiceOptional = TraceAskTaskFactory.process(context.getMenuTask());
        if (askRequestServiceOptional.isEmpty()) {
            log.warn("[InitTrace] The ask request service is null");
            return;
        }
        askRequestServiceOptional.get().initAskRequest(context, this.modelParameter.getModel());
    }

    private void retrieveInformation(AgentContext context) {
        if (Boolean.TRUE.equals(context.getNeedRetrieve())) {
            context.setSnapshotQuestion("USER QUESTION:" + context.getOriginQuestion() + "\n\n" + ((MultiContextPromptBuilder)SingletonUtil.getInstance(MultiContextPromptBuilder.class, (Object[])new Object[0])).buildPrompt(this.project, context));
        } else {
            context.setSnapshotQuestion(context.getOriginQuestion());
        }
        if (context.getPromptReferenceContext() != null && !context.getPromptReferenceContext().isEmpty()) {
            context.setSnapshotQuestion(context.getPromptReferenceContext() + "\n\n" + context.getOriginQuestion());
        }
        if (context.isApiChangeFix()) {
            context.setSnapshotQuestion(context.getSnapshotQuestion() + context.getApiChangeFixContext());
        }
    }

    private void handleStop(AgentContext context, LLMResponse response) {
        context.setAgentExecutionState(AgentExecutionState.STOP);
        context.setFinalLLMResponse(response);
        context.setFinalResponse(response.getAiMessage().text());
    }

    private void simplifyHistoryRAGMessage(AgentContext context) {
        List historyMessages = context.getChatMemory().messages();
        context.getChatMemory().clear();
        ArrayList<Object> historyMessagesSimplifyRAGMessage = new ArrayList<Object>();
        for (ChatMessage msg : historyMessages) {
            ToolExecutionResultMessage toolMsg;
            if (msg instanceof ToolExecutionResultMessage && (toolMsg = (ToolExecutionResultMessage)msg).text().length() > 1000) {
                String toolMsgText = toolMsg.text().substring(0, 1000);
                ToolExecutionResultMessage msgCutOff = ToolExecutionResultMessage.builder().id(toolMsg.id()).toolName(toolMsg.toolName()).text(toolMsgText).isError(toolMsg.isError()).build();
                historyMessagesSimplifyRAGMessage.add(msgCutOff);
                continue;
            }
            historyMessagesSimplifyRAGMessage.add(msg);
        }
        context.getChatMemory().add(historyMessagesSimplifyRAGMessage);
    }

    private Optional<List<ChatMessage>> handleToolExecution(AgentContext context, LLMResponse response) {
        context.setAgentExecutionState(AgentExecutionState.TOOL_CALLING);
        context.setFinalLLMResponse(response);
        context.setFinalResponse(response.getAiMessage().text());
        AiMessage message = response.getAiMessage();
        List historyMessages = context.getChatMemory().messages();
        this.simplifyHistoryRAGMessage(context);
        List toolExecutionRequests = message.toolExecutionRequests();
        ArrayList<ToolExecutionRequest> validRequests = new ArrayList<ToolExecutionRequest>();
        ArrayList<ToolExecutionRequest> invalidRequests = new ArrayList<ToolExecutionRequest>();
        this.splitToolRequests(toolExecutionRequests, validRequests, invalidRequests);
        if (!invalidRequests.isEmpty()) {
            validRequests.addAll(invalidRequests);
            this.updateAiMessageWithInvalidRequests(context, message, validRequests);
        }
        if (validRequests.isEmpty()) {
            context.setAgentExecutionState(historyMessages.isEmpty() ? AgentExecutionState.CHAT : AgentExecutionState.TOOL_CALLING);
            context.getSnapshotMessages().removeLast();
            return Optional.of(historyMessages);
        }
        AiMessage processedMessage = AiMessage.from(validRequests);
        List<ToolCallBackEvent> events = this.handleToolCall(processedMessage, context);
        if (CollectionUtils.isEmpty(events)) {
            return Optional.empty();
        }
        historyMessages.addAll(context.getSnapshotMessages());
        List operationInfoList = context.readState("TRACE_TOOL_INFO", new ArrayList());
        for (ToolCallBackEvent event : events) {
            ChatMessage toolExecutionMessage = this.createToolExecutionMessage(event);
            historyMessages.add(toolExecutionMessage);
            context.getSnapshotMessages().add(toolExecutionMessage);
            if (operationInfoList.size() > 500) continue;
            operationInfoList.add(this.convertOperationInfo(event));
        }
        context.writeState("TRACE_TOOL_INFO", operationInfoList);
        context.getChatMemory().add(context.getSnapshotMessages());
        context.getSnapshotMessages().clear();
        return Optional.of(new ArrayList(context.getChatMemory().messages()));
    }

    private OperationInfo convertOperationInfo(ToolCallBackEvent event) {
        return OperationInfo.builder().toolName(event.getName()).toolType(event.getToolType()).totalElapsed(event.getElapsed()).isSuccess(ToolExecuteStatus.SUCCESS.equals((Object)event.getStatus())).build();
    }

    private void splitToolRequests(List<ToolExecutionRequest> originalRequests, List<ToolExecutionRequest> validRequests, List<ToolExecutionRequest> invalidRequests) {
        for (ToolExecutionRequest request : originalRequests) {
            if (BuiltInTool.BUILTIN_INVALID_TOOL.getName().equals(request.name())) continue;
            String parameters = request.arguments();
            try {
                JSONObject jsonObject = JSON.parseObject((String)parameters);
                validRequests.add(request);
            }
            catch (JSONException ex) {
                log.error("Tool {} execution parameters is not a valid json string: {}", (Object)request.name(), (Object)parameters);
                if (BuiltInTool.BUILTIN_CHECK_ARKTS_TOOL.getName().equals(request.name())) continue;
                invalidRequests.add(this.createInvalidToolRequest(request, ex.getMessage()));
            }
        }
    }

    private ToolExecutionRequest createInvalidToolRequest(ToolExecutionRequest request, String errorMsg) {
        InvalidToolParameter parameter = new InvalidToolParameter();
        parameter.setTool(request.name());
        parameter.setError(errorMsg);
        return ToolExecutionRequest.builder().id(request.id()).name(BuiltInTool.BUILTIN_INVALID_TOOL.getName()).arguments(JSONObject.toJSONString((Object)parameter, (JSONWriter.Feature[])new JSONWriter.Feature[0])).build();
    }

    private void updateAiMessageWithInvalidRequests(AgentContext context, AiMessage originalMessage, List<ToolExecutionRequest> processedRequests) {
        AiMessage newAiMessage = AiMessage.builder().text(originalMessage.text()).thinking(originalMessage.thinking()).attributes(originalMessage.attributes()).toolExecutionRequests(processedRequests).build();
        context.getSnapshotMessages().removeLast();
        context.getSnapshotMessages().add((ChatMessage)newAiMessage);
    }

    public void cancelStreamingChat(String chatId) {
        this.publishChatEvent(true);
        ToolCallbackProcessor.getInstance().cancelToolExecution(chatId);
        ToolCallbackProcessor.getInstance().clear(chatId);
        MaxStepsConfirmProcessor.getInstance().clear(chatId);
        XiaoYiRagToolService.getInstance(this.project).removeBigSearchRecord(chatId);
        this.llmService.cancelChatStreaming(chatId);
        this.cancelSubAgentChat(chatId);
    }

    private void cancelSubAgentChat(String chatId) {
        SubAgentManager.SessionState session = SubAgentManager.getInstance().getSession(chatId);
        if (session == null || session.pendingTasks.isEmpty()) {
            return;
        }
        log.info("[{}] Start cancel sub-agent in chatId: {}", (Object)TaskName.HARMONY_OS_CHAT_ENHANCEMENT.getType(), (Object)chatId);
        if (!session.pendingCodeReviewSubAgents.isEmpty()) {
            for (CodeReviewSubAgent codeReviewSubAgent : session.pendingCodeReviewSubAgents) {
                ToolCallbackProcessor.getInstance().cancelToolExecution(codeReviewSubAgent.subChatId);
                ToolCallbackProcessor.getInstance().clear(codeReviewSubAgent.subChatId);
                this.llmService.cancelChatNoStreaming(codeReviewSubAgent.subChatId);
            }
        }
        SubAgentManager.getInstance().cancelPendingTasks(chatId);
        SubAgentManager.getInstance().cleanupSession(chatId);
        ((CodeBlockStreamExtractor)SingletonUtil.getInstance(CodeBlockStreamExtractor.class, (Object[])new Object[0])).cleanup(chatId);
    }

    private ChatMessage createToolExecutionMessage(ToolCallBackEvent callBackEvent) {
        if (ToolExecuteStatus.SUCCESS.equals((Object)callBackEvent.getStatus())) {
            return ToolExecutionResultMessage.from((String)callBackEvent.getToolCallId(), (String)callBackEvent.getName(), (String)callBackEvent.getToolResult());
        }
        return ToolExecutionResultMessage.from((String)callBackEvent.getToolCallId(), (String)callBackEvent.getName(), (String)callBackEvent.getErrorMessage());
    }

    private boolean supportsToolCalling() {
        if (null == this.llmService.getClient()) {
            return false;
        }
        return this.llmService.getClient().supportsToolCalling(this.modelParameter);
    }

    public List<ToolCallBackEvent> handleToolCall(AiMessage aiMessage, AgentContext context) {
        AgentBehavior agentBehavior = this.getBehavior();
        return agentBehavior.handleToolCall(aiMessage, context, this);
    }

    public void validateAndFixResponse(LLMResponse response, AgentContext context) {
        if (null == response.getAiMessage()) {
            log.warn("Received null aiMessage. Cannot fix response, chatId is {}", (Object)context.getChatId());
            return;
        }
        if (!FinishReason.STOP.equals((Object)response.getFinishReason())) {
            return;
        }
        AiMessage message = response.getAiMessage();
        if (StringUtils.isEmpty((CharSequence)message.text()) && StringUtils.isEmpty((CharSequence)message.thinking())) {
            response.setAiMessage(AiMessage.aiMessage((String)ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0])));
        }
    }

    public void updateMessageHistory(LLMResponse response, AgentContext context) {
        if (null == response.getAiMessage()) {
            log.warn("Received null aiMessage. Cannot update messages, chatId is {}", (Object)context.getChatId());
            return;
        }
        context.getSnapshotMessages().add((ChatMessage)response.getAiMessage());
        if (FinishReason.STOP.equals((Object)response.getFinishReason())) {
            context.getChatMemory().add(context.getSnapshotMessages());
        }
    }

    public void updateTokenUsage(LLMResponse response, AgentContext context) {
        if (null == response.getTokenUsage()) {
            log.warn("Received null tokenUsage. Cannot update usage, chatId is {}", (Object)context.getChatId());
            return;
        }
        if (null == context.getTokenUsage()) {
            context.setTokenUsage(response.getTokenUsage());
        } else {
            context.setTokenUsage(context.getTokenUsage().add(response.getTokenUsage()));
        }
        ChatMemory chatMemory = context.getChatMemory();
        if (chatMemory instanceof LongTermChatMemory) {
            LongTermChatMemory longTermChatMemory = (LongTermChatMemory)chatMemory;
            longTermChatMemory.updateTokenUsage(this.project, response.getTokenUsage());
        }
    }

    @NotNull
    private String getCommandContent(AgentContext context) {
        CommandService service = (CommandService)this.project.getService(CommandService.class);
        if (service == null || context.getCommand() == null) {
            return "";
        }
        String string = "\n===== \ud83d\udea8 AI COMMAND MODE =====\n" + context.getCommand().getIdentifier() + "\n===== END COMMAND MODE =====\n";
        if (string == null) {
            AgentExecutor.$$$reportNull$$$0(0);
        }
        return string;
    }

    @Generated
    public Project getProject() {
        return this.project;
    }

    @Generated
    public String getName() {
        return this.name;
    }

    @Generated
    public LLMService getLlmService() {
        return this.llmService;
    }

    @Generated
    public ModelParameter getModelParameter() {
        return this.modelParameter;
    }

    @Generated
    public List<String> getAgentTools() {
        return this.agentTools;
    }

    @Generated
    public List<String> getMcpServers() {
        return this.mcpServers;
    }

    @Generated
    public AgentType getAgentType() {
        return this.agentType;
    }

    @Generated
    public List<ChatMessage> getInitialMessages() {
        return this.initialMessages;
    }

    @Generated
    public int getMaxOperationSteps() {
        return this.maxOperationSteps;
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        throw new IllegalStateException(String.format("@NotNull method %s.%s must not return null", "com/huawei/codegenie/infrastructure/agentic/executor/AgentExecutor", "getCommandContent"));
    }

    private static class TaskState {
        int step = 1;
        int retryTimes = 0;
        int queueRequestCount = 0;

        private TaskState() {
        }
    }
}

