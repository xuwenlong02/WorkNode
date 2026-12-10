/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.exception.AIRuntimeException
 *  dev.langchain4j.agent.tool.ToolSpecification
 *  dev.langchain4j.data.message.ChatMessage
 *  dev.langchain4j.data.message.Content
 *  dev.langchain4j.data.message.ImageContent
 *  dev.langchain4j.data.message.ImageContent$DetailLevel
 *  dev.langchain4j.data.message.TextContent
 *  dev.langchain4j.data.message.UserMessage
 *  dev.langchain4j.model.chat.ChatModel
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.chat.request.ChatRequest
 *  dev.langchain4j.model.chat.request.ChatRequest$Builder
 *  dev.langchain4j.model.chat.request.ToolChoice
 *  dev.langchain4j.model.chat.response.ChatResponse
 *  dev.langchain4j.model.chat.response.StreamingChatResponseHandler
 *  lombok.Generated
 *  org.apache.commons.collections.CollectionUtils
 *  org.apache.commons.lang3.StringUtils
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm.clients.base;

import com.huawei.codegenie.common.exception.AIRuntimeException;
import com.huawei.codegenie.infrastructure.agent.chat.model.ImageInfo;
import com.huawei.codegenie.infrastructure.agent.chat.response.DefaultStreamingChatResponseHandler;
import com.huawei.codegenie.infrastructure.llm.clients.base.BaseLLMClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ChatResponseWrapper;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.LocalFileUtil;
import dev.langchain4j.agent.tool.ToolSpecification;
import dev.langchain4j.data.message.ChatMessage;
import dev.langchain4j.data.message.Content;
import dev.langchain4j.data.message.ImageContent;
import dev.langchain4j.data.message.TextContent;
import dev.langchain4j.data.message.UserMessage;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.chat.request.ChatRequest;
import dev.langchain4j.model.chat.request.ToolChoice;
import dev.langchain4j.model.chat.response.ChatResponse;
import dev.langchain4j.model.chat.response.StreamingChatResponseHandler;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.CompletableFuture;
import lombok.Generated;
import org.apache.commons.collections.CollectionUtils;
import org.apache.commons.lang3.StringUtils;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public abstract class AbstractLLMClient
implements BaseLLMClient {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(AbstractLLMClient.class);
    protected StreamingChatModel streamingChatModel;
    protected StreamingChatModel streamingChatThinkingModel;
    protected ChatModel chatModel;
    protected ModelParameter modelParameter;
    protected List<ChatMessage> messageHistory;

    protected AbstractLLMClient(ModelParameter modelParameter) {
        AssertUtil.ensureNotNull(modelParameter, "ModelParameter cannot be null", new Object[0]);
        this.modelParameter = modelParameter;
    }

    @Override
    public final CompletableFuture<ChatResponseWrapper> chat(MessageContext messageContext) {
        if (null == messageContext) {
            log.warn("Message context is null, stop chat");
            return CompletableFuture.completedFuture(null);
        }
        List<ChatMessage> messages = this.generateMessages(messageContext, messageContext.isReuseHistory());
        return this.noStreamingResponse(messageContext, messages);
    }

    @Override
    public void chatStreaming(MessageContext messageContext, DefaultStreamingChatResponseHandler streamingChatResponseHandler) {
        List<ChatMessage> messages = this.generateMessages(messageContext, messageContext.isReuseHistory());
        this.streamingResponse(messageContext, messages, streamingChatResponseHandler);
    }

    @Override
    public final void setChatHistory(List<ChatMessage> messages) {
        this.messageHistory = new ArrayList<ChatMessage>(messages);
    }

    private CompletableFuture<ChatResponseWrapper> noStreamingResponse(MessageContext messageContext, List<ChatMessage> messages) {
        ChatRequest.Builder chatRequestBuilder = this.getChatRequestBuilder(messages, messageContext);
        if (null == this.chatModel) {
            this.chatModel = this.generateChatModel(messageContext.getChatId());
            log.info("NoStreaming client initialized successfully");
        }
        return CompletableFuture.supplyAsync(() -> {
            ChatResponse chatResponse = this.chatModel.chat(chatRequestBuilder.build());
            return new ChatResponseWrapper(chatResponse, UUID.randomUUID().toString());
        });
    }

    private void streamingResponse(MessageContext messageContext, List<ChatMessage> messages, DefaultStreamingChatResponseHandler streamingChatResponseHandler) {
        ChatRequest.Builder chatRequestBuilder = this.getChatRequestBuilder(messages, messageContext);
        boolean enableThinking = messageContext.getEnableThinking();
        if (enableThinking) {
            this.streamingChatThinkingModel = this.generateStreamingChatModel(messageContext.getChatId(), messageContext.getSessionId(), true);
            log.info("Thinking streaming client initialized successfully");
            this.streamingChatThinkingModel.chat(chatRequestBuilder.build(), (StreamingChatResponseHandler)streamingChatResponseHandler);
            return;
        }
        this.streamingChatModel = this.generateStreamingChatModel(messageContext.getChatId(), messageContext.getSessionId(), false);
        log.info("Streaming client initialized successfully");
        this.streamingChatModel.chat(chatRequestBuilder.build(), (StreamingChatResponseHandler)streamingChatResponseHandler);
    }

    private List<ChatMessage> generateMessages(MessageContext messageContext, boolean reuseHistory) {
        ArrayList<ChatMessage> messages;
        ArrayList<Object> arrayList = messages = reuseHistory ? new ArrayList<ChatMessage>(this.messageHistory) : new ArrayList();
        if (messageContext.isSnapshotTool()) {
            return messages;
        }
        String snapshotQuestion = messageContext.getSnapshotQuestion();
        ImageInfo imageInput = messageContext.getImageInput();
        UserMessage userMessage = this.createUserMessage(snapshotQuestion, imageInput);
        messages.add((ChatMessage)userMessage);
        return messages;
    }

    private UserMessage createUserMessage(String snapshotQuestion, ImageInfo imageInput) {
        if (null != imageInput) {
            String extension = LocalFileUtil.getFileExtension(imageInput.getName());
            return UserMessage.from((Content[])new Content[]{TextContent.from((String)snapshotQuestion), ImageContent.from((String)imageInput.getImageSrc(), (String)("image/" + ("jpg".equals(extension) ? "jpeg" : extension)), (ImageContent.DetailLevel)ImageContent.DetailLevel.AUTO)});
        }
        if (StringUtils.isNotEmpty((CharSequence)snapshotQuestion)) {
            return UserMessage.from((String)snapshotQuestion);
        }
        throw new AIRuntimeException("Cannot create user message: no valid input provided");
    }

    protected ChatRequest.Builder getChatRequestBuilder(List<ChatMessage> messages, MessageContext messageContext) {
        ChatRequest.Builder chatRequestBuilder = ChatRequest.builder().messages(messages);
        List<ToolSpecification> tools = messageContext.getToolList();
        if (CollectionUtils.isNotEmpty(tools)) {
            chatRequestBuilder.toolSpecifications(tools).toolChoice(ToolChoice.AUTO);
            log.info("Tools added to request, tool size is {}", (Object)tools.size());
        }
        return chatRequestBuilder;
    }
}

