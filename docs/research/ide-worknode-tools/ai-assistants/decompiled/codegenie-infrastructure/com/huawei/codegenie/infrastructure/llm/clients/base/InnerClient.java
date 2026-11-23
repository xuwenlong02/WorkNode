/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.deveco.login.TokenManager
 *  com.huawei.codegenie.common.util.EnvPropertiesKey
 *  com.huawei.codegenie.common.util.EnvUtils
 *  com.intellij.DynamicBundle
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

import com.huawei.codegenie.common.deveco.login.TokenManager;
import com.huawei.codegenie.common.util.EnvPropertiesKey;
import com.huawei.codegenie.common.util.EnvUtils;
import com.huawei.codegenie.infrastructure.constant.LLMConstant;
import com.huawei.codegenie.infrastructure.llm.clients.base.AbstractLLMClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.proxy.ProxyConfiguratorFactory;
import com.intellij.DynamicBundle;
import dev.langchain4j.http.client.HttpClientBuilder;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.chat.request.ChatRequestParameters;
import dev.langchain4j.model.openai.OpenAiChatModel;
import dev.langchain4j.model.openai.OpenAiChatRequestParameters;
import dev.langchain4j.model.openai.OpenAiStreamingChatModel;
import java.time.Duration;
import java.util.HashMap;
import java.util.Map;
import lombok.Generated;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

public class InnerClient
extends AbstractLLMClient {
    @Generated
    private static final Logger log = LoggerFactory.getLogger(InnerClient.class);

    public InnerClient(ModelParameter modelParameter) {
        super(modelParameter);
    }

    @Override
    public ChatModel generateChatModel(String chatId) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating inner chat model", new Object[0]);
        AssertUtil.ensureNotNull(chatId, "Chat id cannot be null in generating inner chat model", new Object[0]);
        return new OpenAiChatModel.OpenAiChatModelBuilder().modelName(this.modelParameter.getModel()).baseUrl(EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.CHAT_MAAS_NOSTREAMING_URL)).apiKey(this.getAccessToken()).strictJsonSchema(Boolean.valueOf(true)).timeout(Duration.ofSeconds(300L)).returnThinking(Boolean.valueOf(false)).strictTools(Boolean.valueOf(true)).topP(null == this.modelParameter.getTopP() ? LLMConstant.ModelParameter.TOP_P : this.modelParameter.getTopP()).temperature(null == this.modelParameter.getTemperature() ? LLMConstant.ModelParameter.TEMPERATURE : this.modelParameter.getTemperature()).maxTokens(this.modelParameter.getMaxTokens()).customHeaders(Map.of("Chat-Id", chatId, "lang", this.getCurrentLanguage())).build();
    }

    @Override
    public StreamingChatModel generateStreamingChatModel(String chatId, String sessionId, boolean enableThinking) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating inner streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(chatId, "Chat id cannot be null in generating inner streaming chat model", new Object[0]);
        OpenAiStreamingChatModel.OpenAiStreamingChatModelBuilder builder = new OpenAiStreamingChatModel.OpenAiStreamingChatModelBuilder();
        HashMap<String, Map<String, String>> customParameters = new HashMap<String, Map<String, String>>();
        if (enableThinking) {
            customParameters.put("thinking", Map.of("type", "enabled"));
        }
        builder.defaultRequestParameters((ChatRequestParameters)OpenAiChatRequestParameters.builder().customParameters(customParameters).build());
        if (null != this.modelParameter.getParallelToolCalls()) {
            builder.parallelToolCalls(this.modelParameter.getParallelToolCalls());
        }
        return builder.modelName(this.modelParameter.getModel()).baseUrl(EnvUtils.getProperty((EnvPropertiesKey)EnvPropertiesKey.CHAT_MAAS_STREAMING_URL)).apiKey(this.getAccessToken()).strictJsonSchema(Boolean.valueOf(true)).timeout(Duration.ofSeconds(300L)).returnThinking(Boolean.valueOf(enableThinking)).sendThinking(Boolean.valueOf(enableThinking)).strictTools(Boolean.valueOf(true)).topP(null == this.modelParameter.getTopP() ? LLMConstant.ModelParameter.TOP_P : this.modelParameter.getTopP()).temperature(null == this.modelParameter.getTemperature() ? LLMConstant.ModelParameter.TEMPERATURE : this.modelParameter.getTemperature()).maxTokens(this.modelParameter.getMaxTokens()).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder().readTimeout(Duration.ofSeconds(300L))).customHeaders(Map.of("Chat-Id", chatId, "Session-Id", sessionId, "lang", this.getCurrentLanguage())).build();
    }

    @Override
    public boolean supportsToolCalling(ModelParameter modelParameter) {
        return true;
    }

    private String getAccessToken() {
        String token = TokenManager.getInstance().getAccessToken();
        AssertUtil.ensureNotNull(token, "Access token cannot be null when using Inner Model", new Object[0]);
        return token;
    }

    private String getCurrentLanguage() {
        if ("zh".equals(DynamicBundle.getLocale().getLanguage())) {
            return "cn";
        }
        return "en";
    }
}

