/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.deveco.trace.AnswerCopyDetail
 *  com.huawei.codegenie.common.deveco.trace.AnswerCopyDetail$CopyType
 *  com.huawei.codegenie.common.deveco.trace.AskApplyRateDetail
 *  com.huawei.codegenie.common.deveco.trace.GenerateApplyRateDetail
 *  com.huawei.codegenie.common.deveco.trace.TaskTypeEnum
 *  com.huawei.codegenie.common.deveco.trace.TraceUtils
 *  com.huawei.codegenie.common.deveco.trace.UTApplyRateDetail
 *  com.huawei.codegenie.common.deveco.trace.UserActionDetail$ActionEvent
 *  com.huawei.codegenie.common.dotting.AcceptType
 *  com.huawei.codegenie.common.dotting.RequestDottingInfoBuilder
 *  com.huawei.codegenie.common.dotting.RequestStatusType
 *  com.huawei.codegenie.common.exception.ExceptionCaptureUtil
 *  com.huawei.codegenie.common.i18n.ChatI18nBundle
 *  com.huawei.codegenie.common.i18n.I18nBundle
 *  com.huawei.codegenie.common.login.LoginService
 *  com.huawei.codegenie.common.model.ModelTypeEnum
 *  com.huawei.codegenie.common.util.EnvPropertiesKey
 *  com.huawei.codegenie.common.util.EnvUtils
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.huawei.codegenie.common.util.LanguageMapUtil
 *  com.huawei.codegenie.common.util.NotificationUtil
 *  com.huawei.codegenie.common.util.PluginInfoUtils
 *  com.huawei.codegenie.common.util.PostProcessUtils
 *  com.huawei.codegenie.common.util.TsBotServiceUtil
 *  com.huawei.codegenie.infrastructure.enums.ErrorType
 *  com.huawei.codegenie.infrastructure.llm.LLMService
 *  com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse
 *  com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext
 *  com.huawei.codegenie.infrastructure.llm.model.vo.ErrorDetail
 *  com.huawei.codegenie.infrastructure.llm.model.vo.ErrorResponse
 *  com.intellij.ide.BrowserUtil
 *  com.intellij.notification.Notification
 *  com.intellij.notification.NotificationAction
 *  com.intellij.openapi.actionSystem.AnActionEvent
 *  com.intellij.openapi.application.ApplicationManager
 *  com.intellij.openapi.project.Project
 *  com.intellij.openapi.util.text.StringUtil
 *  lombok.Generated
 *  org.apache.commons.lang3.StringUtils
 *  org.jetbrains.annotations.NotNull
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.chat.components;

