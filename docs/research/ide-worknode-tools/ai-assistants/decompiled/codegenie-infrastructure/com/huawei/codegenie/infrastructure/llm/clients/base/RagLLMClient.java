/*
 * Decompiled with CFR 0.152.
 * 
 * Could not load the following classes:
 *  com.huawei.codegenie.common.deveco.login.TokenManager
 *  com.huawei.codegenie.common.util.SingletonUtil
 *  dev.langchain4j.http.client.HttpClientBuilder
 *  dev.langchain4j.model.chat.ChatModel
 *  dev.langchain4j.model.chat.StreamingChatModel
 *  dev.langchain4j.model.openai.OpenAiChatModel$OpenAiChatModelBuilder
 *  dev.langchain4j.model.openai.OpenAiStreamingChatModel$OpenAiStreamingChatModelBuilder
 */
package com.huawei.codegenie.infrastructure.llm.clients.base;

import com.huawei.codegenie.common.deveco.login.TokenManager;
import com.huawei.codegenie.common.util.SingletonUtil;
import com.huawei.codegenie.infrastructure.constant.LLMConstant;
import com.huawei.codegenie.infrastructure.enums.MessageType;
import com.huawei.codegenie.infrastructure.llm.clients.base.AbstractLLMClient;
import com.huawei.codegenie.infrastructure.llm.model.bo.ModelParameter;
import com.huawei.codegenie.infrastructure.utils.AssertUtil;
import com.huawei.codegenie.infrastructure.utils.proxy.ProxyConfiguratorFactory;
import com.huawei.codegenie.infrastructure.websocket.HttpForwardingServer;
import dev.langchain4j.http.client.HttpClientBuilder;
import dev.langchain4j.model.chat.ChatModel;
import dev.langchain4j.model.chat.StreamingChatModel;
import dev.langchain4j.model.openai.OpenAiChatModel;
import dev.langchain4j.model.openai.OpenAiStreamingChatModel;
import java.time.Duration;
import java.util.Locale;
import java.util.Map;

public class RagLLMClient
extends AbstractLLMClient {
    public RagLLMClient(ModelParameter modelParameter) {
        super(modelParameter);
    }

    @Override
    public ChatModel generateChatModel(String chatId) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating inner chat model", new Object[0]);
        AssertUtil.ensureNotNull(chatId, "Chat id cannot be null in generating inner chat model", new Object[0]);
        return new OpenAiChatModel.OpenAiChatModelBuilder().apiKey(this.getAccessToken()).baseUrl(String.format(Locale.ROOT, "http://localhost:%d", ((HttpForwardingServer)SingletonUtil.getInstance(HttpForwardingServer.class, (Object[])new Object[0])).getActivePort())).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder()).strictJsonSchema(Boolean.valueOf(true)).timeout(Duration.ofSeconds(300L)).returnThinking(Boolean.valueOf(false)).strictTools(Boolean.valueOf(true)).topP(null == this.modelParameter.getTopP() ? LLMConstant.ModelParameter.TOP_P : this.modelParameter.getTopP()).temperature(null == this.modelParameter.getTemperature() ? LLMConstant.ModelParameter.TEMPERATURE : this.modelParameter.getTemperature()).maxTokens(this.modelParameter.getMaxTokens()).customHeaders(Map.of("Request-Type", MessageType.CHAT_COMPLETION.getType(), "Chat-Id", chatId)).build();
    }

    @Override
    public StreamingChatModel generateStreamingChatModel(String chatId, String sessionId, boolean enableThinking) {
        AssertUtil.ensureNotNull(this.modelParameter.getModel(), "Model cannot be null in generating inner streaming chat model", new Object[0]);
        AssertUtil.ensureNotNull(chatId, "Chat id cannot be null in generating inner streaming chat model", new Object[0]);
        return new OpenAiStreamingChatModel.OpenAiStreamingChatModelBuilder().apiKey(this.getAccessToken()).modelName(this.modelParameter.getModel()).baseUrl(String.format(Locale.ROOT, "http://localhost:%d", ((HttpForwardingServer)SingletonUtil.getInstance(HttpForwardingServer.class, (Object[])new Object[0])).getActivePort())).httpClientBuilder((HttpClientBuilder)ProxyConfiguratorFactory.buildConfig().generateBuilder()).strictJsonSchema(Boolean.valueOf(true)).timeout(Duration.ofSeconds(300L)).returnThinking(Boolean.valueOf(false)).strictTools(Boolean.valueOf(true)).topP(null == this.modelParameter.getTopP() ? LLMConstant.ModelParameter.TOP_P : this.modelParameter.getTopP()).temperature(null == this.modelParameter.getTemperature() ? LLMConstant.ModelParameter.TEMPERATURE : this.modelParameter.getTemperature()).maxTokens(this.modelParameter.getMaxTokens()).customHeaders(Map.of("Request-Type", MessageType.CHAT_COMPLETION.getType(), "Chat-Id", chatId)).build();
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
}

