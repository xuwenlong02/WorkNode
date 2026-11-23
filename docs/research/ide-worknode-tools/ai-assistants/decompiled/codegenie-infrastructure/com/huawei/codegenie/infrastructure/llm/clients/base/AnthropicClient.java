/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.http.client.HttpClientBuilder
 *  dev.langchain4j.model.anthropic.AnthropicChatModel
 *  dev.langchain4j.model.anthropic.AnthropicStreamingChatModel
 *  dev.langchain4j.model.anthropic.AnthropicStreamingChatModel$AnthropicStreamingChatModelBuilder
 *  dev.langchain4j.model.chat.ChatModel
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.chat.request.ToolChoice
 */
package com.huawei.codegenie.infrastructure.llm.clients.base;

import com.huawei.codegenie.infrastructure.llm.clients.base.AbstractLLMClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.proxy.ProxyConfiguratorFactory;
import dev.langchain4j.http.client.HttpClientBuilder;
import dev.langchain4j.model.anthropic.AnthropicChatModel;
import dev.langchain4j.model.anthropic.AnthropicStreamingChatModel;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.chat.request.ToolChoice;
import java.time.Duration;

public class AnthropicClient
extends AbstractLLMClient {
    public AnthropicClient(ModelParameter modelParameter) {
        super(modelParameter);
    }

    @Override
    public ChatModel generateChatModel(String chatId) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating Anthropic chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getApiKey(), "ApiKey cannot be null in generating Anthropic chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getBaseUrl(), "Baseurl cannot be null in generating Anthropic chat model", new Object[0]);
        return AnthropicChatModel.builder().apiKey(this.modelParameter.getApiKey()).modelName(this.modelParameter.getModel()).baseUrl(this.modelParameter.getBaseUrl()).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder()).timeout(Duration.ofSeconds(300L)).build();
    }

    @Override
    public StreamingChatModel generateStreamingChatModel(String chatId, String sessionId, boolean enableThinking) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating Anthropic streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getApiKey(), "ApiKey cannot be null in generating Anthropic streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getBaseUrl(), "Baseurl cannot be null in generating Anthropic streaming chat model", new Object[0]);
        AnthropicStreamingChatModel.AnthropicStreamingChatModelBuilder builder = AnthropicStreamingChatModel.builder();
        if (enableThinking) {
            builder.returnThinking(Boolean.valueOf(true)).sendThinking(Boolean.valueOf(true)).thinkingBudgetTokens(Integer.valueOf(1000));
        }
        if (null != this.modelParameter.getTopP()) {
            builder.topP(this.modelParameter.getTopP());
        }
        if (null != this.modelParameter.getTopK()) {
            builder.topK(this.modelParameter.getTopK());
        }
        if (null != this.modelParameter.getTemperature()) {
            builder.temperature(this.modelParameter.getTemperature());
        }
        return builder.apiKey(this.modelParameter.getApiKey()).modelName(this.modelParameter.getModel()).baseUrl(this.modelParameter.getBaseUrl()).disableParallelToolUse(Boolean.valueOf(true)).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder().readTimeout(Duration.ofSeconds(300L))).cacheTools(Boolean.valueOf(true)).cacheSystemMessages(Boolean.valueOf(true)).toolChoice(ToolChoice.AUTO).timeout(Duration.ofSeconds(300L)).build();
    }

    @Override
    public boolean supportsToolCalling(ModelParameter modelParameter) {
        return true;
    }
}

