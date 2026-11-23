/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.chat.request.ChatRequest
 *  dev.langchain4j.model.chat.response.ChatResponse
 *  dev.langchain4j.model.chat.response.CompleteToolCall
 *  dev.langchain4j.model.chat.response.PartialThinking
 *  dev.langchain4j.model.chat.response.PartialToolCall
 *  dev.langchain4j.model.chat.response.StreamingChatResponseHandler
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.codebase.llm.clients;

import com.huawei.codegenie.infrastructure.codebase.llm.ChatStream;
import com.huawei.codegenie.infrastructure.codebase.llm.clients.LLMClient;
import com.huawei.codegenie.infrastructure.codebase.llm.event.CompleteResponseEvent;
import com.huawei.codegenie.infrastructure.codebase.llm.event.CompleteToolCallEvent;
import com.huawei.codegenie.infrastructure.codebase.llm.event.ErrorEvent;
import com.huawei.codegenie.infrastructure.codebase.llm.event.PartialResponseEvent;
import com.huawei.codegenie.infrastructure.codebase.llm.event.PartialThinkingEvent;
import com.huawei.codegenie.infrastructure.codebase.llm.event.PartialToolCallEvent;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.chat.request.ChatRequest;
import dev.langchain4j.model.chat.response.ChatResponse;
import dev.langchain4j.model.chat.response.CompleteToolCall;
import dev.langchain4j.model.chat.response.PartialThinking;
import dev.langchain4j.model.chat.response.PartialToolCall;
import dev.langchain4j.model.chat.response.StreamingChatResponseHandler;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public abstract class AbstractLLMClient
implements LLMClient {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(AbstractLLMClient.class);
    protected final ModelParameter modelParameter;
    protected StreamingChatModel streamingChatModel;
    protected final boolean isInner;

    protected AbstractLLMClient(ModelParameter modelParameter, String chatId, String sessionId, boolean isInner) {
        this.modelParameter = modelParameter;
        this.streamingChatModel = this.generateStreamingChatModel(chatId, sessionId);
        this.isInner = isInner;
        log.info("[CodeBase] Streaming llm client initialized successfully");
    }

    @Override
    public ChatStream chat(ChatRequest request) {
        if (request == null) {
            log.warn("[CodeBase] Chat request is null, stop chat");
            return new ChatStream();
        }
        ChatStream chatStream = new ChatStream();
        this.streamingChatModel.chat(request, this.createResponseHandler(chatStream));
        return chatStream;
    }

    private StreamingChatResponseHandler createResponseHandler(final ChatStream stream) {
        return new StreamingChatResponseHandler(){

            public void onPartialResponse(String partial) {
                stream.add(new PartialResponseEvent(partial));
            }

            public void onPartialThinking(PartialThinking partialThinking) {
                stream.add(new PartialThinkingEvent(partialThinking.text()));
            }

            public void onCompleteResponse(ChatResponse response) {
                stream.add(new CompleteResponseEvent(response));
            }

            public void onPartialToolCall(PartialToolCall toolCall) {
                stream.add(new PartialToolCallEvent(toolCall));
            }

            public void onCompleteToolCall(CompleteToolCall toolCall) {
                stream.add(new CompleteToolCallEvent(toolCall));
            }

            public void onError(Throwable error) {
                stream.add(new ErrorEvent(error));
            }
        };
    }

    @Override
    @Generated
    public boolean isInner() {
        return this.isInner;
    }
}

