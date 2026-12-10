/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.http.client.HttpClientBuilder
 *  dev.langchain4j.model.chat.ChatModel
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.chat.request.ChatRequestParameters
 *  dev.langchain4j.model.openai.OpenAiChatModel$OpenAiChatModelBuilder
 *  dev.langchain4j.model.openai.OpenAiChatRequestParameters
 *  dev.langchain4j.model.openai.OpenAiStreamingChatModel$OpenAiStreamingChatModelBuilder
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm.clients.base;

import com.huawei.codegenie.infrastructure.enums.ModelProvider;
import com.huawei.codegenie.infrastructure.llm.clients.base.AbstractLLMClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.proxy.ProxyConfiguratorFactory;
import dev.langchain4j.http.client.HttpClientBuilder;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.chat.request.ChatRequestParameters;
import dev.langchain4j.model.openai.OpenAiChatModel;
import dev.langchain4j.model.openai.OpenAiChatRequestParameters;
import dev.langchain4j.model.openai.OpenAiStreamingChatModel;
import java.time.Duration;
import java.util.Map;
import java.util.Optional;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class OpenAIClient
extends AbstractLLMClient {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(OpenAIClient.class);

    public OpenAIClient(ModelParameter modelParameter) {
        super(modelParameter);
    }

    @Override
    public ChatModel generateChatModel(String chatId) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating OpenAI chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getApiKey(), "ApiKey cannot be null in generating OpenAI chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getBaseUrl(), "Baseurl cannot be null in generating OpenAI chat model", new Object[0]);
        OpenAiChatModel.OpenAiChatModelBuilder builder = new OpenAiChatModel.OpenAiChatModelBuilder();
        if (this.shouldUseMaxCompletionTokens(this.modelParameter)) {
            builder.maxCompletionTokens(this.modelParameter.getMaxCompletionTokens());
        } else {
            builder.maxTokens(this.modelParameter.getMaxTokens());
        }
        if (null != this.modelParameter.getTopP()) {
            builder.topP(this.modelParameter.getTopP());
        }
        if (null != this.modelParameter.getTemperature()) {
            builder.temperature(this.modelParameter.getTemperature());
        }
        Optional<Map<String, Object>> thinkingParameters = this.getThinkingParameters(true);
        thinkingParameters.ifPresent(thinkingMap -> builder.defaultRequestParameters((ChatRequestParameters)OpenAiChatRequestParameters.builder().customParameters(thinkingMap).build()));
        return builder.apiKey(this.modelParameter.getApiKey()).modelName(this.modelParameter.getModel()).baseUrl(this.modelParameter.getBaseUrl()).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder()).strictJsonSchema(Boolean.valueOf(true)).timeout(Duration.ofSeconds(300L)).strictTools(Boolean.valueOf(true)).build();
    }

    @Override
    public StreamingChatModel generateStreamingChatModel(String chatId, String sessionId, boolean enableThinking) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating OpenAI streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getApiKey(), "ApiKey cannot be null in generating OpenAI streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getBaseUrl(), "Baseurl cannot be null in generating OpenAI streaming chat model", new Object[0]);
        OpenAiStreamingChatModel.OpenAiStreamingChatModelBuilder builder = new OpenAiStreamingChatModel.OpenAiStreamingChatModelBuilder();
        if (this.shouldUseMaxCompletionTokens(this.modelParameter)) {
            builder.maxCompletionTokens(this.modelParameter.getMaxCompletionTokens());
        } else {
            builder.maxTokens(this.modelParameter.getMaxTokens());
        }
        if (null != this.modelParameter.getTopP()) {
            builder.topP(this.modelParameter.getTopP());
        }
        if (null != this.modelParameter.getTemperature()) {
            builder.temperature(this.modelParameter.getTemperature());
        }
        if (enableThinking) {
            Optional<Map<String, Object>> thinkingParameters = this.getThinkingParameters(false);
            thinkingParameters.ifPresent(thinkingMap -> builder.defaultRequestParameters((ChatRequestParameters)OpenAiChatRequestParameters.builder().customParameters(thinkingMap).build()));
        }
        return builder.modelName(this.modelParameter.getModel()).apiKey(this.modelParameter.getApiKey()).baseUrl(this.modelParameter.getBaseUrl()).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder().readTimeout(Duration.ofSeconds(300L))).strictJsonSchema(Boolean.valueOf(true)).timeout(Duration.ofSeconds(300L)).returnThinking(Boolean.valueOf(enableThinking)).sendThinking(Boolean.valueOf(enableThinking)).strictTools(Boolean.valueOf(true)).build();
    }

    @Override
    public boolean supportsToolCalling(ModelParameter modelParameter) {
        return true;
    }

    private boolean shouldUseMaxCompletionTokens(ModelParameter modelParameter) {
        return null != modelParameter.getMaxCompletionTokens() && modelParameter.getProvider().equals("azure") && (modelParameter.getModel().contains("gpt-5") || modelParameter.getModel().contains("o3") || modelParameter.getModel().contains("o4-mini"));
    }

    private Optional<Map<String, Object>> getThinkingParameters(boolean isInline) {
        ModelProvider provider = ModelProvider.fromString(this.modelParameter.getProvider());
        switch (provider) {
            case OPENAI: {
                return Optional.of(Map.of("thinking", Map.of("type", !isInline)));
            }
            case DEEPSEEK: 
            case DIRECT: 
            case Z_AI: {
                return Optional.of(Map.of("thinking", Map.of("type", isInline ? "disabled" : "enabled")));
            }
            case ALIBABA_CLOUD: {
                return Optional.of(Map.of("enable_thinking", !isInline));
            }
        }
        return Optional.empty();
    }
}

