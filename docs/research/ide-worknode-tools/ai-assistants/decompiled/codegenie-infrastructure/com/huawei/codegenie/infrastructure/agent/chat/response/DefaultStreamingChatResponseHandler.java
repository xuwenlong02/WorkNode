/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.alibaba.fastjson2.JSONException
 *  com.alibaba.fastjson2.JSONObject
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  com.huawei.codegenie.common.i18n.ChatI18nBundle
 *  com.huawei.codegenie.common.jcefcallback.NotifyCallback
 *  com.huawei.codegenie.common.util.JsonUtil
 *  com.huawei.codegenie.common.util.SingletonUtil
 *  com.intellij.openapi.project.Project
 *  dev.langchain4j.model.chat.response.ChatResponse
 *  dev.langchain4j.model.chat.response.PartialThinking
 *  dev.langchain4j.model.chat.response.StreamingChatResponseHandler
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.agent.chat.response;

import com.alibaba.fastjson2.JSONException;
import com.alibaba.fastjson2.JSONObject;
import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.common.i18n.ChatI18nBundle;
import com.huawei.codegenie.common.jcefcallback.NotifyCallback;
import com.huawei.codegenie.common.util.JsonUtil;
import com.huawei.codegenie.common.util.SingletonUtil;
import com.huawei.codegenie.infrastructure.agent.SubAgentManager;
import com.huawei.codegenie.infrastructure.enums.AgentType;
import com.huawei.codegenie.infrastructure.enums.ErrorType;
import com.huawei.codegenie.infrastructure.llm.clients.MessageEmitter;
import com.huawei.codegenie.infrastructure.llm.clients.StreamAdapter;
import com.huawei.codegenie.infrastructure.llm.model.bo.ChatResponseWrapper;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageResponse;
import com.huawei.codegenie.infrastructure.llm.model.vo.ErrorDetail;
import com.huawei.codegenie.infrastructure.llm.model.vo.ErrorResponse;
import com.huawei.codegenie.infrastructure.utils.CodeBlockStreamExtractor;
import com.intellij.openapi.project.Project;
import dev.langchain4j.model.chat.response.ChatResponse;
import dev.langchain4j.model.chat.response.PartialThinking;
import dev.langchain4j.model.chat.response.StreamingChatResponseHandler;
import java.util.List;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.atomic.AtomicBoolean;
import java.util.concurrent.atomic.AtomicReference;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class DefaultStreamingChatResponseHandler
implements StreamingChatResponseHandler {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(DefaultStreamingChatResponseHandler.class);
    protected final MessageContext ctx;
    protected final CompletableFuture<ChatResponseWrapper> future;
    protected final AtomicBoolean cancelFlag;
    protected final AtomicReference<StreamAdapter> streamTextRef;

    public DefaultStreamingChatResponseHandler(MessageContext ctx, CompletableFuture<ChatResponseWrapper> future) {
        this.ctx = ctx;
        this.future = future;
        this.cancelFlag = new AtomicBoolean(false);
        this.streamTextRef = new AtomicReference<StreamAdapter>(new StreamAdapter());
    }

    public void onPartialThinking(PartialThinking partialThinking) {
        this.handlePartialResponse(() -> {
            MessageResponse msgResp = MessageResponse.addThinkingResponse(this.ctx.getChatId(), this.ctx.getMessageId(), partialThinking.text());
            if (this.isAskEnhancement() && this.ctx.isEnableCodeCheck()) {
                msgResp.setFinalAnswer(false);
            } else {
                msgResp.setFinalAnswer(true);
            }
            MessageEmitter.getInstance(this.ctx.getProject()).receiveMessageChunk(msgResp);
        });
    }

    public void onPartialResponse(String partialResponse) {
        this.handlePartialResponse(() -> {
            MessageResponse msgResp = MessageResponse.addTextResponse(this.ctx.getChatId(), this.ctx.getMessageId(), partialResponse);
            if (this.isAskEnhancement()) {
                if (this.ctx.isEnableCodeCheck()) {
                    this.streamTextRef.get().processChunk(partialResponse);
                    msgResp.setFinalAnswer(false);
                    this.codeExtraction(false);
                } else {
                    msgResp.setFinalAnswer(true);
                }
            }
            MessageEmitter.getInstance(this.ctx.getProject()).receiveMessageChunk(msgResp);
        });
    }

    private void codeExtraction(boolean isComplete) {
        String currentFullText = this.streamTextRef.get().getText();
        if (currentFullText == null || currentFullText.isEmpty()) {
            return;
        }
        List<CodeBlockStreamExtractor.ExtractedBlock> newBlocks = isComplete ? ((CodeBlockStreamExtractor)SingletonUtil.getInstance(CodeBlockStreamExtractor.class, (Object[])new Object[0])).extractAllRemaining(this.ctx.getChatId(), currentFullText) : ((CodeBlockStreamExtractor)SingletonUtil.getInstance(CodeBlockStreamExtractor.class, (Object[])new Object[0])).extractNewBlocks(this.ctx.getChatId(), currentFullText);
        for (CodeBlockStreamExtractor.ExtractedBlock block : newBlocks) {
            String preContent = currentFullText.substring(Math.max(0, block.startInFullText() - 500), block.startInFullText());
            SubAgentManager.getInstance().launchSubAgent(this.ctx, block, preContent);
        }
        if (isComplete) {
            ((CodeBlockStreamExtractor)SingletonUtil.getInstance(CodeBlockStreamExtractor.class, (Object[])new Object[0])).cleanup(this.ctx.getChatId());
        }
    }

    protected void handlePartialResponse(Runnable processResponse) {
        if (!this.cancelFlag.get()) {
            processResponse.run();
            return;
        }
        this.future.cancel(true);
    }

    public void onCompleteResponse(ChatResponse completeResponse) {
        if (this.cancelFlag.get()) {
            return;
        }
        if (this.isAskEnhancement() && this.ctx.isEnableCodeCheck()) {
            this.codeExtraction(true);
        }
        this.future.complete(new ChatResponseWrapper(completeResponse, this.ctx.getMessageId()));
    }

    public void onError(Throwable error) {
        ErrorResponse errorResponse;
        if (this.cancelFlag.get()) {
            return;
        }
        if (this.isAskEnhancement()) {
            SubAgentManager.getInstance().cancelPendingTasks(this.ctx.getChatId());
            SubAgentManager.getInstance().cleanupSession(this.ctx.getChatId());
            ((CodeBlockStreamExtractor)SingletonUtil.getInstance(CodeBlockStreamExtractor.class, (Object[])new Object[0])).cleanup(this.ctx.getChatId());
        }
        log.error("Error occurred while getting the response: {}", (Object)error.getMessage());
        try {
            errorResponse = (ErrorResponse)JsonUtil.parseObject((String)error.getMessage(), ErrorResponse.class);
        }
        catch (AIRuntimeException exception) {
            String errorMessage = this.getErrorMessage(error.getMessage());
            this.sendErrorResponse(this.ctx, errorMessage);
            this.future.completeExceptionally(error);
            return;
        }
        if (errorResponse == null) {
            this.sendErrorResponse(this.ctx, ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]));
            this.future.completeExceptionally(error);
            return;
        }
        ErrorDetail errorDetail = errorResponse.getError();
        if (errorDetail == null) {
            this.future.completeExceptionally(error);
            return;
        }
        this.handleSpecificError(errorDetail);
    }

    private boolean isAskEnhancement() {
        return this.ctx.getAgentType() == AgentType.HARMONYOS_ASK_ENHANCEMENT_AGENT;
    }

    private String getErrorMessage(String error) {
        try {
            JSONObject errorDetail = JSONObject.parseObject((String)error);
            if (errorDetail == null || !errorDetail.containsKey("error")) {
                return ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]);
            }
            JSONObject errObj = errorDetail.getJSONObject("error");
            if (errObj == null || !errObj.containsKey("message")) {
                return ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]);
            }
            String message = errObj.getString("message");
            if (message == null || message.isEmpty()) {
                return ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]);
            }
            return message;
        }
        catch (JSONException | AIRuntimeException e) {
            return ChatI18nBundle.message((String)"request.fail", (Object[])new Object[0]);
        }
    }

    private void sendErrorResponse(MessageContext messageContext, String errorMessage) {
        NotifyCallback.getInstance((Project)messageContext.getProject()).sendMessage(JsonUtil.toJSONString((Object)MessageResponse.generateErrorResponse(messageContext.getChatId(), messageContext.getMessageId(), errorMessage)));
    }

    private void handleSpecificError(ErrorDetail errorDetail) {
        String type = errorDetail.getType();
        String message = errorDetail.getMessage();
        Object errorParamObject = errorDetail.getParam();
        ErrorType errorType = ErrorType.fromValue(type);
        switch (errorType) {
            case SYSTEM_ERROR: 
            case SCAS_FORBIDDEN: 
            case INVALID_MODEL: 
            case BAD_REQUEST: 
            case SCAS_REJECT: 
            case MODEL_SERVICE_SCAS_REJECT: 
            case UNAUTHORIZED: 
            case OVER_LIMIT_REQUEST_BODY: 
            case TOO_MANY_CONNECTIONS: {
                this.sendErrorResponse(this.ctx, message);
                this.future.complete(null);
                break;
            }
            case TIMEOUT_ERROR: 
            case MODEL_SERVICE_RATE_LIMIT: 
            case USER_RATE_LIMIT: {
                this.future.complete(new ChatResponseWrapper(null, this.ctx.getMessageId(), errorDetail));
                break;
            }
            case WAITING_IN_LINE: {
                this.future.complete(new ChatResponseWrapper(null, this.ctx.getMessageId(), errorDetail));
                break;
            }
            default: {
                this.sendErrorResponse(this.ctx, message);
                this.future.complete(null);
            }
        }
    }

    public void cancel() {
        this.cancelFlag.set(true);
    }

    @Generated
    public CompletableFuture<ChatResponseWrapper> getFuture() {
        return this.future;
    }

    @Generated
    public AtomicBoolean getCancelFlag() {
        return this.cancelFlag;
    }
}

