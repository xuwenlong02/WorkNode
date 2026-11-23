/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.data.message.ChatMessage
 *  dev.langchain4j.model.chat.ChatModel
 *  dev.langchain4j.model.chat.StreamingChatModel
 */
package com.huawei.codegenie.infrastructure.llm.clients.base;

import com.huawei.codegenie.infrastructure.agent.chat.response.DefaultStreamingChatResponseHandler;
import com.huawei.codegenie.infrastructure.llm.model.bo.ChatResponseWrapper;
import com.huawei.codegenie.infrastructure.llm.model.bo.MessageContext;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import dev.langchain4j.data.message.ChatMessage;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import java.util.List;
import java.util.concurrent.CompletableFuture;

public interface BaseLLMClient {
    public void chatStreaming(MessageContext var1, DefaultStreamingChatResponseHandler var2);

    public CompletableFuture<ChatResponseWrapper> chat(MessageContext var1);

    public boolean supportsToolCalling(ModelParameter var1);

    public void setChatHistory(List<ChatMessage> var1);

    public ChatModel generateChatModel(String var1);

    public StreamingChatModel generateStreamingChatModel(String var1, String var2, boolean var3);
}