import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.chat.common.enums.ChatMessagePostType;
import com.huawei.codegenie.chat.common.enums.MenuTaskEnum;
import com.huawei.codegenie.chat.components.ChatInStreamParameters;
import com.huawei.codegenie.chat.components.ChatMessageManager;
import com.huawei.codegenie.chat.components.ChatMessageService;
import com.huawei.codegenie.chat.components.model.AnswerParams;
import com.huawei.codegenie.chat.components.model.GenerateAnswerParams;
import com.huawei.codegenie.chat.components.model.StreamParams;
import com.huawei.codegenie.chat.context.model.FileInfo;
import com.huawei.codegenie.chat.harmony.ask.ChatManager;
import com.huawei.codegenie.chat.inline.InlineChatHTMLPanel;
import com.huawei.codegenie.chat.inline.InlineChatService;
import com.huawei.codegenie.chat.model.InlineChatRetryData;
import com.huawei.codegenie.chat.model.QuestionBodyData;
import com.huawei.codegenie.chat.postprocess.PostProcessUtil;
import com.huawei.codegenie.chat.util.ChatMessageUtil;
import com.huawei.codegenie.common.deveco.trace.AnswerCopyDetail;
import com.huawei.codegenie.common.deveco.trace.AskApplyRateDetail;
import com.huawei.codegenie.common.deveco.trace.GenerateApplyRateDetail;
import com.huawei.codegenie.common.deveco.trace.TaskTypeEnum;
import com.huawei.codegenie.common.deveco.trace.TraceUtils;
import com.huawei.codegenie.common.deveco.trace.UTApplyRateDetail;
import com.huawei.codegenie.common.deveco.trace.UserActionDetail;
import com.huawei.codegenie.common.dotting.AcceptType;
import com.huawei.codegenie.common.dotting.RequestDottingInfoBuilder;
import com.huawei.codegenie.common.dotting.RequestStatusType;
import com.huawei.codegenie.common.exception.ExceptionCaptureUtil;
import com.huawei.codegenie.common.i18n.ChatI18nBundle;
import com.huawei.codegenie.common.i18n.I18nBundle;
import com.huawei.codegenie.common.login.LoginService;
import com.huawei.codegenie.common.model.ModelTypeEnum;
import com.huawei.codegenie.common.util.EnvPropertiesKey;
import com.huawei.codegenie.common.util.EnvUtils;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.common.util.LanguageMapUtil;
import com.huawei.codegenie.common.util.NotificationUtil;
import com.huawei.codegenie.common.util.PluginInfoUtils;
import com.huawei.codegenie.common.util.PostProcessUtils;
import com.huawei.codegenie.common.util.TsBotServiceUtil;
import com.huawei.codegenie.infrastructure.enums.ErrorType;
import com.huawei.codegenie.infrastructure.llm.LLMService;
import com.huawei.codegenie.infrastructure.llm.model.bo.LLMResponse;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext;
import com.huawei.codegenie.infrastructure.llm.model.vo.ErrorDetail;
import com.huawei.codegenie.infrastructure.llm.model.vo.ErrorResponse;
import com.huawei.codegenie.inlinechat.ChatModelObject;
import com.huawei.codegenie.inlinechat.PromptBuilder;
import com.intellij.ide.BrowserUtil;
import com.intellij.notification.Notification;
import com.intellij.notification.NotificationAction;
import com.intellij.openapi.actionSystem.AnActionEvent;
import com.intellij.openapi.application.ApplicationManager;
import com.intellij.openapi.project.Project;
import com.intellij.openapi.util.text.StringUtil;
import java.io.BufferedReader;
import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.net.UnknownHostException;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ExecutionException;
import java.util.concurrent.TimeoutException;
import lombok.Generated;
import org.apache.commons.lang3.StringUtils;
import org.jetbrains.annotations.NotNull;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class ChatMessageServiceImpl
implements ChatMessageService {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(ChatMessageServiceImpl.class);
    private static final int RETRY_COUNT = 3;
    private static final int RETRY_INTERVAL = 60000;

    @Override
    public void showLoginDialog(final @NotNull Project project) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(0);
        }
        NotificationUtil.warnWithActions((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"login.required", (Object[])new Object[0]), (NotificationAction[])new NotificationAction[]{new NotificationAction(this, I18nBundle.message((String)"login.title", (Object[])new Object[0])){

            public void actionPerformed(@NotNull AnActionEvent e, @NotNull Notification notification) {
                if (e == null) {
                    1.$$$reportNull$$$0(0);
                }
                if (notification == null) {
                    1.$$$reportNull$$$0(1);
                }
                notification.expire();
                ApplicationManager.getApplication().invokeLater(() -> LoginService.getInstance().checkLogin(project));
            }

            private static /* synthetic */ void $$$reportNull$$$0(int n) {
                Object[] objectArray;
                Object[] objectArray2 = new Object[3];
                switch (n) {
                    default: {
                        objectArray = objectArray2;
                        objectArray2[0] = "e";
                        break;
                    }
                    case 1: {
                        objectArray = objectArray2;
                        objectArray2[0] = "notification";
                        break;
                    }
                }
                objectArray[1] = "com/huawei/codegenie/chat/components/ChatMessageServiceImpl$1";
                objectArray[2] = "actionPerformed";
                throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
            }
        }});
    }

    @Override
    public void jumpToDisClaimer(String messageValue) {
        ApplicationManager.getApplication().invokeLater(() -> {
            String url = EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.HC_DEVECO_PRIVACY_URL);
            if ("TermsOfUse".equals(messageValue)) {
                url = EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.HC_DEVECO_TERMS_URL);
            }
            BrowserUtil.browse((String)url);
            TraceUtils.traceAiUserAction((UserActionDetail.ActionEvent)UserActionDetail.ActionEvent.VIEW_POLICY);
        });
    }

    @Override
    public boolean checkServiceStatement(@NotNull Project project) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(1);
        }
        if (!LoginService.getInstance().getServiceStatement()) {
            log.error("Check ServiceStatement fail!");
            ChatMessageManager.getInstance(project).doneTheMessage();
            return false;
        }
        return true;
    }

    @Override
    public void dottingAccept(@NotNull Project project, String message) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(2);
        }
        JSONObject jsonObjectMessage = JSONObject.parseObject((String)message);
        JSONObject codegenieInfo = jsonObjectMessage.getJSONObject("codegenieInfo");
        String acceptType = jsonObjectMessage.getString("acceptType");
        int copyType = this.getCopyType(acceptType);
        String menuTask = codegenieInfo.getString("menuTask");
        if (this.shouldTraceApplyRate(menuTask)) {
            this.traceApplyRate(project, jsonObjectMessage);
        }
        AnswerCopyDetail traceDetail = AnswerCopyDetail.builder().type(this.getTaskType(menuTask)).sessionId(codegenieInfo.getString("chatId")).interactionId(codegenieInfo.getString("requestId")).copyType(copyType).build();
        if (MenuTaskEnum.AGENT_CHAT.getType().equals(menuTask)) {
            traceDetail.setModelId(ModelTypeEnum.THIRD_PARTY_MODEL.getModelId());
        }
        TraceUtils.traceAiAnswerCopy((Project)project, (AnswerCopyDetail)traceDetail);
    }

    private void traceApplyRate(@NotNull Project project, JSONObject jsonObjectMessage) {
        JSONObject codegenieInfo;
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(3);
        }
        if ((codegenieInfo = jsonObjectMessage.getJSONObject("codegenieInfo")) == null) {
            return;
        }
        String modelOutput = codegenieInfo.getString("modelOutput");
        if (StringUtils.isEmpty((CharSequence)modelOutput)) {
            return;
        }
        List codeBlockList = PostProcessUtils.getCodeBlockListFromMd((String)modelOutput);
        if (codeBlockList.isEmpty()) {
            return;
        }
        this.traceCodeApplyRate(codegenieInfo, jsonObjectMessage, project, codeBlockList);
    }

    private void traceCodeApplyRate(JSONObject codegenieInfo, JSONObject jsonObjectMessage, Project project, List<String> codeBlockList) {
        String menuTask = codegenieInfo.getString("menuTask");
        String acceptType = jsonObjectMessage.getString("acceptType");
        String language = jsonObjectMessage.getString("language");
        language = StringUtils.equalsIgnoreCase((CharSequence)"C++", (CharSequence)language) || StringUtils.equalsIgnoreCase((CharSequence)"cpp", (CharSequence)LanguageMapUtil.getLanguageFromExt((String)language)) ? "C++" : "ArkTS";
        long acceptLines = jsonObjectMessage.getLong("accepted_lines");
        long outputLines = jsonObjectMessage.getLong("total_lines");
        if (AcceptType.COPY_ALL.name().equals(acceptType)) {
            acceptLines = outputLines = codeBlockList.stream().mapToLong(codeBlock -> StringUtil.splitByLines((String)codeBlock).length).sum();
        }
        if (MenuTaskEnum.UT.getType().equals(menuTask)) {
            UTApplyRateDetail utApplyRateDetail = UTApplyRateDetail.builder().interactionId(jsonObjectMessage.getString("requestId")).acceptLines(acceptLines).outputLines(outputLines).languageType(language).applyType("ut").build();
            TraceUtils.traceAiUTApplyRate((Project)project, (UTApplyRateDetail)utApplyRateDetail);
        } else if (MenuTaskEnum.CODE.getType().equals(menuTask)) {
            GenerateApplyRateDetail applyTraceDetail = GenerateApplyRateDetail.builder().interactionId(jsonObjectMessage.getString("requestId")).acceptLines(acceptLines).outputLines(outputLines).languageType(language).build();
            TraceUtils.traceAiGenerateApplyRate((Project)project, (GenerateApplyRateDetail)applyTraceDetail);
        } else {
            AskApplyRateDetail askApplyRateDetail = AskApplyRateDetail.builder().interactionId(jsonObjectMessage.getString("requestId")).acceptLines(acceptLines).outputLines(outputLines).languageType(language).build();
            TraceUtils.traceAiAskApplyRate((Project)project, (AskApplyRateDetail)askApplyRateDetail);
        }
    }

    private boolean shouldTraceApplyRate(String menuTask) {
        return MenuTaskEnum.CHAT.getType().equals(menuTask) || MenuTaskEnum.CODE.getType().equals(menuTask) || MenuTaskEnum.UT.getType().equals(menuTask);
    }

    private int getCopyType(String acceptType) {
        if (StringUtils.isEmpty((CharSequence)acceptType)) {
            return AnswerCopyDetail.CopyType.CHAT_COPY.getType();
        }
        int copyType = AnswerCopyDetail.CopyType.CHAT_COPY.getType();
        if (AcceptType.COPY.name().equals(acceptType)) {
            copyType = AnswerCopyDetail.CopyType.SELECT_COPY.getType();
        } else if (AcceptType.COPY_ALL.name().equals(acceptType)) {
            copyType = AnswerCopyDetail.CopyType.CODE_COPY.getType();
        } else if (AcceptType.INSERT.name().equals(acceptType)) {
            copyType = AnswerCopyDetail.CopyType.CODE_INSERT.getType();
        } else if (AcceptType.SAVE_AS.name().equals(acceptType)) {
            copyType = AnswerCopyDetail.CopyType.CODE_SAVE.getType();
        }
        return copyType;
    }

    private int getTaskType(String menuTask) {
        int taskType = TaskTypeEnum.CHAT_ASK.getType();
        if (MenuTaskEnum.CODE.getType().equals(menuTask)) {
            taskType = TaskTypeEnum.CHAT_CODE.getType();
        } else if (MenuTaskEnum.UT.getType().equals(menuTask)) {
            taskType = TaskTypeEnum.UT_GENERATE.getType();
        } else if (MenuTaskEnum.EXPLAIN.getType().equals(menuTask)) {
            taskType = TaskTypeEnum.CODE_EXPLAIN.getType();
        } else if (MenuTaskEnum.AGENT_CHAT.getType().equals(menuTask)) {
            taskType = TaskTypeEnum.AGENT_CHAT.getType();
        } else if (MenuTaskEnum.getInsightIntentTypeValue(menuTask) != -1) {
            taskType = TaskTypeEnum.INSIGHT_INTENT.getType();
        }
        return taskType;
    }

    @Override
    public String createSessions(@NotNull Project project) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(4);
        }
        log.info("createSessions");
        return UUID.randomUUID().toString().replaceAll("-", "");
    }

    @Override
    public void stopAnswer(@NotNull Project project, boolean isInline) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(5);
        }
        ChatMessageManager chatMessageManager = ChatMessageManager.getInstance(project);
        chatMessageManager.setDone(true);
        chatMessageManager.setLLMResponseDone(true);
        ChatMessageManager.getInstance(project).setInlineChatClose(true);
        chatMessageManager.doneTheMessage(false, true);
        if (chatMessageManager.getChatInStreamParameters() == null) {
            return;
        }
        ChatManager.getInstance(project).stop(isInline);
    }

    @Override
    public void generateAnswer(@NotNull Project project, @NotNull String text, String menuTask, GenerateAnswerParams params) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(6);
        }
        if (text == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(7);
        }
        ChatMessageManager.getInstance(project).setSyncQuestionResultByAnswer(true);
        long startTime = System.currentTimeMillis();
        ChatMessageManager chatMessageManager = ChatMessageManager.getInstance(project);
        AnswerParams answerParams = new AnswerParams(params.getBody(), params.isInline(), chatMessageManager, startTime, params.isIntelligent());
        this.startAnswer(project, text, params.getAgentId(), answerParams);
    }

    private void startAnswer(@NotNull Project project, @NotNull String textCode, String agentId, AnswerParams params) {
        String language;
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(8);
        }
        if (textCode == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(9);
        }
        ChatInStreamParameters parameters = new ChatInStreamParameters();
        params.getChatMessageManager().setChatInStreamParameters(parameters);
        parameters.hosTask = MenuTaskEnum.isHosCode(params.getBody()) ? MenuTaskEnum.CODE.getType() : MenuTaskEnum.CHAT.getType();
        parameters.query = textCode;
        parameters.respStartTime = System.currentTimeMillis();
        log.info("Chat respStartTime is:{}", (Object)parameters.respStartTime);
        parameters.requestDottingInfo = new RequestDottingInfoBuilder();
        Object languageObj = params.getBody().getTaskParameters().get("language");
        parameters.language = language = languageObj instanceof String ? (String)languageObj : "";
        parameters.chatStreamProcessType = PostProcessUtil.chatStreamProcessType(project, params.getBody().getTask(), agentId, language, params.getBody());
        parameters.isIntelligent = params.isIntelligent();
        parameters.setModelId(ChatModelObject.getInstance(project).getModelID());
        parameters.setDeepseek(params.getBody().getDeepseek());
        StreamParams streamParams = new StreamParams();
        streamParams.setBody(params.getBody());
        streamParams.setInline(params.isInline());
        streamParams.setChatMessageManager(params.getChatMessageManager());
        streamParams.setParameters(parameters);
        this.addTraceInfo(parameters, params.getBody());
        if (this.shouldAccessCodeGenieCentralService(params.getBody().getMenuTask())) {
            if (params.isInline()) {
                this.generateLLMAnswerRetry(project, streamParams, textCode);
            } else {
                ChatManager.getInstance(project).request(params.getBody(), traceInfo -> {
                    parameters.respStartTime = traceInfo.getTriggerTime();
                    this.onSuccess(textCode, agentId, streamParams, traceInfo.getAnswer());
                }, error -> ChatMessageServiceImpl.onError(project, textCode, params.getChatMessageManager(), error, params.getBody()));
            }
        } else {
            log.error("The task type is not supported: {}", (Object)params.getBody().getTask());
        }
    }

    private void addTraceInfo(ChatInStreamParameters parameters, QuestionBodyData data) {
        Optional<Map<String, Object>> parameterOption = Optional.ofNullable(data.getTaskParameters());
        parameterOption.map(map -> map.get("cursorContext")).ifPresent(context -> parameters.setCaretContext(ChatMessageUtil.checkAndCast(context, FileInfo.class)));
        parameterOption.map(map -> map.get("selectedFileList")).ifPresent(items -> parameters.setFileContext(ChatMessageUtil.filterAndCast(ChatMessageUtil.checkAndCast(items, List.class), FileInfo.class)));
        Optional.ofNullable(data.getAttachmentContext()).ifPresent(prompt -> parameters.setContextPromptLength(prompt.length()));
        parameterOption.map(map -> map.get("chosenTag")).ifPresent(chosenTag -> parameters.setPaletteChosenTag(ChatMessageUtil.checkAndCast(chosenTag, String.class)));
        parameterOption.map(map -> map.get("isThirdPartyModel")).ifPresent(isThirdPartyModel -> parameters.setIsThirdPartyModel(ChatMessageUtil.checkAndCast(isThirdPartyModel, Boolean.class)));
        parameterOption.ifPresent(map -> {
            Object enableLocalRagObj = map.get("enableLocalRag");
            if (enableLocalRagObj instanceof Boolean) {
                Boolean enableLocalRag = (Boolean)enableLocalRagObj;
                parameters.setEnableLocalRag(enableLocalRag);
            }
        });
        parameterOption.ifPresent(map -> {
            Object numCitedReposObj = map.get("numCitedRepos");
            if (numCitedReposObj instanceof Integer) {
                Integer numCitedRepos = (Integer)numCitedReposObj;
                parameters.setNumCitedRepos(numCitedRepos);
            }
        });
        parameterOption.ifPresent(map -> {
            Object ragContextLengthObj = map.get("ragContextLength");
            if (ragContextLengthObj instanceof Long) {
                Long ragContextLength = (Long)ragContextLengthObj;
                parameters.setRagContextLength(ragContextLength);
            }
        });
    }

    private boolean shouldAccessCodeGenieCentralService(String menuTask) {
        return MenuTaskEnum.CHAT.getType().equals(menuTask) || MenuTaskEnum.IN_LINE_CHAT.getType().equals(menuTask) || MenuTaskEnum.UT.getType().equals(menuTask) || MenuTaskEnum.EXPLAIN.getType().equals(menuTask) || MenuTaskEnum.isInsightIntent(menuTask);
    }

    private void onSuccess(@NotNull String textCode, String agentId, StreamParams params, String message) {
        if (textCode == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(10);
        }
        try {
            this.startInStreamAdapter(message, textCode, agentId, params);
        }
        catch (IOException e) {
            log.error("get answer error:{} {}", e.getClass(), (Object)e.getMessage());
            params.getChatMessageManager().notificationErrorMessage(I18nBundle.message((String)"request.fail", (Object[])new Object[0]), textCode, false, params.getBody());
        }
    }

    private static void onError(@NotNull Project project, @NotNull String textCode, ChatMessageManager chatMessageManager, Throwable error, QuestionBodyData body) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(11);
        }
        if (textCode == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(12);
        }
        log.error(error.getMessage());
        if (error instanceof UnknownHostException) {
            chatMessageManager.notificationErrorMessage(I18nBundle.message((String)"request.fail.check.romain", (Object[])new Object[0]), textCode, false, body);
        } else if (error instanceof TimeoutException) {
            chatMessageManager.notificationErrorMessage(I18nBundle.message((String)"request.time.out", (Object[])new Object[0]), textCode, false, body);
        } else if (TsBotServiceUtil.isLimitedStatusCode((Throwable)error)) {
            chatMessageManager.notificationErrorMessage(I18nBundle.message((String)"request.limit", (Object[])new Object[0]), textCode, false, body);
        } else if (TsBotServiceUtil.isNotWhileList((Throwable)error)) {
            chatMessageManager.notificationErrorMessage(I18nBundle.message((String)"request.fail.not.whitelist.with.url", (Object[])new Object[0]), textCode, false, body);
            NotificationUtil.warnWithActions((Project)project, (String)PluginInfoUtils.getPluginName(), (String)I18nBundle.message((String)"request.fail.not.whitelist", (Object[])new Object[0]), (NotificationAction[])new NotificationAction[0]);
        } else {
            chatMessageManager.notificationErrorMessage(I18nBundle.message((String)"request.fail", (Object[])new Object[0]), textCode, false, body);
        }
    }

    public void startInStreamAdapter(@NotNull String message, @NotNull String text, String agentId, StreamParams params) throws IOException {
        if (message == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(13);
        }
        if (text == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(14);
        }
        log.info("chat answering");
        if (params.getChatMessageManager().isDone()) {
            return;
        }
        try (ByteArrayInputStream inputStream = new ByteArrayInputStream(message.getBytes(StandardCharsets.UTF_8));){
            try (BufferedReader reader = new BufferedReader(new InputStreamReader((InputStream)inputStream, StandardCharsets.UTF_8));){
                params.getChatMessageManager().startInStream(reader, text, agentId, params);
            }
            catch (NumberFormatException e) {
                log.error("Exception capture and handling of character breakage in equal sign encoding");
            }
        }
    }

    private static void handleLLMError(@NotNull Project project) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(15);
        }
        InlineChatHTMLPanel panel = InlineChatHTMLPanel.getInstance(project);
        ChatMessageManager.getInstance(project).traceAiRequest(true, MenuTaskEnum.IN_LINE_CHAT.getType(), ChatMessageManager.getInstance(project).getChatInStreamParameters(), false, "Third-Party Model's request is out of time");
        ChatMessageService.getInstance().stopAnswer(project, true);
        panel.postMessage("abortFinish");
    }

    public void generateLLMAnswerRetry(@NotNull Project project, StreamParams params, String text) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(16);
        }
        InlineChatRetryData retryData = null;
        boolean needRetry = true;
        for (int i = 0; i <= 3 && (needRetry = (retryData = this.generateLLMAnswer(project, params, text)).isNeedRetry()); ++i) {
            try {
                Thread.sleep(60000L);
                continue;
            }
            catch (InterruptedException e) {
                log.error("inline chat retry sleep error.");
            }
        }
        if (needRetry) {
            params.getChatMessageManager().notificationErrorMessage(I18nBundle.message((String)"request.time.out", (Object[])new Object[0]), text, false, params.getBody());
        }
        if (retryData != null && retryData.isHasError()) {
            ChatMessageServiceImpl.handleLLMError(project);
        }
    }

    public InlineChatRetryData generateLLMAnswer(@NotNull Project project, StreamParams params, String text) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(17);
        }
        ChatModelObject chatModelObject = ChatModelObject.getInstance(project);
        boolean isThirdPartyModel = chatModelObject.checkIsThirdPartyModel();
        String llmInput = PromptBuilder.buildPrompt(project, text, params.getBody().getTaskParameters(), isThirdPartyModel);
        MessageContext messageContext = chatModelObject.getMessageContext(llmInput);
        LLMService llmService = chatModelObject.updateLLMService();
        if (llmService == null) {
            chatModelObject.handleModelNotExit();
            return new InlineChatRetryData(false, false);
        }
        try {
            LLMResponse llmResponse = llmService.chat(messageContext);
            String answer = llmResponse.getAiMessage().text();
            chatModelObject.closeLLMService();
            params.getParameters().requestDottingInfo.setRespEndTime(System.currentTimeMillis());
            InlineChatService.getInstance(project).clearDiffCache();
            chatModelObject.handleParams(params.getBody(), params.getParameters(), params.getChatMessageManager().getMyChatId(), text, answer);
            if (llmService.getNonStreamingChatSet().contains(messageContext.getChatId())) {
                ChatMessageManager.handleInlineChatResponse(answer, project);
                log.info("Chat respEndTime is:{}", (Object)params.getParameters().requestDottingInfo.getRespEndTime());
                ChatMessageManager.getInstance(project).doneTheMessage(params.getParameters().answerId, params.getBody().getMenuTask(), true, ChatMessagePostType.RESPONSE_DONE.getType(), true);
                params.getParameters().isBreak = true;
                params.getParameters().requestDottingInfo.setRequestStatus(RequestStatusType.SUCCESS);
                ChatMessageManager.getInstance(project).traceAiRequest(params.isInline(), params.getBody().getMenuTask(), params.getParameters(), true, null);
                llmService.cancelChatNoStreaming(messageContext.getChatId());
            }
            return new InlineChatRetryData(false, false);
        }
        catch (InterruptedException | ExecutionException | TimeoutException e) {
            log.error("Inline-Chat LLM chat Exception");
            boolean isRetry = this.parseException(project, text, params.getChatMessageManager(), e, params.getBody());
            return new InlineChatRetryData(isRetry, true);
        }
    }

    private boolean parseException(@NotNull Project project, @NotNull String text, ChatMessageManager chatMessageManager, Throwable error, QuestionBodyData body) {
        if (project == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(18);
        }
        if (text == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(19);
        }
        boolean needRetry = false;
        if (ChatMessageManager.getInstance(project).isLLMResponseDone()) {
            log.warn("[MergeChat] onFailed is stopped");
            return needRetry;
        }
        if (error instanceof TimeoutException) {
            chatMessageManager.notificationErrorMessage(I18nBundle.message((String)"request.time.out", (Object[])new Object[0]), text, false, body);
        } else if (error instanceof ExecutionException) {
            needRetry = (Boolean)ExceptionCaptureUtil.handleExceptionWithAdditionalLogicAndReturn(() -> ChatMessageServiceImpl.handleBanNotify(text, chatMessageManager, (ExecutionException)error, body), e -> chatMessageManager.notificationErrorMessage(ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]), text, false, body), (Object)false, (String)"error message");
        } else {
            chatMessageManager.notificationErrorMessage(I18nBundle.message((String)"request.fail", (Object[])new Object[0]), text, false, body);
        }
        return needRetry;
    }

    private static boolean handleBanNotify(@NotNull String textCode, ChatMessageManager chatMessageManager, ExecutionException error, QuestionBodyData body) {
        String errorMessage;
        ErrorResponse errorResponse;
        if (textCode == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(20);
        }
        if ((errorResponse = (ErrorResponse)JsonUtil.parseObject((String)(errorMessage = ChatMessageServiceImpl.parseErrorMessage(error.getMessage())), ErrorResponse.class)) == null) {
            log.error("error response null");
            ChatMessageServiceImpl.handleCommonMessage(textCode, chatMessageManager, body);
            return false;
        }
        ErrorDetail errorDetail = errorResponse.getError();
        if (errorDetail == null) {
            log.error("error detail null");
            ChatMessageServiceImpl.handleCommonMessage(textCode, chatMessageManager, body);
            return false;
        }
        log.warn("response error:{}", (Object)errorDetail);
        ErrorType type = ErrorType.fromValue((String)errorDetail.getType());
        switch (type) {
            case SCAS_FORBIDDEN: 
            case INVALID_MODEL: 
            case BAD_REQUEST: 
            case SYSTEM_ERROR: 
            case SCAS_REJECT: 
            case MODEL_SERVICE_SCAS_REJECT: 
            case OVER_LIMIT_REQUEST_BODY: 
            case UNAUTHORIZED: {
                ChatMessageServiceImpl.handleCommonMessageError(textCode, errorDetail, chatMessageManager, body);
                break;
            }
            case TIMEOUT_ERROR: 
            case USER_RATE_LIMIT: 
            case MODEL_SERVICE_RATE_LIMIT: {
                return true;
            }
            default: {
                ChatMessageServiceImpl.handleCommonMessage(textCode, chatMessageManager, body);
            }
        }
        return false;
    }

    private static String parseErrorMessage(String message) {
        int colonIndex;
        String errorMessage = message;
        if (errorMessage == null) {
            errorMessage = "";
        }
        if ((colonIndex = errorMessage.indexOf(58)) != -1) {
            errorMessage = errorMessage.substring(colonIndex + 1).trim();
        }
        return errorMessage;
    }

    private static void handleCommonMessage(@NotNull String textCode, ChatMessageManager chatMessageManager, QuestionBodyData body) {
        if (textCode == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(21);
        }
        chatMessageManager.notificationErrorMessage(ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]), textCode, false, body);
    }

    private static void handleCommonMessageError(@NotNull String textCode, ErrorDetail errorDetail, ChatMessageManager chatMessageManager, QuestionBodyData body) {
        if (textCode == null) {
            ChatMessageServiceImpl.$$$reportNull$$$0(22);
        }
        String text = errorDetail.getMessage() != null ? errorDetail.getMessage() : null;
        chatMessageManager.notificationErrorMessage(StringUtils.isEmpty((CharSequence)text) ? ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]) : text, textCode, false, body);
    }

    private static /* synthetic */ void $$$reportNull$$$0(int n) {
        Object[] objectArray;
        Object[] objectArray2;
        Object[] objectArray3 = new Object[3];
        switch (n) {
            default: {
                objectArray2 = objectArray3;
                objectArray3[0] = "project";
                break;
            }
            case 7: 
            case 14: 
            case 19: {
                objectArray2 = objectArray3;
                objectArray3[0] = "text";
                break;
            }
            case 9: 
            case 10: 
            case 12: 
            case 20: 
            case 21: 
            case 22: {
                objectArray2 = objectArray3;
                objectArray3[0] = "textCode";
                break;
            }
            case 13: {
                objectArray2 = objectArray3;
                objectArray3[0] = "message";
                break;
            }
        }
        objectArray2[1] = "com/huawei/codegenie/chat/components/ChatMessageServiceImpl";
        switch (n) {
            default: {
                objectArray = objectArray2;
                objectArray2[2] = "showLoginDialog";
                break;
            }
            case 1: {
                objectArray = objectArray2;
                objectArray2[2] = "checkServiceStatement";
                break;
            }
            case 2: {
                objectArray = objectArray2;
                objectArray2[2] = "dottingAccept";
                break;
            }
            case 3: {
                objectArray = objectArray2;
                objectArray2[2] = "traceApplyRate";
                break;
            }
            case 4: {
                objectArray = objectArray2;
                objectArray2[2] = "createSessions";
                break;
            }
            case 5: {
                objectArray = objectArray2;
                objectArray2[2] = "stopAnswer";
                break;
            }
            case 6: 
            case 7: {
                objectArray = objectArray2;
                objectArray2[2] = "generateAnswer";
                break;
            }
            case 8: 
            case 9: {
                objectArray = objectArray2;
                objectArray2[2] = "startAnswer";
                break;
            }
            case 10: {
                objectArray = objectArray2;
                objectArray2[2] = "onSuccess";
                break;
            }
            case 11: 
            case 12: {
                objectArray = objectArray2;
                objectArray2[2] = "onError";
                break;
            }
            case 13: 
            case 14: {
                objectArray = objectArray2;
                objectArray2[2] = "startInStreamAdapter";
                break;
            }
            case 15: {
                objectArray = objectArray2;
                objectArray2[2] = "handleLLMError";
                break;
            }
            case 16: {
                objectArray = objectArray2;
                objectArray2[2] = "generateLLMAnswerRetry";
                break;
            }
            case 17: {
                objectArray = objectArray2;
                objectArray2[2] = "generateLLMAnswer";
                break;
            }
            case 18: 
            case 19: {
                objectArray = objectArray2;
                objectArray2[2] = "parseException";
                break;
            }
            case 20: {
                objectArray = objectArray2;
                objectArray2[2] = "handleBanNotify";
                break;
            }
            case 21: {
                objectArray = objectArray2;
                objectArray2[2] = "handleCommonMessage";
                break;
            }
            case 22: {
                objectArray = objectArray2;
                objectArray2[2] = "handleCommonMessageError";
                break;
            }
        }
        throw new IllegalArgumentException(String.format("Argument for @NotNull parameter '%s' of %s.%s must not be null", objectArray));
    }
}

