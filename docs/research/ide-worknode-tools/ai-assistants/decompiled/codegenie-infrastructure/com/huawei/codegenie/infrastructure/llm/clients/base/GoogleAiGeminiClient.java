/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  dev.langchain4j.http.client.HttpClientBuilder
 *  dev.langchain4j.model.chat.ChatModel
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.googleai.GeminiFunctionCallingConfig
 *  dev.langchain4j.model.googleai.GeminiMode
 *  dev.langchain4j.model.googleai.GeminiThinkingConfig
 *  dev.langchain4j.model.googleai.GoogleAiGeminiChatModel
 *  dev.langchain4j.model.googleai.GoogleAiGeminiChatModel$GoogleAiGeminiChatModelBuilder
 *  dev.langchain4j.model.googleai.GoogleAiGeminiStreamingChatModel
 *  dev.langchain4j.model.googleai.GoogleAiGeminiStreamingChatModel$GoogleAiGeminiStreamingChatModelBuilder
 *  lombok.Generated
 *  org.slf4j.Logger
 *  org.slf4j.LoggerFactory
 */
package com.huawei.codegenie.infrastructure.llm.clients.base;

import com.huawei.codegenie.infrastructure.llm.clients.base.AbstractLLMClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.proxy.ProxyConfiguratorFactory;
import dev.langchain4j.http.client.HttpClientBuilder;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.googleai.GeminiFunctionCallingConfig;
import dev.langchain4j.model.googleai.GeminiMode;
import dev.langchain4j.model.googleai.GeminiThinkingConfig;
import dev.langchain4j.model.googleai.GoogleAiGeminiChatModel;
import dev.langchain4j.model.googleai.GoogleAiGeminiStreamingChatModel;
import java.time.Duration;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class GoogleAiGeminiClient
extends AbstractLLMClient {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(GoogleAiGeminiClient.class);
    private static final int DYNAMIC_THINKING_BUDGET = -1;

    public GoogleAiGeminiClient(ModelParameter modelParameter) {
        super(modelParameter);
    }

    @Override
    public ChatModel generateChatModel(String chatId) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating Gemini chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getApiKey(), "ApiKey cannot be null in generating Gemini chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getBaseUrl(), "Baseurl cannot be null in generating Gemini chat model", new Object[0]);
        GoogleAiGeminiChatModel.GoogleAiGeminiChatModelBuilder builder = GoogleAiGeminiChatModel.builder();
        if (null != this.modelParameter.getTopP()) {
            builder.topP(this.modelParameter.getTopP());
        }
        if (null != this.modelParameter.getTopK()) {
            builder.topK(this.modelParameter.getTopK());
        }
        if (null != this.modelParameter.getTemperature()) {
            builder.temperature(this.modelParameter.getTemperature());
        }
        return ((GoogleAiGeminiChatModel.GoogleAiGeminiChatModelBuilder)((GoogleAiGeminiChatModel.GoogleAiGeminiChatModelBuilder)((GoogleAiGeminiChatModel.GoogleAiGeminiChatModelBuilder)((GoogleAiGeminiChatModel.GoogleAiGeminiChatModelBuilder)((GoogleAiGeminiChatModel.GoogleAiGeminiChatModelBuilder)((GoogleAiGeminiChatModel.GoogleAiGeminiChatModelBuilder)builder.apiKey(this.modelParameter.getApiKey())).modelName(this.modelParameter.getModel())).baseUrl(this.modelParameter.getBaseUrl())).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder())).timeout(Duration.ofSeconds(300L))).maxOutputTokens(this.modelParameter.getMaxTokens())).build();
    }

    @Override
    public StreamingChatModel generateStreamingChatModel(String chatId, String sessionId, boolean enableThinking) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating Gemini streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getApiKey(), "ApiKey cannot be null in generating Gemini streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(this.modelParameter.getBaseUrl(), "Baseurl cannot be null in generating Gemini streaming chat model", new Object[0]);
        GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder builder = GoogleAiGeminiStreamingChatModel.builder();
        if (null != this.modelParameter.getTopP()) {
            builder.topP(this.modelParameter.getTopP());
        }
        if (null != this.modelParameter.getTopK()) {
            builder.topK(this.modelParameter.getTopK());
        }
        if (null != this.modelParameter.getTemperature()) {
            builder.temperature(this.modelParameter.getTemperature());
        }
        return ((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)((GoogleAiGeminiStreamingChatModel.GoogleAiGeminiStreamingChatModelBuilder)builder.apiKey(this.modelParameter.getApiKey())).modelName(this.modelParameter.getModel())).baseUrl(this.modelParameter.getBaseUrl())).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder().readTimeout(Duration.ofSeconds(300L)))).thinkingConfig(GeminiThinkingConfig.builder().includeThoughts(Boolean.valueOf(true)).thinkingBudget(Integer.valueOf(-1)).build())).timeout(Duration.ofSeconds(300L))).maxOutputTokens(this.modelParameter.getMaxTokens())).sendThinking(Boolean.valueOf(true))).returnThinking(Boolean.valueOf(true))).toolConfig(GeminiFunctionCallingConfig.builder().mode(GeminiMode.AUTO).build())).build();
    }

    @Override
    public boolean supportsToolCalling(ModelParameter modelParameter) {
        return true;
    }
}

