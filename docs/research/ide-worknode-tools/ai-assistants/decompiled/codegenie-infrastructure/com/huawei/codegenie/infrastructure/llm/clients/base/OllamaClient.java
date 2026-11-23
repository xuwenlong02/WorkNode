/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.model.chat.ChatModel
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.ollama.OllamaChatModel$OllamaChatModelBuilder
 *  dev.langchain4j.model.ollama.OllamaStreamingChatModel$OllamaStreamingChatModelBuilder
 */
package com.huawei.codegenie.infrastructure.llm.clients.base;

import com.huawei.codegenie.infrastructure.llm.clients.base.AbstractLLMClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.ollama.OllamaChatModel;
import dev.langchain4j.model.ollama.OllamaStreamingChatModel;
import java.time.Duration;

public class OllamaClient
extends AbstractLLMClient {
    public OllamaClient(ModelParameter modelParameter) {
        super(modelParameter);
    }

    @Override
    public ChatModel generateChatModel(String chatId) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating Ollama chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getBaseUrl(), "Baseurl cannot be null in generating Ollama chat model", new Object[0]);
        OllamaChatModel.OllamaChatModelBuilder builder = new OllamaChatModel.OllamaChatModelBuilder();
        return ((OllamaChatModel.OllamaChatModelBuilder)((OllamaChatModel.OllamaChatModelBuilder)((OllamaChatModel.OllamaChatModelBuilder)builder.modelName(this.modelParameter.getModel())).baseUrl(this.modelParameter.getBaseUrl())).timeout(Duration.ofSeconds(300L))).build();
    }

    @Override
    public StreamingChatModel generateStreamingChatModel(String chatId, String sessionId, boolean enableThinking) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating Ollama streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getBaseUrl(), "Baseurl cannot be null in generating Ollama streaming chat model", new Object[0]);
        OllamaStreamingChatModel.OllamaStreamingChatModelBuilder builder = new OllamaStreamingChatModel.OllamaStreamingChatModelBuilder();
        return ((OllamaStreamingChatModel.OllamaStreamingChatModelBuilder)((OllamaStreamingChatModel.OllamaStreamingChatModelBuilder)((OllamaStreamingChatModel.OllamaStreamingChatModelBuilder)builder.modelName(this.modelParameter.getModel())).baseUrl(this.modelParameter.getBaseUrl())).timeout(Duration.ofSeconds(300L))).build();
    }

    @Override
    public boolean supportsToolCalling(ModelParameter modelParameter) {
        return true;
    }
}

