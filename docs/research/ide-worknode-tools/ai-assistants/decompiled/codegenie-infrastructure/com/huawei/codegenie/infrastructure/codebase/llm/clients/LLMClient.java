/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.chat.request.ChatRequest
 */
package com.huawei.codegenie.infrastructure.codebase.llm.clients;

import com.huawei.codegenie.infrastructure.codebase.llm.ChatStream;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.chat.request.ChatRequest;

public interface LLMClient {
    public boolean isInner();

    public ChatStream chat(ChatRequest var1);

    public StreamingChatModel generateStreamingChatModel(String var1, String var2);
}

